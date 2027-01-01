"""配色生成工具：由基色按色环规则生成配色卡，纯 UI 接线。

配色算法在 media.image.scheme；色卡复用 media.image.palette.make_swatch。
调用方：ui.pages.guide_page（作图坊菜单入口）。
"""
import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPixmap
from PySide6.QtWidgets import (
    QColorDialog,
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
from wj5666619.media.image.palette import hex_of, make_swatch
from wj5666619.media.image.scheme import MODES, scheme_colors
from wj5666619.ui.paths import saved_output_dir, remember_output_dir
from wj5666619.ui.widgets.empty_state import empty_label

_DEFAULT = "#3a7bd5"


class SchemeToolWidget(QWidget):
    """配色生成：选基色与模式 → 生成色卡 → 导出或复制 HEX。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("配色设置")
        ll = QVBoxLayout(left)

        row = QHBoxLayout()
        self.base_button = QPushButton("选择基色")
        self.base_color = QColor(_DEFAULT)
        self.base_button.clicked.connect(self._pick_color)
        row.addWidget(self.base_button)
        self.base_label = QLabel(_DEFAULT)
        row.addWidget(self.base_label)
        ll.addLayout(row)

        ll.addWidget(QLabel("配色模式"))
        self.mode_combo = QComboBox()
        for key, name in MODES:
            self.mode_combo.addItem(name, key)
        self.mode_combo.currentIndexChanged.connect(self._reflow)
        ll.addWidget(self.mode_combo)

        self.copy_btn = QPushButton("复制 HEX 列表")
        self.copy_btn.clicked.connect(self._copy_hex)
        ll.addWidget(self.copy_btn)

        self.btn_export = QPushButton("导出色卡 PNG")
        self.btn_export.setProperty("role", "primary")
        self.btn_export.clicked.connect(self._export)
        ll.addWidget(self.btn_export)
        ll.addStretch(1)
        root.addWidget(left, 1)

        right = QGroupBox("预览")
        rl = QVBoxLayout(right)
        self.preview = empty_label("暂无配色", "选择基色后生成配色方案")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(280, 280)
        rl.addWidget(self.preview, 1)
        root.addWidget(right, 2)

        self._colors = []
        self._result = None
        self._reflow()

    def _pick_color(self):
        color = QColorDialog.getColor(self.base_color, self, "选择基色")
        if color.isValid():
            self.base_color = color
            self.base_label.setText(color.name())
            self._reflow()

    def _reflow(self):
        base = self.base_color.name()
        self._colors = scheme_colors(base, self.mode_combo.currentData())
        self._result = make_swatch(self._colors)
        self._show_preview()

    def _show_preview(self):
        img = self._result
        qimg = QImage(img.tobytes(), img.width, img.height,
                      img.width * 4, QImage.Format_RGBA8888).copy()
        pix = QPixmap.fromImage(qimg).scaled(
            280, 280, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.preview.setPixmap(pix)

    def _copy_hex(self):
        if not self._colors:
            return
        text = " ".join(hex_of(c) for c in self._colors)
        QGuiApplication.clipboard().setText(text)
        QMessageBox.information(self, "已复制", f"HEX 列表已复制：\n{text}")

    def _export(self):
        if self._result is None:
            return
        out_dir = saved_output_dir()
        path = unique_path(os.path.join(out_dir, "color-scheme.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出色卡", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "配色生成", path)
            QMessageBox.information(self, "导出完成", "配色色卡已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
