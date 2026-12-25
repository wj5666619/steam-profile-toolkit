"""预览播放器（QTimer 驱动）。

不负责：不是线程。
调用方：ui.widgets.timeline"""

from PySide6.QtCore import QObject
from PySide6.QtCore import QTimer
from PySide6.QtCore import Signal

from wj5666619.jobs.preview_jobs import PreviewFramesWorker
from wj5666619.media.image.gif import is_dynamic_file



class PreviewPlayer(QObject):
    """用 QTimer 驱动预览窗播放帧序列。
    - loop=True（背景切割页）：循环播放全片抽帧。
    - loop=False（五等分页）：按入出点抽帧，播到末尾自动停，再点从头播。
    """

    posChanged = Signal(float)     # 当前帧对应时间（驱动播放头）
    stopped = Signal()

    def __init__(self, widget, loop=True):
        super().__init__()
        self.widget = widget
        self.loop = loop
        self.timer = QTimer()
        self.timer.timeout.connect(self._tick)
        self.frames = []
        self.times = []
        self.idx = 0
        self.worker = None
        self.path = ""
        self.logical_size = (0, 0)
        self.playing = False
        self.all_frames = []      # 导入时抽好的全片帧缓存，播放选区直接复用（零解码）
        self.all_times = []

    def play(self, path, first_frame, logical_size):
        """立即显示首帧；动态素材后台抽帧后开始播放。"""
        self.stop()
        self.path = path
        self.logical_size = logical_size
        self.all_frames = []
        self.all_times = []
        self.widget.set_image(first_frame, logical_size=logical_size)
        if not is_dynamic_file(path):
            return
        self.worker = PreviewFramesWorker(path)
        self.worker.frames_ready.connect(self._on_frames)
        self.worker.start()

    def play_range(self, start, end):
        """五等分专用：播放 [start,end] 区间。优先从导入时抽好的全片缓存按时间过滤，
        零 ffmpeg 解码（AV1 每次 -ss seek 要几秒，不能点一次播放就解码一次）。"""
        if not self.path:
            return
        self.stop()
        # 从缓存筛选落在选区内的帧
        if self.all_frames and self.all_times:
            picked = [(fr, t) for fr, t in zip(self.all_frames, self.all_times)
                      if start - 0.001 <= t <= end + 0.001]
            if picked:
                self.frames = [x[0] for x in picked]
                self.times = [x[1] for x in picked]
            else:
                # 选区比帧间隔还窄：取最接近入点的一帧
                nearest = min(range(len(self.all_times)),
                              key=lambda i: abs(self.all_times[i] - start))
                self.frames = [self.all_frames[nearest]]
                self.times = [self.all_times[nearest]]
            self.idx = 0
            self.playing = True
            self.widget.set_image(self.frames[0], keep_cache=True)
            self._emit_pos()
            if len(self.frames) > 1:
                self.timer.start(100)   # 全片帧按 10fps 抽的，播放也用 100ms
            return
        # 缓存不可用（如刚导入还没抽完）才回退到实时抽帧
        if is_dynamic_file(self.path):
            self.worker = PreviewFramesWorker(self.path, start=start, end=end)
            self.worker.frames_ready.connect(self._on_frames)
            self.worker.start()

    def _on_frames(self, frames, delay, times=None):
        if not frames:
            return
        # 全片抽帧（play 调用）时保存缓存，供选区播放复用
        if self.worker is not None and getattr(self.worker, "t_end", None) is None:
            self.all_frames = list(frames)
            self.all_times = list(times) if times else []
        self.frames = frames
        self.times = list(times) if times else []
        self.idx = 0
        self.playing = True
        self.widget.set_image(frames[0], keep_cache=True)
        self._emit_pos()
        self.timer.start(max(30, delay))

    def _emit_pos(self):
        t = self.times[self.idx] if self.idx < len(self.times) else 0.0
        self.posChanged.emit(t)

    def _tick(self):
        if not self.frames:
            return
        if self.idx + 1 >= len(self.frames):
            if self.loop:
                self.idx = 0
            else:
                # 播到出点：停在最后一帧并停止
                self.idx = len(self.frames) - 1
                self.timer.stop()
                self.playing = False
                self._emit_pos()
                self.stopped.emit()
                return
        else:
            self.idx += 1
        self.widget.set_image(self.frames[self.idx], keep_cache=True)
        self._emit_pos()

    def stop(self):
        self.timer.stop()
        self.frames = []
        self.times = []
        self.idx = 0
        self.playing = False
        w = self.worker
        if w is not None:
            w.stop()
            if w.isRunning():
                w.wait(400)
        self.worker = None
