"""滤镜预设工具：选图 → 成套滤镜 look → 强度可调，实时预览导出 PNG。

预设组合在 media.image.filters；调用方：ui.pages.guide_page（作图坊菜单入口）。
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
    QSlider,
    QVBoxLayout,
    QWidget,
)

from wj5666619.common.net import describe
from wj5666619.common.paths import unique_path
from wj5666619.media.image.filters import PRESETS, apply_preset, preset_label
from wj5666619.ui.paths import remember_output_dir, saved_output_dir
from wj5666619.ui.widgets.empty_state import empty_label


class FilterPresetToolWidget(QWidget):
    """选图 → 选预设与强度 → 预览导出。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("滤镜预设")
        ll = QVBoxLayout(left)
        ll.addWidget(QLabel("预设"))
        self.preset_combo = QComboBox()
        for key in PRESETS:
            self.preset_combo.addItem(preset_label(key), key)
        ll.addWidget(self.preset_combo)

        ll.addWidget(QLabel("强度"))
        row = QHBoxLayout()
        self.strength_slider = QSlider(Qt.Horizontal)
        self.strength_slider.setRange(0, 100)
        self.strength_slider.setValue(100)
        self.strength_label = QLabel("100")
        self.strength_label.setMinimumWidth(36)
        self.strength_slider.valueChanged.connect(
            lambda v: self.strength_label.setText(str(v)))
        row.addWidget(self.strength_slider)
        row.addWidget(self.strength_label)
        ll.addLayout(row)

        self.btn_open = QPushButton("选择图片")
        self.btn_open.clicked.connect(self._open)
        ll.addWidget(self.btn_open)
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
        self.preset_combo.currentIndexChanged.connect(self._reflow)
        self.strength_slider.valueChanged.connect(self._reflow)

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
        key = self.preset_combo.currentData()
        strength = self.strength_slider.value() / 100.0
        self._result = apply_preset(self._source, key, strength)
        self._show_preview()

    def _show_preview(self):
        img = self._result
        qimg = QImage(img.tobytes(), img.width, img.height,
                      img.width * 4, QImage.Format_RGBA8888).copy()
        self.preview.setPixmap(QPixmap.fromImage(qimg).scaled(
            280, 280, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def _export(self):
        if self._result is None:
            QMessageBox.warning(self, "导出失败", "请先选择图片。")
            return
        out_dir = saved_output_dir()
        stem = os.path.splitext(os.path.basename(self.src_path))[0] or "filter"
        path = unique_path(os.path.join(out_dir, f"{stem}_filter.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出滤镜图", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", preset_label(self.preset_combo.currentData()), path)
            QMessageBox.information(self, "导出完成", "滤镜图片已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
