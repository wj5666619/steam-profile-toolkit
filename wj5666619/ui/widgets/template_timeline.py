"""Loop tracks with a shared, draggable work endpoint."""
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget
from wj5666619.media.image.template import effective_seconds
from wj5666619.media.image.animation import effect_track, Track
from wj5666619.media.image.effects import EFFECTS
from wj5666619.media.image.artwork import settings
from wj5666619.ui.theme.apply import theme_color


class LoopTracks(QWidget):
    LEFT = 112
    ROW = 24

    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        self.rows = []
        self.seconds = 2
        self.pending = None
        self.setMouseTracking(True)
        self.setMinimumWidth(210)

    def span(self):
        width = max(1, self.width() - self.LEFT - 10)
        if self.editor.use_mode:
            return width
        # Leave space to extend the work without dragging outside the window.
        return round(width * max(.72, self.seconds / 20))

    def resize_at(self, x):
        span = self.span()
        seconds = (x - self.LEFT) * self.seconds / span
        return max(.1, min(20., seconds))

    def refresh(self):
        self.setToolTip(("拖动定位。" if self.editor.use_mode else "拖动蓝色末端调整总时长，按住 Shift 取消吸附。")
                        + "竖线表示循环起点，橙色表示末次未播完。")
        playback = self.editor.playback_doc()
        self.seconds = effective_seconds(playback)
        self.rows = []
        for layer, timed in zip(self.editor.items,reversed(playback["layers"])):
            if not layer["visible"]:
                continue
            gif = sum(timed["gif"]) / 1000
            self.rows.append((layer, None, layer["name"], 0, gif or self.seconds, bool(gif)))
            frame = settings(self.editor.assets.get(layer["asset"]))
            if frame and frame[6] != "无":
                self.rows.append((layer, "border", frame[6], 0, Track(self.seconds,frame[7]).period, True))
            for i, effect in enumerate(layer["effects"]):
                name = EFFECTS[effect["type"]]["name"]
                track = effect_track(effect, self.seconds)
                self.rows.append((layer, i, name, track.delay, track.period, bool(track.cycles)))
        self.setFixedHeight((len(self.rows)+1)*self.ROW + 4)
        self.update()

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.fillRect(self.rect(), QColor(theme_color("input", "#101a25")))
            left = self.LEFT
            span = self.span()
            p.setPen(QColor(theme_color("muted", "#adc9de")))
            p.drawText(8,17,"图层 / 特效")
            ticks = 8 if span >= 560 else 4 if span >= 260 else 2 if span >= 125 else 1
            for i in range(ticks+1):
                x = left+round(span*i/ticks)
                text = f"{self.seconds*i/ticks:.2f}".rstrip("0").rstrip(".")+"s"
                p.drawText(min(x,self.width()-p.fontMetrics().horizontalAdvance(text)-3),17,text)
            for j,(layer,idx,label,start,period,repeat) in enumerate(self.rows):
                y = (j+1)*self.ROW
                if not event.rect().intersects(self.rect().adjusted(0,y,0,y+self.ROW-self.height())):
                    continue
                if layer is self.editor.current:
                    p.fillRect(0,y,self.width(),self.ROW,QColor(theme_color("button_active", "#20394d")))
                p.setPen(QColor(theme_color("text", "#c5dfed")))
                offset = 7 if idx is None else 20
                p.drawText(offset,y+17,p.fontMetrics().elidedText(label,Qt.ElideRight,left-offset-5))
                x = left + start*span/self.seconds
                w = span if repeat else min(period,self.seconds-start)*span/self.seconds
                p.fillRect(QRectF(x,y+4,w,16), QColor("#32698e" if idx is None else "#326e69"))
                if repeat and period > 0:
                    step = period*span/self.seconds
                    p.setPen(QColor("#0c1c2b"))
                    for k in range(1,min(int(self.seconds/period)+1,span+1)):
                        px = round(x+k*step)
                        p.drawLine(px,y+4,px,y+19)
                    count = self.seconds/period
                    if abs(count-round(count)) > 1e-6:
                        start = round(step*int(count))
                        p.fillRect(left+start,y+4,span-start,16,QColor("#82562d"))
                        p.fillRect(left+span-6,y+4,4,16,QColor("#ffb557"))
                    text = f"{period:g}s" if idx is None else f"{period:.2f}s"
                    if min(step,span) > p.fontMetrics().horizontalAdvance(text)+12:
                        p.setPen(QColor("#ffffff"))
                        p.drawText(left+5,y+17,text)
            p.setPen(QPen(QColor("#85d7ff"),2))
            x = left+round(span*self.editor.seek.value()/1000)
            p.drawLine(x,21,x,self.height())
            if not self.editor.use_mode:
                end = left + span
                if self.pending is not None:
                    end = left + round(span * self.pending / self.seconds)
                p.setPen(QPen(QColor("#57c9ff"), 2))
                p.drawLine(end, 22, end, self.height())
                p.fillRect(end-5, 21, 11, 16, QColor("#57c9ff"))
                p.setPen(QColor("#102235"))
                for dx in (-2, 2):
                    p.drawLine(end+dx,25,end+dx,33)
                if self.pending is not None:
                    p.fillRect(0,0,left,22,QColor("#183344"))
                    p.setPen(QColor("#87ddff"))
                    p.drawText(7,17,f"总长 {self.pending:g} 秒")
                elif self.width()-end > 85:
                    p.setPen(QColor(theme_color("muted", "#92bcd4")))
                    p.drawText(end+11,34,"拖动末端")

    def at_end(self, event):
        return (not self.editor.use_mode and
                abs(event.position().x()-self.LEFT-self.span()) <= 8)

    def mousePressEvent(self,event):
        if event.button() != Qt.LeftButton:
            return
        self.editor.pause()
        if self.at_end(event):
            self.pending = self.seconds
            self.update()
            return
        i = int(event.position().y()//self.ROW)-1
        if 0 <= i < len(self.rows):
            layer, idx = self.rows[i][:2]
            self.editor.focus_layer(layer)
            if idx == "border":
                if self.editor.tabs.count() > 4 and self.editor.tabs.isTabVisible(4):
                    self.editor.tabs.setCurrentIndex(5)
            elif idx is not None and self.editor.current and not self.editor.use_mode:
                self.editor.tabs.setCurrentIndex(3)
                self.editor.effect_panel.reveal(idx)
        if event.position().x() >= self.LEFT:
            self.scrub(event)

    def mouseMoveEvent(self,event):
        self.setCursor(Qt.SizeHorCursor if self.pending is not None or self.at_end(event)
                       else Qt.ArrowCursor)
        if self.pending is not None:
            seconds = self.resize_at(event.position().x())
            self.pending = max(.1, round(seconds, 2))
            if not event.modifiers() & Qt.ShiftModifier:
                candidates = [self.seconds]
                for _, _, _, _, period, repeat in self.rows:
                    if repeat and period > 0:
                        candidates.append(max(1,round(seconds/period))*period)
                for layer in self.editor.items:
                    if layer["visible"]:
                        candidates.extend(e["params"]["speed"] for e in layer["effects"]
                                          if "speed" in e["params"])
                nearest = min(candidates, key=lambda t: abs(t-seconds))
                if .1 <= nearest <= 20 and abs(nearest-seconds)*self.span()/self.seconds < 6:
                    self.pending = round(nearest,3)
            self.update()
        elif event.buttons() & Qt.LeftButton:
            self.scrub(event)

    def mouseReleaseEvent(self,event):
        if self.pending is not None and event.button() == Qt.LeftButton:
            value, self.pending = self.pending, None
            if value != self.seconds:
                self.editor.set_work_seconds(value)
            self.update()

    def scrub(self,event):
        ratio = (event.position().x()-self.LEFT)/self.span()
        self.editor.seek.setValue(round(ratio*1000))
