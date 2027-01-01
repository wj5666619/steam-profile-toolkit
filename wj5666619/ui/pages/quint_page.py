"""wj5666619/ui/pages/quint_page.py"""

import os

from PIL import Image
from PySide6.QtCore import QTimer
from PySide6.QtCore import Qt
from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QFileDialog
from PySide6.QtWidgets import QGridLayout
from PySide6.QtWidgets import QGroupBox
from PySide6.QtWidgets import QHBoxLayout
from PySide6.QtWidgets import QLabel
from PySide6.QtWidgets import QLineEdit
from PySide6.QtWidgets import QMessageBox
from PySide6.QtWidgets import QProgressBar
from PySide6.QtWidgets import QPushButton
from PySide6.QtWidgets import QSlider
from PySide6.QtWidgets import QTextEdit
from PySide6.QtWidgets import QVBoxLayout
from PySide6.QtWidgets import QWidget

from wj5666619.common.format import fmt_time
from wj5666619.common.format import human_size
from wj5666619.common.net import describe
from wj5666619.common import i18n
from wj5666619.common.paths import unique_batch, unique_path
from wj5666619.media.geometry import QUINT_COUNT
from wj5666619.media.image.quint import quint_package_zip
from wj5666619.jobs.preview_jobs import SeekFrameWorker
from wj5666619.jobs.preview_jobs import ThumbWorker
from wj5666619.jobs.quint_job import QuintWorker
from wj5666619.media.ffmpeg.probe import extract_frame
from wj5666619.media.ffmpeg.probe import probe_media
from wj5666619.media.geometry import QUINT_DEFAULT_VIEW
from wj5666619.media.geometry import QUINT_H
from wj5666619.media.geometry import QUINT_MAX_DURATION
from wj5666619.media.geometry import QUINT_W
from wj5666619.media.geometry import quint_normalize_view
from wj5666619.media.image.gif import gif_duration_seconds
from wj5666619.media.image.gif import is_dynamic_file
from wj5666619.media.ffmpeg.region_capture import Region
from wj5666619.jobs.region_record import RegionRecordWorker
from wj5666619.ui.widgets.fps import add_fps_controls
from wj5666619.ui.paths import default_output_dir, saved_output_dir, remember_output_dir, resolve_output_dir
from wj5666619.ui.widgets.page_header import make_page_header
from wj5666619.ui.widgets.quint_preview import QuintPreviewWidget
from wj5666619.ui.widgets.region_picker import RegionPicker
from wj5666619.ui.widgets.timeline import TimelineWidget


class QuintPageMixin:
    """五等分页。

    不负责：不生成产物，产物交给 jobs
    """

    def _build_quint_page(self):
        """模块三：切割五等分（五个并排 Steam 展柜）。"""
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.addWidget(make_page_header(
            i18n.t("tab.quint"), "把长背景切成五个并排展柜面板，导出成套素材。"))

        main_row = QHBoxLayout()
        left_g = QGroupBox("五等分预览")
        lv = QVBoxLayout(left_g)
        lv.setContentsMargins(6, 6, 6, 6)
        self.quint_preview = QuintPreviewWidget()
        # 控件限宽 520 + 居中对齐：既能收窄又不会被两侧 stretch 挤成最小尺寸。
        # 上下 stretch 让它在预览区垂直居中，不再顶天立地撑满整栏。
        lv.addStretch()
        lv.addWidget(self.quint_preview, 0, Qt.AlignCenter)
        lv.addStretch()
        file_row = QHBoxLayout()
        self.btn_quint_open = QPushButton("选择视频 / GIF / 图片...")
        self.btn_quint_open.clicked.connect(self.choose_quint_file)
        self.btn_quint_record = QPushButton("区域录屏（≤30 秒无声视频）")
        self.btn_quint_record.clicked.connect(self.choose_region_record)
        self.btn_quint_clear = QPushButton("清空素材")
        self.btn_quint_clear.clicked.connect(self.clear_quint_source)
        file_row.addWidget(self.btn_quint_open)
        file_row.addWidget(self.btn_quint_record)
        file_row.addWidget(self.btn_quint_clear)
        lv.addLayout(file_row)
        self.quint_info = QLabel("未选择文件（视频 / GIF 限 30 秒内）")
        self.quint_info.setWordWrap(True)
        self.quint_info.setStyleSheet("color:#666;")
        lv.addWidget(self.quint_info)

        # ---- 片段选择轨道 ----
        self.timeline = TimelineWidget()
        lv.addWidget(self.timeline)
        seg_row = QHBoxLayout()
        self.btn_mark_in = QPushButton("〖 打入点")
        self.btn_mark_out = QPushButton("打出点 〗")
        self.btn_seg_play = QPushButton("▶ 播放选区")
        self.btn_seg_stop = QPushButton("■ 停止")
        for b in (self.btn_mark_in, self.btn_mark_out, self.btn_seg_play, self.btn_seg_stop):
            b.setEnabled(False)
            seg_row.addWidget(b)
        self.btn_mark_in.clicked.connect(self.mark_in)
        self.btn_mark_out.clicked.connect(self.mark_out)
        self.btn_seg_play.clicked.connect(self.play_selection)
        self.btn_seg_stop.clicked.connect(self.stop_selection)
        lv.addLayout(seg_row)
        self.seg_label = QLabel("选中片段：全部")
        self.seg_label.setStyleSheet("color:#4fc3f7; font-weight:bold;")
        self.seg_label.setWordWrap(True)
        lv.addWidget(self.seg_label)
        main_row.addWidget(left_g, 1)

        right_g = QGroupBox("设置")
        right_g.setFixedWidth(300)
        rv = QVBoxLayout(right_g)

        hint = QLabel("默认等比铺满 770×449 画布，切成 5 段\n"
                      "每段 150×449，段间 5px 黑缝；\n")
                      #"输出 5 个 GIF，自动压到 5MB 以内。")
        hint.setWordWrap(True)
        hint.setStyleSheet("color:#8fa8bd;")
        rv.addWidget(hint)

        # ---- 手动取景：预览可直接拖拽，这里给精确滑块 ----
        self.quint_view = QUINT_DEFAULT_VIEW
        view_g = QGroupBox("手动取景（可拖拽预览）")
        vg = QGridLayout(view_g)
        vg.setContentsMargins(6, 6, 6, 6)
        vg.setHorizontalSpacing(6)
        vg.setVerticalSpacing(2)

        def add_row(row, title, lo, hi, initial, width=46):
            lab = QLabel(title)
            sld = QSlider(Qt.Horizontal)
            sld.setRange(lo, hi)
            sld.setValue(initial)
            val = QLabel("")
            val.setMinimumWidth(width)
            val.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            vg.addWidget(lab, row, 0)
            vg.addWidget(sld, row, 1)
            vg.addWidget(val, row, 2)
            return sld, val

        self.qv_dx, self.qv_dx_lab = add_row(0, "左右", -QUINT_W, QUINT_W, 0)
        self.qv_dy, self.qv_dy_lab = add_row(1, "上下", -QUINT_H, QUINT_H, 0)
        self.qv_zoom, self.qv_zoom_lab = add_row(2, "缩放", 20, 400, 100)
        self.qv_angle, self.qv_angle_lab = add_row(3, "旋转", -180, 180, 0)

        self.qv_reset = QPushButton("重置取景")
        self.qv_reset.clicked.connect(self.reset_quint_view)
        vg.addWidget(self.qv_reset, 4, 0, 1, 3)
        rv.addWidget(view_g)

        for sld in (self.qv_dx, self.qv_dy, self.qv_zoom, self.qv_angle):
            sld.valueChanged.connect(self._on_view_slider)
        self.quint_preview.viewChanged.connect(self._on_preview_view)
        self._update_view_labels()

        self.quint_fps = add_fps_controls(rv, "输出帧率")

        rv.addWidget(QLabel("文件名前缀"))
        self.quint_prefix = QLineEdit()
        self.quint_prefix.setText("output_gif")
        rv.addWidget(self.quint_prefix)

        rv.addWidget(QLabel("输出目录"))
        od = QHBoxLayout()
        self.quint_out = QLineEdit()
        self.quint_out.setText(saved_output_dir())
        self.quint_out.setPlaceholderText("默认：桌面/艺术作品（留空也用它）")
        od.addWidget(self.quint_out)
        btn_od = QPushButton("...")
        btn_od.setMaximumWidth(32)
        btn_od.setToolTip("选择输出目录")
        btn_od.clicked.connect(self.choose_quint_outdir)
        od.addWidget(btn_od)
        btn_open_od = QPushButton("打开")
        btn_open_od.setToolTip("在资源管理器中打开输出目录")
        btn_open_od.clicked.connect(self.open_quint_outdir)
        od.addWidget(btn_open_od)
        rv.addLayout(od)

        self.quint_progress = QProgressBar()
        self.quint_progress.setValue(0)
        rv.addWidget(self.quint_progress)
        self.quint_progress_label = QLabel("等待开始")
        self.quint_progress_label.setStyleSheet("color:#666; font-size:9pt;")
        rv.addWidget(self.quint_progress_label)

        self.btn_quint_start = QPushButton("开始切五等分")
        self.btn_quint_start.setEnabled(False)
        self.btn_quint_start.setProperty("role", "primary")
        self.btn_quint_start.clicked.connect(self.do_quint)
        rv.addWidget(self.btn_quint_start)
        self.btn_quint_cancel = QPushButton("取消")
        self.btn_quint_cancel.setEnabled(False)
        self.btn_quint_cancel.clicked.connect(self.cancel_worker)
        rv.addWidget(self.btn_quint_cancel)
        rv.addStretch()
        main_row.addWidget(right_g, 0)
        lay.addLayout(main_row, 1)

        # 上传已独立成第 4 个模块，这里只留一句引导
        #up_hint = QLabel(
            #"切好后想上传到创意工坊？点顶部「上传」按钮，把生成的文件拖进去即可。")
        #up_hint.setWordWrap(True)
        #up_hint.setStyleSheet("color:#8fa8bd; font-size:9pt;")
        #lay.addWidget(up_hint)

        self.quint_log = QTextEdit()
        self.quint_log.setReadOnly(True)
        self.quint_log.setStyleSheet(
            "QTextEdit { background:#0d1117; color:#c9d1d9; "
            "font-family:Consolas; font-size:9pt; }")
        log_g = QGroupBox("运行日志")
        log_l = QVBoxLayout(log_g)
        log_l.addWidget(self.quint_log)
        lay.addWidget(log_g)
        return page

    def quint_log_append(self, msg):
        self.quint_log.append(str(msg))

    # ------------------------------------------------------------ 五等分页 ----
    def clear_quint_source(self):
        """清空当前素材，回到未选择状态（与 GIF / 上传页的「清空」一致）。"""
        self.quint_player.stop()
        for key in ("thumb_worker", "seek_worker"):
            w = getattr(self, key, None)
            if w is not None and w.isRunning():
                w.stop()
                w.wait(400)
            setattr(self, key, None)
        self._stop_region_recorder()

        self.quint_src = None
        self.quint_is_static = True
        self.quint_duration = 0.0
        self.quint_src_w = self.quint_src_h = None

        self.quint_preview.set_image(None)
        self.timeline.reset(0, static_mode=False)
        self.reset_quint_view()

        self.quint_info.setText("未选择文件（视频 / GIF 限 30 秒内）")
        self.seg_label.setText("未选择素材")
        self.quint_progress.setValue(0)
        self.quint_progress_label.setText("等待开始")
        for b in (self.btn_mark_in, self.btn_mark_out, self.btn_seg_play, self.btn_seg_stop):
            b.setEnabled(False)
        self.btn_quint_start.setEnabled(False)
        self.quint_log_append("已清空素材。")

    def choose_quint_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择视频 / GIF / 图片", "",
            "媒体文件 (*.png *.jpg *.jpeg *.webp *.bmp *.gif *.mp4 *.webm *.mkv *.mov);;"
            "所有文件 (*.*)")
        if path:
            self.load_quint_source(path)

    def choose_quint_outdir(self):
        d = QFileDialog.getExistingDirectory(self, "选择五等分输出目录")
        if d:
            self.quint_out.setText(d)
            remember_output_dir(d)

    # ---------------------------------------------------------- 区域录屏 ------
    def choose_region_record(self):
        """框选一块桌面区域，录一段 ≤30 秒无声视频，直接进入五等分链路。"""
        if getattr(self, "region_recorder", None) and self.region_recorder.isRunning():
            QMessageBox.warning(self, "正在录制", "上一段区域录屏还在进行，请稍候。")
            return
        self._region_picker = RegionPicker(self)
        self._region_picker.regionPicked.connect(self._on_region_picked)
        self._region_picker.cancelled.connect(
            lambda: self.quint_log_append("已取消区域框选。"))
        self._region_picker.show()
        self._region_picker.raise_()
        self._region_picker.activateWindow()

    def _on_region_picked(self, x, y, w, h):
        region = Region(x, y, w, h)
        outdir = self.quint_out.text().strip() or default_output_dir()
        os.makedirs(outdir, exist_ok=True)
        output = unique_path(os.path.join(outdir, "region_record.mp4"))
        self.quint_log_append(f"开始区域录屏：{w}×{h} @ ({x},{y})，最长 30 秒。")
        self.quint_progress_label.setText("录制中...")
        self.btn_quint_record.setEnabled(False)
        self.region_recorder = RegionRecordWorker(region, output, seconds=30.0, fps=15)
        self.region_recorder.progress_sig.connect(self.on_quint_progress)
        self.region_recorder.done_sig.connect(self._on_region_recorded)
        self.region_recorder.start()

    def _on_region_recorded(self, path, err):
        self.btn_quint_record.setEnabled(True)
        if err:
            self.quint_log_append("区域录屏失败：" + err)
            QMessageBox.critical(self, "录屏失败", err)
            return
        self.quint_log_append(f"录屏完成：{os.path.basename(path)}，正在载入...")
        # 遮罩已关闭，ffmpeg 抓到的是目标区域；载入后走与选文件相同的校验/预览
        self.load_quint_source(path)

    def _stop_region_recorder(self):
        rec = getattr(self, "region_recorder", None)
        if rec is not None and rec.isRunning():
            rec.cancel()
            rec.wait(400)
        self.region_recorder = None

    def open_quint_outdir(self):
        d = resolve_output_dir(self.quint_out.text())
        if not d:
            QMessageBox.warning(self, "打开目录", "输出目录不存在或已失效，请重新选择。")
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(d))

    def reset_quint_view(self):
        self.quint_preview.set_view(QUINT_DEFAULT_VIEW, emit=True)

    def load_quint_source(self, path):
        # ★ 先探测并校验时长，通过后才动现有素材状态。
        #   这样超长文件被拒绝时，上一份素材仍原样保留，界面不会莫名清空。
        #   文件选择、拖拽两条导入路径都汇聚到这里，一处限制全覆盖。
        try:
            quint_is_static = not is_dynamic_file(path)
            if quint_is_static:
                frame = Image.open(path).convert("RGBA")
                w, h = frame.size
                duration = 0.0
                typ = "静态图片 / 单帧 GIF"
            else:
                w, h, duration = probe_media(path)
                # GIF 的 ffmpeg Duration 常显示 N/A，probe_media 会返回 0；
                # 这时用 PIL 逐帧累加兜底，防止超长 GIF 绕过限制。
                if duration <= 0 and str(path).lower().endswith(".gif"):
                    duration = gif_duration_seconds(path)
                if duration > QUINT_MAX_DURATION:
                    QMessageBox.warning(
                        self, "素材过长",
                        f"五等分只支持时长不超过 {int(QUINT_MAX_DURATION)} 秒的视频 / GIF。\n\n"
                        f"「{os.path.basename(path)}」时长 {fmt_time(duration)}，")
                    self.quint_log_append(
                        f"已拒绝：{os.path.basename(path)}"
                        f"（{fmt_time(duration)}，超过 30 秒上限）")
                    return
                frame = extract_frame(path)
                typ = "动态视频 / GIF"
        except Exception as e:
            QMessageBox.critical(self, "打不开文件", describe(e))
            return

        # 先把素材尺寸存到独立变量：下面的清理循环曾经覆盖局部变量 w，
        # 导致播放器 / 手动取景拿到 (None, h)，动态素材取景会算错。
        src_w, src_h = w, h

        # 重新导入前先停掉上一份素材的所有后台任务，避免多个线程并发占满资源
        self.quint_player.stop()
        for key in ("thumb_worker", "seek_worker"):
            old_worker = getattr(self, key, None)
            if old_worker is not None:
                try:
                    old_worker.stop()
                    if old_worker.isRunning():
                        old_worker.wait(500)
                except Exception:
                    pass
                setattr(self, key, None)
        self._stop_region_recorder()
        self.quint_is_static = quint_is_static
        self.quint_src = path
        self.quint_duration = duration
        self.quint_src_w, self.quint_src_h = src_w, src_h
        # 换素材后取景回到默认（居中铺满），避免沿用上一份素材的偏移
        self.reset_quint_view()
        self.quint_player.play(path, frame, (src_w, src_h))
        self.quint_info.setText(
            f"{os.path.basename(path)}\n{typ} · {src_w}×{src_h} · 将切成 5 段 150×449")

        # 初始化轨道：动态素材可选入出点，静态素材禁用轨道控件
        self.timeline.reset(duration, static_mode=self.quint_is_static)
        active = not self.quint_is_static
        for b in (self.btn_mark_in, self.btn_mark_out, self.btn_seg_play, self.btn_seg_stop):
            b.setEnabled(active)
        self._update_seg_label()
        if active:
            self.quint_progress_label.setText("正在生成缩略图...")
            self._start_thumbs(path, duration)
        else:
            self.quint_progress_label.setText("等待开始")

        # 输出目录不再跟随素材所在目录，保持统一的「桌面/艺术作品」。
        self.quint_progress.setValue(0)
        self.quint_log.append("=" * 58)
        self.quint_log.append(f"已加载：{path}（{typ}，{src_w}×{src_h}）")
        if active:
            self.quint_log.append(
                f"时长 {fmt_time(duration)}：可拖轨道两端手柄，或用【打入点 / 打出点】选片段。")
        self.quint_log.append("画布 770×449，段宽 150、间隔 5px，输出 5 个 GIF。")
        self.btn_quint_start.setEnabled(True)

    def do_quint(self):
        if not getattr(self, "quint_src", None):
            QMessageBox.warning(self, "还没选文件", "请先选择视频 / GIF / 图片。")
            return
        if self.worker is not None and self.worker.isRunning():
            QMessageBox.warning(self, "正在处理", "上一任务还没完成，请稍候。")
            return
        prefix = self.quint_prefix.text().strip() or "output_gif"
        if any(c in prefix for c in '<>:"/\\|?*'):
            QMessageBox.warning(self, "前缀不合法", "文件名前缀不能包含 Windows 不允许的字符。")
            return
        outdir = self.quint_out.text().strip() or default_output_dir()
        self.quint_out.setText(outdir)
        if not os.path.isdir(outdir):
            QMessageBox.warning(self, "输出目录不存在", "请选择有效的输出目录。")
            return
        # 不覆盖旧切片：5 个 GIF 整套共用同一个序号，如 output_gif_1_part1.gif
        def quint_names(i):
            p = prefix if i == 0 else f"{prefix}_{i}"
            return [os.path.join(outdir, f"{p}_part{n}.gif")
                    for n in range(1, QUINT_COUNT + 1)]

        idx, _ = unique_batch(quint_names)
        if idx:
            prefix = f"{prefix}_{idx}"
        fps = self.quint_fps.value()
        # 动态素材按轨道选区切；静态素材忽略区间
        if self.quint_is_static:
            seg_start, seg_end = 0.0, None
        else:
            seg_start = self.timeline.in_point
            seg_end = self.timeline.out_point if self.timeline.out_point < self.quint_duration - 0.01 else None
            if seg_end is not None and seg_end - seg_start < 0.1:
                QMessageBox.warning(self, "选区太短", "入点和出点之间至少要有 0.1 秒。")
                return
        self.quint_progress.setValue(0)
        self.quint_progress_label.setText("准备中...")
        self.btn_quint_start.setEnabled(False)
        self.btn_quint_cancel.setEnabled(True)
        self.worker = QuintWorker(self.quint_src, outdir, prefix, fps,
                                  self.quint_duration, self.quint_is_static,
                                  seg_start, seg_end, self.quint_view,
                                  (self.quint_src_w, self.quint_src_h))
        vx, vy, vz, va = self.quint_view
        self.quint_log_append(f"输出前缀：{prefix}")
        self.quint_log_append(
            f"取景：偏移 {vx:+.0f},{vy:+.0f} · 缩放 {vz * 100:.0f}% · 旋转 {va:+.0f}°")
        if seg_end is not None:
            self.quint_log_append(
                f"只切割选区：{fmt_time(seg_start)} - {fmt_time(seg_end)}"
                f"（时长 {fmt_time(seg_end - seg_start)}）")
        else:
            self.quint_log_append("切割整段素材（未设置出点）")
        self.worker.log_sig.connect(self.quint_log_append)
        self.worker.progress_sig.connect(self.on_quint_progress)
        self.worker.done_sig.connect(self.on_quint_done)
        self.worker.start()

    def on_quint_progress(self, pct, text):
        self.quint_progress.setValue(pct)
        self.quint_progress_label.setText(text)

    def on_quint_done(self, paths, err):
        self.btn_quint_start.setEnabled(True)
        self.btn_quint_cancel.setEnabled(False)
        if err:
            self.quint_log.append("处理失败：" + err)
            QMessageBox.critical(self, "处理失败", err)
            return
        self.quint_progress.setValue(100)
        self.quint_progress_label.setText("完成")
        for p in paths:
            self.quint_log.append(f"  {os.path.basename(p):24s} {human_size(os.path.getsize(p))}")
        zip_path = unique_path(os.path.join(
            os.path.dirname(paths[0]), f"{self.worker.prefix}.zip"))
        quint_package_zip(paths, zip_path)
        self.quint_log.append("五个 GIF 已同步生成，末字节已按 Steam 规则写入。")
        self.quint_log.append(f"已打包 ZIP：{os.path.basename(zip_path)}")
        QMessageBox.information(
            self, "切分完成",
            "已生成 5 个 GIF（每段 150×449，最高画质）：\n\n"
            + "\n".join(os.path.basename(p) for p in paths)
            + f"\n\n打包：{os.path.basename(zip_path)}"
            + f"\n\n目录：{os.path.dirname(paths[0])}")

    # ---------------------------------------------------------- 手动取景 ------
    def _update_view_labels(self):
        dx, dy, zoom, angle = self.quint_view
        self.qv_dx_lab.setText(f"{round(dx):+d}")
        self.qv_dy_lab.setText(f"{round(dy):+d}")
        self.qv_zoom_lab.setText(f"{round(zoom * 100)}%")
        self.qv_angle_lab.setText(f"{round(angle)}°")

    def _on_view_slider(self):
        self.quint_view = (float(self.qv_dx.value()), float(self.qv_dy.value()),
                           self.qv_zoom.value() / 100.0, float(self.qv_angle.value()))
        self.quint_preview.set_view(self.quint_view)
        self._update_view_labels()

    def _on_preview_view(self, view):
        # 预览上直接拖拽优先，滑块只做显示同步；blockSignals 避免回调循环
        self.quint_view = quint_normalize_view(view)
        for sld, val in ((self.qv_dx, self.quint_view[0]),
                         (self.qv_dy, self.quint_view[1]),
                         (self.qv_zoom, self.quint_view[2] * 100),
                         (self.qv_angle, self.quint_view[3])):
            sld.blockSignals(True)
            sld.setValue(int(round(val)))
            sld.blockSignals(False)
        self._update_view_labels()

    # ---------------------------------------------------------- 片段选择 ------
    def _seg_active(self):
        """当前五等分素材是否为动态且已加载。"""
        return (getattr(self, "quint_src", None) and not getattr(self, "quint_is_static", True))

    def _update_seg_label(self):
        t = self.timeline
        if not self._seg_active():
            self.seg_label.setText("选中片段：全部（静态素材无需选择）")
            return
        span = max(0.0, t.out_point - t.in_point)
        self.seg_label.setText(
            f"选中片段  {fmt_time(t.in_point)} - {fmt_time(t.out_point)}"
            f"   时长 {fmt_time(span)}")

    def _on_in_changed(self, val):
        self._update_seg_label()

    def _on_seg_play_stopped(self):
        self.btn_seg_play.setText("▶ 播放选区")

    def mark_in(self):
        if not self._seg_active():
            return
        t = self.timeline.playhead
        self.timeline.in_point = max(0.0, min(t, self.timeline.out_point - 0.1))
        self.timeline.update()
        self._update_seg_label()
        self.quint_log_append(f"打入点：{fmt_time(self.timeline.in_point)}")

    def mark_out(self):
        if not self._seg_active():
            return
        t = self.timeline.playhead
        self.timeline.out_point = min(self.timeline.duration,
                                      max(t, self.timeline.in_point + 0.1))
        self.timeline.update()
        self._update_seg_label()
        self.quint_log_append(f"打出点：{fmt_time(self.timeline.out_point)}")

    def seek_preview(self, t):
        """定位播放头并抽那一帧显示。用防抖定时器：连续触发只执行最后一次，
        避免松开手柄/快速点击时堆积多个 AV1 seek 进程。"""
        if not self._seg_active():
            return
        self._pending_seek_t = t
        if not hasattr(self, "_seek_debounce"):
            self._seek_debounce = QTimer(self)
            self._seek_debounce.setSingleShot(True)
            self._seek_debounce.timeout.connect(self._do_seek)
        self._seek_debounce.start(120)   # 120ms 防抖

    def _do_seek(self):
        t = getattr(self, "_pending_seek_t", None)
        if t is None or not self._seg_active():
            return
        w = getattr(self, "seek_worker", None)
        if w is not None and w.isRunning():
            w.stop()                     # 现在会直接 kill 掉 ffmpeg
            w.wait(400)
        w = SeekFrameWorker(self.quint_src, t)
        w.frame_ready.connect(self._on_seek_frame)
        self.seek_worker = w
        w.start()

    def _on_seek_frame(self, img):
        # 只改显示，不动播放帧序列（播放时 _tick 会继续覆盖）
        self.quint_preview.set_image(img, keep_cache=True)

    def play_selection(self):
        if not self._seg_active():
            return
        t = self.timeline
        if t.out_point - t.in_point < 0.1:
            QMessageBox.warning(self, "选区太短", "入点和出点之间至少要有 0.1 秒。")
            return
        self.btn_seg_play.setText("▶ 播放中...")
        self.quint_player.play_range(t.in_point, t.out_point)

    def stop_selection(self):
        self.quint_player.stop()
        self.btn_seg_play.setText("▶ 播放选区")

    def _start_thumbs(self, path, duration):
        w = getattr(self, "thumb_worker", None)
        if w is not None and w.isRunning():
            w.stop()
            w.wait(300)
        w = ThumbWorker(path, duration, count=40, width=160)
        w.batch.connect(self._on_thumbs)
        w.progress_sig.connect(lambda pct, msg: self.quint_progress_label.setText(msg))
        w.error_sig.connect(lambda e: self.quint_log_append("缩略图生成失败：" + e))
        self.thumb_worker = w
        w.start()

    def _on_thumbs(self, items):
        # QImage → QPixmap 必须在 GUI 主线程做；工作线程只产出 QImage
        pairs = []
        for t, img in items:
            try:
                pairs.append((t, QPixmap.fromImage(img)))
            except Exception:
                continue
        self.timeline.add_thumbs(pairs)
        self.quint_progress_label.setText("缩略图就绪")
