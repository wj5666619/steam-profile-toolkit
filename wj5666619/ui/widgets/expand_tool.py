"""画布扩展工具：四周加统一边距，纯色或透明底，纯 UI 接线。

扩展在 media.image.expand；调用方：ui.pages.guide_page（作图坊菜单入口）。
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
from wj5666619.media.image.expand import expand
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_label

_BG = (
    ("透明", (0, 0, 0, 0)),
    ("白", (255, 255, 255)),
    ("黑", (0, 0, 0)),
    ("深灰", (40, 44, 52)),
    ("深蓝", (24, 36, 56)),
)


class ExpandToolWidget(QWidget):
    """画布扩展：选图 → 边距与底色 → 导出 PNG。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("扩展设置")
        ll = QVBoxLayout(left)

        ll.addWidget(QLabel("边距（px）"))
        self.margin_slider = QSlider(Qt.Horizontal)
        self.margin_slider.setRange(0, 200)
        self.margin_slider.setValue(20)
        self.margin_label = QLabel("20")
        self.margin_label.setMinimumWidth(36)
        self.margin_slider.valueChanged.connect(
            lambda v: self.margin_label.setText(str(v)))
        m_row = QHBoxLayout()
        m_row.addWidget(self.margin_slider)
        m_row.addWidget(self.margin_label)
        ll.addLayout(m_row)
        self.margin_slider.valueChanged.connect(self._reflow)

        ll.addWidget(QLabel("底色"))
        self.bg_combo = QComboBox()
        for name, rgb in _BG:
            self.bg_combo.addItem(name, rgb)
        self.bg_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.bg_combo)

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
        self._result = expand(
            self._source,
            margin=self.margin_slider.value(),
            color=self.bg_combo.currentData(),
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
            QMessageBox.warning(self, "导出失败", "请先选择图片。")
            return
        out_dir = saved_output_dir()
        stem = os.path.splitext(os.path.basename(self.src_path))[0] or "expand"
        path = unique_path(os.path.join(out_dir, f"{stem}_expand.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出扩展图", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "画布扩展", path)
            QMessageBox.information(self, "导出完成", "扩展图片已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
