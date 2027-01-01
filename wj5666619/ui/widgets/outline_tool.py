"""贴纸描边外扩工具：沿轮廓向外膨胀一圈纯色描边，纯 UI 接线。

描边在 media.image.sticker_outline；调用方：ui.pages.guide_page（作图坊菜单入口）。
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
from wj5666619.media.image.sticker_outline import outline_sticker
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_label

_COLORS = (
    ("白", "#ffffff"),
    ("黑", "#000000"),
    ("红", "#e74c3c"),
    ("黄", "#f1c40f"),
    ("蓝", "#3498db"),
    ("深灰", "#282c34"),
)


class OutlineToolWidget(QWidget):
    """选图 → 描边宽度 / 颜色 / 是否扩画布 → 导出 PNG。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("描边设置")
        ll = QVBoxLayout(left)

        ll.addWidget(QLabel("描边宽度（px）"))
        self.width_slider = QSlider(Qt.Horizontal)
        self.width_slider.setRange(1, 60)
        self.width_slider.setValue(10)
        self.width_label = QLabel("10")
        self.width_label.setMinimumWidth(36)
        self.width_slider.valueChanged.connect(
            lambda v: self.width_label.setText(str(v)))
        w_row = QHBoxLayout()
        w_row.addWidget(self.width_slider)
        w_row.addWidget(self.width_label)
        ll.addLayout(w_row)
        self.width_slider.valueChanged.connect(self._reflow)

        ll.addWidget(QLabel("描边颜色"))
        self.color_combo = QComboBox()
        for name, hexv in _COLORS:
            self.color_combo.addItem(name, hexv)
        self.color_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.color_combo)

        self.expand_check = QCheckBox("画布四周留出描边空间")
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
        self._result = outline_sticker(
            self._source,
            width=self.width_slider.value(),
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
        stem = os.path.splitext(os.path.basename(self.src_path))[0] or "outline"
        path = unique_path(os.path.join(out_dir, f"{stem}_outline.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出描边图", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "贴纸描边", path)
            QMessageBox.information(self, "导出完成", "描边图片已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
