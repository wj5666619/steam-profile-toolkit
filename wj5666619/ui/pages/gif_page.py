"""wj5666619/ui/pages/gif_page.py"""

import os

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QFileDialog, QListWidget, QComboBox
from PySide6.QtWidgets import QDoubleSpinBox
from PySide6.QtWidgets import QGroupBox
from PySide6.QtWidgets import QHBoxLayout
from PySide6.QtWidgets import QLabel
from PySide6.QtWidgets import QLineEdit
from PySide6.QtWidgets import QMessageBox
from PySide6.QtWidgets import QProgressBar
from PySide6.QtWidgets import QPushButton
from PySide6.QtWidgets import QSpinBox
from PySide6.QtWidgets import QSplitter
from PySide6.QtWidgets import QSplitter
from PySide6.QtWidgets import QTextEdit
from PySide6.QtWidgets import QVBoxLayout

from wj5666619.ui.widgets.checkbox import OutlinedCheckBox
from wj5666619.ui.widgets.dropzone import DropZone
from PySide6.QtWidgets import QWidget

from wj5666619.common.format import human_size
from wj5666619.common.formats import GIF_INPUT_EXTS
from wj5666619.jobs.gif_job import BatchGifWorker, AnimToolWorker, MergeWorker

from wj5666619.ui.widgets.fps import add_fps_controls
from wj5666619.ui.paths import default_output_dir, saved_output_dir, remember_output_dir, resolve_output_dir


class GifPageMixin:
    """压缩/转换页。

    不负责：不构造 ffmpeg 参数
    """

    def _build_gif_page(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 8, 0, 0)

        row = QSplitter(Qt.Horizontal)
        row.setChildrenCollapsible(False)
        left = QGroupBox("GIF 压缩 / 转换")
        ll = QVBoxLayout(left)

        from PySide6.QtCore import QTimer
        self.pending_compressions = []
        self.gif_manual_state = None
        self.gif_busy = False
        self.gif_pending_timer = QTimer(self)
        self.gif_pending_timer.setInterval(500)
        self.gif_pending_timer.timeout.connect(self.start_pending_compression)
        self.gif_paths = []
        self.gif_drop = DropZone("拖入多个文件，按顺序处理 · 保持原尺寸\n图片压缩  /  GIF 压缩  /  视频转 GIF")
        self.gif_drop.setAlignment(Qt.AlignCenter)
        self.gif_drop.setMinimumHeight(84)
        self.gif_drop.setProperty("role", "dropzone")
        ll.addWidget(self.gif_drop)
        self.gif_list = QListWidget()
        self.gif_list.setSelectionMode(QListWidget.ExtendedSelection)
        self.gif_list.setAlternatingRowColors(True)
        self.gif_list.setObjectName("gifQueue")
        ll.addWidget(self.gif_list, 1)
        buttons = QHBoxLayout()
        self.btn_gif_open = QPushButton("添加文件（可多选）")
        self.btn_gif_open.clicked.connect(self.choose_gif_file)
        self.gif_remove = QPushButton("移除选中")
        self.gif_remove.clicked.connect(self.remove_gif_files)
        self.gif_clear = QPushButton("清空")
        self.gif_clear.clicked.connect(lambda: self.remove_gif_files(True))
        for btn in (self.btn_gif_open,self.gif_remove,self.gif_clear):
            buttons.addWidget(btn)
        ll.addLayout(buttons)
        self.gif_info = QLabel("未选择文件")
        self.gif_info.setProperty("role", "status")
        self.gif_info.setWordWrap(True)
        ll.addWidget(self.gif_info)

        self.gif_progress = QProgressBar()
        self.gif_progress.setValue(0)
        ll.addWidget(self.gif_progress)
        self.gif_progress_label = QLabel("等待开始")
        self.gif_progress_label.setStyleSheet("color:#666; font-size:9pt;")
        ll.addWidget(self.gif_progress_label)

        btn_row = QHBoxLayout()
        self.btn_gif_start = QPushButton("开始压缩 / 转换")
        self.btn_gif_start.setEnabled(False)
        self.btn_gif_start.setProperty("role", "primary")
        self.btn_gif_start.clicked.connect(self.do_gif)
        btn_row.addWidget(self.btn_gif_start)
        self.btn_gif_cancel = QPushButton("取消")
        self.btn_gif_cancel.setEnabled(False)
        self.btn_gif_cancel.clicked.connect(self.cancel_worker)
        btn_row.addWidget(self.btn_gif_cancel)
        ll.addLayout(btn_row)
        row.addWidget(left)

        right = QGroupBox("参数")
        self.gif_params = right
        right.setMinimumWidth(260)
        right.setMaximumWidth(420)
        rl = QVBoxLayout(right)

        rl.addWidget(QLabel("单个文件目标"))
        self.gif_budget = QComboBox()
        for mb,title in ((0,"手动设置"),(2,"指南 · 小于 2 MB"),(5,"艺术 / 创意工坊 · 小于 5 MB"),(20,"小于 20 MB")):
            self.gif_budget.addItem(title,mb)
        rl.addWidget(self.gif_budget)
        self.gif_extreme = OutlinedCheckBox("极限压缩")
        self.gif_extreme.setObjectName("gifExtreme")
        self.gif_extreme.setToolTip("保留原始宽高，自动选择较小的编码结果。可能出现色带，耗时更长。")
        rl.addWidget(self.gif_extreme)
        self.fps_slider = add_fps_controls(rl, "目标帧率")

        colors_label = QLabel("调色板颜色数")
        colors_label.setObjectName("gifColorsLabel")
        self.gif_extreme.toggled.connect(colors_label.setDisabled)
        rl.addWidget(colors_label)
        self.colors_spin = QSpinBox()
        self.colors_spin.setObjectName("gifColors")
        self.colors_spin.setRange(3, 256)
        self.colors_spin.setValue(128)
        self.colors_spin.setSuffix(" 色")
        self.gif_extreme.toggled.connect(self.colors_spin.setDisabled)
        rl.addWidget(self.colors_spin)
        color_hint = QLabel("GIF 最多支持 256 色。")
        self.gif_extreme.toggled.connect(
            lambda active: color_hint.setText("极限压缩自动选色，帧率仍可调整。" if active else "GIF 最多支持 256 色。")
        )
        rl.addWidget(color_hint)
        def update_options():
            manual = not self.gif_budget.currentData()
            self.gif_extreme.setEnabled(manual)
            self.fps_slider.setEnabled(manual)
            self.colors_spin.setEnabled(manual and not self.gif_extreme.isChecked())
            color_hint.setText("自动优化颜色和帧率，优先保留时长。" if not manual else "帧率与颜色用于 GIF 和视频。")
        self.gif_budget.currentIndexChanged.connect(update_options)

        rl.addWidget(QLabel("输出目录"))
        od_row = QHBoxLayout()
        self.gif_out = QLineEdit()
        self.gif_out.setText(saved_output_dir())
        self.gif_out.setPlaceholderText("默认：桌面/艺术作品（留空也用它）")
        od_row.addWidget(self.gif_out)
        btn_gif_od = QPushButton("...")
        btn_gif_od.setMaximumWidth(32)
        btn_gif_od.setToolTip("选择输出目录")
        btn_gif_od.clicked.connect(self.choose_gif_outdir)
        od_row.addWidget(btn_gif_od)
        btn_open_gif_od = QPushButton("打开")
        btn_open_gif_od.setToolTip("在资源管理器中打开输出目录")
        btn_open_gif_od.clicked.connect(self.open_gif_outdir)
        od_row.addWidget(btn_open_gif_od)
        rl.addLayout(od_row)
        #self.gif_name_hint = QLabel("文件名自动生成，加 _compressed / _converted 后缀")
        #self.gif_name_hint.setWordWrap(True)
        #self.gif_name_hint.setStyleSheet("color:#888; font-size:9pt;")
        #rl.addWidget(self.gif_name_hint)

        tip = QLabel("提示：长视频按原帧率转 GIF 会非常大，\n始终建议用动态立绘+静态背景,\n双动态会很难压缩到5MB以内")
        tip.setWordWrap(True)
        tip.setStyleSheet("color:#888; font-size:9pt;")
        rl.addWidget(tip)

        anim_group = QGroupBox("动画小工具")
        al = QVBoxLayout(anim_group)
        al.addWidget(QLabel("模式"))
        self.anim_mode = QComboBox()
        self.anim_mode.addItem("往返循环（正放 + 倒放）", "boomerang")
        self.anim_mode.addItem("变速", "speed")
        self.anim_mode.addItem("拆帧导出 PNG", "extract")
        self.anim_mode.addItem("纯倒放（帧序反转）", "reverse")
        self.anim_mode.addItem("水平镜像（左右翻转）", "mirror_h")
        self.anim_mode.addItem("垂直镜像（上下翻转）", "mirror_v")
        self.anim_mode.addItem("无缝循环（首尾淡化衔接）", "seamless")
        al.addWidget(self.anim_mode)
        speed_row = QHBoxLayout()
        speed_row.addWidget(QLabel("倍速"))
        self.anim_factor = QDoubleSpinBox()
        self.anim_factor.setRange(0.25, 4.0)
        self.anim_factor.setSingleStep(0.25)
        self.anim_factor.setValue(1.0)
        self.anim_factor.setSuffix(" ×")
        speed_row.addWidget(self.anim_factor)
        al.addLayout(speed_row)
        overlap_row = QHBoxLayout()
        overlap_row.addWidget(QLabel("淡化比例"))
        self.anim_overlap = QDoubleSpinBox()
        self.anim_overlap.setRange(0.1, 0.5)
        self.anim_overlap.setSingleStep(0.05)
        self.anim_overlap.setValue(0.2)
        self.anim_overlap.setSuffix("")
        overlap_row.addWidget(self.anim_overlap)
        al.addLayout(overlap_row)
        self.btn_anim_start = QPushButton("应用到选中 GIF")
        self.btn_anim_start.setProperty("role", "primary")
        self.btn_anim_start.clicked.connect(self.run_anim_tool)
        al.addWidget(self.btn_anim_start)
        self.btn_merge = QPushButton("按顺序合并为一条动画")
        self.btn_merge.setToolTip("把左侧选中的 GIF / 图片按列表顺序串联成一条动画；视频需先转 GIF。")
        self.btn_merge.clicked.connect(self.run_merge)
        al.addWidget(self.btn_merge)

        def _on_anim_mode_changed():
            self.anim_factor.setEnabled(self.anim_mode.currentData() == "speed")
            self.anim_overlap.setEnabled(self.anim_mode.currentData() == "seamless")
        self.anim_mode.currentIndexChanged.connect(_on_anim_mode_changed)
        self.anim_factor.setEnabled(False)
        self.anim_overlap.setEnabled(False)
        self.anim_worker = None
        self.merge_worker = None
        rl.addWidget(anim_group)
        rl.addStretch()
        row.addWidget(right)
        row.setStretchFactor(0, 7)
        row.setStretchFactor(1, 3)
        row.setSizes([680, 300])
        lay.addWidget(row, 1)

        self.gif_log = QTextEdit()
        self.gif_log.setReadOnly(True)
        self.gif_log.setStyleSheet(
            "QTextEdit { background:#0d1117; color:#c9d1d9; "
            "font-family:Consolas; font-size:9pt; }")
        log_g = QGroupBox("运行日志")
        log_l = QVBoxLayout(log_g)
        log_l.addWidget(self.gif_log)
        log_g.setMaximumHeight(170)
        lay.addWidget(log_g)
        return page

    def gif_log_append(self, msg):
        self.gif_log.insertPlainText(str(msg)+"\n")
        self.gif_log.ensureCursorVisible()

    def choose_gif_file(self):
        paths, _ = QFileDialog.getOpenFileNames(self,"选择图片、GIF 或视频","",
            "媒体文件 (*.png *.jpg *.jpeg *.webp *.gif *.mp4 *.webm *.mkv *.mov)")
        if paths:
            self.load_gif_sources(paths)

    def choose_gif_outdir(self):
        d = QFileDialog.getExistingDirectory(self, "选择 GIF 输出目录")
        if d:
            self.gif_out.setText(d)
            remember_output_dir(d)

    def open_gif_outdir(self):
        d = resolve_output_dir(self.gif_out.text())
        if not d:
            QMessageBox.warning(self, "打开目录", "输出目录不存在或已失效，请重新选择。")
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(d))

    # ------------------------------------------------------------ GIF 页 ------
    def remove_gif_files(self, all_files=False):
        indices = {self.gif_list.row(item) for item in self.gif_list.selectedItems()}
        self.gif_paths = [p for i,p in enumerate(self.gif_paths) if not all_files and i not in indices]
        self.refresh_gif_list()

    def refresh_gif_list(self):
        self.gif_list.clear()
        for path in self.gif_paths:
            size = human_size(os.path.getsize(path)) if os.path.isfile(path) else "文件不存在"
            self.gif_list.addItem(f"{os.path.basename(path)}    ·    {size}")
            self.gif_list.item(self.gif_list.count()-1).setToolTip(path)
        self.gif_info.setText(f"共 {len(self.gif_paths)} 个文件 · 同名输出自动编号")
        self.btn_gif_start.setEnabled(bool(self.gif_paths))
        self.gif_progress.setValue(0)
        self.gif_progress_label.setText("等待开始")

    def start_pending_compression(self):
        if self.gif_busy or (self.worker and self.worker.isRunning()):
            return
        if self.pending_compressions:
            self.load_gif_sources(*self.pending_compressions.pop(0))
        if not self.pending_compressions:
            self.gif_pending_timer.stop()

    def load_gif_sources(self, paths, mb=0, exchange=None):
        if self.gif_busy or (self.worker and self.worker.isRunning()):
            if mb:
                self.pending_compressions.append((paths,mb,exchange))
                self.gif_pending_timer.start()
                self.gif_log_append("网站文件已排队，当前任务结束后开始。")
            else:
                self.gif_log_append("请等待当前任务完成再添加文件。")
            return
        if mb:
            # A web batch owns the controls until the finished signal is handled.
            self.gif_busy = True
            self.gif_manual_state = (self.gif_paths, self.gif_budget.currentIndex())
            self.gif_paths = []
            self.gif_budget.setCurrentIndex(self.gif_budget.findData(mb))
        known = {os.path.normcase(p) for p in self.gif_paths}
        for path in paths:
            if not path.lower().endswith(GIF_INPUT_EXTS):
                continue
            if os.path.normcase(path) in known:
                continue
            if mb and not os.path.isfile(path):
                self.gif_log_append(f"文件不存在，已跳过：{os.path.basename(path)}")
                continue
            self.gif_paths.append(path)
            known.add(os.path.normcase(path))
        self.refresh_gif_list()
        if mb:
            if len(paths) != len(self.gif_paths) or not self.gif_paths:
                self.abort_web_batch(exchange, len(paths))
                return
            self.do_gif(exchange=exchange)

    def abort_web_batch(self, exchange, count):
        if exchange is not None:
            exchange["results"] = [("", b"")] * count
        self.gif_log_append("网站压缩已取消，未替换文件。")
        self.gif_finished()

    def do_gif(self, checked=False, *, exchange=None):
        if not self.gif_paths or (self.worker and self.worker.isRunning()):
            return
        outdir = self.gif_out.text().strip() or default_output_dir()
        self.gif_out.setText(outdir)
        if not os.path.isdir(outdir):
            if self.gif_manual_state is None:
                QMessageBox.warning(self,"输出目录不存在","请选择有效的输出目录。")
                return
            outdir = QFileDialog.getExistingDirectory(self, "原目录已失效，请选择网站压缩输出目录")
            if not os.path.isdir(outdir):
                self.abort_web_batch(exchange, len(self.gif_paths))
                return
            self.gif_out.setText(outdir)
            remember_output_dir(outdir)
        self.gif_busy = True
        self.refresh_gif_list()
        self.gif_controls(False)
        self.gif_index = 0
        self.worker = BatchGifWorker(list(self.gif_paths),outdir,self.fps_slider.value(),
                                     self.colors_spin.value(),self.gif_extreme.isChecked(),
                                     self.gif_budget.currentData())
        self.worker.exchange = exchange
        self.worker.log_sig.connect(self.gif_log_append)
        self.worker.item.connect(self.gif_item)
        self.worker.progress_sig.connect(self.on_gif_progress)
        self.worker.summary.connect(self.gif_summary)
        self.worker.finished.connect(self.gif_finished)
        self.worker.start()

    def gif_controls(self, enabled):
        for widget in (self.btn_gif_start,self.btn_gif_open,self.gif_remove,self.gif_clear,
                       self.gif_params):
            widget.setEnabled(enabled)
        self.btn_gif_cancel.setEnabled(not enabled)

    def gif_item(self,index,status):
        self.gif_index = index
        self.gif_list.item(index).setText(f"{os.path.basename(self.gif_paths[index])}    ·    {status}")
        self.gif_list.scrollToItem(self.gif_list.item(index))
        done = status.startswith("完成") or status.startswith("仍超限")
        self.on_gif_progress(100 if done else 0,status)

    def on_gif_progress(self, pct, text):
        total = len(self.gif_paths)
        self.gif_progress.setValue((100*self.gif_index+pct)//total)
        self.gif_progress_label.setText(f"{self.gif_index+1} / {total}   ·   {text}")

    def gif_summary(self,success,over,cancelled):
        msg = ("已取消" if cancelled else "处理结束")+f" · 已导出 {success}/{len(self.gif_paths)} 个"
        if over:
            msg += f" · {over} 个仍超限，请进一步压缩"
        self.gif_progress_label.setText(msg)
        self.gif_log_append(msg)

    def gif_finished(self):
        self.gif_busy = False
        self.gif_controls(True)
        if self.gif_manual_state is not None:
            self.gif_paths, budget = self.gif_manual_state
            self.gif_manual_state = None
            self.gif_budget.setCurrentIndex(budget)
            summary = self.gif_progress_label.text()
            self.refresh_gif_list()
            if not self.gif_paths:
                self.gif_progress_label.setText(summary)

    # -------------------------------------------------------- 动画小工具 ------
    def _anim_target(self):
        """动画工具作用于左列表当前选中项；未选中取第一项。"""
        if not self.gif_paths:
            return None
        indices = {self.gif_list.row(item) for item in self.gif_list.selectedItems()}
        idx = next(iter(indices), 0)
        return self.gif_paths[min(idx, len(self.gif_paths) - 1)]

    def run_anim_tool(self, checked=False):
        if self.gif_busy or (self.worker and self.worker.isRunning()):
            return
        if self.anim_worker and self.anim_worker.isRunning():
            return
        src = self._anim_target()
        if not src:
            QMessageBox.warning(self, "动画小工具", "请先在左侧添加一个 GIF。")
            return
        outdir = self.gif_out.text().strip() or default_output_dir()
        self.gif_out.setText(outdir)
        if not os.path.isdir(outdir):
            QMessageBox.warning(self, "输出目录不存在", "请选择有效的输出目录。")
            return
        self.anim_mode.setEnabled(False)
        self.anim_factor.setEnabled(False)
        self.btn_anim_start.setEnabled(False)
        self.anim_worker = AnimToolWorker(
            src, outdir, self.anim_mode.currentData(),
            self.anim_factor.value(), self.colors_spin.value(),
            overlap=self.anim_overlap.value())
        self.anim_worker.log_sig.connect(self.gif_log_append)
        self.anim_worker.done_sig.connect(self.anim_finished)
        self.anim_worker.start()

    def anim_finished(self, out, err):
        self.anim_mode.setEnabled(True)
        self.anim_factor.setEnabled(self.anim_mode.currentData() == "speed")
        self.anim_overlap.setEnabled(self.anim_mode.currentData() == "seamless")
        self.btn_anim_start.setEnabled(bool(self.gif_paths))
        if err:
            self.gif_log_append("动画工具失败：" + err)
            return
        if out and self.anim_mode.currentData() == "extract" and os.path.isdir(out):
            QDesktopServices.openUrl(QUrl.fromLocalFile(out))

    def cancel_anim_tool(self):
        if self.anim_worker and self.anim_worker.isRunning():
            self.anim_worker.cancel()
        if self.merge_worker and self.merge_worker.isRunning():
            self.merge_worker.cancel()

    # -------------------------------------------------------- 动画合并 ------
    _MERGE_EXTS = (".gif", ".png", ".jpg", ".jpeg", ".webp", ".bmp")

    def _merge_targets(self):
        """合并输入：左侧选中项，未选中取全部；按列表顺序，过滤掉视频。"""
        if not self.gif_paths:
            return []
        sel = {self.gif_list.row(item) for item in self.gif_list.selectedItems()}
        order = sorted(sel) if sel else range(len(self.gif_paths))
        return [self.gif_paths[i] for i in order
                if os.path.splitext(self.gif_paths[i])[1].lower() in self._MERGE_EXTS]

    def run_merge(self, checked=False):
        if self.gif_busy or (self.worker and self.worker.isRunning()):
            return
        if self.anim_worker and self.anim_worker.isRunning():
            return
        if self.merge_worker and self.merge_worker.isRunning():
            return
        targets = self._merge_targets()
        if len(targets) < 2:
            QMessageBox.warning(self, "动画合并", "请至少选中 2 个 GIF 或图片用于合并。")
            return
        outdir = self.gif_out.text().strip() or default_output_dir()
        self.gif_out.setText(outdir)
        if not os.path.isdir(outdir):
            QMessageBox.warning(self, "输出目录不存在", "请选择有效的输出目录。")
            return
        self.btn_merge.setEnabled(False)
        self.merge_worker = MergeWorker(targets, outdir, self.colors_spin.value())
        self.merge_worker.log_sig.connect(self.gif_log_append)
        self.merge_worker.done_sig.connect(self.merge_finished)
        self.merge_worker.start()

    def merge_finished(self, out, err):
        self.btn_merge.setEnabled(bool(self.gif_paths))
        if err:
            self.gif_log_append("动画合并失败：" + err)
            return
        if out:
            QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.dirname(out)))
