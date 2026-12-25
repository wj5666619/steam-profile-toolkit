"""Theme-aware checkbox with a visible outline and check mark."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QCheckBox, QStyle, QStyleOptionButton

from wj5666619.ui.theme.apply import theme_color


class OutlinedCheckBox(QCheckBox):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setProperty("outlined", True)

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self.isChecked():
            return
        # 自定义 QSS 边框后 Qt 不再绘制原生对勾。
        option = QStyleOptionButton()
        self.initStyleOption(option)
        box = self.style().subElementRect(QStyle.SE_CheckBoxIndicator, option, self)
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.Antialiasing)
            painter.translate(box.center())
            painter.setPen(QPen(QColor(theme_color("window", "#1b2838")), 2.5, Qt.SolidLine, Qt.RoundCap))
            painter.drawLine(-5, 0, -1, 4)
            painter.drawLine(-1, 4, 6, -4)
