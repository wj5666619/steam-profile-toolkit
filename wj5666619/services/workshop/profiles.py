"""浏览器专用 profile 与登录凭证的本机持久化。

不负责：不启动浏览器、不做登录等待（属上传器 / 任务层）。
调用方：services.workshop.uploaders、ui.widgets.steam_login
"""
import contextlib
import json
import re
import shutil
from pathlib import Path

from wj5666619.common.paths import steam_browser_root

_ACCOUNT_FILE = "steamcanvas-account.json"
_ACCOUNT_TMP = "steamcanvas-account.tmp"
_OWNER_MARK = ".steamcanvas"
_STEAMID_RE = re.compile(r"[0-9]{17}")

_BROWSER_DIRS = {"chrome": "Chrome", "edge": "Edge"}

_CACHE_DIRS = ("ShaderCache", "GrShaderCache", "GraphiteDawnCache")
_DEFAULT_CACHE_DIRS = ("Cache", "Code Cache", "GPUCache", "Media Cache",
                       "DawnGraphiteCache", "DawnWebGPUCache")
# 浏览器退出后残留的调试端口文件；下次 CDP 加载扩展前必须清掉，
# 否则会先读到旧端口，连到已退出的实例。
_DEVTOOLS_PORT_FILE = "DevToolsActivePort"


def directory(browser):
    """某浏览器专用 profile 目录（Chrome / Edge 分目录）。"""
    name = _BROWSER_DIRS.get(str(browser).lower())
    if name is None:
        raise RuntimeError("不支持的浏览器：" + str(browser))
    return steam_browser_root() / name


def _linked(path):
    """目录是否符号链接 / junction（避免误删用户目录）。"""
    return path.is_symlink() or path.is_junction()


def account(browser):
    """读取已保存的登录凭证 dict（{id, name}）；缺失或无效返回 None。"""
    folder = directory(browser)
    try:
        if _linked(folder) or _linked(folder.parent):
            return None
        data = json.loads((folder / _ACCOUNT_FILE).read_bytes())
        if isinstance(data, dict) and _STEAMID_RE.fullmatch(str(data.get("id"))) \
                and isinstance(data.get("name"), str):
            return data
    except (OSError, ValueError, TypeError):
        return None
    return None


def save(folder, identity):
    """原子写账号凭证：先落 .tmp 再 replace，并写归属标记。"""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / _OWNER_MARK).touch()
    tmp = folder / _ACCOUNT_TMP
    tmp.write_text(json.dumps(identity), encoding="utf8")
    tmp.replace(folder / _ACCOUNT_FILE)


def trim(folder):
    """清理 profile 内可再生的缓存目录，不动登录态。"""
    folder = Path(folder)
    if _linked(folder):
        return
    for parent, names in ((folder, _CACHE_DIRS),
                           (folder / "Default", _DEFAULT_CACHE_DIRS)):
        if _linked(parent):
            continue
        for name in names:
            target = parent / name
            if not _linked(target):
                shutil.rmtree(target, ignore_errors=True)
    # 残留调试端口文件不属登录态，一并清掉，避免下次 CDP 读到旧端口
    port_file = folder / _DEVTOOLS_PORT_FILE
    if not _linked(port_file):
        port_file.unlink(missing_ok=True)


@contextlib.contextmanager
def exclusive(browser):
    """单实例锁：同一浏览器同时只允许一个登录 / 更新任务。"""
    import msvcrt
    folder = directory(browser)
    folder.parent.mkdir(parents=True, exist_ok=True)
    if _linked(folder.parent) or _linked(folder):
        raise RuntimeError("专用浏览器目录异常，已停止操作。")
    lock = folder.with_suffix(".lock").open("a+b")
    try:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as e:
            raise RuntimeError("此浏览器的 Steam 登录正在使用，请先结束其他任务。") from e
        yield folder
    finally:
        lock.close()


def discard(folder):
    """删除专用 profile 与凭证；先校验归属标记，防止误删。"""
    folder = Path(folder)
    if not (folder / _OWNER_MARK).is_file():
        raise RuntimeError("无法确认专用目录归属，已保留原文件。")
    (folder / _ACCOUNT_FILE).unlink(missing_ok=True)
    try:
        shutil.rmtree(folder)
    except OSError:
        if folder.exists():
            (folder / _OWNER_MARK).touch()
        raise


def discard_unconfirmed(folder):
    """还没保存账号凭证时清理未确认的临时 profile；已有凭证则保留。"""
    folder = Path(folder)
    if (folder / _ACCOUNT_FILE).exists():
        return
    try:
        discard(folder)
    except (OSError, RuntimeError):
        pass


def forget(browser):
    """加锁后清除某浏览器的本机登录与缓存。"""
    with exclusive(browser) as folder:
        if folder.exists():
            discard(folder)


def configure(options, folder):
    """给 selenium options 套用专用 profile 与精简缓存 / 同步参数。"""
    options.add_argument(f"--user-data-dir={folder}")
    options.add_argument("--profile-directory=Default")
    options.add_argument("--disk-cache-size=1048576")
    options.add_argument("--media-cache-size=1048576")
    options.add_argument("--disable-background-mode")
    options.add_argument("--disable-sync")
    options.add_experimental_option("prefs", {
        "credentials_enable_service": False,
        "profile.password_manager_enabled": False,
        "autofill.profile_enabled": False,
    })


_IDENTITY_JS = """
        if (location.origin !== 'https://steamcommunity.com' || !window.g_steamID ||
            String(window.g_rgProfileData?.steamid) !== String(window.g_steamID)) return null;
        return [String(window.g_steamID), document.querySelector('.actual_persona_name')?.textContent || ''];
    """


def identify(driver):
    """从已登录页面读 {id, name}；不在 Steam 页或缺少 steamid 返回 None。"""
    info = driver.execute_script(_IDENTITY_JS)
    if not info or not _STEAMID_RE.fullmatch(str(info[0])):
        return None
    return {"id": info[0], "name": " ".join(str(info[1]).split())[:40] or None}
