"""贴纸描边外扩：沿轮廓向外膨胀一圈纯色描边，纯 Pillow。

不碰 Qt、不调 ffmpeg；调用方：作图坊贴纸描边工具 widget。
"""
from PIL import Image, ImageFilter


def _parse_color(text, alpha=255):
    t = (text or "#ffffff").lstrip("#")
    if len(t) == 3:
        t = "".join(c * 2 for c in t)
    r = int(t[0:2], 16)
    g = int(t[2:4], 16)
    b = int(t[4:6], 16)
    return (r, g, b, alpha)


def outline_sticker(im, width=8, color="#ffffff", expand_canvas=True):
    """沿 alpha 轮廓向外膨胀出一圈描边。

    width: 描边外扩像素；expand_canvas: 画布四周留出描边空间（否则边缘描边被裁）。
    返回新 RGBA Image。
    """
    im = im.convert("RGBA")
    radius = max(1, int(width))
    alpha = im.getchannel("A")
    rgba = _parse_color(color)

    if expand_canvas:
        canvas_w, canvas_h = im.width + 2 * radius, im.height + 2 * radius
        # 先把 alpha 铺到大画布再膨胀，轮廓才能真正向外扩到边缘外
        base_mask = Image.new("L", (canvas_w, canvas_h), 0)
        base_mask.paste(alpha, (radius, radius), alpha)
        dilated = base_mask.filter(ImageFilter.MaxFilter(2 * radius + 1))

        base = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
        base.paste(im, (radius, radius), im)

        outline = Image.new("RGBA", (canvas_w, canvas_h), rgba)
        outline.putalpha(dilated)
        return Image.alpha_composite(outline, base)

    dilated = alpha.filter(ImageFilter.MaxFilter(2 * radius + 1))
    outline = Image.new("RGBA", im.size, rgba)
    outline.putalpha(dilated)
    return Image.alpha_composite(outline, im)
