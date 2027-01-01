"""Shared layout for the studio and upload menus.

长菜单（作图坊 50 项）外层套 QScrollArea：行高保持自然值，内容超高时滚动，
而不是被视口压缩成一条条细边框。选项以双列卡片网格排列，标题 600、说明 muted，
卡片底色 / 描边 / hover 一律走全局 QSS（``#choiceCard`` 等对象名），不写死颜色，
深色 / 浅色主题都由令牌派生。
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QGridLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget,
)


class ChoiceMenu(QWidget):
    COLS = 2

    def __init__(self, title, subtitle=""):
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        outer.addWidget(self.scroll)

        page = QWidget()
        self.column = QVBoxLayout(page)
        self.column.setContentsMargins(60, 40, 60, 40)
        self.column.setSpacing(10)
        self.column.addStretch()

        heading = QLabel(title)
        heading.setObjectName("menuHeading")
        heading.setAlignment(Qt.AlignCenter)
        self.column.addWidget(heading)
        if subtitle:
            sub = QLabel(subtitle)
            sub.setObjectName("menuSubtitle")
            sub.setAlignment(Qt.AlignCenter)
            self.column.addWidget(sub)
        self.column.addSpacing(18)

        self.grid = QGridLayout()
        self.grid.setSpacing(10)
        for c in range(self.COLS):
            self.grid.setColumnStretch(c, 1)
        self.column.addLayout(self.grid)
        self.column.addStretch()

        self.scroll.setWidget(page)
        self.buttons = []
        self._row = 0
        self._col = 0

    def add_choice(self, title, description, action):
        card = QWidget()
        card.setObjectName("choiceCard")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        button = QPushButton(title)
        button.setObjectName("choiceCardBtn")
        button.setCursor(Qt.PointingHandCursor)
        button.clicked.connect(action)
        lay.addWidget(button)

        caption = QLabel(description)
        caption.setObjectName("choiceCardDesc")
        caption.setWordWrap(True)
        lay.addWidget(caption)

        self.grid.addWidget(card, self._row, self._col)
        self._col += 1
        if self._col >= self.COLS:
            self._col = 0
            self._row += 1

        self.buttons.append(button)
        return button
