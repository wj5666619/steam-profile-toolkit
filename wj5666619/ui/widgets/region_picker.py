"""全屏区域选区遮罩：拖拽框选录制区域，输出桌面全局坐标。

不负责：录屏进程、参数构造。调用方：ui.pages.quint_page（五等分区域录屏）。
"""
from PySide6.QtCore import Qt
from PySide6.QtCore import QRect
from PySide6.QtCore import Signal
from PySide6.QtGui import QColor
from PySide6.QtGui import QGuiApplication
from PySide6.QtGui import QPainter
from PySide6.QtGui import QPen
from PySide6.QtWidgets import QLabel
from PySide6.QtWidgets import QRubberBand
from PySide6.QtWidgets import QWidget
from wj5666619.ui.theme.apply import theme_color

from wj5666619.media.ffmpeg.region_capture import normalize_region


class RegionPicker(QWidget):
    """拖拽左键框选；右键 / Esc 取消。松手后发射全局坐标的选区。"""

    regionPicked = Signal(int, int, int, int)
    cancelled = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setCursor(Qt.CrossCursor)
        self._origin = None
        self._band = QRubberBand(QRubberBand.Rectangle, self)
        self._band.hide()
        self._hint = QLabel("拖拽框选录制区域 · 右键或 Esc 取消", self)
        self._hint.setStyleSheet(
            "color:#fff; background:rgba(20,30,42,.85); padding:8px 12px;"
            "border-radius:6px;")
        self._hint.adjustSize()
        self._hint.move(24, 24)

    def showEvent(self, event):
        geo = QGuiApplication.virtualGeometry()
        self.setGeometry(geo)
        super().showEvent(event)

    def _screen_origin(self):
        g = QGuiApplication.virtualGeometry()
        return g.x(), g.y(), g.width(), g.height()

    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton:
            self.cancelled.emit()
            self.close()
            return
        if event.button() != Qt.LeftButton:
            return
        self._origin = event.position().toPoint()
        self._band.setGeometry(QRect(self._origin, self._origin))
        self._band.show()

    def mouseMoveEvent(self, event):
        if self._origin is None:
            return
        self._band.setGeometry(QRect(self._origin, event.position().toPoint()).normalized())

    def mouseReleaseEvent(self, event):
        if self._origin is None or event.button() != Qt.LeftButton:
            return
        rect = self._band.geometry().normalized()
        self._origin = None
        self._band.hide()
        ox, oy, sw, sh = self._screen_origin()
        region = normalize_region(
            (rect.x(), rect.y(), rect.width(), rect.height()), sw, sh)
        self.regionPicked.emit(region.x + ox, region.y + oy, region.w, region.h)
        self.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.cancelled.emit()
            self.close()
        else:
            super().keyPressEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 110))
        painter.setPen(QPen(QColor(theme_color("accent_light", "#5ac8ff")), 2))
        if self._band.isVisible():
            painter.drawRect(self._band.geometry())
