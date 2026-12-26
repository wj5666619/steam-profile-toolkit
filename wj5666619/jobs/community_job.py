"""官网社区账号后台线程。

不碰控件、不弹界面：登录成功发 ok(会话 dict)，失败发 fail(中文文案)；
资料刷新在后台静默完成，完成发 done。
调用方：ui.dialogs.settings
"""
from PySide6.QtCore import QThread
from PySide6.QtCore import Signal

from wj5666619.services.community import client


class CommunityLoginWorker(QThread):
    ok = Signal(dict)
    fail = Signal(str)

    def __init__(self, email, password):
        super().__init__()
        self.email = email
        self.password = password

    def run(self):
        try:
            self.ok.emit(client.login(self.email, self.password))
        except Exception as e:
            self.fail.emit(str(e))


class CommunityRefreshWorker(QThread):
    done = Signal()

    def run(self):
        try:
            client.refresh_profile()
        except Exception:
            pass
        self.done.emit()
