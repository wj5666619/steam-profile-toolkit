"""长图竖排工坊：把一张竖/横图按 列×行 网格切成面板（纯 Pillow）。

区别于横向单行五等分（quint）：本模块支持多行，适配长图拆成多列堆叠的工坊
长条。面板按行优先顺序返回，顺序即上传顺序。不碰 Qt / ffmpeg。
"""
from PIL import Image

from wj5666619.media.geometry import cover_rect

DEFAULT_PANEL_W = 150


def split_long_workshop(src, cols=5, rows=3, panel_w=DEFAULT_PANEL_W, panel_h=None):
    """返回 list[Image]，共 cols×rows 块面板。

    cols    : 列数（≥1），工坊展示柜一般为 5
    rows    : 行数（≥1），长图可取 2–3
    panel_w : 面板宽（px）
    panel_h : 面板高（px），缺省与 panel_w 相等（方砖）
    """
    im = src.convert("RGBA")
    cols = max(1, int(cols))
    rows = max(1, int(rows))
    panel_w = max(16, int(panel_w))
    panel_h = max(16, int(panel_h if panel_h is not None else panel_w))

    cw = max(1, im.width // cols)
    ch = max(1, im.height // rows)
    panels = []
    for r in range(rows):
        for c in range(cols):
            cell = im.crop((c * cw, r * ch, (c + 1) * cw, (r + 1) * ch))
            x, y, w, h = cover_rect(cell.width, cell.height, panel_w, panel_h)
            panel = cell.crop((x, y, x + w, y + h)).resize(
                (panel_w, panel_h), Image.LANCZOS)
            panels.append(panel)
    return panels
