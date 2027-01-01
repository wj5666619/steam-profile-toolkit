"""视频动效工具：倒放 / 变速 / 淡入淡出 / 推拉缩放，后台 ffmpeg 转码。

滤镜参数在 media.ffmpeg.effects，线程在 jobs.video_effect_job；
调用方：ui.pages.guide_page（作图坊菜单入口）。
"""

import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from wj5666619.common.net import describe
from wj5666619.jobs.video_effect_job import VideoEffectWorker
from wj5666619.media.ffmpeg.probe import extract_frame, probe_media
from wj5666619.ui.paths import remember_output_dir, saved_output_dir
from wj5666619.ui.widgets.empty_state import empty_label


VIDEO_EXTS = "视频 (*.mp4 *.webm *.mov *.gif *.avi *.mkv)"


class VideoEffectToolWidget(QWidget):
    """选视频 → 选动效与参数 → 后台转码导出成片。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)

        left = QGroupBox("视频动效")
        ll = QVBoxLayout(left)

        ll.addWidget(QLabel("动效"))
        self.mode_combo = QComboBox()
        self.mode_combo.addItem("纯倒放（帧序反转）", "reverse")
        self.mode_combo.addItem("变速（快放 / 慢放）", "speed")
        self.mode_combo.addItem("淡入淡出", "fade")
        self.mode_combo.addItem("推拉缩放（运镜）", "zoom")
        self.mode_combo.addItem("水平镜像（左右翻转）", "flip_h")
        self.mode_combo.addItem("垂直镜像（上下翻转）", "flip_v")
        self.mode_combo.addItem("倾斜旋转", "rotate")
        self.mode_combo.addItem("两段转场（淡化衔接）", "xfade")
        ll.addWidget(self.mode_combo)

        # 变速
        speed_row = QHBoxLayout()
        speed_row.addWidget(QLabel("倍速"))
        self.factor_spin = QDoubleSpinBox()
        self.factor_spin.setRange(0.25, 4.0)
        self.factor_spin.setSingleStep(0.25)
        self.factor_spin.setValue(1.0)
        self.factor_spin.setSuffix(" ×")
        speed_row.addWidget(self.factor_spin)
        ll.addLayout(speed_row)

        # 淡入淡出
        self.fade_in_chk = QCheckBox("淡入")
        self.fade_in_chk.setChecked(True)
        self.fade_out_chk = QCheckBox("淡出")
        self.fade_out_chk.setChecked(True)
        fade_row = QHBoxLayout()
        fade_row.addWidget(self.fade_in_chk)
        fade_row.addWidget(self.fade_out_chk)
        ll.addLayout(fade_row)
        dur_row = QHBoxLayout()
        dur_row.addWidget(QLabel("淡入时长"))
        self.in_dur_spin = QDoubleSpinBox()
        self.in_dur_spin.setRange(0.1, 5.0)
        self.in_dur_spin.setSingleStep(0.1)
        self.in_dur_spin.setValue(0.5)
        self.in_dur_spin.setSuffix(" s")
        dur_row.addWidget(self.in_dur_spin)
        dur_row.addWidget(QLabel("淡出时长"))
        self.out_dur_spin = QDoubleSpinBox()
        self.out_dur_spin.setRange(0.1, 5.0)
        self.out_dur_spin.setSingleStep(0.1)
        self.out_dur_spin.setValue(0.5)
        self.out_dur_spin.setSuffix(" s")
        dur_row.addWidget(self.out_dur_spin)
        ll.addLayout(dur_row)

        # 推拉缩放
        zoom_row = QHBoxLayout()
        zoom_row.addWidget(QLabel("方向"))
        self.zoom_dir_combo = QComboBox()
        self.zoom_dir_combo.addItem("缓慢放大", "in")
        self.zoom_dir_combo.addItem("缓慢缩小", "out")
        zoom_row.addWidget(self.zoom_dir_combo)
        ll.addLayout(zoom_row)
        zoom_row2 = QHBoxLayout()
        zoom_row2.addWidget(QLabel("幅度"))
        self.zoom_slider = QSlider(Qt.Horizontal)
        self.zoom_slider.setRange(110, 200)
        self.zoom_slider.setValue(150)
        self.zoom_label = QLabel("1.50")
        self.zoom_label.setMinimumWidth(36)
        self.zoom_slider.valueChanged.connect(
            lambda v: self.zoom_label.setText(f"{v / 100:.2f}"))
        zoom_row2.addWidget(self.zoom_slider)
        zoom_row2.addWidget(self.zoom_label)
        ll.addLayout(zoom_row2)

        rot_row = QHBoxLayout()
        rot_row.addWidget(QLabel("角度"))
        self.rot_slider = QSlider(Qt.Horizontal)
        self.rot_slider.setRange(-45, 45)
        self.rot_slider.setValue(10)
        self.rot_label = QLabel("10°")
        self.rot_label.setMinimumWidth(36)
        self.rot_slider.valueChanged.connect(
            lambda v: self.rot_label.setText(f"{v}°"))
        rot_row.addWidget(self.rot_slider)
        rot_row.addWidget(self.rot_label)
        ll.addLayout(rot_row)

        # 两段转场
        self.btn_open_b = QPushButton("选择第二段视频")
        self.btn_open_b.clicked.connect(self._open_b)
        ll.addWidget(self.btn_open_b)
        xfade_row = QHBoxLayout()
        xfade_row.addWidget(QLabel("转场"))
        self.transition_combo = QComboBox()
        for name, key in (("淡化", "fade"), ("左擦除", "wipeleft"),
                          ("右擦除", "wiperight"), ("左滑", "slideleft"),
                          ("右滑", "slideright"), ("圆形裁切", "circlecrop"),
                          ("溶解", "dissolve"), ("缩放", "zoom"),
                          ("黑场过渡", "fadeblack")):
            self.transition_combo.addItem(name, key)
        xfade_row.addWidget(self.transition_combo)
        xfade_row.addWidget(QLabel("时长"))
        self.xfade_dur_spin = QDoubleSpinBox()
        self.xfade_dur_spin.setRange(0.1, 5.0)
        self.xfade_dur_spin.setSingleStep(0.1)
        self.xfade_dur_spin.setValue(0.5)
        self.xfade_dur_spin.setSuffix(" s")
        xfade_row.addWidget(self.xfade_dur_spin)
        ll.addLayout(xfade_row)

        ll.addWidget(QLabel("输出格式"))
        self.fmt_combo = QComboBox()
        self.fmt_combo.addItem("MP4", "mp4")
        self.fmt_combo.addItem("WebM", "webm")
        self.fmt_combo.addItem("GIF", "gif")
        ll.addWidget(self.fmt_combo)

        self.btn_open = QPushButton("选择视频")
        self.btn_open.clicked.connect(self._open)
        ll.addWidget(self.btn_open)
        self.btn_start = QPushButton("开始处理")
        self.btn_start.setProperty("role", "primary")
        self.btn_start.clicked.connect(self._start)
        ll.addWidget(self.btn_start)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        ll.addWidget(self.progress)
        self.log_label = QLabel("")
        self.log_label.setWordWrap(True)
        self.log_label.setStyleSheet("color:#888; font-size:9pt;")
        ll.addWidget(self.log_label)
        ll.addStretch(1)
        root.addWidget(left, 1)

        right = QGroupBox("预览")
        rl = QVBoxLayout(right)
        self.preview = empty_label("暂无视频", "选择或拖入视频后在此预览")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(280, 280)
        rl.addWidget(self.preview, 1)
        root.addWidget(right, 2)

        self._src = ""
        self._src_b = ""
        self._duration = 0.0
        self.worker = None
        self.mode_combo.currentIndexChanged.connect(self._on_mode)
        self._on_mode()

    def _on_mode(self):
        mode = self.mode_combo.currentData()
        self.factor_spin.setEnabled(mode == "speed")
        self.fade_in_chk.setEnabled(mode == "fade")
        self.fade_out_chk.setEnabled(mode == "fade")
        self.in_dur_spin.setEnabled(mode == "fade")
        self.out_dur_spin.setEnabled(mode == "fade")
        self.zoom_dir_combo.setEnabled(mode == "zoom")
        self.zoom_slider.setEnabled(mode == "zoom")
        self.rot_slider.setEnabled(mode == "rotate")
        self.btn_open_b.setEnabled(mode == "xfade")
        self.transition_combo.setEnabled(mode == "xfade")
        self.xfade_dur_spin.setEnabled(mode == "xfade")

    def _open(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择视频", "", VIDEO_EXTS)
        if not path:
            return
        try:
            _w, _h, duration = probe_media(path)
            self._duration = duration
            frame = extract_frame(path)
        except Exception as error:
            QMessageBox.warning(self, "打开失败", describe(error))
            return
        self._src = path
        self.log_label.setText(os.path.basename(path))
        qimg = QImage(frame.tobytes(), frame.width, frame.height,
                      frame.width * 4, QImage.Format_RGBA8888).copy()
        pix = QPixmap.fromImage(qimg).scaled(
            280, 280, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.preview.setPixmap(pix)
        self.progress.setValue(0)

    def _open_b(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择第二段视频", "", VIDEO_EXTS)
        if not path:
            return
        self._src_b = path
        self.btn_open_b.setText("第二段：" + os.path.basename(path))

    def _start(self):
        if self.worker and self.worker.isRunning():
            return
        if not self._src:
            QMessageBox.warning(self, "处理失败", "请先选择视频。")
            return
        outdir = saved_output_dir()
        fmt = self.fmt_combo.currentData()
        mode = self.mode_combo.currentData()
        self.btn_start.setEnabled(False)
        self.progress.setValue(0)
        self.log_label.setText("准备转码…")

        self.worker = VideoEffectWorker(
            self._src, outdir, mode, fmt,
            factor=self.factor_spin.value(),
            fade_in=self.fade_in_chk.isChecked(),
            fade_out=self.fade_out_chk.isChecked(),
            in_dur=self.in_dur_spin.value(),
            out_dur=self.out_dur_spin.value(),
            zoom_dir=self.zoom_dir_combo.currentData(),
            zoom=self.zoom_slider.value() / 100.0,
            angle=self.rot_slider.value(),
            src_b=self._src_b,
            transition=self.transition_combo.currentData(),
            xfade_dur=self.xfade_dur_spin.value())
        self.worker.log_sig.connect(self.log_label.setText)
        self.worker.progress_sig.connect(
            lambda pct, _: self.progress.setValue(pct))
        self.worker.done_sig.connect(self._finished)
        self.worker.start()

    def _finished(self, out, err):
        self.btn_start.setEnabled(True)
        if err:
            self.log_label.setText("失败：" + err)
            QMessageBox.warning(self, "处理失败", err)
            return
        if not out:
            return
        remember_output_dir(os.path.dirname(out))
        self.progress.setValue(100)
        self.log_label.setText("已保存：" + os.path.basename(out))
        from wj5666619.common import export_history
        label = {
            "reverse": "视频倒放",
            "speed": "视频变速",
            "fade": "淡入淡出",
            "zoom": "推拉缩放",
            "flip_h": "水平镜像",
            "flip_v": "垂直镜像",
            "rotate": "倾斜旋转",
            "xfade": "两段转场",
        }.get(self.mode_combo.currentData(), "视频动效")
        export_history.record(self.fmt_combo.currentData().upper(), label, out)
        QMessageBox.information(self, "处理完成", "成片已保存。")
