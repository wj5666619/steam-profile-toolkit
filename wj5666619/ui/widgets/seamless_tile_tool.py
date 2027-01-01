"""无缝瓷砖工具：把小图处理成可无缝平铺的纹理，纯 Pillow 本地闭环。

媒体层在 media.image.tile；调用方：ui.pages.guide_page（作图坊菜单入口）。
"""
import os

from PIL import Image, ImageOps
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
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
from wj5666619.media.image.tile import seamless_tile
from wj5666619.ui.paths import remember_output_dir, saved_output_dir
from wj5666619.ui.widgets.empty_state import empty_label


class SeamlessTileToolWidget(QWidget):
    """选图 → 调融合强度 → 导出无缝平铺瓷砖。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("无缝瓷砖")
        ll = QVBoxLayout(left)
        ll.addWidget(QLabel("边缘融合"))
        row = QHBoxLayout()
        self.blend_slider = QSlider(Qt.Horizontal)
        self.blend_slider.setRange(2, 40)
        self.blend_slider.setValue(18)
        self.blend_label = QLabel("0.18")
        self.blend_label.setMinimumWidth(40)
        self.blend_slider.valueChanged.connect(
            lambda v: self.blend_label.setText(f"{v / 100:.2f}"))
        row.addWidget(self.blend_slider)
        row.addWidget(self.blend_label)
        ll.addLayout(row)

        self.btn_open = QPushButton("选择图片")
        self.btn_open.clicked.connect(self._open)
        ll.addWidget(self.btn_open)
        self.btn_export = QPushButton("导出瓷砖 PNG")
        self.btn_export.setProperty("role", "primary")
        self.btn_export.clicked.connect(self._export)
        ll.addWidget(self.btn_export)
        ll.addStretch(1)
        root.addWidget(left, 1)

        right = QGroupBox("预览（平铺效果）")
        rl = QVBoxLayout(right)
        self.preview = empty_label("暂无图片", "选择或拖入图片后在此预览")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(280, 280)
        rl.addWidget(self.preview, 1)
        root.addWidget(right, 2)

        self._source = None
        self._result = None
        self.src_path = ""
        self.blend_slider.valueChanged.connect(self._reflow)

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
        self._result = seamless_tile(self._source, self.blend_slider.value() / 100.0)
        # 预览用 3×3 平铺展示衔接效果
        w, h = self._result.size
        sheet = Image.new("RGBA", (w * 3, h * 3), (0, 0, 0, 0))
        for r in range(3):
            for c in range(3):
                sheet.paste(self._result, (c * w, r * h), self._result)
        qimg = QImage(sheet.tobytes(), sheet.width, sheet.height,
                      sheet.width * 4, QImage.Format_RGBA8888).copy()
        self.preview.setPixmap(QPixmap.fromImage(qimg).scaled(
            280, 280, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def _export(self):
        if self._result is None:
            QMessageBox.warning(self, "导出失败", "请先选择图片。")
            return
        out_dir = saved_output_dir()
        stem = os.path.splitext(os.path.basename(self.src_path))[0] or "tile"
        path = unique_path(os.path.join(out_dir, f"{stem}_tile.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出瓷砖", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "无缝瓷砖", path)
            QMessageBox.information(self, "导出完成", "无缝瓷砖已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
