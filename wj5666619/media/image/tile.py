"""小图平铺：把一张小图重复排成 cols×rows 的纹理素材（纯 Pillow）。

不碰 Qt、不调 ffmpeg；调用方：作图坊图片变换工具 widget。
"""
from PIL import Image, ImageChops


def tile_image(im, cols, rows, *, target_size=None):
    """把 im 平铺到 cols×rows 网格；target_size=(宽,高) 时整体缩放到该尺寸。

    cols/rows 必须 ≥1。返回新的 RGBA Image。
    """
    cols, rows = int(cols), int(rows)
    if cols < 1 or rows < 1:
        raise ValueError("平铺行列数必须 ≥ 1")
    im = im.convert("RGBA")
    w, h = im.size
    sheet = Image.new("RGBA", (w * cols, h * rows), (0, 0, 0, 0))
    for r in range(rows):
        for c in range(cols):
            sheet.paste(im, (c * w, r * h), im)
    if target_size:
        tw, th = target_size
        sheet = sheet.resize((int(tw), int(th)), Image.Resampling.LANCZOS)
    return sheet


def _center_band(size, band):
    """生成中心缝带 mask：中心 255、向两侧线性降到 0，宽 2*band。"""
    w, h = size
    bw = max(1, int(w * band))
    bh = max(1, int(h * band))
    vbar = Image.new("L", (w, h), 0)
    hbar = Image.new("L", (w, h), 0)
    for x in range(w):
        d = 1.0 - min(1.0, abs(x - w / 2) / bw)
        vbar.paste(Image.new("L", (1, h), int(255 * d)), (x, 0))
    for y in range(h):
        d = 1.0 - min(1.0, abs(y - h / 2) / bh)
        hbar.paste(Image.new("L", (w, 1), int(255 * d)), (0, y))
    return ImageChops.multiply(vbar, hbar)


def seamless_tile(im, blend=0.18):
    """把小图处理成可无缝平铺的瓷砖：对角 wrap 平移后在中心缝带羽化融合。

    返回与原图同尺寸的 RGBA Image；平铺后左右、上下边缘衔接无明显接缝。
    """
    im = im.convert("RGBA")
    w, h = im.size
    if w < 4 or h < 4:
        return im
    hw, hh = w // 2, h // 2
    rolled = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    rolled.paste(im.crop((hw, hh, w, h)), (0, 0))
    rolled.paste(im.crop((0, hh, hw, h)), (hw, 0))
    rolled.paste(im.crop((hw, 0, w, hh)), (0, hh))
    rolled.paste(im.crop((0, 0, hw, hh)), (hw, hh))
    mask = _center_band((w, h), blend)
    return Image.composite(rolled, im, mask)
