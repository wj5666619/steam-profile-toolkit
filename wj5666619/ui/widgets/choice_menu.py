"""Shared layout for the studio and upload menus."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QPushButton, QVBoxLayout, QWidget


class ChoiceMenu(QWidget):
    def __init__(self, title, subtitle=""):
        super().__init__()
        self.column = QVBoxLayout(self)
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
        self.column.addStretch()
        self.buttons = []

    def add_choice(self, title, description, action):
        if self.buttons:
            self.column.insertSpacing(self.column.count() - 1, 14)
        button = QPushButton(title)
        button.setFixedHeight(46)
        button.setStyleSheet(
            "QPushButton { font-size:12pt; font-weight:bold; padding:8px; "
            "background:#1b2838; color:#fff; border:1px solid #3d6c8c; border-radius:6px; }"
            "QPushButton:hover { background:#2a475e; border-color:#66a3d2; }")
        button.clicked.connect(action)
        self.column.insertWidget(self.column.count() - 1, button)
        caption = QLabel(description)
        caption.setAlignment(Qt.AlignCenter)
        caption.setWordWrap(True)
        margin = " margin-bottom:12px;" if not self.buttons else ""
        caption.setStyleSheet("color:#8fa8bd; font-size:9pt;" + margin)
        self.column.insertWidget(self.column.count() - 1, caption)
        self.buttons.append(button)
        return button
