"""像素化：把图片缩小再放大成色块马赛克，纯 Pillow。

不碰 Qt、不调 ffmpeg；调用方：作图坊像素化工具 widget。
"""
from PIL import Image


def pixelate(im, cell=8):
    """按 cell 边长做色块马赛克，返回新 RGBA Image。"""
    im = im.convert("RGBA")
    cell = max(2, int(cell))
    w, h = im.size
    low = im.resize((max(1, w // cell), max(1, h // cell)), Image.Resampling.BOX)
    return low.resize(im.size, Image.Resampling.NEAREST)
