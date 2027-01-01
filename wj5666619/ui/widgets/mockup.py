"""Steam 资料页槽位示意 mockup。

在一个小画板里画出主页顶部头像/昵称条与内容列，把当前素材按所选展柜格式
贴进对应槽位卡片，让用户在切割前直观看到成品在主页上的相对位置与比例。

不负责：不生成产物、不做取景裁切；几何布局统一走 media.geometry.mockup_layout。
调用方：ui.pages.*
"""

from PySide6.QtCore import QRectF
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtGui import QFont
from PySide6.QtGui import QImage
from PySide6.QtGui import QPainter
from PySide6.QtGui import QPainterPath
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QSizePolicy
from PySide6.QtWidgets import QWidget

from wj5666619.media.geometry import mockup_layout
from wj5666619.ui.theme.apply import theme_color


class ProfileMockupWidget(QWidget):
    """资料页槽位示意预览。

    ``set_kind("quint" | "featured" | "background")`` 切换格式；
    ``set_image(pil_img)`` 喂当前素材帧。background 为背景通栏，素材铺满全幅、
    顶部头像/昵称条叠加；其余为槽位卡片模式。几何布局统一走几何层。
    """

    def __init__(self, kind="quint"):
        super().__init__()
        self.src = None
        self._pm = None
        self.kind = kind
        self.setMinimumSize(240, 150)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setStyleSheet(
            "background:#1b2838; border:1px solid #365264; border-radius:4px;")
        self.setToolTip("成品在资料页中的槽位示意")

    def set_kind(self, kind):
        if kind != self.kind:
            self.kind = kind
            self.update()

    def set_image(self, img):
        if img is None:
            self.src = None
            self._pm = None
            self.update()
            return
        try:
            rgba = img.convert("RGBA")
            raw = rgba.tobytes("raw", "RGBA")  # copy 防悬空：临时 bytes 被 GC 后不崩
            qimg = QImage(raw, rgba.width, rgba.height,
                          QImage.Format_RGBA8888).copy()
            self._pm = QPixmap.fromImage(qimg)
        except Exception:
            self._pm = None
        self.src = img
        self.update()

    # ------------------------------------------------------------ 绘制 ----
    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor(theme_color("panel", "#1b2838")))

        W, H = self.width(), self.height()
        layout = mockup_layout(self.kind, W, H, gap=8, header_h=max(28, int(H * 0.16)))
        header, slots = layout["header"], layout["slots"]

        if self.kind == "background":
            self._draw_background(painter, W, H, header)
            return

        self._draw_header(painter, header)

        if self._pm is None or self.src is None:
            painter.setPen(QColor(theme_color("muted", "#8fa8bd")))
            painter.setFont(QFont("Microsoft YaHei UI", 10))
            painter.drawText(QRectF(0, header[3] + 6, W, 24),
                             Qt.AlignCenter, "导入素材后在这里预览主页槽位")
            self._draw_slot_frames(painter, slots, None)
            return

        self._draw_slot_frames(painter, slots, self._pm)

    def _draw_background(self, painter, W, H, header):
        """背景通栏：素材 cover 铺满，顶部叠半透明条与头像/昵称占位。"""
        if self._pm is not None:
            fit = self._pm.scaled(W, H, Qt.KeepAspectRatioByExpanding,
                                  Qt.SmoothTransformation)
            painter.drawPixmap((W - fit.width()) // 2, (H - fit.height()) // 2, fit)
        else:
            painter.setPen(QColor(theme_color("muted", "#8fa8bd")))
            painter.setFont(QFont("Microsoft YaHei UI", 10))
            painter.drawText(QRectF(0, 0, W, H), Qt.AlignCenter,
                             "导入背景后在这里预览主页效果")
        hx, hy, hw, hh = header
        if hh > 0:
            painter.fillRect(QRectF(hx, hy, hw, hh), QColor(0, 0, 0, 90))
        self._draw_header(painter, header)

    def _draw_header(self, painter, header):
        hx, hy, hw, hh = header
        if hh <= 0:
            return
        # 头像占位圆
        avatar_d = int(hh * 0.62)
        ax = hx + 12
        ay = hy + (hh - avatar_d) // 2
        painter.setBrush(QColor(theme_color("muted", "#8fa8bd")))
        painter.setPen(Qt.NoBrush)
        painter.drawEllipse(QRectF(ax, ay, avatar_d, avatar_d))
        # 昵称占位条
        bar_x = ax + avatar_d + 10
        bar_w = min(int(hw * 0.32), 150)
        bar_h = max(6, int(hh * 0.22))
        bar_y = hy + (hh - bar_h) // 2
        painter.setBrush(QColor(theme_color("muted", "#8fa8bd")))
        painter.drawRoundedRect(QRectF(bar_x, bar_y, bar_w, bar_h),
                                bar_h / 2, bar_h / 2)
        # 标题（格式名）放右侧
        painter.setPen(QColor(theme_color("muted", "#8fa8bd")))
        painter.setFont(QFont("Microsoft YaHei UI", 8))
        painter.drawText(QRectF(0, hy, hw - 8, hh),
                         Qt.AlignRight | Qt.AlignVCenter, self._title())

    def _title(self):
        return mockup_layout(self.kind, 1, 1)["label"]

    def _draw_slot_frames(self, painter, slots, pm):
        accent = QColor(theme_color("accent", "#66a3d2"))
        for i, (x, y, w, h) in enumerate(slots):
            if pm is not None:
                fit = pm.scaled(w, h, Qt.KeepAspectRatioByExpanding,
                                Qt.SmoothTransformation)
                dx = x + (w - fit.width()) // 2
                dy = y + (h - fit.height()) // 2
                painter.save()
                clip = QPainterPath()
                clip.addRect(QRectF(x, y, w, h))
                painter.setClipPath(clip)
                painter.drawPixmap(dx, dy, fit)
                painter.restore()
            else:
                painter.fillRect(QRectF(x, y, w, h),
                                 QColor(theme_color("background", "#0d1117")))
            # 描边 + 序号
            painter.setPen(accent)
            painter.setBrush(Qt.NoBrush)
            painter.drawRect(QRectF(x, y, w, h))
            if len(slots) > 1:
                painter.setFont(QFont("Microsoft YaHei UI", 8))
                painter.drawText(QRectF(x, y + 2, w, 14),
                                 Qt.AlignHCenter, str(i + 1))
