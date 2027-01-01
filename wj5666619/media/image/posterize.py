"""色阶处理：色调分离（色阶量化）与阈值二值剪影，纯 Pillow。

不碰 Qt、不调 ffmpeg；调用方：作图坊色阶工具 widget。
"""
import math

from PIL import Image, ImageChops, ImageOps

_LEVELS = (2, 4, 8, 16, 32, 64)


def _levels_to_bits(levels):
    """把目标色阶数折成 posterize 所需的位数（1-8）。"""
    bits = int(round(math.log2(max(2, min(64, levels)))))
    return max(1, min(8, bits))


def posterize(im, levels=4):
    """色调分离：把 RGB 通道量化到 levels 级，返回新 RGBA Image。

    levels 取 2/4/8/16/32/64；alpha 通道保留不变。
    """
    im = im.convert("RGBA")
    rgb = ImageOps.posterize(im.convert("RGB"), _levels_to_bits(levels))
    _, _, _, alpha = im.split()
    out = Image.merge("RGBA", (*rgb.split(), alpha))
    return out


def threshold(im, level=128, inverse=False):
    """灰度阈值二值剪影：高于阈值为前景，返回透明底白色剪影。

    level 0-255；inverse=True 时低于阈值为前景。前景轮廓受原图 alpha 约束。
    """
    im = im.convert("RGBA")
    gray = ImageOps.grayscale(im)

    def mark(p):
        on = p > level
        if inverse:
            on = not on
        return 255 if on else 0

    mask = gray.point(mark)
    mask = ImageChops.multiply(mask, im.getchannel("A"))

    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    white = Image.new("RGBA", im.size, (255, 255, 255, 255))
    out.paste(white, (0, 0), mask)
    out.putalpha(mask)
    return out
