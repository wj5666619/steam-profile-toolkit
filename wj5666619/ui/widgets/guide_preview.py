"""指南 GIF 播放预览。

不负责：不生成帧。
调用方：ui.pages.upload_page"""

from PIL import Image
from PIL import ImageDraw
from PySide6.QtCore import QPointF
from PySide6.QtCore import QTimer
from PySide6.QtCore import Qt
from PySide6.QtCore import Signal
from PySide6.QtGui import QImage
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel

from wj5666619.ui.widgets.empty_state import empty_html



class GuidePreview(QLabel):
    """上传指南左侧预览：480px 高清帧缩到 320px 循环播放。

    可交互：按下暂停并定格在 0°，拖动平移取景框、滚轮等比缩放，
    松手后通知 MainWindow 重建动画帧恢复旋转。
    """

    VIEW = 320
    CHECKER_CELL = 16                      # 透明底预览的棋盘格边长
    panRequested = Signal(float, float)    # 屏幕位移增量 dx, dy
    zoomRequested = Signal(int)            # 滚轮方向：+1 放大 / -1 缩小
    dragFinished = Signal()                # 松手：重建动画帧并恢复旋转

    def __init__(self):
        super().__init__()
        self.setFixedSize(self.VIEW + 8, self.VIEW + 8)
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet(
            "QLabel { background:#0d1117; border:1px solid #365264; border-radius:4px; "
            "color:#6e8296; font-size:10pt; }")
        self.setMouseTracking(True)
        self._pixmaps = []
        self._delays = []
        self._idx = 0
        self._has_image = False
        self._dragging = False
        self._auto_play = False          # 默认静止，只有勾选「预览旋转」才转
        self._checker = False            # 透明底预览：底下垫棋盘格，看得见透明区
        self._last_pos = QPointF()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self.clear_image()

    def clear_image(self):
        self._timer.stop()
        self._pixmaps = []
        self._delays = []
        self._has_image = False
        self._dragging = False
        self.setPixmap(QPixmap())
        self.setText(empty_html("暂无图片", "高清预览 · 拖动定位 · 滚轮缩放"))

    def set_checkerboard(self, enabled):
        """透明底开关：开则把已有帧重新合成到棋盘格底上显示。"""
        self._checker = bool(enabled)
        if self._pixmaps:
            self.setPixmap(self._pixmaps[self._idx % len(self._pixmaps)])

    def _frame_pixmap(self, frame):
        """RGBA 帧 → 预览 QPixmap；透明底时先垫棋盘格，再缩到预览窗。"""
        rgba = frame.convert("RGBA")
        if self._checker:
            cell = self.CHECKER_CELL
            board = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
            d = ImageDraw.Draw(board)
            for y in range(0, rgba.height, cell):
                for x in range(0, rgba.width, cell):
                    if (x // cell + y // cell) % 2:
                        d.rectangle((x, y, x + cell - 1, y + cell - 1),
                                    fill=(198, 198, 198, 255))
            rgba = Image.alpha_composite(board, rgba)
        raw = rgba.tobytes("raw", "RGBA")
        qimg = QImage(raw, rgba.width, rgba.height, QImage.Format_RGBA8888).copy()
        return QPixmap.fromImage(qimg).scaled(
            self.VIEW, self.VIEW, Qt.KeepAspectRatio, Qt.SmoothTransformation)

    def set_frames(self, frames, delays):
        self._timer.stop()
        if not frames:
            self.clear_image()
            return
        self._has_image = True
        self._pixmaps = [self._frame_pixmap(fr) for fr in frames]
        self._delays = list(delays)
        self._idx = 0
        self.setPixmap(self._pixmaps[0])
        if self._auto_play and not self._dragging:
            self._timer.start(self._delays[0] if self._delays else 40)

    def frame_count(self):
        """当前已载入的预览帧数（速度滑块只改间隔，不再重生成帧）。"""
        return len(self._pixmaps)

    def set_delays(self, delays):
        """只替换帧间隔，保持当前帧号；速度拉杆拖动时零重绘。"""
        if not delays or not self._pixmaps:
            return
        was_active = self._timer.isActive()
        self._delays = list(delays)
        if was_active and self._auto_play and not self._dragging:
            self._timer.start(self._delays[self._idx % len(self._delays)])

    def show_still(self, disc):
        """拖动/缩放期间定格显示 0° 圆片，不做旋转，保证方向感一致。"""
        if disc is None:
            return
        self._timer.stop()
        self._has_image = True
        self.setPixmap(self._frame_pixmap(disc))

    def _tick(self):
        if not self._pixmaps:
            return
        self._idx = (self._idx + 1) % len(self._pixmaps)
        self.setPixmap(self._pixmaps[self._idx])
        self._timer.setInterval(self._delays[self._idx])

    def pause(self):
        self._timer.stop()

    def resume(self):
        if (self._auto_play and self._pixmaps
                and not self._timer.isActive() and not self._dragging):
            self._timer.start(self._delays[self._idx])

    def set_auto_play(self, enabled):
        """开关「预览旋转」：勾选才播放，不勾选则停在第 0 帧静止预览。"""
        self._auto_play = bool(enabled)
        if self._auto_play:
            self.resume()
        else:
            self._timer.stop()
            if self._pixmaps:
                self._idx = 0
                self.setPixmap(self._pixmaps[0])

    # -------------------------------------------------- 取景交互 --------------
    def mousePressEvent(self, event):
        if not self._has_image or event.button() != Qt.LeftButton:
            return
        self._dragging = True
        self._last_pos = event.position()
        self._timer.stop()
        self.setCursor(Qt.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        if not self._dragging:
            return
        pos = event.position()
        dx = pos.x() - self._last_pos.x()
        dy = pos.y() - self._last_pos.y()
        self._last_pos = pos
        if dx or dy:
            self.panRequested.emit(dx, dy)

    def mouseReleaseEvent(self, event):
        if not self._dragging:
            return
        self._dragging = False
        self.unsetCursor()
        self.dragFinished.emit()

    def wheelEvent(self, event):
        if not self._has_image:
            return
        # angleDelta.y() > 0 = 滚轮上推 = 放大
        self.zoomRequested.emit(1 if event.angleDelta().y() > 0 else -1)
