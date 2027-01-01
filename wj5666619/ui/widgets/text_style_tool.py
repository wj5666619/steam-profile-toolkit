"""文字样式工具：描边 / 阴影 / 发光 / 渐变字，纯 Pillow 本地闭环。

媒体层在 media.image.text_style；调用方：ui.pages.guide_page。
"""
import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from wj5666619.common.net import describe
from wj5666619.common.paths import unique_path
from wj5666619.media.image.text_style import render_styled
from wj5666619.ui.paths import remember_output_dir, saved_output_dir
from wj5666619.ui.widgets.empty_state import empty_label


def _pick(current):
    col = QColorDialog.getColor(QColor(*current))
    return (col.red(), col.green(), col.blue(), 255) if col.isValid() else current


class TextStyleToolWidget(QWidget):
    """多行文字 + 特效开关与颜色 → 预览导出 PNG。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("文字样式")
        ll = QVBoxLayout(left)

        ll.addWidget(QLabel("文字"))
        self.text_edit = QTextEdit()
        self.text_edit.setPlainText("Steam\nCanvas")
        self.text_edit.setMaximumHeight(70)
        ll.addWidget(self.text_edit)

        size_row = QHBoxLayout()
        size_row.addWidget(QLabel("字号"))
        self.size_spin = QSpinBox()
        self.size_spin.setRange(14, 160)
        self.size_spin.setValue(48)
        size_row.addWidget(self.size_spin)
        ll.addLayout(size_row)

        self.grad_chk = QCheckBox("渐变字")
        self.grad_chk.setChecked(True)
        self.outline_chk = QCheckBox("描边")
        self.shadow_chk = QCheckBox("阴影")
        self.glow_chk = QCheckBox("发光")
        for chk in (self.grad_chk, self.outline_chk, self.shadow_chk, self.glow_chk):
            ll.addWidget(chk)

        self.grad_top = (255, 120, 120, 255)
        self.grad_bottom = (120, 120, 255, 255)
        self.outline_color = (0, 0, 0, 255)
        self.shadow_color = (0, 0, 0, 200)
        self.glow_color = (120, 200, 255, 160)

        color_row = QHBoxLayout()
        self.btn_color = QPushButton("颜色")
        self.btn_color.clicked.connect(self._pick_main)
        color_row.addWidget(self.btn_color)
        ll.addLayout(color_row)

        self.btn_open = QPushButton("刷新预览")
        self.btn_open.clicked.connect(self._reflow)
        ll.addWidget(self.btn_open)
        self.btn_export = QPushButton("导出 PNG")
        self.btn_export.setProperty("role", "primary")
        self.btn_export.clicked.connect(self._export)
        ll.addWidget(self.btn_export)
        ll.addStretch(1)
        root.addWidget(left, 1)

        right = QGroupBox("预览")
        rl = QVBoxLayout(right)
        self.preview = empty_label("暂无文字", "输入文字后刷新预览")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(280, 280)
        rl.addWidget(self.preview, 1)
        root.addWidget(right, 2)

        self._result = None
        self._main_color = (233, 241, 248, 255)

    def _pick_main(self):
        self._main_color = _pick(self._main_color)

    def _collect_lines(self):
        return [ln for ln in self.text_edit.toPlainText().splitlines() if ln] or [" "]

    def _reflow(self):
        lines = self._collect_lines()
        opts = {
            "width": 480,
            "height": int(self.size_spin.value() * 1.6 * max(1, len(lines))),
            "size": self.size_spin.value(),
            "color": self._main_color,
            "gradient": [self.grad_top, self.grad_bottom] if self.grad_chk.isChecked() else None,
            "outline": (self.outline_color, 3) if self.outline_chk.isChecked() else None,
            "shadow": {"color": self.shadow_color, "dx": 3, "dy": 3, "blur": 3}
            if self.shadow_chk.isChecked() else None,
            "glow": {"color": self.glow_color, "radius": 4}
            if self.glow_chk.isChecked() else None,
        }
        self._result = render_styled(lines, opts)
        qimg = QImage(self._result.tobytes(), self._result.width, self._result.height,
                      self._result.width * 4, QImage.Format_RGBA8888).copy()
        self.preview.setPixmap(QPixmap.fromImage(qimg).scaled(
            280, 280, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def _export(self):
        if self._result is None:
            self._reflow()
        out_dir = saved_output_dir()
        path = unique_path(os.path.join(out_dir, "text_style.png"))
        path, _ = QFileDialog.getSaveFileName(self, "导出文字图", path, "PNG (*.png)")
        if not path:
            return
        try:
            self._result.save(path)
            remember_output_dir(os.path.dirname(path))
            from wj5666619.common import export_history
            export_history.record("PNG", "文字样式", path)
            QMessageBox.information(self, "导出完成", "文字图已保存。")
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
