"""图像调节工具：亮度 / 对比度 / 饱和度 / 锐度 / 色相 / 模糊，滑杆实时预览。

纯 UI 接线；调节在 media.image.adjust。
调用方：ui.pages.guide_page（作图坊菜单入口）。
"""
import os

from PIL import Image, ImageOps
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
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
from wj5666619.media.image.adjust import adjust
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_label

# 滑杆条目：(键, 显示名, 最小, 最大, 默认, 是否倍率)
_SLIDERS = (
    ("brightness", "亮度", 0, 200, 100, True),
    ("contrast", "对比度", 0, 200, 100, True),
    ("saturation", "饱和度", 0, 200, 100, True),
    ("sharpness", "锐度", 0, 200, 100, True),
    ("hue", "色相", -180, 180, 0, False),
    ("blur", "模糊", 0, 20, 0, False),
)


class AdjustToolWidget(QWidget):
    """图像调节：选图 → 滑杆调参 → 导出 PNG。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("调节")
        ll = QVBoxLayout(left)
        self._sliders = {}
        self._values = {}

        for key, name, lo, hi, default, _ in _SLIDERS:
            row = QHBoxLayout()
            row.addWidget(QLabel(name))
            slider = QSlider(Qt.Horizontal)
            slider.setRange(lo, hi)
            slider.setValue(default)
            value_label = QLabel(str(default))
            value_label.setMinimumWidth(36)
            slider.valueChanged.connect(lambda v, k=key, lb=value_label: self._on_change(k, v, lb))
            row.addWidget(slider)
            row.addWidget(value_label)
            ll.addLayout(row)
            self._sliders[key] = slider
            self._values[key] = default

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

    def _on_change(self, key, value, label):
        self._values[key] = value
        label.setText(str(value))
        self._reflow()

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

    def _params(self):
        p = {}
        for key, _, _, _, _, is_ratio in _SLIDERS:
            v = self._values[key]
            p[key] = v / 100.0 if is_ratio else float(v)
        return p

    def _reflow(self):
        if self._source is None:
            return
        self._result = adjust(self._source, **self._params())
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
        stem = os.path.splitext(os.path.basename(self.src_path))[0] or "adjust"
        path = unique_path(os.path.join(out_dir, f"{stem}_adjust.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出调节图", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "图像调节", path)
            QMessageBox.information(self, "导出完成", "调节图片已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
