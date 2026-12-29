"""文字水印：在静态图上叠加可定位、可平铺、可调透明度的文字（纯 Pillow）。

不碰 Qt、不做文件保存；由 UI 层取返回的 Image 预览与导出。
调用方：作图坊水印工具 widget。
"""
from PIL import Image, ImageDraw, ImageFont

from wj5666619.common.paths import resource_path

_FONT_CANDIDATES = ("msyh.ttc", "simhei.ttf", "simsun.ttc")

ALIGNS = {
    "tl": "左上",
    "tr": "右上",
    "bl": "左下",
    "br": "右下",
    "center": "居中",
    "tile": "平铺",
}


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


def _anchor_position(align, box, tw, th, w, h, margin):
    """返回 (x, y) 左上角锚点；平铺返回 None。"""
    if align == "tl":
        return margin, margin
    if align == "tr":
        return w - tw - margin, margin
    if align == "bl":
        return margin, h - th - margin
    if align == "br":
        return w - tw - margin, h - th - margin
    if align == "center":
        return (w - tw) / 2, (h - th) / 2
    return None


def add_watermark(im, text, *, align="br", font_size=24, color=(255, 255, 255),
                  opacity=200, margin=24, tile_step=240):
    """在 im 上叠加文字水印，返回新的 RGBA Image。

    align: ALIGNS 的键；color: (r,g,b)；opacity: 0-255。
    空文本返回原图副本。
    """
    im = im.convert("RGBA")
    if not text.strip():
        return im.copy()
    font = _load_font(max(8, int(font_size)))
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    alpha = int(max(0, min(255, opacity)))
    fill = (int(color[0]), int(color[1]), int(color[2]), alpha)

    w, h = im.size
    box = draw.textbbox((0, 0), text, font=font)
    tw, th = box[2] - box[0], box[3] - box[1]

    if align == "tile":
        step_x = max(tw + 30, tile_step)
        step_y = max(th + 40, tile_step // 2)
        y = margin
        while y < h:
            x = margin
            while x < w:
                draw.text((x - box[0], y - box[1]), text, font=font, fill=fill)
                x += step_x
            y += step_y
    else:
        pos = _anchor_position(align, box, tw, th, w, h, margin)
        x, y = pos
        draw.text((x - box[0], y - box[1]), text, font=font, fill=fill)

    out = im.copy()
    out.alpha_composite(layer)
    return out
