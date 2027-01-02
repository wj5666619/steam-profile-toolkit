# -*- coding: utf-8 -*-
r"""
邮件待发队列中继（国内常开机器挂机用）。

背景：Supabase Edge Function 部署在海外节点，直连 QQ/163 SMTP 容易被风控静默丢弃。
本脚本在**国内网络**上常驻轮询 `email_outbox` 队列，把到期的待发通知邮件用本机 SMTP
补发，并按指数退避回写状态；真正的「入队」仍由 Edge Function 完成，本脚本只负责补发。

队列状态机（与 supabase/functions/notify-followers/index.ts 保持一致）：
  pending 待发（含退避等待中） / sent 成功终态 / failed 超过最大次数终态

配置全部走环境变量（也可在开机自启脚本里注入）：
  SUPABASE_URL       例 https://ujdfmmzvjppxigxspiou.supabase.co
  SERVICE_ROLE_KEY   service_role 密钥（绝不能进前端；仅本脚本与 Function 使用）
  SMTP_HOST          smtp.qq.com / smtp.163.com
  SMTP_PORT          465（SSL 隐式）
  SMTP_USER          完整发件邮箱
  SMTP_PASS          邮箱 SMTP 授权码（16 位，不是登录密码）
  SMTP_FROM_NAME     显示名，默认 SteamCanvas
  SITE_URL           站点主域，默认 https://steamcanvas.kz.ci/
  RELAY_INTERVAL_SEC 轮询间隔秒，默认 60
  RELAY_BATCH        每轮最多补发封数，默认 20
  DRY_RUN            1 时只拉取打印、不真正发信、不回写

Windows 凭据管理器兜底：SMTP_USER/SMTP_PASS 缺省时尝试读 target=smtp:user / smtp:pass。

运行（在仓库根目录）：
  .venv\Scripts\python.exe scripts\mail_relay.py
"""

import json
import os
import ssl
import sys
import time
import urllib.request
import urllib.parse
import smtplib
from email.header import Header
from email.mime.text import MIMEText
from datetime import datetime, timezone, timedelta

# ---- 重试策略（与 Edge Function 一致，勿单独改动）----
MAX_ATTEMPTS = 5
BACKOFF_BASE_SEC = 30
BACKOFF_CAP_SEC = 1800  # 30 分钟


def backoff_sec(attempts: int) -> int:
    exp = 2 ** max(0, attempts - 1)
    return min(BACKOFF_BASE_SEC * exp, BACKOFF_CAP_SEC)


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def read_win_cred(target: str) -> str:
    """Windows 凭据管理器兜底读取（UTF-16LE 明文 blob）；非 Windows 或缺失返回空。"""
    if sys.platform != "win32":
        return ""
    try:
        import ctypes
        from ctypes import wintypes

        adv = ctypes.windll.advapi32

        class CRED(ctypes.Structure):
            _fields_ = [
                ("Flags", wintypes.DWORD), ("Type", wintypes.DWORD),
                ("Target", wintypes.LPWSTR), ("Comment", wintypes.LPWSTR),
                ("LastWritten", wintypes.FILETIME), ("BlobSize", wintypes.DWORD),
                ("Persist", wintypes.DWORD), ("AttrCount", wintypes.DWORD),
                ("Attrs", ctypes.c_void_p), ("UserName", wintypes.LPWSTR),
                ("Blob", ctypes.c_void_p),
            ]

        ptr = ctypes.c_void_p()
        if not adv.CredReadW(target, 1, 0, ctypes.byref(ptr)):
            return ""
        try:
            c = ctypes.cast(ptr, ctypes.POINTER(CRED)).contents
            if not c.BlobSize:
                return ctypes.wstring_at(c.UserName) if c.UserName else ""
            blob = ctypes.string_at(c.Blob, c.BlobSize)
            return blob.decode("utf-16-le").rstrip("\x00\r\n")
        finally:
            adv.CredFree(ptr)
    except Exception:
        return ""


SUPABASE_URL = env("SUPABASE_URL", "https://ujdfmmzvjppxigxspiou.supabase.co").rstrip("/")
SERVICE_KEY = env("SERVICE_ROLE_KEY") or env("SERVICE_JWT")
SMTP_HOST = env("SMTP_HOST", "smtp.qq.com")
SMTP_PORT = int(env("SMTP_PORT", "465"))
SMTP_USER = env("SMTP_USER") or read_win_cred("smtp:user")
SMTP_PASS = env("SMTP_PASS") or read_win_cred("smtp:pass")
FROM_NAME = env("SMTP_FROM_NAME", "SteamCanvas")
SITE_URL = env("SITE_URL", "https://steamcanvas.kz.ci/").rstrip("/")
INTERVAL = int(env("RELAY_INTERVAL_SEC", "60"))
BATCH = int(env("RELAY_BATCH", "20"))
DRY_RUN = env("DRY_RUN", "0") == "1"


def rest(method: str, path: str, body=None):
    url = SUPABASE_URL + "/rest/v1/" + path
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("apikey", SERVICE_KEY)
    req.add_header("Authorization", "Bearer " + SERVICE_KEY)
    req.add_header("Content-Type", "application/json")
    if body is not None:
        req.add_header("Prefer", "return=representation")
    with urllib.request.urlopen(req, timeout=20) as r:
        raw = r.read().decode("utf-8")
        return json.loads(raw) if raw else []


def esc(s: str) -> str:
    return (str(s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))


def render_html(author: str, title: str, summary: str, cover: str, link: str) -> str:
    name = esc(author or "一位作者")
    title_e = esc(title)
    summary_e = esc((summary or "")[:120])
    cover_html = ""
    if cover and cover.startswith("http"):
        cover_html = ('<div style="margin:0 0 18px;"><img src="' + esc(cover) + '" alt="' + title_e +
                      '" style="width:100%;max-width:520px;border-radius:12px;display:block;"></div>')
    return (
        '<!doctype html><html><body style="margin:0;padding:0;background:#0f1419;font-family:-apple-system,Segoe UI,Microsoft YaHei,sans-serif;">'
        '<div style="max-width:600px;margin:0 auto;padding:28px 20px;">'
        '<div style="background:#1a212b;border:1px solid #2a333f;border-radius:18px;padding:26px;">'
        '<div style="color:#8b98a8;font-size:13px;letter-spacing:1px;">SteamCanvas · 新作品提醒</div>'
        '<div style="margin:16px 0 4px;color:#e8eef5;font-size:18px;">' + name + " 发布了新作品</div>"
        '<div style="margin:6px 0 18px;color:#e8eef5;font-size:22px;font-weight:700;">' + title_e + "</div>"
        + cover_html +
        (('<p style="color:#aab6c4;font-size:14px;line-height:1.7;margin:0 0 18px;">' + summary_e + "</p>") if summary_e else "") +
        '<a href="' + esc(link) + '" style="display:inline-block;background:#2f6fed;color:#fff;text-decoration:none;padding:11px 22px;border-radius:10px;font-size:15px;">查看作品</a>'
        '</div>'
        '<div style="margin-top:18px;color:#6b7787;font-size:12px;line-height:1.7;">你在 SteamCanvas 关注了 ' + name +
        "。若不想再收到作者更新邮件，可在站点「设置」中关闭邮件通知。</div>"
        "</div></body></html>"
    )


def fetch_due():
    now = datetime.now(timezone.utc).isoformat()
    qs = urllib.parse.urlencode({
        "select": "id,post_id,recipient_id,recipient_email,attempts,max_attempts",
        "status": "eq.pending",
        "next_attempt_at": "lte." + now,
        "order": "next_attempt_at.asc",
        "limit": BATCH,
    })
    return rest("GET", "email_outbox?" + qs)


def fetch_posts(post_ids):
    if not post_ids:
        return {}
    qs = urllib.parse.urlencode({
        "select": "id,title,cover,body,author_id",
        "id": "in.(" + ",".join(post_ids) + ")",
    })
    rows = rest("GET", "posts?" + qs)
    return {r["id"]: r for r in rows}


def fetch_authors(author_ids):
    if not author_ids:
        return {}
    qs = urllib.parse.urlencode({
        "select": "id,nickname,username",
        "id": "in.(" + ",".join(author_ids) + ")",
    })
    rows = rest("GET", "profiles?" + qs)
    return {r["id"]: r for r in rows}


def send_smtp(to_email: str, subject: str, html: str):
    msg = MIMEText(html, "html", "utf-8")
    msg["From"] = FROM_NAME + " <" + SMTP_USER + ">"
    msg["To"] = to_email
    msg["Subject"] = Header(subject, "utf-8")
    context = ssl.create_default_context()
    with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=context, timeout=20) as smtp:
        smtp.login(SMTP_USER, SMTP_PASS)
        smtp.sendmail(SMTP_USER, [to_email], msg.as_string())


def mark(outbox_id: str, body: dict):
    rest("PATCH", "email_outbox?id=eq." + urllib.parse.quote(outbox_id), body)


def poll_once():
    due = fetch_due()
    if not due:
        return 0, 0, 0
    posts = fetch_posts([r["post_id"] for r in due if r.get("post_id")])
    authors = fetch_authors([p.get("author_id") for p in posts.values() if p.get("author_id")])

    sent = failed = retrying = 0
    for row in due:
        ob_id = row["id"]
        email = row.get("recipient_email") or ""
        post = posts.get(row.get("post_id")) or {}
        author = authors.get(post.get("author_id") or "") or {}
        author_name = author.get("nickname") or author.get("username") or "一位作者"
        title = post.get("title") or "新作品"
        link = SITE_URL + "#post=" + urllib.parse.quote(row["post_id"] or "")
        subject = author_name + " 发布了新作品《" + title + "》"
        html = render_html(author_name, title, post.get("body") or "", post.get("cover") or "", link)

        if DRY_RUN:
            print("[DRY-RUN] 待发 ->", email, "|", subject)
            continue

        try:
            if not email:
                raise RuntimeError("缺少收件邮箱（队列未冗余 recipient_email）")
            send_smtp(email, subject, html)
            mark(ob_id, {"status": "sent", "sent_at": datetime.now(timezone.utc).isoformat(),
                         "last_error": None, "updated_at": datetime.now(timezone.utc).isoformat()})
            sent += 1
            print("[sent]", email)
        except Exception as e:
            attempts = (row.get("attempts") or 0) + 1
            max_attempts = row.get("max_attempts") or MAX_ATTEMPTS
            dead = attempts >= max_attempts
            next_at = None if dead else (datetime.now(timezone.utc) + timedelta(seconds=backoff_sec(attempts))).isoformat()
            try:
                mark(ob_id, {"attempts": attempts, "last_error": str(e)[:300],
                             "status": "failed" if dead else "pending",
                             "next_attempt_at": next_at,
                             "updated_at": datetime.now(timezone.utc).isoformat()})
            except Exception as me:
                print("[回写失败]", ob_id, me)
            if dead:
                failed += 1
                print("[failed]", email, "|", e)
            else:
                retrying += 1
                print("[retry]", email, "第", attempts, "次 |", e)
    return sent, failed, retrying


def main():
    if not SUPABASE_URL or not SERVICE_KEY:
        print("缺少 SUPABASE_URL / SERVICE_ROLE_KEY 环境变量", file=sys.stderr)
        sys.exit(1)
    if not DRY_RUN and (not SMTP_USER or not SMTP_PASS):
        print("缺少 SMTP_USER / SMTP_PASS（发件邮箱授权码）", file=sys.stderr)
        sys.exit(1)
    print("邮件中继启动：", SUPABASE_URL, "| 间隔", INTERVAL, "s | 批量", BATCH, "| DRY_RUN", DRY_RUN)
    while True:
        try:
            sent, failed, retrying = poll_once()
            if sent or failed or retrying:
                print("本轮：sent", sent, "failed", failed, "retrying", retrying)
        except Exception as e:
            print("[轮询异常]", e)
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
