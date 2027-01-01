"""头像方形裁切工具：导入图片，居中裁正方形，导出 Steam 头像 PNG。

不负责：裁切数学在 media.image.avatar_crop；这里只搭预览与导出。
调用方：ui.pages.guide_page（作图坊菜单入口）。
"""
import os

from PIL import Image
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
from wj5666619.media.image.avatar_crop import square_avatar
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_label


class AvatarToolWidget(QWidget):
    """头像裁切：选图 → 居中方形 → 选边长 → 导出。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("头像设置")
        ll = QVBoxLayout(left)

        self.btn_open = QPushButton("选择图片")
        self.btn_open.clicked.connect(self._open)
        ll.addWidget(self.btn_open)

        ll.addWidget(QLabel("导出边长"))
        self.size_combo = QComboBox()
        for side in (184, 64, 512):
            self.size_combo.addItem(f"{side} × {side}", side)
        self.size_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.size_combo)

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
        self._avatar = None
        self.src_path = ""

    def _open(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择图片", "", "图片 (*.png *.jpg *.jpeg *.webp *.bmp)")
        if not path:
            return
        try:
            # side=0：只裁正方形、不缩放，保留高清底图供边长切换时重裁。
            self._source = square_avatar(path, side=0)
            self.src_path = path
        except Exception as error:
            QMessageBox.warning(self, "打开失败", describe(error))
            return
        self._reflow()

    def _reflow(self):
        if self._source is None:
            return
        side = self.size_combo.currentData()
        if side and side > 0:
            self._avatar = self._source.resize((side, side), Image.LANCZOS)
        else:
            self._avatar = self._source.copy()
        self._show_preview()

    def _show_preview(self):
        img = self._avatar
        # QImage 必须 .copy()：临时 bytes 被回收后悬空会崩在 paintEvent。
        qimg = QImage(img.tobytes(), img.width, img.height,
                      img.width * 4, QImage.Format_RGBA8888).copy()
        pix = QPixmap.fromImage(qimg).scaled(
            280, 280, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.preview.setPixmap(pix)

    def _export(self):
        if self._avatar is None:
            QMessageBox.warning(self, "导出失败", "请先选择图片。")
            return
        out_dir = saved_output_dir()
        stem = os.path.splitext(os.path.basename(self.src_path))[0] or "avatar"
        path = unique_path(os.path.join(out_dir, f"{stem}_avatar.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出头像", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._avatar.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "头像裁切", path)
            QMessageBox.information(self, "导出完成", "头像已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
