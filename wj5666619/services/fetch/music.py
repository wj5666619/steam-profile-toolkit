"""网易云/QQ 音乐封面解析。

不负责：不下载。
调用方：ui.pages.fetch_page"""

import re

from wj5666619.common.net import UA_CHROME
from wj5666619.common.net import UA_MOBILE
from wj5666619.common.net import describe



def resolve_netease_cover(raw):
    """把网易云音乐链接解析成专辑封面原图直链。

    网易云封面没有固定 URL，嵌在歌曲页的
    <div class="u-cover u-cover-6 f-fl"><img ... data-src="真实封面地址">
    里：data-src 是原图，src 只是 130×130 缩略图。所以先抓页面 HTML，
    再从这个 div 里取 data-src。不是网易云链接时返回 None 交给普通流程。
    """
    import urllib.parse
    import urllib.request
    s = (raw or "").strip()
    parsed = urllib.parse.urlparse(s)
    host = (parsed.hostname or "").lower()
    if host not in ("music.163.com", "m.music.163.com", "y.music.163.com"):
        return None
    # 只处理音乐内容页（song/album/artist/playlist/mv/disc），不碰 /api/ 接口
    route = parsed.path + " " + (parsed.fragment or "")
    if not re.search(r"/(song|album|artist|playlist|mv|disc)\b", route):
        return None
    req = urllib.request.Request(s, headers={"User-Agent": UA_CHROME})
    try:
        html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    except Exception as e:
        # 原始异常只说明「urlopen 失败」，看不出是不是本机代理没起；
        # describe() 会把 10061 这类码翻译成可照着处理的句子
        raise RuntimeError("网易云页面打不开（" + describe(e) + "）") from e
    # 优先取 u-cover-6 块里的 data-src（歌曲页专辑封面）
    m = re.search(r'u-cover-6[^>]*>\s*<img[^>]*?data-src="([^"]+)"', html)
    cover = m.group(1) if m else ""
    if not cover:
        # 兜底：页面里第一个来自 126.net 的封面 data-src
        m = re.search(r'data-src="(https?://p\d+\.music\.126\.net/[^"]+\.(?:jpg|jpeg|png|webp))"',
                      html, re.I)
        cover = m.group(1) if m else ""
    if not cover:
        raise RuntimeError("网易云页面里没找到封面 data-src")
    if cover.startswith("//"):
        cover = "https:" + cover
    return cover




def resolve_qqmusic_cover(raw):
    """把 QQ 音乐分享/歌曲链接解析成专辑封面原图直链。

    QQ 音乐封面 URL 不固定，两种页面结构：
      · PC 歌曲页：<span class="data__cover" id="logo"><img class="data__photo" src="封面">
      · 分享/移动页（会 302 到 i2.y.qq.com 的 JS 播放页）：封面包在页面 JSON 里，
        形如 https://y.qq.com/music/photo_new/T002R500x500M000...jpg
    两种都尝试，优先 data__cover 的 src。偶发连接断开，做几次重试。
    """
    import urllib.parse
    import urllib.request
    import time
    s = (raw or "").strip()
    parsed = urllib.parse.urlparse(s)
    host = (parsed.hostname or "").lower()
    # 分享短链形如 c6.y.qq.com / c.y.qq.com，播放页是 i2.y.qq.com：统一按后缀识别
    if host != "y.qq.com" and not host.endswith(".y.qq.com"):
        return None
    req = urllib.request.Request(s, headers={"User-Agent": UA_MOBILE})
    html = ""
    last = None
    for _ in range(4):
        try:
            html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
            break
        except Exception as e:
            last = e          # 留最后一次的原始异常，别在重试里把它丢掉
            time.sleep(0.8)
    if not html:
        # 原来统一抛「页面打不开」，把 10061 之类的真实原因吞了 ——
        # 用户看到的日志无法区分「站点挂了」和「本机代理端口没在监听」
        detail = describe(last) if last is not None else "页面返回为空"
        raise RuntimeError("QQ 音乐页面打不开（" + detail + "）") from last
    cover = ""
    # ① PC 歌曲页：<span class="data__cover"...><img class="data__photo" src="...">
    m = re.search(r'data__cover[^>]*>\s*<img[^>]*?src="([^"]+)"', html)
    if m:
        cover = m.group(1)
    if not cover:
        # ② 分享/移动页 JSON 里的 photo_new 封面（可能把 / 转成 \u002F）
        plain = re.search(r'https?://y\.qq\.com/music/photo_new/[^"\\?\s]+\.(?:jpg|png|jpeg)',
                          html, re.I)
        if plain:
            cover = plain.group(0)
        else:
            esc = re.search(
                r'https?:\\u002F\\u002Fy\.qq\.com\\u002Fmusic\\u002Fphoto_new\\u002F[^"\\?\s]+?\.(?:jpg|png|jpeg)',
                html, re.I)
            if esc:
                cover = esc.group(0).replace("\\u002F", "/")
    if not cover:
        raise RuntimeError("QQ 音乐页面里没找到封面 src")
    if cover.startswith("//"):
        cover = "https:" + cover
    return cover
