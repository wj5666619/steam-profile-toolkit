"""wj5666619/ui/pages/community_page.py"""

import os
import urllib.parse

from PySide6.QtCore import Qt
from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QComboBox
from PySide6.QtWidgets import QFileDialog
from PySide6.QtWidgets import QGroupBox
from PySide6.QtWidgets import QHBoxLayout
from PySide6.QtWidgets import QLabel
from PySide6.QtWidgets import QLineEdit
from PySide6.QtWidgets import QListWidget
from PySide6.QtWidgets import QListWidgetItem
from PySide6.QtWidgets import QMessageBox
from PySide6.QtWidgets import QPlainTextEdit
from PySide6.QtWidgets import QPushButton
from PySide6.QtWidgets import QVBoxLayout
from PySide6.QtWidgets import QWidget

from wj5666619.jobs.community_job import CommunityActionWorker
from wj5666619.jobs.community_job import CommunityListWorker
from wj5666619.services.community import client as community_client
from wj5666619.ui.dialogs.community_dialogs import ChatDialog, NotifDialog
from wj5666619.ui.paths import default_output_dir, remember_output_dir, saved_output_dir

# 与官网 TYPES 保持一致：键 → 中文标签
COMMUNITY_TYPES = [
    ("", "全部类型"),
    ("artwork", "艺术展柜"),
    ("featured", "精选艺术展柜"),
    ("guide", "指南展柜"),
    ("workshop", "创意工坊展柜"),
    ("background", "Steam背景"),
    ("custom", "自定义"),
    ("template", "模板包 .neko"),
]

_TYPE_LABEL = dict(COMMUNITY_TYPES)
_VISIBILITY = {"public": "公开", "private": "私密", "draft": "草稿"}


class CommunityPageMixin:
    """社区页：浏览作品 / 点赞收藏 / 下载 / 一键发布。

    不负责：网络请求在 services.community.client，后台线程在 jobs.community_job。
    """

    # ------------------------------------------------------------ 构建 ----
    def _build_community_page(self):
        page = QWidget()
        root = QVBoxLayout(page)
        root.setContentsMargins(0, 8, 0, 0)

        top = QGroupBox("社区")
        top_l = QVBoxLayout(top)

        # 状态行：登录态 + 类型筛选 + 刷新
        status_row = QHBoxLayout()
        self.community_status = QLabel("加载中…")
        status_row.addWidget(self.community_status, 1)
        status_row.addWidget(QLabel("类型"))
        self.community_type = QComboBox()
        for _key, label in COMMUNITY_TYPES:
            self.community_type.addItem(label, _key)
        self.community_type.currentIndexChanged.connect(self._community_refresh)
        status_row.addWidget(self.community_type)
        self.btn_community_refresh = QPushButton("刷新")
        self.btn_community_refresh.setProperty("role", "primary")
        self.btn_community_refresh.clicked.connect(self._community_refresh)
        status_row.addWidget(self.btn_community_refresh)
        self.btn_community_notif = QPushButton("通知")
        self.btn_community_notif.clicked.connect(self._open_notifs)
        self.btn_community_chat = QPushButton("私信")
        self.btn_community_chat.clicked.connect(self._open_chat)
        status_row.addWidget(self.btn_community_notif)
        status_row.addWidget(self.btn_community_chat)
        top_l.addLayout(status_row)

        # 主体：左列表，右详情 + 互动
        body = QHBoxLayout()
        self.community_list = QListWidget()
        self.community_list.currentItemChanged.connect(self._community_select)
        body.addWidget(self.community_list, 2)

        right = QVBoxLayout()
        self.community_detail = QLabel("")
        self.community_detail.setWordWrap(True)
        self.community_detail.setAlignment(Qt.AlignTop)
        self.community_detail.setMinimumWidth(260)
        right.addWidget(self.community_detail, 1)

        act_row = QHBoxLayout()
        self.btn_community_like = QPushButton("点赞")
        self.btn_community_fav = QPushButton("收藏")
        self.btn_community_download = QPushButton("下载")
        self.btn_community_open = QPushButton("打开")
        self.btn_community_msg = QPushButton("私信作者")
        for b in (self.btn_community_like, self.btn_community_fav,
                  self.btn_community_download, self.btn_community_open,
                  self.btn_community_msg):
            b.setCursor(Qt.PointingHandCursor)
            b.setEnabled(False)
        self.btn_community_like.clicked.connect(lambda: self._community_toggle("like"))
        self.btn_community_fav.clicked.connect(lambda: self._community_toggle("fav"))
        self.btn_community_download.clicked.connect(self._community_download)
        self.btn_community_open.clicked.connect(self._community_open)
        self.btn_community_msg.clicked.connect(self._community_open_msg_author)
        act_row.addWidget(self.btn_community_like)
        act_row.addWidget(self.btn_community_fav)
        act_row.addWidget(self.btn_community_download)
        act_row.addWidget(self.btn_community_open)
        act_row.addWidget(self.btn_community_msg)
        act_row.addStretch(1)
        right.addLayout(act_row)

        # 评论区：当前作品的评论列表 + 输入发表
        right.addWidget(QLabel("评论"))
        self.community_comments = QListWidget()
        self.community_comments.setWordWrap(True)
        self.community_comments.setMaximumHeight(150)
        right.addWidget(self.community_comments)
        comment_row = QHBoxLayout()
        self.community_comment_input = QPlainTextEdit()
        self.community_comment_input.setPlaceholderText("写下你的评论…")
        self.community_comment_input.setMaximumHeight(48)
        self.btn_community_comment = QPushButton("发表")
        self.btn_community_comment.setProperty("role", "primary")
        self.btn_community_comment.clicked.connect(self._community_post_comment)
        comment_row.addWidget(self.community_comment_input, 1)
        comment_row.addWidget(self.btn_community_comment)
        right.addLayout(comment_row)
        body.addLayout(right, 3)
        top_l.addLayout(body)
        root.addWidget(top, 3)

        # 发布卡片
        pub = QGroupBox("发布到社区")
        pub_l = QVBoxLayout(pub)

        title_row = QHBoxLayout()
        title_row.addWidget(QLabel("标题"))
        self.community_title = QLineEdit()
        title_row.addWidget(self.community_title, 1)
        pub_l.addLayout(title_row)

        self.community_body = QPlainTextEdit()
        self.community_body.setPlaceholderText("介绍这个作品 / 模板包的用法、展示效果…")
        self.community_body.setMinimumHeight(70)
        pub_l.addWidget(self.community_body)

        meta_row = QHBoxLayout()
        meta_row.addWidget(QLabel("类型"))
        self.community_pub_type = QComboBox()
        for _key, label in COMMUNITY_TYPES[1:]:
            self.community_pub_type.addItem(label, _key)
        meta_row.addWidget(self.community_pub_type)
        meta_row.addWidget(QLabel("标签"))
        self.community_tags = QLineEdit()
        self.community_tags.setPlaceholderText("逗号分隔，如：夜景, 卡通")
        meta_row.addWidget(self.community_tags, 1)
        meta_row.addWidget(QLabel("可见性"))
        self.community_visibility = QComboBox()
        self.community_visibility.addItem("公开", "public")
        self.community_visibility.addItem("私密", "private")
        self.community_visibility.addItem("草稿", "draft")
        meta_row.addWidget(self.community_visibility)
        pub_l.addLayout(meta_row)

        cover_row = QHBoxLayout()
        cover_row.addWidget(QLabel("封面图"))
        self.community_cover = QLineEdit()
        cover_row.addWidget(self.community_cover, 1)
        self.btn_community_cover = QPushButton("选择…")
        self.btn_community_cover.clicked.connect(self._community_choose_cover)
        cover_row.addWidget(self.btn_community_cover)
        pub_l.addLayout(cover_row)

        pub_btn_row = QHBoxLayout()
        self.btn_community_publish = QPushButton("发布")
        self.btn_community_publish.setProperty("role", "primary")
        self.btn_community_publish.clicked.connect(self._community_publish)
        pub_btn_row.addWidget(self.btn_community_publish)
        pub_btn_row.addStretch(1)
        self.community_pub_status = QLabel("")
        pub_btn_row.addWidget(self.community_pub_status)
        pub_l.addLayout(pub_btn_row)

        root.addWidget(pub, 2)
        self._community_posts = []
        self._community_list_worker = None
        self._community_action_worker = None
        self._comment_worker = None
        self._community_loaded = False
        self._community_refresh_status()
        return page

    def _community_ensure_loaded(self):
        """首次切到社区页时自动拉一次列表；之后手动刷新，避免来回切换重复联网。"""
        if not self._community_loaded:
            self._community_refresh()

    # ------------------------------------------------------------ 状态 ----
    def _community_refresh_status(self):
        """根据本机会话刷新顶部登录态提示。"""
        session = community_client.current_session()
        if session:
            name = session.get("nickname") or session.get("email") or "社区用户"
            self.community_status.setText("已登录：" + name)
        else:
            self.community_status.setText("未登录（点赞 / 收藏 / 发布需先到「设置」登录社区账号）")

    def _community_current_post(self):
        item = self.community_list.currentItem()
        if item is None:
            return None
        return item.data(Qt.UserRole)

    # ------------------------------------------------------------ 列表 ----
    def _community_refresh(self):
        ptype = self.community_type.currentData() or None
        old = self._community_list_worker
        if old is not None and old.isRunning():
            return
        self.btn_community_refresh.setEnabled(False)
        self.community_status.setText("正在拉取作品…")
        self._community_list_worker = CommunityListWorker(30, ptype)
        self._community_list_worker.done.connect(self._community_on_list)
        self._community_list_worker.fail.connect(self._community_on_list_fail)
        self._community_list_worker.start()

    def _community_on_list(self, posts):
        self._community_list_worker = None
        self.btn_community_refresh.setEnabled(True)
        self._community_loaded = True
        self._community_posts = posts or []
        self._community_render(self._community_posts)
        self._community_refresh_status()
        if not self._community_posts:
            self.community_detail.setText("暂无作品，换个类型看看，或发布第一个作品。")

    def _community_on_list_fail(self, msg):
        self._community_list_worker = None
        self.btn_community_refresh.setEnabled(True)
        self._community_refresh_status()
        QMessageBox.warning(self, "社区加载失败", str(msg))

    def _community_render(self, posts):
        self.community_list.blockSignals(True)
        self.community_list.clear()
        for p in posts:
            label = _TYPE_LABEL.get(p.get("type", ""), p.get("type", ""))
            text = f"{label} · {p.get('title', '未命名作品')}"
            text += f"    ♥ {p.get('likes', 0)}  ★ {p.get('favs', 0)}"
            item = QListWidgetItem(text)
            item.setData(Qt.UserRole, p)
            self.community_list.addItem(item)
        self.community_list.blockSignals(False)
        if self.community_list.count():
            self.community_list.setCurrentRow(0)

    def _community_select(self, *_):
        p = self._community_current_post()
        if not p:
            return
        self.btn_community_like.setEnabled(True)
        self.btn_community_fav.setEnabled(True)
        self.btn_community_download.setEnabled(bool(p.get("url")))
        self.btn_community_open.setEnabled(bool(p.get("id")))
        me = (community_client.current_session() or {}).get("user_id")
        self.btn_community_msg.setEnabled(
            bool(p.get("author_id")) and str(p.get("author_id")) != str(me))

        tags = "、".join(p.get("tags") or [])
        visibility = _VISIBILITY.get(p.get("visibility", "public"), "公开")
        game = (p.get("game_name") or "").strip()
        lines = [
            f"<b>{p.get('title', '未命名作品')}</b>",
            f"作者：{p.get('author', 'guest')}　类型：{_TYPE_LABEL.get(p.get('type', ''), '')}",
            f"可见性：{visibility}　点赞 {p.get('likes', 0)}　收藏 {p.get('favs', 0)}　浏览 {p.get('views', 0)}",
        ]
        if game:
            lines.append("关联游戏：" + game)
        if tags:
            lines.append("标签：" + tags)
        body = (p.get("body") or "").strip()
        if body:
            lines.append("")
            lines.append(body)
        self.community_detail.setText("\n".join(lines))
        self._community_load_comments(p)

    # ------------------------------------------------------------ 评论 ----
    def _community_load_comments(self, post):
        self.community_comments.clear()
        post_id = post.get("id")
        if not post_id:
            return
        old = self._comment_worker
        if old is not None and old.isRunning():
            return
        self._comment_worker = CommunityActionWorker("comments", post_id=post_id)
        self._comment_worker.done.connect(self._community_on_comments)
        self._comment_worker.fail.connect(self._community_on_comment_fail)
        self._comment_worker.start()

    def _community_on_comments(self, comments):
        self._comment_worker = None
        self.community_comments.clear()
        for c in (comments or []):
            time = str(c.get("created_at") or "")[:16]
            who = c.get("author", "guest")
            text = f"<b>{who}</b>　{c.get('body', '')}"
            if time:
                text += f"<br><span style='color:#8fa8bd'>{time}</span>"
            item = QListWidgetItem()
            item.setText(text)
            self.community_comments.addItem(item)
        if not self.community_comments.count():
            self.community_comments.addItem(QListWidgetItem("还没有评论，来抢沙发。"))

    def _community_on_comment_fail(self, msg):
        self._comment_worker = None
        self.community_comments.clear()
        self.community_comments.addItem(QListWidgetItem("评论加载失败：" + str(msg)))

    def _community_post_comment(self):
        p = self._community_current_post()
        if not p or not self._community_require_login():
            return
        body = self.community_comment_input.toPlainText().strip()
        if not body:
            return
        from wj5666619.common import moderation
        if moderation.hit(body):
            QMessageBox.warning(self, "评论未发送", "内容包含违规词，请修改后再发布。")
            return
        old = self._comment_worker
        if old is not None and old.isRunning():
            return
        self.btn_community_comment.setEnabled(False)
        self._comment_worker = CommunityActionWorker(
            "add_comment", post_id=p.get("id"), body=body)
        self._comment_worker.done.connect(self._community_on_comment_done)
        self._comment_worker.fail.connect(self._community_on_comment_post_fail)
        self._comment_worker.start()

    def _community_on_comment_done(self, _result):
        self._comment_worker = None
        self.btn_community_comment.setEnabled(True)
        self.community_comment_input.clear()
        p = self._community_current_post()
        if p:
            self._community_load_comments(p)

    def _community_on_comment_post_fail(self, msg):
        self._comment_worker = None
        self.btn_community_comment.setEnabled(True)
        QMessageBox.warning(self, "评论失败", str(msg))

    # ------------------------------------------------------------ 对话框 ----
    def _open_notifs(self):
        if not self._community_require_login():
            return
        NotifDialog(self).exec()

    def _open_chat(self):
        if not self._community_require_login():
            return
        ChatDialog(self).exec()

    def _community_open_msg_author(self):
        p = self._community_current_post()
        if not p or not self._community_require_login():
            return
        aid = p.get("author_id")
        if not aid:
            return
        dlg = ChatDialog(self)
        dlg.start_chat(aid, p.get("author", "用户"))
        dlg.exec()

    def _community_require_login(self):
        if community_client.current_session():
            return True
        QMessageBox.warning(self, "需要登录", "请先到「设置」登录社区账号后再操作。")
        return False

    def _community_toggle(self, kind):
        p = self._community_current_post()
        if not p or not self._community_require_login():
            return
        old = self._community_action_worker
        if old is not None and old.isRunning():
            return
        self._community_action_worker = CommunityActionWorker(kind, post_id=p["id"])
        self._community_action_worker.done.connect(
            lambda res: self._community_on_toggle_done(kind, p, res))
        self._community_action_worker.fail.connect(self._community_on_action_fail)
        self._community_action_worker.start()

    def _community_on_toggle_done(self, kind, post, result):
        self._community_action_worker = None
        if kind == "like":
            post["likes"] = max(0, post["likes"] + (1 if result else -1))
            self.btn_community_like.setText("已点赞" if result else "点赞")
        else:
            post["favs"] = max(0, post["favs"] + (1 if result else -1))
            self.btn_community_fav.setText("已收藏" if result else "收藏")
        self._community_select()

    def _community_on_action_fail(self, msg):
        self._community_action_worker = None
        QMessageBox.warning(self, "操作失败", str(msg))

    # ------------------------------------------------------------ 下载 ----
    def _community_download(self):
        p = self._community_current_post()
        if not p:
            return
        url = p.get("url") or ""
        if not url:
            QMessageBox.information(self, "无可下载文件", "该作品没有附带模板包或文件。")
            return
        out_dir = saved_output_dir() or default_output_dir()
        chosen = QFileDialog.getExistingDirectory(self, "保存到目录", out_dir)
        if not chosen:
            return
        remember_output_dir(chosen)
        name = self._community_download_name(p, url)
        dest = os.path.join(chosen, name)
        old = self._community_action_worker
        if old is not None and old.isRunning():
            return
        self.btn_community_download.setEnabled(False)
        self._community_action_worker = CommunityActionWorker(
            "download", url=url, dest=dest, post_id=p.get("id"))
        self._community_action_worker.done.connect(self._community_on_download_done)
        self._community_action_worker.fail.connect(self._community_on_download_fail)
        self._community_action_worker.start()

    @staticmethod
    def _community_download_name(post, url):
        ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower()
        if not ext:
            ext = ".neko"
        base = "".join(ch for ch in (post.get("title") or "steam") if ch not in '\\/:*?"<>|').strip()
        base = base or "steam"
        return base + ext

    def _community_on_download_done(self, path):
        self._community_action_worker = None
        self.btn_community_download.setEnabled(True)
        p = self._community_current_post()
        is_pack = (p is not None and p.get("type") == "template") \
            or str(path).lower().endswith(".neko")
        if is_pack and hasattr(self, "apply_template_bundle"):
            if self.apply_template_bundle(str(path)):
                QMessageBox.information(
                    self, "已载入作图坊",
                    "模板已载入作图坊，可直接微调、替换素材或导出。")
                return
        QMessageBox.information(self, "下载完成", "已保存到：" + str(path))

    def _community_on_download_fail(self, msg):
        self._community_action_worker = None
        self.btn_community_download.setEnabled(True)
        QMessageBox.warning(self, "下载失败", str(msg))

    # ------------------------------------------------------------ 打开 ----
    def _community_open(self):
        p = self._community_current_post()
        if not p:
            return
        if p.get("url"):
            QDesktopServices.openUrl(QUrl(p["url"]))
            return
        base = self._community_site_base()
        if base:
            QDesktopServices.openUrl(QUrl(base + "#?post=" + str(p.get("id"))))

    @staticmethod
    def _community_site_base():
        try:
            from wj5666619.common.paths import resource_path
            with open(resource_path("data/resource/website.txt"), encoding="utf-8-sig") as f:
                return f.read().strip().rstrip("/")
        except OSError:
            return ""

    # ------------------------------------------------------------ 发布 ----
    def _community_choose_cover(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择封面图", "", "图片文件 (*.png *.jpg *.jpeg *.webp *.gif)")
        if path:
            self.community_cover.setText(path)

    def _community_publish(self):
        title = self.community_title.text().strip()
        if not title:
            QMessageBox.warning(self, "提示", "请填写作品标题。")
            return
        if not self._community_require_login():
            return
        body = self.community_body.toPlainText().strip()
        ptype = self.community_pub_type.currentData()
        tags = [t.strip() for t in self.community_tags.text().replace("，", ",").split(",") if t.strip()]
        visibility = self.community_visibility.currentData()
        cover = self.community_cover.text().strip() or None

        old = self._community_action_worker
        if old is not None and old.isRunning():
            return
        self.btn_community_publish.setEnabled(False)
        self.community_pub_status.setText("发布中…")
        self._community_action_worker = CommunityActionWorker(
            "publish", title=title, body=body, ptype=ptype, tags=tags,
            url="", visibility=visibility, cover_path=cover)
        self._community_action_worker.done.connect(self._community_on_publish_done)
        self._community_action_worker.fail.connect(self._community_on_publish_fail)
        self._community_action_worker.start()

    def _community_on_publish_done(self, _result):
        self._community_action_worker = None
        self.btn_community_publish.setEnabled(True)
        self.community_pub_status.setText("已发布")
        self.community_title.clear()
        self.community_body.clear()
        self.community_tags.clear()
        self.community_cover.clear()
        self._community_refresh()

    def _community_on_publish_fail(self, msg):
        self._community_action_worker = None
        self.btn_community_publish.setEnabled(True)
        self.community_pub_status.setText("发布失败")
        QMessageBox.warning(self, "发布失败", str(msg))
