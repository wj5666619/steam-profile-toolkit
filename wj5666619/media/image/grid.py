"""参考网格线：在图上叠加可选间距的横竖参考线，纯 Pillow。

不碰 Qt、不调 ffmpeg；调用方：作图坊网格线工具 widget。
"""
from PIL import Image, ImageDraw


def _parse_color(text, alpha=80):
    t = (text or "#ffffff").lstrip("#")
    if len(t) == 3:
        t = "".join(c * 2 for c in t)
    r = int(t[0:2], 16)
    g = int(t[2:4], 16)
    b = int(t[4:6], 16)
    return (r, g, b, alpha)


def overlay_grid(im, spacing=40, color="#ffffff", line_width=1, alpha=80):
    """在图上叠加网格线，返回新 RGBA Image。

    spacing: 网格间距(px)；line_width: 线宽；alpha: 线条不透明度。
    """
    im = im.convert("RGBA")
    out = im.copy()
    draw = ImageDraw.Draw(out)
    line = _parse_color(color, alpha)
    spacing = max(8, int(spacing))
    line_width = max(1, int(line_width))
    w, h = im.size
    for x in range(spacing, w, spacing):
        draw.line((x, 0, x, h), fill=line, width=line_width)
    for y in range(spacing, h, spacing):
        draw.line((0, y, w, y), fill=line, width=line_width)
    return out
