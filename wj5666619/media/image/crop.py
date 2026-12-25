"""按规格静态裁切。

不负责：不构造 ffmpeg 参数。
调用方：jobs.crop_job"""

from PIL import Image

from wj5666619.media.geometry import crop_box
from wj5666619.media.geometry import is_repeating



def crop_one(src, x, y, w, h):
    """严格对应官方 cropFiles()：画布尺寸 = cropBox 的 sw×sh。"""
    box = crop_box(src.width, src.height, x, y, w, h)
    if box is None:
        return Image.new("RGBA", (0, 0), (0, 0, 0, 0))
    sx, sy, sw, sh, vw, vh = box
    repeating = is_repeating(src.width, src.height)
    canvas = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    tile_w, tile_h = (src.width, src.height) if repeating else (vw, vh)
    for ey in range((sy // tile_h) * tile_h, sy + sh, tile_h):
        for ex in range((sx // tile_w) * tile_w, sx + sw, tile_w):
            canvas.paste(src, (ex - sx, ey - sy))
    return canvas
