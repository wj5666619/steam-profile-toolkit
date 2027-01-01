"""灰度去色：把图片转成灰度，强度可调，纯 Pillow。

不碰 Qt、不调 ffmpeg；调用方：作图坊灰度工具 widget。
"""
from PIL import Image


def grayscale(im, strength=1.0):
    """灰度化，strength 0–1，返回新 RGBA Image。"""
    im = im.convert("RGBA")
    v = max(0.0, min(1.0, float(strength)))
    if v <= 0:
        return im.copy()
    rgb = im.convert("RGB")
    gray = rgb.convert("L")
    gray_rgb = Image.merge("RGB", (gray, gray, gray))
    out = Image.blend(rgb, gray_rgb, v)
    out.putalpha(im.getchannel("A"))
    return out
