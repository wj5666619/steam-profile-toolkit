"""字符画工具：选图 → 调列数与配色 → 导出 ASCII 字符画 PNG。

纯 UI 接线；字符画在 media.image.ascii。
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
from wj5666619.media.image.ascii import ascii_art
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_label


_CHARS = (
    ("白色字符", (255, 255, 255)),
    ("黑色字符", (20, 20, 20)),
    ("青色字符", (120, 220, 255)),
)
_BG = (
    ("深蓝底", (20, 28, 38)),
    ("白底", (255, 255, 255)),
    ("深灰底", (40, 40, 40)),
)


class AsciiToolWidget(QWidget):
    """字符画：选图 → 选列数与配色 → 导出 PNG。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("字符画设置")
        ll = QVBoxLayout(left)

        self.btn_open = QPushButton("选择图片")
        self.btn_open.clicked.connect(self._open)
        ll.addWidget(self.btn_open)

        ll.addWidget(QLabel("列数"))
        self.cols_combo = QComboBox()
        for n in (40, 60, 80, 100):
            self.cols_combo.addItem(f"{n} 列", n)
        self.cols_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.cols_combo)

        ll.addWidget(QLabel("字符颜色"))
        self.fg_combo = QComboBox()
        for name, rgb in _CHARS:
            self.fg_combo.addItem(name, rgb)
        self.fg_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.fg_combo)

        ll.addWidget(QLabel("背景颜色"))
        self.bg_combo = QComboBox()
        for name, rgb in _BG:
            self.bg_combo.addItem(name, rgb)
        self.bg_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.bg_combo)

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
        self.preview.setMinimumSize(280, 200)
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
        self._result = ascii_art(
            self._source,
            cols=self.cols_combo.currentData(),
            char_color=self.fg_combo.currentData(),
            bg=self.bg_combo.currentData(),
        )
        self._show_preview()

    def _show_preview(self):
        img = self._result
        # QImage 必须 .copy()：临时 bytes 被回收后悬空会崩在 paintEvent。
        qimg = QImage(img.tobytes(), img.width, img.height,
                      img.width * 4, QImage.Format_RGBA8888).copy()
        pix = QPixmap.fromImage(qimg).scaled(
            280, 200, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.preview.setPixmap(pix)

    def _export(self):
        if self._result is None:
            QMessageBox.warning(self, "导出失败", "请先选择图片。")
            return
        out_dir = saved_output_dir()
        stem = os.path.splitext(os.path.basename(self.src_path))[0] or "ascii"
        path = unique_path(os.path.join(out_dir, f"{stem}_ascii.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出字符画", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "字符画", path)
            QMessageBox.information(self, "导出完成", "字符画已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
