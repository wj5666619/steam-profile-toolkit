"""长图竖排工坊工具：一张图按 5 列 × 多行切成面板，打包 ZIP（纯 UI 接线）。

切分在 media.image.long_workshop；打包在 media.image.icon_pack。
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
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from wj5666619.common.net import describe
from wj5666619.common.paths import unique_path
from wj5666619.media.image.icon_pack import pack_panels
from wj5666619.media.image.long_workshop import split_long_workshop
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_html, empty_label

_PANELS = (("方砖 150×150", 150, 150), ("竖条 150×200", 150, 200))


class LongWorkshopToolWidget(QWidget):
    """选图 → 行数 / 面板规格 → 切分打包 ZIP。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("长图设置")
        ll = QVBoxLayout(left)
        self.btn_open = QPushButton("选择图片")
        self.btn_open.clicked.connect(self._open)
        ll.addWidget(self.btn_open)

        ll.addWidget(QLabel("行数（5 列 × N 行）"))
        self.rows_spin = QSpinBox()
        self.rows_spin.setRange(1, 3)
        self.rows_spin.setValue(2)
        self.rows_spin.valueChanged.connect(self._reflow)
        ll.addWidget(self.rows_spin)

        ll.addWidget(QLabel("面板规格"))
        self.panel_combo = QComboBox()
        for name, pw, ph in _PANELS:
            self.panel_combo.addItem(name, (pw, ph))
        self.panel_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.panel_combo)

        self.btn_export = QPushButton("打包 ZIP")
        self.btn_export.setProperty("role", "primary")
        self.btn_export.clicked.connect(self._export)
        ll.addWidget(self.btn_export)
        ll.addStretch(1)
        root.addWidget(left, 1)

        right = QGroupBox("预览（第一块）")
        rl = QVBoxLayout(right)
        self.preview = empty_label("暂无图片", "选择或拖入图片后在此预览")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(260, 260)
        rl.addWidget(self.preview, 1)
        root.addWidget(right, 2)

        self._source = None
        self._panels = []

    def _open(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择图片", "", "图片 (*.png *.jpg *.jpeg *.webp *.bmp)")
        if not path:
            return
        try:
            with Image.open(path) as original:
                self._source = ImageOps.exif_transpose(original).convert("RGBA")
        except Exception as error:
            QMessageBox.warning(self, "打开失败", describe(error))
            return
        self._reflow()

    def _reflow(self):
        if self._source is None:
            self._panels = []
            self.preview.setText(empty_html("暂无图片", "选择或拖入图片后在此预览"))
            return
        pw, ph = self.panel_combo.currentData()
        self._panels = split_long_workshop(
            self._source, cols=5, rows=self.rows_spin.value(),
            panel_w=pw, panel_h=ph)
        self._show_preview()

    def _show_preview(self):
        if not self._panels:
            return
        img = self._panels[0]
        qimg = QImage(img.tobytes(), img.width, img.height,
                      img.width * 4, QImage.Format_RGBA8888).copy()
        pix = QPixmap.fromImage(qimg).scaled(
            260, 260, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.preview.setPixmap(pix)

    def _export(self):
        if not self._panels:
            QMessageBox.warning(self, "导出失败", "请先选择图片。")
            return
        out_dir = saved_output_dir()
        path = unique_path(os.path.join(out_dir, "long_workshop.zip"))
        path, _ = QFileDialog.getSaveFileName(self, "打包长图 ZIP", path, "ZIP (*.zip)")
        if not path:
            return
        try:
            pack_panels(self._panels, path, prefix="panel")
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("ZIP", "长图竖排工坊", path)
            QMessageBox.information(self, "导出完成", f"已打包 {len(self._panels)} 块面板。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
