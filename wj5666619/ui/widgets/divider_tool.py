"""分隔线 / 符号边框工具：本地生成装饰分隔线与包框文字，一键复制。

纯 UI 接线；文本生成在 common.decor_text。
调用方：ui.pages.guide_page（作图坊菜单入口）。
"""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from wj5666619.common import decor_text


class DividerToolWidget(QWidget):
    """装饰分隔线：选线型 / 中心符号 / 长度，可选包框文字后复制。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("分隔线设置")
        ll = QVBoxLayout(left)

        ll.addWidget(QLabel("文字（可选，用于包框）"))
        self.text_input = QLineEdit()
        self.text_input.setPlaceholderText("留空则只生成分隔线")
        self.text_input.textChanged.connect(self._refresh)
        ll.addWidget(self.text_input)

        ll.addWidget(QLabel("线型"))
        self.line_combo = QComboBox()
        for key, label, char in decor_text.line_options():
            self.line_combo.addItem(label, key)
        self.line_combo.currentIndexChanged.connect(self._refresh)
        ll.addWidget(self.line_combo)

        ll.addWidget(QLabel("中心符号"))
        self.ornament_combo = QComboBox()
        for key, char in decor_text.ornament_options():
            self.ornament_combo.addItem(char or "无", key)
        self.ornament_combo.currentIndexChanged.connect(self._refresh)
        ll.addWidget(self.ornament_combo)

        ll.addWidget(QLabel("长度（字符）"))
        self.length_spin = QSpinBox()
        self.length_spin.setRange(8, 60)
        self.length_spin.setValue(24)
        self.length_spin.valueChanged.connect(self._refresh)
        ll.addWidget(self.length_spin)

        ll.addWidget(QLabel("符号边框"))
        self.wrap_combo = QComboBox()
        self.wrap_combo.addItem("不包框", "none")
        for key, fmt in decor_text.wrap_options():
            self.wrap_combo.addItem(fmt.format(t="文字"), key)
        self.wrap_combo.currentIndexChanged.connect(self._refresh)
        ll.addWidget(self.wrap_combo)

        ll.addStretch(1)
        root.addWidget(left, 1)

        right = QGroupBox("预览")
        rl = QVBoxLayout(right)
        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setMinimumHeight(220)
        rl.addWidget(self.preview, 1)

        self.btn_copy = QPushButton("复制结果")
        self.btn_copy.setProperty("role", "primary")
        self.btn_copy.clicked.connect(self._copy)
        rl.addWidget(self.btn_copy)
        root.addWidget(right, 2)

        self._refresh()

    def _line_char(self):
        key = self.line_combo.currentData()
        for k, _, char in decor_text.line_options():
            if k == key:
                return char
        return decor_text.LINE_STYLES[0][2]

    def _ornament(self):
        key = self.ornament_combo.currentData()
        for k, char in decor_text.ornament_options():
            if k == key:
                return char
        return ""

    def _compose(self):
        line = self._line_char()
        ornament = self._ornament()
        divider = decor_text.divider(line, ornament, self.length_spin.value())
        text = self.text_input.text().strip()
        wrap_key = self.wrap_combo.currentData()
        if text and wrap_key != "none":
            return decor_text.wrap_text(text, wrap_key) + "\n" + divider
        if text:
            return text + "\n" + divider
        return divider

    def _refresh(self):
        self.preview.setPlainText(self._compose())

    def _copy(self):
        text = self._compose()
        QApplication.clipboard().setText(text)
        self.btn_copy.setText("已复制 ✓")
        QTimer.singleShot(1200, lambda: self.btn_copy.setText("复制结果"))
