"""设置对话框。

不负责：不改业务数据。
调用方：app.shell"""

import os
import sys

from PySide6.QtCore import QUrl
from PySide6.QtCore import Qt
from PySide6.QtCore import Signal
from PySide6.QtGui import QCursor
from PySide6.QtGui import QDesktopServices
from PySide6.QtGui import QKeySequence
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication
from PySide6.QtWidgets import QCheckBox
from PySide6.QtWidgets import QComboBox
from PySide6.QtWidgets import QDialog
from PySide6.QtWidgets import QFileDialog
from PySide6.QtWidgets import QFrame
from PySide6.QtWidgets import QGridLayout
from PySide6.QtWidgets import QHBoxLayout
from PySide6.QtWidgets import QLabel
from PySide6.QtWidgets import QLineEdit
from PySide6.QtWidgets import QListWidget
from PySide6.QtWidgets import QListWidgetItem
from PySide6.QtWidgets import QMessageBox
from PySide6.QtWidgets import QProgressBar
from PySide6.QtWidgets import QPushButton
from PySide6.QtWidgets import QScrollArea
from PySide6.QtWidgets import QStackedWidget
from PySide6.QtWidgets import QTextEdit
from PySide6.QtWidgets import QVBoxLayout
from PySide6.QtWidgets import QWidget

from wj5666619.common import autostart
from wj5666619.common import shortcuts
from wj5666619.common import export_history
from wj5666619.common import i18n
from wj5666619.common import runtime
from wj5666619.common.paths import app_root_dir
from wj5666619.common.preference import get_bool, get_pref, set_pref
from wj5666619.jobs.update_jobs import UpdateCheckWorker
from wj5666619.jobs.update_jobs import UpdateDownloadWorker
from wj5666619.jobs.community_job import CommunityLoginWorker
from wj5666619.services.community import client as community_client
from wj5666619.updater.manifest import source_url
from wj5666619.updater.manifest import update_sources
from wj5666619.ui.theme.apply import apply_theme
from wj5666619.ui.theme.apply import current_theme
from wj5666619.ui.theme.apply import save_theme_pref
from wj5666619.ui.theme.palette import THEMES
from wj5666619.ui.widgets.avatar import avatar_pixmap
from wj5666619.updater.manifest import load_update_config
from wj5666619.updater.manifest import update_config_ready
from wj5666619.updater.script import is_inno_setup
from wj5666619.ui.paths import remember_output_dir, saved_output_dir
from wj5666619.updater.script import launch_installer
from wj5666619.updater.script import launch_updater
from wj5666619.version import APP_VERSION
from wj5666619.version import version_newer


class _ShortcutCapture(QPushButton):
    """点击后捕获下一个按键组合，发出序列化后的快捷键字符串。"""

    captured = Signal(str)

    def __init__(self, action_id, current, parent=None):
        super().__init__(parent)
        self.action_id = action_id
        self._recording = False
        self.setFixedWidth(128)
        self.setCursor(Qt.PointingHandCursor)
        self.set_sequence(current)
        self.clicked.connect(self._begin_capture)

    def set_sequence(self, seq_str):
        self.setText(seq_str or "未设置")

    def _begin_capture(self):
        self._recording = True
        self.setText("请按按键…")
        self.setFocus()
        self.grabKeyboard()

    def keyPressEvent(self, event):
        if not self._recording:
            super().keyPressEvent(event)
            return
        key = event.key()
        if key in (Qt.Key_Control, Qt.Key_Shift, Qt.Key_Alt, Qt.Key_Meta):
            return  # 单独按修饰键，等待组合键
        if key == Qt.Key_Escape:
            self._cancel()
            event.accept()
            return
        seq = QKeySequence(event.modifiers() | key)
        self._recording = False
        self.releaseKeyboard()
        self.captured.emit(seq.toString(QKeySequence.PortableText))
        event.accept()

    def _cancel(self):
        self._recording = False
        self.releaseKeyboard()
        self.set_sequence(shortcuts.sequence(self.action_id))

    def focusOutEvent(self, event):
        if self._recording:
            self._cancel()
        super().focusOutEvent(event)



class SettingsDialog(QDialog):
    """设置窗口：左侧目录，右侧「主题 / 关于 / 检查更新」三页。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("设置")
        self.setWindowFlags(Qt.Dialog | Qt.WindowTitleHint | Qt.WindowSystemMenuHint |
                            Qt.WindowCloseButtonHint)
        self.resize(800, 580)
        self.setMinimumSize(700, 500)
        self._build_ui()
        self.nav.setCurrentRow(0)

    def showEvent(self, event):
        # 窗口是后来创建的，打开时把当前主题补应用到它自己身上。
        # 这里必须现取 current_theme()：模块级变量在导入时就复制了一份，
        # 用过期的值会把用户刚选的主题顶回经典 Steam。
        super().showEvent(event)
        apply_theme(QApplication.instance(), current_theme())

    def _build_ui(self):
        root = QHBoxLayout(self)
        # 留出外边距，让左侧导航成为一块独立的圆角面板，而不是贴在窗口边上
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(14)

        nav_panel = QFrame()
        nav_panel.setObjectName("navPanel")
        nav_panel.setFixedWidth(160)
        nav_lay = QVBoxLayout(nav_panel)
        nav_lay.setContentsMargins(8, 8, 8, 8)
        self.nav = QListWidget()
        self.nav.setObjectName("navList")
        self._nav_keys = ["set.theme", "set.prefs", "set.history",
                          "set.account", "set.shortcuts", "set.about", "set.update"]
        self.nav.addItems([i18n.t(k) for k in self._nav_keys])
        self.nav.currentRowChanged.connect(self._select_page)
        nav_lay.addWidget(self.nav)
        root.addWidget(nav_panel)

        right = QVBoxLayout()
        right.setContentsMargins(4, 2, 4, 2)
        self.pages = QStackedWidget()
        self.pages.addWidget(self._build_theme_page())
        self.pages.addWidget(self._build_prefs_page())
        self.pages.addWidget(self._build_history_page())
        self.pages.addWidget(self._build_account_page())
        self.pages.addWidget(self._build_shortcuts_page())
        self.pages.addWidget(self._build_about_page())
        self.pages.addWidget(self._build_update_page())
        right.addWidget(self.pages, 1)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        close_btn = QPushButton("关闭")
        close_btn.setFixedWidth(90)
        close_btn.clicked.connect(self.close)
        btn_row.addWidget(close_btn)
        right.addLayout(btn_row)
        root.addLayout(right, 1)

    def _select_page(self, row):
        if 0 <= row < self.pages.count():
            self.pages.setCurrentIndex(row)

    def refresh_nav_lang(self):
        """切换语言后重刷左侧导航标签。"""
        for row, key in enumerate(self._nav_keys):
            self.nav.item(row).setText(i18n.t(key))

    def _on_lang_changed(self):
        code = self.lang_combo.currentData()
        if not code:
            return
        i18n.set_lang(code)
        self.refresh_nav_lang()
        parent = self.parent()
        if hasattr(parent, "refresh_nav_lang"):
            parent.refresh_nav_lang()

    # ------------------------------------------------------------ 主题页 ----
    def _build_theme_page(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setAlignment(Qt.AlignTop)

        title = QLabel(i18n.t("set.theme"))
        title.setStyleSheet("font-size:16pt; font-weight:bold;")
        lay.addWidget(title)
        desc = QLabel("选一个喜欢的配色，整个工具箱立即生效，下次启动也会记住。")
        desc.setStyleSheet("color:#8fa8bd;")
        lay.addWidget(desc)
        lay.addSpacing(10)

        grid = QGridLayout()
        grid.setSpacing(12)
        grid.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.theme_buttons = {}
        keys = list(THEMES.keys())
        for i, key in enumerate(keys):
            card = QPushButton()
            card.setFixedSize(196, 84)
            card.setCursor(QCursor(Qt.PointingHandCursor))
            card._theme_swatch = True   # 色板本身不参与主题色替换
            card.clicked.connect(lambda _, k=key: self._choose_theme(k))
            self.theme_buttons[key] = card
            grid.addWidget(card, i // 3, i % 3)
        self._refresh_theme_cards()
        lay.addLayout(grid)
        lay.addStretch()
        return page

    def _refresh_theme_cards(self):
        for key, card in self.theme_buttons.items():
            t = THEMES[key]
            active = key == current_theme()
            border = "#ffffff" if active else t["border"]
            fg = "#1f2937" if key == "light" else t["text"]
            card.setStyleSheet(f"""
                QPushButton {{
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                        stop:0 {t['panel']}, stop:0.55 {t['accent']},
                        stop:1 {t['button_active']});
                    color:{fg}; border:{3 if active else 1}px solid {border};
                    border-radius:6px; font-weight:bold; font-size:10pt;
                }}""")
            card.setText(f"●  {t['name']}" if active else t["name"])

    def _choose_theme(self, key):
        app = QApplication.instance()
        apply_theme(app, key)
        save_theme_pref(key)
        self._refresh_theme_cards()

    # ------------------------------------------------------------ 偏好页 ----
    def _build_prefs_page(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setAlignment(Qt.AlignTop)

        title = QLabel(i18n.t("set.prefs"))
        title.setStyleSheet("font-size:16pt; font-weight:bold;")
        lay.addWidget(title)
        desc = QLabel("常用行为与网络选项，改动即时保存，下次启动仍然生效。")
        desc.setStyleSheet("color:#8fa8bd;")
        lay.addWidget(desc)
        lay.addSpacing(14)

        # 语言
        lay.addWidget(QLabel(i18n.t("prefs.lang")))
        self.lang_combo = QComboBox()
        self.lang_combo.blockSignals(True)
        for code in i18n.available_langs():
            self.lang_combo.addItem(i18n.LANG_NAMES[code], code)
        self.lang_combo.setCurrentIndex(self.lang_combo.findData(i18n.current_lang()))
        self.lang_combo.blockSignals(False)
        self.lang_combo.currentIndexChanged.connect(self._on_lang_changed)
        lay.addWidget(self.lang_combo)
        lang_hint = QLabel(i18n.t("prefs.lang_hint"))
        lang_hint.setStyleSheet("color:#8fa8bd; font-size:9pt;")
        lay.addWidget(lang_hint)
        lay.addSpacing(14)

        # 开机自启
        self.chk_autostart = QCheckBox("开机时自动启动本程序")
        self.chk_autostart.setChecked(autostart.is_enabled())
        self.chk_autostart.toggled.connect(self._toggle_autostart)
        lay.addWidget(self.chk_autostart)
        autostart_hint = QLabel("仅打包后的版本可写入自启；源码运行时勾选不生效。")
        autostart_hint.setStyleSheet("color:#8fa8bd; font-size:9pt;")
        lay.addWidget(autostart_hint)
        lay.addSpacing(14)

        # 手动代理
        lay.addWidget(QLabel("手动代理地址"))
        self.proxy_edit = QLineEdit()
        self.proxy_edit.setText(str(get_pref("manual_proxy", "") or ""))
        self.proxy_edit.setPlaceholderText("http://127.0.0.1:7890")
        self.proxy_edit.editingFinished.connect(self._save_proxy)
        lay.addWidget(self.proxy_edit)
        proxy_hint = QLabel("留空则跟随系统 / 环境代理；填写后对所有联网请求生效，支持 http、https。")
        proxy_hint.setStyleSheet("color:#8fa8bd; font-size:9pt;")
        lay.addWidget(proxy_hint)
        lay.addSpacing(14)

        # 默认输出目录
        lay.addWidget(QLabel("默认输出目录"))
        out_row = QHBoxLayout()
        self.outdir_edit = QLineEdit()
        self.outdir_edit.setReadOnly(True)
        self.outdir_edit.setText(saved_output_dir())
        out_row.addWidget(self.outdir_edit, 1)
        btn_outdir = QPushButton("浏览...")
        btn_outdir.setFixedWidth(90)
        btn_outdir.clicked.connect(self._choose_default_outdir)
        out_row.addWidget(btn_outdir)
        lay.addLayout(out_row)
        outdir_hint = QLabel("各页输出目录留空时都用这里的目录；在页面上手动选择后会自动记住。")
        outdir_hint.setStyleSheet("color:#8fa8bd; font-size:9pt;")
        lay.addWidget(outdir_hint)

        lay.addStretch()
        return page

    def _toggle_autostart(self, on):
        ok = autostart.set_enabled(on)
        if on and not ok:
            self.chk_autostart.setChecked(False)
            QMessageBox.information(
                self, "开机自启",
                "当前是源码运行状态，没有可自启的程序，请使用打包后的版本。")

    def _save_proxy(self):
        set_pref("manual_proxy", self.proxy_edit.text().strip())

    def _choose_default_outdir(self):
        d = QFileDialog.getExistingDirectory(self, "选择默认输出目录")
        if d:
            remember_output_dir(d)
            self.outdir_edit.setText(saved_output_dir())

    # ----------------------------------------------------------- 最近导出页 ----
    def _build_history_page(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setAlignment(Qt.AlignTop)

        title = QLabel(i18n.t("set.history"))
        title.setStyleSheet("font-size:16pt; font-weight:bold;")
        lay.addWidget(title)
        desc = QLabel("本机最近导出的作品，双击可打开所在目录；仅保存在这台设备上。")
        desc.setStyleSheet("color:#8fa8bd;")
        lay.addWidget(desc)
        lay.addSpacing(10)

        self.history_list = QListWidget()
        self.history_list.itemDoubleClicked.connect(self._history_open_dir)
        lay.addWidget(self.history_list, 1)

        row = QHBoxLayout()
        btn_open = QPushButton("打开目录")
        btn_open.setFixedWidth(100)
        btn_open.clicked.connect(self._history_open_dir)
        btn_copy = QPushButton("复制路径")
        btn_copy.setFixedWidth(100)
        btn_copy.clicked.connect(self._history_copy_path)
        btn_clear = QPushButton("清空记录")
        btn_clear.setFixedWidth(100)
        btn_clear.clicked.connect(self._history_clear)
        row.addWidget(btn_open)
        row.addWidget(btn_copy)
        row.addWidget(btn_clear)
        row.addStretch()
        lay.addLayout(row)

        self._refresh_history()
        return page

    def _history_selected_path(self):
        item = self.history_list.currentItem()
        if item is None:
            return ""
        return str(item.data(Qt.UserRole) or "")

    def _refresh_history(self):
        self.history_list.clear()
        rows = export_history.load()
        if not rows:
            self.history_list.addItem(QListWidgetItem("还没有导出记录。"))
            return
        for r in rows:
            stamp = str(r.get("created_at") or "")[:16].replace("T", " ")
            head = f"[{r.get('kind') or '文件'}] {r.get('title') or os.path.basename(r['path'])}"
            sub = f"{stamp}　{r['path']}" if stamp else r["path"]
            item = QListWidgetItem(f"{head}\n{sub}")
            item.setData(Qt.UserRole, r["path"])
            self.history_list.addItem(item)

    def _history_open_dir(self, *_):
        path = self._history_selected_path()
        if not path:
            return
        directory = os.path.dirname(path)
        if os.path.isdir(directory):
            QDesktopServices.openUrl(QUrl.fromLocalFile(directory))

    def _history_copy_path(self):
        path = self._history_selected_path()
        if not path:
            return
        QApplication.clipboard().setText(path)
        QMessageBox.information(self, "已复制", "文件路径已复制到剪贴板。")

    def _history_clear(self):
        if not export_history.load():
            return
        confirm = QMessageBox.question(
            self, "清空记录", "确定清空全部最近导出记录吗？（不会删除导出的文件）")
        if confirm == QMessageBox.Yes:
            export_history.clear()
            self._refresh_history()

    # ------------------------------------------------------------ 关于页 ----
    # ---------------------------------------------------------- 快捷键页 ----
    def _build_shortcuts_page(self):
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(10, 16, 10, 10)

        title = QLabel(i18n.t("set.shortcuts"))
        title.setStyleSheet("font-size:16pt; font-weight:bold;")
        outer.addWidget(title)
        desc = QLabel("点击右侧按钮后按下新的按键组合即可改绑，Esc 取消；鼠标手势无需按键，直接在预览区操作。")
        desc.setWordWrap(True)
        desc.setStyleSheet("color:#8fa8bd;")
        outer.addWidget(desc)

        top_row = QHBoxLayout()
        top_row.addStretch(1)
        self.btn_shortcuts_reset_all = QPushButton("全部恢复默认")
        self.btn_shortcuts_reset_all.setFixedWidth(120)
        self.btn_shortcuts_reset_all.clicked.connect(self._reset_all_shortcuts)
        top_row.addWidget(self.btn_shortcuts_reset_all)
        outer.addLayout(top_row)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        body = QWidget()
        grid = QGridLayout(body)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(8)
        grid.setColumnStretch(0, 1)
        self._shortcut_rows = {}
        row = 0
        current_group = None
        for entry in shortcuts.entries():
            if entry["group"] != current_group:
                current_group = entry["group"]
                head = QLabel(current_group)
                head.setStyleSheet("color:#66a3d2; font-weight:bold; font-size:10pt;")
                grid.addWidget(head, row, 0, 1, 3)
                row += 1
            act_lab = QLabel(entry["label"])
            act_lab.setStyleSheet("color:#c9d1d9; font-size:10pt;")
            capture = _ShortcutCapture(entry["id"], entry["current"])
            capture.captured.connect(
                lambda seq, aid=entry["id"], btn=capture: self._on_shortcut_captured(aid, seq, btn))
            reset_btn = QPushButton("重置")
            reset_btn.setFixedWidth(64)
            reset_btn.setEnabled(entry["overridden"])
            reset_btn.clicked.connect(
                lambda _, aid=entry["id"], c=capture, r=reset_btn: self._reset_shortcut(aid, c, r))
            grid.addWidget(act_lab, row, 0)
            grid.addWidget(capture, row, 1)
            grid.addWidget(reset_btn, row, 2)
            self._shortcut_rows[entry["id"]] = {"capture": capture, "reset": reset_btn}
            row += 1
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)
        return page

    def _on_shortcut_captured(self, action_id, seq, capture):
        dup = shortcuts.duplicate_of(seq, exclude_id=action_id)
        if dup:
            QMessageBox.warning(
                self, "快捷键冲突",
                f"该组合已被「{shortcuts.DEFAULTS[dup][2]}」占用，请换一个。")
            capture.set_sequence(shortcuts.sequence(action_id))
            return
        # 序列化别名（如 Del / Delete）与默认等价时，视为未覆盖，避免误标。
        if QKeySequence(seq) == QKeySequence(shortcuts.default_of(action_id)):
            shortcuts.clear_override(action_id)
        else:
            shortcuts.set_override(action_id, seq)
        capture.set_sequence(shortcuts.sequence(action_id))
        self._shortcut_rows[action_id]["reset"].setEnabled(not shortcuts.is_default(action_id))
        self._apply_shortcuts_to_shell()

    def _reset_shortcut(self, action_id, capture, reset_btn):
        shortcuts.clear_override(action_id)
        capture.set_sequence(shortcuts.sequence(action_id))
        reset_btn.setEnabled(False)
        self._apply_shortcuts_to_shell()

    def _reset_all_shortcuts(self):
        shortcuts.reset_all()
        for entry in shortcuts.entries():
            row = self._shortcut_rows[entry["id"]]
            row["capture"].set_sequence(entry["default"])
            row["reset"].setEnabled(False)
        self._apply_shortcuts_to_shell()

    def _apply_shortcuts_to_shell(self):
        shell = self.parent()
        if shell is not None and hasattr(shell, "reload_shortcuts"):
            shell.reload_shortcuts()

    def _build_about_page(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(10, 16, 10, 10)
        lay.setAlignment(Qt.AlignTop | Qt.AlignHCenter)

        size = 150
        self.about_avatar = QLabel()
        self.about_avatar.setFixedSize(size, size)
        self.about_avatar.setAlignment(Qt.AlignCenter)
        pm = avatar_pixmap(size)
        if pm is not None:
            self.about_avatar.setPixmap(pm)
        else:
            self.about_avatar.setText("（头像缺失）")
        self.about_avatar.setStyleSheet("border:2px solid #66a3d2; border-radius:75px;")
        lay.addWidget(self.about_avatar, 0, Qt.AlignHCenter)
        lay.addSpacing(12)

        url = "https://github.com/wj5666619/steam-profile-toolkit"
        name = QLabel(f'<a href="{url}">SteamCanvas</a>')
        name.setStyleSheet(
            "color:#66a3d2; font-size:15pt; font-weight:bold; "
            "a { color:#66a3d2; text-decoration:none; }")
        name.setOpenExternalLinks(True)
        name.setCursor(QCursor(Qt.PointingHandCursor))
        name.setToolTip("点击打开 GitHub 主页")
        lay.addWidget(name, 0, Qt.AlignHCenter)
        lay.addSpacing(10)

        from wj5666619.version import APP_VERSION
        info = QLabel(
            f"SteamCanvas · Steam 主页美化工具箱（当前 v{APP_VERSION}）。<br>"
            '意见和反馈可在 <a href="https://github.com/wj5666619/steam-profile-toolkit/issues">'
            "GitHub Issues</a> 提交。")
        info.setOpenExternalLinks(True)
        info.setAlignment(Qt.AlignCenter)
        info.setWordWrap(True)
        info.setMinimumWidth(460)   # 说明文字别碎成三四行
        info.setStyleSheet("color:#8fa8bd; font-size:10pt; line-height:150%;")
        lay.addWidget(info)
        lay.addStretch()
        return page

    # ----------------------------------------------------------- 账号页 ----
    def _build_account_page(self):
        page = QWidget()
        lay = QVBoxLayout(page)

        title = QLabel(i18n.t("set.account"))
        title.setProperty("title", True)
        lay.addWidget(title)
        desc = QLabel("登录 SteamCanvas 官网社区账号，同步你的头像到本工具。")
        desc.setStyleSheet("color:#8fa8bd; font-size:9pt;")
        lay.addWidget(desc)

        self.account_avatar = QLabel()
        self.account_avatar.setFixedSize(120, 120)
        self.account_avatar.setAlignment(Qt.AlignCenter)
        self.account_avatar.setProperty("role", "avatar")
        lay.addWidget(self.account_avatar, 0, Qt.AlignHCenter)

        self.account_name = QLabel("")
        self.account_name.setAlignment(Qt.AlignCenter)
        self.account_email = QLabel("")
        self.account_email.setAlignment(Qt.AlignCenter)
        self.account_email.setStyleSheet("color:#8fa8bd; font-size:9pt;")
        lay.addWidget(self.account_name)
        lay.addWidget(self.account_email)
        lay.addSpacing(8)

        # 未登录：邮箱 / 密码表单
        self.account_login_box = QWidget()
        form = QGridLayout(self.account_login_box)
        form.setContentsMargins(0, 0, 0, 0)
        self.edit_email = QLineEdit()
        self.edit_email.setPlaceholderText("邮箱")
        self.edit_password = QLineEdit()
        self.edit_password.setPlaceholderText("密码")
        self.edit_password.setEchoMode(QLineEdit.Password)
        self.edit_password.returnPressed.connect(self._community_login)
        form.addWidget(QLabel("邮箱"), 0, 0)
        form.addWidget(self.edit_email, 0, 1)
        form.addWidget(QLabel("密码"), 1, 0)
        form.addWidget(self.edit_password, 1, 1)
        self.account_err = QLabel("")
        self.account_err.setProperty("danger", True)
        self.account_err.setStyleSheet("font-size:9pt;")
        form.addWidget(self.account_err, 2, 1)
        btn_row = QHBoxLayout()
        self.btn_login = QPushButton("登录")
        self.btn_login.setFixedWidth(100)
        self.btn_login.setProperty("role", "primary")
        self.btn_login.clicked.connect(self._community_login)
        btn_row.addWidget(self.btn_login)
        btn_row.addStretch()
        form.addLayout(btn_row, 3, 1)
        lay.addWidget(self.account_login_box)

        # 已登录：退出按钮
        logout_row = QHBoxLayout()
        self.btn_logout = QPushButton("退出登录")
        self.btn_logout.setFixedWidth(100)
        self.btn_logout.clicked.connect(self._community_logout)
        logout_row.addWidget(self.btn_logout, 0, Qt.AlignCenter)
        lay.addLayout(logout_row)

        lay.addStretch()
        self._login_worker = None
        self._refresh_account_page()
        return page

    def _refresh_account_page(self):
        session = community_client.current_session()
        pm = avatar_pixmap(120)
        if pm is not None:
            self.account_avatar.setPixmap(pm)
            self.account_avatar.setText("")
        else:
            self.account_avatar.setPixmap(QPixmap())
            self.account_avatar.setText("（未登录）")
        if session:
            self.account_name.setText(session.get("nickname") or "社区用户")
            self.account_email.setText(session.get("email") or "")
            self.account_login_box.setVisible(False)
            self.btn_logout.setVisible(True)
            self.account_err.setText("")
        else:
            self.account_name.setText("")
            self.account_email.setText("")
            self.account_login_box.setVisible(True)
            self.btn_logout.setVisible(False)

    def _refresh_about_avatar(self):
        if not hasattr(self, "about_avatar"):
            return
        pm = avatar_pixmap(150)
        if pm is not None:
            self.about_avatar.setPixmap(pm)
            self.about_avatar.setText("")
        else:
            self.about_avatar.setPixmap(QPixmap())
            self.about_avatar.setText("（头像缺失）")

    def _community_login(self):
        email = self.edit_email.text().strip()
        password = self.edit_password.text()
        if not email or not password:
            self.account_err.setText("请填写邮箱和密码")
            return
        self.btn_login.setEnabled(False)
        self.account_err.setText("登录中…")
        self._login_worker = CommunityLoginWorker(email, password)
        self._login_worker.ok.connect(self._on_community_login_ok)
        self._login_worker.fail.connect(self._on_community_login_fail)
        self._login_worker.start()

    def _on_community_login_ok(self, _session):
        self.btn_login.setEnabled(True)
        self.account_err.setText("")
        self._refresh_account_page()
        self._refresh_about_avatar()
        shell = self.parent()
        if shell is not None and hasattr(shell, "refresh_avatar"):
            shell.refresh_avatar()

    def _on_community_login_fail(self, msg):
        self.btn_login.setEnabled(True)
        self.account_err.setText(msg)

    def _community_logout(self):
        community_client.logout()
        self._refresh_account_page()
        self._refresh_about_avatar()
        shell = self.parent()
        if shell is not None and hasattr(shell, "refresh_avatar"):
            shell.refresh_avatar()

    # -------------------------------------------------------- 检查更新页 ----
    def _build_update_page(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setAlignment(Qt.AlignTop)

        title = QLabel(i18n.t("set.update"))
        title.setStyleSheet("font-size:16pt; font-weight:bold;")
        lay.addWidget(title)

        self.version_label = QLabel(f"当前版本  v{APP_VERSION}")
        self.version_label.setStyleSheet(
            "font-size:12pt; font-weight:bold; color:#66a3d2;")
        lay.addWidget(self.version_label)
        lay.addSpacing(8)

        self.update_status = QLabel("点击「检查更新」获取最新版本信息")
        self.update_status.setStyleSheet("color:#8fa8bd;")
        lay.addWidget(self.update_status)

        lay.addWidget(QLabel("版本更新记录"))
        self.update_log = QTextEdit()
        self.update_log.setReadOnly(True)
        self.update_log.setPlaceholderText("检查更新后会在这里显示最新版本说明")
        lay.addWidget(self.update_log, 1)

        btn_row = QHBoxLayout()
        self.btn_check = QPushButton("检查更新")
        self.btn_check.setFixedWidth(110)
        from wj5666619.common.edition import AUTHOR
        if AUTHOR:
            self.btn_check.setEnabled(False)
            self.update_status.setText("作者版独立打包，不接收公开版更新。")
        self.btn_check.clicked.connect(self._check_update)
        btn_row.addWidget(self.btn_check, 0, Qt.AlignLeft)
        self.btn_download = QPushButton("立即更新")
        self.btn_download.setFixedWidth(110)
        self.btn_download.setVisible(False)
        self.btn_download.clicked.connect(self._start_auto_update)
        btn_row.addWidget(self.btn_download, 0, Qt.AlignLeft)
        self.btn_release = QPushButton("手动下载")
        self.btn_release.setFixedWidth(90)
        self.btn_release.setVisible(False)
        self.btn_release.clicked.connect(self._open_release_page)
        btn_row.addWidget(self.btn_release, 0, Qt.AlignLeft)
        btn_row.addStretch()
        lay.addLayout(btn_row)

        # 下载进度条 + 取消按钮：只在下载时出现
        self.update_dl_row = QHBoxLayout()
        self.update_progress = QProgressBar()
        self.update_progress.setValue(0)
        self.update_progress.setVisible(False)
        self.btn_cancel_dl = QPushButton("取消")
        self.btn_cancel_dl.setFixedWidth(70)
        self.btn_cancel_dl.setVisible(False)
        self.btn_cancel_dl.clicked.connect(self._cancel_auto_update)
        self.update_dl_row.addWidget(self.update_progress, 1)
        self.update_dl_row.addWidget(self.btn_cancel_dl, 0)
        lay.addLayout(self.update_dl_row)

        # 启动时是否静默联网检查更新：默认关闭，需用户显式打开。
        self.chk_auto_update = QCheckBox("启动时自动检查更新")
        self.chk_auto_update.setChecked(get_bool("auto_check_update", False))
        self.chk_auto_update.toggled.connect(
            lambda on: set_pref("auto_check_update", bool(on)))
        lay.addWidget(self.chk_auto_update)

        hint = QLabel("更新源地址可在 data/update.json 里修改，改完不用重装。\n"
                      "程序会自动尝试直连与国内加速线路，逐源回退；下载并校验通过后自动安装、重启。")
        hint.setStyleSheet("color:#8fa8bd; font-size:9pt;")
        lay.addWidget(hint)
        self._update_worker = None
        self._dl_worker = None
        self._dl_info = {}   # 本次下载对应的清单，_on_dl_ok 里判断装的是安装包还是裸 exe
        self._latest_info = None
        return page

    # 更新源配置在 data/update.json：没填就给出明确指引，不假装"已是最新"
    def _check_update(self):
        cfg = load_update_config()
        if not update_config_ready(cfg):
            self.update_status.setText("还没配置更新源：请在 data/update.json 里填 check_url")
            self.update_log.setPlainText(
                "第一次使用请先配置更新源：\n"
                "1. 在 Gitee 建一个公开仓库，把 version.json 传上去\n"
                "2. 打开 exe 同目录的 data/update.json\n"
                "3. 把 check_url 改成该文件的 raw 直链\n"
                "   (形如 https://gitee.com/用户名/仓库/raw/master/version.json)")
            return
        self.btn_check.setEnabled(False)
        self.update_status.setText("获取中.....")
        self._update_worker = UpdateCheckWorker(cfg["check_url"].strip())
        self._update_worker.ok.connect(self._on_update_info)
        self._update_worker.fail.connect(self._on_update_fail)
        self._update_worker.start()

    def _on_update_info(self, info):
        self.btn_check.setEnabled(True)
        self._latest_info = info
        remote = str(info.get("version", "")).strip()
        newer = version_newer(remote)
        if newer:
            self.update_status.setText(f"发现新版本  v{remote}（当前 v{APP_VERSION}）")
            has_url = bool(update_sources(info))
            self.btn_download.setVisible(has_url)   # 只有服务端给了直链才显示「立即更新」
            self.btn_release.setVisible(True)
        else:
            self.update_status.setText(f"当前是最新版本  v{APP_VERSION}")
            self.btn_download.setVisible(False)
            self.btn_release.setVisible(False)
        # 更新日志：优先用 changelog 数组，其次用 notes 文本
        changes = info.get("changelog")
        if isinstance(changes, list) and changes:
            lines = [f"v{remote}  ({info.get('date', '')})"] + \
                    [f"  • {str(x)}" for x in changes]
        else:
            lines = [f"v{remote}  ({info.get('date', '')})",
                     str(info.get("notes") or "（暂无更新说明）")]
        # 历史版本记录（如果服务端给了 history 数组就一并显示）
        hist = info.get("history")
        if isinstance(hist, list):
            for h in hist:
                if isinstance(h, dict):
                    lines.append("")
                    lines.append(f"v{h.get('version', '?')}  ({h.get('date', '')})")
                    for x in (h.get("changes") or []):
                        lines.append(f"  • {x}")
        self.update_log.setPlainText("\n".join(lines))

    def _on_update_fail(self, err):
        self.btn_check.setEnabled(True)
        self.update_status.setText(f"获取失败：{err}")
        self.update_log.setPlainText(
            "检查更新失败，不影响正常使用。\n"
            "可能原因：没联网、地址填错、仓库不是公开的、version.json 没传上去。")

    def _open_release_page(self):
        info = self._latest_info or {}
        url = str(info.get("release_page") or load_update_config().get("release_page") or "").strip()
        if url.startswith(("http://", "https://")):
            QDesktopServices.openUrl(QUrl(url))
        else:
            QMessageBox.information(self, "暂无下载地址",
                                    "服务端还没有提供发布页地址。")

    # ------------------------------------------------------------ 自动下载更新 ----
    def _start_auto_update(self):
        """下载新版 exe → 校验 → 启动独立更新器 → 退出主程序完成替换。"""
        info = self._latest_info or {}
        if not update_sources(info):
            QMessageBox.information(self, "无法自动更新",
                                    "服务端没有提供 exe 直链（download_url）。\n"
                                    "请用「手动下载」到发布页获取新版。")
            return
        # 下载前先确认，避免误触立刻替换
        if not self._confirm_start_update(info):
            return
        from wj5666619.ui.dialogs.update_source import choose_update
        label = choose_update(self, info)
        if not label:
            return
        url = source_url(info, label)
        fallback = next((u for l, u in update_sources(info) if l != label), "")

        self.btn_check.setEnabled(False)
        self.btn_download.setEnabled(False)
        self.btn_release.setEnabled(False)
        self.update_progress.setValue(0)
        self.update_progress.setVisible(True)
        self.btn_cancel_dl.setVisible(True)
        self.update_status.setText("准备下载...")
        self._dl_info = info
        self._dl_worker = UpdateDownloadWorker(
            url, info.get("md5") or "",
            ffmpeg_url=info.get("ffmpeg_url") or "",
            ffmpeg_md5=info.get("ffmpeg_md5") or "",
            expected_sha256=info.get("sha256") or "",
            fallback_url=fallback)
        self._dl_worker.progress.connect(self._on_dl_progress)
        self._dl_worker.ok.connect(self._on_dl_ok)
        self._dl_worker.fail.connect(self._on_dl_fail)
        self._dl_worker.start()

    def _confirm_start_update(self, info):
        """确认开始更新的弹窗，返回 True=开始 / False=取消。独立成方法方便测试。"""
        box = QMessageBox(self)
        box.setWindowTitle("确认更新")
        box.setIcon(QMessageBox.Question)
        box.setText(f"将下载新版并自动更新到 v{info.get('version', '?')}。\n"
                    "下载完成后程序会关闭，由更新器替换文件并重新打开。\n"
                    "当前未保存的操作会丢失，是否继续？")
        btn_ok = box.addButton("开始更新", QMessageBox.AcceptRole)
        box.addButton("取消", QMessageBox.RejectRole)
        box.setDefaultButton(btn_ok)
        box.exec()
        return box.clickedButton() is btn_ok

    def _on_dl_progress(self, pct, text):
        self.update_progress.setValue(pct)
        self.update_status.setText(text)

    def _on_dl_fail(self, err):
        self.update_progress.setVisible(False)
        self.btn_cancel_dl.setVisible(False)
        self.btn_check.setEnabled(True)
        self.btn_download.setEnabled(True)
        self.btn_release.setEnabled(True)
        self.update_status.setText("更新失败")
        self.update_log.setPlainText(
            f"下载失败：{err}\n\n当前版本未受任何影响，可稍后重试或用「手动下载」。")

    def _cancel_auto_update(self):
        w = self._dl_worker
        if w is not None:
            w.cancel()
            self.update_status.setText("正在取消...")

    def _on_dl_ok(self, result):
        """下载并校验通过 → 启动独立更新器 → 退出主程序。"""
        self.update_status.setText("正在安装更新...")
        new_exe = result.get("path", "")
        # 安装包走静默安装；只有裸 exe 才做「顶替旧 exe」那套
        if (self._dl_info or {}).get("kind") == "inno" or is_inno_setup(new_exe):
            bat = launch_installer(new_exe, app_root_dir())
        else:
            old_exe = runtime.exe_path() or sys.executable
            bat = launch_updater(old_exe, new_exe, result.get("extra_copies") or [])
        if not bat:
            self._on_dl_fail("无法启动更新器（临时目录不可写或权限不足）")
            return
        # 独立 bat 正在等本进程退出；这里关闭设置窗并退出整个应用，
        # 随后 bat 替换 exe 并重新拉起。若不退出，bat 会一直等到超时。
        QApplication.instance().quit()

    def closeEvent(self, event):
        """关窗口时若还在下载，先停后台线程再关，避免野线程。"""
        w = self._dl_worker
        if w is not None and w.isRunning():
            w.cancel()
            w.wait(2000)
        super().closeEvent(event)
