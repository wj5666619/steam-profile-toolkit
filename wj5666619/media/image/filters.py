"""成套滤镜预设：把既有调节 / 调色 / 氛围滤镜组合成一键 look。

纯 Pillow，不碰 Qt、不调 ffmpeg；调用方：作图坊滤镜预设工具 widget。
每套预设是一组命名参数，apply_preset 按固定顺序叠加；未知键回退原图。
"""

from PIL import Image

from wj5666619.media.image.adjust import adjust
from wj5666619.media.image.duotone import duotone
from wj5666619.media.image.grain import grain
from wj5666619.media.image.grayscale import grayscale
from wj5666619.media.image.sepia import sepia
from wj5666619.media.image.vignette import vignette


# 每套预设：adjust 倍率 + 可选后处理（调色 / 氛围）。strength 统一缩放后处理强度。
PRESETS = {
    "film": {
        "label": "暖棕胶片",
        "adjust": {"brightness": 1.02, "contrast": 1.05, "saturation": 0.95},
        "sepia": 0.7, "grain": 8, "vignette": 0.35,
    },
    "cool": {
        "label": "清冷蓝调",
        "adjust": {"saturation": 0.85, "hue": -12, "contrast": 1.02},
        "vignette": 0.25,
    },
    "cyber": {
        "label": "赛博霓虹",
        "adjust": {"saturation": 1.35, "hue": 18, "contrast": 1.15},
        "vignette": 0.4,
    },
    "vintage": {
        "label": "复古褪色",
        "adjust": {"contrast": 0.92, "saturation": 0.8},
        "sepia": 0.5, "grain": 14, "vignette": 0.5,
    },
    "bw": {
        "label": "黑白",
        "adjust": {"contrast": 1.1},
        "grayscale": 1.0,
    },
    "noir": {
        "label": "暗调黑白",
        "adjust": {"contrast": 1.3},
        "grayscale": 1.0, "vignette": 0.6,
    },
    "pastel": {
        "label": "柔和粉彩",
        "adjust": {"saturation": 0.6, "brightness": 1.08, "blur": 0.6},
    },
    "vivid": {
        "label": "高饱和",
        "adjust": {"saturation": 1.4, "contrast": 1.1},
    },
    "faded": {
        "label": "灰蒙褪色",
        "adjust": {"contrast": 0.85},
        "duotone": ((70, 70, 90), (210, 205, 200)), "grain": 10,
    },
    "warm": {
        "label": "暖阳暖橙",
        "adjust": {"brightness": 1.05, "saturation": 1.1, "hue": 8},
        "vignette": 0.2,
    },
}


def preset_keys():
    """预设标识列表（保持定义顺序）。"""
    return list(PRESETS.keys())


def preset_label(key):
    return PRESETS.get(key, {}).get("label", key)


def apply_preset(im, key, strength=1.0):
    """按预设叠加滤镜。strength 0..1 缩放调色与氛围强度；未知键返回原图拷贝。"""
    spec = PRESETS.get(key)
    out = im.convert("RGBA")
    if spec is None:
        return out
    s = max(0.0, min(1.0, float(strength)))
    out = adjust(out, **spec.get("adjust", {}))

    if "sepia" in spec:
        out = sepia(out, strength=spec["sepia"] * s)
    if "grayscale" in spec:
        out = grayscale(out, strength=spec["grayscale"] * s)
    if "duotone" in spec:
        dark, light = spec["duotone"]
        out = duotone(out, dark=dark, light=light)
    if "grain" in spec:
        out = grain(out, amount=int(spec["grain"] * s), colored=False)
    if "vignette" in spec:
        out = vignette(out, strength=spec["vignette"] * s)
    return out
