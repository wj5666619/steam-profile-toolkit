"""圆形 / 椭圆头像工具：套遮罩导出透明底 PNG，纯 UI 接线。

遮罩在 media.image.circle；调用方：ui.pages.guide_page（作图坊菜单入口）。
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
from wj5666619.media.image.circle import mask_circle
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_label


class CircleToolWidget(QWidget):
    """圆形/椭圆：选图 → 选形状与边长 → 导出透明底 PNG。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("头像设置")
        ll = QVBoxLayout(left)

        ll.addWidget(QLabel("形状"))
        self.shape_combo = QComboBox()
        self.shape_combo.addItem("正圆", "circle")
        self.shape_combo.addItem("椭圆", "ellipse")
        self.shape_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.shape_combo)

        ll.addWidget(QLabel("导出边长"))
        self.size_combo = QComboBox()
        for side, name in ((0, "原尺寸"), (64, "64"), (184, "184"), (512, "512")):
            self.size_combo.addItem(name, side)
        self.size_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.size_combo)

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
        self._result = mask_circle(
            self._source, self.shape_combo.currentData(),
            side=self.size_combo.currentData())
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
        stem = os.path.splitext(os.path.basename(self.src_path))[0] or "circle"
        path = unique_path(os.path.join(out_dir, f"{stem}_circle.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出圆形头像", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "圆形头像", path)
            QMessageBox.information(self, "导出完成", "圆形头像已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
