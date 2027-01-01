"""网络错误的可读化 + 代理状态探测。

不负责：不发起业务请求、不解析页面、不下载文件。
调用方：services.fetch.music、jobs.fetch_job、app.diagnostics

存在的理由：WinError 10061（连接被拒）在日志里只表现为一行 `<urlopen error
[WinError 10061] 由于目标计算机积极拒绝，无法连接。>`，看不出是「站点挂了」
还是「本机代理端口没在监听」。同一个异常在不同机器上是两类完全不搭界的故障，
所以把「判断 + 解释」收在一处，调用方只负责把 describe() 的结果打进日志。

三组 UA 刻意不统一成同一个串：站点会按 UA 平台 / 移动特征返回不同页面结构，
改一个字符就可能让网易云从「原图」变成「缩略图」。只允许随稳定通道刷新
Chrome 大版本号，平台骨架（Windows NT 10.0 / AppleWebKit / Safari）不动。
"""

import errno
import socket
import ssl
import sys
import urllib.error
import urllib.request

from wj5666619.common.preference import get_pref

# 下载素材用（原 fetch_job 的字面量，保持一致）
UA_DESKTOP = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
# 抓网易云歌曲页：完整桌面 Chrome UA（版本对齐本机/当前稳定通道）
UA_CHROME = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
             "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36")
# 抓 QQ 音乐：移动页结构更稳定（PC 页大量内容由 JS 渲染）
UA_MOBILE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like "
             "Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1")

# Windows 的 WSAECONNREFUSED=10061、WSAECONNRESET=10054 在 POSIX errno 里没有对应值
_REFUSED_WINERRORS = {10051, 10061}


def _chain(exc):
    """展开 URLError.reason / __cause__ 链，逐层检查。

    urlopen 抛的是 URLError，真正的 socket 错误藏在 .reason 里；自己的包装
    代码抛 RuntimeError 时，原始异常在 __cause__。两种都要能看穿。
    """
    seen = set()
    cur = exc
    while cur is not None and id(cur) not in seen:
        yield cur
        seen.add(id(cur))
        nxt = getattr(cur, "reason", None)
        if not isinstance(nxt, BaseException):
            nxt = getattr(cur, "__cause__", None)
        cur = nxt if isinstance(nxt, BaseException) else None


def is_refused(exc):
    """是否为「连接被拒」——目标地址没有程序在监听。"""
    for e in _chain(exc):
        if isinstance(e, ConnectionRefusedError):
            return True
        if getattr(e, "winerror", None) in _REFUSED_WINERRORS:
            return True
        if getattr(e, "errno", None) == errno.ECONNREFUSED:
            return True
        args = getattr(e, "args", ())
        if args and isinstance(args[0], int) and args[0] in _REFUSED_WINERRORS:
            return True
    return False


def is_timeout(exc):
    """是否为连接/读取超时。"""
    for e in _chain(exc):
        if isinstance(e, (TimeoutError, socket.timeout)):
            return True
    return False


def _is_missing_file(exc):
    """WinError 2 / FileNotFoundError：可执行程序或输入文件找不到。"""
    for e in _chain(exc):
        if isinstance(e, FileNotFoundError):
            return True
        if getattr(e, "winerror", None) == 2:
            return True
    return False


def _is_ssl_handshake(exc):
    """TLS 握手被对端/中间设备拒绝（SSLV3_ALERT_HANDSHAKE_FAILURE 等）。"""
    return any(isinstance(e, ssl.SSLError) for e in _chain(exc))


def proxies():
    """Python 实际会采用的代理配置。

    优先用设置里手动填写的代理（留空回退环境变量 + Windows 系统代理）。
    回退路径取的是 urllib 自己的判定结果，而不是另写一套读法——日志里显示的
    代理必须和真正发请求时用的是同一个，否则又会变成「看着对、实际不对」。
    """
    manual = str(get_pref("manual_proxy", "") or "").strip()
    if manual:
        if "://" not in manual:
            manual = "http://" + manual
        return {"http": manual, "https": manual}
    try:
        return urllib.request.getproxies()
    except Exception:
        return {}


def browser_proxy_server():
    """供 Selenium 启动浏览器使用的 ``--proxy-server`` 值；无代理返回空串。

    Chrome/Edge 不读 urllib 的系统/环境代理，必须显式传参；这里复用 proxies() 的
    同一套判定（手动偏好 → 环境变量 → 系统代理），避免「Python 走代理、浏览器裸连」
    导致 Steam 社区在国内直连超时。协议前缀（http/socks5）原样透传给浏览器。
    """
    p = proxies()
    raw = ""
    for key in ("https", "http", "all"):
        if p.get(key):
            raw = str(p[key]).strip()
            break
    if not raw:
        return ""
    if "://" in raw:
        return raw
    return "http://" + raw


def registry_proxy():
    """Windows 系统代理原始设置：(ProxyEnable, ProxyServer)；非 Windows 返回 (None, None)。

    单独读注册表是为了区分一种常见状态：开关已关（ProxyEnable=0），但
    ProxyServer 还留着 127.0.0.1:7890 这类残值。此时 Python 不会用代理，
    可一旦代理软件被重新拉起、开关又被打开，问题立刻复现。
    """
    if sys.platform != "win32":
        return (None, None)
    try:
        import winreg
    except ImportError:
        return (None, None)
    key = r"Software\Microsoft\Windows\CurrentVersion\Internet Settings"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as k:
            def read(name):
                try:
                    return winreg.QueryValueEx(k, name)[0]
                except OSError:
                    return None
            return (read("ProxyEnable"), read("ProxyServer"))
    except OSError:
        return (None, None)


def proxy_entry():
    """当前生效的代理条目（形如 http://127.0.0.1:7890），没有则返回空串。"""
    p = proxies()
    for key in ("https", "http", "all"):
        val = p.get(key)
        if val:
            return str(val)
    return ""


def proxy_summary():
    """一行描述代理状态，供自检与日志使用。"""
    entry = proxy_entry()
    enable, server = registry_proxy()
    parts = ["生效: " + (entry or "无（直连）")]
    if sys.platform == "win32":
        parts.append(f"注册表开关: {enable}")
        if server:
            parts.append(f"注册表配置: {server}" + ("" if enable else "（开关已关，未生效）"))
    return " | ".join(parts)


def describe(exc):
    """把网络异常转成一句能直接贴进日志、也能直接照着处理的话。

    已知的异常类型走专门的分支，其余原样返回 str(exc)——不吞信息。
    """
    if is_refused(exc):
        msg = "连接被拒（10061 / ECONNREFUSED）：本机拒绝了这个连接"
        entry = proxy_entry()
        if entry:
            # 最常见：系统代理开着，但代理内核没跑/端口被占
            msg += f"；当前生效的代理是 {entry}，该端口没有程序监听，请启动代理软件或关闭系统代理后重试"
        else:
            enable, server = registry_proxy()
            if server and not enable:
                msg += f"；系统代理开关已关，但残留配置 {server}，请确认代理软件确实已退出"
            else:
                msg += "；目标端口没有程序在监听（站点宕机或本机防火墙拦截）"
        return msg
    if is_timeout(exc):
        return "连接超时（等待响应超时）：网络不可达，或被防火墙/代理丢弃了请求"
    if _is_missing_file(exc):
        return "找不到程序或文件（WinError 2）：可能是 ffmpeg 等组件缺失，或输入文件已被移动/删除"
    if _is_ssl_handshake(exc):
        return "TLS/SSL 握手失败：代理或网络拦截了加密连接，请关闭或更换代理后重试"
    if isinstance(exc, urllib.error.HTTPError):
        return f"HTTP {exc.code} {exc.reason}"
    text = str(exc).strip()
    return text or type(exc).__name__
