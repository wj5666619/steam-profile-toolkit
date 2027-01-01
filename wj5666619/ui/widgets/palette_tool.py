"""配色提取工具：从图片提取主色，生成色卡，可复制 HEX / 导出 PNG。

纯 UI 接线；取色与色卡在 media.image.palette。
调用方：ui.pages.guide_page（作图坊菜单入口）。
"""
import os

from PIL import Image, ImageOps
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QApplication,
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
from wj5666619.media.image.palette import (
    extract_colors, hex_of, make_swatch, recommended_background,
)
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_label

_DIRS = (("对角", "diagonal"), ("垂直", "vertical"), ("水平", "horizontal"))


class PaletteToolWidget(QWidget):
    """配色提取：选图 → 提取主色 → 预览色卡 → 复制 HEX / 导出色卡。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("配色设置")
        ll = QVBoxLayout(left)

        self.btn_open = QPushButton("选择图片")
        self.btn_open.clicked.connect(self._open)
        ll.addWidget(self.btn_open)

        ll.addWidget(QLabel("主色数量"))
        self.count_combo = QComboBox()
        for n in (4, 6, 8):
            self.count_combo.addItem(f"{n} 色", n)
        self.count_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.count_combo)

        self.btn_copy = QPushButton("复制 HEX 列表")
        self.btn_copy.clicked.connect(self._copy)
        ll.addWidget(self.btn_copy)

        self.btn_export = QPushButton("导出色卡 PNG")
        self.btn_export.setProperty("role", "primary")
        self.btn_export.clicked.connect(self._export)
        ll.addWidget(self.btn_export)

        ll.addWidget(QLabel("背景渐变方向"))
        self.dir_combo = QComboBox()
        for name, key in _DIRS:
            self.dir_combo.addItem(name, key)
        ll.addWidget(self.dir_combo)

        self.btn_bg = QPushButton("导出主色背景 PNG")
        self.btn_bg.clicked.connect(self._export_bg)
        ll.addWidget(self.btn_bg)
        ll.addStretch(1)
        root.addWidget(left, 1)

        right = QGroupBox("预览")
        rl = QVBoxLayout(right)
        self.preview = empty_label("暂无图片", "选择或拖入图片后在此预览")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(280, 160)
        rl.addWidget(self.preview, 1)
        root.addWidget(right, 2)

        self._source = None
        self._swatch = None
        self._colors: list = []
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
        self._colors = extract_colors(self._source, self.count_combo.currentData())
        if self._colors:
            self._swatch = make_swatch(self._colors)
            self._show_preview()

    def _show_preview(self):
        img = self._swatch
        # QImage 必须 .copy()：临时 bytes 被回收后悬空会崩在 paintEvent。
        qimg = QImage(img.tobytes(), img.width, img.height,
                      img.width * 4, QImage.Format_RGBA8888).copy()
        pix = QPixmap.fromImage(qimg).scaled(
            280, 200, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.preview.setPixmap(pix)

    def _hex_text(self):
        return " ".join(hex_of(c) for c in self._colors)

    def _copy(self):
        if not self._colors:
            QMessageBox.warning(self, "复制失败", "请先选择图片。")
            return
        QApplication.clipboard().setText(self._hex_text())
        QMessageBox.information(self, "已复制", "HEX 列表已复制到剪贴板。")

    def _export(self):
        if self._swatch is None:
            QMessageBox.warning(self, "导出失败", "请先选择图片。")
            return
        out_dir = saved_output_dir()
        stem = os.path.splitext(os.path.basename(self.src_path))[0] or "palette"
        path = unique_path(os.path.join(out_dir, f"{stem}_palette.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出色卡", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._swatch.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "配色提取", path)
            QMessageBox.information(self, "导出完成", "配色卡已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))

    def _export_bg(self):
        if self._source is None:
            QMessageBox.warning(self, "导出失败", "请先选择图片。")
            return
        out_dir = saved_output_dir()
        stem = os.path.splitext(os.path.basename(self.src_path))[0] or "palette"
        path = unique_path(os.path.join(out_dir, f"{stem}_bg.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出主色背景", path, "PNG (*.png)")
        if not path:
            return
        try:
            bg = recommended_background(
                self._source, size=(1920, 1080),
                direction=self.dir_combo.currentData())
            bg.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "主色背景", path)
            QMessageBox.information(self, "导出完成", "主色渐变背景已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
