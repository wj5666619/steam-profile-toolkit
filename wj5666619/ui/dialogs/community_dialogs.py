"""社区通知 / 私信对话框（桌面端社区页二级面板）。

不负责：网络请求在 services.community.client，后台线程在 jobs.community_job。
本文件只拼控件、喂入后台结果。
"""
from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog
from PySide6.QtWidgets import QHBoxLayout
from PySide6.QtWidgets import QLabel
from PySide6.QtWidgets import QListWidget
from PySide6.QtWidgets import QListWidgetItem
from PySide6.QtWidgets import QMessageBox
from PySide6.QtWidgets import QPlainTextEdit
from PySide6.QtWidgets import QPushButton
from PySide6.QtWidgets import QSplitter
from PySide6.QtWidgets import QTextEdit
from PySide6.QtWidgets import QVBoxLayout
from PySide6.QtWidgets import QWidget

from wj5666619.common import i18n
from wj5666619.common import moderation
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


class ChatDialog(QDialog):
    """私信：左会话列表，右对话气泡；可收发。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("私信")
        self.setWindowFlags(Qt.Dialog | Qt.WindowTitleHint | Qt.WindowSystemMenuHint |
                            Qt.WindowCloseButtonHint)
        self.resize(680, 500)
        self._worker = None
        self._worker_action = ""
        self._other_id = None
        self._other_name = ""
        self._build_ui()
        self.refresh_conversations()

    def _build_ui(self):
        lay = QHBoxLayout(self)
        splitter = QSplitter(Qt.Horizontal)

        left = QWidget()
        left_l = QVBoxLayout(left)
        left_l.setContentsMargins(0, 0, 0, 0)
        self.conv_list = QListWidget()
        self.conv_list.currentItemChanged.connect(self._on_select_conv)
        left_l.addWidget(self.conv_list)
        splitter.addWidget(left)

        right = QWidget()
        right_l = QVBoxLayout(right)
        self.conv_title = QLabel("选择一个会话")
        self.conv_title.setProperty("role", "avatar")
        self.messages = QTextEdit()
        self.messages.setReadOnly(True)
        right_l.addWidget(self.conv_title)
        right_l.addWidget(self.messages, 1)

        row = QHBoxLayout()
        self.input = QPlainTextEdit()
        self.input.setPlaceholderText("输入消息…")
        self.input.setMaximumHeight(64)
        self.btn_send = QPushButton("发送")
        self.btn_send.setProperty("role", "primary")
        self.btn_send.clicked.connect(self._send)
        row.addWidget(self.input, 1)
        row.addWidget(self.btn_send)
        right_l.addLayout(row)
        splitter.addWidget(right)
        splitter.setStretchFactor(1, 1)
        lay.addWidget(splitter, 1)

    def refresh_conversations(self):
        if not client.current_session():
            self.conv_list.clear()
            self.messages.setPlainText("未登录社区账号，暂无私信。")
            return
        self._run("conversations")

    def start_chat(self, other_id, other_name=""):
        """从作者主页 / 作品详情直接发起与某人的对话（可能是新会话）。"""
        if not other_id:
            return
        self._other_id = other_id
        self._other_name = other_name or "用户"
        self.conv_title.setText(self._other_name)
        self._run("messages", other_id=other_id)
        self._run("mark_chat_read", other_id=other_id)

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
        self.btn_send.setEnabled(True)
        if self._worker_action == "send_message":
            self.input.clear()
            if self._other_id:
                self._run("messages", other_id=self._other_id)
            return
        if self._worker_action == "conversations":
            self.conv_list.clear()
            for m in (rows or []):
                last = "（已撤回）" if m.get("recalled") else (m.get("body") or "")
                item = QListWidgetItem(f"{m.get('other', '用户')}\n{last}")
                item.setData(Qt.UserRole, m)
                self.conv_list.addItem(item)
            if self.conv_list.count():
                self.conv_list.setCurrentRow(0)
            else:
                self.messages.setPlainText("还没有私信，从创作者主页或作品详情发起。")
        elif self._worker_action == "messages":
            self._render_messages(rows or [])

    def _on_fail(self, msg):
        self._worker = None
        self.btn_send.setEnabled(True)
        self.messages.setPlainText("加载失败：" + str(msg))

    def _on_select_conv(self, current, _prev):
        if current is None:
            return
        m = current.data(Qt.UserRole)
        if not m:
            return
        self._other_id = m.get("other_id")
        self._other_name = m.get("other", "用户")
        self.conv_title.setText(self._other_name)
        self._run("messages", other_id=self._other_id)
        self._run("mark_chat_read", other_id=self._other_id)

    def _render_messages(self, rows):
        self.messages.clear()
        if not rows:
            self.messages.setPlainText("还没有消息，打个招呼吧。")
            return
        html = []
        for m in rows:
            who = "我" if m.get("mine") else self._other_name
            text = "（已撤回）" if m.get("recalled") else (m.get("body") or "")
            align = "right" if m.get("mine") else "left"
            color = "#66a3d2" if m.get("mine") else "#8fa8bd"
            html.append(
                f"<div style='text-align:{align};margin:4px 0;'>"
                f"<span style='color:{color};font-size:11px;'>{who}</span><br>{text}</div>")
        self.messages.setHtml("".join(html))
        self.messages.verticalScrollBar().setValue(
            self.messages.verticalScrollBar().maximum())

    def _send(self):
        body = self.input.toPlainText().strip()
        if not body:
            return
        if not self._other_id:
            self.messages.setPlainText("请先选择一个会话。")
            return
        if moderation.hit(body):
            QMessageBox.warning(self, "消息未发送", "内容包含违规词，请修改后再发送。")
            return
        self.btn_send.setEnabled(False)
        self._run("send_message", other_id=self._other_id, body=body)

    def closeEvent(self, event):
        w = self._worker
        if w is not None and w.isRunning():
            w.wait(2000)
        super().closeEvent(event)
