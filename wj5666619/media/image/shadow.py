"""投影阴影：给贴纸 / 头像加一层偏移、模糊、半透明的悬浮阴影，纯 Pillow。

不碰 Qt、不调 ffmpeg；调用方：作图坊投影工具 widget。
"""
from PIL import Image, ImageFilter


def _parse_color(text, alpha=255):
    t = (text or "#000000").lstrip("#")
    if len(t) == 3:
        t = "".join(c * 2 for c in t)
    r = int(t[0:2], 16)
    g = int(t[2:4], 16)
    b = int(t[4:6], 16)
    return (r, g, b, alpha)


def drop_shadow(im, offset=(8, 8), blur=10, opacity=128, color="#000000",
                 expand_canvas=True):
    """生成带投影的新 RGBA Image。

    offset: 阴影偏移 (dx, dy)；blur: 模糊半径；opacity: 阴影不透明度 0–255；
    expand_canvas: 画布四周留出阴影与偏移空间，否则边缘阴影被裁。
    """
    im = im.convert("RGBA")
    radius = max(0, float(blur))
    opacity = max(0, min(255, int(opacity)))
    ox, oy = int(offset[0]), int(offset[1])
    rgba = _parse_color(color)

    shadow = Image.new("RGBA", (im.width, im.height), rgba)
    shadow.putalpha(im.getchannel("A"))
    if radius > 0:
        shadow = shadow.filter(ImageFilter.GaussianBlur(radius))
    shadow_alpha = shadow.getchannel("A").point(lambda p: p * opacity // 255)
    shadow.putalpha(shadow_alpha)

    if expand_canvas:
        pad = int(2 * radius + max(abs(ox), abs(oy)) + 8)
        base = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
        base.paste(shadow, (pad + ox, pad + oy), shadow)
        base.paste(im, (pad, pad), im)
        return base

    base = Image.new("RGBA", im.size, (0, 0, 0, 0))
    base.paste(shadow, (ox, oy), shadow)
    base.paste(im, (0, 0), im)
    return base
