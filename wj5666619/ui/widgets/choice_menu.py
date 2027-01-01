"""Shared layout for the studio and upload menus.

长菜单（作图坊约 50 项）支持实时搜索；选项以双列卡片排列，过滤时自动回流，
避免隐藏卡片留下空洞。搜索只影响可见性，不改变任何工具注册或打开逻辑。
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QScrollArea, QVBoxLayout, QWidget,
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
        self.menu_page = page
        self.column = QVBoxLayout(page)
        self.column.setContentsMargins(36, 24, 36, 24)
        self.column.setSpacing(10)

        heading = QLabel(title)
        heading.setAlignment(Qt.AlignCenter)
        heading.setStyleSheet("font-size:17pt; font-weight:bold; color:#c9d1d9;")
        self.column.addWidget(heading)
        if subtitle:
            sub = QLabel(subtitle)
            sub.setAlignment(Qt.AlignCenter)
            sub.setWordWrap(True)
            sub.setStyleSheet("color:#8fa8bd; font-size:10pt;")
            self.column.addWidget(sub)
        self.column.addSpacing(10)

        search_row = QHBoxLayout()
        search_row.addStretch(1)
        self.search = QLineEdit()
        self.search.setObjectName("choiceMenuSearch")
        self.search.setClearButtonEnabled(True)
        self.search.setMaximumWidth(560)
        self.search.setMinimumHeight(36)
        self.search.setPlaceholderText("搜索工具名称或功能说明…")
        self.search.setToolTip("输入关键词，实时筛选工具")
        self.search.textChanged.connect(self._filter_choices)
        search_row.addWidget(self.search, 3)
        search_row.addStretch(1)
        self.column.addLayout(search_row)

        self.result_label = QLabel("")
        self.result_label.setAlignment(Qt.AlignCenter)
        self.result_label.setStyleSheet("color:#8fa8bd; font-size:8pt;")
        self.column.addWidget(self.result_label)

        self.grid = QGridLayout()
        self.grid.setSpacing(12)
        self.grid.setContentsMargins(0, 4, 0, 0)
        for c in range(self.COLS):
            self.grid.setColumnStretch(c, 1)
        self.column.addLayout(self.grid)

        self.empty_state = QLabel("没有找到匹配的工具。试试其他关键词。")
        self.empty_state.setAlignment(Qt.AlignCenter)
        self.empty_state.setMinimumHeight(100)
        self.empty_state.setStyleSheet("color:#8fa8bd; font-size:10pt;")
        self.empty_state.setVisible(False)
        self.column.addWidget(self.empty_state)
        self.column.addStretch()

        self.scroll.setWidget(page)
        self.buttons = []
        self._choices = []

    def add_choice(self, title, description, action):
        card = QWidget()
        card.setObjectName("choiceCard")
        card.setParent(self.menu_page)
        card.setStyleSheet(
            "QWidget#choiceCard { background:#1b2838; border:1px solid #365264; "
            "border-radius:12px; }"
            "QWidget#choiceCard:hover { border-color:#66a3d2; }")
        card.setMinimumHeight(82)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        button = QPushButton(title)
        button.setCursor(Qt.PointingHandCursor)
        button.setStyleSheet(
            "QPushButton { background:transparent; color:#c9d1d9; border:none; "
            "text-align:left; padding:12px 14px 3px; font-size:11pt; font-weight:bold; }"
            "QPushButton:hover { background:#243549; border-radius:10px; }")
        button.clicked.connect(action)
        lay.addWidget(button)

        caption = QLabel(description)
        caption.setWordWrap(True)
        caption.setStyleSheet("color:#8fa8bd; font-size:9pt; padding:0 14px 12px;")
        lay.addWidget(caption)

        self._choices.append((card, button, caption, f"{title} {description}".casefold()))
        self.buttons.append(button)
        self._filter_choices(self.search.text())
        return button

    def _filter_choices(self, query):
        """按名称和说明过滤，重新排布可见卡片，避免网格留下空位。"""
        needle = str(query or "").strip().casefold()
        while self.grid.count():
            self.grid.takeAt(0)

        visible = []
        for card, button, caption, searchable in self._choices:
            matched = not needle or needle in searchable
            card.setVisible(matched)
            if matched:
                visible.append(card)

        for index, card in enumerate(visible):
            row, column = divmod(index, self.COLS)
            self.grid.addWidget(card, row, column)

        count = len(visible)
        total = len(self._choices)
        self.result_label.setText(f"显示 {count} / {total} 项" if needle else f"共 {total} 项工具")
        self.empty_state.setVisible(total > 0 and count == 0)
