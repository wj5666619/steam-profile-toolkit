"""投影阴影工具：给贴纸 / 头像加偏移、模糊、半透明的悬浮阴影，纯 UI 接线。

投影在 media.image.shadow；调用方：ui.pages.guide_page（作图坊菜单入口）。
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
from wj5666619.media.image.shadow import drop_shadow
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_label

_COLORS = (
    ("黑", "#000000"),
    ("深灰", "#282c34"),
    ("深蓝", "#1a2438"),
    ("棕", "#3b2a20"),
)


class ShadowToolWidget(QWidget):
    """选图 → 偏移 / 模糊 / 不透明度 / 颜色 → 导出带阴影 PNG。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("阴影设置")
        ll = QVBoxLayout(left)

        ll.addWidget(QLabel("横向偏移（px）"))
        self.dx_slider = QSlider(Qt.Horizontal)
        self.dx_slider.setRange(-40, 40)
        self.dx_slider.setValue(8)
        self.dx_label = QLabel("8")
        self.dx_label.setMinimumWidth(36)
        self.dx_slider.valueChanged.connect(
            lambda v: self.dx_label.setText(str(v)))
        dx_row = QHBoxLayout()
        dx_row.addWidget(self.dx_slider)
        dx_row.addWidget(self.dx_label)
        ll.addLayout(dx_row)
        self.dx_slider.valueChanged.connect(self._reflow)

        ll.addWidget(QLabel("纵向偏移（px）"))
        self.dy_slider = QSlider(Qt.Horizontal)
        self.dy_slider.setRange(-40, 40)
        self.dy_slider.setValue(10)
        self.dy_label = QLabel("10")
        self.dy_label.setMinimumWidth(36)
        self.dy_slider.valueChanged.connect(
            lambda v: self.dy_label.setText(str(v)))
        dy_row = QHBoxLayout()
        dy_row.addWidget(self.dy_slider)
        dy_row.addWidget(self.dy_label)
        ll.addLayout(dy_row)
        self.dy_slider.valueChanged.connect(self._reflow)

        ll.addWidget(QLabel("模糊半径"))
        self.blur_slider = QSlider(Qt.Horizontal)
        self.blur_slider.setRange(0, 40)
        self.blur_slider.setValue(10)
        self.blur_label = QLabel("10")
        self.blur_label.setMinimumWidth(36)
        self.blur_slider.valueChanged.connect(
            lambda v: self.blur_label.setText(str(v)))
        b_row = QHBoxLayout()
        b_row.addWidget(self.blur_slider)
        b_row.addWidget(self.blur_label)
        ll.addLayout(b_row)
        self.blur_slider.valueChanged.connect(self._reflow)

        ll.addWidget(QLabel("阴影不透明度"))
        self.op_slider = QSlider(Qt.Horizontal)
        self.op_slider.setRange(0, 255)
        self.op_slider.setValue(128)
        self.op_label = QLabel("128")
        self.op_label.setMinimumWidth(36)
        self.op_slider.valueChanged.connect(
            lambda v: self.op_label.setText(str(v)))
        o_row = QHBoxLayout()
        o_row.addWidget(self.op_slider)
        o_row.addWidget(self.op_label)
        ll.addLayout(o_row)
        self.op_slider.valueChanged.connect(self._reflow)

        ll.addWidget(QLabel("阴影颜色"))
        self.color_combo = QComboBox()
        for name, hexv in _COLORS:
            self.color_combo.addItem(name, hexv)
        self.color_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.color_combo)

        self.expand_check = QCheckBox("画布四周留出阴影空间")
        self.expand_check.setChecked(True)
        self.expand_check.toggled.connect(self._reflow)
        ll.addWidget(self.expand_check)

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
        self._result = drop_shadow(
            self._source,
            offset=(self.dx_slider.value(), self.dy_slider.value()),
            blur=self.blur_slider.value(),
            opacity=self.op_slider.value(),
            color=self.color_combo.currentData(),
            expand_canvas=self.expand_check.isChecked(),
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
        stem = os.path.splitext(os.path.basename(self.src_path))[0] or "shadow"
        path = unique_path(os.path.join(out_dir, f"{stem}_shadow.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出阴影图", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "投影阴影", path)
            QMessageBox.information(self, "导出完成", "阴影图片已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
