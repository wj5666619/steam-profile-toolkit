"""缩略图时间轨道：入出点、播放头、刻度。

不负责：不做裁剪或解码。
调用方：ui.pages"""

from PySide6.QtCore import QPointF
from PySide6.QtCore import QRectF
from PySide6.QtCore import Qt
from PySide6.QtCore import Signal
from PySide6.QtGui import QColor
from PySide6.QtGui import QCursor
from PySide6.QtGui import QFont
from PySide6.QtGui import QMouseEvent
from PySide6.QtGui import QPainter
from PySide6.QtGui import QPainterPath
from PySide6.QtGui import QPen
from PySide6.QtWidgets import QSizePolicy
from PySide6.QtWidgets import QWidget

from wj5666619.common.format import fmt_time
from wj5666619.ui.theme.apply import theme_color



# ---------------------------------------------------------------- 时间轨道 ----
class TimelineWidget(QWidget):
    """视频片段选择轨道：缩略图铺底 + 时间刻度 + 可拖入/出点手柄 + 播放头。
    鼠标点击轨道定位播放头；拖两端手柄改入出点；所有交互通过信号通知主窗口。
    """

    inChanged = Signal(float)
    outChanged = Signal(float)
    seekRequested = Signal(float)     # 点击/拖动播放头 → 请求精确抽帧
    playRequested = Signal()          # 点播放按钮

    MARGIN = 10       # 左右内边距
    TRACK_TOP = 26    # 轨道绘图区顶部（上方留刻度）
    TRACK_H = 64      # 轨道高度

    def __init__(self):
        super().__init__()
        self.duration = 0.0
        self.in_point = 0.0
        self.out_point = 0.0
        self.playhead = 0.0
        self.thumbs = []          # [(time_sec, QPixmap)]
        self._drag = None         # None / 'in' / 'out' / 'head'
        self.static_mode = False  # 静态图片 / 单帧素材：无需选择片段
        self.setMinimumSize(320, 120)
        self.setMaximumHeight(130)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setStyleSheet("background:#12151a; border:1px solid #365264; border-radius:4px;")
        self.setMouseTracking(True)

    def reset(self, duration, static_mode=False):
        self.duration = max(0.0, duration)
        self.in_point = 0.0
        self.out_point = self.duration
        self.playhead = 0.0
        self.thumbs = []
        self._drag = None
        self.static_mode = static_mode
        self.update()

    def add_thumbs(self, items):
        """批量追加 (time, QPixmap) 缩略图。"""
        self.thumbs.extend(items)
        self.update()

    def set_playhead(self, t):
        self.playhead = max(0.0, min(self.duration, t))
        self.update()

    # ---- 时间 <-> 像素 ----
    def _track_rect(self):
        return QRectF(self.MARGIN, self.TRACK_TOP,
                      max(1.0, self.width() - 2 * self.MARGIN), self.TRACK_H)

    def _t2x(self, t):
        r = self._track_rect()
        if self.duration <= 0:
            return r.left()
        return r.left() + (t / self.duration) * r.width()

    def _x2t(self, x):
        r = self._track_rect()
        if r.width() <= 0:
            return 0.0
        return max(0.0, min(self.duration, (x - r.left()) / r.width() * self.duration))

    # ---- 鼠标交互 ----
    def _handle_positions(self):
        r = self._track_rect()
        return {"in": self._t2x(self.in_point), "out": self._t2x(self.out_point),
                "head": self._t2x(self.playhead), "top": r.top(), "bottom": r.bottom()}

    def mousePressEvent(self, event: QMouseEvent):
        if self.duration <= 0 or event.button() != Qt.LeftButton:
            return
        pos = event.position()
        h = self._handle_positions()
        # 手柄热区：入点/出点 ±8px，播放头 ±6px（播放头优先，避免重叠时抢不到）
        if abs(pos.x() - h["head"]) <= 7 and self.playhead > 0.05:
            self._drag = "head"
        elif abs(pos.x() - h["in"]) <= 8:
            self._drag = "in"
        elif abs(pos.x() - h["out"]) <= 8:
            self._drag = "out"
        else:
            # 轨道内点击 → 移动播放头
            r = self._track_rect()
            if r.contains(pos):
                self._drag = "head"
                self.set_playhead(self._x2t(pos.x()))
                self.seekRequested.emit(self.playhead)
            return
        self.setCursor(QCursor(Qt.ClosedHandCursor))

    def mouseMoveEvent(self, event: QMouseEvent):
        if not self._drag:
            # 悬停提示光标
            pos = event.position()
            h = self._handle_positions()
            near = (abs(pos.x() - h["in"]) <= 8 or abs(pos.x() - h["out"]) <= 8
                    or abs(pos.x() - h["head"]) <= 7)
            self.setCursor(QCursor(Qt.ClosedHandCursor if near else Qt.ArrowCursor))
            return
        # 关键：拖拽过程中绝不触发 seek。AV1 每次 ffmpeg seek 要 0.3~3 秒，
        # 每个 mouseMove 都 seek 会瞬间累积几十个解码进程，CPU 爆满导致卡死。
        # 拖的时候只更新手柄位置和播放头（纯绘制，<2ms），松手时统一 seek 一次。
        t = self._x2t(event.position().x())
        if self._drag == "in":
            self.in_point = max(0.0, min(t, self.out_point - 0.1))
            self.inChanged.emit(self.in_point)
            self.set_playhead(self.in_point)
        elif self._drag == "out":
            self.out_point = min(self.duration, max(t, self.in_point + 0.1))
            self.outChanged.emit(self.out_point)
            self.set_playhead(self.out_point)
        else:
            self.set_playhead(t)

    def mouseReleaseEvent(self, event: QMouseEvent):
        drag = self._drag
        self._drag = None
        self.setCursor(QCursor(Qt.ArrowCursor))
        # 松手时才 seek 一次到最终位置（拖动入点/出点/播放头都是）
        if drag:
            t = self.in_point if drag == "in" else self.out_point if drag == "out" else self.playhead
            self.seekRequested.emit(t)

    # ---- 绘制 ----
    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor(theme_color("panel", "#12151a")))

        if self.duration <= 0:
            painter.setPen(QColor(theme_color("muted", "#6b8299")))
            painter.setFont(QFont("Microsoft YaHei UI", 10))
            empty_text = ("静态图片 / 单帧素材，无需选择片段" if self.static_mode
                          else "导入视频后，这里显示缩略图轨道，可拖动手柄选择片段")
            painter.drawText(self.rect(), Qt.AlignCenter, empty_text)
            return

        r = self._track_rect()

        # 缩略图铺底：按每张的时间位置摆放，宽度按相邻间隔均分
        if self.thumbs:
            n = len(self.thumbs)
            slot_w = r.width() / n
            for i, (_, pm) in enumerate(self.thumbs):
                if pm is None:
                    continue
                x = r.left() + i * slot_w
                # PySide6 没有 drawPixmap(QRectF, QPixmap) 重载；用整数坐标 + 预缩放
                scaled = pm.scaled(max(1, int(slot_w) + 1), max(1, int(r.height())),
                                   Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
                painter.drawPixmap(int(x), int(r.top()), scaled)
        else:
            painter.fillRect(r, QColor(theme_color("panel", "#1b2838")))
            painter.setPen(QColor(theme_color("muted", "#6b8299")))
            painter.setFont(QFont("Microsoft YaHei UI", 10))
            painter.drawText(r, Qt.AlignCenter, "正在生成缩略图...")

        # 选区外压暗：左段 + 右段
        xin, xout = self._t2x(self.in_point), self._t2x(self.out_point)
        dim = QColor(18, 21, 26, 175)
        if xin > r.left() + 1:
            painter.fillRect(QRectF(r.left(), r.top(), xin - r.left(), r.height()), dim)
        if xout < r.right() - 1:
            painter.fillRect(QRectF(xout, r.top(), r.right() - xout, r.height()), dim)

        # 选区高亮边框
        pen = QPen(QColor(theme_color("accent", "#4fc3f7")), 2)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawRect(QRectF(xin, r.top(), max(2.0, xout - xin), r.height()))

        # 入点/出点手柄（梯形把手 + 竖线）
        for x, label, color in ((xin, "入", theme_color("accent", "#4fc3f7")), (xout, "出", "#ffb74d")):
            painter.fillRect(QRectF(x - 1, r.top() - 4, 2, r.height() + 8), QColor(color))
            tri = QPainterPath()
            tri.moveTo(x - 7, r.top() - 10)
            tri.lineTo(x + 7, r.top() - 10)
            tri.lineTo(x + 7, r.top() - 4)
            tri.lineTo(x, r.top() + 2)
            tri.lineTo(x - 7, r.top() - 4)
            tri.closeSubpath()
            painter.fillPath(tri, QColor(color))
            painter.setPen(QColor("#0d1117"))
            painter.setFont(QFont("Microsoft YaHei UI", 8))
            painter.drawText(QRectF(x - 7, r.top() - 10, 14, 10), Qt.AlignCenter, label)

        # 播放头（黄色竖线 + 顶部时间气泡）
        xh = self._t2x(self.playhead)
        painter.setPen(QPen(QColor("#ffd54f"), 2))
        painter.drawLine(QPointF(xh, r.top() - 4), QPointF(xh, r.bottom() + 4))
        bubble = fmt_time(self.playhead)
        painter.setFont(QFont("Consolas", 8))
        tw = painter.fontMetrics().horizontalAdvance(bubble) + 8
        bx = max(0.0, min(self.width() - tw, xh - tw / 2))
        painter.fillRect(QRectF(bx, 2, tw, 14), QColor("#ffd54f"))
        painter.setPen(QColor("#0d1117"))
        painter.drawText(QRectF(bx, 2, tw, 14), Qt.AlignCenter, bubble)

        # 时间刻度（轨道下方，均匀 6 格）
        painter.setPen(QColor(theme_color("muted", "#8fa8bd")))
        painter.setFont(QFont("Consolas", 8))
        for i in range(7):
            t = self.duration * i / 6
            x = r.left() + r.width() * i / 6
            painter.drawLine(QPointF(x, r.bottom() + 2), QPointF(x, r.bottom() + 6))
            label = fmt_time(t)
            lw = painter.fontMetrics().horizontalAdvance(label)
            lx = max(0.0, min(self.width() - lw, x - lw / 2))
            painter.drawText(QRectF(lx, r.bottom() + 7, lw, 12), Qt.AlignLeft, label)
