"""Parse website actions and stream only supported sources."""

import hashlib
import json
import re
import ssl
import zipfile
from contextlib import contextmanager
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, parse_qs
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler, Request

from wj5666619.common.net import UA_CHROME

LOCAL = "http://127.0.0.1:5173/local-template/"
MEDIA = re.compile(
    r"https://shared\.(?:akamai|fastly)\.steamstatic\.com/community_assets/images/items/([0-9]{1,10})/[a-zA-Z0-9_-]{1,256}\.(jpg|jpeg|png|webp|gif|webm|mp4)",
    re.I,
)
ECON = re.compile(
    r"https://community\.(?:akamai|fastly)\.steamstatic\.com/economy/image/[\w-]{32,512}",
    re.ASCII,
)
TICKET_RE = re.compile(r"[a-f0-9]{32}")
LOCAL_HOSTS = {"127.0.0.1", "localhost"}
LOCAL_PORTS = {5173, 8135}


def _is_loopback(url):
    """本地开发中转只允许 5173/8135，避免被诱导访问任意本机端口。"""
    try:
        u = urlsplit(url)
        return (
            u.scheme == "http"
            and (u.hostname or "").lower() in LOCAL_HOSTS
            and (u.port or 80) in LOCAL_PORTS
        )
    except ValueError:
        return False


def _valid_base(base):
    """作品包来源：线上只收 HTTPS；本地只收开发服务那两个端口。"""
    try:
        u = urlsplit(base)
    except ValueError:
        return False
    if u.username or u.password or u.query or u.fragment:
        return False
    if u.scheme == "https" and u.hostname:
        return True
    return _is_loopback(base)


def parse_link(link):
    if len(link) > 4096 or any(ord(c) < 32 for c in link):
        raise ValueError("无效的联动链接")
    u = urlsplit(link)
    if u.scheme != "wj5666619" or u.path not in ("", "/") or u.fragment:
        raise ValueError("不支持此链接")
    q = parse_qs(u.query, strict_parsing=True, max_num_fields=4)
    if any(len(v) != 1 for v in q.values()):
        raise ValueError("联动参数重复")
    if u.netloc == "template":
        token = q.get("ticket", [""])[0]
        if re.fullmatch("[a-f0-9]{32}", token):
            return LOCAL + token, "wj5666619"
    if u.netloc == "import":
        # 网站作品包：协议只带 ticket/类型/来源根地址，大文件客户端自己下。
        ticket = q.get("ticket", [""])[0]
        kind = q.get("kind", [""])[0]
        base = q.get("base", [""])[0]
        if (
            kind in ("workshop", "guide", "art")
            and TICKET_RE.fullmatch(ticket)
            and _valid_base(base)
        ):
            return (
                base.rstrip("/") + "/api/import-package/" + ticket + ".zip",
                kind,
            )
    if u.netloc == "crop":
        url = q.get("url", [""])[0]
        match = MEDIA.fullmatch(url)
        if match and q.get("appid", [match[1]])[0] == match[1]:
            return url, match[2].lower()
        if ECON.fullmatch(url):
            return url, "image"
    raise ValueError("无法识别网页联动链接，请刷新 SteamCanvas 网页后重试")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


@contextmanager
def open_background(url, agent, timeout):
    """只处理已知 Steam 背景地址，限制兼容重试的范围，不跟随跳转。"""
    if not (MEDIA.fullmatch(url) or ECON.fullmatch(url)):
        raise ValueError("不支持的 Steam 背景地址")
    client = build_opener(NoRedirect())
    headers = {"User-Agent": agent}
    # 直连环境里部分加速器会拦截 steamstatic 并返回缺少 AKI 的证书，
    # 或重定向到国内节点。只用固定备用主机和原始路径，所有连接保持严格校验。
    fallback = ("https://shared.st.dl.eccdnx.com" if MEDIA.fullmatch(url)
                else "https://steamcommunity-a.akamaihd.net") + urlsplit(url).path
    try:
        response = client.open(Request(url, headers=headers), timeout=timeout)
    except URLError as error:
        redirected = isinstance(error, HTTPError) and error.code in (301, 302, 303, 307, 308)
        if redirected:
            error.close()
        if not redirected and not isinstance(error.reason, ssl.SSLCertVerificationError):
            raise
        response = client.open(Request(fallback, headers=headers), timeout=timeout)
    with response:
        yield response


def check_background(url, path):
    """Steam 部分文件以内容 SHA-1 命名，核对原始字节后再交给客户端。"""
    if not MEDIA.fullmatch(url):
        return
    expected = url.rsplit("/", 1)[1].split(".")[0].lower()
    if re.fullmatch("[a-f0-9]{40}", expected):
        with open(path, "rb") as stream:
            if hashlib.file_digest(stream, "sha1").hexdigest() != expected:
                raise ValueError("Steam 背景文件校验失败，请检查网络或加速器后重试")


def download(url, kind, path, report, cancelled):
    requested = kind
    is_package = requested in ("workshop", "guide", "art")
    local = requested == "wj5666619" or _is_loopback(url)
    background = not local and not is_package and (MEDIA.fullmatch(url) or ECON.fullmatch(url))
    # 作品包最多 5 张、每张网页端限制 20MB，给一点余量到 120MB。
    limit = (120 * 1024**2 if is_package else
             20 * 1024**2 if local else 150 * 1024**2)
    if background:
        source = open_background(url, UA_CHROME, 18)
    else:
        client = build_opener(ProxyHandler({}) if local else ProxyHandler(), NoRedirect())
        source = client.open(Request(url, headers={"User-Agent": UA_CHROME}), timeout=18)
    with source as r:
        total = int(r.headers.get("Content-Length", 0))
        if total > limit:
            raise ValueError("文件过大")
        if requested == "image":
            kind = {
                "image/jpeg": "jpg",
                "image/png": "png",
                "image/webp": "webp",
                "image/gif": "gif",
            }.get(r.headers.get_content_type())
            if not kind:
                raise ValueError("背景格式不受支持")
        suffix = ".zip" if is_package else "." + kind
        target = path.with_suffix(suffix)
        size = 0
        with target.open("wb") as out:
            while True:
                if cancelled():
                    raise InterruptedError()
                chunk = r.read(131072)
                if not chunk:
                    break
                size += len(chunk)
                if size > limit:
                    raise ValueError("文件过大")
                out.write(chunk)
                report(size, total)
        if not size or (total and size != total):
            raise ValueError("下载不完整")
        if background:
            check_background(url, target)
        return target


FORMATS = {
    "wj5666619-workshop-import": ("workshop", 5, 5),   # kind, 最多张数, 单张MB上限
    "wj5666619-guide-import": ("guide", 1, 2),          # 指南只 1 张、Steam 限 2MB
    "wj5666619-art-import": ("art", 5, 5),              # 艺术/精选艺术：最多 5 张切片图
}


def unpack_workshop(path, folder):
    """
    解包网站作品包（创意工坊 / 指南），返回本地图片/GIF 路径与清单。

    这里用 ZIP_STORED 归档包，不做二次压缩；解压基本就是写文件，
    实际耗时远小于下载。顺手做路径穿越、张数与 Steam 上传上限校验。
    """
    base = Path(folder)
    out_dir = base / (Path(path).stem + "-files")
    out_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path) as z:
        if "manifest.json" not in z.namelist():
            raise ValueError("作品包缺少 manifest.json")
        try:
            manifest = json.loads(z.read("manifest.json").decode("utf-8"))
        except Exception as e:
            raise ValueError("作品包清单损坏") from e
        spec = FORMATS.get(manifest.get("format"))
        if not spec:
            raise ValueError("不是 SteamCanvas 作品包")
        want_kind, max_files, max_mb = spec
        if manifest.get("kind") != want_kind:
            raise ValueError("作品包类型与清单不符")
        files = manifest.get("files")
        if not isinstance(files, list) or not 1 <= len(files) <= max_files:
            raise ValueError("作品包内图片数量无效")

        paths = []
        from PIL import Image

        for entry in files:
            if not isinstance(entry, str):
                raise ValueError("作品包清单格式错误")
            rel = Path(entry)
            if rel.is_absolute() or len(rel.parts) != 1 or rel.name in (".", ".."):
                raise ValueError("作品包内存在非法路径")
            data = z.read(entry)
            if not data or len(data) > max_mb * 1024**2:
                raise ValueError(f"作品包内文件超过 {max_mb}MB，无法上传到 Steam")
            target = out_dir / rel.name
            target.write_bytes(data)
            try:
                with Image.open(target) as image:
                    image.verify()
            except Exception as e:
                raise ValueError("作品包内有图片打不开：" + rel.name) from e
            paths.append(str(target))
        return paths, manifest
