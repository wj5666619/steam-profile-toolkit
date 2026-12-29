"""色度键去背：把与指定颜色相近的像素转透明，纯 Pillow。

不碰 Qt、不调 ffmpeg；调用方：作图坊色度键工具 widget。
"""
import math

from PIL import Image


def _parse_color(text):
    t = (text or "#ffffff").lstrip("#")
    if len(t) == 3:
        t = "".join(c * 2 for c in t)
    return (int(t[0:2], 16), int(t[2:4], 16), int(t[4:6], 16))


def _dist(rgb, target):
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(rgb, target)))


def chroma_key(im, color="#000000", tolerance=30, softness=15):
    """按颜色容差把相近像素转透明。

    tolerance: 完全透明的颜色距离；softness: 容差向外的半透明过渡带宽。
    距离 ≤ tolerance 透明，≤ tolerance+softness 线性过渡，其余保留原 alpha。
    返回新 RGBA Image。
    """
    im = im.convert("RGBA")
    target = _parse_color(color)
    tolerance = max(0, float(tolerance))
    softness = max(0.0, float(softness))
    out = im.copy()
    src = im.load()
    dst = out.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = src[x, y]
            d = _dist((r, g, b), target)
            if d <= tolerance:
                new_a = 0
            elif softness > 0 and d <= tolerance + softness:
                new_a = int(255 * (d - tolerance) / softness)
            else:
                new_a = a
            dst[x, y] = (r, g, b, min(a, new_a))
    return out
