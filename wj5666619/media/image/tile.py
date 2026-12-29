"""小图平铺：把一张小图重复排成 cols×rows 的纹理素材（纯 Pillow）。

不碰 Qt、不调 ffmpeg；调用方：作图坊图片变换工具 widget。
"""
from PIL import Image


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
