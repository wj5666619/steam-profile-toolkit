"""多图拼版工具：把多张图按版式排成一张拼图，纯 UI 接线。

拼版在 media.image.collage；调用方：ui.pages.guide_page（作图坊菜单入口）。
"""
import os

from PIL import Image, ImageOps
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from wj5666619.common.net import describe
from wj5666619.common.paths import unique_path
from wj5666619.media.image.collage import compose, square_compose
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_html, empty_label

_LAYOUTS = (("网格", "grid"), ("横排", "row"), ("竖排", "column"),
            ("长条", "strip"), ("方格墙", "squares"))
_SIZES = (("竖版 630×720", (630, 720)), ("方形 600×600", (600, 600)),
          ("宽幅 630×215", (630, 215)), ("背景 1920×1080", (1920, 1080)))
_GAPS = (("无间距", 0), ("8 px", 8), ("16 px", 16), ("24 px", 24))
_BG = (
    ("透明", (0, 0, 0, 0)),
    ("白", (255, 255, 255)),
    ("深灰", (40, 44, 52)),
    ("深蓝", (24, 36, 56)),
)
_SQUARE_CELL = 150


class CollageToolWidget(QWidget):
    """拼版：追加多张图 → 版式 / 画布 / 间距 / 底色 → 导出 PNG。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("图片列表")
        ll = QVBoxLayout(left)
        self.list = QListWidget()
        ll.addWidget(self.list, 1)
        self.btn_add = QPushButton("添加图片")
        self.btn_add.clicked.connect(self._add)
        ll.addWidget(self.btn_add)
        self.btn_remove = QPushButton("移除选中")
        self.btn_remove.clicked.connect(self._remove_selected)
        ll.addWidget(self.btn_remove)
        self.btn_clear = QPushButton("清空列表")
        self.btn_clear.clicked.connect(self._clear)
        ll.addWidget(self.btn_clear)
        root.addWidget(left, 2)

        right = QGroupBox("拼版设置")
        rl = QVBoxLayout(right)

        rl.addWidget(QLabel("版式"))
        self.layout_combo = QComboBox()
        for name, key in _LAYOUTS:
            self.layout_combo.addItem(name, key)
        self.layout_combo.currentIndexChanged.connect(self._reflow)
        rl.addWidget(self.layout_combo)

        rl.addWidget(QLabel("每行格数（方格墙）"))
        self.cols_spin = QSpinBox()
        self.cols_spin.setRange(1, 12)
        self.cols_spin.setValue(4)
        self.cols_spin.valueChanged.connect(self._reflow)
        rl.addWidget(self.cols_spin)

        rl.addWidget(QLabel("画布尺寸"))
        self.size_combo = QComboBox()
        for name, size in _SIZES:
            self.size_combo.addItem(name, size)
        self.size_combo.currentIndexChanged.connect(self._reflow)
        rl.addWidget(self.size_combo)

        rl.addWidget(QLabel("间距"))
        self.gap_combo = QComboBox()
        for name, val in _GAPS:
            self.gap_combo.addItem(name, val)
        self.gap_combo.currentIndexChanged.connect(self._reflow)
        rl.addWidget(self.gap_combo)

        rl.addWidget(QLabel("底色"))
        self.bg_combo = QComboBox()
        for name, rgb in _BG:
            self.bg_combo.addItem(name, rgb)
        self.bg_combo.currentIndexChanged.connect(self._reflow)
        rl.addWidget(self.bg_combo)

        self.preview = empty_label("暂无图片", "先在左侧添加图片")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(280, 280)
        rl.addWidget(self.preview, 1)

        self.btn_export = QPushButton("导出 PNG")
        self.btn_export.setProperty("role", "primary")
        self.btn_export.clicked.connect(self._export)
        rl.addWidget(self.btn_export)
        root.addWidget(right, 1)

        self._images: list[Image.Image] = []
        self._result = None

    def _add(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "添加图片", "", "图片 (*.png *.jpg *.jpeg *.webp *.bmp)")
        for path in paths:
            try:
                with Image.open(path) as original:
                    im = ImageOps.exif_transpose(original).convert("RGBA")
            except Exception as error:
                QMessageBox.warning(self, "打开失败", f"{os.path.basename(path)}：{describe(error)}")
                continue
            self._images.append(im)
            self.list.addItem(os.path.basename(path))
        self._reflow()

    def _remove_selected(self):
        rows = sorted((self.list.row(item) for item in self.list.selectedItems()),
                      reverse=True)
        for row in rows:
            self.list.takeItem(row)
            del self._images[row]
        self._reflow()

    def _clear(self):
        self._images.clear()
        self.list.clear()
        self._reflow()

    def _reflow(self):
        if not self._images:
            self._result = None
            self.preview.setText(empty_html("暂无图片", "先在左侧添加图片"))
            return
        layout = self.layout_combo.currentData()
        self.size_combo.setEnabled(layout != "squares")
        try:
            if layout == "squares":
                self._result = square_compose(
                    self._images,
                    cell=_SQUARE_CELL,
                    cols=self.cols_spin.value(),
                    gap=self.gap_combo.currentData(),
                    background=self.bg_combo.currentData(),
                )
            else:
                self._result = compose(
                    self._images,
                    layout=layout,
                    size=self.size_combo.currentData(),
                    gap=self.gap_combo.currentData(),
                    background=self.bg_combo.currentData(),
                )
        except Exception as error:
            self._result = None
            self.preview.setText(describe(error))
            return
        self._show_preview()

    def _show_preview(self):
        img = self._result
        qimg = QImage(img.tobytes(), img.width, img.height,
                      img.width * 4, QImage.Format_RGBA8888).copy()
        pix = QPixmap.fromImage(qimg).scaled(
            280, 280, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.preview.setPixmap(pix)

    def _export(self):
        if self._result is None:
            QMessageBox.warning(self, "导出失败", "请先添加至少一张图片。")
            return
        out_dir = saved_output_dir()
        path = unique_path(os.path.join(out_dir, "collage.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出拼版图", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "多图拼版", path)
            QMessageBox.information(self, "导出完成", "拼版图片已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
