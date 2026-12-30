"""全局命令面板（Ctrl+K）：搜索命令并跳转，纯界面组件，不碰业务逻辑。

命令表由装配层（Shell）传入；本组件只负责过滤、高亮与触发回调。
不读文件、不联网；调用方：app.shell。
"""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)


class CommandPalette(QDialog):
    """输入关键字过滤命令列表，回车 / 双击执行对应回调。"""

    def __init__(self, commands, parent=None):
        super().__init__(parent)
        self.setWindowTitle("命令面板")
        self.setModal(False)
        self.setWindowFlag(Qt.FramelessWindowHint)
        self.setMinimumWidth(420)
        self._commands = list(commands)

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)

        self.search = QLineEdit()
        self.search.setPlaceholderText("输入命令或关键词…")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._refresh)
        root.addWidget(self.search)

        self.list = QListWidget()
        self.list.setMinimumHeight(280)
        self.list.itemDoubleClicked.connect(self._activate)
        root.addWidget(self.list)

        self.hint = QLabel("↑↓ 选择 · 回车执行 · Esc 关闭")
        self.hint.setProperty("role", "muted")
        root.addWidget(self.hint)

        self._refresh()
        self.search.setFocus()

    def _matches(self, needle, label, hint):
        if not needle:
            return True
        hay = (label + " " + hint).lower()
        return all(part in hay for part in needle.lower().split())

    def _refresh(self):
        needle = self.search.text().strip()
        self.list.clear()
        for label, callback, hint in self._commands:
            if not self._matches(needle, label, hint or ""):
                continue
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, callback)
            if hint:
                item.setToolTip(hint)
            self.list.addItem(item)
        if self.list.count():
            self.list.setCurrentRow(0)

    def _activate(self, _item=None):
        item = self.list.currentItem()
        if item is None:
            return
        callback = item.data(Qt.UserRole)
        self.hide()
        if callable(callback):
            callback()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.hide()
            event.accept()
            return
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self._activate()
            event.accept()
            return
        super().keyPressEvent(event)

    def open_palette(self):
        """居中到父窗口后展开；清空上次输入并聚焦搜索框。"""
        self.search.clear()
        self._refresh()
        if self.parentWidget() is not None:
            geo = self.parentWidget().geometry()
            self.move(geo.center().x() - self.width() // 2, geo.top() + 90)
        self.show()
        self.raise_()
        self.search.setFocus()
