"""静态图旋转 / 翻转：90° 转置、水平/垂直翻转、任意角度（纯 Pillow）。

不碰 Qt、不调 ffmpeg；调用方：作图坊图片变换工具 widget。
"""
from PIL import Image

_TRANSPOSES = {
    "rot90": Image.ROTATE_90,
    "rot180": Image.ROTATE_180,
    "rot270": Image.ROTATE_270,
    "flip_h": Image.FLIP_LEFT_RIGHT,
    "flip_v": Image.FLIP_TOP_BOTTOM,
}

OPS = tuple(_TRANSPOSES) + ("rotate",)


def apply_transform(im, op, *, angle=0, background=(0, 0, 0, 0)):
    """返回变换后的新 RGBA Image。

    op: _TRANSPOSES 键之一，或 "rotate"（顺时针 angle 度，画布自适应展开）。
    background: 任意角度旋转后露出的底色，默认透明。
    """
    im = im.convert("RGBA")
    if op in _TRANSPOSES:
        return im.transpose(_TRANSPOSES[op])
    if op == "rotate":
        return im.rotate(-angle, expand=True, resample=Image.BICUBIC,
                          fillcolor=background)
    raise ValueError(f"不支持的变换：{op}")
