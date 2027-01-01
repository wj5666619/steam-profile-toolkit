"""边框相框工具：选图 → 套外框 / 内描边 / 圆角 → 导出 PNG。

纯 UI 接线；边框算法在 media.image.frame。
调用方：ui.pages.guide_page（作图坊菜单入口）。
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
from wj5666619.media.image.frame import apply_frame
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_label


_FRAME_COLORS = (
    ("白色", "#ffffff"),
    ("黑色", "#111111"),
    ("金色", "#e8c36a"),
    ("蓝色", "#66a3d2"),
    ("红色", "#ff6b6b"),
)


class FrameToolWidget(QWidget):
    """边框相框：选图 → 调外框 / 内描边 / 圆角 → 导出。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("相框设置")
        ll = QVBoxLayout(left)

        self.btn_open = QPushButton("选择图片")
        self.btn_open.clicked.connect(self._open)
        ll.addWidget(self.btn_open)

        ll.addWidget(QLabel("外框粗细"))
        self.border_combo = QComboBox()
        for v in (0, 6, 12, 20, 32):
            self.border_combo.addItem(f"{v} px", v)
        self.border_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.border_combo)

        ll.addWidget(QLabel("边框颜色"))
        self.color_combo = QComboBox()
        for name, hexv in _FRAME_COLORS:
            self.color_combo.addItem(name, hexv)
        self.color_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.color_combo)

        ll.addWidget(QLabel("圆角半径"))
        self.radius_combo = QComboBox()
        for v in (0, 12, 24, 40):
            self.radius_combo.addItem(f"{v} px", v)
        self.radius_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.radius_combo)

        ll.addWidget(QLabel("内侧描边"))
        self.inner_combo = QComboBox()
        for v in (0, 2, 4, 6):
            self.inner_combo.addItem(f"{v} px", v)
        self.inner_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.inner_combo)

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
        self._framed = None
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
        self._framed = apply_frame(
            self._source,
            border=self.border_combo.currentData(),
            color=self.color_combo.currentData(),
            inner=self.inner_combo.currentData(),
            radius=self.radius_combo.currentData(),
        )
        self._show_preview()

    def _show_preview(self):
        img = self._framed
        # QImage 必须 .copy()：临时 bytes 被回收后悬空会崩在 paintEvent。
        qimg = QImage(img.tobytes(), img.width, img.height,
                      img.width * 4, QImage.Format_RGBA8888).copy()
        pix = QPixmap.fromImage(qimg).scaled(
            280, 280, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.preview.setPixmap(pix)

    def _export(self):
        if self._framed is None:
            QMessageBox.warning(self, "导出失败", "请先选择图片。")
            return
        out_dir = saved_output_dir()
        stem = os.path.splitext(os.path.basename(self.src_path))[0] or "frame"
        path = unique_path(os.path.join(out_dir, f"{stem}_frame.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出相框", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._framed.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "边框相框", path)
            QMessageBox.information(self, "导出完成", "相框图片已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
