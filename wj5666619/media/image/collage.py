"""多图拼版：把多张图片按版式排成一张展柜/拼图。

几何格位复用 `geometry.grid_cells`（纯算术，image/ffmpeg 共用）；本模块只做
cover 裁切与像素合成，不碰控件、不调 ffmpeg。
"""

import math

from PIL import Image, ImageOps

from wj5666619.media.geometry import grid_cells

LAYOUTS = ("grid", "row", "column", "strip")


def layout_cells(count, layout, size, gap=8):
    """返回每张图在画布上的格位 [(x, y, w, h), …]。

    count<=0 返回空；layout 非法退化为 grid。
    """
    count = max(0, int(count))
    if count == 0:
        return []
    width, height = int(size[0]), int(size[1])
    if layout == "row" or layout == "strip":
        cols = count
    elif layout == "column":
        cols = 1
    else:
        cols = max(1, math.ceil(math.sqrt(count)))
    return grid_cells(count, cols, gap, width, height)


def _cover(im, box):
    _, _, bw, bh = box
    return ImageOps.fit(im.convert("RGBA"), (bw, bh), Image.Resampling.LANCZOS)


def compose(images, layout="grid", size=(630, 720), gap=8, background=(0, 0, 0, 0)):
    """把 images 按版式合成一张 RGBA 图。

    images: 可迭代的 PIL.Image（或 RGBA 可转换对象）；空序列抛 ValueError。
    layout: 见 LAYOUTS；size: (宽, 高)；gap: 格间像素；background: 底色。
    """
    frames = [im.convert("RGBA") for im in images if im is not None]
    if not frames:
        raise ValueError("至少需要一张图片")
    if layout not in LAYOUTS:
        raise ValueError(f"未知版式 {layout!r}")
    cells = layout_cells(len(frames), layout, size, gap)
    out = Image.new("RGBA", (int(size[0]), int(size[1])), background)
    for im, cell in zip(frames, cells):
        out.paste(_cover(im, cell), (cell[0], cell[1]))
    return out
