"""Non-destructive framing for showcase backgrounds."""
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QPainter, QColor, QImage
from PySide6.QtWidgets import (QDialog, QWidget, QHBoxLayout, QVBoxLayout, QLabel,
                               QPushButton, QSpinBox, QFileDialog, QMessageBox, QFormLayout)
from wj5666619.common.net import describe
from wj5666619.media.image.template import ART, RIGHT, read_picture
from wj5666619.media.image.artwork import artwork_base
from wj5666619.ui.theme.apply import theme_color

FILES = "静态图片 (*.png *.jpg *.jpeg *.webp *.bmp)"


def choose_mode(parent):
    dialog = QDialog(parent)
    dialog.setWindowTitle("载入底图")
    layout = QVBoxLayout(dialog)
    layout.setContentsMargins(24, 20, 24, 20)
    layout.setSpacing(12)
    for mode, title, tip in (
        ("steam", "Steam 背景", "完整背景或展柜切图，自动定位并匹配高度。"),
        ("custom", "自定义背景", "任意静态图片，等比铺满，可拖动、放大和调整高度。"),
    ):
        btn = QPushButton(title)
        btn.setMinimumHeight(42)
        btn.clicked.connect(lambda checked=False, m=mode: dialog.done(1 if m == "steam" else 2))
        layout.addWidget(btn)
        layout.addWidget(QLabel(tip))
    cancel = QPushButton("取消")
    cancel.clicked.connect(dialog.reject)
    layout.addWidget(cancel)
    result = dialog.exec()
    dialog.deleteLater()
    return {1: "steam", 2: "custom"}.get(result)


def pan(size, frame, zoom, offsets, delta, scale):
    ratio = max(b/a for a,b in zip(size, frame)) * zoom/100
    values, snaps = [], []
    for a,b,v,d in zip(size, frame, offsets, delta):
        overflow = (a*ratio-b)*scale
        value = v-200*d/overflow if overflow > 0.001 else 0
        snap = abs(value*overflow/200) < min(6, overflow/6)
        values.append(0 if snap else max(-100, min(100, round(value))))
        snaps.append(snap)
    return values, tuple(snaps)


class Preview(QWidget):
    def __init__(self, dialog, image):
        super().__init__()
        self.dialog = dialog
        self.drag = None
        self.setMinimumSize(300, 350)
        self.setCursor(Qt.OpenHandCursor)
        data = image.convert("RGBA").tobytes()
        self.image = QImage(data, *image.size, QImage.Format_RGBA8888).copy()

    def paintEvent(self, event):
        d = self.dialog
        w,h = d.frame()
        self.scale = k = min((self.width()-24)/w, (self.height()-24)/h)
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(theme_color("panel", "#09131e")))
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.translate((self.width()-w*k)/2, (self.height()-h*k)/2)
        p.scale(k,k)
        a,b = d.size_px
        r = min(a/w,b/h)*100/d.zoom.value()
        x,y = [(s-t*r)*(v.value()+100)/200 for s,t,v in zip((a,b),(w,h),d.offsets)]
        p.drawImage(QRectF(0,0,w,h), self.image, QRectF(x,y,w*r,h*r))
        if d.kind == ART:
            p.fillRect(QRectF(506,0,RIGHT-506,h), QColor(theme_color("panel", "#09131e")))
        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.drag = event.position(), [f.value() for f in self.dialog.offsets]
            self.setCursor(Qt.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        if self.drag:
            d = self.dialog
            start, offsets = self.drag
            delta = event.position()-start
            values,_ = pan(d.size_px,d.frame(),d.zoom.value(),offsets,(delta.x(),delta.y()),self.scale)
            for f,v in zip(d.offsets, values):
                f.setValue(v)

    def mouseReleaseEvent(self, event):
        self.drag = None
        self.setCursor(Qt.OpenHandCursor)

    def wheelEvent(self, event):
        self.dialog.zoom.stepBy(5 if event.angleDelta().y()>0 else -5)


class BackgroundCrop(QDialog):
    def __init__(self, parent, kind, image, height, item=None):
        super().__init__(parent)
        self.setWindowTitle("自定义背景 · 调整取景")
        self.resize(790, 580)
        self.kind = kind
        self.size_px = image.size
        layout = QHBoxLayout(self)
        preview = Preview(self,image)
        layout.addWidget(preview,1)
        side = QVBoxLayout()
        side.setSpacing(10)
        layout.addLayout(side)
        width = 615 if kind == ART else 630
        self.frame_width = width
        title = QLabel(f"{kind}   ·   宽 {width} px")
        title.setStyleSheet("font-size:15px;font-weight:bold;color:#83d3ff")
        side.addWidget(title)
        side.addWidget(QLabel("主图 506  /  间隔 9  /  侧图 100" if kind == ART else "单图导出"))
        form = QFormLayout()
        side.addLayout(form)

        def field(title, low, high, value, unit=""):
            box = QSpinBox()
            box.setRange(low,high)
            box.setValue(value)
            box.setSuffix(unit)
            box.setKeyboardTracking(False)
            box.valueChanged.connect(preview.update)
            form.addRow(title,box)
            return box

        self.pixels = field("画布高度",64,2000,height," px")
        row = QHBoxLayout()
        side.addLayout(row)
        for h in (824, 944):
            btn = QPushButton(str(h))
            btn.clicked.connect(lambda checked=False,v=h: self.pixels.setValue(v))
            row.addWidget(btn)

        def button(title, handler):
            btn = QPushButton(title)
            btn.clicked.connect(handler)
            side.addWidget(btn)
            return btn

        button(f"恢复当前画布高度 · {height} px",lambda: self.pixels.setValue(height))
        button("从 Steam 背景获取尺寸",self.reference)
        side.addStretch()
        side.addWidget(QLabel(f"原图 {image.width} × {image.height}   ·   等比铺满"))
        side.addWidget(QLabel("拖动调整位置，滚轮放大或缩小。"))
        form = QFormLayout()
        side.addLayout(form)
        item = item or {}
        self.zoom = field("缩放",100,400,item.get("zoom",100)," %")
        self.offsets = [field(label,-100,100,item.get(key,0)) for label,key in
                        (("水平取景","ox"),("垂直取景","oy"))]
        button("居中", self.center)
        button("重置为铺满",lambda: (self.zoom.setValue(100),self.center()))
        side.addStretch()
        button("应用背景",self.accept).setStyleSheet("background:#237aac;color:white;font-weight:bold")
        button("取消",self.reject)

    def center(self):
        for f in self.offsets:
            f.setValue(0)

    def frame(self):
        return self.frame_width, self.pixels.value()

    def reference(self):
        path = QFileDialog.getOpenFileName(self,"仅获取尺寸，不替换背景","",FILES)[0]
        if path:
            try:
                im = read_picture(path)
                height = im.height if im.width in (506,100,615,630) else artwork_base(self.kind,im).height
                if not 64 <= height <= 2000:
                    raise ValueError("展柜高度应为 64–2000 px")
                self.pixels.setValue(height)
            except Exception as exc:
                QMessageBox.warning(self,"无法获取尺寸",describe(exc))
