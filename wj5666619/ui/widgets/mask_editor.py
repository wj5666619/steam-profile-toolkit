"""Non-destructive, layer-local mask painting. Only Apply commits a new asset."""

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QShortcut, QKeySequence
from PySide6.QtWidgets import (
    QWidget,
    QDialog,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QComboBox,
    QSpinBox,
    QFormLayout,
    QGridLayout,
    QButtonGroup,
)

from wj5666619.common import shortcuts
from wj5666619.ui.theme.apply import theme_color


def action(label, callback):
    button = QPushButton(label)
    button.setAutoDefault(False)
    button.clicked.connect(lambda: callback())
    return button


class MaskCanvas(QWidget):
    def __init__(self, editor):
        super().__init__()
        self.e = editor
        self.setMinimumSize(360, 310)
        self.setMouseTracking(True)
        self.setCursor(Qt.CrossCursor)
        self.zoom = 1
        self.pan = QPointF()
        self.anchor = None
        self.hover = None
        self.points = []
        self.painting = False
        self.preview = None
        self.guides = (False, False)

    def transform(self):
        w, h = self.e.base.size
        k = min((self.width() - 24) / w, (self.height() - 24) / h) * self.zoom
        return (
            k,
            QPointF((self.width() - w * k) / 2, (self.height() - h * k) / 2) + self.pan,
        )

    def local(self, p):
        k, offset = self.transform()
        q = (p - offset) / k
        return round(q.x()), round(q.y())

    def fit(self):
        self.zoom = 1
        self.pan = QPointF()
        self.update()

    def wheelEvent(self, event):
        old, origin = self.transform()
        here = event.position()
        self.zoom = min(
            12, max(1, self.zoom * (1.2 if event.angleDelta().y() > 0 else 1 / 1.2))
        )
        if self.zoom <= 1:
            self.fit()
            return
        new, offset = self.transform()
        self.pan += here - offset - (here - origin) * (new / old)
        self.update()

    def refresh(self):
        self.preview = None
        self.update()

    def image(self):
        if self.preview is None:
            e = self.e
            mask = e.mask
            if e.view.currentIndex() == 2:
                im = mask.convert("RGBA")
            else:
                im = e.base.copy()
                if e.view.currentIndex() == 1:
                    tint = Image.new("RGBA", im.size, "#ff3654")
                    tint.putalpha(mask.point(lambda v: (255 - v) * 0.55))
                    im.alpha_composite(tint)
                else:
                    im.putalpha(ImageChops.multiply(im.getchannel("A"), mask))
            self.preview = QImage(im.tobytes(), *im.size, QImage.Format_RGBA8888).copy()
        return self.preview

    def paintEvent(self, event):
        k, origin = self.transform()
        with QPainter(self) as p:
            p.fillRect(self.rect(), QColor(theme_color("input", "#101924")))
            w, h = self.e.base.size
            target = QRectF(origin.x(), origin.y(), w * k, h * k)
            clip = target.intersected(QRectF(self.rect()))
            p.setClipRect(clip)
            p.fillRect(clip, QColor("#c8d0da"))
            for y in range(int(clip.top()), int(clip.bottom()) + 1, 14):
                for x in range(
                    int(clip.left()) + ((y - int(clip.top())) // 14 % 2) * 14,
                    int(clip.right()) + 1,
                    28,
                ):
                    p.fillRect(x, y, 14, 14, QColor("#f4f6fa"))
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.drawImage(target, self.image())
            p.translate(origin)
            p.scale(k, k)
            p.setRenderHint(QPainter.Antialiasing)
            if self.points and any(self.guides):
                p.setPen(QPen(QColor("#ff4fd8"), 1.5 / k, Qt.DashLine))
                if self.guides[0]:
                    p.drawLine(QPointF(w/2, 0), QPointF(w/2, h))
                if self.guides[1]:
                    p.drawLine(QPointF(0, h/2), QPointF(w, h/2))
            for color, weight in (("#101924", 3), ("#ffffff", 1.4)):
                p.setPen(QPen(QColor(color), weight / k))
                if self.hover and self.e.tool in (0, 1):
                    radius = self.e.diameter.value() / 2
                    p.drawEllipse(QPointF(*self.hover), radius, radius)
                if not self.points or self.e.tool < 2:
                    continue
                pts = [QPointF(*v) for v in self.points]
                if self.hover:
                    pts.append(QPointF(*self.hover))
                if self.e.tool == 6:
                    start = self.points[0]
                    x, y, radius = self.e.drag_circle(start, self.hover or start, self.guides)
                    p.drawEllipse(QPointF(x, y), radius, radius)
                elif self.e.tool in (2, 3):
                    rect = QRectF(pts[0], pts[-1]).normalized()
                    if self.guides[0]:
                        rect.moveLeft((w-rect.width())/2)
                    if self.guides[1]:
                        rect.moveTop((h-rect.height())/2)
                    (p.drawRect if self.e.tool == 2 else p.drawEllipse)(rect)
                else:
                    for a, b in zip(pts, pts[1:]):
                        p.drawLine(a, b)
                    if len(pts) > 2:
                        p.drawLine(pts[-1], pts[0])
                    if self.e.tool == 5:
                        for point in pts[:-1]:
                            p.drawEllipse(point, 3 / k, 3 / k)

    def leaveEvent(self, event):
        self.hover = None
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MiddleButton:
            self.anchor = event.position()
            return
        if event.button() == Qt.RightButton:
            if self.points and self.e.tool == 5:
                self.points.pop()
                self.update()
            return
        if event.button() != Qt.LeftButton:
            return
        point = self.local(event.position())
        self.hover = point
        if self.e.tool == 5:
            self.points.append(point)
        else:
            self.points = [point]
            self.painting = True
            if self.e.tool < 2:
                self.e.stroke(point, point)
        self.update()

    def snap_shape(self, end, modifiers):
        self.guides = (False, False)
        if not self.points or self.e.tool not in (2, 3, 6) or modifiers & Qt.AltModifier:
            return
        start = self.points[0]
        if self.e.tool == 6:
            x, y, _ = self.e.drag_circle(start, end)
        else:
            x, y = ((a + b) / 2 for a,b in zip(start, end))
        k, _ = self.transform()
        w, h = self.e.base.size
        self.guides = (abs(x-w/2)*k <= 8, abs(y-h/2)*k <= 8)

    def mouseMoveEvent(self, event):
        if self.anchor is not None:
            self.pan += event.position() - self.anchor
            self.anchor = event.position()
        else:
            self.hover = self.local(event.position())
            if self.painting:
                self.snap_shape(self.hover, event.modifiers())
                if self.e.tool < 2:
                    self.e.stroke(self.points[-1], self.hover)
                if self.e.tool in (0, 1, 4):
                    self.points.append(self.hover)
        self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MiddleButton:
            self.anchor = None
        elif self.painting and event.button() == Qt.LeftButton:
            self.painting = False
            end = self.local(event.position())
            self.snap_shape(end, event.modifiers())
            if self.e.tool < 2:
                self.e.stroke(self.points[-1], end)
            self.points.append(end)
            self.finish()

    def mouseDoubleClickEvent(self, event):
        if self.e.tool == 5 and event.button() == Qt.LeftButton:
            self.finish()
        else:
            self.mousePressEvent(event)

    def finish(self):
        if not self.points:
            return
        if self.e.tool in (4, 5) and len(set(self.points)) < 3:
            if self.e.tool == 5:
                self.e.hint.setText("至少点击三个不同的点才能闭合多边形。")
                return
        elif self.e.tool >= 2:
            self.e.shape(self.points, self.guides)
        else:
            self.e.commit_stroke()
        self.cancel_shape()

    def cancel_shape(self):
        self.guides = (False, False)
        self.points = []
        self.painting = False
        self.refresh()


class MaskEditor(QDialog):
    def __init__(self, parent, base, initial=None, output_size=None):
        super().__init__(parent)
        self.setWindowTitle("图层蒙版   ·   白色显示，黑色隐藏")
        self.resize(1040, 720)
        self.base = base
        self.output_size = output_size or base.size
        self.mask = (
            initial.resize(base.size, Image.Resampling.LANCZOS)
            if initial is not None
            else Image.new("L", base.size, 255)
        )
        self.past = []
        self.future = []
        self.before = None
        self.removed = False
        self.tool = 1
        root = QVBoxLayout(self)
        top = QHBoxLayout()
        root.addLayout(top)
        self.view = QComboBox()
        self.view.addItems(["透明效果", "红色覆盖隐藏区", "黑白蒙版"])
        self.canvas = MaskCanvas(self)
        self.view.currentIndexChanged.connect(self.canvas.refresh)
        top.addWidget(self.view)
        top.addWidget(action("适应窗口", self.canvas.fit))
        top.addStretch()
        self.undo_button = action("撤销", self.undo)
        self.redo_button = action("重做", self.redo)
        top.addWidget(self.undo_button)
        top.addWidget(self.redo_button)
        body = QHBoxLayout()
        root.addLayout(body, 1)
        body.addWidget(self.canvas, 1)
        panel = QWidget()
        panel.setFixedWidth(246)
        body.addWidget(panel)
        side = QVBoxLayout(panel)
        side.addWidget(QLabel("绘制工具"))
        grid = QGridLayout()
        side.addLayout(grid)
        self.group = QButtonGroup(self)
        for i, label in enumerate(
            ("恢复笔", "橡皮擦", "矩形", "椭圆", "自由套索", "多边形", "正圆")
        ):
            b = action(label, lambda i=i: self.choose(i))
            b.setCheckable(True)
            b.setStyleSheet(
                "QPushButton:checked {background:#256b9d;color:white;border:2px solid #84d6ff;}"
            )
            self.group.addButton(b, i)
            grid.addWidget(b, i // 2, i % 2)
        self.center_button = action("居中正圆", self.center_circle)
        self.center_button.setToolTip(
            "以图层短边为直径，用最大居中正圆替换当前蒙版，可撤销"
        )
        grid.addWidget(self.center_button, 3, 1)
        form = QFormLayout()
        side.addLayout(form)
        self.hole_size = QSpinBox()
        short = min(self.output_size)
        self.hole_size.setRange(1, short)
        self.hole_size.setValue(max(1, round(short * .12)))
        self.hole_size.setSuffix(" px")
        self.hole_result = None
        self.hole_size.valueChanged.connect(self.resize_hole)
        self.hole_button = action("居中打孔", self.center_hole)
        row = QHBoxLayout()
        row.addWidget(self.hole_size)
        row.addWidget(self.hole_button)
        form.addRow("孔径", row)
        self.mode = QComboBox()
        self.mode.addItems(
            ["仅保留形状内", "添加显示区域", "减去显示区域", "与当前区域相交"]
        )
        form.addRow("形状操作", self.mode)
        self.diameter = QSpinBox()
        self.diameter.setRange(1, max(500, max(base.size)))
        self.diameter.setValue(max(2, round(min(base.size) / 18)))
        self.diameter.valueChanged.connect(lambda: self.canvas.update())
        form.addRow("笔刷直径", self.diameter)
        self.feather = QSpinBox()
        self.feather.setRange(0, 100)
        form.addRow("羽化半径", self.feather)
        self.opacity = QSpinBox()
        self.opacity.setRange(1, 100)
        self.opacity.setValue(100)
        self.opacity.setSuffix("%")
        form.addRow("强度", self.opacity)
        self.close_shape = action("闭合多边形", self.canvas.finish)
        side.addWidget(self.close_shape)
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        self.hint.setMinimumHeight(58)
        side.addWidget(self.hint)
        side.addStretch()
        side.addWidget(action("反相", lambda: self.change(ImageOps.invert(self.mask))))
        side.addWidget(action("全部显示", lambda: self.fill(255)))
        side.addWidget(action("全部隐藏", lambda: self.fill(0)))
        bottom = QHBoxLayout()
        root.addLayout(bottom)
        if initial is not None:
            bottom.addWidget(action("移除蒙版", self.remove))
        bottom.addWidget(QLabel("形状自动吸附中心 · Alt 取消吸附 · 滚轮缩放 · 中键平移 · Ctrl+Z 撤销"))
        bottom.addStretch()
        bottom.addWidget(action("取消", self.reject))
        bottom.addWidget(action("应用蒙版", self.apply))
        QShortcut(QKeySequence(shortcuts.sequence("undo")), self, activated=self.undo)
        QShortcut(QKeySequence(shortcuts.sequence("redo")), self, activated=self.redo)
        QShortcut(QKeySequence("Ctrl+Shift+Z"), self, activated=self.redo)
        QShortcut(
            QKeySequence(shortcuts.sequence("brush_dec")),
            self,
            activated=lambda: self.diameter.setValue(
                round(self.diameter.value() * 0.85) - 1
            ),
        )
        QShortcut(
            QKeySequence(shortcuts.sequence("brush_inc")),
            self,
            activated=lambda: self.diameter.setValue(
                round(self.diameter.value() * 1.15) + 1
            ),
        )
        self.choose(1)
        self.sync()

    def choose(self, i):
        self.canvas.cancel_shape()
        self.tool = i
        self.group.button(i).setChecked(True)
        self.mode.setEnabled(i >= 2)
        self.diameter.setEnabled(i < 2)
        self.close_shape.setVisible(i == 5)
        self.hint.setText(
            (
                "涂抹恢复隐藏的部分，原图透明区不会被填充。",
                "涂抹隐藏画面，不会删除原图像素。",
                "拖动绘制矩形，松开应用。",
                "拖动绘制椭圆，松开应用。",
                "按住左键自由勾勒，松开自动闭合。",
                "逐点点击，双击闭合。右键撤回上一个点。",
                "从外框一角向对角拖动，宽高自动保持相等，松开应用。",
            )[i]
        )

    def sync(self):
        self.undo_button.setEnabled(bool(self.past))
        self.redo_button.setEnabled(bool(self.future))
        self.canvas.refresh()

    def change(self, result):
        self.canvas.cancel_shape()
        self.past.append(self.mask)
        limit = max(3, min(40, 64000000 // (self.mask.width * self.mask.height)))
        self.past = self.past[-limit:]
        self.future.clear()
        self.mask = result
        self.sync()

    def undo(self):
        if self.canvas.painting:
            return
        if self.canvas.points and self.tool == 5:
            self.canvas.points.pop()
            self.canvas.update()
        elif self.past:
            self.future.append(self.mask)
            self.mask = self.past.pop()
            self.sync()

    def redo(self):
        if self.future and not self.canvas.painting:
            self.past.append(self.mask)
            self.mask = self.future.pop()
            self.sync()

    def fill(self, value):
        self.change(Image.new("L", self.mask.size, value))

    def stroke(self, start, end):
        if self.before is None:
            self.before = self.mask
            self.coverage = Image.new("L", self.mask.size)
        width = self.diameter.value()
        draw = ImageDraw.Draw(self.coverage)
        draw.line([start, end], 255, width)
        for x, y in (start, end):
            a = width // 2
            draw.ellipse((x - a, y - a, x - a + width - 1, y - a + width - 1), 255)
        self.mask = self.combine(
            self.before, self.coverage, 1 if self.tool == 0 else 2, False
        )
        self.canvas.refresh()

    def commit_stroke(self):
        if self.before is None:
            return
        self.mask = self.before
        self.before = None
        self.change(self.combine(self.mask, self.coverage, 1 if self.tool == 0 else 2))

    def combine(self, original, area, mode, soft=True):
        if soft and self.feather.value():
            area = area.filter(ImageFilter.GaussianBlur(self.feather.value()))
        if mode == 0:
            result = area
        elif mode == 1:
            result = ImageChops.lighter(original, area)
        elif mode == 2:
            result = ImageChops.multiply(original, ImageOps.invert(area))
        else:
            result = ImageChops.multiply(original, area)
        return Image.blend(original, result, self.opacity.value() / 100)

    def drag_circle(self, start, end, guides=(False, False)):
        # Anchor the first corner and fit a square within the drag rectangle.
        x, y = start
        dx, dy = end[0] - x, end[1] - y
        radius = min(abs(dx), abs(dy)) / 2
        return (
            self.base.width/2 if guides[0] else x + (radius if dx >= 0 else -radius),
            self.base.height/2 if guides[1] else y + (radius if dy >= 0 else -radius),
            radius,
        )

    def circle_area(self, x, y, r):
        # Use a subpixel center for odd-sized layers and antialias the rim.
        w, h = self.mask.size
        large = Image.new("L", (2 * w, 2 * h))
        ImageDraw.Draw(large).ellipse(
            (
                round(2 * (x - r)),
                round(2 * (y - r)),
                round(2 * (x + r)) - 1,
                round(2 * (y + r)) - 1,
            ),
            255,
        )
        return large.resize((w, h), Image.Resampling.BOX)

    def center_circle(self):
        w, h = self.mask.size
        self.choose(6)
        self.mode.setCurrentIndex(0)
        self.change(self.circle_area(w / 2, h / 2, min(w, h) / 2))
        self.hint.setText("已生成最大居中正圆。可撤销，或从外框一角拖动绘制新圆。")

    def punched(self, original):
        w, h = original.size
        r = self.hole_size.value() * min(w, h) / (2 * min(self.output_size))
        return ImageChops.multiply(original, ImageOps.invert(self.circle_area(w/2, h/2, r)))

    def resize_hole(self):
        # Recompute from the pre-hole mask so shrinking restores the rim.
        if self.mask is self.hole_result and self.past and not self.canvas.points:
            self.mask = self.hole_result = self.punched(self.past[-1])
            self.future.clear()
            self.sync()

    def center_hole(self):
        self.choose(6)
        self.mode.setCurrentIndex(2)
        if self.mask is not self.hole_result:
            self.change(self.punched(self.mask))
            self.hole_result = self.mask
        self.view.setCurrentIndex(0)
        self.hint.setText("已在图层中心打孔。直接修改孔径即可预览大小，确认后点「应用蒙版」。")

    def shape(self, pts, guides=(False, False)):
        if self.tool == 6:
            x, y, radius = self.drag_circle(pts[0], pts[-1], guides)
            if radius >= 1:
                area = self.circle_area(x, y, radius)
                self.change(self.combine(self.mask, area, self.mode.currentIndex()))
            return
        area = Image.new("L", self.mask.size)
        draw = ImageDraw.Draw(area)
        if self.tool in (2, 3):
            (x, y), (a, b) = pts[0], pts[-1]
            if x == a or y == b:
                return
            dx = round((self.mask.width - 1 - x - a)/2) if guides[0] else 0
            dy = round((self.mask.height - 1 - y - b)/2) if guides[1] else 0
            box = (min(x, a)+dx, min(y, b)+dy, max(x, a)+dx, max(y, b)+dy)
            (draw.rectangle if self.tool == 2 else draw.ellipse)(box, 255)
        else:
            draw.polygon(pts, 255)
        if area.getbbox():
            self.change(self.combine(self.mask, area, self.mode.currentIndex()))

    def remove(self):
        self.removed = True
        self.accept()

    def apply(self):
        if self.canvas.points:
            self.canvas.finish()
            if self.canvas.points:
                return
        self.accept()
