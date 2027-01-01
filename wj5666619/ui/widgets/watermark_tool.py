"""文字水印工具：选图 → 叠加可定位、可平铺的文字水印 → 导出 PNG。

纯 UI 接线；水印合成在 media.image.watermark。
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
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from wj5666619.common.net import describe
from wj5666619.common.paths import unique_path
from wj5666619.media.image.watermark import ALIGNS, add_watermark
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_label


_WATERMARK_COLORS = (
    ("白色", "#ffffff"),
    ("黑色", "#111111"),
    ("金色", "#e8c36a"),
    ("蓝色", "#66a3d2"),
    ("红色", "#ff6b6b"),
)


def _hex_to_rgb(hexv):
    h = hexv.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


class WatermarkToolWidget(QWidget):
    """文字水印：选图 → 定位文字/平铺 → 调字号、颜色、透明度 → 导出。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("水印设置")
        ll = QVBoxLayout(left)

        self.btn_open = QPushButton("选择图片")
        self.btn_open.clicked.connect(self._open)
        ll.addWidget(self.btn_open)

        ll.addWidget(QLabel("水印文字"))
        self.text_edit = QLineEdit()
        self.text_edit.setPlaceholderText("例如：@SteamCanvas")
        self.text_edit.textChanged.connect(self._reflow)
        ll.addWidget(self.text_edit)

        ll.addWidget(QLabel("位置"))
        self.align_combo = QComboBox()
        for key, label in ALIGNS.items():
            self.align_combo.addItem(label, key)
        self.align_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.align_combo)

        ll.addWidget(QLabel("字号"))
        self.size_combo = QComboBox()
        for v in (16, 24, 32, 44, 60):
            self.size_combo.addItem(f"{v} px", v)
        self.size_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.size_combo)

        ll.addWidget(QLabel("颜色"))
        self.color_combo = QComboBox()
        for name, hexv in _WATERMARK_COLORS:
            self.color_combo.addItem(name, hexv)
        self.color_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.color_combo)

        ll.addWidget(QLabel("不透明度"))
        self.opacity_combo = QComboBox()
        for v in (30, 60, 100, 150, 200, 255):
            self.opacity_combo.addItem(f"{v}%", int(v * 255 / 100))
        self.opacity_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.opacity_combo)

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
        self._result = add_watermark(
            self._source,
            self.text_edit.text(),
            align=self.align_combo.currentData(),
            font_size=self.size_combo.currentData(),
            color=_hex_to_rgb(self.color_combo.currentData()),
            opacity=self.opacity_combo.currentData(),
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
        stem = os.path.splitext(os.path.basename(self.src_path))[0] or "watermark"
        path = unique_path(os.path.join(out_dir, f"{stem}_watermark.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出水印图", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "文字水印", path)
            QMessageBox.information(self, "导出完成", "水印图片已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
