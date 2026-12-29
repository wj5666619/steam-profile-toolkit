"""静态图批量转换：长边限幅 + 格式转换 + 质量调节。

纯 Pillow，不碰 Qt、不调 ffmpeg（遵守 media/image 与 media/ffmpeg 互不 import）。
调用方：作图坊图片工具 widget。
"""
import os

from PIL import Image, ImageOps


# 输出扩展名 → Pillow 保存格式
FORMATS = {
    "png": "PNG",
    "jpg": "JPEG",
    "jpeg": "JPEG",
    "webp": "WEBP",
}

# JPEG 不支持透明底，导出时透明像素铺的底色
_JPEG_BACKGROUND = (255, 255, 255, 255)


def fit_longest(im, longest):
    """按长边等比缩放；longest<=0 不缩放；只缩小不放大。"""
    if not longest:
        return im
    w, h = im.size
    scale = min(1.0, float(longest) / max(w, h))
    if scale >= 1.0:
        return im
    return im.resize(
        (max(1, round(w * scale)), max(1, round(h * scale))),
        Image.Resampling.LANCZOS,
    )


def _prepare(im, fmt):
    """按目标格式决定色彩模式；JPEG 透明底铺白底。"""
    if fmt in ("jpg", "jpeg"):
        rgb = im.convert("RGBA")
        bg = Image.new("RGBA", rgb.size, _JPEG_BACKGROUND)
        bg.alpha_composite(rgb)
        return bg.convert("RGB")
    return im.convert("RGBA")


def convert_image(src_path, dest_path, *, fmt="png", longest=0, quality=90, cancelled=None):
    """把一张静态图转成目标格式并按长边限幅，保存到 dest_path。

    返回 (dest_path, 字节数)。cancelled 为可调用判断取消。
    """
    fmt = fmt.lower().lstrip(".")
    if fmt not in FORMATS:
        raise ValueError(f"不支持的输出格式：{fmt}")
    with Image.open(src_path) as original:
        im = ImageOps.exif_transpose(original)
        im = fit_longest(im, longest)
        im = _prepare(im, fmt)
        os.makedirs(os.path.dirname(os.path.abspath(dest_path)), exist_ok=True)
        if FORMATS[fmt] == "PNG":
            im.save(dest_path, format="PNG", optimize=True)
        elif FORMATS[fmt] == "JPEG":
            im.save(dest_path, format="JPEG", quality=int(quality), optimize=True)
        else:
            im.save(dest_path, format="WEBP", quality=int(quality), optimize=True)
    if cancelled and cancelled():
        raise ValueError("已取消")
    return dest_path, os.path.getsize(dest_path)
