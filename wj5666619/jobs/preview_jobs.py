"""抽帧、缩略图、单帧定位三个预览任务。

不负责：不做播放。
调用方：ui.widgets"""

import io
import os
import subprocess

from PIL import Image
from PySide6.QtCore import QThread
from PySide6.QtCore import Signal
from PySide6.QtGui import QImage

from wj5666619.common.net import describe
from wj5666619.common.proc import NW
from wj5666619.media.ffmpeg.locate import ffmpeg_path
from wj5666619.media.ffmpeg.probe import probe_media



# ---------------------------------------------------------------- 动态预览 ----
class PreviewFramesWorker(QThread):
    """后台把 GIF / 视频抽成低分辨率帧序列，供预览窗播放（不卡界面）。
    支持 start/end 区间（五等分选区播放）：视频用 -ss/-t，GIF 按时间挑帧。"""
    frames_ready = Signal(list, int, list)  # (PIL.Image 列表, 每帧毫秒, 每帧时间秒)
    error_sig = Signal(str)

    def __init__(self, path, target_w=640, max_frames=60, start=0.0, end=None):
        super().__init__()
        self.path = path
        self.target_w = target_w
        self.max_frames = max_frames
        self.t_start = start or 0.0   # 注意：不能叫 start，会覆盖 QThread.start()
        self.t_end = end
        self._abort = False
        self._proc = None

    def stop(self):
        self._abort = True
        p = self._proc
        if p is not None and p.poll() is None:
            try:
                p.kill()
            except Exception:
                pass

    def run(self):
        try:
            ext = os.path.splitext(self.path)[1].lower()
            times = []
            if ext == ".gif":
                frames, durations, times = [], [], []
                with Image.open(self.path) as im:
                    n = getattr(im, "n_frames", 1)
                    t_cursor = 0.0
                    for i in range(n):
                        if self._abort:
                            return
                        im.seek(i)
                        dur = int(im.info.get("duration", 100) or 100)
                        # 只挑落在选区内的帧
                        t = t_cursor / 1000.0
                        t_cursor += dur
                        if self.t_end is not None and t > self.t_end + 0.001:
                            break
                        if t < self.t_start - 0.001:
                            continue
                        if len(frames) >= self.max_frames:
                            break
                        fr = im.convert("RGBA")
                        if fr.width > self.target_w:
                            h = max(2, int(fr.height * self.target_w / fr.width))
                            fr = fr.resize((self.target_w, h))
                        frames.append(fr.copy())
                        durations.append(dur)
                        times.append(t)
                delay = max(30, min(300, int(sum(durations) / max(1, len(durations)))))
            else:
                w, h, duration = probe_media(self.path)
                tw = min(self.target_w, w)
                th = max(2, int(h * tw / w))
                th += th % 2  # ffmpeg 要求偶数
                head = []
                if self.t_start > 0:
                    head += ["-ss", f"{self.t_start:.3f}"]
                head += ["-i", self.path]
                if self.t_end is not None and self.t_end > self.t_start:
                    head += ["-t", f"{self.t_end - self.t_start:.3f}"]
                # 动态 fps：让 max_frames 帧均匀铺满整片（而不是固定 10fps 只抽前 6 秒）。
                # 选区播放用它按时间过滤，必须覆盖全片任意位置。
                span = (self.t_end - self.t_start) if (self.t_end is not None) else (duration or 1.0)
                span = max(0.1, span)
                fps = min(30.0, max(1.0, self.max_frames / span))
                step = 1.0 / fps
                cmd = ([ffmpeg_path(), "-hide_banner", "-loglevel", "error"] + head +
                       ["-vf", f"fps={fps:.6f},scale={tw}:{th}",
                        "-frames:v", str(self.max_frames),
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"])
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                                        stderr=subprocess.PIPE, **NW)
                self._proc = proc
                frame_bytes = tw * th * 3
                frames = []
                try:
                    while len(frames) < self.max_frames:
                        if self._abort:
                            break
                        chunk = proc.stdout.read(frame_bytes)
                        if not chunk or len(chunk) < frame_bytes:
                            break
                        frames.append(Image.frombytes("RGB", (tw, th), chunk).convert("RGBA"))
                        times.append(self.t_start + len(frames) * step)
                finally:
                    if self._abort:
                        proc.kill()
                    try:
                        proc.stdout.close()
                        proc.stderr.close()
                    except Exception:
                        pass
                    proc.wait()
                    self._proc = None
                delay = 100  # fps=10
            if frames and not self._abort:
                self.frames_ready.emit(frames, delay, times)
        except Exception as e:
            self.error_sig.emit(describe(e))




class ThumbWorker(QThread):
    """后台均匀抽取轨道缩略图。

    三个关键约束：
    1. 绝不在工作线程创建 QPixmap —— Qt 只允许 GUI 线程用 QPixmap，否则闪退。
       这里只产出 QImage（纯数据、线程安全），主线程 _on_thumbs 再转 QPixmap。
    2. 视频必须「一次顺序解码」出全部缩略图，绝不能逐个 -ss seek。
       实测 AV1/WebM 逐个 seek 越往后越慢（0.3s→3.3s），40 张要 71 秒、
       CPU 满载导致卡死闪退；而一次顺序解码只要 3.5 秒（快 20 倍）。
       H.264 两者都快，但顺序解码对任何编码都稳。
    3. 用管道把 PNG 一次性读进内存再切分，不落临时文件；Popen 可随时 kill。
    """
    batch = Signal(list)           # [(time_sec, QImage)] —— 主线程负责转 QPixmap
    progress_sig = Signal(int, str)
    error_sig = Signal(str)

    PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
    PNG_END = b"IEND\xaeB`\x82"

    def __init__(self, path, duration, count=40, width=160):
        super().__init__()
        self.path = path
        self.duration = max(0.1, duration)
        self.count = count
        self.width = width
        self._abort = False
        self._proc = None

    def stop(self):
        self._abort = True
        p = self._proc
        if p is not None and p.poll() is None:
            try:
                p.kill()
            except Exception:
                pass

    def _split_pngs(self, data):
        """从 image2pipe 输出里切出每张完整 PNG 字节。"""
        result = []
        pos = 0
        while True:
            s = data.find(self.PNG_MAGIC, pos)
            if s < 0:
                break
            e = data.find(self.PNG_END, s)
            if e < 0:
                break
            e += len(self.PNG_END)
            result.append(data[s:e])
            pos = e
        return result

    def run(self):
        try:
            ext = os.path.splitext(self.path)[1].lower()
            out = []
            if ext == ".gif":
                # GIF：PIL 逐帧读取，均匀取样，避免反复打开文件
                with Image.open(self.path) as im:
                    n = getattr(im, "n_frames", 1)
                    step = max(1, n // self.count)
                    idxs = list(range(0, n, step))[:self.count]
                    for k, i in enumerate(idxs):
                        if self._abort:
                            return
                        im.seek(i)
                        fr = im.convert("RGB")
                        h = max(1, int(fr.height * self.width / fr.width))
                        fr = fr.resize((self.width, h))
                        img = QImage(fr.tobytes("raw", "RGB"), fr.width, fr.height,
                                     QImage.Format_RGB888).copy()   # copy 脱离临时 bytes
                        out.append((self.duration * i / max(1, n), img))
                        if k % 5 == 0:
                            self.progress_sig.emit(
                                int((k + 1) / len(idxs) * 100), f"缩略图 {k + 1}/{len(idxs)}")
                    self.batch.emit(out)
            else:
                # 视频：一次顺序解码出 count 张，fps 滤镜按时间均匀取样
                n = min(self.count, 40)
                fps = n / self.duration
                cmd = [ffmpeg_path(), "-hide_banner", "-loglevel", "error",
                       "-i", self.path,
                       "-vf", f"fps={fps:.6f},scale={self.width}:-2",
                       "-frames:v", str(n), "-f", "image2pipe", "-vcodec", "png", "-"]
                self.progress_sig.emit(10, "正在解码缩略图...")
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                                        stderr=subprocess.PIPE, **NW)
                self._proc = proc
                try:
                    data, _ = proc.communicate(timeout=120)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    data, _ = proc.communicate()
                finally:
                    self._proc = None
                    if proc.poll() is None:
                        proc.kill()
                if self._abort:
                    return
                if proc.returncode != 0 and not data:
                    self.error_sig.emit("抽缩略图失败：" +
                                        (proc.stderr.read().decode("utf-8", "replace")[-200:]
                                         if proc.stderr else "未知错误"))
                    return
                chunks = self._split_pngs(data)
                for k, blob in enumerate(chunks):
                    if self._abort:
                        return
                    img = QImage.fromData(blob, "PNG")
                    if not img.isNull():
                        out.append((self.duration * (k + 0.5) / max(1, len(chunks)), img))
                self.progress_sig.emit(100, f"缩略图就绪：{len(out)} 张")
                if out:
                    self.batch.emit(out)
        except Exception as e:
            self.error_sig.emit(describe(e))




class SeekFrameWorker(QThread):
    """按指定时间点精确抽一帧（点击轨道 / 松手定位播放头时用）。
    必须可随时 kill：AV1 一次 seek 要 0.3~3 秒，用 subprocess.run 会卡满 CPU 且杀不掉。
    """
    frame_ready = Signal(object)   # PIL.Image
    error_sig = Signal(str)

    def __init__(self, path, t):
        super().__init__()
        self.path = path
        self.t = t
        self._abort = False
        self._proc = None          # 保存 ffmpeg 进程引用，stop() 时直接 kill

    def stop(self):
        self._abort = True
        p = self._proc
        if p is not None and p.poll() is None:
            try:
                p.kill()           # 立刻杀掉，不等慢 seek 跑完
            except Exception:
                pass

    def run(self):
        try:
            cmd = [ffmpeg_path(), "-hide_banner", "-loglevel", "error",
                   "-ss", f"{self.t:.3f}", "-i", self.path,
                   "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"]
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, **NW)
            self._proc = proc
            try:
                data, _ = proc.communicate(timeout=20)
            except subprocess.TimeoutExpired:
                proc.kill()
                data, _ = proc.communicate()
            finally:
                self._proc = None
                if proc.poll() is None:
                    proc.kill()
            if self._abort or proc.returncode != 0 or not data:
                return
            self.frame_ready.emit(Image.open(io.BytesIO(data)).convert("RGBA"))
        except Exception as e:
            self.error_sig.emit(describe(e))
