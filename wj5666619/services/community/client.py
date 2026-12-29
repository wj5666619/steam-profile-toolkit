"""官网社区账号：Supabase 登录、拉取头像并缓存到本机。

不负责：不碰 Qt 控件、不弹界面。会话凭据存 common.preference，头像图存 data/resource。
调用方：ui.dialogs.settings
"""
import io
import json
import os
import time
import urllib.error
import urllib.request

from PIL import Image

from wj5666619.common import i18n
from wj5666619.common import preference
from wj5666619.common.net import UA_CHROME, describe, proxies
from wj5666619.common.paths import app_root_dir
from wj5666619.version import APP_VERSION

# 与官网前端一致的 Supabase 项目；anon key 本就公开，可随客户端内置。
SUPABASE_URL = "https://ujdfmmzvjppxigxspiou.supabase.co"
ANON_KEY = ("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6"
            "InVqZGZtbXp2anBweGlneHNwaW91Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTgyMDA2MzMs"
            "ImV4cCI6MjExMzc3NjYzM30.zYpM4rQxgUlnwrgtrYlSklglTcqiXuHv9sykM22EDRM")

SESSION_KEY = "community_session"
_AVATAR_PREFIX = "community-avatar"
_AVATAR_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif")


def _opener():
    return urllib.request.build_opener(urllib.request.ProxyHandler(proxies()))


def _headers(token=None):
    h = {
        "apikey": ANON_KEY,
        "Content-Type": "application/json",
        "User-Agent": "SteamCanvas/" + APP_VERSION,
    }
    if token:
        h["Authorization"] = "Bearer " + token
    return h


def _request(method, url, payload=None, token=None, timeout=15):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    # select 里为可读而留的逗号空格会被 urllib 判为控制字符而抛 InvalidURL，
    # 统一把空格编码掉；路径段不含空格，不影响其它部分。
    url = url.replace(" ", "%20")
    req = urllib.request.Request(url, data=data, headers=_headers(token), method=method)
    with _opener().open(req, timeout=timeout) as resp:
        raw = resp.read()
    if not raw:
        return None
    return json.loads(raw.decode("utf-8", "replace"))


def _supabase_msg(exc):
    """从 Supabase HTTPError 响应体里提取可读原因；取不到返回空串。"""
    if not isinstance(exc, urllib.error.HTTPError):
        return ""
    try:
        body = exc.read().decode("utf-8", "replace")
        if not body:
            return ""
        info = json.loads(body)
        return info.get("msg") or info.get("error_description") or info.get("error") or ""
    except Exception:
        return ""


def avatar_cache_base():
    """本机缓存头像的路径前缀（不含扩展名）。"""
    return os.path.join(app_root_dir(), "data", "resource", _AVATAR_PREFIX)


def cached_avatar_file():
    """已落盘的缓存头像完整路径；没有返回 None。"""
    base = avatar_cache_base()
    for ext in _AVATAR_EXTS:
        p = base + ext
        if os.path.isfile(p):
            return p
    return None


def _download_avatar(url):
    """下载头像并缓存到本机；失败返回 None，不清空既有缓存。

    优先用 Pillow 解码校验后重存为最稳的 PNG；若 PNG 写出失败，再退回把原始
    字节按原扩展名落盘，由 QPixmap 按原格式直读（qwebp / qjpeg 插件已随包内置）。
    内容无法识别为图片时不落盘，返回 None。
    """
    if not url:
        return None
    raw = None
    image = None
    try:
        av_req = urllib.request.Request(
            url, headers={"User-Agent": UA_CHROME}, method="GET")
        with _opener().open(av_req, timeout=20) as resp:
            raw = resp.read(2 * 1024 * 1024)
        if not raw:
            return None
        image = Image.open(io.BytesIO(raw))
        image.load()
        if image.mode not in ("RGB", "RGBA"):
            image = image.convert("RGBA" if "A" in image.getbands() else "RGB")
    except Exception:
        return None

    dest = avatar_cache_base() + ".png"
    old = cached_avatar_file()
    try:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "wb") as f:
            image.save(f, "PNG")
        if old and old != dest:
            try:
                os.remove(old)
            except OSError:
                pass
        return dest
    except Exception:
        try:
            ext = os.path.splitext(url.split("?")[0])[1].lower()
            if ext not in _AVATAR_EXTS:
                ext = ".png"
            raw_dest = avatar_cache_base() + ext
            os.makedirs(os.path.dirname(raw_dest), exist_ok=True)
            with open(raw_dest, "wb") as f:
                f.write(raw)
            if old and old != raw_dest:
                try:
                    os.remove(old)
                except OSError:
                    pass
            return raw_dest
        except OSError:
            return None


def _fetch_profile(token, uid):
    if not token or not uid:
        return {}
    rows = _request(
        "GET",
        f"{SUPABASE_URL}/rest/v1/profiles?select=username,nickname,avatar,level&id=eq.{uid}",
        token=token,
    )
    if isinstance(rows, list) and rows:
        return rows[0] or {}
    return {}


def login(email, password):
    """邮箱密码登录，落盘会话并下载头像；返回会话 dict。失败抛 RuntimeError。"""
    email = (email or "").strip().lower()
    if not email or not password:
        raise RuntimeError("请填写邮箱和密码")
    try:
        auth = _request(
            "POST",
            f"{SUPABASE_URL}/auth/v1/token?grant_type=password",
            {"email": email, "password": password},
        )
    except urllib.error.HTTPError as e:
        detail = _supabase_msg(e)
        low = (detail or "").lower()
        if e.code == 400 and ("not confirmed" in low or "unconfirmed" in low or "not verified" in low):
            raise RuntimeError("登录失败：邮箱尚未确认，请先在官网点击邮件内的确认链接")
        if e.code == 400 and "credential" in low:
            raise RuntimeError("登录失败：邮箱或密码不正确")
        raise RuntimeError("登录失败：" + (detail or describe(e))) from e
    except Exception as e:
        raise RuntimeError("登录失败：" + describe(e)) from e

    token = (auth or {}).get("access_token")
    if not token:
        raise RuntimeError("登录失败：邮箱或密码不正确")
    uid = (auth.get("user") or {}).get("id")

    profile = {}
    try:
        profile = _fetch_profile(token, uid)
    except Exception:
        profile = {}

    avatar_path = _download_avatar(profile.get("avatar"))
    session = {
        "token": token,
        "refresh": (auth or {}).get("refresh_token", ""),
        "user_id": uid,
        "email": email,
        "nickname": profile.get("nickname") or profile.get("username") or "",
        "avatar_url": profile.get("avatar") or "",
        "avatar_path": avatar_path or "",
        "level": profile.get("level", 0),
    }
    preference.set_pref(SESSION_KEY, session)
    return session


def current_session():
    """本机已保存的会话 dict；未登录返回 None。"""
    s = preference.get_pref(SESSION_KEY)
    return s if isinstance(s, dict) and s.get("token") else None


def _renew_token(session):
    """用 refresh_token 换新 access_token；成功写回 session 并返回新 token，失败返回 None。

    Supabase access_token 有时效，过期后受保护接口返回 401；refresh_token 长期有效，
    可静默换新，避免用户重新登录。
    """
    rt = session.get("refresh")
    if not rt:
        return None
    try:
        auth = _request(
            "POST",
            f"{SUPABASE_URL}/auth/v1/token?grant_type=refresh_token",
            {"refresh_token": rt},
        )
        token = (auth or {}).get("access_token")
        if not token:
            return None
        session["token"] = token
        session["refresh"] = (auth or {}).get("refresh_token", rt)
        return token
    except Exception:
        return None


def refresh_profile():
    """有会话时重新拉取昵称/头像并刷新本地缓存；返回会话 dict 或 None。

    token 过期先静默续期再重试；资料拉取失败也不放弃头像——头像直链是 public
    桶资源、不依赖登录态，用会话里已存的 avatar_url 照样重建本机缓存。
    """
    session = current_session()
    if not session:
        return None

    profile = {}
    token = session.get("token")
    try:
        profile = _fetch_profile(token, session.get("user_id"))
    except urllib.error.HTTPError as e:
        if e.code == 401:
            token = _renew_token(session)
            if token:
                try:
                    profile = _fetch_profile(token, session.get("user_id"))
                except Exception:
                    profile = {}
        else:
            profile = {}
    except Exception:
        profile = {}

    avatar_url = session.get("avatar_url") or ""
    if profile:
        session["nickname"] = profile.get("nickname") or profile.get("username") or session["nickname"]
        avatar_url = profile.get("avatar") or avatar_url
        session["avatar_url"] = avatar_url
        session["level"] = profile.get("level", session.get("level", 0))

    new_path = _download_avatar(avatar_url)
    if new_path:
        session["avatar_path"] = new_path
    preference.set_pref(SESSION_KEY, session)
    return session


def logout():
    """清除本机会话与头像缓存。"""
    base = avatar_cache_base()
    for ext in _AVATAR_EXTS:
        try:
            p = base + ext
            if os.path.isfile(p):
                os.remove(p)
        except OSError:
            pass
    preference.set_pref(SESSION_KEY, None)


# ----------------------------------------------------------------------------
# 社区浏览 / 互动 / 发布 / 下载（纯 HTTP，不碰 Qt 控件）
# ----------------------------------------------------------------------------
def _authed_request(method, url, payload=None):
    """带登录态请求；token 过期先静默续期再重试一次。失败抛 RuntimeError。"""
    session = current_session()
    if not session:
        raise RuntimeError("未登录社区账号")
    token = session.get("token")
    try:
        return _request(method, url, payload=payload, token=token)
    except urllib.error.HTTPError as e:
        if e.code == 401:
            new_token = _renew_token(session)
            if new_token:
                return _request(method, url, payload=payload, token=new_token)
        raise RuntimeError("社区请求失败：" + (_supabase_msg(e) or describe(e))) from e
    except Exception as e:
        raise RuntimeError("社区请求失败：" + describe(e)) from e


def _normalize_post(p):
    """把 Supabase 行归一化为桌面端展示用 dict。"""
    pf = p.get("profiles") or {}
    return {
        "id": p.get("id"),
        "type": p.get("type", "artwork"),
        "title": p.get("title") or "未命名作品",
        "cover": p.get("cover") or "",
        "images": p.get("images") or [],
        "author_id": p.get("author_id"),
        "author": pf.get("nickname") or pf.get("username") or "guest",
        "avatar": pf.get("avatar") or "",
        "level": pf.get("level", 0),
        "body": p.get("body") or "",
        "url": p.get("url") or "",
        "tags": p.get("tags") or [],
        "game_name": p.get("game_name") or "",
        "appid": p.get("appid") or "",
        "visibility": p.get("status") or "public",
        "likes": p.get("likes") or 0,
        "favs": p.get("favs") or 0,
        "views": p.get("views") or 0,
        "downloads": p.get("downloads") or 0,
        "created_at": p.get("created_at") or "",
    }


def list_posts(limit=30, ptype=None):
    """拉取公开作品列表（无需登录）；可按类型过滤。返回归一化 dict 列表。"""
    select = "*,profiles:author_id(username,nickname,avatar,level)"
    url = (f"{SUPABASE_URL}/rest/v1/posts?select={select}&status=eq.public"
           f"&order=created_at.desc&limit={int(limit)}")
    if ptype:
        url += f"&type=eq.{ptype}"
    rows = _request("GET", url)
    if not isinstance(rows, list):
        return []
    return [_normalize_post(p) for p in rows]


def my_posts():
    """拉取当前登录用户自己的全部作品（含私密 / 草稿）。"""
    session = current_session()
    if not session:
        return []
    select = "*,profiles:author_id(username,nickname,avatar,level)"
    url = (f"{SUPABASE_URL}/rest/v1/posts?select={select}"
           f"&author_id=eq.{session.get('user_id')}&order=created_at.desc")
    rows = _authed_request("GET", url)
    if not isinstance(rows, list):
        return []
    return [_normalize_post(p) for p in rows]


def _toggle(table, post_id):
    """点赞 / 收藏通用开关：已存在则删除，否则插入；返回切换后的状态（True=已赞/已藏）。"""
    session = current_session()
    if not session:
        raise RuntimeError("未登录社区账号")
    uid = session.get("user_id")
    existing = _authed_request(
        "GET",
        f"{SUPABASE_URL}/rest/v1/{table}?post_id=eq.{post_id}&user_id=eq.{uid}",
    )
    if isinstance(existing, list) and existing:
        _authed_request(
            "DELETE",
            f"{SUPABASE_URL}/rest/v1/{table}?post_id=eq.{post_id}&user_id=eq.{uid}",
        )
        return False
    _authed_request("POST", f"{SUPABASE_URL}/rest/v1/{table}",
                    {"post_id": post_id, "user_id": uid})
    return True


def toggle_like(post_id):
    """点赞开关，返回切换后是否已点赞。"""
    return _toggle("likes", post_id)


def toggle_fav(post_id):
    """收藏开关，返回切换后是否已收藏。"""
    return _toggle("favorites", post_id)


def _upload_image(file_path):
    """上传本地图片到 post-images 本人目录，返回公共 URL。"""
    with open(file_path, "rb") as f:
        raw = f.read()
    ext = os.path.splitext(file_path)[1].lstrip(".").lower() or "png"
    session = current_session()
    uid = session.get("user_id")
    path = f"{uid}/{int(time.time() * 1000)}.{ext}"
    # Storage 上传走原始字节，复用 REST 之外的直传
    req = urllib.request.Request(
        f"{SUPABASE_URL}/storage/v1/object/post-images/{path}",
        data=raw, headers=_headers(session.get("token")), method="POST",
    )
    with _opener().open(req, timeout=20) as resp:
        resp.read()
    return f"{SUPABASE_URL}/storage/v1/object/public/post-images/{path}"


def publish_post(title, body, ptype="artwork", tags=None, url="",
                 visibility="public", cover_path=None, images=None):
    """发布作品到社区；封面 / 图集可选本地文件。返回新作品 id。"""
    session = current_session()
    if not session:
        raise RuntimeError("未登录社区账号")
    cover = ""
    if cover_path and os.path.isfile(cover_path):
        cover = _upload_image(cover_path)
    image_urls = []
    for img in (images or []):
        if img and os.path.isfile(img):
            image_urls.append(_upload_image(img))
    payload = {
        "author_id": session.get("user_id"),
        "type": ptype, "title": title, "body": body, "url": url or None,
        "tags": tags or [], "status": visibility or "public",
        "cover": cover or None, "images": image_urls,
    }
    row = _authed_request("POST", f"{SUPABASE_URL}/rest/v1/posts", payload)
    return (row or {}).get("id")


def _rpc_silent(name, payload):
    """静默调用无返回值 RPC；失败不抛出，计数不能影响主流程。"""
    try:
        _request("POST", f"{SUPABASE_URL}/rest/v1/rpc/{name}", payload)
    except Exception:
        pass


def bump_downloads(post_id):
    """下载计数原子 +1；后端 RPC 未部署时静默忽略。"""
    if not post_id:
        return
    _rpc_silent("bump_post_downloads", {"p_id": post_id})


_MIN_FREE = 512 * 1024 ** 2   # 落盘盘剩余低于这个值就中止，别把系统盘写满
_MAX_BYTES = 512 * 1024 ** 2  # 社区文件（模板包/图片）不该超过 512 MB


def download_to(file_url, dest_path, post_id=None):
    """下载社区文件（模板包 / 图片）到本地路径；返回落盘路径。

    服务端没给 Content-Length 或给了假长度时，读循环理论上可能永不结束
    （历史上就因此把 %TEMP% 写满过）。所以这里同时卡两道闸：总字节上限，
    以及落盘盘剩余空间下限——任一触发就删掉半成品并报错。
    """
    if not file_url:
        raise RuntimeError("下载链接为空")
    import shutil
    folder = os.path.dirname(dest_path) or "."
    os.makedirs(folder, exist_ok=True)

    def _free():
        try:
            return shutil.disk_usage(folder).free
        except OSError:
            return None

    if (_free() or 0) < _MIN_FREE:
        raise RuntimeError("磁盘剩余空间不足 512 MB，已停止下载")

    written = 0
    try:
        # 外链图床常按 UA / Referer 做防盗链，裸 urllib 默认 UA 会被 403；
        # 带浏览器 UA 与本站 Referer，Supabase 公共桶不受影响。
        req = urllib.request.Request(
            file_url, method="GET",
            headers={"User-Agent": UA_CHROME,
                     "Referer": "https://steamcanvas.kz.ci/"})
        with _opener().open(req, timeout=30) as resp, open(dest_path, "wb") as f:
            while True:
                chunk = resp.read(1024 * 1024)
                if not chunk:
                    break
                written += len(chunk)
                if written > _MAX_BYTES:
                    raise RuntimeError("社区文件超过 512 MB，疑似下载异常，已中止")
                if written % (64 * 1024 * 1024) < len(chunk):
                    free = _free()
                    if free is not None and free < _MIN_FREE:
                        raise RuntimeError("磁盘剩余空间不足 512 MB，已停止下载")
                f.write(chunk)
    except BaseException:
        try:
            if os.path.exists(dest_path):
                os.remove(dest_path)
        except OSError:
            pass
        raise
    bump_downloads(post_id)
    return dest_path


# ----------------------------------------------------------------------------
# 评论 / 通知 / 私信（纯 HTTP，不碰 Qt 控件）
# ----------------------------------------------------------------------------
def _joined_profile(row, key):
    """取 Supabase 内联 join 出来的 profiles 行；缺失返回空 dict。"""
    prof = row.get(key)
    return prof if isinstance(prof, dict) else {}


def _normalize_comment(c):
    prof = _joined_profile(c, "profiles!author_id")
    return {
        "id": c.get("id"),
        "post_id": c.get("post_id"),
        "author_id": c.get("author_id"),
        "author": prof.get("nickname") or prof.get("username") or "guest",
        "avatar": prof.get("avatar") or "",
        "body": c.get("body") or "",
        "parent_id": c.get("parent_id"),
        "likes": c.get("likes") or 0,
        "created_at": c.get("created_at") or "",
    }


def list_comments(post_id):
    """拉取某作品的公开评论（无需登录）；按时间正序。返回归一化 dict 列表。"""
    if not post_id:
        return []
    select = "*,profiles!author_id(username,nickname,avatar)"
    rows = _request(
        "GET",
        f"{SUPABASE_URL}/rest/v1/comments?select={select}&post_id=eq.{post_id}"
        f"&order=created_at.asc",
    )
    if not isinstance(rows, list):
        return []
    return [_normalize_comment(c) for c in rows]


def add_comment(post_id, body, parent_id=None):
    """发表评论；需登录。返回新评论 id。"""
    session = current_session()
    if not session:
        raise RuntimeError("未登录社区账号")
    body = (body or "").strip()
    if not body:
        raise RuntimeError("评论内容不能为空")
    payload = {
        "post_id": post_id,
        "author_id": session.get("user_id"),
        "body": body,
        "parent_id": parent_id,
        "mentions": [],
    }
    row = _authed_request("POST", f"{SUPABASE_URL}/rest/v1/comments", payload)
    return (row or {}).get("id")


def _notif_action(n):
    t = n.get("type") or ""
    if t == "like":
        return i18n.t("notif.action.like")
    if t == "fav":
        return i18n.t("notif.action.fav")
    if t == "comment":
        return i18n.t("notif.action.reply" if n.get("body") else "notif.action.comment")
    if t == "mention":
        return i18n.t("notif.action.mention")
    if t == "follow":
        return i18n.t("notif.action.follow")
    if t == "msg":
        return i18n.t("notif.action.msg")
    return i18n.t("notif.action.fallback")


def _normalize_notification(n):
    prof = _joined_profile(n, "profiles!actor_id")
    post = n.get("posts") if isinstance(n.get("posts"), dict) else {}
    return {
        "id": n.get("id"),
        "actor_id": n.get("actor_id"),
        "actor": prof.get("nickname") or prof.get("username") or "guest",
        "avatar": prof.get("avatar") or "",
        "type": n.get("type") or "",
        "action": _notif_action(n),
        "post_title": post.get("title") or "",
        "body": n.get("body") or "",
        "post_id": n.get("post_id"),
        "read": bool(n.get("read")),
        "created_at": n.get("created_at") or "",
    }


def list_notifications(limit=50):
    """拉取当前用户收到的通知；需登录，按时间倒序。"""
    session = current_session()
    if not session:
        return []
    select = "*,profiles!actor_id(username,nickname,avatar,level),posts(title,cover)"
    rows = _authed_request(
        "GET",
        f"{SUPABASE_URL}/rest/v1/notifications?select={select}"
        f"&recipient_id=eq.{session.get('user_id')}"
        f"&order=created_at.desc&limit={int(limit)}",
    )
    if not isinstance(rows, list):
        return []
    return [_normalize_notification(n) for n in rows]


def mark_notifications_read():
    """把当前用户未读通知标记为已读；静默忽略失败。"""
    session = current_session()
    if not session:
        return
    try:
        _authed_request(
            "PATCH",
            f"{SUPABASE_URL}/rest/v1/notifications"
            f"?recipient_id=eq.{session.get('user_id')}&read=eq.false",
            {"read": True},
        )
    except Exception:
        pass


def _normalize_message(m, me):
    sender = _joined_profile(m, "profiles!sender_id")
    recip = _joined_profile(m, "profiles!recipient_id")
    mine = str(m.get("sender_id")) == str(me)
    other_id = m.get("recipient_id") if mine else m.get("sender_id")
    other_prof = recip if mine else sender
    return {
        "id": m.get("id"),
        "sender_id": m.get("sender_id"),
        "recipient_id": m.get("recipient_id"),
        "other_id": other_id,
        "other": other_prof.get("nickname") or other_prof.get("username") or "guest",
        "other_avatar": other_prof.get("avatar") or "",
        "body": m.get("body") or "",
        "mine": mine,
        "read": bool(m.get("read")),
        "recalled": bool(m.get("recalled")),
        "created_at": m.get("created_at") or "",
    }


def list_conversations():
    """拉取与我相关的会话，按对方聚合最近一条；需登录。"""
    session = current_session()
    if not session:
        return []
    me = session.get("user_id")
    select = ("id,sender_id,recipient_id,body,read,recalled,created_at,"
              "profiles!sender_id(username,nickname,avatar),"
              "profiles!recipient_id(username,nickname,avatar)")
    rows = _authed_request(
        "GET",
        f"{SUPABASE_URL}/rest/v1/messages?select={select}"
        f"&or=(sender_id.eq.{me},recipient_id.eq.{me})"
        f"&order=created_at.desc&limit=200",
    )
    if not isinstance(rows, list):
        return []
    latest = {}
    for m in rows:
        norm = _normalize_message(m, me)
        if norm["other_id"] and norm["other_id"] not in latest:
            latest[norm["other_id"]] = norm
    return list(latest.values())


def list_messages(other_id):
    """拉取与某用户的对话；需登录，按时间正序。"""
    session = current_session()
    if not session or not other_id:
        return []
    me = session.get("user_id")
    select = "*,profiles!sender_id(username,nickname,avatar)"
    rows = _authed_request(
        "GET",
        f"{SUPABASE_URL}/rest/v1/messages?select={select}"
        f"&or=(sender_id.eq.{me},recipient_id.eq.{me})"
        f"&order=created_at.asc&limit=200",
    )
    if not isinstance(rows, list):
        return []
    return [_normalize_message(m, me) for m in rows
            if str(m.get("sender_id")) == str(other_id)
            or str(m.get("recipient_id")) == str(other_id)]


def send_message(other_id, body):
    """发送私信并给对方写一条 msg 通知；需登录。"""
    session = current_session()
    if not session:
        raise RuntimeError("未登录社区账号")
    body = (body or "").strip()
    if not body:
        raise RuntimeError("消息内容不能为空")
    if not other_id:
        raise RuntimeError("缺少对话对象")
    _authed_request("POST", f"{SUPABASE_URL}/rest/v1/messages",
                    {"sender_id": session.get("user_id"),
                     "recipient_id": other_id, "body": body})
    # 与官网一致：发私信同时给对方写一条 msg 通知；失败不阻断发送结果。
    try:
        _authed_request("POST", f"{SUPABASE_URL}/rest/v1/notifications",
                        {"recipient_id": other_id, "actor_id": session.get("user_id"),
                         "type": "msg", "post_id": None, "comment_id": None,
                         "body": body})
    except Exception:
        pass


def mark_chat_read(other_id):
    """把发给我的、来自对方的未读消息标记已读；静默忽略失败。"""
    session = current_session()
    if not session or not other_id:
        return
    try:
        _authed_request(
            "PATCH",
            f"{SUPABASE_URL}/rest/v1/messages"
            f"?recipient_id=eq.{session.get('user_id')}&sender_id=eq.{other_id}&read=eq.false",
            {"read": True},
        )
    except Exception:
        pass
