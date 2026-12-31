"""区域录屏线程：ffmpeg gdigrab 录框选区域的无声视频，可取消。

真机行为（gdigrab 抓屏、选区跟手度、录制画质）需在可见桌面验证；
本模块离线校验参数与任务编排。不碰 image 层。
调用方：ui.pages.quint_page
"""
import os

from PySide6.QtCore import QThread
from PySide6.QtCore import Signal

from wj5666619.common.net import describe
from wj5666619.media.ffmpeg.region_capture import Region
from wj5666619.media.ffmpeg.region_capture import region_record_args
from wj5666619.media.ffmpeg.run import run_ffmpeg


class RegionRecordWorker(QThread):
    """录一段区域无声视频到 output；结束后由页面交给五等分链路。"""

    progress_sig = Signal(int, str)
    done_sig = Signal(str, str)      # 输出路径, 错误文案（空串=成功）

    def __init__(self, region, output, seconds=30.0, fps=15):
        super().__init__()
        self.region = region
        self.output = str(output)
        self.seconds = seconds
        self.fps = fps
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        try:
            args = region_record_args(self.region, self.output,
                                      self.seconds, self.fps)
            self.progress_sig.emit(5, "录制中...")

            def on_progress(_line):
                self.progress_sig.emit(20, "录制中...")

            rc, err = run_ffmpeg(args, lambda: self._cancelled, on_progress)
            if self._cancelled:
                raise RuntimeError("已取消")
            if rc != 0:
                raise RuntimeError("区域录屏失败：" + err[-300:])
            if not os.path.exists(self.output) or os.path.getsize(self.output) <= 0:
                raise RuntimeError("录制文件为空，请重新框选区域。")
            self.progress_sig.emit(100, "录制完成")
            self.done_sig.emit(self.output, "")
        except Exception as e:
            self.done_sig.emit("", describe(e))
