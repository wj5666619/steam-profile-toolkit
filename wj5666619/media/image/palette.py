"""配色提取：从图片提取主色并生成色卡图（纯 Pillow）。

不碰 Qt、不调 ffmpeg；调用方：作图坊配色提取工具 widget。
"""
from PIL import Image, ImageDraw, ImageFont

from wj5666619.common.paths import resource_path

_FONT_CANDIDATES = ("msyh.ttc", "simhei.ttf", "simsun.ttc")


def _load_font(size):
    deco = resource_path("data/resource/fonts/ShanHaiXiaRiYanHuoW-2.ttf")
    for face in (*_FONT_CANDIDATES, deco):
        if not face:
            continue
        try:
            return ImageFont.truetype(face, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def hex_of(rgb):
    return "#%02x%02x%02x" % tuple(int(v) for v in rgb[:3])


def extract_colors(im, count=6, sample=80):
    """按出现频次提取前 count 个主色，返回 [(r,g,b), ...]。"""
    small = im.convert("RGB").resize((sample, sample), Image.Resampling.BILINEAR)
    colors = max(count * 2, 8)
    q = small.quantize(colors=colors, method=Image.MEDIANCUT)
    pal = q.getpalette()
    counted = q.getcolors(maxcolors=colors) or []
    counted.sort(reverse=True)
    result = []
    for _n, idx in counted[:count]:
        result.append(tuple(pal[idx * 3:idx * 3 + 3]))
    return result


def make_swatch(colors, *, swatch=90, gap=12, label_h=26,
                bg=(18, 26, 36, 255)):
    """把主色排成一行色块色卡（下方标注 HEX），返回 RGBA Image。"""
    n = len(colors)
    if n == 0:
        raise ValueError("没有可提取的颜色")
    width = n * swatch + (n + 1) * gap
    height = swatch + label_h + 2 * gap
    out = Image.new("RGBA", (width, height), bg)
    draw = ImageDraw.Draw(out)
    font = _load_font(13)
    for i, (r, g, b) in enumerate(colors):
        x = gap + i * (swatch + gap)
        draw.rounded_rectangle((x, gap, x + swatch, gap + swatch),
                               radius=10, fill=(r, g, b, 255))
        hexv = hex_of((r, g, b))
        bbox = draw.textbbox((0, 0), hexv, font=font)
        tw = bbox[2] - bbox[0]
        draw.text((x + (swatch - tw) / 2, gap + swatch + 6), hexv,
                  font=font, fill=(220, 232, 245, 255))
    return out
