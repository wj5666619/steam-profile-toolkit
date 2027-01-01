"""主窗口壳：导航、拖放路由、关窗，以及 MainWindow 组装。

不负责：不实现各页面的具体逻辑。
调用方：入口"""

import os
import sys

from PySide6.QtCore import QSize
from PySide6.QtCore import QTimer
from PySide6.QtCore import QUrl
from PySide6.QtCore import Qt
from PySide6.QtGui import QCursor
from PySide6.QtGui import QDesktopServices
from PySide6.QtGui import QDragEnterEvent
from PySide6.QtGui import QDropEvent
from PySide6.QtGui import QFont
from PySide6.QtGui import QFontDatabase
from PySide6.QtGui import QIcon
from PySide6.QtGui import QKeySequence
from PySide6.QtGui import QShortcut
from PySide6.QtWidgets import QApplication
from PySide6.QtWidgets import QFrame
from PySide6.QtWidgets import QHBoxLayout
from PySide6.QtWidgets import QLabel
from PySide6.QtWidgets import QMessageBox
from PySide6.QtWidgets import QProgressDialog
from PySide6.QtWidgets import QPushButton
from PySide6.QtWidgets import QStackedWidget
from PySide6.QtWidgets import QVBoxLayout
from PySide6.QtWidgets import QWidget

from wj5666619.common import runtime
from wj5666619.common import i18n
from wj5666619.common import shortcuts
from wj5666619.common.formats import ALL_EXTS
from wj5666619.common.formats import GIF_INPUT_EXTS
from wj5666619.common.formats import QUINT_INPUT_EXTS
from wj5666619.common.json_store import load_text_templates
from wj5666619.common.preference import get_bool
from wj5666619.common.paths import app_root_dir
from wj5666619.common.paths import bundled_resource
from wj5666619.common.paths import resource_path
from wj5666619.ui.widgets.avatar import avatar_icon
from wj5666619.jobs.player import PreviewPlayer
from wj5666619.jobs.crop_player import CropPlayer
from wj5666619.jobs.update_jobs import UpdateCheckWorker
from wj5666619.jobs.update_jobs import UpdateDownloadWorker
from wj5666619.jobs.community_job import CommunityRefreshWorker
from wj5666619.services.community import client as community_client
from wj5666619.services.workshop.constants import UPLOAD_EXTS
from wj5666619.ui.dialogs.settings import SettingsDialog
from wj5666619.ui.widgets.command_palette import CommandPalette
from wj5666619.ui.dialogs.text_templates import TextTemplateDialog
from wj5666619.ui.paths import default_output_dir
from wj5666619.updater.manifest import load_update_config
from wj5666619.updater.manifest import update_config_ready
from wj5666619.updater.manifest import source_url
from wj5666619.updater.manifest import update_sources
from wj5666619.updater.script import is_inno_setup
from wj5666619.updater.script import launch_installer
from wj5666619.updater.script import launch_updater
from wj5666619.version import APP_TITLE
from wj5666619.version import APP_VERSION
from wj5666619.common.edition import AUTHOR
from wj5666619.version import version_newer

from PySide6.QtWidgets import QMainWindow
from wj5666619.ui.pages.crop_page import CropPageMixin
from wj5666619.ui.pages.quint_page import QuintPageMixin
from wj5666619.ui.pages.gif_page import GifPageMixin
from wj5666619.ui.pages.fetch_page import FetchPageMixin
from wj5666619.ui.pages.upload_page import UploadPageMixin
from wj5666619.ui.pages.cutout_page import CutoutPage
from wj5666619.ui.pages.community_page import CommunityPageMixin
from wj5666619.ui.pages.guide_page import GUIDE_SOURCE_EXTS, GuidePageMixin


class ShellMixin:
    """主窗口壳。

    不负责：
    """

    @staticmethod
    def _window_icon():
        """标题栏 / 任务栏图标：内置随 exe 的 ico/png 优先，外置 data/resource 兜底。

        裸 exe（自动更新下载物）同级没有外置 data 目录，若只找外置资源，标题栏与
        任务栏会退回系统默认空白图标；这里先读打进 exe 的内置图标，保证任何形态都有 logo。
        """
        for rel in ("data/resource/app.ico", "data/resource/app.png"):
            p = bundled_resource(rel)
            if p and os.path.isfile(p):
                icon = QIcon(p)
                if not icon.isNull():
                    return icon
        for rel in ("data/resource/app.png", "data/resource/app.ico"):
            p = resource_path(rel)
            if os.path.isfile(p):
                icon = QIcon(p)
                if not icon.isNull():
                    return icon
        return QIcon()

    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE + ("  ·  作者版" if AUTHOR else "") + " [*]")
        self.setWindowIcon(self._window_icon())
        self.resize(1220, 830)
        self.setMinimumSize(900, 620)
        self.setAcceptDrops(True)

        self.src = None
        self.src_path = ""
        self.is_video = False
        self.duration = 0.0
        self.worker = None
        self.stickers = []           # 背景切割的自定义贴图图层 list[StickerLayer]
        # 上传指南：原图 + 形状层做好的唱片圆片 + 右侧选中的成品 GIF
        self.guide_source = None
        self.guide_source_path = ""
        self.guide_disc = None
        self.guide_gif_path = ""
        # 模板背景：默认黑色不透明；透明底开启时渲染用 (0,0,0,0)
        self.guide_bg_rgb = (0, 0, 0)
        self.guide_bg_transparent = False
        self.guide_upload_alpha = False     # 上传时强制把 GIF 末字节写成 0x21
        self._text_template_dialog = None   # 预设模板窗口（非模态，复用同一个实例）
        self.settings_dialog = None         # 设置窗口（主题 / 关于 / 检查更新）
        # CD播放模板：右侧唱片贴图（None = 默认用专辑封面图）
        self.guide_cd_label = None
        self.guide_cd_label_path = ""
        # 取景参数：ox/oy∈[-1,1] 平移取景框，zoom∈[1,4] 等比放大画面
        self.guide_ox = 0.0
        self.guide_oy = 0.0
        self.guide_zoom = 1.0
        self.guide_view_dirty = False    # 取景变化尚未落到高清圆片上
        # CD播放：封面与唱片各自独立的取景参数 + 当前编辑对象（"cover"/"disc"）
        self.guide_cover_view = [0.0, 0.0, 1.0]
        self.guide_disc_view = [0.0, 0.0, 1.0]
        self.guide_edit_target = "disc"
        # 预览帧后台生成：token 递增丢弃过期结果，workers 保活防止线程被回收
        self._guide_request_token = 0
        self._guide_workers = []
        self._guide_fast_timer = QTimer(self)
        self._guide_fast_timer.setSingleShot(True)
        self._guide_fast_timer.timeout.connect(self._preview_guide_fast_now)
        # 周期性把作图坊未保存改动同步到窗口标题的 * 标记（Qt [*] 占位）。
        self._dirty_sync_timer = QTimer(self)
        self._dirty_sync_timer.setInterval(2000)
        self._dirty_sync_timer.timeout.connect(self._sync_modified_title)
        self._dirty_sync_timer.start()

        self._build_ui()
        self.preview.stickersChanged.connect(self._on_stickers_changed)
        self.preview.selectedChanged.connect(self._on_preview_selected)
        self.crop_player = CropPlayer(self.preview, self.log)
        self.quint_player = PreviewPlayer(self.quint_preview, loop=False)
        self.quint_player.posChanged.connect(self.timeline.set_playhead)
        self.quint_player.stopped.connect(self._on_seg_play_stopped)
        # 轨道交互信号
        self.timeline.inChanged.connect(self._on_in_changed)
        self.timeline.outChanged.connect(self._on_out_changed)
        self.timeline.seekRequested.connect(self.seek_preview)
        self.thumb_worker = None
        self.seek_worker = None
        self.upload_worker = None
        self.guide_upload_worker = None   # 上传指南的浏览器流程线程
        self.guide_last_url = ""          # 发布成功后的指南链接
        self.fetch_worker = None
        self.upload_kind = "workshop"   # 上传模式：art=艺术作品 / workshop=创意工坊
        self._busy = False   # 导入中置位，防止重复导入叠加 ffmpeg 线程
        self._update_worker = None      # 启动自动检查的后台线程（保活，防 GC）
        self._update_reminded = False   # 本次运行只提醒一次，不反复弹窗打扰
        self.log("就绪。顶部按钮可切换各个模块，动态素材预览窗会循环播放。")
        # 启动后延迟 1.5 秒静默检查一次版本：没配置 / 网络失败都无声跳过，
        # 只有确实发现新版本才弹窗提醒。
        if not AUTHOR:
            QTimer.singleShot(1500, self._startup_check_update)
        # 已登录社区账号时，延迟静默拉一次最新昵称/头像，失败无声跳过。
        QTimer.singleShot(2000, self._startup_refresh_avatar)
        self._avatar_worker = None

    # ------------------------------------------------------ 社区账号头像 ----
    def _startup_refresh_avatar(self):
        if not community_client.current_session():
            return
        self._avatar_worker = CommunityRefreshWorker()
        self._avatar_worker.done.connect(self.refresh_avatar)
        self._avatar_worker.start()

    # -------------------------------------------------------- 启动更新检查 ----
    def _startup_check_update(self):
        if self._update_reminded:
            return
        # 默认不在启动时联网检查更新；需在设置里显式打开开关。
        if not get_bool("auto_check_update", False):
            return
        cfg = load_update_config()
        if not update_config_ready(cfg):
            return   # 用户还没填更新源地址，静默跳过
        self._update_worker = UpdateCheckWorker(cfg["check_url"].strip())
        self._update_worker.ok.connect(self._on_startup_update_info)
        self._update_worker.start()   # 失败无信号槽：无声即可

    def _on_startup_update_info(self, info):
        if self._update_reminded:
            return
        remote = str(info.get("version", "")).strip()
        if not version_newer(remote):
            return   # 已是最新，不打扰
        self._update_reminded = True

        changes = info.get("changelog")
        detail = ""
        if isinstance(changes, list) and changes:
            detail = "\n".join("  • " + str(x) for x in changes[:8])
        elif info.get("notes"):
            detail = str(info["notes"])

        if self._confirm_update(remote, detail):
            if update_sources(info):
                self._run_auto_update(info)
            else:
                # 没给直链就退回发布页，让用户手动下
                page = str(info.get("release_page") or load_update_config().get("release_page") or "").strip()
                if page.startswith(("http://", "https://")):
                    QDesktopServices.openUrl(QUrl(page))
                else:
                    QMessageBox.information(self, "暂无下载地址", "服务端还没有提供发布页地址。")
        else:
            QMessageBox.information(self, "已取消更新",
                                    "已取消更新。\n之后可随时到 设置 → 检查更新 进行更新。")

    # ------------------------------------------------ 启动提醒的自动下载 ----
    def _run_auto_update(self, info):
        """启动提醒里点「立即更新」：选源后用带进度的对话框下载并替换。"""
        from wj5666619.ui.dialogs.update_source import choose_update
        label = choose_update(self, info)
        if not label:
            QMessageBox.information(self, "已取消更新",
                                    "已取消更新。\n之后可随时到 设置 → 检查更新 进行更新。")
            return
        url = source_url(info, label)
        fallback = next((u for l, u in update_sources(info) if l != label), "")
        dlg = QProgressDialog("准备下载...", "取消", 0, 100, self)
        dlg.setWindowTitle("正在更新")
        dlg.setMinimumDuration(0)
        dlg.setAutoClose(False)
        dlg.setAutoReset(False)
        dlg.setValue(0)
        self._startup_dl = UpdateDownloadWorker(
            url, info.get("md5") or "",
            ffmpeg_url=info.get("ffmpeg_url") or "",
            ffmpeg_md5=info.get("ffmpeg_md5") or "",
            expected_sha256=info.get("sha256") or "",
            fallback_url=fallback)
        self._startup_dlg = dlg

        def on_progress(pct, text):
            dlg.setValue(pct)
            dlg.setLabelText(text)

        def on_fail(err):
            dlg.close()
            QMessageBox.warning(self, "更新失败",
                                f"下载新版失败：{err}\n\n当前版本未受影响，可稍后在设置里重试。")

        def on_ok(result):
            dlg.setLabelText("正在安装更新...")
            path = result.get("path", "")
            # 下载物是安装包时必须静默跑安装程序：改名顶替 exe 只会得到一个
            # 需要用户点向导的安装包，顶替失败则窗口直接消失（1.0 的故障）。
            if info.get("kind") == "inno" or is_inno_setup(path):
                bat = launch_installer(path, app_root_dir())
            else:
                bat = launch_updater(runtime.exe_path() or sys.executable, path,
                                     result.get("extra_copies") or [])
            if not bat:
                dlg.close()
                QMessageBox.warning(self, "更新失败", "无法启动更新器，请检查临时目录权限。")
                return
            dlg.close()
            QApplication.instance().quit()

        self._startup_dl.progress.connect(on_progress)
        self._startup_dl.fail.connect(on_fail)
        self._startup_dl.ok.connect(on_ok)
        dlg.canceled.connect(self._startup_dl.cancel)
        self._startup_dl.start()

    def _confirm_update(self, remote, detail):
        """弹更新确认框，返回 True=立即更新 / False=取消。独立成方法方便测试替换。"""
        box = QMessageBox(self)
        box.setWindowTitle("发现新版本")
        box.setIcon(QMessageBox.Information)
        box.setText(f"发现新版本  v{remote}（当前 v{APP_VERSION}）\n是否现在更新？")
        if detail:
            box.setInformativeText(detail)
        btn_update = box.addButton("立即更新", QMessageBox.AcceptRole)
        box.addButton("取消", QMessageBox.RejectRole)
        box.setDefaultButton(btn_update)
        box.exec()
        return box.clickedButton() is btn_update

    # ------------------------------------------------------------ UI ----------
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(14, 10, 14, 12)
        root.setSpacing(10)

        # 顶部品牌区：品牌与设置入口独立，避免七个模块挤在同一行。
        header = QHBoxLayout()
        header.setContentsMargins(2, 0, 2, 0)
        header.setSpacing(12)
        title_box = QVBoxLayout()
        title = QLabel(
            '<a href="/" style="text-decoration:none">'
            '<span style="color:#ffffff">Steam</span><span style="color:#79d6ff">Canvas</span></a>'
        )
        title.setObjectName("websiteBrand")
        title.setAccessibleName("SteamCanvas 网站首页")
        title.setToolTip("打开 SteamCanvas 网站首页")
        title.setTextInteractionFlags(Qt.LinksAccessibleByMouse | Qt.LinksAccessibleByKeyboard)
        title.linkActivated.connect(self.open_website)
        title_font = QFont()
        title_font.setPointSize(17)
        title_font.setBold(True)
        fonts_dir = resource_path(os.path.join("data", "resource", "fonts"))
        if os.path.isdir(fonts_dir):
            for _fn in sorted(os.listdir(fonts_dir)):
                if _fn.lower().endswith((".ttf", ".otf", ".ttc")):
                    _fid = QFontDatabase.addApplicationFont(os.path.join(fonts_dir, _fn))
                    _fams = QFontDatabase.applicationFontFamilies(_fid)
                    if _fams:
                        title_font.setFamily(_fams[0])
                    break
        title.setFont(title_font)
        title.setStyleSheet("font-size:22pt; font-weight:bold;")
        title_box.addWidget(title, 0, Qt.AlignLeft | Qt.AlignVCenter)
        header.addLayout(title_box, 1)

        self.btn_settings = QPushButton()
        self.btn_settings.setFixedSize(40, 40)
        self.btn_settings.setProperty("role", "avatar")
        self.btn_settings.setToolTip("设置（主题 / 关于 / 检查更新）")
        self.btn_settings.setCursor(QCursor(Qt.PointingHandCursor))
        _avatar = self._avatar_icon(38)
        if _avatar is not None:
            self.btn_settings.setIcon(_avatar)
            self.btn_settings.setIconSize(QSize(38, 38))
        else:
            self.btn_settings.setText("⚙")
            self.btn_settings.setStyleSheet("QPushButton { font-size:16pt; }")
        self.btn_settings.clicked.connect(self.open_settings)
        header.addWidget(self.btn_settings, 0, Qt.AlignRight)
        root.addLayout(header)

        # 第二行导航按「创作 / 素材 / 发布」分组；所有原有入口与快捷键保持不变。
        self.btn_studio_tab = QPushButton(i18n.t("tab.studio"))
        self.btn_crop_tab = QPushButton(i18n.t("tab.crop"))
        self.btn_gif_tab = QPushButton(i18n.t("tab.gif"))
        self.btn_quint_tab = QPushButton(i18n.t("tab.quint"))
        self.btn_fetch_tab = QPushButton(i18n.t("tab.fetch"))
        self.btn_upload_tab = QPushButton(i18n.t("tab.upload"))
        self.btn_community_tab = QPushButton(i18n.t("tab.community"))
        self._nav_tab_keys = {
            self.btn_studio_tab: "tab.studio",
            self.btn_crop_tab: "tab.crop",
            self.btn_gif_tab: "tab.gif",
            self.btn_quint_tab: "tab.quint",
            self.btn_fetch_tab: "tab.fetch",
            self.btn_upload_tab: "tab.upload",
            self.btn_community_tab: "tab.community",
        }
        nav_buttons = (
            self.btn_studio_tab, self.btn_crop_tab, self.btn_gif_tab,
            self.btn_quint_tab, self.btn_fetch_tab, self.btn_upload_tab,
            self.btn_community_tab,
        )
        for button in nav_buttons:
            button.setCheckable(True)
            button.setProperty("role", "tab")
            button.setCursor(QCursor(Qt.PointingHandCursor))

        self.btn_crop_tab.setChecked(True)
        self.btn_studio_tab.clicked.connect(self.open_studio)
        self.btn_crop_tab.clicked.connect(lambda: self.switch_mode(0))
        self.btn_gif_tab.clicked.connect(lambda: self.switch_mode(1))
        self.btn_quint_tab.clicked.connect(lambda: self.switch_mode(2))
        self.btn_fetch_tab.clicked.connect(lambda: self.switch_mode(3))
        self.btn_upload_tab.clicked.connect(lambda: self.switch_mode(4))
        self.btn_community_tab.clicked.connect(
            lambda: self.switch_mode(self.stack.indexOf(self.community_page)))

        self._nav_group_labels = []

        def _nav_group(caption_key, buttons):
            group = QWidget()
            group_layout = QVBoxLayout(group)
            group_layout.setContentsMargins(2, 0, 2, 0)
            group_layout.setSpacing(2)
            caption = QLabel(i18n.t(caption_key))
            caption.setProperty("role", "navcaption")
            self._nav_group_labels.append((caption, caption_key))
            group_layout.addWidget(caption)
            button_row = QHBoxLayout()
            button_row.setContentsMargins(0, 0, 0, 0)
            button_row.setSpacing(4)
            for button in buttons:
                button_row.addWidget(button)
            group_layout.addLayout(button_row)
            return group

        def _tab_sep():
            separator = QFrame()
            separator.setFrameShape(QFrame.VLine)
            separator.setProperty("role", "tabsep")
            separator.setFixedWidth(1)
            separator.setFixedHeight(34)
            return separator

        nav_shell = QFrame()
        nav_shell.setProperty("role", "navshell")
        nav_layout = QHBoxLayout(nav_shell)
        nav_layout.setContentsMargins(10, 7, 10, 7)
        nav_layout.setSpacing(10)
        nav_layout.addWidget(_nav_group(
            "nav.group.create",
            (self.btn_studio_tab, self.btn_crop_tab, self.btn_gif_tab, self.btn_quint_tab)))
        nav_layout.addWidget(_tab_sep())
        nav_layout.addWidget(_nav_group("nav.group.assets", (self.btn_fetch_tab,)))
        nav_layout.addWidget(_tab_sep())
        nav_layout.addWidget(_nav_group(
            "nav.group.publish", (self.btn_upload_tab, self.btn_community_tab)))
        nav_layout.addStretch(1)
        root.addWidget(nav_shell)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_crop_page())     # 0
        self.stack.addWidget(self._build_gif_page())      # 1
        self.stack.addWidget(self._build_quint_page())    # 2
        self.stack.addWidget(self._build_fetch_page())    # 3
        self.stack.addWidget(self._build_upload_page())   # 4
        self.studio_page = self._build_studio_page()
        self.cutout_page = CutoutPage(self.open_studio)
        self.studio_stack.addWidget(self.cutout_page)
        self.stack.addWidget(self.studio_page)
        self.community_page = self._build_community_page()
        self.stack.addWidget(self.community_page)
        root.addWidget(self.stack, 1)

        # Ctrl+1…7 模块切换、Esc 取消作业、Ctrl+K 命令面板；快捷键走 common.shortcuts 映射表，可在设置里改绑。
        self._palette = None
        self._bind_shortcuts()

        # 所有输出目录统一默认到「桌面/艺术作品」，启动时自动建好该文件夹。
        default_out = default_output_dir()
        for edit in (self.out_dir, self.gif_out, self.quint_out, self.fetch_out):
            edit.setText(default_out)

    def _avatar_icon(self, side=38):
        """右上角头像：复用公共正圆头像加载，资源缺失返回 None 由调用方兜底齿轮。"""
        return avatar_icon(side)

    def refresh_avatar(self):
        """账号头像变化后重刷右上角按钮（登录 / 退出 / 换头像后调用）。"""
        _avatar = self._avatar_icon(38)
        if _avatar is not None:
            self.btn_settings.setIcon(_avatar)
            self.btn_settings.setIconSize(QSize(38, 38))
            self.btn_settings.setText("")
        else:
            self.btn_settings.setIcon(QIcon())
            self.btn_settings.setText("⚙")
            self.btn_settings.setStyleSheet("QPushButton { font-size:16pt; }")

    def refresh_nav_lang(self):
        """切换语言后重刷顶部导航按钮与分组标题；设置对话框切换时回调。"""
        for btn, key in self._nav_tab_keys.items():
            btn.setText(i18n.t(key))
        for caption, key in getattr(self, "_nav_group_labels", []):
            caption.setText(i18n.t(key))

    def open_settings(self):
        if self.settings_dialog is None:
            self.settings_dialog = SettingsDialog(self)
        self.settings_dialog.show()
        self.settings_dialog.raise_()
        self.settings_dialog.activateWindow()

    def _bind_shortcuts(self):
        """按快捷键映射表重建全局快捷键；设置里改绑后调用本方法即时生效。"""
        for old in getattr(self, "_tab_shortcuts", []):
            old.deleteLater()
        for attr in ("_esc_shortcut", "_palette_shortcut"):
            old = getattr(self, attr, None)
            if old is not None:
                old.deleteLater()
        self._tab_shortcuts = []

        tab_buttons = (
            self.btn_crop_tab, self.btn_gif_tab, self.btn_quint_tab, self.btn_fetch_tab,
            self.btn_upload_tab, self.btn_studio_tab, self.btn_community_tab,
        )
        for idx, btn in enumerate(tab_buttons, start=1):
            seq = QKeySequence(shortcuts.sequence(f"nav_tab_{idx}"))
            sc = QShortcut(seq, self)
            sc.setContext(Qt.ApplicationShortcut)
            sc.activated.connect(btn.click)
            self._tab_shortcuts.append(sc)

        esc = QShortcut(QKeySequence(shortcuts.sequence("cancel_job")), self)
        esc.setContext(Qt.ApplicationShortcut)
        esc.activated.connect(self._cancel_current)
        self._esc_shortcut = esc

        palette_sc = QShortcut(QKeySequence(shortcuts.sequence("command_palette")), self)
        palette_sc.setContext(Qt.ApplicationShortcut)
        palette_sc.activated.connect(self._open_command_palette)
        self._palette_shortcut = palette_sc

    def reload_shortcuts(self):
        """改绑后即时重建全局快捷键，并刷新已存在的编辑器 / 抠图页快捷键。"""
        self._bind_shortcuts()
        for editor in self._all_editors():
            if hasattr(editor, "apply_shortcuts"):
                editor.apply_shortcuts()
        cut = getattr(self, "cutout_page", None)
        if cut is not None and hasattr(cut, "apply_shortcuts"):
            cut.apply_shortcuts()

    def _open_command_palette(self):
        """懒构建命令面板；命令表复用既有跳转方法，不在面板内重复业务逻辑。"""
        if self._palette is None:
            community_idx = self.stack.indexOf(self.community_page)
            commands = [
                ("作图坊", self.open_studio, "工具选择 / 模板创作入口"),
                ("背景切割", lambda: self.switch_mode(0), "背景四切片"),
                ("GIF 压缩 / 转换", lambda: self.switch_mode(1), "动图压缩与格式转换"),
                ("五等分展柜", lambda: self.switch_mode(2), "五路并排艺术展柜"),
                ("获取 Steam 背景", lambda: self.switch_mode(3), "批量抓取背景"),
                ("上传管理", lambda: self.switch_mode(4), "作品 / 工坊 / 指南上传"),
                ("社区主页", lambda: self.switch_mode(community_idx), "浏览作品与模板"),
                ("设置", self.open_settings, "主题 / 关于 / 检查更新"),
                ("昵称字体", self.open_fancy_fonts, "装饰字体一键复制"),
                ("文案模板", lambda: self._show_tool(self.profile_template_tool),
                 "简介模板与信息框边框"),
            ]
            self._palette = CommandPalette(commands, self)
        self._palette.open_palette()

    def open_website(self, path):
        """Only open the browser on explicit clicks. Both editions share the site address."""
        try:
            with open(resource_path("data/resource/website.txt"), encoding="utf-8-sig") as config:
                url = QUrl(config.read().strip())
        except OSError:
            url = QUrl()
        if not url.isValid() or url.scheme() not in ("http", "https") or not url.host():
            QMessageBox.warning(self, "无法打开网站", "请检查 data/resource/website.txt 中的网站地址。")
            return
        if path.startswith("#"):
            url.setFragment(path[1:])
        else:
            url.setPath(path)
        if not QDesktopServices.openUrl(url):
            QMessageBox.warning(self, "无法打开网站", "请在浏览器中访问 " + url.toString())

    def open_fancy_fonts(self):
        """切到作图坊内置的昵称字体生成器。"""
        self.open_studio()
        self._show_tool(self.fonts_tool)

    def open_text_templates(self):
        """打开预设模板管理窗口（非模态，可反复打开）。"""
        if getattr(self, "_text_template_dialog", None) is None:
            self._text_template_dialog = TextTemplateDialog(self)
        else:
            self._text_template_dialog.items = load_text_templates()
            self._text_template_dialog._render_cards()
        # 宽度默认对齐「描述你的指南」输入框，用户之后可自行拉宽/拉窄
        desc_w = self.guide_desc.width()
        if desc_w >= 360:
            self._text_template_dialog.resize(desc_w, self._text_template_dialog.height())
        self._text_template_dialog.show()
        self._text_template_dialog.raise_()
        self._text_template_dialog.activateWindow()

    @staticmethod
    def _pct(v):
        """百分比显示：0 不带符号，正负带 +/−。"""
        n = int(round(v * 100))
        return "0%" if n == 0 else f"{n:+d}%"

    # ------------------------------------------------------------ 切换 --------
    def open_studio(self):
        self.studio_stack.setCurrentWidget(self.studio_menu)
        self.switch_mode(self.stack.indexOf(self.studio_page))

    def _cancel_current(self):
        """Esc 转发：调用当前活动页存在的取消方法。只在装配层调度，不直接访问页内控件。"""
        page = self.stack.currentWidget()
        for name in ("cancel_worker", "cancel_anim_tool", "cancel_fetch", "cancel_upload",
                     "cancel_guide_upload", "cancel_capture"):
            fn = getattr(page, name, None)
            if callable(fn):
                fn()
                return

    def switch_mode(self, index):
        self.stack.setCurrentIndex(index)
        self.btn_crop_tab.setChecked(index == 0)
        self.btn_gif_tab.setChecked(index == 1)
        self.btn_quint_tab.setChecked(index == 2)
        self.btn_fetch_tab.setChecked(index == 3)
        self.btn_upload_tab.setChecked(index == 4)
        self.btn_community_tab.setChecked(
            self.stack.currentWidget() is getattr(self, "community_page", None))
        # 每次点顶部「上传」都回到类型选择页，让用户重新选艺术作品/创意工坊/指南
        if index == 4 and hasattr(self, "upload_substack"):
            self.upload_substack.setCurrentIndex(0)
        in_studio = self.stack.currentWidget() is self.studio_page
        self.btn_studio_tab.setChecked(in_studio)
        if self.stack.currentWidget() is getattr(self, "community_page", None):
            self._community_ensure_loaded()
        self._sync_studio_preview()

    def _all_editors(self):
        """遍历全部模板工程编辑器；兼容仅挂 editors dict 的测试桩。"""
        fn = getattr(self, "all_editors", None)
        if callable(fn):
            return fn()
        return list(getattr(self, "editors", {}).values())

    def _sync_modified_title(self):
        """任一作图坊编辑器有未保存改动时，窗口标题显示 * 标记。"""
        editors = self._all_editors()
        self.setWindowModified(any(getattr(e, "dirty", False) for e in editors))

    def closeEvent(self, event):
        manager = getattr(self, "workshop_manager_job", None)
        if manager is not None and manager.isRunning():
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.information(self, "Steam 作品管理", "请先在浏览器结束作品管理，再退出 SteamCanvas。")
            event.ignore()
            return
        editors = self._all_editors()
        if any(editor.dirty or editor.job for editor in editors):
            from PySide6.QtWidgets import QMessageBox
            if QMessageBox.question(self, "退出 SteamCanvas", "作图坊有未保存的编辑或运行中的任务，确认退出？") != QMessageBox.Yes:
                event.ignore()
                return
        for editor in editors:
            if editor.job:
                editor.stop()
                editor.job.wait()
            elif getattr(editor, "dirty", False):
                editor.save_draft()
        # 退出前停掉所有预览/抽帧线程，避免后台 ffmpeg 残留
        try:
            if self.cutout_page.job is not None:
                self.cutout_page.job.wait()
            self.crop_player.stop()
            self.quint_player.stop()
            self.guide_preview.pause()
            self._guide_fast_timer.stop()
            self.guide_speed_debounce.stop()
            self.guide_hd_debounce.stop()
            self._guide_request_token += 1
            for worker in self._guide_workers[:]:
                worker.wait()
            for key in ("thumb_worker", "seek_worker"):
                w = getattr(self, key, None)
                if w is not None and w.isRunning():
                    w.stop()
                    w.wait(400)
            up = getattr(self, "upload_worker", None)   # 上传中关窗口先取消并等浏览器退出
            if up is not None and up.isRunning():
                up.cancel()
                up.wait(2000)
            gu = getattr(self, "guide_upload_worker", None)  # 指南上传同理
            if gu is not None and gu.isRunning():
                gu.cancel()
                gu.wait(2000)
            fw = getattr(self, "fetch_worker", None)    # 下载中关窗口先取消
            if fw is not None and fw.isRunning():
                fw.cancel()
                fw.wait(1500)
        except Exception:
            pass
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.worker.wait()
        super().closeEvent(event)

    def log(self, msg):
        self.log_box.append(str(msg))

    # ------------------------------------------------------------ 拖放 --------
    def dragEnterEvent(self, event: QDragEnterEvent):
        paths = [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]
        idx = self.stack.currentIndex()
        exts = (GUIDE_SOURCE_EXTS if self._in_guide_creator() or self.cutout_page.isVisible() else
                () if self.stack.currentWidget() is self.studio_page else
                UPLOAD_EXTS if idx == 4 and self.upload_substack.currentIndex() == 1 else
                (".gif",) if idx == 4 and self.upload_substack.currentIndex() == 2 else
                GIF_INPUT_EXTS if idx == 1 else
                QUINT_INPUT_EXTS if idx == 2 else ALL_EXTS)
        if any(p.lower().endswith(exts) for p in paths):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        paths = [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]
        idx = self.stack.currentIndex()
        if idx == 1:
            media = [p for p in paths if p.lower().endswith(GIF_INPUT_EXTS)]
            if media:
                self.load_gif_sources(media)
                event.acceptProposedAction()
            else:
                event.ignore()
        elif idx == 2:
            media = [p for p in paths if p.lower().endswith(QUINT_INPUT_EXTS)]
            if media:
                self.load_quint_source(media[0])
                event.acceptProposedAction()
            else:
                event.ignore()
        elif idx == 3:
            # 获取背景页：这里只收链接文本，拖入文件无意义
            event.ignore()
        elif self.stack.currentWidget() is self.studio_page:
            pics = [p for p in paths if p.lower().endswith(GUIDE_SOURCE_EXTS)]
            if self.cutout_page.isVisible() and pics and self.cutout_page.add_images(pics):
                event.acceptProposedAction()
            elif self._in_guide_creator() and pics and self.load_guide_source(pics[0]):
                event.acceptProposedAction()
            else:
                event.ignore()
        elif idx == 4:
            subpage = self.upload_substack.currentIndex()
            if subpage == 2:
                gifs = [p for p in paths if p.lower().endswith(".gif")]
                added = bool(gifs and self.load_guide_upload_gif(gifs[0]))
            else:
                added = subpage == 1 and self.add_upload_files(paths)
            if added:
                event.acceptProposedAction()
            else:
                event.ignore()
        else:
            media = [p for p in paths if p.lower().endswith(ALL_EXTS)]
            if media:
                self.load_image(media[0])
                event.acceptProposedAction()
            else:
                event.ignore()

    def cancel_worker(self):
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            idx = self.stack.currentIndex()
            if idx == 2:
                self.quint_progress_label.setText("正在取消...")
            elif idx == 1:
                self.gif_progress_label.setText("正在取消...")
            else:
                self.progress_label.setText("正在取消...")
        rec = getattr(self, "region_recorder", None)
        if rec is not None and rec.isRunning():
            rec.cancel()


class MainWindow(ShellMixin, CropPageMixin, QuintPageMixin, GifPageMixin, FetchPageMixin, UploadPageMixin, CommunityPageMixin, GuidePageMixin, QMainWindow):
    """主窗口：方法按页面拆分到 ui/pages/*_page.py 的 mixin 中，
    本类只把它们组合成一个可实例化的窗口。

    不负责：各页面的具体逻辑（见对应 mixin）。
    调用方：app.main
    """
