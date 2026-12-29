"""棕褐色调：复古棕褐滤镜，强度可调，纯 Pillow。

不碰 Qt、不调 ffmpeg；调用方：作图坊棕褐工具 widget。
"""
from PIL import Image, ImageOps


def sepia(im, strength=1.0):
    """复古棕褐调色，strength 0–1，返回新 RGBA Image。"""
    im = im.convert("RGBA")
    v = max(0.0, min(1.0, float(strength)))
    if v <= 0:
        return im.copy()
    rgb = im.convert("RGB")
    gray = rgb.convert("L")
    sep = ImageOps.colorize(gray, black=(59, 47, 28), white=(242, 224, 182))
    out = Image.blend(rgb, sep.convert("RGB"), v)
    out.putalpha(im.getchannel("A"))
    return out
