"""圆角虚线拖放区：图标 + 标题 + 说明三层。

QSS 的 `border: 2px dashed` 在 Qt 里不会沿着 border-radius 走，圆角一律被画成
直角。要圆角虚线只能自己画：先用 QPainterPath 构造圆角矩形描边，文字由内部
三个子 QLabel 排列，颜色跟随主题令牌，不写死。
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtGui import QPainter
from PySide6.QtGui import QPainterPath
from PySide6.QtGui import QPen
from PySide6.QtWidgets import QLabel
from PySide6.QtWidgets import QVBoxLayout
from PySide6.QtWidgets import QWidget

from wj5666619.ui.theme.apply import theme_color


class DropZone(QWidget):
    """虚线圆角拖放区：图标在上，标题居中，一句说明在下。"""

    RADIUS = 14
    DASH = (5, 4)          # 虚线段长 / 间隔

    def __init__(self, title="拖入文件", hint="", icon="⬇", parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, False)

        lay = QVBoxLayout(self)
        lay.setAlignment(Qt.AlignCenter)
        lay.setSpacing(6)
        lay.setContentsMargins(12, 14, 12, 14)

        if icon:
            self.icon_lab = QLabel(icon)
            self.icon_lab.setObjectName("dropIcon")
            self.icon_lab.setAlignment(Qt.AlignCenter)
            lay.addWidget(self.icon_lab)

        self.title_lab = QLabel(title)
        self.title_lab.setObjectName("dropTitle")
        self.title_lab.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.title_lab)

        if hint:
            self.hint_lab = QLabel(hint)
            self.hint_lab.setObjectName("dropHint")
            self.hint_lab.setAlignment(Qt.AlignCenter)
            self.hint_lab.setWordWrap(True)
            lay.addWidget(self.hint_lab)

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
