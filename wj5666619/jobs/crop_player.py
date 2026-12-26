"""High resolution crop preview. Keep only a short queue of decoded frames."""

import subprocess
from queue import Empty, Full, Queue

from PySide6.QtCore import QObject, QThread, QTimer, Qt, Signal
from PySide6.QtGui import QImage

from wj5666619.common.net import describe
from wj5666619.common.proc import NW
from wj5666619.media.ffmpeg.locate import ffmpeg_path
from wj5666619.media.image.gif import is_dynamic_file


class CropStream(QThread):
    failed = Signal(str)

    def __init__(self, path, size):
        super().__init__()
        self.path = path
        self.size = size
        self.frames = Queue(maxsize=3)
        self.proc = None

    def stop(self):
        self.requestInterruption()
        proc = self.proc
        if proc and proc.poll() is None:
            proc.kill()
        self.wait()

    def run(self):
        w, h = self.size
        cmd = [
            ffmpeg_path(),
            "-hide_banner",
            "-loglevel",
            "error",
            "-nostdin",
            "-stream_loop",
            "-1",
            "-i",
            self.path,
            "-an",
            "-sn",
            "-vf",
            f"fps=24,scale={w}:{h}:flags=lanczos",
            "-pix_fmt",
            "bgra",
            "-f",
            "rawvideo",
            "pipe:1",
        ]
        try:
            with subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, **NW
            ) as proc:
                self.proc = proc
                try:
                    while not self.isInterruptionRequested():
                        data = proc.stdout.read(w * h * 4)
                        if len(data) != w * h * 4:
                            if not self.isInterruptionRequested():
                                self.failed.emit("动态预览已停止，保留当前画面")
                            break
                        while not self.isInterruptionRequested():
                            try:
                                self.frames.put(data, timeout=0.05)
                                break
                            except Full:
                                continue
                finally:
                    if proc.poll() is None:
                        proc.kill()
        except OSError as exc:
            if not self.isInterruptionRequested():
                self.failed.emit(describe(exc))


class CropPlayer(QObject):
    def __init__(self, widget, log):
        super().__init__(widget)
        self.widget = widget
        self.log = log
        self.worker = None
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(self.tick)

    def play(self, path, first_frame, logical_size):
        self.stop()
        self.widget.set_image(first_frame, logical_size=logical_size)
        if not is_dynamic_file(path):
            return
        w, h = first_frame.size
        # Keep standard Steam backgrounds native, bound unusually large sources.
        ratio = min(1.0, 3840 / max(w, h), (3840 * 2160 / (w * h)) ** 0.5)
        size = (max(1, round(w * ratio)), max(1, round(h * ratio)))
        self.worker = CropStream(path, size)
        self.worker.failed.connect(self.log)
        self.worker.start()
        self.timer.start(round(1000 / 24))

    def tick(self):
        if not self.widget.isVisible() or not self.worker:
            return
        try:
            data = self.worker.frames.get_nowait()
        except Empty:
            if self.worker.isFinished():
                self.timer.stop()
            return
        w, h = self.worker.size
        frame = QImage(data, w, h, w * 4, QImage.Format_ARGB32)
        self.widget.set_video_frame(frame)

    def stop(self):
        self.timer.stop()
        if self.worker:
            self.worker.stop()
            self.worker = None
