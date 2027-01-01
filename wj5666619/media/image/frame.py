"""图片边框 / 相框：纯 Pillow，不依赖 Qt。

调用方：作图坊边框相框工具。
"""
from PIL import Image, ImageDraw


def _parse_color(text, alpha=255):
    t = (text or "#ffffff").lstrip("#")
    if len(t) == 3:
        t = "".join(c * 2 for c in t)
    r = int(t[0:2], 16)
    g = int(t[2:4], 16)
    b = int(t[4:6], 16)
    return (r, g, b, alpha)


def _rounded_mask(size, radius):
    w, h = size
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, w - 1, h - 1), radius=radius, fill=255)
    return mask


def apply_frame(src, *, border=0, color="#ffffff", inner=0, inner_color=None, radius=0):
    """给图片叠加边框相框。

    border: 外框粗细（像素，向外扩出画布）；inner: 内侧描边粗细；
    radius: 圆角半径（0 为直角）。color 为外框/默认内框颜色。
    返回 RGBA Image；尺寸 = 原图 + border×2。
    """
    border = max(0, int(border))
    inner = max(0, int(inner))
    radius = max(0, int(radius))
    im = src.convert("RGBA").copy()
    w, h = im.size

    if radius > 0:
        im.putalpha(_rounded_mask(im.size, radius))

    if border > 0:
        canvas = Image.new("RGBA", (w + border * 2, h + border * 2), (0, 0, 0, 0))
        frame = Image.new("RGBA", canvas.size, _parse_color(color))
        if radius > 0:
            frame.putalpha(_rounded_mask(canvas.size, radius + border))
        canvas.alpha_composite(frame)
        canvas.alpha_composite(im, (border, border))
        im = canvas

    if inner > 0:
        draw = ImageDraw.Draw(im)
        ic = _parse_color(inner_color or color)
        draw.rectangle(
            (inner - 1, inner - 1, im.width - inner, im.height - inner),
            outline=ic, width=inner)
    return im
