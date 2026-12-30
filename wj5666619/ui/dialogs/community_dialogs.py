"""社区通知对话框（桌面端社区页二级面板）。

不负责：网络请求在 services.community.client，后台线程在 jobs.community_job。
本文件只拼控件、喂入后台结果。
"""
from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog
from PySide6.QtWidgets import QLabel
from PySide6.QtWidgets import QListWidget
from PySide6.QtWidgets import QListWidgetItem
from PySide6.QtWidgets import QVBoxLayout

from wj5666619.common import i18n
from wj5666619.jobs.community_job import CommunityActionWorker
from wj5666619.services.community import client


def _fmt_iso(ts):
    """ISO8601 → 'YYYY-MM-DD HH:MM'；脏数据原样截断返回。"""
    if not ts:
        return ""
    s = str(ts).strip()
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return s[:16]


class NotifDialog(QDialog):
    """收到的互动通知列表；打开时自动标记全部已读。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(i18n.t("notif.title"))
        self.setWindowFlags(Qt.Dialog | Qt.WindowTitleHint | Qt.WindowSystemMenuHint |
                            Qt.WindowCloseButtonHint)
        self.resize(520, 460)
        self._worker = None
        self._worker_action = ""
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        lay = QVBoxLayout(self)
        self.list = QListWidget()
        self.list.setWordWrap(True)
        lay.addWidget(self.list, 1)
        self.status = QLabel("")
        lay.addWidget(self.status)

    def refresh(self):
        if not client.current_session():
            self.list.clear()
            self.status.setText(i18n.t("notif.empty.login"))
            return
        self.status.setText(i18n.t("notif.empty.loading"))
        self._run("notifications")

    def _run(self, action, **payload):
        old = self._worker
        if old is not None and old.isRunning():
            old.wait(2000)
        self._worker_action = action
        self._worker = CommunityActionWorker(action, **payload)
        self._worker.done.connect(self._on_done)
        self._worker.fail.connect(self._on_fail)
        self._worker.start()

    def _on_done(self, rows):
        self._worker = None
        self.list.clear()
        rows = rows or []
        if not rows:
            self.status.setText(i18n.t("notif.empty.none"))
            return
        self.status.setText("")
        for n in rows:
            title = n.get("post_title") or ""
            obj = f"《{title}》" if title else ""
            line = f"<b>{n.get('actor', 'guest')}</b> {n.get('action', '互动')} {obj}"
            body = n.get("body") or ""
            time = _fmt_iso(n.get("created_at"))
            text = line + (f"<br><span style='color:#8fa8bd'>“{body}”</span>" if body else "")
            if time:
                text += f"<br><span style='color:#8fa8bd'>{time}</span>"
            item = QListWidgetItem()
            item.setText(text)
            if not n.get("read"):
                item.setForeground(self.palette().highlight())
            self.list.addItem(item)
        # 展示后把未读标记为已读，静默失败不影响列表
        self._run("mark_notifs_read")

    def _on_fail(self, msg):
        self._worker = None
        self.status.setText("加载失败：" + str(msg))

    def closeEvent(self, event):
        w = self._worker
        if w is not None and w.isRunning():
            w.wait(2000)
        super().closeEvent(event)
