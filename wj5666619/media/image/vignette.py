"""暗角：四周压暗、中心提亮的氛围遮罩，纯 Pillow。

不碰 Qt、不调 ffmpeg；调用方：作图坊暗角工具 widget。
"""
from PIL import Image, ImageDraw, ImageFilter


def vignette(im, strength=0.6, margin=0.12):
    """四周加椭圆渐变暗角，strength 0–1，margin 为椭圆相对边距。返回新 RGBA Image。"""
    im = im.convert("RGBA")
    s = max(0.0, min(1.0, float(strength)))
    if s <= 0:
        return im.copy()
    w, h = im.size
    mask = Image.new("L", im.size, 0)
    d = ImageDraw.Draw(mask)
    mx = max(1, int(w * margin))
    my = max(1, int(h * margin))
    d.ellipse((mx, my, w - mx, h - my), fill=255)
    blur = max(8.0, (w + h) * 0.09)
    mask = mask.filter(ImageFilter.GaussianBlur(blur))
    alpha = mask.point(lambda v: int((255 - v) / 255 * 255 * s))
    shade = Image.new("RGBA", im.size, (0, 0, 0, 255))
    shade.putalpha(alpha)
    out = im.copy()
    out.alpha_composite(shade)
    return out
