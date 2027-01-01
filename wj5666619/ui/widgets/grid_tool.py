"""参考网格线工具：在图上叠加可选间距的横竖参考线，纯 UI 接线。

网格在 media.image.grid；调用方：ui.pages.guide_page（作图坊菜单入口）。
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
from wj5666619.media.image.grid import overlay_grid
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_label

_COLORS = (
    ("白", "#ffffff"),
    ("黑", "#000000"),
    ("红", "#e74c3c"),
    ("黄", "#f1c40f"),
    ("青", "#3498db"),
)


class GridToolWidget(QWidget):
    """选图 → 间距 / 颜色 / 线宽 / 透明度 → 导出带网格 PNG。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("网格设置")
        ll = QVBoxLayout(left)

        ll.addWidget(QLabel("网格间距（px）"))
        self.spacing_slider = QSlider(Qt.Horizontal)
        self.spacing_slider.setRange(10, 200)
        self.spacing_slider.setValue(40)
        self.spacing_label = QLabel("40")
        self.spacing_label.setMinimumWidth(36)
        self.spacing_slider.valueChanged.connect(
            lambda v: self.spacing_label.setText(str(v)))
        s_row = QHBoxLayout()
        s_row.addWidget(self.spacing_slider)
        s_row.addWidget(self.spacing_label)
        ll.addLayout(s_row)
        self.spacing_slider.valueChanged.connect(self._reflow)

        ll.addWidget(QLabel("线条颜色"))
        self.color_combo = QComboBox()
        for name, hexv in _COLORS:
            self.color_combo.addItem(name, hexv)
        self.color_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.color_combo)

        ll.addWidget(QLabel("线宽"))
        self.width_slider = QSlider(Qt.Horizontal)
        self.width_slider.setRange(1, 5)
        self.width_slider.setValue(1)
        self.width_label = QLabel("1")
        self.width_label.setMinimumWidth(36)
        self.width_slider.valueChanged.connect(
            lambda v: self.width_label.setText(str(v)))
        w_row = QHBoxLayout()
        w_row.addWidget(self.width_slider)
        w_row.addWidget(self.width_label)
        ll.addLayout(w_row)
        self.width_slider.valueChanged.connect(self._reflow)

        ll.addWidget(QLabel("线条透明度"))
        self.alpha_slider = QSlider(Qt.Horizontal)
        self.alpha_slider.setRange(20, 255)
        self.alpha_slider.setValue(80)
        self.alpha_label = QLabel("80")
        self.alpha_label.setMinimumWidth(36)
        self.alpha_slider.valueChanged.connect(
            lambda v: self.alpha_label.setText(str(v)))
        a_row = QHBoxLayout()
        a_row.addWidget(self.alpha_slider)
        a_row.addWidget(self.alpha_label)
        ll.addLayout(a_row)
        self.alpha_slider.valueChanged.connect(self._reflow)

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
        self._result = overlay_grid(
            self._source,
            spacing=self.spacing_slider.value(),
            color=self.color_combo.currentData(),
            line_width=self.width_slider.value(),
            alpha=self.alpha_slider.value(),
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
        stem = os.path.splitext(os.path.basename(self.src_path))[0] or "grid"
        path = unique_path(os.path.join(out_dir, f"{stem}_grid.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出网格图", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "参考网格线", path)
            QMessageBox.information(self, "导出完成", "网格图片已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
