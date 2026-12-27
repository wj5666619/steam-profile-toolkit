"""官网社区账号：Supabase 登录、拉取头像并缓存到本机。

不负责：不碰 Qt 控件、不弹界面。会话凭据存 common.preference，头像图存 data/resource。
调用方：ui.dialogs.settings
"""
import io
import json
import os
import urllib.error
import urllib.request

from PIL import Image

from wj5666619.common import preference
from wj5666619.common.net import describe, proxies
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
        with _opener().open(url, timeout=20) as resp:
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
        if e.code == 400 and "credential" in (detail or "").lower():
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
