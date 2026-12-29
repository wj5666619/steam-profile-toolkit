"""ASCII 字符画：把图片转成字符画 PNG（纯 Pillow）。

不碰 Qt、不调 ffmpeg；调用方：作图坊字符画工具 widget。
"""
from PIL import Image, ImageDraw, ImageFont

from wj5666619.common.paths import resource_path

_FONT_CANDIDATES = ("msyh.ttc", "simhei.ttf", "simsun.ttc")
# 稀疏 → 稠密的灰度字符梯度
_CHARS = " .:-=+*#%@"


def _load_font(size):
    deco = resource_path("data/resource/fonts/ShanHaiXiaRiYanHuoW-2.ttf")
    for face in (*_FONT_CANDIDATES, deco):
        if not face:
            continue
        try:
            return ImageFont.truetype(face, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def ascii_art(im, cols=80, *, char_color=(255, 255, 255),
              bg=(20, 28, 38, 255), cell=(10, 16)):
    """返回字符画 RGBA Image。cols 为列数，行数按字符宽高比自动推算。"""
    gray = im.convert("L")
    w, h = gray.size
    rows = max(1, round(cols * h / w * 0.5))
    small = gray.resize((cols, rows), Image.Resampling.BILINEAR)

    cw, ch = cell
    out = Image.new("RGBA", (cols * cw, rows * ch), bg)
    draw = ImageDraw.Draw(out)
    font = _load_font(13)
    px = small.load()
    for y in range(rows):
        for x in range(cols):
            v = px[x, y]
            idx = min(len(_CHARS) - 1, v * (len(_CHARS) - 1) // 255)
            draw.text((x * cw, y * ch), _CHARS[idx],
                      font=font, fill=tuple(char_color) + (255,))
    return out
