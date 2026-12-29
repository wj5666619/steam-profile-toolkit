"""dot art 像素点阵编辑器：网格点选/拖动绘制，导出 PNG。

不负责：网格数据与出图在 media.image.dotart；这里只搭画布与交互。
调用方：ui.pages.guide_page（作图坊菜单入口）。
"""

import os

from PIL import Image
from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QColorDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from wj5666619.common.net import describe
from wj5666619.common.paths import unique_path
from wj5666619.media.image import dotart
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.text_tools import _swatch_qss


class DotGridCanvas(QWidget):
    """点阵画布：按下/拖动绘制与擦除。"""

    def __init__(self, rows=16, cols=16, parent=None):
        super().__init__(parent)
        self.rows = rows
        self.cols = cols
        self.grid = dotart.new_grid(rows, cols)
        self.fg = (255, 255, 255, 255)
        self.bg = (22, 30, 40, 255)
        self.transparent = False
        self._drawing = False
        self._paint_value = 1
        self.setMinimumSize(320, 320)
        self.setMouseTracking(True)

    def resize_grid(self, rows, cols):
        new = dotart.new_grid(rows, cols)
        for r in range(min(rows, self.rows)):
            for c in range(min(cols, self.cols)):
                new[r][c] = self.grid[r][c]
        self.rows, self.cols, self.grid = rows, cols, new
        self.update()

    def _cell_rect(self, row, col):
        cw = self.width() / self.cols
        ch = self.height() / self.rows
        x = int(col * cw)
        y = int(row * ch)
        return x, y, int(cw) - 1, int(ch) - 1

    def _hit(self, pos: QPoint):
        cw = self.width() / self.cols
        ch = self.height() / self.rows
        c = int(pos.x() / cw)
        r = int(pos.y() / ch)
        if 0 <= r < self.rows and 0 <= c < self.cols:
            return r, c
        return None

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, False)
        painter.fillRect(self.rect(), Qt.transparent)
        for r in range(self.rows):
            for c in range(self.cols):
                x, y, w, h = self._cell_rect(r, c)
                if self.grid[r][c]:
                    painter.fillRect(x, y, w, h, QColor(*self.fg))
                elif not self.transparent:
                    painter.fillRect(x, y, w, h, QColor(*self.bg))
        pen = QPen(QColor(255, 255, 255, 28))
        pen.setWidth(1)
        painter.setPen(pen)
        for c in range(self.cols + 1):
            x = int(c * self.width() / self.cols)
            painter.drawLine(x, 0, x, self.height())
        for r in range(self.rows + 1):
            y = int(r * self.height() / self.rows)
            painter.drawLine(0, y, self.width(), y)
        painter.end()

    def _apply(self, pos, value=None):
        hit = self._hit(pos)
        if not hit:
            return
        r, c = hit
        if value is None:
            value = 0 if self.grid[r][c] else 1
        dotart.toggle(self.grid, r, c, value)
        self.update()

    def mousePressEvent(self, event):
        hit = self._hit(event.position().toPoint())
        if not hit:
            return
        r, c = hit
        self._paint_value = 0 if self.grid[r][c] else 1
        self._drawing = True
        self._apply(event.position().toPoint(), self._paint_value)

    def mouseMoveEvent(self, event):
        if self._drawing:
            self._apply(event.position().toPoint(), self._paint_value)

    def mouseReleaseEvent(self, event):
        self._drawing = False


class DotArtToolWidget(QWidget):
    """点阵编辑器：网格尺寸、颜色、清空/反色/导出。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        # 左：参数
        left = QGroupBox("点阵设置")
        ll = QVBoxLayout(left)

        size_row = QHBoxLayout()
        size_row.addWidget(QLabel("行"))
        self.sp_rows = QSpinBox(); self.sp_rows.setRange(4, 48); self.sp_rows.setValue(16)
        self.sp_rows.valueChanged.connect(self._resize_grid)
        size_row.addWidget(self.sp_rows)
        size_row.addWidget(QLabel("列"))
        self.sp_cols = QSpinBox(); self.sp_cols.setRange(4, 48); self.sp_cols.setValue(16)
        self.sp_cols.valueChanged.connect(self._resize_grid)
        size_row.addWidget(self.sp_cols)
        ll.addLayout(size_row)

        color_row = QHBoxLayout()
        self.btn_fg = self._color_button("前景色", (255, 255, 255, 255))
        self.btn_bg = self._color_button("背景色", (22, 30, 40, 255))
        color_row.addWidget(self.btn_fg)
        color_row.addWidget(self.btn_bg)
        ll.addLayout(color_row)

        self.chk_transparent = QPushButton("透明背景")
        self.chk_transparent.setCheckable(True)
        self.chk_transparent.toggled.connect(self._on_transparent)
        ll.addWidget(self.chk_transparent)

        ll.addWidget(QLabel("导出边长(px/格)"))
        self.sp_cell = QSpinBox(); self.sp_cell.setRange(4, 64); self.sp_cell.setValue(16)
        ll.addWidget(self.sp_cell)

        self.btn_clear = QPushButton("清空")
        self.btn_clear.clicked.connect(self._clear)
        ll.addWidget(self.btn_clear)
        self.btn_invert = QPushButton("反色")
        self.btn_invert.clicked.connect(self._invert)
        ll.addWidget(self.btn_invert)

        self.btn_export = QPushButton("导出 PNG")
        self.btn_export.setProperty("role", "primary")
        self.btn_export.clicked.connect(self._export)
        ll.addWidget(self.btn_export)
        ll.addStretch(1)
        root.addWidget(left, 1)

        # 右：画布
        right = QGroupBox("画布")
        rl = QVBoxLayout(right)
        self.canvas = DotGridCanvas()
        rl.addWidget(self.canvas, 1)
        root.addWidget(right, 2)

    def _color_button(self, label, rgba):
        btn = QPushButton(label)
        btn._rgba = rgba
        btn.setStyleSheet(_swatch_qss(rgba))
        btn.clicked.connect(lambda _=False, b=btn: self._pick(b))
        return btn

    def _pick(self, btn):
        col = QColorDialog.getColor(QColor(*btn._rgba), self, btn.text())
        if not col.isValid():
            return
        btn._rgba = (col.red(), col.green(), col.blue(), 255)
        btn.setStyleSheet(_swatch_qss(btn._rgba))
        self._sync_canvas()

    def _on_transparent(self, on):
        self.canvas.transparent = on
        self.canvas.update()

    def _sync_canvas(self):
        self.canvas.fg = self.btn_fg._rgba
        self.canvas.bg = self.btn_bg._rgba
        self.canvas.update()

    def _resize_grid(self):
        self.canvas.resize_grid(self.sp_rows.value(), self.sp_cols.value())

    def _clear(self):
        dotart.clear(self.canvas.grid, 0)
        self.canvas.update()

    def _invert(self):
        for r in range(self.canvas.rows):
            for c in range(self.canvas.cols):
                self.canvas.grid[r][c] = 1 - self.canvas.grid[r][c]
        self.canvas.update()

    def _export(self):
        try:
            im = dotart.render(
                self.canvas.grid,
                cell=self.sp_cell.value(),
                fg=self.btn_fg._rgba,
                bg=None if self.chk_transparent.isChecked() else self.btn_bg._rgba,
            )
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
            return
        out_dir = saved_output_dir()
        path = unique_path(os.path.join(out_dir, "dotart.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出 dot art", path, "PNG (*.png)")
        if not path:
            return
        try:
            im.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "像素点阵", path)
            QMessageBox.information(self, "导出完成", "像素图已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
