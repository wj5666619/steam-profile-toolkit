"""背景遮罩预览与坐标换算。

不负责：不负责实际切割。
调用方：ui.pages.crop_page"""

import math
import time

from PIL import ImageFilter
from PySide6.QtCore import QPointF
from PySide6.QtCore import QRect
from PySide6.QtCore import QRectF
from PySide6.QtCore import QTimer
from PySide6.QtCore import Qt
from PySide6.QtCore import Signal
from PySide6.QtGui import QColor
from PySide6.QtGui import QFont
from PySide6.QtGui import QImage
from PySide6.QtGui import QPainter
from PySide6.QtGui import QPainterPath
from PySide6.QtGui import QPen
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QSizePolicy
from PySide6.QtWidgets import QWidget

from wj5666619.media.geometry import calc_specs
from wj5666619.media.geometry import crop_box
from wj5666619.ui.theme.apply import theme_color



# ---------------------------------------------------------------- 预览控件 ----
class PreviewWidget(QWidget):
    """自绘预览：控件宽高比锁定素材比例，图完整铺满无黑边；
    比例被布局压扁时自动用高斯模糊背景兜底，仍是 steam.design 式遮罩 + 挖洞。
    动态素材由 PreviewPlayer 逐帧调用 set_image(keep_cache=True) 播放。
    支持自定义贴图图层：可拖动/任意拉伸，层级在遮罩之下。"""

    stickersChanged = Signal()        # 图层增删改或位置变化（通知主窗刷新列表/状态）
    selectedChanged = Signal()        # 预览里点选贴图（通知主窗同步列表高亮）

    def __init__(self):
        super().__init__()
        self.src = None
        self._pixmap = None
        self._blur = None
        self.aspect = 16 / 9          # 控件目标宽高比 = 素材比例
        self.logical_size = (0, 0)    # 素材原始尺寸（遮罩坐标按它换算）
        self.full_view = False        # False=默认铺满素材 / True=完整遮罩视图（含超出背景的下沿）
        # ---- 自定义贴图图层 ----
        self.stickers = []            # list[StickerLayer]，list 顺序 = z 序（后者在上）
        self.selected = None          # 当前选中的 StickerLayer
        self._place = (0, 0, 1.0, 1.0)  # 背景绘制原点与缩放 (ox, oy, sx, sy)，鼠标换算用
        self._drag = None             # (mode, handle, start_logical, orig_rect)
        self._pm_cache = {}           # id(PIL frame) -> QPixmap，避免每帧重复转换
        self._anim_t0 = time.monotonic() * 1000.0
        self._anim_timer = QTimer(self)
        self._anim_timer.timeout.connect(self._on_anim_tick)
        self._anim_timer.setInterval(60)
        self.setMouseTracking(True)
        self.setMinimumSize(280, 140)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setStyleSheet("background:#1b2838; border:1px solid #365264; border-radius:4px;")

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, w):
        # 按素材比例算高度；极端比例做上下限保护，超出部分交给模糊兜底
        return max(140, min(820, int(w / max(0.01, self.aspect))))

    def set_full_view(self, on):
        """切换完整遮罩视图：遮罩层固定 976×1290 完整显示，背景与遮罩同比缩放、同原点。"""
        on = bool(on)
        if on == self.full_view:
            return
        self.full_view = on
        self.update()

    # ------------------------------------------------------------ 贴图图层 ----
    def set_stickers(self, layers):
        self.stickers = list(layers or [])
        self.selected = None
        self._pm_cache.clear()
        self._anim_t0 = time.monotonic() * 1000.0
        any_anim = any(getattr(s, "is_animated", False) for s in self.stickers)
        if any_anim and not self._anim_timer.isActive():
            self._anim_timer.start()
        elif not any_anim and self._anim_timer.isActive():
            self._anim_timer.stop()
        self.update()

    def _on_anim_tick(self):
        """GIF 贴图按自身帧时长推进，仅重绘（不重解码）。"""
        if any(getattr(s, "is_animated", False) for s in self.stickers):
            self.update()

    def _elapsed_ms(self):
        return time.monotonic() * 1000.0 - self._anim_t0

    def _frame_pixmap(self, frame):
        """PIL 帧 → QPixmap，按对象 id 缓存（GIF 帧对象复用）。"""
        key = id(frame)
        pm = self._pm_cache.get(key)
        if pm is None:
            try:
                rgba = frame.convert("RGBA")
                raw = rgba.tobytes("raw", "RGBA")
                qimg = QImage(raw, rgba.width, rgba.height, QImage.Format_RGBA8888).copy()
                pm = QPixmap.fromImage(qimg)
            except Exception:
                return None
            if len(self._pm_cache) > 400:
                self._pm_cache.clear()
            self._pm_cache[key] = pm
        return pm

    def _screen_rect(self, st):
        """逻辑坐标 → 控件屏幕坐标矩形。"""
        ox, oy, sx, sy = self._place
        return QRectF(ox + st.x * sx, oy + st.y * sy,
                      max(1.0, st.w * sx), max(1.0, st.h * sy))

    # 8 向缩放柄在框内的归一化位置；(fx-0.5, fy-0.5) 即相对中心的偏移
    _HANDLES = (("nw", 0, 0), ("n", 0.5, 0), ("ne", 1, 0), ("e", 1, 0.5),
                ("se", 1, 1), ("s", 0.5, 1), ("sw", 0, 1), ("w", 0, 0.5))
    ROT_DIST = 28.0        # 旋转柄离框上边的距离（屏幕像素）

    def _sticker_center(self, st):
        r = self._screen_rect(st)
        return QPointF(r.left() + r.width() / 2.0, r.top() + r.height() / 2.0)

    def _rotated_point(self, center, lx, ly, rot):
        """局部偏移 (lx,ly) 绕 center 顺时针旋转 rot 度 → 屏幕点。"""
        a = math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)
        return QPointF(center.x() + lx * ca - ly * sa,
                       center.y() + lx * sa + ly * ca)

    def _handle_positions(self, st):
        """所有柄的屏幕坐标（含旋转柄 'rot'），随贴图旋转角一起转。"""
        r = self._screen_rect(st)
        c = self._sticker_center(st)
        rot = getattr(st, "rot", 0.0)
        pts = {}
        for name, fx, fy in self._HANDLES:
            pts[name] = self._rotated_point(
                c, (fx - 0.5) * r.width(), (fy - 0.5) * r.height(), rot)
        pts["rot"] = self._rotated_point(
            c, 0.0, -r.height() / 2.0 - self.ROT_DIST, rot)
        return pts

    @staticmethod
    def _unrotated_screen(pos, center, rot):
        """屏幕点反向旋转到「贴图未旋转」坐标系（绕框中心）。"""
        a = math.radians(rot)
        ca, sa = math.cos(a), math.sin(a)
        dx, dy = pos.x() - center.x(), pos.y() - center.y()
        return QPointF(center.x() + dx * ca + dy * sa,
                       center.y() - dx * sa + dy * ca)

    def _logical(self, sp):
        """屏幕点 → 背景原图像素坐标。"""
        ox, oy, sx, sy = self._place
        return (sp.x() - ox) / sx, (sp.y() - oy) / sy

    def _hit_test(self, pos):
        """自顶向下命中贴图，返回 (layer, handle)：'rot'=旋转柄，其余为 8 向缩放柄。"""
        if self.selected is not None:
            pts = self._handle_positions(self.selected)
            rp = pts["rot"]
            if abs(pos.x() - rp.x()) <= 10 and abs(pos.y() - rp.y()) <= 10:
                return self.selected, "rot"
            for name, _, _ in self._HANDLES:
                hp = pts[name]
                if abs(pos.x() - hp.x()) <= 7 and abs(pos.y() - hp.y()) <= 7:
                    return self.selected, name
        for st in reversed(self.stickers):
            r = self._screen_rect(st)
            un = self._unrotated_screen(
                pos, self._sticker_center(st), getattr(st, "rot", 0.0))
            if r.contains(un):
                return st, "move"
        return None, None

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.stickers:
            st, handle = self._hit_test(event.position())
            if st is not None:
                self.selected = st
                rot0 = getattr(st, "rot", 0.0)
                center = self._sticker_center(st)
                lx, ly = self._logical(event.position())
                un = self._unrotated_screen(event.position(), center, rot0)
                ulx, uly = self._logical(un)
                ptr_ang = math.atan2(event.position().y() - center.y(),
                                     event.position().x() - center.x())
                self._drag = {
                    "handle": handle,
                    "start_logical": (lx, ly),   # move 用世界坐标
                    "start_unrot": (ulx, uly),   # 缩放用未旋转坐标
                    "center": center,            # 拖动中冻结中心，避免换算漂移
                    "ptr_angle": ptr_ang,        # 旋转起始指针角
                    "orig": (st.x, st.y, st.w, st.h, rot0),
                }
                self.update()
                self.selectedChanged.emit()
                return
        self.selected = None
        self.update()
        self.selectedChanged.emit()

    def mouseMoveEvent(self, event):
        # 悬停光标
        if self._drag is None and self.stickers:
            _, handle = self._hit_test(event.position())
            self.setCursor(Qt.CrossCursor if handle == "rot" else
                           Qt.SizeFDiagCursor if handle in ("nw", "se") else
                           Qt.SizeBDiagCursor if handle in ("ne", "sw") else
                           Qt.SizeHorCursor if handle in ("e", "w") else
                           Qt.SizeVerCursor if handle in ("n", "s") else
                           Qt.SizeAllCursor if handle == "move" else Qt.ArrowCursor)
        if self._drag is None:
            return
        d = self._drag
        handle = d["handle"]
        x0, y0, w0, h0, rot0 = d["orig"]
        st = self.selected
        if st is None:
            return
        if handle == "rot":
            # 以指针相对框中心的角位移旋转，Shift 吸附到 15° 整数档
            c = d["center"]
            ang = math.atan2(event.position().y() - c.y(),
                             event.position().x() - c.x())
            deg = rot0 + math.degrees(ang - d["ptr_angle"])
            deg = (deg + 180.0) % 360.0 - 180.0
            if event.modifiers() & Qt.ShiftModifier:
                deg = float(round(deg / 15.0) * 15)
            st.rot = deg
            self.update()
            return
        if handle == "move":
            lx, ly = self._logical(event.position())
            lx0, ly0 = d["start_logical"]
            st.x, st.y = x0 + lx - lx0, y0 + ly - ly0
            self.update()
            return
        # 缩放：把指针换算到「未旋转坐标系」，沿用原来的 8 向缩放数学，
        # 再把新中心按 rot0 转回世界坐标——这样倾斜的框拖边也不会扭。
        un = self._unrotated_screen(event.position(), d["center"], rot0)
        ux, uy = self._logical(un)
        lx0, ly0 = d["start_unrot"]
        dx, dy = ux - lx0, uy - ly0
        # 四角 = 等比例缩放（防手抖拉伸变形）；四边 = 单向自由拉伸；
        # 按住 Shift 拖四角 = 临时自由拉伸。对齐 PS/Figma 的通用约定。
        shift = bool(event.modifiers() & Qt.ShiftModifier)
        is_corner = handle in ("nw", "ne", "se", "sw")
        if is_corner and not shift:
            x1, y1 = x0, y0
            x2, y2 = x0 + w0, y0 + h0
            ax = x2 if "w" in handle else x1   # 锚点 = 拖角的对角
            ay = y2 if "n" in handle else y1
            aspect = w0 / max(1.0, h0)
            raw_w = max(1.0, abs(ux - ax))
            raw_h = max(1.0, abs(uy - ay))
            # 以变化比例更大的方向为主导，另一边按原比例跟随
            if raw_w / max(1.0, w0) >= raw_h / max(1.0, h0):
                new_w = max(8.0, raw_w)
                new_h = new_w / aspect
            else:
                new_h = max(8.0, raw_h)
                new_w = new_h * aspect
            new_w, new_h = max(8.0, new_w), max(8.0, new_h)
            if "w" in handle:
                x1, x2 = ax - new_w, ax
            else:
                x1, x2 = ax, ax + new_w
            if "n" in handle:
                y1, y2 = ay - new_h, ay
            else:
                y1, y2 = ay, ay + new_h
        else:
            x1, y1, x2, y2 = x0, y0, x0 + w0, y0 + h0
            if "w" in handle:
                x1 = min(x2 - 8, x0 + dx)
            if "e" in handle:
                x2 = max(x1 + 8, x0 + w0 + dx)
            if "n" in handle:
                y1 = min(y2 - 8, y0 + dy)
            if "s" in handle:
                y2 = max(y1 + 8, y0 + h0 + dy)
        # 新中心原本是「未旋转坐标系」里的点，按 rot0 转回世界坐标
        nw, nh = x2 - x1, y2 - y1
        cx0, cy0 = x0 + w0 / 2.0, y0 + h0 / 2.0
        a = math.radians(rot0)
        ca, sa = math.cos(a), math.sin(a)
        ex, ey = (x1 + x2) / 2.0 - cx0, (y1 + y2) / 2.0 - cy0
        st.x = cx0 + ex * ca - ey * sa - nw / 2.0
        st.y = cy0 + ex * sa + ey * ca - nh / 2.0
        st.w, st.h = nw, nh
        self.update()

    def mouseReleaseEvent(self, event):
        if self._drag is not None:
            self._drag = None
            self.stickersChanged.emit()

    def _make_blur(self, img):
        """生成一张低分辨率高斯模糊图，供黑边区域兜底（只做一次，播放时复用）。"""
        try:
            w, h = img.size
            sw = 240
            sh = max(1, int(h * sw / max(1, w)))
            small = img.convert("RGB").resize((sw, sh))
            small = small.filter(ImageFilter.GaussianBlur(6))
            raw = small.tobytes("raw", "RGB")   # 必须持有引用 + copy：否则 QImage 悬空，GC 后 paintEvent 崩溃
            qimg = QImage(raw, sw, sh, QImage.Format_RGB888).copy()
            return QPixmap.fromImage(qimg)
        except Exception:
            return None

    def clear(self):
        self.src = None
        self._pixmap = None
        self._blur = None
        self.update()

    def set_image(self, img, keep_cache=False, logical_size=None):
        """显示一帧 PIL 图。keep_cache=True 时沿用首帧的比例/模糊/尺寸缓存（动画播放用）。"""
        if img is None:
            self.clear()
            return
        try:
            rgba = img.convert("RGBA")
            raw = rgba.tobytes("raw", "RGBA")   # 持有引用 + copy，防止 QImage 悬空导致 paintEvent 崩溃
            qimg = QImage(raw, rgba.width, rgba.height, QImage.Format_RGBA8888).copy()
            pm = QPixmap.fromImage(qimg)
        except Exception:
            return
        if not keep_cache:
            self.logical_size = logical_size or img.size
            self.aspect = self.logical_size[0] / max(1, self.logical_size[1])
            self._blur = self._make_blur(img)
            self.updateGeometry()
        self.src = img
        self._pixmap = pm
        self.update()

    def set_video_frame(self, frame):
        # Detach the pixmap from the decoder buffer before returning.
        self._pixmap = QPixmap.fromImage(frame.copy())
        self.update()

    def _display_pixmap(self, pixmap, width, height):
        # Scale once to physical pixels, while crop and hit-test geometry stays in DIPs.
        dpr = self.devicePixelRatioF()
        result = pixmap.scaled(max(1, round(width*dpr)), max(1, round(height*dpr)),
                               Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        result.setDevicePixelRatio(dpr)
        return result

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor(theme_color("panel", "#1b2838")))

        if self._pixmap is None or self.src is None:
            muted = QColor(theme_color("muted", "#8fa8bd"))
            text = QColor(theme_color("text", "#c9d1d9"))
            cx = self.width() / 2
            icon_w = 44
            top = (self.height() - 96) / 2
            # 图标：圆角虚线框 + 内嵌小圆与山形折线（纯矢量，避免 emoji 缺字）
            box = QRectF(cx - icon_w / 2, top, icon_w, icon_w)
            pen = QPen(muted)
            pen.setWidth(1.4)
            pen.setDashPattern((4, 3))
            painter.setPen(pen)
            painter.drawRoundedRect(box, 10, 10)
            painter.drawEllipse(QPointF(cx - 10, top + 14), 3.5, 3.5)
            painter.drawLine(QPointF(cx - 14, top + 32), QPointF(cx - 4, top + 22))
            painter.drawLine(QPointF(cx - 4, top + 22), QPointF(cx + 4, top + 30))
            painter.drawLine(QPointF(cx + 4, top + 30), QPointF(cx + 14, top + 20))
            # 标题
            f_title = QFont("Microsoft YaHei UI", 12)
            f_title.setBold(True)
            painter.setFont(f_title)
            painter.setPen(text)
            painter.drawText(QRectF(0, top + icon_w + 10, self.width(), 20),
                             Qt.AlignCenter, "暂无素材")
            # 说明
            f_hint = QFont("Microsoft YaHei UI", 10)
            painter.setFont(f_hint)
            painter.setPen(muted)
            painter.drawText(QRectF(0, top + icon_w + 34, self.width(), 18),
                             Qt.AlignCenter, "把背景图 / 视频拖进来，或点右侧按钮选择")
            return

        W, H = self.width(), self.height()
        im_w, im_h = self._pixmap.width(), self._pixmap.height()
        sw0, sh0 = self.logical_size if self.logical_size[0] else (im_w, im_h)

        if self.full_view:
            self._paint_full_view(painter, W, H, sw0, sh0)
            return

        scale = min(W / im_w, H / im_h)
        disp_w, disp_h = max(1, int(im_w * scale)), max(1, int(im_h * scale))
        ox, oy = (W - disp_w) // 2, (H - disp_h) // 2
        self._place = (ox, oy, disp_w / sw0, disp_h / sh0)

        # 兜底：先把模糊图铺满整个控件，比例不符时露出的是模糊画面而不是黑边
        if self._blur is not None:
            # PySide6 无 drawPixmap(QRect, QPixmap) 重载，用整数坐标
            painter.drawPixmap(0, 0, self._blur.scaled(
                W, H, Qt.IgnoreAspectRatio, Qt.SmoothTransformation))
        painter.drawPixmap(ox, oy, self._display_pixmap(self._pixmap, disp_w, disp_h))

        # 贴图图层：画在背景之上、遮罩之下（点挖洞处看得见）
        self._draw_stickers(painter)

        # steam.design 式遮罩：只盖住 Steam 的 976px 内容列，在切片位置挖洞
        # 坐标换算按素材原始尺寸，避免动画抽帧降分辨率后遮罩位置漂移
        sw0, sh0 = self.logical_size if self.logical_size[0] else (im_w, im_h)
        sx_scale, sy_scale = disp_w / sw0, disp_h / sh0
        n = sw0 // 2
        col_left = max(0.0, (n - 488) * sx_scale)
        col_w = min(float(sw0), 976.0) * sx_scale
        if col_left + col_w > disp_w:
            col_w = max(0.0, disp_w - col_left)

        mask = QPainterPath()
        mask.addRect(QRectF(ox + col_left, oy, col_w, disp_h))

        for key, name, x, y, w, h in calc_specs(sw0, sh0):
            if key == "featured":
                continue
            box = crop_box(sw0, sh0, x, y, w, h)
            if box is None:
                continue
            bx, by, bw, bh, _, _ = box
            # 挖洞用直角矩形：遮罩与洞口都不要圆角
            hole = QPainterPath()
            hole.addRect(
                QRectF(ox + bx * sx_scale, oy + by * sy_scale,
                       max(1.0, bw * sx_scale), max(1.0, bh * sy_scale)))
            mask = mask.subtracted(hole)

        painter.fillPath(mask, QColor(18, 21, 26, 128))

        # 选中框 + 8 向缩放柄（贴图层级仍在遮罩下，只有控件在遮罩之上）
        self._draw_sticker_handles(painter)

    def _draw_stickers(self, painter):
        """把图层按 z 序画到背景上（遮罩之前调用），支持绕框中心旋转。"""
        if not self.stickers:
            return
        elapsed = self._elapsed_ms()
        for st in self.stickers:
            if not getattr(st, "visible", True):
                continue
            frame = st.frame_at(elapsed)
            pm = self._frame_pixmap(frame) if frame is not None else None
            if pm is None:
                continue
            r = self._screen_rect(st)
            scaled = self._display_pixmap(pm, r.width(), r.height())
            rot = getattr(st, "rot", 0.0)
            if rot:
                # 与静态/动态切割同样的语义：绕框中心顺时针旋转，四角不裁
                c = self._sticker_center(st)
                painter.save()
                painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
                painter.translate(c.x(), c.y())
                painter.rotate(rot)
                painter.drawPixmap(int(-r.width() / 2), int(-r.height() / 2), scaled)
                painter.restore()
            else:
                painter.drawPixmap(int(r.left()), int(r.top()), scaled)

    def _draw_sticker_handles(self, painter):
        """选中图层的虚线框 + 8 个缩放柄 + 顶部旋转柄（整体随旋转角变换）。"""
        st = self.selected
        if st is None:
            return
        r = self._screen_rect(st)
        c = self._sticker_center(st)
        painter.save()
        painter.translate(c.x(), c.y())
        painter.rotate(getattr(st, "rot", 0.0))
        half_w, half_h = r.width() / 2.0, r.height() / 2.0
        painter.setPen(QPen(QColor(theme_color("accent", "#66a3d2")), 1, Qt.DashLine))
        painter.setBrush(Qt.NoBrush)
        painter.drawRect(QRectF(-half_w, -half_h, r.width(), r.height()))
        # 旋转柄连杆 + 圆点
        ry = -half_h - self.ROT_DIST
        painter.setPen(QPen(QColor(theme_color("accent_light", "#8fd0ff")), 1, Qt.SolidLine))
        painter.drawLine(QPointF(0, -half_h), QPointF(0, ry + 8))
        d = 7
        corners = {(0, 0), (1, 0), (1, 1), (0, 1)}
        for fx, fy in ((0, 0), (0.5, 0), (1, 0), (1, 0.5),
                       (1, 1), (0.5, 1), (0, 1), (0, 0.5)):
            hx, hy = (fx - 0.5) * r.width(), (fy - 0.5) * r.height()
            box = QRectF(hx - d / 2, hy - d / 2, d, d)
            if (fx, fy) in corners:
                # 圆点 = 四角等比例缩放；方块 = 四边单向自由拉伸
                painter.setBrush(QColor(theme_color("accent_light", "#8fd0ff")))
                painter.drawEllipse(box)
                painter.setBrush(Qt.NoBrush)
            else:
                painter.fillRect(box, QColor(theme_color("accent", "#66a3d2")))
        painter.setBrush(QColor("#ffd47a"))
        painter.drawEllipse(QRectF(-8, ry - 8, 16, 16))
        painter.restore()

    def _paint_checkerboard(self, painter, W, H, cell=14):
        """透明棋盘格底：表示「这里没有背景画面」，遮罩盖上去照样看得见。"""
        c_light = QColor(240, 240, 240)
        c_dark = QColor(222, 222, 224)
        painter.fillRect(self.rect(), c_light)
        for gy in range(0, H, cell):
            for gx in range(0, W, cell):
                if (gx // cell + gy // cell) % 2:
                    painter.fillRect(QRect(gx, gy, cell, cell), c_dark)

    def _paint_full_view(self, painter, W, H, sw0, sh0):
        """完整遮罩视图：按 steam.design 官网规则固定显示完整 976×1290 遮罩舞台。

        官网规则（已从 steam.design 前端 JS 核对）：
          - SVG viewBox = 0 0 976 (imageHeight+90)，遮罩列宽固定 976；
          - 舞台中线 x=488 对准背景图中线 n=floor(w/2)，即舞台 x=0 对应原图 x=n-488；
          - 洞坐标按裁剪框原图坐标减去 (n-488) 得出：middle 裁剪 x=n-465 → 舞台 23，
            加 5px 圆角内缩 = SVG 里的 28；right n+50 → 538；avatar n-462 → 26（+5=31）。
        所以背景、遮罩框、洞必须共用一套换算：舞台原点 = 原图 (n-488, 0)。
        之前把背景/遮罩按原图 x=0 起画、洞却用原图坐标，导致洞整体右飘，定位错误。
        """
        MASK_W, MASK_H = 976.0, 1290.0     # 网站 SVG 舞台固定尺寸（imageHeight=1200 默认）
        margin = 16
        sc = min((W - 2 * margin) / MASK_W, (H - 2 * margin) / MASK_H)
        sc = max(0.01, sc)
        mw, mh = MASK_W * sc, MASK_H * sc
        mx, my = (W - mw) / 2.0, (H - mh) / 2.0

        # 舞台 x=0 对应的原图 x（与默认视图 col_left 完全同源）
        n = sw0 // 2
        col_src = max(0.0, n - 488.0)

        # 画布底色：用透明棋盘格表示「此处没有背景画面」。背景图比 1290 矮时，
        # 底部露出的就是棋盘格；遮罩阴影照样盖在棋盘格上，于是超出那截也能看清遮罩轮廓。
        self._paint_checkerboard(painter, W, H)

        # 背景：让原图 col_src 落在舞台左边缘 mx；右/下超出部分自然延伸出框
        bg_w, bg_h = max(1, int(sw0 * sc)), max(1, int(sh0 * sc))
        bg_x = mx - col_src * sc
        self._place = (bg_x, my, sc, sc)
        painter.drawPixmap(int(round(bg_x)), int(my), self._display_pixmap(self._pixmap, bg_w, bg_h))

        # 贴图图层：与背景同一套缩放/原点，画在遮罩之下
        self._draw_stickers(painter)

        # 遮罩层：固定 976×1290 矩形（直角，无圆角），完整画到底，不因背景矮而裁切
        # 洞用 crop_box 的原图坐标减去 col_src 换成舞台坐标，与默认视图同一套定位
        mask = QPainterPath()
        mask.addRect(QRectF(mx, my, mw, mh))
        for key, name, x, y, w, h in calc_specs(sw0, sh0):
            if key == "featured":
                continue
            box = crop_box(sw0, sh0, x, y, w, h)
            if box is None:
                continue
            bx, by, bw, bh, _, _ = box
            hole = QPainterPath()
            hole.addRect(
                QRectF(mx + (bx - col_src) * sc, my + by * sc,
                       max(1.0, bw * sc), max(1.0, bh * sc)))
            mask = mask.subtracted(hole)
        painter.fillPath(mask, QColor(18, 21, 26, 128))

        # 描边：让「完整遮罩框」的四条边清晰可见
        painter.setPen(QPen(QColor(theme_color("accent", "#66a3d2")), 1))
        painter.setBrush(Qt.NoBrush)
        painter.drawRect(QRect(int(mx), int(my), int(mw), int(mh)))

        # 选中贴图的框/柄（最上层，方便拖）
        self._draw_sticker_handles(painter)
