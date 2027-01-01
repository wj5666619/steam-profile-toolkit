"""图层裁剪对话框：对选中的图片 / GIF（雪碧图）做矩形裁剪或恢复原图。

不负责：写入图层素材（由 TemplateEditor.crop_apply 完成）。
调用方：ui.widgets.template_editor"""
from PIL import Image
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QShortcut, QKeySequence
from PySide6.QtWidgets import (
    QDialog,
    QWidget,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QSpinBox,
    QFormLayout,
    QComboBox,
)
from wj5666619.ui.theme.apply import theme_color


def _pix(im):
    return QImage(im.tobytes(), *im.size, QImage.Format_RGBA8888).copy()


class CropCanvas(QWidget):
    """显示待裁剪图，支持拖动框选裁剪区域（画布坐标即原图像素坐标）。"""

    def __init__(self, im):
        super().__init__()
        self.im = im
        self.frame = 0
        self.selection = (0, 0, im.width, im.height)
        self.anchor = None
        self.setMinimumSize(360, 300)
        self.setCursor(Qt.CrossCursor)

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(theme_color("input", "#101722")))
        w, h = self.im.size
        k = min((self.width() - 24) / max(1, w), (self.height() - 24) / max(1, h))
        k = max(0.01, k)
        ox = (self.width() - w * k) / 2
        oy = (self.height() - h * k) / 2
        self.k, self.ox, self.oy = k, ox, oy
        img = _pix(self.im)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.drawImage(QRectF(ox, oy, w * k, h * k), img)
        p.setPen(QPen(QColor("#5ad6ff"), 1.5))
        p.drawRect(QRectF(ox, oy, w * k, h * k))
        x0, y0, x1, y1 = self.selection
        p.setPen(QPen(QColor("#ff4d8d"), 2))
        p.setBrush(QColor(255, 77, 141, 40))
        p.drawRect(QRectF(ox + x0 * k, oy + y0 * k, (x1 - x0) * k, (y1 - y0) * k))
        p.end()

    def to_image(self, pos):
        w, h = self.im.size
        x = round((pos.x() - self.ox) / self.k)
        y = round((pos.y() - self.oy) / self.k)
        return max(0, min(w, x)), max(0, min(h, y))

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.anchor = self.to_image(event.position())
            self.selection = (*self.anchor, self.anchor[0], self.anchor[1])
            self.update()

    def mouseMoveEvent(self, event):
        if self.anchor:
            x, y = self.to_image(event.position())
            ax, ay = self.anchor
            self.selection = (min(ax, x), min(ay, y), max(ax, x), max(ay, y))
            self.update()

    def mouseReleaseEvent(self, event):
        self.anchor = None
        self.update()

    def set_box(self, box):
        x0, y0, x1, y1 = box
        self.selection = (max(0, x0), max(0, y0), max(1, x1), max(1, y1))
        self.update()


class CropDialog(QDialog):
    """裁剪对话框。

    base_im: 原图层素材（静态图就是整张图；GIF 是横向雪碧图）
    frame_w: 单帧宽度（静态图时等于 base_im.width）
    gif_frames: 帧时长列表（静态图为空）
    """

    def __init__(self, parent, base_im, frame_w, gif_frames):
        super().__init__(parent)
        self.setWindowTitle("裁剪图层")
        self.im = base_im
        self.frame_w = frame_w
        self.gif_frames = list(gif_frames or [])
        self.is_gif = bool(self.gif_frames)
        self.selection = (0, 0, frame_w, base_im.height)
        self.canvas = CropCanvas(self.im)

        layout = QVBoxLayout(self)
        layout.addWidget(self.canvas, 1)

        form = QFormLayout()
        self.x = QSpinBox()
        self.y = QSpinBox()
        self.w = QSpinBox()
        self.h = QSpinBox()
        for s in (self.x, self.y, self.w, self.h):
            s.setRange(0, 100000)
            s.setKeyboardTracking(False)
        form.addRow("X", self.x)
        form.addRow("Y", self.y)
        form.addRow("宽", self.w)
        form.addRow("高", self.h)
        layout.addLayout(form)

        row = QHBoxLayout()
        self.info = QLabel()
        row.addWidget(self.info, 1)
        if self.is_gif:
            self.frame_box = QComboBox()
            self.frame_box.addItems(
                [f"第 {i + 1} 帧" for i in range(len(self.gif_frames))]
            )
            self.frame_box.currentIndexChanged.connect(self.show_frame)
            row.addWidget(self.frame_box)
        layout.addLayout(row)

        buttons = QHBoxLayout()
        self.reset_btn = QPushButton("重置")
        self.reset_btn.clicked.connect(self.reset_box)
        self.restore_btn = QPushButton("恢复原图")
        self.restore_btn.clicked.connect(lambda: self._set_removed(True))
        buttons.addWidget(self.reset_btn)
        buttons.addWidget(self.restore_btn)
        buttons.addStretch()
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        self.ok_btn = QPushButton("应用裁剪")
        self.ok_btn.setDefault(True)
        self.ok_btn.clicked.connect(self.accept)
        buttons.addWidget(self.cancel_btn)
        buttons.addWidget(self.ok_btn)
        layout.addLayout(buttons)

        QShortcut(QKeySequence("Escape"), self, activated=self.reject)
        QShortcut(QKeySequence("Return"), self, activated=self.accept)

        for s in (self.x, self.y, self.w, self.h):
            s.valueChanged.connect(self._sync_from_spins)
        self.canvas.selection = self.selection
        self.removed = False
        self.show_frame(0)
        self._fill_spins()

    def _end_frame(self, idx):
        return min(self.frame_w * (idx + 1), self.im.width)

    def show_frame(self, idx):
        self.frame = max(0, min(len(self.gif_frames) - 1, idx))
        if self.is_gif:
            x0 = self.frame * self.frame_w
            # 只显示当前帧（沿用同一裁剪框）
            base = Image.new("RGBA", (self.frame_w, self.im.height), (0, 0, 0, 0))
            base.paste(self.im.crop((x0, 0, self._end_frame(self.frame), self.im.height)), (0, 0))
            self.canvas.im = base
            self.canvas.selection = self.selection
            self.canvas.update()
            self.info.setText(f"GIF · {len(self.gif_frames)} 帧 · 每帧 {self.frame_w}×{self.im.height}")
        else:
            self.info.setText(f"图片 · {self.im.width}×{self.im.height}")

    def _fill_spins(self):
        x0, y0, x1, y1 = self.selection
        max_w, max_h = self.frame_w, self.im.height
        blockers = (self.x, self.y, self.w, self.h)
        for s in blockers:
            s.blockSignals(True)
        self.x.setRange(0, max(0, max_w - 1))
        self.y.setRange(0, max(0, max_h - 1))
        self.w.setRange(1, max_w)
        self.h.setRange(1, max_h)
        self.x.setValue(x0)
        self.y.setValue(y0)
        self.w.setValue(max(1, x1 - x0))
        self.h.setValue(max(1, y1 - y0))
        for s in blockers:
            s.blockSignals(False)

    def _sync_from_spins(self):
        x0 = max(0, min(self.frame_w - 1, self.x.value()))
        y0 = max(0, min(self.im.height - 1, self.y.value()))
        w = max(1, min(self.frame_w - x0, self.w.value()))
        h = max(1, min(self.im.height - y0, self.h.value()))
        self.selection = (x0, y0, x0 + w, y0 + h)
        self.canvas.selection = self.selection
        self.canvas.update()

    def reset_box(self):
        self.selection = (0, 0, self.frame_w, self.im.height)
        self._fill_spins()
        self.canvas.selection = self.selection
        self.canvas.update()

    def _set_removed(self, v):
        self.removed = bool(v)

    def apply(self):
        """按当前选择裁剪雪碧图（GIF）或整张图，返回新素材图像。

        返回 None 表示用户点了「恢复原图」（由编辑器清除裁剪记录）。
        """
        if self.removed:
            return None
        x0, y0, x1, y1 = self.selection
        x1 = min(self.frame_w, max(x0 + 1, x1))
        y1 = min(self.im.height, max(y0 + 1, y1))
        if not self.is_gif:
            return self.im.crop((x0, y0, x1, y1)).convert("RGBA")
        out = Image.new("RGBA", ((x1 - x0) * len(self.gif_frames), y1 - y0), (0, 0, 0, 0))
        for i in range(len(self.gif_frames)):
            base = self.im.crop(
                (i * self.frame_w, 0, min(self.im.width, (i + 1) * self.frame_w), self.im.height)
            )
            piece = base.crop((x0, y0, x1, y1)).convert("RGBA")
            out.paste(piece, (i * (x1 - x0), 0))
        return out
