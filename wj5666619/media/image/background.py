"""背景填充：给透明图铺纯色或渐变底色，再叠加原图（纯 Pillow）。

不碰 Qt、不调 ffmpeg；调用方：作图坊背景填充工具 widget。
"""
from PIL import Image


def _gradient(size, c1, c2, direction):
    w, h = size
    base = Image.new("RGB", size)
    px = base.load()
    for y in range(h):
        ty = y / (h - 1 or 1)
        tx = 0
        for x in range(w):
            tx = x / (w - 1 or 1)
            if direction == "v":
                t = ty
            elif direction == "h":
                t = tx
            else:
                t = (tx + ty) / 2
            px[x, y] = tuple(round(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))
    return base.convert("RGBA")


def fill_background(im, color=(255, 255, 255), *, gradient=None, direction="v"):
    """返回铺好底色的 RGBA Image。

    gradient=(c1,c2) 时画渐变；否则用纯色 color。direction: v / h / diag。
    """
    im = im.convert("RGBA")
    if gradient:
        bg = _gradient(im.size, gradient[0], gradient[1], direction)
    else:
        bg = Image.new("RGBA", im.size, tuple(color) + (255,))
    out = bg.copy()
    out.alpha_composite(im)
    return out
