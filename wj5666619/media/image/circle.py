"""圆形 / 椭圆头像遮罩：把方形图套成圆形或椭圆，圆外透明，纯 Pillow。

不碰 Qt、不调 ffmpeg；调用方：作图坊圆形头像工具 widget。
"""
from PIL import Image, ImageDraw


def mask_circle(im, shape="circle", side=None):
    """套圆形或椭圆遮罩，返回新 RGBA Image。

    shape: "circle" 居中正圆（直径=短边）；"ellipse" 铺满画布的椭圆。
    side>0 时把结果缩放到 side×side（圆形头像常用边长）。
    """
    im = im.convert("RGBA")
    w, h = im.size
    mask = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(mask)
    if shape == "ellipse":
        draw.ellipse((0, 0, w - 1, h - 1), fill=255)
    else:
        r = min(w, h) / 2.0
        cx, cy = w / 2.0, h / 2.0
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)

    out = im.copy()
    out.putalpha(mask)
    if side and side > 0:
        out = out.resize((int(side), int(side)), Image.Resampling.LANCZOS)
    return out
