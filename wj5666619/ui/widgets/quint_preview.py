"""五等分取景预览。

不负责：不生成产物。
调用方：ui.pages.quint_page"""

from PySide6.QtCore import QRectF
from PySide6.QtCore import QSize
from PySide6.QtCore import Qt
from PySide6.QtCore import Signal
from PySide6.QtGui import QColor
from PySide6.QtGui import QCursor
from PySide6.QtGui import QFont
from PySide6.QtGui import QImage
from PySide6.QtGui import QPainter
from PySide6.QtGui import QPainterPath
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QSizePolicy
from PySide6.QtWidgets import QWidget

from wj5666619.media.geometry import QUINT_DEFAULT_VIEW
from wj5666619.media.geometry import QUINT_H
from wj5666619.media.geometry import QUINT_W
from wj5666619.media.geometry import quint_normalize_view
from wj5666619.media.geometry import quint_segments
from wj5666619.media.image.quint import quint_stage_image
from wj5666619.ui.theme.apply import theme_color



class QuintPreviewWidget(QWidget):
    """五等分预览：控件比例锁定 770×449，画布铺满控件；深色遮罩盖住槽间黑缝，
    5 个竖槽透出画面；动态素材逐帧播放。
    拖拽平移 / Shift+拖拽旋转 / 滚轮缩放 / 双击复位，输出与实际切割共用 quint_stage_image。"""

    viewChanged = Signal(tuple)

    def __init__(self):
        super().__init__()
        self.src = None
        self.view = QUINT_DEFAULT_VIEW
        self._drag_pos = None
        self._drag_view = None
        self.aspect = QUINT_W / QUINT_H
        self.setMinimumSize(280, 140)
        # 预览收窄：原来会撑满整个左栏（见 _build_quint_page），770×449 被放得又宽又胖。
        # 这里给个上限，让画布保持小巧居中；只影响显示，不影响输出规格。
        self.setMaximumWidth(520)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setStyleSheet("background:#1b2838; border:1px solid #365264; border-radius:4px;")
        self.setToolTip("拖拽移动 · Shift+拖拽旋转 · 滚轮缩放 · 双击复位")

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, w):
        return max(140, min(700, int(w / self.aspect)))

    def sizeHint(self):
        # 居中对齐时布局用 sizeHint 决定尺寸；给个固定小尺寸，别回退到 minimumSize
        return QSize(520, int(520 / self.aspect))

    def set_image(self, img, keep_cache=False, logical_size=None):
        self.src = img
        self.update()

    def set_view(self, view, emit=False):
        """外部（滑块 / 重置按钮）设置取景参数。"""
        self.view = quint_normalize_view(view)
        self.update()
        if emit:
            self.viewChanged.emit(self.view)

    # ---- 鼠标直接取景 ----
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.position()
            self._drag_view = self.view
            self.setCursor(QCursor(Qt.ClosedHandCursor))
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_pos is None or self.src is None:
            return
        d = event.position() - self._drag_pos
        dx0, dy0, zoom0, angle0 = self._drag_view
        if event.modifiers() & Qt.ShiftModifier:
            # 水平位移映射为旋转角度，约 200px 转 90°
            angle = angle0 + d.x() * 0.45
            while angle > 180.0:
                angle -= 360.0
            while angle < -180.0:
                angle += 360.0
            self.set_view((dx0, dy0, zoom0, angle), emit=True)
        else:
            # 屏幕像素换算回 770×449 舞台坐标
            factor = QUINT_W / max(1, self.width())
            self.set_view((dx0 + d.x() * factor, dy0 + d.y() * factor,
                           zoom0, angle0), emit=True)
        event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_pos = None
            self._drag_view = None
            self.setCursor(QCursor(Qt.ArrowCursor))
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def wheelEvent(self, event):
        if self.src is None:
            return
        dx, dy, zoom, angle = self.view
        zoom = max(0.2, min(4.0, zoom * (1.12 if event.angleDelta().y() > 0 else 1 / 1.12)))
        self.set_view((dx, dy, zoom, angle), emit=True)
        event.accept()

    def mouseDoubleClickEvent(self, event):
        self.set_view(QUINT_DEFAULT_VIEW, emit=True)
        event.accept()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor(theme_color("panel", "#1b2838")))

        if self.src is None:
            painter.setPen(QColor(theme_color("muted", "#8fa8bd")))
            painter.setFont(QFont("Microsoft YaHei UI", 12))
            painter.drawText(self.rect(), Qt.AlignCenter,
                             "把视频 / GIF / 图片拖进来，或点下方按钮选择")
            return

        W, H = self.width(), self.height()
        # 画布固定 770×449，控件比例已锁定，画布直接铺满整个控件
        disp_w, disp_h = W, H
        ox, oy = 0, 0
        sx_scale, sy_scale = disp_w / QUINT_W, disp_h / QUINT_H

        # 底图：与静态 / 动态输出走同一个取景函数，所见即所得
        stage = quint_stage_image(self.src, self.view)
        raw = stage.convert("RGBA").tobytes("raw", "RGBA")  # copy，防止 QImage 悬空崩溃
        qimg = QImage(raw, QUINT_W, QUINT_H, QImage.Format_RGBA8888).copy()
        painter.drawPixmap(ox, oy, QPixmap.fromImage(qimg).scaled(
            disp_w, disp_h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation))

        # 遮罩：整块画布压暗，只在 5 个切片槽位挖洞透出
        mask = QPainterPath()
        mask.addRect(QRectF(ox, oy, disp_w, disp_h))
        for x, y, w, h in quint_segments():
            hole = QPainterPath()
            hole.addRect(QRectF(ox + x * sx_scale, oy + y * sy_scale,
                                max(1.0, w * sx_scale), max(1.0, h * sy_scale)))
            mask = mask.subtracted(hole)
        painter.fillPath(mask, QColor(18, 21, 26, 150))

        # 槽位编号
        painter.setPen(QColor(theme_color("muted", "#a9c4dc")))
        painter.setFont(QFont("Microsoft YaHei UI", 9))
        for i, (x, y, w, h) in enumerate(quint_segments()):
            painter.drawText(QRectF(ox + x * sx_scale, oy + 4, w * sx_scale, 18),
                             Qt.AlignHCenter, f"{i + 1}")
