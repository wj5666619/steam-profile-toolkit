"""背景填充工具：给透明图铺纯色或渐变底，导出 PNG。

纯 UI 接线；填充在 media.image.background。
调用方：ui.pages.guide_page（作图坊菜单入口）。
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
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from wj5666619.common.net import describe
from wj5666619.common.paths import unique_path
from wj5666619.media.image.background import fill_background
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_label

_MODES = (
    ("纯色", "solid"),
    ("垂直渐变", "v"),
    ("水平渐变", "h"),
    ("对角渐变", "diag"),
)
_COLORS = (
    ("白", (255, 255, 255)),
    ("深灰", (40, 44, 52)),
    ("深蓝", (24, 36, 56)),
    ("品牌蓝", (102, 163, 210)),
    ("深紫", (60, 40, 90)),
    ("深绿", (20, 50, 40)),
)
_GRADIENTS = (
    ("蓝调", (24, 36, 56), (120, 180, 220)),
    ("紫粉", (60, 40, 90), (230, 160, 190)),
    ("青绿", (20, 50, 40), (170, 220, 160)),
    ("明暗", (30, 30, 36), (235, 235, 240)),
)


class BackgroundToolWidget(QWidget):
    """背景填充：选图 → 纯色或渐变底色 → 导出 PNG。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("背景设置")
        ll = QVBoxLayout(left)

        self.btn_open = QPushButton("选择图片")
        self.btn_open.clicked.connect(self._open)
        ll.addWidget(self.btn_open)

        ll.addWidget(QLabel("背景类型"))
        self.mode_combo = QComboBox()
        for name, key in _MODES:
            self.mode_combo.addItem(name, key)
        self.mode_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.mode_combo)

        ll.addWidget(QLabel("配色"))
        self.grad_combo = QComboBox()
        for name, c1, c2 in _GRADIENTS:
            self.grad_combo.addItem(name, (c1, c2))
        self.grad_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.grad_combo)

        ll.addWidget(QLabel("纯色（非渐变时）"))
        self.solid_combo = QComboBox()
        for name, rgb in _COLORS:
            self.solid_combo.addItem(name, rgb)
        self.solid_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.solid_combo)

        self.btn_export = QPushButton("导出 PNG")
        self.btn_export.setProperty("role", "primary")
        self.btn_export.clicked.connect(self._export)
        ll.addWidget(self.btn_export)
        ll.addStretch(1)
        root.addWidget(left, 1)

        right = QGroupBox("预览")
        rl = QVBoxLayout(right)
        self.preview = empty_label("暂无图片", "选择或拖入图片后在此预览")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(280, 280)
        rl.addWidget(self.preview, 1)
        root.addWidget(right, 2)

        self._source = None
        self._result = None
        self.src_path = ""

    def _open(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择图片", "", "图片 (*.png *.jpg *.jpeg *.webp *.bmp)")
        if not path:
            return
        try:
            with Image.open(path) as original:
                self._source = ImageOps.exif_transpose(original).convert("RGBA")
            self.src_path = path
        except Exception as error:
            QMessageBox.warning(self, "打开失败", describe(error))
            return
        self._reflow()

    def _reflow(self):
        if self._source is None:
            return
        mode = self.mode_combo.currentData()
        if mode == "solid":
            self._result = fill_background(self._source, color=self.solid_combo.currentData())
        else:
            c1, c2 = self.grad_combo.currentData()
            self._result = fill_background(
                self._source, gradient=(c1, c2), direction=mode)
        self._show_preview()

    def _show_preview(self):
        img = self._result
        # QImage 必须 .copy()：临时 bytes 被回收后悬空会崩在 paintEvent。
        qimg = QImage(img.tobytes(), img.width, img.height,
                      img.width * 4, QImage.Format_RGBA8888).copy()
        pix = QPixmap.fromImage(qimg).scaled(
            280, 280, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.preview.setPixmap(pix)

    def _export(self):
        if self._result is None:
            QMessageBox.warning(self, "导出失败", "请先选择图片。")
            return
        out_dir = saved_output_dir()
        stem = os.path.splitext(os.path.basename(self.src_path))[0] or "background"
        path = unique_path(os.path.join(out_dir, f"{stem}_bg.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出背景填充图", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "背景填充", path)
            QMessageBox.information(self, "导出完成", "背景填充图已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
