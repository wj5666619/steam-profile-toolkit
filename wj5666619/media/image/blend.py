"""两图层混合：底图叠加前景图，可选混合模式与不透明度（纯 Pillow）。

不碰 Qt、不调 ffmpeg；调用方：作图坊图层混合工具 widget。
"""
from PIL import Image, ImageChops

MODES = ("normal", "multiply", "screen", "darken", "lighten")

_MODE_CN = {
    "normal": "正常",
    "multiply": "正片叠底",
    "screen": "滤色",
    "darken": "变暗",
    "lighten": "变亮",
}


def blend_layers(base, overlay, *, mode="normal", opacity=1.0,
                 position=(0, 0), scale=None):
    """把 overlay 叠到 base 上，返回 RGBA Image。

    mode: MODES 之一；opacity: 0–1；position: (x,y)；scale: (宽,高) 缩放前景。
    """
    if mode not in MODES:
        raise ValueError(f"不支持的混合模式：{mode}")
    base = base.convert("RGBA")
    fg = overlay.convert("RGBA")
    if scale:
        fg = fg.resize((int(scale[0]), int(scale[1])), Image.Resampling.LANCZOS)

    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    layer.paste(fg, position, fg)

    if mode == "normal":
        out = base.copy()
        out.alpha_composite(layer)
        return out

    b = base.convert("RGB")
    f = layer.convert("RGB")
    if mode == "multiply":
        mixed = ImageChops.multiply(b, f)
    elif mode == "screen":
        mixed = ImageChops.screen(b, f)
    elif mode == "darken":
        mixed = ImageChops.darker(b, f)
    else:
        mixed = ImageChops.lighter(b, f)

    opacity = max(0.0, min(1.0, opacity))
    return Image.blend(base, mixed.convert("RGBA"), opacity)
