"""工坊方块：把多张图各自 cover 裁成方形砖，可选外框 / 内描边 / 圆角（纯 Pillow）。

对应创意工坊展示柜的五方块布局；每张输入图产出一块方砖，顺序即上传顺序。
不碰 Qt / ffmpeg。调用方：作图坊工坊方块工具 widget。
"""
from PIL import Image

from wj5666619.media.geometry import cover_rect
from wj5666619.media.image.frame import apply_frame

DEFAULT_SIZE = 150


def make_squares(images, size=DEFAULT_SIZE, frame_color=None, frame_width=0,
                 inner=0, radius=0):
    """返回 list[Image]，每块为 size×size 的 RGBA 方砖。

    images     : list[Image]，每张图一块；空列表返回 []
    size       : 方砖边长（px），最小 16
    frame_color: 外框颜色（#rrggbb），None 或 frame_width<=0 不加框
    frame_width: 外框粗细（px）
    inner      : 内侧描边粗细（px）
    radius     : 圆角半径（px），0 为直角
    """
    size = max(16, int(size))
    frame_width = max(0, int(frame_width))
    inner = max(0, int(inner))
    radius = max(0, int(radius))
    tiles = []
    for src in images:
        im = src.convert("RGBA")
        x, y, w, h = cover_rect(im.width, im.height, size, size)
        tile = im.crop((x, y, x + w, y + h)).resize((size, size), Image.LANCZOS)
        if frame_width > 0 and frame_color:
            tile = apply_frame(tile, border=frame_width, color=frame_color,
                               inner=inner, radius=radius)
        tiles.append(tile)
    return tiles
