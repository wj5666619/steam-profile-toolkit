"""头像合成工具：选头像 + 填昵称 → 圆形/方形头像配边框，导出方形成品 PNG。

纯 UI 接线；合成在 media.image.avatar_composite。调用方：ui.pages.guide_page。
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
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from wj5666619.common.net import describe
from wj5666619.common.paths import unique_path
from wj5666619.media.image.avatar_composite import compose_avatar
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_label

_FRAMES = (("无框", None), ("白", "#ffffff"), ("金", "#d4af37"),
           ("蓝", "#66a3d2"), ("黑", "#222222"))
_SIZES = (("512", 512), ("320", 320), ("256", 256))


class AvatarCompositeToolWidget(QWidget):
    """头像 + 昵称 + 边框：选图、填昵称、选造型 → 导出 PNG。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("头像合成")
        ll = QVBoxLayout(left)
        self.btn_open = QPushButton("选择头像图片")
        self.btn_open.clicked.connect(self._open)
        ll.addWidget(self.btn_open)

        ll.addWidget(QLabel("昵称（可留空）"))
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("显示在头像下方")
        self.name_edit.textChanged.connect(self._reflow)
        ll.addWidget(self.name_edit)

        self.circle_check = QCheckBox("圆形头像（取消为方形）")
        self.circle_check.setChecked(True)
        self.circle_check.toggled.connect(self._reflow)
        ll.addWidget(self.circle_check)

        ll.addWidget(QLabel("边框"))
        self.frame_combo = QComboBox()
        for name, val in _FRAMES:
            self.frame_combo.addItem(name, val)
        self.frame_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.frame_combo)

        ll.addWidget(QLabel("成品边长"))
        self.size_combo = QComboBox()
        for name, val in _SIZES:
            self.size_combo.addItem(name, val)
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
        self.preview = empty_label("暂无头像", "选择头像图片后在此预览")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(280, 280)
        rl.addWidget(self.preview, 1)
        root.addWidget(right, 2)

        self._source = None
        self._result = None
        self.src_path = ""

    def _open(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择头像图片", "", "图片 (*.png *.jpg *.jpeg *.webp *.bmp)")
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
        frame = self.frame_combo.currentData()
        self._result = compose_avatar(
            self._source,
            name=self.name_edit.text(),
            opts={
                "size": self.size_combo.currentData(),
                "circle": self.circle_check.isChecked(),
                "frame_color": frame,
                "frame_width": 10 if frame else 0,
            },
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
            QMessageBox.warning(self, "导出失败", "请先选择头像图片。")
            return
        out_dir = saved_output_dir()
        stem = os.path.splitext(os.path.basename(self.src_path))[0] or "avatar"
        path = unique_path(os.path.join(out_dir, f"{stem}_avatar.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出头像合成图", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "头像合成", path)
            QMessageBox.information(self, "导出完成", "头像合成图已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
