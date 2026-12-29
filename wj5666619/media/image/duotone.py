"""双色调：按灰度把图片映成暗部色 → 亮部色的两色渐变（纯 Pillow）。

不碰 Qt、不调 ffmpeg；调用方：作图坊双色调工具 widget。
"""
from PIL import Image


def duotone(im, dark=(40, 30, 80), light=(255, 210, 120)):
    """返回双色调 RGBA Image。dark 为暗部色，light 为亮部色，均 RGB。"""
    im = im.convert("RGBA")
    gray = im.convert("L")

    def _channel(c):
        lo, hi = dark[c], light[c]
        return gray.point(lambda v: lo + (hi - lo) * v // 255)

    r = _channel(0)
    g = _channel(1)
    b = _channel(2)
    out = Image.merge("RGB", (r, g, b)).convert("RGBA")
    out.putalpha(im.getchannel("A"))
    return out
