"""Project undo states share immutable image assets; only JSON is copied."""

import copy
from time import monotonic
from PySide6.QtCore import QObject, QEvent, Qt
from PySide6.QtWidgets import QApplication, QWidget


class TemplateHistory(QObject):
    def __init__(self, editor):
        super().__init__(editor)
        self.e = editor
        self.entries = []
        self.index = -1
        self.group = None
        self.saved = None
        self.restoring = False
        QApplication.instance().installEventFilter(self)

    def eventFilter(self, obj, event):
        if event.type() not in (QEvent.ShortcutOverride, QEvent.KeyPress):
            return False
        if (
            event.key() not in (Qt.Key_Z, Qt.Key_Y)
            or not event.modifiers() & Qt.ControlModifier
        ):
            return False
        if (
            not isinstance(obj, QWidget)
            or not self.e.isVisible()
            or obj.window() != self.e.window()
        ):
            return False
        if (
            obj is not self.e.window()
            and obj is not self.e
            and not self.e.isAncestorOf(obj)
        ):
            return False
        event.accept()
        if event.type() == QEvent.KeyPress:
            self.step(
                1
                if event.key() == Qt.Key_Y or event.modifiers() & Qt.ShiftModifier
                else -1
            )
        return True

    def reset(self):
        self.entries = []
        self.index = -1
        self.group = None
        self.record()
        self.mark_saved()

    def mark_saved(self):
        self.saved = self.entries[self.index][0]
        self.group = None
        self.sync()

    def sync(self):
        self.e.undo_button.setEnabled(self.index > 0)
        redo = getattr(self.e, "redo_button", None)
        if redo is not None:
            redo.setEnabled(self.index + 1 < len(self.entries))
        self.e.dirty = self.entries[self.index][0] != self.saved

    def record(self, key=None):
        e = self.e
        if self.restoring or e.busy or e.canvas.drag is not None:
            return
        if self.index >= 0 and self.entries[self.index][0] == e.doc:
            return
        now = monotonic()
        row = e.layers.currentRow()
        group = (key, row, e.mask_target) if key else None
        merge = group and group == self.group and now - self.last < 0.6
        self.group = group
        self.last = now
        del self.entries[self.index + 1 :]
        if merge:
            self.entries.pop()
        self.entries.append((copy.deepcopy(e.doc), dict(e.assets), row, e.mask_target))
        # Bound retained, replaced images as well as the number of edits.
        seen = set(e.assets)
        pixels = 0
        for i in range(len(self.entries) - 2, -1, -1):
            for name, im in self.entries[i][1].items():
                if name not in seen:
                    pixels += im.width * im.height
                    seen.add(name)
            if len(self.entries) - i > 60 or (
                pixels > 48000000 and i < len(self.entries) - 2
            ):
                del self.entries[: i + 1]
                break
        self.index = len(self.entries) - 1
        self.sync()

    def step(self, delta):
        e = self.e
        if not 0 <= self.index + delta < len(self.entries):
            return
        e.pause()
        e.canvas.drag = None
        self.restoring = True
        self.group = None
        try:
            self.index += delta
            doc, assets, row, target = self.entries[self.index]
            e.doc = copy.deepcopy(doc)
            e.assets = dict(assets)
            # name/author 输入框已移除（改为模板类型下拉），旧版兼容保留判断
            if getattr(e, "title", None) is not None:
                e.title.setText(doc["name"])
            if getattr(e, "author", None) is not None:
                e.author.setText(doc["author"])
            e.sync_bg()
            e.refresh()
            e.layers.setCurrentRow(row)
            e.target(target)
            self.sync()
            e.status.setText("已撤销  ·  Ctrl+Y 重做" if delta < 0 else "已重做")
        finally:
            self.restoring = False
