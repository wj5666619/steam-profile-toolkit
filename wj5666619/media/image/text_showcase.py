"""文字展示柜：多行文字排版成一张主页展示图（纯渲染，不碰 Qt）。

不负责：不读界面控件、不做文件保存；由 UI 层取返回的 Image 预览与导出。
调用方：ui 文字展示柜页。

背景可透明；文字支持颜色、对齐、行距、描边。字号留空时按画布宽度与最长行自适应。
"""

from PIL import Image, ImageDraw, ImageFont

from wj5666619.common.paths import resource_path
from wj5666619.common.profile_templates import GUIDE_COVER_PRESETS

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


def render_card(title, subtitle="", opts=None):
    """卡片式展示图：圆角底板 + 顶部强调条 + 标题大字 + 副标小字。

    opts 键：
      width, height, bg(卡片底), accent(顶部条色), title_color, sub_color
      title_size, sub_size, radius, padding, align
    """
    opts = opts or {}
    width = int(opts.get("width", 600))
    height = int(opts.get("height", 260))
    bg = opts.get("bg", (24, 32, 44, 255))
    accent = opts.get("accent", (90, 150, 255, 255))
    title_color = opts.get("title_color", (240, 246, 252, 255))
    sub_color = opts.get("sub_color", (170, 184, 198, 255))
    title_size = int(opts.get("title_size", 44))
    sub_size = int(opts.get("sub_size", 20))
    radius = int(opts.get("radius", 24))
    padding = int(opts.get("padding", 36))
    align = opts.get("align", "center")

    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((0, 0, width - 1, height - 1), radius=radius, fill=bg)
    # 顶部强调条：贴着圆角上沿画一条横条
    bar_h = max(6, height // 14)
    draw.rounded_rectangle((0, 0, width - 1, bar_h * 2), radius=radius, fill=accent)
    draw.rectangle((0, bar_h, width, bar_h * 2), fill=accent)

    anchor = _ALIGN_ANCHOR.get(align, "ma")
    x = {"left": padding, "center": width / 2, "right": width - padding}[align]
    title_font = _load_font(title_size, 0)
    sub_font = _load_font(sub_size, 0)

    has_sub = bool(subtitle)
    title_h = title_size
    sub_h = int(sub_size * 1.4) if has_sub else 0
    total_h = title_h + (8 + sub_h if has_sub else 0)
    y = (height - total_h) // 2
    draw.text((x, y), title, font=title_font, anchor=anchor, fill=title_color)
    if has_sub:
        draw.text((x, y + title_h + 8), subtitle, font=sub_font,
                  anchor=anchor, fill=sub_color)
    return canvas


def render_cover_card(preset_id, size=None):
    """按指南封面预设渲染一张静态封面卡片（标题 + 副标 + 强调色）。

    preset_id 未知时退回首条预设；返回 RGBA Image。
    """
    preset = next((p for p in GUIDE_COVER_PRESETS if p["id"] == preset_id),
                  GUIDE_COVER_PRESETS[0])
    width, height = size or (600, 260)
    return render_card(preset["title"], preset["subtitle"],
                       {"width": int(width), "height": int(height),
                        "accent": preset["accent"]})
