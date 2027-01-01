"""圆角裁切：把图片四角裁成透明圆角（纯 Pillow）。

不碰 Qt、不调 ffmpeg；调用方：作图坊圆角裁切工具 widget。
"""
from PIL import Image, ImageDraw


def round_crop(im, radius):
    """返回四角去角的圆角 RGBA Image。radius 为圆角半径，0 为直角。"""
    im = im.convert("RGBA").copy()
    radius = max(0, min(int(radius), min(im.width, im.height) // 2))
    if radius <= 0:
        return im
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, im.width - 1, im.height - 1), radius=radius, fill=255)
    im.putalpha(mask)
    return im
