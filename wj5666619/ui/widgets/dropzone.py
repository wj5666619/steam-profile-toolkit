"""圆角虚线拖放框。

QSS 的 `border: 2px dashed` 在 Qt 里不会沿着 border-radius 走，圆角一律被画成
直角。要圆角虚线只能自己画：先用 QPainterPath 构造圆角矩形描边，再让 QLabel
照常把文字画上去（文字仍然受 stylesheet 的 padding / 字号控制）。
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtGui import QPainter
from PySide6.QtGui import QPainterPath
from PySide6.QtGui import QPen
from PySide6.QtWidgets import QLabel

from wj5666619.ui.theme.apply import theme_color


class DropZone(QLabel):
    """虚线圆角提示框：拖文件进来之前的那块空区域。"""

    RADIUS = 14
    DASH = (5, 4)          # 虚线段长 / 间隔

    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self.setAttribute(Qt.WA_StyledBackground, False)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        color = QColor(theme_color("border", "#3d4c5c"))
        pen = QPen(color, 1.6)
        pen.setDashPattern(self.DASH)
        pen.setCapStyle(Qt.FlatCap)
        painter.setPen(pen)
        rect = self.rect().adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(rect, self.RADIUS, self.RADIUS)
        painter.drawPath(path)
        painter.end()
        # 文字仍然交给 QLabel 自己画，保留 stylesheet 里的字号、行距和 padding
        super().paintEvent(event)
