"""五等分任务线程。

不负责：不含取景与滤镜数学。
调用方：ui.pages.quint_page"""

import os

from PySide6.QtCore import QThread
from PySide6.QtCore import Signal

from wj5666619.common.format import human_size
from wj5666619.common.net import describe
from wj5666619.media.ffmpeg.quint_args import quint_build_args
from wj5666619.media.ffmpeg.run import parse_progress
from wj5666619.media.ffmpeg.run import run_ffmpeg
from wj5666619.media.geometry import QUINT_ATTEMPTS
from wj5666619.media.geometry import QUINT_COUNT
from wj5666619.media.geometry import QUINT_DEFAULT_VIEW
from wj5666619.media.geometry import quint_normalize_view
from wj5666619.media.geometry import quint_segments
from wj5666619.media.image.gif import quint_apply_steam_suffix
from wj5666619.media.image.gif import quint_verify
from wj5666619.media.image.quint import quint_static_split



class QuintWorker(QThread):
    """五等分：一次切 5 段 GIF，按最高画质输出，末字节 hack + 同步校验。"""
    log_sig = Signal(str)
    progress_sig = Signal(int, str)
    done_sig = Signal(list, str)

    def __init__(self, src_path, outdir, prefix, fps, duration, is_static,
                 start=0.0, end=None, view=None, src_size=None):
        super().__init__()
        self.src_path = src_path
        self.outdir = outdir
        self.prefix = prefix
        self.fps = fps
        self.duration = duration
        self.is_static = is_static
        # 手动取景：预览 / 静态 / 动态三处共用同一组参数
        self.view = quint_normalize_view(view or QUINT_DEFAULT_VIEW)
        self.src_size = src_size
        # 注意：字段绝不能叫 start/end，会覆盖 QThread.start() 方法，
        # 导致 self.worker.start() 变成调用 float → TypeError，线程根本不启动。
        self.t_start = start or 0.0
        self.t_end = end
        # 进度按选区时长算，不是整片时长
        self.clip_duration = ((end - start) if (end is not None and end > start)
                              else duration)
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def _outputs(self):
        return [os.path.join(self.outdir, f"{self.prefix}_part{i + 1}.gif")
                for i in range(QUINT_COUNT)]

    def run(self):
        paths = []
        try:
            if self.is_static:
                self.log_sig.emit("静态素材： Pillow 取一帧，切 5 段单帧 GIF ...")
                self.progress_sig.emit(30, "切分中...")
                paths = quint_static_split(self.src_path, self.outdir,
                                           self.prefix, self.view)
                if self._cancelled:
                    raise RuntimeError("已取消")
                self.progress_sig.emit(90, "校验中...")
                msize = quint_verify(paths)
                self.log_sig.emit(f"校验通过：{msize[0][0]}×{msize[0][1]}，{msize[1]} 帧")
            else:
                # 不做 5MB 自动降级：按最高画质切一次就结束，超 5MB 也照常输出。
                # 需要压到 5MB 以内时，用户拿去「压缩/转换 GIF」页自行处理。
                scale, colors, dither, bayer = QUINT_ATTEMPTS[0]
                segs = quint_segments(scale)
                paths = self._outputs()
                desc = (f"保持原始尺寸 · {colors} 色 · {dither}" if scale == 1.0
                        else f"缩放 {int(scale * 100)}% · {colors} 色 · {dither}")
                self.log_sig.emit(f"按最高画质切分：{desc}")
                args = quint_build_args(self.src_path, self.fps, scale,
                                        colors, dither, bayer, segs, paths,
                                        self.t_start, self.t_end,
                                        self.view, self.src_size)

                def on_progress(line):
                    us, _ = parse_progress(line)
                    if us is None or self.clip_duration <= 0:
                        return
                    # -ss 入点后，ffmpeg -progress 的 out_time 已相对选区起点
                    seg = min(100, int(us / 1_000_000 / self.clip_duration * 100))
                    self.progress_sig.emit(min(95, seg), f"切分中 · {seg}%")

                rc, err = run_ffmpeg(args, lambda: self._cancelled, on_progress)
                if self._cancelled:
                    raise RuntimeError("已取消")
                if rc != 0:
                    raise RuntimeError(f"ffmpeg 编码失败：{err}")
                if any(not os.path.exists(p) for p in paths):
                    raise RuntimeError("有切片未成功生成")
                biggest = max(os.path.getsize(p) for p in paths)
                self.log_sig.emit(f"切分完成：最大 {human_size(biggest)}（{desc}）")

                self.progress_sig.emit(96, "同步校验...")
                msize = quint_verify(paths)
                self.log_sig.emit(f"同步校验通过：{msize[0][0]}×{msize[0][1]}，"
                                  f"{msize[1]} 帧")

            self.progress_sig.emit(98, "写入 Steam 末字节...")
            for p in paths:
                quint_apply_steam_suffix(p)
            self.progress_sig.emit(100, "完成")
            self.done_sig.emit(paths, "")
        except Exception as e:
            self.done_sig.emit([], describe(e))
