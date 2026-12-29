"""文字样式：阴影 / 发光 / 渐变字，纯 Pillow 渲染。

不碰 Qt、不调 ffmpeg；调用方：作图坊文字样式工具 widget。
与 text_showcase 的排版解耦：这里只负责单/多行文字的特效合成。
"""

from PIL import Image, ImageDraw, ImageFont, ImageFilter

from wj5666619.common.paths import resource_path

_FONT_CANDIDATES = ("msyh.ttc", "simhei.ttf", "simsun.ttc")


def _load_font(size, face=0):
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


_ALIGN_ANCHOR = {"left": "la", "center": "ma", "right": "ra"}


def _draw_lines(layer, lines, font, anchor, x, y, line_h, **kwargs):
    draw = ImageDraw.Draw(layer)
    for ln in lines:
        if ln:
            draw.text((x, y), ln, font=font, anchor=anchor, **kwargs)
        y += line_h
    return y


def render_styled(lines, opts=None):
    """渲染带特效的多行文字，返回 RGBA Image。

    opts 键：
      width, height, bg(None=透明), color, size, align, line_spacing, font_face
      outline: (color, width) 描边
      shadow: {"color":(r,g,b,a), "dx":int, "dy":int, "blur":int}
      glow: {"color":(r,g,b,a), "radius":int}
      gradient: [c1, c2] 垂直渐变填充（覆盖 color）
    """
    opts = opts or {}
    width = int(opts.get("width", 600))
    height = int(opts.get("height", 220))
    bg = opts.get("bg")
    color = opts.get("color", (233, 241, 248, 255))
    align = opts.get("align", "center")
    spacing = float(opts.get("line_spacing", 1.35))
    face = int(opts.get("font_face", 0))
    shadow = opts.get("shadow")
    glow = opts.get("glow")
    outline = opts.get("outline")
    gradient = opts.get("gradient")

    lines = [ln for ln in lines]
    size = opts.get("size", 0)
    if not size or int(size) <= 0:
        size = 48
    else:
        size = int(size)
    font = _load_font(size, face)
    line_h = int(size * spacing)
    total_h = line_h * len(lines)
    y0 = max(0, (height - total_h) // 2)
    anchor = _ALIGN_ANCHOR.get(align, "ma")
    x = {"left": 0, "center": width / 2, "right": width}[align]

    canvas = Image.new("RGBA", (width, height), bg if bg is not None else (0, 0, 0, 0))

    # 发光层：描边膨胀后模糊，垫在文字下面
    if glow:
        layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        _draw_lines(layer, lines, font, anchor, x, y0, line_h,
                    fill=glow.get("color", color),
                    stroke_width=max(1, int(glow.get("radius", 4))),
                    stroke_fill=glow.get("color", color))
        radius = max(1, int(glow.get("radius", 4)))
        layer = layer.filter(ImageFilter.GaussianBlur(radius=radius))
        canvas = Image.alpha_composite(canvas, layer)

    # 阴影层：偏移 + 模糊
    if shadow:
        layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        _draw_lines(layer, lines, font, anchor,
                    x + int(shadow.get("dx", 2)), y0 + int(shadow.get("dy", 2)),
                    line_h, fill=shadow.get("color", (0, 0, 0, 200)))
        blur = int(shadow.get("blur", 3))
        if blur > 0:
            layer = layer.filter(ImageFilter.GaussianBlur(radius=blur))
        canvas = Image.alpha_composite(canvas, layer)

    # 主文字层
    if gradient:
        mask = Image.new("L", (width, height), 0)
        _draw_lines(mask, lines, font, anchor, x, y0, line_h, fill=255)
        top = gradient[0]
        bottom = gradient[1] if len(gradient) > 1 else gradient[0]
        grad = Image.new("RGBA", (1, height))
        for yy in range(height):
            t = yy / max(1, height - 1)
            grad.putpixel((0, yy), tuple(
                int(top[c] + (bottom[c] - top[c]) * t) for c in range(3)) + (255,))
        grad = grad.resize((width, height))
        main = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        main.paste(grad, (0, 0), mask)
        if outline:
            ol, ow = outline
            ring = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            _draw_lines(ring, lines, font, anchor, x, y0, line_h,
                        fill=ol, stroke_width=int(ow), stroke_fill=ol)
            main = Image.alpha_composite(ring, main)
        canvas = Image.alpha_composite(canvas, main)
    else:
        layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        _draw_lines(
            layer, lines, font, anchor, x, y0, line_h, fill=color,
            stroke_width=int(outline[1]) if outline else 0,
            stroke_fill=outline[0] if outline else None)
        canvas = Image.alpha_composite(canvas, layer)
    return canvas
