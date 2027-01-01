"""Steam 主页标准画幅裁切：按预设尺寸 cover 居中裁切，纯 Pillow。

不碰 Qt、不调 ffmpeg；调用方：作图坊规格裁切工具 widget。
"""
from PIL import Image, ImageOps

from wj5666619.media.geometry import SHOWCASE_PRESETS

# 预设：键 -> (显示名, 宽, 高)；精选 / 截图画幅尺寸引用几何层 SHOWCASE_PRESETS。
PRESETS = {
    "avatar": ("头像 184×184", 184, 184),
    "cover": ("封面 460×215", 460, 215),
    "capsule": ("胶囊 336×120", 336, 120),
    "background": ("背景 1920×1080", 1920, 1080),
    "logo": ("图标 64×64", 64, 64),
    "featured": ("精选 630×354", SHOWCASE_PRESETS["single"]["w"], SHOWCASE_PRESETS["single"]["h"]),
    "screenshot": ("截图 638×354", SHOWCASE_PRESETS["screenshot"]["w"], SHOWCASE_PRESETS["screenshot"]["h"]),
}


def preset_items():
    """供下拉框使用的 [(键, 显示名, 宽, 高), …]，顺序与 PRESETS 一致。"""
    return [(key, name, w, h) for key, (name, w, h) in PRESETS.items()]


def preset_size(preset):
    """返回预设 (宽, 高)；未知预设抛 KeyError。"""
    _, w, h = PRESETS[preset]
    return w, h


def preset_crop(im, preset):
    """按预设画幅 cover 居中裁切并缩放，返回新 RGBA Image。

    cover：填满目标画幅后居中裁掉溢出部分，不变形。
    """
    if preset not in PRESETS:
        raise ValueError(f"未知规格预设 {preset!r}")
    w, h = preset_size(preset)
    return ImageOps.fit(im.convert("RGBA"), (w, h), Image.Resampling.LANCZOS)
