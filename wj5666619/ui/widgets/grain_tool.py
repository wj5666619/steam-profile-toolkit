"""胶片颗粒工具：叠加亮度/彩色噪点，滑杆实时预览导出，纯 UI 接线。

颗粒在 media.image.grain；调用方：ui.pages.guide_page（作图坊菜单入口）。
"""
import os

from PIL import Image, ImageOps
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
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
from wj5666619.media.image.grain import grain
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_label


class GrainToolWidget(QWidget):
    """颗粒：选图 → 强度 / 彩色颗粒 → 导出 PNG。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("颗粒设置")
        ll = QVBoxLayout(left)

        ll.addWidget(QLabel("强度"))
        self.amount_slider = QSlider(Qt.Horizontal)
        self.amount_slider.setRange(0, 100)
        self.amount_slider.setValue(12)
        self.amount_label = QLabel("12")
        self.amount_label.setMinimumWidth(36)
        self.amount_slider.valueChanged.connect(
            lambda v: self.amount_label.setText(str(v)))
        amt_row = QHBoxLayout()
        amt_row.addWidget(self.amount_slider)
        amt_row.addWidget(self.amount_label)
        ll.addLayout(amt_row)
        self.amount_slider.valueChanged.connect(self._reflow)

        self.color_check = QCheckBox("彩色颗粒（各通道独立噪点）")
        self.color_check.stateChanged.connect(self._reflow)
        ll.addWidget(self.color_check)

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
        self._result = grain(
            self._source,
            amount=self.amount_slider.value(),
            colored=self.color_check.isChecked(),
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
        stem = os.path.splitext(os.path.basename(self.src_path))[0] or "grain"
        path = unique_path(os.path.join(out_dir, f"{stem}_grain.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出颗粒图", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "胶片颗粒", path)
            QMessageBox.information(self, "导出完成", "颗粒图片已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
