"""拼接工具：两张图左右并排或上下排列，居中对齐，可选间距与底色。

纯 UI 接线；拼接在 media.image.join。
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
from wj5666619.media.image.join import join_images
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_label

_DIRECTIONS = (("左右并排", "h"), ("上下排列", "v"))
_GAPS = (("无间距", 0), ("8 px", 8), ("16 px", 16), ("24 px", 24))
_BG = (
    ("透明", (0, 0, 0, 0)),
    ("白", (255, 255, 255)),
    ("深灰", (40, 44, 52)),
    ("深蓝", (24, 36, 56)),
)


class JoinToolWidget(QWidget):
    """拼接：选两张图 → 方向 / 间距 / 底色 → 导出 PNG。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("拼接设置")
        ll = QVBoxLayout(left)

        self.btn_a = QPushButton("选择图片 A")
        self.btn_a.clicked.connect(lambda: self._open("a"))
        ll.addWidget(self.btn_a)

        self.btn_b = QPushButton("选择图片 B")
        self.btn_b.clicked.connect(lambda: self._open("b"))
        ll.addWidget(self.btn_b)

        ll.addWidget(QLabel("方向"))
        self.dir_combo = QComboBox()
        for name, key in _DIRECTIONS:
            self.dir_combo.addItem(name, key)
        self.dir_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.dir_combo)

        ll.addWidget(QLabel("间距"))
        self.gap_combo = QComboBox()
        for name, val in _GAPS:
            self.gap_combo.addItem(name, val)
        self.gap_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.gap_combo)

        ll.addWidget(QLabel("底色"))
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
        self.preview = empty_label("暂无素材", "选择图片 A 与 B 后在此预览")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(280, 280)
        rl.addWidget(self.preview, 1)
        root.addWidget(right, 2)

        self._a = None
        self._b = None
        self._result = None
        self.a_path = ""
        self.b_path = ""

    def _open(self, which):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择图片", "", "图片 (*.png *.jpg *.jpeg *.webp *.bmp)")
        if not path:
            return
        try:
            with Image.open(path) as original:
                im = ImageOps.exif_transpose(original).convert("RGBA")
            if which == "a":
                self._a, self.a_path = im, path
            else:
                self._b, self.b_path = im, path
        except Exception as error:
            QMessageBox.warning(self, "打开失败", describe(error))
            return
        self._reflow()

    def _reflow(self):
        if self._a is None or self._b is None:
            return
        self._result = join_images(
            self._a, self._b,
            direction=self.dir_combo.currentData(),
            gap=self.gap_combo.currentData(),
            background=self.bg_combo.currentData(),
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
            QMessageBox.warning(self, "导出失败", "请先选择图片 A 与 B。")
            return
        out_dir = saved_output_dir()
        stem = os.path.splitext(os.path.basename(self.a_path))[0] or "join"
        path = unique_path(os.path.join(out_dir, f"{stem}_join.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出拼接图", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "拼接", path)
            QMessageBox.information(self, "导出完成", "拼接图片已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
