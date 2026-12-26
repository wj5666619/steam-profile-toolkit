"""更新清单的读取与就绪判断。

不负责：不执行替换。
调用方：app.shell、ui.dialogs"""

import json
import os

from wj5666619.common.paths import update_config_path

# 版本清单地址：GitHub Release 的固定链接。路径里的 latest 指向最新「正式版」
# （自动跳过 draft 和 prerelease），地址本身永不变 —— 以后发版只换文件内容。
DEFAULT_CHECK_URL = (
    "https://github.com/wj5666619/steam-profile-toolkit/releases/latest/download/version.json")
DEFAULT_RELEASE_PAGE = "https://github.com/wj5666619/steam-profile-toolkit/releases"

# 旧版本写进 data/update.json 的地址。升级只换 exe、不碰 data/，
# 所以老用户的配置里仍是这些 —— 不迁移的话他们永远查不到新版
# （raw.githubusercontent 在国内常年不通，表现为「静默失败」）。
LEGACY_CHECK_URLS = (
    "https://raw.githubusercontent.com/wj5666619/steam-profile-toolkit/main/version.json",
    "https://gitee.com/你的用户名/你的仓库/raw/master/version.json",
)

# 占位片段：含这段就当作「还没配置」，启动检查直接跳过
UPDATE_URL_PLACEHOLDER = "https://gitee.com/你的用户名/你的仓库/raw/master/version.json"

# GitHub 资源加速前缀：直连排第一（能直连的用户最快），其后依次是国内常用镜像。
# 仅对 GitHub 域名生效；用户自配的 Gitee 等其它直链不套镜像，避免重复拼接。
MIRROR_PREFIXES = (
    "https://ghfast.top/",
    "https://gh-proxy.com/",
    "https://ghproxy.net/",
    "https://gh-proxy.net/",
)

_GITHUB_HOSTS = ("github.com", "raw.githubusercontent.com", "githubusercontent.com")


def _is_github_url(url):
    u = url.lower()
    return any(h in u for h in _GITHUB_HOSTS)


# 兜底清单：Release 未把 version.json 作为资产上传时，回退 main 分支 raw 源。
RAW_MAIN_CHECK_URL = (
    "https://raw.githubusercontent.com/wj5666619/steam-profile-toolkit/main/version.json"
)


def check_candidate_urls(url):
    """检查更新清单候选：配置源（直连 + 镜像）在前，main 分支 raw 兜底在后，去重。

    配置源非法/为空时只返回兜底源。与下载候选分开：检查清单允许退回到 main
    分支那份，下载可执行包仍只认清单里给的直链。
    """
    primary = candidate_urls(url)
    fallback = candidate_urls(RAW_MAIN_CHECK_URL)
    out = []
    for u in primary + fallback:
        if u and u not in out:
            out.append(u)
    return out


def candidate_urls(url):
    """生成检查/下载的候选地址：直连优先，连接失败再依次走加速镜像。

    已带镜像前缀、或非 GitHub 地址，原样返回单条，避免重复套前缀。
    返回空列表表示地址无效。
    """
    url = str(url or "").strip()
    if not url.startswith(("http://", "https://")):
        return []
    if not _is_github_url(url):
        return [url]
    for prefix in MIRROR_PREFIXES:
        if url.startswith(prefix):
            return [url]
    return [url] + [prefix + url for prefix in MIRROR_PREFIXES]


def update_sources(info):
    """从版本清单解析有序下载源，返回 [(label, url), ...]。

    主源 ``download_url``（官网）在前，次源 ``github_download_url``（GitHub）在后；
    只保留合法 http/https 地址。纯函数、不联网不碰 Qt，便于离线单测。
    缺次源字段时自然退化为单源。
    """
    info = info or {}
    pairs = (
        ("site", str(info.get("download_url") or "").strip()),
        ("github", str(info.get("github_download_url") or "").strip()),
    )
    return [(label, url) for label, url in pairs
            if url.startswith(("http://", "https://"))]


def source_url(info, label):
    """按源标识取对应清单直链；非法或缺失返回空串。"""
    for label_, url in update_sources(info):
        if label_ == label:
            return url
    return ""


def _write(path, cfg):
    """写回配置文件；失败静默（目录只读等情况不该影响启动）。原子写，避免半截 JSON。"""
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except Exception:
        pass


def _migrate(cfg):
    """把旧地址换成新的默认地址。返回是否有改动。

    只认 LEGACY_CHECK_URLS 里列出的那几个；用户自己填的地址不动。
    """
    url = str(cfg.get("check_url") or "").strip()
    if url not in LEGACY_CHECK_URLS:
        return False
    cfg["check_url"] = DEFAULT_CHECK_URL
    page = str(cfg.get("release_page") or "").strip()
    if not page or "gitee.com" in page:
        cfg["release_page"] = DEFAULT_RELEASE_PAGE
    return True


def load_update_config():
    """读取更新配置；首次运行写入默认配置。永不抛异常。"""
    path = update_config_path()
    cfg = {"check_url": DEFAULT_CHECK_URL, "release_page": DEFAULT_RELEASE_PAGE}
    if not os.path.exists(path):
        _write(path, cfg)
        return cfg
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            cfg.update({k: data[k] for k in cfg if k in data})
    except Exception:
        return cfg
    # 老用户的旧地址在这里被换掉并立刻落盘，下次启动不再重复判断
    if _migrate(cfg):
        _write(path, cfg)
    return cfg


def update_config_ready(cfg=None):
    """是否配置了真实可用的检查地址。"""
    cfg = cfg or load_update_config()
    url = str(cfg.get("check_url", "")).strip()
    return bool(url) and "你的用户名" not in url and url.startswith(("http://", "https://"))
