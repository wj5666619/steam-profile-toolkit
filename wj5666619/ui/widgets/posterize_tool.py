"""色阶工具：色调分离（色阶量化）或阈值二值剪影，纯 UI 接线。

色阶在 media.image.posterize；调用方：ui.pages.guide_page（作图坊菜单入口）。
"""
import os

from PIL import Image, ImageOps
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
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
from wj5666619.media.image.posterize import posterize, threshold
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_label

_MODES = (("色调分离", "posterize"), ("阈值剪影", "threshold"))
_LEVELS = (2, 4, 8, 16, 32, 64)


class PosterizeToolWidget(QWidget):
    """色阶：选图 → 色调分离或阈值剪影 → 导出 PNG。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("色阶设置")
        ll = QVBoxLayout(left)

        ll.addWidget(QLabel("模式"))
        self.mode_combo = QComboBox()
        for name, key in _MODES:
            self.mode_combo.addItem(name, key)
        self.mode_combo.currentIndexChanged.connect(self._on_mode)
        ll.addWidget(self.mode_combo)

        self.param_label = QLabel("色阶数")
        ll.addWidget(self.param_label)
        self.param_slider = QSlider(Qt.Horizontal)
        self.param_slider.setRange(2, 64)
        self.param_slider.setValue(4)
        self.param_value = QLabel("4")
        self.param_value.setMinimumWidth(36)
        self.param_slider.valueChanged.connect(self._on_param)
        p_row = QHBoxLayout()
        p_row.addWidget(self.param_slider)
        p_row.addWidget(self.param_value)
        ll.addLayout(p_row)

        self.inverse_check = QCheckBox("反相（低于阈值为前景）")
        self.inverse_check.stateChanged.connect(self._reflow)
        ll.addWidget(self.inverse_check)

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
        self._on_mode()

    def _on_mode(self):
        if self.mode_combo.currentData() == "threshold":
            self.param_label.setText("阈值")
            self.param_slider.setRange(0, 255)
            self.param_slider.setValue(128)
            self.inverse_check.setEnabled(True)
        else:
            self.param_label.setText("色阶数")
            self.param_slider.setRange(2, 64)
            self.param_slider.setValue(4)
            self.inverse_check.setEnabled(False)
        self._reflow()

    def _on_param(self, v):
        self.param_value.setText(str(v))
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

    def _reflow(self):
        if self._source is None:
            return
        if self.mode_combo.currentData() == "threshold":
            self._result = threshold(
                self._source, level=self.param_slider.value(),
                inverse=self.inverse_check.isChecked())
        else:
            self._result = posterize(self._source, levels=self.param_slider.value())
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
        stem = os.path.splitext(os.path.basename(self.src_path))[0] or "poster"
        path = unique_path(os.path.join(out_dir, f"{stem}_poster.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出色阶图", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "色阶处理", path)
            QMessageBox.information(self, "导出完成", "色阶图片已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
