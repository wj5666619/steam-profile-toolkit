"""头像 + 昵称 + 边框合成：方形成品，头像圆形居上，昵称排在下方（纯 Pillow）。

对应「头像带昵称与边框」展示图；不碰 Qt / ffmpeg。调用方：作图坊头像合成工具 widget。
"""
from PIL import Image, ImageDraw

from wj5666619.media.geometry import cover_rect
from wj5666619.media.image.circle import mask_circle
from wj5666619.media.image.frame import apply_frame
from wj5666619.media.image.text_showcase import _load_font

DEFAULT_SIZE = 512


def compose_avatar(src, name="", opts=None):
    """返回 size×size 的新 RGBA Image。

    opts 键：
      size          成品边长（px），默认 512
      bg            底板色 (r,g,b[,a])
      avatar_scale  头像直径占边长比例（0.4–0.9）
      color         昵称文字色 (r,g,b[,a])
      frame_color   整体外框颜色（#rrggbb），None 不加框
      frame_width   整体外框粗细（px）
      circle        True 圆形头像，False 方形头像
    """
    opts = opts or {}
    size = max(64, int(opts.get("size", DEFAULT_SIZE)))
    bg = opts.get("bg", (24, 32, 44, 255))
    avatar_scale = float(max(0.4, min(0.9, opts.get("avatar_scale", 0.68))))
    color = opts.get("color", (233, 241, 248, 255))
    frame_color = opts.get("frame_color")
    frame_width = max(0, int(opts.get("frame_width", 0)))
    use_circle = bool(opts.get("circle", True))

    im = src.convert("RGBA")
    canvas = Image.new("RGBA", (size, size), bg)

    av = int(size * avatar_scale)
    x, y, w, h = cover_rect(im.width, im.height, av, av)
    avatar = im.crop((x, y, x + w, y + h)).resize((av, av), Image.LANCZOS)
    if use_circle:
        avatar = mask_circle(avatar, shape="circle")
    ax = (size - av) // 2
    ay = int(size * 0.10)
    canvas.alpha_composite(avatar, (ax, ay))

    name = str(name or "").strip()
    if name:
        draw = ImageDraw.Draw(canvas)
        fsize = int(size * 0.11)
        font = _load_font(fsize, 0)
        ny = ay + av + int(size * 0.06)
        draw.text((size / 2, ny), name, font=font, anchor="ma", fill=color)

    if frame_width > 0 and frame_color:
        canvas = apply_frame(canvas, border=frame_width, color=frame_color)
    return canvas
