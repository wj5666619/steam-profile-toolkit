"""图片放大工具：选图 → 选倍率 / 插值 / 锐化 → 导出放大 PNG。

纯 UI 接线；放大在 media.image.upscale。调用方：ui.pages.guide_page（作图坊菜单）。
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
from wj5666619.media.image.upscale import upscale_image
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_label

_METHODS = (("Lanczos（平滑）", "lanczos"), ("双三次", "bicubic"),
            ("双线性", "bilinear"), ("最近邻（硬边）", "nearest"))
_FACTORS = (("2×", 2), ("3×", 3), ("4×", 4))
_SHARPEN = (("关闭", 0.0), ("轻微", 0.3), ("中等", 0.6), ("较强", 0.9))


class UpscaleToolWidget(QWidget):
    """放大：选图 → 倍率 / 插值 / 锐化 → 导出 PNG。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("放大设置")
        ll = QVBoxLayout(left)
        self.btn_open = QPushButton("选择图片")
        self.btn_open.clicked.connect(self._open)
        ll.addWidget(self.btn_open)

        ll.addWidget(QLabel("放大倍率"))
        self.factor_combo = QComboBox()
        for name, val in _FACTORS:
            self.factor_combo.addItem(name, val)
        self.factor_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.factor_combo)

        ll.addWidget(QLabel("插值方式"))
        self.method_combo = QComboBox()
        for name, key in _METHODS:
            self.method_combo.addItem(name, key)
        self.method_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.method_combo)

        ll.addWidget(QLabel("锐化"))
        self.sharpen_combo = QComboBox()
        for name, val in _SHARPEN:
            self.sharpen_combo.addItem(name, val)
        self.sharpen_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.sharpen_combo)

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
        self._result = upscale_image(
            self._source,
            factor=self.factor_combo.currentData(),
            method=self.method_combo.currentData(),
            sharpen=self.sharpen_combo.currentData(),
        )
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
            QMessageBox.warning(self, "导出失败", "请先选择图片。")
            return
        out_dir = saved_output_dir()
        stem = os.path.splitext(os.path.basename(self.src_path))[0] or "upscale"
        factor = self.factor_combo.currentData()
        path = unique_path(os.path.join(out_dir, f"{stem}_{factor}x.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出放大图", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "图片放大", path)
            QMessageBox.information(self, "导出完成", "放大图片已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
