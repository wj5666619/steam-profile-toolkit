"""Streaming background decoder and bounded-memory, synchronized GIF export."""

import subprocess
import tempfile
from contextlib import ExitStack
from pathlib import Path
from PIL import Image
from wj5666619.media.image.template_gif import GifWriter, fit_files
from wj5666619.media.image.template import ART, FEATURE
from PySide6.QtCore import QThread, Signal
from wj5666619.common.net import describe
from wj5666619.common.proc import NW
from wj5666619.media.ffmpeg.locate import ffmpeg_path
from wj5666619.media.ffmpeg.probe import probe_media
from wj5666619.media.image.scene import Scene, background, slices
from wj5666619.media.image.animation import animation_schedule, effective_seconds
from wj5666619.media.image.gif import quint_apply_steam_suffix


def frames(path, size, fps, n):
    w, h, _ = probe_media(path)
    if w * h > 16000000:
        raise ValueError("视频分辨率过高")
    cmd = [
        ffmpeg_path(),
        "-v",
        "error",
        "-nostdin",
        "-stream_loop",
        "-1",
        "-i",
        path,
        "-vf",
        f"fps={fps}",
        "-frames:v",
        str(n),
        "-an",
        "-pix_fmt",
        "rgba",
        "-f",
        "rawvideo",
        "pipe:1",
    ]
    proc = subprocess.Popen(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, **NW
    )
    try:
        for _ in range(n):
            data = proc.stdout.read(w * h * 4)
            if len(data) != w * h * 4:
                raise ValueError("动态背景解码失败，请检查视频或改用静态图片")
            yield background(Image.frombytes("RGBA", (w, h), data), size)
    finally:
        proc.kill()
        proc.stdout.close()
        proc.wait()


def render_text(size, text, layer):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage, QPainter, QFont, QColor, QPainterPath, QPen

    canvas = QImage(*size, QImage.Format_RGBA8888)
    canvas.fill(Qt.transparent)
    font = QFont(layer["typeface"])
    font.setPixelSize(max(1, round(layer["font"] * layer["scale"] / 100)))
    with QPainter(canvas) as painter:
        painter.setRenderHint(QPainter.TextAntialiasing)
        painter.setFont(font)
        painter.setPen(QColor(layer["color"]))
        if layer["outline"]:
            painter.setRenderHint(QPainter.Antialiasing)
            path = QPainterPath()
            path.addText(0, 0, font, text)
            bounds = path.boundingRect()
            path.translate(
                size[0] / 2 - bounds.center().x(), size[1] / 2 - bounds.center().y()
            )
            pen = QPen(
                QColor(layer["outline_color"]),
                2 * layer["outline"] * layer["scale"] / 100,
            )
            pen.setJoinStyle(Qt.RoundJoin)
            painter.strokePath(path, pen)
            painter.fillPath(path, QColor(layer["color"]))
        else:
            painter.drawText(canvas.rect(), Qt.AlignCenter | Qt.TextSingleLine, text)
    return Image.frombytes("RGBA", size, bytes(canvas.constBits()))


class TemplateJob(QThread):
    phase = 0.0
    progress = Signal(int)
    result = Signal(object)
    error = Signal(str)
    stage = Signal(str)
    summary = ""

    def __init__(self, doc, assets, bg, video, target=None, colors=256):
        super().__init__()
        self.d, self.assets, self.bg, self.video, self.target, self.colors = (
            doc,
            assets,
            bg,
            video,
            target,
            colors,
        )

    def run(self):
        try:
            self.execute()
        except Exception as exc:
            self.error.emit(describe(exc))

    def execute(self):
        d = self.d
        size = (d["w"], d["h"])
        preview = self.target is None
        fps = d["fps"] if not preview else min(10, d["fps"])
        still = not preview and self.target.suffix.lower() == ".png"
        seconds = effective_seconds(d)
        n = max(1, round(fps * seconds))
        schedule = None
        if not preview and not still and not self.video:
            from wj5666619.media.image.artwork import settings
            moving = any(layer["visible"] and (params := settings(self.assets.get(layer["asset"])))
                         and params[6] != "无" for layer in d["layers"])
            schedule = animation_schedule(d, seconds, fps, moving)
            n = len(schedule)
        scene = Scene(d, self.assets, render_text)
        preview_frames = []
        writers = {}
        delays = []
        with ExitStack() as stack:
            if self.video:
                stream = frames(self.video, size, fps, n)
                stack.callback(stream.close)
            if not preview:
                tmp = Path(
                    stack.enter_context(
                        tempfile.TemporaryDirectory(dir=self.target.parent)
                    )
                )
                outputs = []
                for name, x, end in slices(d):
                    path = (
                        self.target
                        if len(slices(d)) == 1
                        else self.target.with_stem(self.target.stem + "_" + name)
                    )
                    f = stack.enter_context((tmp / path.name).open("wb"))
                    if not still:
                        writers[f] = GifWriter(f,self.colors)
                    outputs.append((path, f, x, end))
            for i in range(n):
                if still and not self.video:
                    i = int(self.phase * n)
                if self.isInterruptionRequested():
                    return
                bg = next(stream) if self.video else self.bg
                if still:
                    if i < int(self.phase * n):
                        continue
                    im = scene.frame(self.phase, bg)
                    for _, f, x, end in outputs:
                        im.crop((x, 0, end, size[1])).save(f, "PNG")
                    break
                if preview:
                    bg.thumbnail(
                        (max(40, int((16000000 / n * size[0] / size[1]) ** 0.5)), 720)
                    )
                    preview_frames.append(bg)
                else:
                    if schedule is not None:
                        phase, delay = schedule[i]
                    else:
                        phase = i / n
                        delay = (round((i + 1) * 100 / fps) - round(i * 100 / fps)) * 10
                    im = scene.frame(phase, bg)
                    for _, f, x, end in outputs:
                        writers[f].add(im.crop((x, 0, end, size[1])),delay)
                    delays.append(delay)
                self.progress.emit(round((i + 1) * 100 / n))
            if preview:
                self.result.emit(preview_frames)
                return
            for _path, f, _, _ in outputs:
                if not still:
                    writers[f].finish()
                f.close()
            if not still and d["kind"] in (ART, FEATURE):
                self.summary = fit_files([tmp / path.name for path, *_ in outputs],
                                         delays, self.colors, self.isInterruptionRequested,
                                         self.stage.emit)
            if self.isInterruptionRequested():
                return
            for path, *_ in outputs:
                if (
                    not still
                    and d["transparent"]
                    and not self.video
                    and self.bg is None
                ):
                    quint_apply_steam_suffix(tmp / path.name)
            for path, _, _, _ in outputs:
                (tmp / path.name).replace(path)
            self.result.emit([str(p) for p, *_ in outputs])
