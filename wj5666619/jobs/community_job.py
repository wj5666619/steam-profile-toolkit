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


class CommunityListWorker(QThread):
    """后台拉取社区作品列表；done 发归一化 dict 列表，fail 发中文文案。"""
    done = Signal(list)
    fail = Signal(str)

    def __init__(self, limit=30, ptype=None):
        super().__init__()
        self.limit = limit
        self.ptype = ptype

    def run(self):
        try:
            self.done.emit(client.list_posts(self.limit, self.ptype))
        except Exception as e:
            self.fail.emit(str(e))


class CommunityActionWorker(QThread):
    """点赞 / 收藏 / 下载 / 发布 通用后台动作；不碰控件，只发结果或错误文案。

    action: like / fav / download / publish。
    done 发动作结果（bool 状态 / 下载路径 / 新作品 id）；fail 发中文文案。
    """
    done = Signal(object)
    fail = Signal(str)

    def __init__(self, action, **payload):
        super().__init__()
        self.action = action
        self.payload = payload

    def run(self):
        try:
            if self.action == "like":
                result = client.toggle_like(self.payload["post_id"])
            elif self.action == "fav":
                result = client.toggle_fav(self.payload["post_id"])
            elif self.action == "download":
                result = client.download_to(
                    self.payload["url"], self.payload["dest"], self.payload.get("post_id"))
            elif self.action == "publish":
                result = client.publish_post(**self.payload)
            else:
                raise RuntimeError("未知社区动作：" + str(self.action))
            self.done.emit(result)
        except Exception as e:
            self.fail.emit(str(e))
