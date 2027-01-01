"""视频动效后台线程：倒放 / 变速 / 淡入淡出 / 推拉缩放，纯 ffmpeg 转码。

不负责：不构造滤镜参数（见 media.ffmpeg.effects）、不碰控件。
调用方：ui.widgets.video_effect_tool。
"""

import os

from PySide6.QtCore import QThread
from PySide6.QtCore import Signal

from wj5666619.common.format import human_size
from wj5666619.common.net import describe
from wj5666619.common.paths import unique_path
from wj5666619.media.ffmpeg import effects
from wj5666619.media.ffmpeg.probe import probe_media
from wj5666619.media.ffmpeg.run import parse_progress
from wj5666619.media.ffmpeg.run import run_ffmpeg


SUFFIX = {
    "reverse": "rev",
    "speed": "speed",
    "fade": "fade",
    "zoom": "zoom",
    "flip_h": "flip_h",
    "flip_v": "flip_v",
    "rotate": "rot",
    "xfade": "xfade",
}


class VideoEffectWorker(QThread):
    """单段视频转一条动效成片，可取消，进度上报。"""

    log_sig = Signal(str)
    progress_sig = Signal(int, str)
    done_sig = Signal(str, str)

    def __init__(self, src, outdir, mode, fmt="mp4", *, factor=1.0,
                 fade_in=True, fade_out=True, in_dur=0.5, out_dur=0.5,
                 zoom_dir="in", zoom=1.5, angle=0.0,
                 src_b="", transition="fade", xfade_dur=0.5):
        super().__init__()
        self.src_path = src
        self.outdir = outdir
        self.mode = mode
        self.fmt = fmt
        self.factor = factor
        self.fade_in = fade_in
        self.fade_out = fade_out
        self.in_dur = in_dur
        self.out_dur = out_dur
        self.zoom_dir = zoom_dir
        self.zoom = zoom
        self.angle = angle
        self.src_b = src_b
        self.transition = transition
        self.xfade_dur = xfade_dur
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        try:
            w, h, duration = probe_media(self.src_path)
            stem = os.path.splitext(os.path.basename(self.src_path))[0] or "video"
            out = unique_path(os.path.join(
                self.outdir, f"{stem}_{SUFFIX[self.mode]}.{self.fmt}"))

            if self.mode == "reverse":
                args = effects.reverse_args(self.src_path, out, self.fmt)
            elif self.mode == "speed":
                args = effects.speed_args(self.src_path, out, self.factor, self.fmt)
            elif self.mode == "fade":
                args = effects.fade_args(
                    self.src_path, out,
                    fade_in=self.fade_in, fade_out=self.fade_out,
                    in_dur=self.in_dur, out_dur=self.out_dur,
                    duration=duration, fmt=self.fmt)
            elif self.mode == "flip_h":
                args = effects.flip_args(self.src_path, out, "h", self.fmt)
            elif self.mode == "flip_v":
                args = effects.flip_args(self.src_path, out, "v", self.fmt)
            elif self.mode == "rotate":
                args = effects.rotate_args(self.src_path, out, self.angle, self.fmt)
            elif self.mode == "xfade":
                if not self.src_b:
                    raise ValueError("转场需要选择第二段视频")
                offset = max(0.0, duration - float(self.xfade_dur))
                args = effects.xfade_args(
                    self.src_path, self.src_b, out,
                    transition=self.transition, offset=offset,
                    duration=self.xfade_dur, fmt=self.fmt)
            else:
                args = effects.zoom_args(
                    self.src_path, out, self.zoom_dir, self.zoom, w, h, self.fmt)

            def on_progress(line):
                us, _ = parse_progress(line)
                if us is None or duration <= 0:
                    return
                pct = min(100, int(us / 1_000_000 / duration * 100))
                self.progress_sig.emit(pct, "处理中")

            self.log_sig.emit("转码 " + os.path.basename(out) + " ...")
            rc, err = run_ffmpeg(args, lambda: self._cancelled, on_progress)
            if self._cancelled:
                raise RuntimeError("已取消")
            if rc != 0:
                raise RuntimeError("转码失败：" + err)
            self.log_sig.emit(f"  完成 ({human_size(os.path.getsize(out))})")
            self.done_sig.emit(out, "")
        except Exception as e:
            self.done_sig.emit("", describe(e))
