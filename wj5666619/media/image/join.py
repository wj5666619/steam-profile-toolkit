"""两图并排 / 上下拼接：居中对齐，可选间距与底色（纯 Pillow）。

不碰 Qt、不调 ffmpeg；调用方：作图坊拼接工具 widget。
"""
from PIL import Image


def join_images(a, b, *, direction="h", gap=0, background=(0, 0, 0, 0)):
    """返回拼接后的 RGBA Image。

    direction: "h" 左右并排，"v" 上下排列；gap 为间距像素。
    """
    a = a.convert("RGBA")
    b = b.convert("RGBA")
    gap = max(0, int(gap))
    bg = tuple(background)
    if len(bg) == 3:
        bg = bg + (255,)

    if direction == "h":
        w = a.width + b.width + gap
        h = max(a.height, b.height)
        sheet = Image.new("RGBA", (w, h), bg)
        ax = (w - a.width) // 2 if a.height < h else 0
        bx = a.width + gap + ((w - b.width) // 2 if b.height < h else 0)
        sheet.paste(a, (ax, (h - a.height) // 2), a)
        sheet.paste(b, (bx, (h - b.height) // 2), b)
    else:
        w = max(a.width, b.width)
        h = a.height + b.height + gap
        sheet = Image.new("RGBA", (w, h), bg)
        ay = (h - a.height) // 2 if a.width < w else 0
        by = a.height + gap + ((h - b.height) // 2 if b.width < w else 0)
        sheet.paste(a, ((w - a.width) // 2, ay), a)
        sheet.paste(b, ((w - b.width) // 2, by), b)
    return sheet
