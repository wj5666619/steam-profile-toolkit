"""柔边羽化：把图片四边向内渐隐成透明，纯 Pillow。

不碰 Qt、不调 ffmpeg；调用方：作图坊羽化工具 widget。
"""
from PIL import Image, ImageChops


def feather_edges(im, radius=20):
    """四边向内 radius 像素线性羽化渐隐，返回新 RGBA Image。

    radius: 羽化带宽(px)；超出短边一半时自动钳制。
    """
    im = im.convert("RGBA")
    w, h = im.size
    radius = max(0, min(int(radius), w // 2, h // 2))
    if radius == 0:
        return im.copy()

    mask = Image.new("L", (w, h), 255)
    px = mask.load()
    for y in range(h):
        for x in range(w):
            d = min(x, y, w - 1 - x, h - 1 - y)
            px[x, y] = 255 if d >= radius else int(255 * d / radius)

    faded_alpha = ImageChops.multiply(im.getchannel("A"), mask)
    out = im.copy()
    out.putalpha(faded_alpha)
    return out
