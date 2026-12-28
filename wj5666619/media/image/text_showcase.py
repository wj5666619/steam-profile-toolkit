"""文字展示柜：多行文字排版成一张主页展示图（纯渲染，不碰 Qt）。

不负责：不读界面控件、不做文件保存；由 UI 层取返回的 Image 预览与导出。
调用方：ui 文字展示柜页。

背景可透明；文字支持颜色、对齐、行距、描边。字号留空时按画布宽度与最长行自适应。
"""

from PIL import Image, ImageDraw, ImageFont

from wj5666619.common.paths import resource_path

_FONT_CANDIDATES = (
    "msyh.ttc",
    "simhei.ttf",
    "simsun.ttc",
)


def _load_font(size, face=0):
    """按族序加载字体；外置装饰字体作为兜底，系统字体缺失时不至于崩。"""
    deco = resource_path("data/resource/fonts/ShanHaiXiaRiYanHuoW-2.ttf")
    candidates = list(_FONT_CANDIDATES)
    if deco:
        candidates.append(deco)
    try:
        return ImageFont.truetype(candidates[face], size)
    except (OSError, IndexError):
        try:
            return ImageFont.truetype(deco, size)
        except OSError:
            return ImageFont.load_default(size=size)


def _char_width(ch):
    """估算字符宽度占比：全宽中文/标点按 1.0，拉丁数字按 0.56。"""
    return 1.0 if ord(ch) > 0x2E7F else 0.56


def estimate_size(lines, width, target_ratio=0.86, min_size=14, max_size=120):
    """根据最长行估算字号，保证整行不超出画布可用宽度。"""
    longest = max((sum(_char_width(c) for c in ln) for ln in lines if ln), default=1.0)
    if longest <= 0:
        return min_size
    size = int((width * target_ratio) / longest)
    return max(min_size, min(max_size, size))


_ALIGN_ANCHOR = {"left": "la", "center": "ma", "right": "ra"}


def render_showcase(lines, opts=None):
    """把多行文字渲染到 RGBA 画布。

    opts 键：
      width, height      画布尺寸
      bg                 None=透明底；否则 (r,g,b[,a])
      color              文字色 (r,g,b[,a])
      size               字号(px)；<=0 自适应
      align              left / center / right
      line_spacing       行距倍数（相对字号）
      stroke_color       描边色 (r,g,b[,a])，None 不描边
      stroke_width       描边宽度(px)
      font_face          字体族序（0 系统黑体优先）
    """
    opts = opts or {}
    width = int(opts.get("width", 600))
    height = int(opts.get("height", 220))
    bg = opts.get("bg")
    color = opts.get("color", (233, 241, 248, 255))
    align = opts.get("align", "center")
    spacing = float(opts.get("line_spacing", 1.35))
    stroke_color = opts.get("stroke_color")
    stroke_width = int(opts.get("stroke_width", 0))
    face = int(opts.get("font_face", 0))

    lines = [ln for ln in lines]
    size = opts.get("size", 0)
    if not size or int(size) <= 0:
        size = estimate_size(lines, width)
    else:
        size = int(size)

    canvas = Image.new("RGBA", (width, height), bg if bg is not None else (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    font = _load_font(size, face)

    line_h = int(size * spacing)
    total_h = line_h * len(lines)
    y = max(0, (height - total_h) // 2)
    anchor = _ALIGN_ANCHOR.get(align, "ma")

    for ln in lines:
        if not ln:
            y += line_h
            continue
        x = {"left": 0, "center": width / 2, "right": width}[align]
        draw.text(
            (x, y),
            ln,
            font=font,
            anchor=anchor,
            fill=color,
            stroke_width=stroke_width,
            stroke_fill=stroke_color,
        )
        y += line_h
    return canvas
