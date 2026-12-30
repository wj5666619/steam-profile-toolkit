"""Shared layout for the studio and upload menus.

长菜单（作图坊 50 项）外层套 QScrollArea：行高保持自然值，内容超高时滚动，
而不是被视口压缩成一条条细边框。选项以双列卡片网格排列，标题加粗、说明附在卡内。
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
        heading.setAlignment(Qt.AlignCenter)
        heading.setStyleSheet("font-size:17pt; font-weight:bold; color:#c9d1d9;")
        self.column.addWidget(heading)
        if subtitle:
            sub = QLabel(subtitle)
            sub.setAlignment(Qt.AlignCenter)
            sub.setStyleSheet("color:#8fa8bd; font-size:10pt;")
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
        card.setStyleSheet(
            "QWidget#choiceCard { background:#1b2838; border:1px solid #365264; "
            "border-radius:12px; }"
            "QWidget#choiceCard:hover { border-color:#66a3d2; }")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        button = QPushButton(title)
        button.setCursor(Qt.PointingHandCursor)
        button.setStyleSheet(
            "QPushButton { background:transparent; color:#c9d1d9; border:none; "
            "text-align:left; padding:11px 12px 3px; font-size:11pt; font-weight:bold; }"
            "QPushButton:hover { background:#243549; border-radius:10px; }")
        button.clicked.connect(action)
        lay.addWidget(button)

        caption = QLabel(description)
        caption.setWordWrap(True)
        caption.setStyleSheet("color:#8fa8bd; font-size:9pt; padding:0 12px 10px;")
        lay.addWidget(caption)

        self.grid.addWidget(card, self._row, self._col)
        self._col += 1
        if self._col >= self.COLS:
            self._col = 0
            self._row += 1

        self.buttons.append(button)
        return button
