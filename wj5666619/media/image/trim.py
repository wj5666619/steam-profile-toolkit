"""自动裁边：去除四周透明或纯色背景边距，纯 Pillow。

不碰 Qt、不调 ffmpeg；调用方：作图坊裁边工具 widget。
"""
from PIL import Image, ImageChops


def trim(im, tolerance=0, color=None):
    """裁掉四周背景边距，返回裁剪后的新 RGBA Image。

    color 为 None 时按透明通道求前景 bbox（去透明边距）；
    color 给定 RGB/RGBA 元组时，按与该纯色的差值求前景 bbox。
    前景占满整图时返回原图拷贝；tolerance 为差值容差（0-255）。
    """
    im = im.convert("RGBA")
    if color is None:
        bbox = im.getchannel("A").getbbox()
        return im.crop(bbox) if bbox else im.copy()

    bg_color = tuple(color)
    if len(bg_color) == 3:
        bg_color = bg_color + (255,)
    bg = Image.new("RGBA", im.size, bg_color)
    diff = ImageChops.difference(im, bg).convert("L")
    threshold = int(tolerance)
    mask = diff.point(lambda p: 255 if p > threshold else 0)
    bbox = mask.getbbox()
    return im.crop(bbox) if bbox else im.copy()
