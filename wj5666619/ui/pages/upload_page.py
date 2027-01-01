"""wj5666619/ui/pages/upload_page.py"""

import os

from PySide6.QtCore import Qt, QDateTime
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
from PySide6.QtWidgets import QProgressBar
from PySide6.QtWidgets import QPushButton
from PySide6.QtWidgets import QStackedWidget
from PySide6.QtWidgets import QSplitter
from PySide6.QtWidgets import QSplitter
from PySide6.QtWidgets import QTextEdit
from PySide6.QtWidgets import QVBoxLayout
from PySide6.QtWidgets import QWidget

from wj5666619.ui.widgets.choice_menu import ChoiceMenu
from wj5666619.ui.widgets.checkbox import OutlinedCheckBox
from wj5666619.media.geometry import QUINT_MAX_BYTES
from wj5666619.services.workshop.constants import UPLOAD_EXTS
from wj5666619.services.workshop.uploaders import UploadWorker
from wj5666619.jobs.workshop_manager import WorkshopManagerJob
from wj5666619.jobs.profile_capture import ProfileCaptureJob
from wj5666619.jobs.profile_preset_job import ProfilePresetJob
from wj5666619.jobs.profile_preset_restore import ProfilePresetRestoreJob
from wj5666619.services.workshop import profile_preset
from wj5666619.media.ffmpeg.profile_recording import Recording
from wj5666619.ui.paths import (saved_output_dir,
                                 remember_output_dir, resolve_output_dir)


class UploadPageMixin:
    """上传文件列表页。

    不负责：不实现指南动画与 selenium 流程
    """

    def open_workshop_manager(self):
        if getattr(self, "workshop_manager_job", None) is not None:
            return
        job = WorkshopManagerJob(self.upload_browser.currentText())
        self.workshop_manager_job = job
        self.btn_manage.setEnabled(False)
        self.btn_manage.setText("请在浏览器登录并打开自己的 Steam 主页")
        job.done_sig.connect(self._manager_result)
        job.finished.connect(self._manager_closed)
        job.start()

    def _manager_result(self, error):
        if error:
            QMessageBox.warning(self, "Steam 作品管理", error)

    def _manager_closed(self):
        self.workshop_manager_job = None
        self.btn_manage.setEnabled(True)
        self.btn_manage.setText("管理 Steam 作品")

    # ------------------------------------------------------------ 主页截图 ----
    def open_capture_page(self):
        self.capture_out.setText(saved_output_dir())
        self.upload_substack.setCurrentIndex(3)

    def choose_capture_outdir(self):
        d = QFileDialog.getExistingDirectory(self, "选择输出目录")
        if d:
            remember_output_dir(d)
            self.capture_out.setText(d)

    def capture_log_append(self, msg):
        self.capture_log.append(str(msg))

    def do_capture(self):
        if self.capture_worker is not None and self.capture_worker.isRunning():
            return
        url = self.capture_url.text().strip()
        outdir = resolve_output_dir(self.capture_out.text())
        if not outdir:
            QMessageBox.warning(self, "提示", "输出目录不存在，请重新选择。")
            return
        os.makedirs(outdir, exist_ok=True)
        is_gif = self.capture_kind.currentIndex() == 1
        stamp = QDateTime.currentDateTime().toString("yyyyMMdd_HHmmss")
        ext = "gif" if is_gif else "png"
        output = os.path.join(outdir, f"steam_profile_{stamp}.{ext}")
        recording = Recording() if is_gif else None
        self.capture_worker = ProfileCaptureJob(
            self.upload_browser.currentText(), output, url=url, recording=recording)
        self.capture_worker.log_sig.connect(self.capture_log_append)
        self.capture_worker.progress_sig.connect(self._on_capture_progress)
        self.capture_worker.done_sig.connect(self._on_capture_done)
        self.capture_worker.finished.connect(self._on_capture_finished)
        self.capture_progress.setValue(0)
        self.btn_capture_start.setEnabled(False)
        self.btn_capture_cancel.setEnabled(True)
        self.capture_log_append("正在打开 Steam 主页并截图…")
        self.capture_worker.start()

    def cancel_capture(self):
        w = self.capture_worker
        if w is not None and w.isRunning():
            w.cancel()
            self.capture_log_append("正在取消...")
            self.btn_capture_cancel.setEnabled(False)
        p = getattr(self, "preset_job", None)
        if p is not None and p.isRunning():
            p.cancel()
        r = getattr(self, "restore_job", None)
        if r is not None and r.isRunning():
            r.cancel()

    def _on_capture_progress(self, pct, msg):
        self.capture_progress.setValue(max(0, min(100, pct)))
        self.capture_status.setText(msg)

    def _on_capture_done(self, err):
        if err:
            if err == "已取消":
                self.capture_log_append("已取消截图。")
                self.capture_status.setText("已取消")
            else:
                self.capture_log_append(f"失败：{err}")
                self.capture_status.setText("失败")
                QMessageBox.warning(self, "截图失败", err)
        else:
            self.capture_log_append("完成。")
            self.capture_status.setText("完成")
            QMessageBox.information(self, "截图完成", "主页截图已保存到输出目录。")

    def _on_capture_finished(self):
        self.btn_capture_cancel.setEnabled(False)
        self.btn_capture_start.setEnabled(True)
        self.capture_worker = None

    # ------------------------------------------------------------ 主页快照 ----
    def do_preset_snapshot(self):
        if self.preset_job is not None and self.preset_job.isRunning():
            return
        self.preset_job = ProfilePresetJob(self.upload_browser.currentText())
        self.preset_job.progress_sig.connect(self._on_capture_progress)
        self.preset_job.done_sig.connect(self._on_preset_done)
        self.preset_job.finished.connect(self._on_preset_finished)
        self.capture_progress.setValue(0)
        self.capture_log_append("正在读取当前主页展柜并保存快照…")
        self.preset_job.start()

    def _on_preset_done(self, err):
        if err:
            self.capture_log_append("快照失败：" + err)
            self.capture_status.setText("失败")
            QMessageBox.warning(self, "快照失败", err)
            return
        snap = getattr(self.preset_job, "snapshot", None)
        count = len(snap["slots"]) if snap else 0
        self.capture_log_append(f"快照已保存：{snap['name']}（{count} 个展柜槽位）")
        self.capture_status.setText("快照已保存")
        self._refresh_preset_list()
        QMessageBox.information(
            self, "主页快照", f"已保存当前主页展柜快照（{count} 个槽位）。")

    def _on_preset_finished(self):
        self.preset_job = None

    def _refresh_preset_list(self):
        self.preset_combo.clear()
        items = profile_preset.load_presets()
        for snap in items:
            label = f"{snap['name']}（{len(snap['slots'])} 槽位）"
            self.preset_combo.addItem(label, snap["id"])
        has = bool(items)
        self.btn_preset_restore.setEnabled(has)
        self.btn_preset_delete.setEnabled(has)

    def _selected_preset(self):
        idx = self.preset_combo.currentIndex()
        if idx < 0:
            return None
        return profile_preset.get_preset(self.preset_combo.itemData(idx))

    def do_preset_restore(self):
        if self.restore_job is not None and self.restore_job.isRunning():
            return
        preset = self._selected_preset()
        if preset is None:
            QMessageBox.information(self, "主页快照", "还没有可切回的快照。")
            return
        self.restore_job = ProfilePresetRestoreJob(
            self.upload_browser.currentText(), preset)
        self.restore_job.progress_sig.connect(self._on_capture_progress)
        self.restore_job.done_sig.connect(self._on_restore_done)
        self.restore_job.finished.connect(self._on_restore_finished)
        self.capture_progress.setValue(0)
        self.capture_log_append(f"正在把快照「{preset['name']}」回挂到主页…")
        self.restore_job.start()

    def _on_restore_done(self, err):
        if err:
            self.capture_log_append("切回失败：" + err)
            self.capture_status.setText("切回失败")
            QMessageBox.warning(self, "切回失败", err)
            return
        self.capture_log_append("已按快照切回主页排版。")
        self.capture_status.setText("切回完成")
        QMessageBox.information(self, "主页快照", "已把保存的展柜排版切回主页。")

    def _on_restore_finished(self):
        self.restore_job = None

    def do_preset_delete(self):
        preset = self._selected_preset()
        if preset is None:
            return
        profile_preset.remove_preset(preset["id"])
        self.capture_log_append(f"已删除快照：{preset['name']}")
        self._refresh_preset_list()

    def _build_upload_page(self):
        """模块五：上传页 —— 先选「上传艺术作品 / 上传创意工坊」，再进对应界面。"""
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 8, 0, 0)

        # 子级页面栈：0=类型选择，1=上传工作区
        self.upload_substack = QStackedWidget()
        lay.addWidget(self.upload_substack)

        # ---- 第 1 页：上传类型选择 ----
        choice = ChoiceMenu("上传与管理", "选择要使用的 Steam 展柜或管理已发布的作品")
        self.btn_upload_art = choice.add_choice(
            "上传艺术作品", "常见于 Steam 主页大背景图，用于「艺术展柜」、「精选艺术展柜」",
            lambda: self.enter_upload_mode("art"))
        self.btn_upload_workshop = choice.add_choice(
            "上传创意工坊", "常见于切割为五份的 GIF 动图，用于「我的创意工坊展柜」",
            lambda: self.enter_upload_mode("workshop"))
        self.btn_upload_guide = choice.add_choice(
            "上传指南", "常见于一些音乐专辑的美化，用于「收藏的指南展柜」、「我的指南展柜」",
            self.enter_guide_page)
        self.btn_manage = choice.add_choice(
            "管理 Steam 作品", "艺术作品、指南作品、创意工坊作品 · 预览、批量删除、上展柜",
            self.open_workshop_manager)
        self.btn_capture = choice.add_choice(
            "截取主页", "把自己的 Steam 主页存成静态长图 PNG 或循环 GIF 动图",
            self.open_capture_page)
        browser_row = QHBoxLayout()
        browser_row.addStretch()
        browser_row.addWidget(QLabel("浏览器"))
        self.upload_browser = QComboBox()
        self.upload_browser.addItems(["Edge", "Chrome"])
        self.upload_browser.setMinimumWidth(110)
        self.upload_browser.setToolTip("用于所有上传和作品管理任务，切换后对新任务生效")
        browser_row.addWidget(self.upload_browser)
        choice.column.insertLayout(4, browser_row)
        self.upload_substack.addWidget(choice)

        # ---- 第 2 页：上传工作区（两种模式共用控件，按 upload_kind 切换行为） ----
        work = QWidget()
        wl = QVBoxLayout(work)
        wl.setContentsMargins(0, 0, 0, 0)

        topbar = QHBoxLayout()
        self.btn_upload_back = QPushButton("← 返回重选")
        self.btn_upload_back.setFixedWidth(100)
        self.btn_upload_back.clicked.connect(self.back_to_upload_choice)
        topbar.addWidget(self.btn_upload_back)
        self.upload_mode_label = QLabel("")
        self.upload_mode_label.setStyleSheet("font-weight:bold; color:#66a3d2; font-size:10pt;")
        topbar.addWidget(self.upload_mode_label)
        topbar.addStretch()
        wl.addLayout(topbar)

        main_row = QSplitter(Qt.Horizontal)
        main_row.setChildrenCollapsible(False)
        left_g = QGroupBox("待上传文件")
        lv = QVBoxLayout(left_g)
        lv.setContentsMargins(6, 6, 6, 6)

        # 拖放提示（窗口本身 acceptDrops，这里只是视觉说明）
        drop_hint = QLabel("把已切好的 GIF / 图片拖进窗口，或点下方按钮选择（可多选）")
        drop_hint.setStyleSheet("color:#8fa8bd; font-size:9pt; padding:8px;")
        drop_hint.setProperty("role", "dropzone")
        drop_hint.setAlignment(Qt.AlignCenter)
        lv.addWidget(drop_hint)

        self.upload_list = QListWidget()
        self.upload_list.setAlternatingRowColors(True)
        self.upload_list.setObjectName("uploadQueue")
        self.upload_list.setStyleSheet(
            "QListWidget { background:#0d1117; color:#c9d1d9; "
            "font-family:Consolas; font-size:9pt; border:1px solid #365264; border-radius:4px; }")
        lv.addWidget(self.upload_list, 1)

        list_btn_row = QHBoxLayout()
        self.btn_upload_add = QPushButton("选择文件...")
        self.btn_upload_add.clicked.connect(self.choose_upload_files)
        self.btn_upload_remove = QPushButton("移除选中")
        self.btn_upload_remove.clicked.connect(self.remove_upload_file)
        self.btn_upload_clear = QPushButton("清空")
        self.btn_upload_clear.clicked.connect(self.clear_upload_files)
        for b in (self.btn_upload_add, self.btn_upload_remove, self.btn_upload_clear):
            list_btn_row.addWidget(b)
        lv.addLayout(list_btn_row)
        self.upload_count = QLabel("共 0 个文件")
        self.upload_count.setProperty("role", "status")
        self.upload_count.setStyleSheet("color:#666; font-size:9pt;")
        lv.addWidget(self.upload_count)
        main_row.addWidget(left_g)

        right_g = QGroupBox("上传设置")
        right_g.setMinimumWidth(260)
        right_g.setMaximumWidth(400)
        rv = QVBoxLayout(right_g)

        self.upload_prefix_label = QLabel("标题前缀")
        rv.addWidget(self.upload_prefix_label)
        self.upload_prefix = QLineEdit()
        self.upload_prefix.setText("output_gif")
        self.upload_prefix.setPlaceholderText("每个文件标题 = 前缀_1、前缀_2 …")
        rv.addWidget(self.upload_prefix)

        self.upload_hint = QLabel("")
        self.upload_hint.setWordWrap(True)
        self.upload_hint.setStyleSheet("color:#8fa8bd; font-size:9pt;")
        rv.addWidget(self.upload_hint)

        rv.addStretch()
        self.upload_progress = QProgressBar()
        self.upload_progress.setValue(0)
        rv.addWidget(self.upload_progress)
        self.upload_progress_label = QLabel("等待开始")
        self.upload_progress_label.setStyleSheet("color:#666; font-size:9pt;")
        rv.addWidget(self.upload_progress_label)

        self.btn_upload_start = QPushButton("登录并上传")
        self.btn_upload_start.setEnabled(False)
        self.btn_upload_start.setProperty("role", "primary")
        self.btn_upload_start.clicked.connect(self.do_upload)
        rv.addWidget(self.btn_upload_start)
        self.btn_upload_cancel = QPushButton("取消")
        self.btn_upload_cancel.setEnabled(False)
        self.btn_upload_cancel.clicked.connect(self.cancel_upload)
        rv.addWidget(self.btn_upload_cancel)
        main_row.addWidget(right_g)
        main_row.setStretchFactor(0, 7)
        main_row.setStretchFactor(1, 3)
        main_row.setSizes([680, 300])
        wl.addWidget(main_row, 1)

        self.upload_log = QTextEdit()
        self.upload_log.setReadOnly(True)
        self.upload_log.setStyleSheet(
            "QTextEdit { background:#0d1117; color:#c9d1d9; "
            "font-family:Consolas; font-size:9pt; }")
        log_g = QGroupBox("运行日志")
        log_l = QVBoxLayout(log_g)
        log_l.addWidget(self.upload_log)
        log_g.setMaximumHeight(160)
        wl.addWidget(log_g)

        self.upload_substack.addWidget(work)

        # ---- 第 3 页：上传指南（生成旋转 GIF + 预留上传入口） ----
        guide = QWidget()
        gl = QVBoxLayout(guide)
        gl.setContentsMargins(0, 0, 0, 0)

        gtop = QHBoxLayout()
        btn_guide_back = QPushButton("← 返回重选")
        btn_guide_back.setFixedWidth(100)
        btn_guide_back.clicked.connect(self.back_to_upload_choice)
        gtop.addWidget(btn_guide_back)
        gtop.addWidget(QLabel("当前：上传指南（用于「我的指南展柜」、「收藏的展柜」）"))
        gtop.addStretch()
        btn_studio = QPushButton("前往作图坊")
        btn_studio.clicked.connect(self.open_studio)
        gtop.addWidget(btn_studio)
        gl.addLayout(gtop)

        right_g = QGroupBox("指南信息")
        rv = QVBoxLayout(right_g)
        rv.addWidget(QLabel("输入你的指南标题"))
        self.guide_title = QLineEdit()
        self.guide_title.setPlaceholderText("指南展柜里显示的标题")
        rv.addWidget(self.guide_title)
        rv.addSpacing(8)

        rv.addWidget(QLabel("选择图片"))
        pick_row = QHBoxLayout()
        # 三组统一「标签 + 按钮」结构：选择图片用空标签占位，三颗按钮才能落在同一水平线

        def _caption(text):
            lab = QLabel(text)
            lab.setAlignment(Qt.AlignCenter)
            lab.setStyleSheet("color:#8fa8bd; font-size:9pt;")
            return lab

        pick_box = QVBoxLayout()
        pick_box.setSpacing(2)
        pick_box.addWidget(_caption(""))
        self.btn_guide_pick_gif = QPushButton("选择图片...")
        self.btn_guide_pick_gif.setFixedWidth(110)
        self.btn_guide_pick_gif.clicked.connect(self.choose_guide_gif)
        pick_box.addWidget(self.btn_guide_pick_gif)
        pick_row.addLayout(pick_box)
        pick_row.addStretch()   # 选择图片靠左，花体字库与预设模板被推到右边
        # 昵称字体：切到作图坊内置的装饰字体生成器
        fancy_box = QVBoxLayout()
        fancy_box.setSpacing(2)
        fancy_box.addWidget(_caption("昵称字体"))
        self.btn_fancy_fonts = QPushButton("昵称字体")
        self.btn_fancy_fonts.setToolTip("在作图坊生成花体、粗体、圆圈等装饰昵称，一键复制")
        self.btn_fancy_fonts.clicked.connect(self.open_fancy_fonts)
        fancy_box.addWidget(self.btn_fancy_fonts)
        pick_row.addLayout(fancy_box)
        # 预设模板：弹出管理窗口
        tpl_box = QVBoxLayout()
        tpl_box.setSpacing(2)
        tpl_box.addWidget(_caption("预设模板"))
        self.btn_text_templates = QPushButton("预设模板")
        self.btn_text_templates.setToolTip("打开预设文字模板，可复制/删除/添加")
        self.btn_text_templates.clicked.connect(self.open_text_templates)
        tpl_box.addWidget(self.btn_text_templates)
        pick_row.addLayout(tpl_box)
        rv.addLayout(pick_row)
        self.guide_gif_label = QLabel("未选择 GIF（需正方形 A×A）")
        self.guide_gif_label.setWordWrap(True)
        self.guide_gif_label.setStyleSheet("color:#8fa8bd; font-size:9pt;")
        rv.addWidget(self.guide_gif_label)
        rv.addSpacing(8)

        rv.addWidget(QLabel("描述你的指南"))
        self.guide_desc = QPlainTextEdit()
        self.guide_desc.setMinimumHeight(120)
        self.guide_desc.setPlaceholderText("简单描述这张指南……")
        rv.addWidget(self.guide_desc, 2)      # 弹性占大块空间，输入框更高

        rv.addWidget(QLabel("运行日志"))
        self.guide_log = QTextEdit()
        self.guide_log.setReadOnly(True)
        self.guide_log.setMinimumHeight(70)
        self.guide_log.setStyleSheet(
            "QTextEdit { background:#0d1117; color:#c9d1d9; "
            "font-family:Consolas; font-size:9pt; }")
        rv.addWidget(self.guide_log, 1)       # 填掉上传按钮上方的空白，但比描述框矮

        self.guide_upload_alpha_cb = OutlinedCheckBox("上传透明背景")
        self.guide_upload_alpha_cb.setToolTip(
            "上传前把 GIF 末字节强制写成 0x21，让 Steam 识别为透明背景（不动原文件）")
        self.guide_upload_alpha_cb.stateChanged.connect(self.on_guide_upload_alpha_changed)
        rv.addWidget(self.guide_upload_alpha_cb)

        guide_btn_row = QHBoxLayout()
        self.btn_guide_upload = QPushButton("上传指南")
        self.btn_guide_upload.setProperty("role", "primary")
        self.btn_guide_upload.clicked.connect(self.do_guide_upload)
        self.btn_guide_cancel = QPushButton("取消上传")
        self.btn_guide_cancel.setEnabled(False)
        self.btn_guide_cancel.clicked.connect(self.cancel_guide_upload)
        guide_btn_row.addWidget(self.btn_guide_upload, 1)
        guide_btn_row.addWidget(self.btn_guide_cancel)
        rv.addLayout(guide_btn_row)
        self.guide_upload_status = QLabel("")
        self.guide_upload_status.setWordWrap(True)
        rv.addWidget(self.guide_upload_status)
        gl.addWidget(right_g, 1)

        self.upload_substack.addWidget(guide)

        # ---- 第 4 页：主页截图（静态长图 / 循环 GIF） ----
        capture = QWidget()
        cl = QVBoxLayout(capture)
        cl.setContentsMargins(0, 0, 0, 0)
        ctop = QHBoxLayout()
        btn_capture_back = QPushButton("← 返回重选")
        btn_capture_back.setFixedWidth(100)
        btn_capture_back.clicked.connect(self.back_to_upload_choice)
        ctop.addWidget(btn_capture_back)
        ctop.addWidget(QLabel("当前：截取个人主页（静态长图 PNG / 循环 GIF）"))
        ctop.addStretch()
        cl.addLayout(ctop)

        cright = QGroupBox("主页截图")
        cv = QVBoxLayout(cright)
        cv.addWidget(QLabel("主页链接（留空则截取当前登录的我的主页）"))
        self.capture_url = QLineEdit()
        self.capture_url.setPlaceholderText("https://steamcommunity.com/id/短名 或 profiles/17 位 ID")
        cv.addWidget(self.capture_url)

        cv.addWidget(QLabel("输出格式"))
        self.capture_kind = QComboBox()
        self.capture_kind.addItems(["静态长图 PNG", "循环 GIF"])
        cv.addWidget(self.capture_kind)

        cv.addWidget(QLabel("输出目录"))
        cout_row = QHBoxLayout()
        self.capture_out = QLineEdit()
        self.capture_out.setText(saved_output_dir())
        btn_capture_out = QPushButton("浏览...")
        btn_capture_out.clicked.connect(self.choose_capture_outdir)
        cout_row.addWidget(self.capture_out)
        cout_row.addWidget(btn_capture_out)
        cv.addLayout(cout_row)

        self.capture_progress = QProgressBar()
        cv.addWidget(self.capture_progress)
        self.capture_status = QLabel("等待开始")
        self.capture_status.setStyleSheet("color:#666; font-size:9pt;")
        cv.addWidget(self.capture_status)

        capture_btn_row = QHBoxLayout()
        self.btn_capture_start = QPushButton("开始截图")
        self.btn_capture_start.setProperty("role", "primary")
        self.btn_capture_start.clicked.connect(self.do_capture)
        self.btn_capture_cancel = QPushButton("取消")
        self.btn_capture_cancel.setEnabled(False)
        self.btn_capture_cancel.clicked.connect(self.cancel_capture)
        capture_btn_row.addWidget(self.btn_capture_start, 1)
        capture_btn_row.addWidget(self.btn_capture_cancel)
        cv.addLayout(capture_btn_row)

        self.btn_preset_save = QPushButton("保存主页快照（记录当前展柜排版）")
        self.btn_preset_save.clicked.connect(self.do_preset_snapshot)
        cv.addWidget(self.btn_preset_save)

        preset_row = QHBoxLayout()
        self.preset_combo = QComboBox()
        self.btn_preset_restore = QPushButton("切回这条快照")
        self.btn_preset_restore.setProperty("role", "primary")
        self.btn_preset_restore.clicked.connect(self.do_preset_restore)
        self.btn_preset_delete = QPushButton("删除")
        self.btn_preset_delete.clicked.connect(self.do_preset_delete)
        preset_row.addWidget(self.preset_combo, 1)
        preset_row.addWidget(self.btn_preset_restore)
        preset_row.addWidget(self.btn_preset_delete)
        cv.addLayout(preset_row)

        cv.addWidget(QLabel("运行日志"))
        self.capture_log = QTextEdit()
        self.capture_log.setReadOnly(True)
        self.capture_log.setStyleSheet(
            "QTextEdit { background:#0d1117; color:#c9d1d9; "
            "font-family:Consolas; font-size:9pt; }")
        cv.addWidget(self.capture_log, 1)
        cl.addWidget(cright, 1)
        self.upload_substack.addWidget(capture)
        self.capture_worker = None
        self.preset_job = None
        self.restore_job = None
        self._refresh_preset_list()
        return page

    # ------------------------------------------------------------ 上传类型 ----
    def enter_upload_mode(self, kind):
        """从类型选择页进入某种上传模式：kind = 'art' / 'workshop'。"""
        self.upload_kind = kind
        self.upload_substack.setCurrentIndex(1)   # 工作区
        if kind == "art":
            self.upload_mode_label.setText("当前：上传艺术作品")
            self.upload_prefix_label.setText("标题（艺术作品一般为空白，可留默认）")
            self.upload_prefix.setPlaceholderText("艺术作品用固定空白标题，通常无需填")
            self.upload_hint.setText(
                "需要自己登录 Steam，使用浏览器模拟点击。程序不会保存账号密码\n\n"
                "艺术作品用于艺术展柜 / 精选艺术展柜。\n")
            self.btn_upload_start.setText("登录并上传艺术作品")
        else:
            self.upload_mode_label.setText("当前：上传创意工坊")
            self.upload_prefix_label.setText("标题（工坊已固定，可忽略）")
            self.upload_prefix.setPlaceholderText("工坊标题用固定空白符，此项无需填写")
            self.upload_hint.setText(
                "需要自己登录 Steam，使用浏览器模拟点击。程序不会保存账号密码\n\n"
                "创意工坊走 Steam 聊天上传器：\n"
                "自动加载插件上传\n"
                "一次最多 5 个文件、每个小于 5MB。\n")
            self.btn_upload_start.setText("登录并上传创意工坊")
        # 切换模式时清空上一次的列表/日志，避免混传
        self.clear_upload_files()
        self.upload_log_append(f"已选择：{self.upload_mode_label.text()}")

    def back_to_upload_choice(self):
        """返回类型选择页重选；若正在上传/截图则先取消。"""
        up = getattr(self, "upload_worker", None)
        if up is not None and up.isRunning():
            up.cancel()
            self.upload_log_append("已取消当前上传。")
        cap = getattr(self, "capture_worker", None)
        if cap is not None and cap.isRunning():
            cap.cancel()
            self.capture_log_append("已取消当前截图。")
        self.upload_substack.setCurrentIndex(0)

    # ------------------------------------------------------------ 上传指南 ----
    def enter_guide_page(self):
        self.upload_substack.setCurrentIndex(2)

    def apply_workshop_import(self, paths, meta=None):
        """
        网站「上传」的落点：切到上传 → 创意工坊，并预填文件。

        只做界面预填，不自动点上传；Steam 登录与最终上传仍由用户确认，
        这样 ImportJob 完成后用户看到的是一个已经准备好的上传界面。
        """
        up = getattr(self, "upload_worker", None)
        if up is not None and up.isRunning():
            raise RuntimeError("正在上传，请完成后重试")
        self.switch_mode(4)
        self.enter_upload_mode("workshop")   # 这里会先清空上一次列表
        added = self.add_upload_files(paths)
        info = meta or {}
        title = str(info.get("title") or "").strip()
        author = str(info.get("author") or "").strip()
        if title:
            # 实际上传标题由程序固定；这里填上只是为了让用户知道来源作品。
            self.upload_prefix.setText(title[:40])
        self.upload_log_append(
            "已从网页导入：" + (title or "未命名创意工坊作品")
            + (f" · {author}" if author else "")
        )
        self.upload_log_append(
            f"已预填 {added}/{len(paths)} 个文件，确认后可点「登录并上传创意工坊」。"
        )
        return added

    def apply_guide_import(self, paths, meta=None):
        """
        网站「上传」指南作品落点：切到上传 → 指南，
        填入标题、简介，并加载封面 GIF。不自动点上传，保留用户登录确认。
        """
        w = getattr(self, "guide_upload_worker", None)
        if w is not None and w.isRunning():
            raise RuntimeError("正在上传指南，请完成后重试")
        info = meta or {}
        title = str(info.get("title") or "").strip()
        desc = str(info.get("description") or "")
        author = str(info.get("author") or "").strip()

        self.switch_mode(4)
        self.enter_guide_page()
        # 标题 / 简介直接预填到用户指定的两个框
        self.guide_title.setText(title)
        self.guide_desc.setPlainText(desc)

        # 封面走统一的加载校验（正方形 A×A、≤2MB、动图帧数）
        loaded = False
        for path in paths:
            if self.load_guide_upload_gif(path):
                loaded = True
                break
        if not paths:
            loaded = False
        self.upload_log_append(
            "已从网页导入指南：" + (title or "未命名指南")
            + (f" · {author}" if author else "")
        )
        self.upload_log_append(
            "标题与简介已填入右侧输入框，"
            + ("封面 GIF 已加载。" if loaded else "封面未能自动加载，请手动选择正方形 GIF。")
        )
        return 1 if (title or desc or loaded) else 0

    def apply_art_import(self, paths, meta=None):
        """
        网站「上传」艺术 / 精选艺术作品落点：切到上传 → 艺术作品，
        预填展柜切片图。标题由程序按规则固定（空白占位），这里只把它写进前缀框
        做来源提示，不影响实际上传。不自动点上传，保留用户登录确认。
        """
        up = getattr(self, "upload_worker", None)
        if up is not None and up.isRunning():
            raise RuntimeError("正在上传，请完成后重试")
        info = meta or {}
        title = str(info.get("title") or "").strip()
        author = str(info.get("author") or "").strip()

        self.switch_mode(4)
        self.enter_upload_mode("art")   # 内部会先清空上一次的文件列表
        added = self.add_upload_files(paths)
        if title:
            self.upload_prefix.setText(title[:40])
        self.upload_log_append(
            "已从网页导入艺术作品：" + (title or "未命名艺术作品")
            + (f" · {author}" if author else "")
        )
        self.upload_log_append(
            f"已预填 {added}/{len(paths)} 张切片图，确认后可点「登录并上传艺术作品」。"
        )
        return added

    def upload_log_append(self, msg):
        self.upload_log.append(str(msg))

    # ------------------------------------------------------------ 上传页 ------
    def _refresh_upload_list(self):
        """刷新待上传列表显示和开始按钮状态。"""
        self.upload_count.setText(f"共 {self.upload_list.count()} 个文件")
        self.btn_upload_start.setEnabled(
            self.upload_list.count() > 0 and self.upload_worker is None)

    def add_upload_files(self, paths):
        """把文件路径加入待上传列表（自动去重）。单文件须 小于 5 MB。返回新增数量。"""
        added = 0
        oversized = []
        for p in paths:
            if not p.lower().endswith(UPLOAD_EXTS) or not os.path.isfile(p):
                continue
            # Steam 上传单文件硬限制 5MB：超限的直接拒绝加入列表
            if os.path.getsize(p) >= QUINT_MAX_BYTES:
                oversized.append(os.path.basename(p))
                continue
            exists = any(self.upload_list.item(i).data(Qt.UserRole) == p
                         for i in range(self.upload_list.count()))
            if exists:
                continue
            it = QListWidgetItem(os.path.basename(p))
            it.setData(Qt.UserRole, p)
            it.setToolTip(p)
            self.upload_list.addItem(it)
            added += 1
        if oversized:
            QMessageBox.warning(
                self, "文件过大",
                "单个文件须小于 5 MB。请先用「压缩/转换 GIF」压缩文件。\n\n"
                "被拒绝的文件：\n" + "\n".join(oversized[:10]) +
                ("\n..." if len(oversized) > 10 else ""))
        if added:
            self.upload_log_append(f"已加入 {added} 个文件。")
        self._refresh_upload_list()
        return added

    def choose_upload_files(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "选择要上传的 GIF / 图片", "",
            "图片 / GIF (*.png *.jpg *.jpeg *.webp *.bmp *.gif);;所有文件 (*.*)")
        if paths:
            self.add_upload_files(paths)

    def remove_upload_file(self):
        for it in self.upload_list.selectedItems():
            self.upload_list.takeItem(self.upload_list.row(it))
        self._refresh_upload_list()

    def clear_upload_files(self):
        self.upload_list.clear()
        self._refresh_upload_list()

    def do_upload(self):
        """开始上传：收集列表里的路径，启动 UploadWorker。"""
        if self.upload_worker is not None and self.upload_worker.isRunning():
            return
        paths = [self.upload_list.item(i).data(Qt.UserRole)
                 for i in range(self.upload_list.count())]
        if not paths:
            QMessageBox.warning(self, "提示", "请先拖入或选择要上传的文件。")
            return
        # 兜底：列表里万一残留超过 5MB 的文件（旧版本加入的），这里再拦一次
        big = [os.path.basename(p) for p in paths
               if os.path.isfile(p) and os.path.getsize(p) >= QUINT_MAX_BYTES]
        if big:
            QMessageBox.warning(
                self, "文件过大",
                "单个文件须小于 5 MB。请先用「压缩/转换 GIF」压缩文件。\n\n"
                "请从列表移除：\n" + "\n".join(big[:10]))
            return
        prefix = self.upload_prefix.text().strip()
        # 两种模式的标题现在都由程序按规则固定：
        # 艺术 = 空白占位 + 1000×1 尺寸；工坊 = 插件同款蒙古文空白符。
        # 前缀输入框已不再决定实际标题，所以两种模式都允许留空。

        self.upload_worker = UploadWorker(
            paths, self.upload_browser.currentText(), prefix,
            mode=self.upload_kind)
        self.upload_worker.log_sig.connect(self.upload_log_append)
        self.upload_worker.progress_sig.connect(self._on_upload_progress)
        self.upload_worker.done_sig.connect(self._on_upload_done)
        self.upload_worker.finished.connect(self._on_upload_finished)
        self.upload_progress.setValue(0)
        self.btn_upload_start.setEnabled(False)
        self.btn_upload_cancel.setEnabled(True)
        self.upload_worker.start()

    def cancel_upload(self):
        w = self.upload_worker
        if w is not None and w.isRunning():
            w.cancel()
            self.upload_log_append("正在取消...")
            self.btn_upload_cancel.setEnabled(False)

    def _on_upload_progress(self, pct, msg):
        self.upload_progress.setValue(max(0, min(100, pct)))
        self.upload_progress_label.setText(msg)

    def _on_upload_done(self, err):
        if err:
            # 用户主动取消：不弹错误框，日志写清楚即可
            if err == "已取消":
                self.upload_log_append("已取消上传。")
                self.upload_progress_label.setText("已取消")
            else:
                self.upload_log_append(f"失败：{err}")
                self.upload_progress_label.setText("失败")
                QMessageBox.warning(self, "上传失败", err)
        else:
            self.upload_log_append("完成。")
            kind = "艺术作品" if getattr(self, "upload_kind", "workshop") == "art" else "创意工坊"
            QMessageBox.information(self, "上传完成",
                                    f"全部文件已上传到 Steam {kind}。")

    def _on_upload_finished(self):
        # 顺序很关键：必须先把 worker 置 None，再刷新列表。
        # 否则 _refresh_upload_list 看到 worker 还在，会把开始按钮继续禁用，
        # 导致线程结束后「登录并上传」和「取消」两个按钮同时失效。
        self.btn_upload_cancel.setEnabled(False)
        self.upload_worker = None
        self._refresh_upload_list()   # 列表有文件且 worker=None → 开始按钮恢复可用
