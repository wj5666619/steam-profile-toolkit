"""批量缩略图联系表：多张图缩略成网格并可标注序号，纯 Pillow。

不碰 Qt、不调 ffmpeg；调用方：作图坊联系表工具 widget。
"""
import math

from PIL import Image, ImageDraw, ImageFont, ImageOps


def _label_font(size=13):
    for face in ("msyh.ttc", "simhei.ttf", "simsun.ttc"):
        try:
            return ImageFont.truetype(face, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def contact_sheet(images, cols=4, thumb=120, gap=10, labeled=True,
                  background=(0, 0, 0, 0)):
    """把图片缩略到 thumb×thumb 排成网格联系表，返回新 RGBA Image。

    cols: 列数；gap: 格间距；labeled: 是否在缩略图下方标注序号。
    空序列抛 ValueError。
    """
    frames = [im.convert("RGBA") for im in images if im is not None]
    if not frames:
        raise ValueError("至少需要一张图片")
    cols = max(1, int(cols))
    thumb = max(8, int(thumb))
    gap = max(0, int(gap))
    rows = math.ceil(len(frames) / cols)
    label_h = 22 if labeled else 0

    width = cols * thumb + (cols + 1) * gap
    height = rows * (thumb + label_h) + (rows + 1) * gap
    out = Image.new("RGBA", (width, height), tuple(background))
    draw = ImageDraw.Draw(out)
    font = _label_font(13)

    for i, im in enumerate(frames):
        r, c = divmod(i, cols)
        x = gap + c * (thumb + gap)
        y = gap + r * (thumb + label_h + gap)
        cell = ImageOps.fit(im, (thumb, thumb), Image.Resampling.LANCZOS)
        out.paste(cell, (x, y), cell)
        if labeled:
            draw.text((x + 4, y + thumb + 4), str(i + 1),
                      font=font, fill=(220, 232, 245, 255))
    return out
