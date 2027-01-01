"""双色调工具：选图 → 选暗部 / 亮部配色 → 导出两色渐变 PNG。

纯 UI 接线；双色调在 media.image.duotone。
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
from wj5666619.media.image.duotone import duotone
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_label


_DARK = (
    ("深紫", (40, 30, 80)),
    ("深蓝", (20, 30, 60)),
    ("深绿", (20, 50, 40)),
    ("深棕", (60, 40, 25)),
)
_LIGHT = (
    ("暖金", (255, 210, 120)),
    ("浅青", (180, 230, 255)),
    ("粉樱", (255, 180, 200)),
    ("亮白", (255, 255, 255)),
)


class DuotoneToolWidget(QWidget):
    """双色调：选图 → 选暗部 / 亮部色 → 导出 PNG。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("双色调设置")
        ll = QVBoxLayout(left)

        self.btn_open = QPushButton("选择图片")
        self.btn_open.clicked.connect(self._open)
        ll.addWidget(self.btn_open)

        ll.addWidget(QLabel("暗部颜色"))
        self.dark_combo = QComboBox()
        for name, rgb in _DARK:
            self.dark_combo.addItem(name, rgb)
        self.dark_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.dark_combo)

        ll.addWidget(QLabel("亮部颜色"))
        self.light_combo = QComboBox()
        for name, rgb in _LIGHT:
            self.light_combo.addItem(name, rgb)
        self.light_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.light_combo)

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
        self._result = duotone(
            self._source,
            dark=self.dark_combo.currentData(),
            light=self.light_combo.currentData(),
        )
        self._show_preview()

    def _show_preview(self):
        img = self._result
        # QImage 必须 .copy()：临时 bytes 被回收后悬空会崩在 paintEvent。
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
        stem = os.path.splitext(os.path.basename(self.src_path))[0] or "duotone"
        path = unique_path(os.path.join(out_dir, f"{stem}_duotone.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出双色调", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "双色调", path)
            QMessageBox.information(self, "导出完成", "双色调图片已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
