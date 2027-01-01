"""静态图片居中方形裁切为 Steam 头像。

纯 Pillow，不依赖 Qt。调用方：作图坊头像裁切工具。
"""
from PIL import Image, ImageOps


def square_avatar(src, side=184):
    """读取图片，按 EXIF 方向转正，居中裁正方形并缩放到 side×side。

    返回 RGBA Image（独立像素拷贝，可安全离开文件句柄）。side<=0 时只裁正方形、不缩放。
    """
    with Image.open(src) as original:
        im = ImageOps.exif_transpose(original)
        width, height = im.size
        side_len = min(width, height)
        if side_len <= 0:
            raise ValueError("图片尺寸无效")
        left = (width - side_len) // 2
        top = (height - side_len) // 2
        im = im.convert("RGBA").crop((left, top, left + side_len, top + side_len))
        if side and side > 0:
            im = im.resize((side, side), Image.LANCZOS)
        return im
