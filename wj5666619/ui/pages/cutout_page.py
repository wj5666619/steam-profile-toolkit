"""Static cutout editor. Edits affect only the foreground mask."""

import math
import os
import tempfile
from pathlib import Path
from dataclasses import dataclass, field

from PIL import Image, ImageChops, ImageDraw, ImageOps, ImageFilter
from PySide6.QtCore import QElapsedTimer, Qt, QTimer, QPointF, QRectF, QSize
from PySide6.QtGui import QBitmap, QRegion
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap, QBrush, QPen, QIcon, QPainterPath, QCursor, QTransform, QPolygonF
from PySide6.QtWidgets import (
    QGraphicsPixmapItem, QGraphicsItem, QButtonGroup, QListWidget, QListWidgetItem, QAbstractItemView, QFileDialog, QGraphicsScene, QGraphicsView, QGroupBox,
    QHBoxLayout, QLabel, QMessageBox, QProgressBar, QPushButton, QSlider, QVBoxLayout, QWidget,
)

from wj5666619.common import shortcuts
from wj5666619.common.net import describe
from wj5666619.common.paths import unique_path
from wj5666619.jobs.cutout_job import CutoutJob
from wj5666619.media.image.cutout import color_mask, wand_mask, cutout_model_available


@dataclass(eq=False)
class Layer:
    path: Path
    source: Image.Image
    item: QGraphicsPixmapItem
    mask: Image.Image
    history: list = field(default_factory=list)
    stretch: float = 1.0
    angle: int = 0

    def transform(self, scale, angle):
        self.angle = angle
        center = self.item.boundingRect().center()
        matrix = QTransform().translate(center.x(), center.y())
        matrix.rotate(angle).scale(1, self.stretch).translate(-center.x(), -center.y())
        self.item.setTransform(matrix)
        self.item.setScale(scale)


def tool_icon(index):
    # Vector outlines on a neutral tile remain legible across themes.
    icon = QPixmap(56, 56)
    icon.fill(Qt.transparent)
    with QPainter(icon) as painter:
        painter.setRenderHint(QPainter.Antialiasing)
        painter.scale(2, 2)
        painter.setBrush(QColor("#e5edf6"))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(0, 0, 28, 28, 6, 6)
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(QColor("#183653"), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        lines = [
            [[(14,4),(14,24)],[(4,14),(24,14)],[(10,8),(14,4),(18,8)],
             [(10,20),(14,24),(18,20)],[(8,10),(4,14),(8,18)],[(20,10),(24,14),(20,18)]],
            [[(6,22),(7,17),(16,8),(20,12),(11,21),(6,22)],[(14,7),(21,14)],
             [(17,9),(21,5),(23,7),(19,11)]],
            [[(5,17),(16,6),(23,13),(14,22),(10,22),(5,17)],
             [(10,12),(17,19)],[(12,22),(23,22)]],
            [[(5,12),(5,6)],[(5,12),(11,12)],[(11,16),(17,16)],[(14,13),(14,19)]],
            [[(4,21),(17,8),(20,11),(7,24),(4,21)], [(13,12),(16,15)],
             [(8,4),(8,10)],[(5,7),(11,7)],[(21,16),(21,22)],[(18,19),(24,19)],
             [(21,3),(21,7)],[(19,5),(23,5)]],
        ]
        for points in lines[index]:
            path = QPainterPath(QPointF(*points[0]))
            for point in points[1:]:
                path.lineTo(*point)
            painter.drawPath(path)
        if index == 3:
            painter.drawArc(5, 5, 18, 18, 165 * 16, -305 * 16)
    return QIcon(icon)


class CutoutCanvas(QGraphicsView):
    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        self.setScene(QGraphicsScene(self))
        self.artboard = self.scene().addRect(QRectF(), QPen(Qt.NoPen))
        self.artboard.setFlag(QGraphicsItem.ItemClipsChildrenToShape)
        self.setMouseTracking(True)
        self.moving = None
        self.drag_handle = None
        self.setRenderHint(QPainter.SmoothPixmapTransform)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        tile = QPixmap(24, 24)
        tile.fill(QColor("#eaedf0"))
        with QPainter(tile) as painter:
            for offset in (0, 12):
                painter.fillRect(offset, offset, 12, 12, QColor("#bfc5cd"))
        self.setBackgroundBrush(QBrush(tile))
        self.last = None
        self.setDragMode(QGraphicsView.ScrollHandDrag)

    def fit(self):
        if not self.sceneRect().isEmpty():
            self.fitInView(self.sceneRect(), Qt.KeepAspectRatio)

    def wheelEvent(self, event):
        factor = 1.2 if event.angleDelta().y() > 0 else 1 / 1.2
        if 0.005 < self.transform().m11() * factor < 40:
            self.scale(factor, factor)

    def point(self, event):
        point = self.editor.active.item.mapFromScene(self.mapToScene(event.position().toPoint()))
        return int(point.x() // 1), int(point.y() // 1)

    def handles(self):
        layer = self.editor.active
        if not layer or layer.item is self.editor.base_item:
            return {}
        rect = layer.item.boundingRect()
        transform = layer.item.deviceTransform(self.viewportTransform())
        points = {}
        for name, x, y in (("nw", 0, 0), ("n", .5, 0), ("ne", 1, 0), ("e", 1, .5),
                           ("se", 1, 1), ("s", .5, 1), ("sw", 0, 1), ("w", 0, .5)):
            points[name] = transform.map(QPointF(rect.width() * x, rect.height() * y))
        angle = math.radians(layer.angle)
        points["rot"] = points["n"] + QPointF(math.sin(angle), -math.cos(angle)) * 25
        return points

    def hit_handle(self, pos):
        points = self.handles()
        if points:
            name = min(points, key=lambda key: (points[key] - pos).manhattanLength())
            if (points[name] - pos).manhattanLength() <= 10:
                return name
        return None

    def begin_transform(self, name, pos):
        layer = self.editor.active
        item = layer.item
        rect = item.boundingRect()
        self.drag_handle = name
        self.start_angle = layer.angle
        self.start_scale = item.scale()
        self.start_stretch = layer.stretch
        self.center = item.mapToScene(rect.center())
        self.anchor = QPointF(rect.width() if "w" in name else 0,
                              rect.height() if "n" in name else 0)
        self.fixed = item.mapToScene(self.anchor)
        self.start_pos = self.mapToScene(pos.toPoint())

    def update_transform(self, event):
        layer = self.editor.active
        item = layer.item
        name = self.drag_handle
        point = self.mapToScene(event.position().toPoint())
        shift = event.modifiers() & Qt.ShiftModifier
        if name == "rot":
            old = self.start_pos - self.center
            new = point - self.center
            delta = math.atan2(new.y(), new.x()) - math.atan2(old.y(), old.x())
            angle = self.start_angle + math.degrees(delta)
            if shift:
                angle = round(angle / 15) * 15
            self.editor.angle.setValue(round((angle + 180) % 360 - 180))
            return
        delta = QTransform().rotate(-self.start_angle).map(point - self.start_pos)
        rect = item.boundingRect()
        sx = self.start_scale
        sy = sx * self.start_stretch
        if "e" in name or "w" in name:
            sx += delta.x() / rect.width() * (1 if "e" in name else -1)
        if "s" in name or "n" in name:
            sy += delta.y() / rect.height() * (1 if "s" in name else -1)
        if len(name) == 2 and not shift:
            other = sy / self.start_stretch
            if abs(other - self.start_scale) > abs(sx - self.start_scale):
                sx = other
            layer.stretch = self.start_stretch
        else:
            layer.stretch = min(4, max(.01, sy)) / (min(400, max(1, round(sx * 100))) / 100)
        self.editor.scale.setValue(round(sx * 100))
        self.editor.transform_layer()
        item.setPos(item.pos() + self.fixed - item.mapToScene(self.anchor))

    def draw_handles(self):
        points = self.handles()
        if not points:
            return
        with QPainter(self.viewport()) as painter:
            painter.setRenderHint(QPainter.Antialiasing)
            outline = QPolygonF([points[k] for k in ("nw", "ne", "se", "sw")])
            for color, width in (("#142638", 2), ("#ffffff", 1)):
                painter.setPen(QPen(QColor(color), width, Qt.DashLine))
                painter.drawPolygon(outline)
                painter.drawLine(points["n"], points["rot"])
            painter.setPen(QPen(QColor("#174574"), 1.5))
            painter.setBrush(Qt.white)
            for name, point in points.items():
                if name != "rot":
                    painter.drawRect(QRectF(point.x()-4, point.y()-4, 8, 8))
            painter.setBrush(QColor("#66c7ff"))
            painter.drawEllipse(points["rot"], 6, 6)

    def mousePressEvent(self, event):
        editor = self.editor
        if editor.active is None or event.button() != Qt.LeftButton:
            return super().mousePressEvent(event)
        if editor.tool.checkedId() == 0:
            handle = self.hit_handle(event.position())
            if handle:
                self.begin_transform(handle, event.position())
                return
            if event.modifiers() & Qt.ShiftModifier:
                self.moving = self.mapToScene(event.position().toPoint())
                return
            item = self.itemAt(event.position().toPoint())
            if item and item is not self.artboard and item is not editor.base_item:
                editor.select_item(item)
                self.moving = self.mapToScene(event.position().toPoint())
                return
            return super().mousePressEvent(event)
        point = self.point(event)
        if not (0 <= point[0] < editor.active.source.width and 0 <= point[1] < editor.active.source.height):
            return
        if editor.tool.checkedId() in (1, 4):
            if editor.tool.checkedId() == 4 and (
                not editor.active.mask.getpixel(point) or not editor.active.source.getpixel(point)[3]
            ):
                return
            editor.pick(point, event.modifiers())
        else:
            editor.remember()
            self.last = point
            editor.paint_mask(point, point)

    def mouseMoveEvent(self, event):
        self.viewport().update()
        if self.drag_handle:
            self.update_transform(event)
            return
        if self.moving is not None:
            point = self.mapToScene(event.position().toPoint())
            item = self.editor.active.item
            item.setPos(item.pos() + point - self.moving)
            self.moving = point
            return
        if self.last is None:
            if self.editor.tool.checkedId() == 0 and not event.buttons():
                name = self.hit_handle(event.position())
                cursors = {"rot": Qt.CrossCursor, "n": Qt.SizeVerCursor, "s": Qt.SizeVerCursor,
                           "e": Qt.SizeHorCursor, "w": Qt.SizeHorCursor,
                           "nw": Qt.SizeFDiagCursor, "se": Qt.SizeFDiagCursor,
                           "ne": Qt.SizeBDiagCursor, "sw": Qt.SizeBDiagCursor}
                self.viewport().setCursor(cursors.get(name, Qt.OpenHandCursor))
            return super().mouseMoveEvent(event)
        point = self.point(event)
        self.editor.paint_mask(self.last, point)
        self.last = point

    def mouseReleaseEvent(self, event):
        self.drag_handle = None
        self.last = None
        self.moving = None
        super().mouseReleaseEvent(event)

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self.viewport().update()

    def paintEvent(self, event):
        super().paintEvent(event)
        editor = self.editor
        if editor.active and editor.selection is not None:
            transform = editor.active.item.deviceTransform(self.viewportTransform())
            outline = transform.map(editor.outline)
            with QPainter(self.viewport()) as painter:
                painter.setPen(QPen(Qt.white, 1.5))
                painter.drawPath(outline)
                pen = QPen(Qt.black, 1.5, Qt.CustomDashLine, Qt.FlatCap)
                pen.setDashPattern([3, 3])
                pen.setDashOffset(editor.dash)
                painter.setPen(pen)
                painter.drawPath(outline)
        if editor.tool.checkedId() == 0:
            self.draw_handles()
            return
        if not editor.active or editor.tool.checkedId() not in (2, 3) or not self.viewport().underMouse():
            return
        center = QPointF(self.viewport().mapFromGlobal(QCursor.pos()))
        radius = max(1.5, editor.brush.value() * editor.active.item.scale() * self.transform().m11() / 2)
        with QPainter(self.viewport()) as painter:
            painter.setRenderHint(QPainter.Antialiasing)
            painter.translate(center)
            painter.rotate(editor.active.angle)
            for color, width in ((Qt.black, 3), (Qt.white, 1)):
                painter.setPen(QPen(color, width))
                painter.drawEllipse(QPointF(), radius, radius * editor.active.stretch)


class CutoutPage(QWidget):
    def __init__(self, back):
        super().__init__()
        self.active = None
        self.base_item = None
        self.job = None
        self.key_base = None
        self.selection = None
        self.dash = 0
        self.ants = QTimer(self)
        self.ants.timeout.connect(self.animate_selection)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.apply_key)
        layout = QVBoxLayout(self)
        top = QHBoxLayout()
        layout.addLayout(top)
        self.button(top, "← 返回作图坊", back)
        self.open_button = self.button(top, "添加图片…", self.choose)
        self.compare_button=QPushButton("对比")
        self.compare_button.setToolTip("按住查看当前图层原图，松开恢复抠图结果")
        self.compare_button.setEnabled(False)
        self.compare_button.pressed.connect(self.begin_compare)
        self.compare_button.released.connect(self.end_compare)
        self.comparing=None
        top.addWidget(self.compare_button)
        self.status = QLabel("拖入一张图片开始抠图，动图取首帧")
        top.addWidget(self.status, 1)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(9)
        self.progress.hide()
        layout.addWidget(self.progress)
        self.elapsed = QTimer(self)
        self.elapsed.setInterval(1000)
        self.elapsed.timeout.connect(self.update_status)
        row = QHBoxLayout()
        layout.addLayout(row, 1)
        self.canvas = CutoutCanvas(self)
        row.addWidget(self.canvas, 1)
        self.panel = QGroupBox("抠图")
        self.panel.setFixedWidth(275)
        row.addWidget(self.panel)
        controls = QVBoxLayout(self.panel)
        self.smart_button = self.button(controls, "智能抠图", self.smart)
        self.tool = QButtonGroup(self)
        tools = QHBoxLayout()
        tools.setSpacing(3)
        controls.addLayout(tools)
        for index, title in enumerate(("移动画布", "色度抠图", "橡皮擦", "恢复笔", "魔术棒")):
            button = self.button(tools, "", lambda checked=False, i=index: self.change_tool(i))
            button.setCheckable(True)
            button.setAccessibleName(title)
            button.setToolTip(title)
            button.setIcon(tool_icon(index))
            button.setIconSize(QSize(26, 26))
            button.setFixedSize(43, 40)
            self.tool.addButton(button, index)
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        controls.addWidget(self.hint)
        self.tolerance = self.slider(controls, "取色容差", 0, 100, 12)
        self.tolerance.valueChanged.connect(self.queue_key)
        self.brush = self.slider(controls, "笔刷直径（像素）", 1, 300, 35)
        self.brush.valueChanged.connect(lambda: self.canvas.viewport().update())
        self.feather = self.slider(controls, "羽化半径（像素）", 0, 50, 0)
        selection_row = QHBoxLayout()
        controls.addLayout(selection_row)
        self.selection_buttons = []
        for action_id, title, action in (
            ("invert_selection", "反选", self.invert_selection),
            ("cancel_selection", "取消", self.cancel_selection),
            ("delete_selection", "删除选区", self.delete_selection),
        ):
            button = self.button(selection_row, title, action)
            button.setProperty("shortcut_action", action_id)
            self.selection_buttons.append(button)
        actions = QHBoxLayout()
        controls.addLayout(actions)
        self.button(actions, "适应", self.canvas.fit)
        self.undo_button = self.button(actions, "撤销", self.undo)
        self.apply_shortcuts()
        self.button(actions, "还原", self.reset)
        self.button(controls, "上传贴图…", lambda: self.choose(sticker=True))
        controls.addWidget(QLabel("图层 · 拖动排序，最上方置顶"))
        self.layers = QListWidget()
        self.layers.setMinimumHeight(85)
        self.layers.setDragDropMode(QAbstractItemView.InternalMove)
        self.layers.setDefaultDropAction(Qt.MoveAction)
        self.layers.currentItemChanged.connect(self.select_layer)
        self.layers.model().rowsMoved.connect(self.reorder)
        controls.addWidget(self.layers, 1)
        order = QHBoxLayout()
        controls.addLayout(order)
        self.up = self.button(order, "上移", lambda: self.move_layer(-1))
        self.down = self.button(order, "下移", lambda: self.move_layer(1))
        self.button(order, "删除", self.remove_layer)
        self.scale = self.slider(controls, "图层缩放（%）", 1, 400, 100)
        self.angle = self.slider(controls, "旋转（°）", -180, 180, 0)
        self.scale.valueChanged.connect(self.transform_layer)
        self.angle.valueChanged.connect(self.transform_layer)
        self.button(controls, "导出透明 PNG…", self.export)
        self.panel.setEnabled(False)
        # 抠图模型或运行库缺失时，禁用智能抠图并说明原因，避免点了才报底层错误
        if not cutout_model_available():
            self.smart_button.setEnabled(False)
            self.smart_button.setToolTip(
                "缺少抠图模型 birefnet-lite-768.onnx 或 onnxruntime，"
                "请放入 data/resource/ 后重启程序")
        self.change_tool(0)

    def button(self, layout, text, slot):
        button = QPushButton(text)
        button.clicked.connect(slot)
        layout.addWidget(button)
        return button

    def slider(self, layout, title, low, high, value):
        label = QLabel()
        layout.addWidget(label)
        slider = QSlider(Qt.Horizontal)
        slider.caption = label
        slider.setRange(low, high)
        slider.valueChanged.connect(lambda n: label.setText(f"{title}  {n}"))
        slider.setValue(value)
        label.setText(f"{title}  {value}")
        layout.addWidget(slider)
        return slider

    def choose(self, sticker=False):
        paths, _ = QFileDialog.getOpenFileNames(self, "上传贴图" if sticker else "添加图片", "",
                                                "图片 (*.png *.jpg *.jpeg *.bmp *.webp *.gif)")
        if paths:
            self.add_images(paths, sticker)

    def add_images(self, paths, sticker=False):
        if self.job is not None:
            return False
        added = False
        for path in paths:
            try:
                with Image.open(path) as image:
                    source = ImageOps.exif_transpose(image).convert("RGBA")
            except Exception as error:
                QMessageBox.warning(self, "读取失败", describe(error))
                continue
            first = self.layers.count() == 0
            item = QGraphicsPixmapItem(self.canvas.artboard)
            item.setTransformationMode(Qt.SmoothTransformation)
            layer = Layer(Path(path), source, item, Image.new("L", source.size, 255))
            if first:
                self.base_item = item
                self.canvas.setSceneRect(0, 0, source.width, source.height)
                self.canvas.artboard.setRect(self.canvas.sceneRect())
            rect = self.canvas.sceneRect()
            factor = 0.22 if sticker else 1.0
            scale = min(1, rect.width() * factor / source.width, rect.height() / source.height)
            item.setScale(max(0.01, round(scale, 2)))
            center = QPointF(source.width / 2, source.height / 2)
            item.setTransformOriginPoint(center)
            item.setPos(rect.center() - center)
            entry = QListWidgetItem(layer.path.name)
            entry.setData(Qt.UserRole, layer)
            self.layers.insertItem(0, entry)
            self.layers.setCurrentItem(entry)
            self.render()
            self.reorder()
            self.panel.setEnabled(True)
            self.change_tool(0)
            if first:
                self.canvas.fit()
            added = True
        return added

    def select_item(self, item):
        for row in range(self.layers.count()):
            if self.layers.item(row).data(Qt.UserRole).item is item:
                self.layers.setCurrentRow(row)
                break

    def begin_compare(self):
        if not self.active or self.job or self.comparing:
            return
        self.flush_key()
        self.comparing=self.active
        image=self.active.source
        q=QImage(image.tobytes(),image.width,image.height,QImage.Format_RGBA8888).copy()
        self.active.item.setPixmap(QPixmap.fromImage(q))
        self.compare_button.setText("原图")

    def end_compare(self):
        if self.comparing:
            self.comparing=None
            self.compare_button.setText("对比")
            if self.active:
                self.render()

    def select_layer(self, entry, previous):
        self.end_compare()
        self.compare_button.setEnabled(entry is not None)
        self.flush_key()
        self.clear_key()
        self.cancel_selection()
        self.canvas.last = None
        self.canvas.moving = None
        self.canvas.drag_handle = None
        self.active = entry.data(Qt.UserRole) if entry else None
        if not self.active:
            return
        self.syncing = True
        self.scale.setValue(round(self.active.item.scale() * 100))
        self.angle.setValue(self.active.angle)
        self.syncing = False
        self.undo_button.setEnabled(bool(self.active.history))
        self.status.setText(f"{self.active.path.name[:30]} · 滚轮缩放画布，Shift + 拖动移动选中层")
        self.reorder()
        self.canvas.viewport().update()

    def transform_layer(self):
        if self.active and not self.syncing:
            self.active.transform(self.scale.value() / 100, self.angle.value())
            self.canvas.viewport().update()

    def reorder(self):
        count = self.layers.count()
        for row in range(count):
            self.layers.item(row).data(Qt.UserRole).item.setZValue(count - row)
        self.up.setEnabled(self.layers.currentRow() > 0)
        self.down.setEnabled(0 <= self.layers.currentRow() < count - 1)

    def move_layer(self, delta):
        row = self.layers.currentRow()
        target = row + delta
        if 0 <= target < self.layers.count():
            model = self.layers.model()
            root = self.layers.rootIndex()
            model.moveRow(root, row, root, target + int(delta > 0))
            self.reorder()

    def remove_layer(self):
        if not self.active:
            return
        self.clear_key()
        item = self.active.item
        if item is self.base_item:
            self.base_item = None
        self.canvas.scene().removeItem(item)
        self.layers.takeItem(self.layers.currentRow())
        self.reorder()
        if not self.layers.count():
            self.active = None
            self.panel.setEnabled(False)
            self.canvas.viewport().unsetCursor()
            self.status.setText("请添加图片")

    def result(self):
        self.end_compare()
        rect = self.canvas.sceneRect()
        frame = QImage(int(rect.width()), int(rect.height()), QImage.Format_ARGB32_Premultiplied)
        if frame.isNull():
            raise MemoryError("画布过大")
        frame.fill(Qt.transparent)
        with QPainter(frame) as painter:
            painter.setRenderHint(QPainter.SmoothPixmapTransform)
            self.canvas.scene().render(painter, QRectF(frame.rect()), rect)
        frame = frame.convertToFormat(QImage.Format_RGBA8888)
        return Image.frombytes("RGBA", (frame.width(), frame.height()), bytes(frame.constBits()))

    def render(self):
        image = self.active.source.copy()
        image.putalpha(ImageChops.multiply(image.getchannel("A"), self.active.mask))
        frame = QImage(image.tobytes(), image.width, image.height, QImage.Format_RGBA8888).copy()
        pixmap = QPixmap.fromImage(frame)
        self.active.item.setPixmap(pixmap)
        entry = self.layers.currentItem()
        if entry and entry.data(Qt.UserRole) is self.active:
            entry.setIcon(QIcon(pixmap.scaled(36, 36, Qt.KeepAspectRatio)))

    def clear_key(self):
        self.timer.stop()
        self.key_base = None

    def remember(self):
        self.cancel_selection()
        self.active.history.append(self.active.mask.copy())
        capacity = max(1, min(20, 96000000 // (self.active.mask.width * self.active.mask.height)))
        del self.active.history[:-capacity]
        self.undo_button.setEnabled(True)

    def undo(self):
        if self.active.history:
            self.cancel_selection()
            self.active.mask = self.active.history.pop()
            self.undo_button.setEnabled(bool(self.active.history))
            self.render()

    def reset(self):
        self.remember()
        self.active.mask = Image.new("L", self.active.source.size, 255)
        self.render()

    def apply_shortcuts(self):
        """按映射表刷新选区按钮与撤销快捷键；改绑后由外壳统一调用。"""
        for button in self.selection_buttons:
            action_id = button.property("shortcut_action")
            seq = shortcuts.sequence(action_id)
            button.setShortcut(seq)
            button.setToolTip(f"{button.text()}（{seq}）")
        self.undo_button.setShortcut(shortcuts.sequence("undo"))

    def change_tool(self, index):
        self.flush_key()
        self.cancel_selection()
        for slider in (self.brush, self.feather):
            visible = (slider is self.feather) == (index == 4)
            slider.setVisible(visible)
            slider.caption.setVisible(visible)
        for button in self.selection_buttons:
            button.setVisible(index == 4)
        self.tolerance.setEnabled(index in (1, 4))
        self.brush.setEnabled(index in (2, 3))
        self.canvas.setDragMode(QGraphicsView.NoDrag if index else QGraphicsView.ScrollHandDrag)
        self.tool.button(index).setChecked(True)
        self.hint.setText(("拖角缩放，拖边拉伸，拖顶部圆点旋转", "点击当前层背景取色", "橡皮擦 · 擦除当前层", "恢复笔 · 还原当前层细节", "单击选区 · Shift 追加 · Alt 减选")[index])
        self.canvas.viewport().setCursor((Qt.OpenHandCursor, Qt.CrossCursor, Qt.BlankCursor, Qt.BlankCursor, Qt.CrossCursor)[index])
        self.canvas.viewport().update()

    def hideEvent(self, event):
        self.end_compare()
        self.ants.stop()
        super().hideEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        if self.selection is not None:
            self.ants.start(100)

    def animate_selection(self):
        self.dash = (self.dash + 1) % 6
        self.canvas.viewport().update()

    def set_selection(self, selection):
        self.selection = selection if selection is not None and selection.getbbox() else None
        self.outline = QPainterPath()
        if self.selection is not None:
            width, height = selection.size
            bitmap = QBitmap.fromData(QSize(width, height), selection.convert("1").tobytes(),
                                      QImage.Format_Mono)
            self.outline.addRegion(QRegion(bitmap))
            self.outline = self.outline.simplified()
            if self.isVisible():
                self.ants.start(100)
        else:
            self.ants.stop()
        for button in self.selection_buttons:
            button.setEnabled(self.selection is not None)
        self.canvas.viewport().update()

    def cancel_selection(self):
        self.clear_key()
        self.set_selection(None)

    def invert_selection(self):
        self.flush_key()
        if self.selection is not None:
            self.clear_key()
            self.set_selection(ImageChops.invert(self.selection))

    def delete_selection(self):
        self.flush_key()
        if self.selection is None:
            return
        area = self.selection
        if self.feather.value():
            area = area.filter(ImageFilter.GaussianBlur(self.feather.value()))
        self.remember()
        self.active.mask = ImageChops.multiply(self.active.mask, ImageChops.invert(area))
        self.render()

    def pick(self, point, modifiers):
        self.flush_key()
        self.use_wand = self.tool.checkedId() == 4
        if self.use_wand:
            self.key_base = self.selection or Image.new("L", self.active.source.size)
            self.key_point = point
            self.modifiers = modifiers
        else:
            self.remember()
            self.key_base = self.active.history[-1]
            self.key_color = self.active.source.getpixel(point)[:3]
        self.apply_key()

    def queue_key(self):
        if self.key_base is not None:
            self.timer.start(100)

    def flush_key(self):
        if self.timer.isActive():
            self.timer.stop()
            self.apply_key()

    def apply_key(self):
        if self.key_base is None:
            return
        if self.use_wand:
            area = wand_mask(self.active.source, self.active.mask, self.key_point,
                             self.tolerance.value())
            if self.modifiers & Qt.AltModifier:
                area = ImageChops.subtract(self.key_base, area)
            elif self.modifiers & Qt.ShiftModifier:
                area = ImageChops.lighter(self.key_base, area)
            self.set_selection(area)
        else:
            key = color_mask(self.active.source, self.key_color, self.tolerance.value())
            self.active.mask = ImageChops.multiply(self.key_base, key)
            self.render()

    def paint_mask(self, start, end):
        draw = ImageDraw.Draw(self.active.mask)
        fill = 0 if self.tool.checkedId() == 2 else 255
        width = self.brush.value()
        draw.line([start, end], fill, width)
        x, y = end
        r = width // 2
        draw.ellipse((x-r, y-r, x-r+width-1, y-r+width-1), fill)
        self.render()

    def set_stage(self, stage):
        self.stage = stage
        self.update_status()

    def update_status(self):
        seconds = self.clock.elapsed() // 1000
        self.status.setText(f"正在{self.stage}…  已用 {seconds} 秒")

    def stop_progress(self):
        self.elapsed.stop()
        self.progress.hide()

    def report_error(self, message):
        self.stop_progress()
        self.status.setText("抠图失败")
        QMessageBox.warning(self, "抠图失败", message)

    def smart(self):
        if self.job is not None:
            return
        if not cutout_model_available():
            QMessageBox.warning(
                self, "无法智能抠图",
                "缺少抠图模型 birefnet-lite-768.onnx 或 onnxruntime 运行库。\n"
                "请将模型放入 data/resource/ 目录后重启程序。")
            return
        self.flush_key()
        self.clear_key()
        self.clock = QElapsedTimer()
        self.clock.start()
        self.set_stage("准备抠图")
        self.progress.show()
        self.elapsed.start()
        self.panel.setEnabled(False)
        self.canvas.setEnabled(False)
        self.open_button.setEnabled(False)
        self.job = CutoutJob(self.active.source, self)
        self.job.ready.connect(self.accept_mask)
        self.job.stage.connect(self.set_stage)
        self.job.failed.connect(self.report_error)
        self.job.finished.connect(self.finished)
        self.job.start()

    def accept_mask(self, mask):
        self.stop_progress()
        self.remember()
        self.active.mask = mask
        self.change_tool(2)
        self.render()
        self.status.setText("智能抠图完成，可用橡皮擦和恢复笔修边")

    def finished(self):
        self.stop_progress()
        self.job.deleteLater()
        self.job = None
        self.panel.setEnabled(True)
        self.canvas.setEnabled(True)
        self.open_button.setEnabled(True)

    def export(self):
        self.flush_key()
        # 默认名不重名：已有同名文件时自动用 xxx_抠图_1.png
        suggested = unique_path(
            str(self.active.path.with_name(self.active.path.stem + "_抠图.png")))
        path, _ = QFileDialog.getSaveFileName(self, "导出透明 PNG", suggested, "PNG (*.png)")
        if not path:
            return
        try:
            with tempfile.TemporaryDirectory(dir=os.path.dirname(path)) as temp:
                file = Path(temp) / "image.png"
                self.result().save(file)
                os.replace(file, path)
            self.status.setText("已导出 " + path)
            from wj5666619.common import export_history
            export_history.record("PNG", "透明背景", path)
        except Exception as error:
            QMessageBox.warning(self, "导出失败", describe(error))
