"""镜像对称拼贴：把原图与镜像拼成左右 / 上下 / 四向对称图案，纯 Pillow。

不碰 Qt、不调 ffmpeg；调用方：作图坊对称拼贴工具 widget。
"""
from PIL import Image

MODES = ("h", "v", "both")


def symmetric(im, mode="h"):
    """生成对称拼贴图，返回新 RGBA Image。

    mode: h=左右镜像横排；v=上下镜像竖排；both=四向对称四宫格。
    """
    if mode not in MODES:
        raise ValueError(f"未知对称模式：{mode}")
    im = im.convert("RGBA")
    h = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    v = im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    if mode == "v":
        out = Image.new("RGBA", (im.width, im.height * 2), (0, 0, 0, 0))
        out.paste(im, (0, 0), im)
        out.paste(v, (0, im.height), v)
        return out

    if mode == "both":
        top = Image.new("RGBA", (im.width * 2, im.height), (0, 0, 0, 0))
        top.paste(im, (0, 0), im)
        top.paste(h, (im.width, 0), h)
        bottom = Image.new("RGBA", (im.width * 2, im.height), (0, 0, 0, 0))
        bottom.paste(v, (0, 0), v)
        vh = v.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        bottom.paste(vh, (im.width, 0), vh)
        out = Image.new("RGBA", (im.width * 2, im.height * 2), (0, 0, 0, 0))
        out.paste(top, (0, 0), top)
        out.paste(bottom, (0, im.height), bottom)
        return out

    out = Image.new("RGBA", (im.width * 2, im.height), (0, 0, 0, 0))
    out.paste(im, (0, 0), im)
    out.paste(h, (im.width, 0), h)
    return out
