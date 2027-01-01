"""dot art 像素点阵：网格数据与出图（纯算术 + Pillow，不碰 Qt）。

不负责：不处理鼠标交互、不保存文件；由 UI 层维护网格状态并取返回的 Image。
调用方：ui dot art 页。

双色点阵：1=前景色，0=背景色（背景可为透明）。
"""

from PIL import Image


def new_grid(rows, cols, fill=0):
    """新建 rows×cols 网格，默认全背景色。"""
    return [[fill for _ in range(cols)] for _ in range(rows)]


def toggle(grid, row, col, value=None):
    """翻转指定格子；传 value 时直接置为该值。返回是否前景。"""
    if not (0 <= row < len(grid) and 0 <= col < len(grid[0])):
        return None
    if value is None:
        value = 0 if grid[row][col] else 1
    grid[row][col] = value
    return value


def clear(grid, value=0):
    for row in grid:
        for c in range(len(row)):
            row[c] = value


def render(grid, cell=16, fg=(255, 255, 255, 255), bg=None, grid_lines=False):
    """网格 → RGBA 像素图。

    cell: 每格边长(px)；bg=None 透明底；grid_lines 画浅色分隔线（预览用，导出一般关）。
    """
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    canvas = Image.new("RGBA", (cols * cell, rows * cell), bg if bg is not None else (0, 0, 0, 0))
    px = canvas.load()
    line = (255, 255, 255, 28)
    for r in range(rows):
        for c in range(cols):
            color = fg if grid[r][c] else (bg if bg is not None else (0, 0, 0, 0))
            for y in range(r * cell, (r + 1) * cell):
                for x in range(c * cell, (c + 1) * cell):
                    px[x, y] = color
            if grid_lines:
                for k in range(cell):
                    px[c * cell + k, r * cell + cell - 1] = line
                    px[c * cell + cell - 1, r * cell + k] = line
    return canvas
