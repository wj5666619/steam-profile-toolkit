"""画布扩展：在图片四周加边距（留白 / 纯色底），纯 Pillow。

不碰 Qt、不调 ffmpeg；调用方：作图坊画布扩展工具 widget。
"""
from PIL import Image


def _bg_color(color):
    color = tuple(color)
    if len(color) == 3:
        color = color + (255,)
    return color


def expand(im, top=0, right=0, bottom=0, left=0, color=(0, 0, 0, 0), margin=None):
    """在图片四周加边距，返回新 RGBA Image。

    top/right/bottom/left 为各边像素；margin 非 None 时四边统一用该值。
    color 为底色（RGB 或 RGBA），默认透明。
    """
    im = im.convert("RGBA")
    if margin is not None:
        top = right = bottom = left = max(0, int(margin))
    top, right, bottom, left = (max(0, int(v)) for v in (top, right, bottom, left))
    w, h = im.size
    out = Image.new("RGBA", (w + left + right, h + top + bottom), _bg_color(color))
    out.paste(im, (left, top), im)
    return out
