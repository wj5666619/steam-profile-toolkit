"""自动裁边工具：去除四周透明或纯色背景边距，纯 UI 接线。

裁边在 media.image.trim；调用方：ui.pages.guide_page（作图坊菜单入口）。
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
from wj5666619.media.image.trim import trim
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_label

# 背景模式：(键, 显示名, 背景色元组或 None=透明)
_MODES = (
    ("auto", "透明边距", None),
    ("white", "纯白背景", (255, 255, 255)),
    ("black", "纯黑背景", (0, 0, 0)),
)


class TrimToolWidget(QWidget):
    """裁边：选图 → 选背景色与容差 → 导出 PNG。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("裁边设置")
        ll = QVBoxLayout(left)

        ll.addWidget(QLabel("背景"))
        self.mode_combo = QComboBox()
        for key, name, _ in _MODES:
            self.mode_combo.addItem(name, key)
        self.mode_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.mode_combo)

        ll.addWidget(QLabel("容差"))
        self.tol_slider = QSlider(Qt.Horizontal)
        self.tol_slider.setRange(0, 60)
        self.tol_label = QLabel("0")
        self.tol_label.setMinimumWidth(36)
        self.tol_slider.valueChanged.connect(
            lambda v: self.tol_label.setText(str(v)))
        tol_row = QHBoxLayout()
        tol_row.addWidget(self.tol_slider)
        tol_row.addWidget(self.tol_label)
        ll.addLayout(tol_row)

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
        mode = self.mode_combo.currentData()
        color = dict((k, c) for k, _, c in _MODES)[mode]
        self._result = trim(self._source, tolerance=self.tol_slider.value(),
                             color=color)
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
        stem = os.path.splitext(os.path.basename(self.src_path))[0] or "trim"
        path = unique_path(os.path.join(out_dir, f"{stem}_trim.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出裁边图", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "自动裁边", path)
            QMessageBox.information(self, "导出完成", "裁边图片已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
