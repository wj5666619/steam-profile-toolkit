"""Layer thumbnails, target selection and chain hit testing."""

from PySide6.QtCore import Qt, QSize, QRectF, QPointF
from PySide6.QtGui import QPen, QImage, QColor, QPainter, QPainterPath
from PySide6.QtWidgets import QListWidget, QStyledItemDelegate, QStyle, QMenu
from PIL import ImageOps
from wj5666619.jobs.template_job import render_text
from wj5666619.ui.theme.apply import theme_color


class LayerDelegate(QStyledItemDelegate):
    def __init__(self, view):
        super().__init__(view)
        self.view = view
        self.cache = {}

    def sizeHint(self, option, index):
        return QSize(190, 58)

    def thumbnail(self, layer, mask):
        e = self.view.editor
        key = layer["matte" if mask else "asset"]
        token = (
            mask,
            key,
            id(e.scene.source(layer)),
            layer["text"],
            layer["typeface"],
            layer["color"],
            layer["outline"],
            layer["outline_color"],
        )
        if token not in self.cache:
            im = e.assets.get(key)
            if mask and im:
                im = im.getchannel("A").convert("RGBA")
            elif layer["text"]:
                im = render_text(
                    (120, 80), layer["text"][:3], dict(layer, font=32, scale=100)
                )
            elif im is None:
                im = e.scene.source(layer)
            if im is None:
                return None
            im = ImageOps.contain(im, (88, 88))
            if len(self.cache) > 96:
                self.cache.clear()
            self.cache[token] = QImage(
                im.tobytes(), *im.size, QImage.Format_RGBA8888
            ).copy()
        return self.cache[token]

    def paint(self, p, opt, index):
        e = self.view.editor
        if index.row() >= len(e.items) or not hasattr(e, "scene"):
            return
        l = e.items[index.row()]
        selected = bool(opt.state & QStyle.State_Selected)
        p.save()
        try:
            p.translate(opt.rect.topLeft())
            p.setClipRect(0, 0, opt.rect.width(), 58)
            slot = bool(l.get("slot"))
            if selected:
                p.fillRect(0, 0, opt.rect.width(), 58, QColor(theme_color("button_active", "#345472")))
            elif slot:
                # 可替换素材槽位：淡蓝底高亮，让用户一眼看到这块是给替换的
                p.fillRect(0, 0, opt.rect.width(), 58, QColor(theme_color("button", "#1d3a52")))
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            masked = bool(l["matte"] and not l["particles"])
            for is_mask, x in ((False, 6), (True, 78)):
                if is_mask and not masked:
                    continue
                for a in range(7):
                    for b in range(7):
                        p.fillRect(
                            x + 6 * a,
                            8 + 6 * b,
                            6,
                            6,
                            QColor("#a4aeb8" if (a + b) % 2 else "#e1e5ec"),
                        )
                im = self.thumbnail(l, is_mask)
                if im:
                    p.drawImage(
                        QRectF(
                            x + 21 - im.width() * 0.235,
                            29 - im.height() * 0.235,
                            im.width() * 0.47,
                            im.height() * 0.47,
                        ),
                        im,
                    )
                active = selected and is_mask == e.mask_target
                p.setPen(
                    QPen(
                        QColor("#64dfff" if active else "#7c92a6"), 2.5 if active else 1
                    )
                )
                p.drawRect(x - 1, 7, 44, 44)
                if is_mask and not l["matte_enabled"]:
                    p.setPen(QPen(QColor(theme_color("danger", "#ff6363")), 2))
                    p.drawLine(x, 8, x + 42, 50)
            if masked:
                p.save()
                p.translate(63, 29)
                p.setRenderHint(QPainter.Antialiasing)
                p.rotate(-40)
                p.setPen(QPen(QColor("#5ad6ff" if l["coupled"] else "#ffbd72"), 2))
                gap = 0 if l["coupled"] else 4
                for x in (-10 - gap, 1 + gap):
                    p.drawRoundedRect(QRectF(x, -3, 9, 6), 3, 3)
                if l["coupled"]:
                    p.drawLine(-4, 0, 4, 0)
                else:
                    p.drawLine(0, -6, 0, 6)
                p.restore()
            x = 129 if masked else 58
            width = max(1, opt.rect.width() - x - 4)
            label = l["text"] or l["name"]
            if selected:
                p.setPen(QColor(theme_color("on_accent", "white")))
            elif slot:
                p.setPen(QColor(theme_color("accent_light", "#8fdcff")))
            else:
                p.setPen(opt.palette.text().color())
            p.drawText(x, 23, p.fontMetrics().elidedText(label, Qt.ElideRight, width - 24))
            # 右侧眼睛：点击切换显示 / 隐藏图层（细杏仁眼，淡蓝色）
            eye = QRectF(opt.rect.width() - 32, 4, 28, 24)
            p.setRenderHint(QPainter.Antialiasing)
            eye_col = QColor("#8fd0ff" if l["visible"] else "#5c6b80")
            cx, cy = eye.center().x(), eye.center().y()
            ew, eh = eye.width() * 0.92, eye.height() * 0.58
            path = QPainterPath()
            path.moveTo(cx - ew / 2, cy)
            path.quadTo(cx, cy - eh, cx + ew / 2, cy)
            path.quadTo(cx, cy + eh, cx - ew / 2, cy)
            p.setPen(QPen(eye_col, 1.7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
            if l["visible"]:
                # 显示：实心小瞳孔
                p.setBrush(eye_col)
                p.setPen(Qt.PenStyle.NoPen)
                p.drawEllipse(QPointF(cx, cy), eh * 0.4, eh * 0.4)
            else:
                # 隐藏：斜线划掉
                p.setPen(QPen(eye_col, 1.7, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(QPointF(cx - ew / 2 + 1, cy + eh * 0.95), QPointF(cx + ew / 2 - 1, cy - eh * 0.95))
            p.setBrush(Qt.NoBrush)
            f = p.font()
            f.setPointSize(8)
            p.setFont(f)
            status = ("可替换 · " if slot else "") + (
                ("隐藏 " if not l["visible"] else "") + ("锁定 " if l["locked"] else "")
            )
            if masked:
                status += (
                    ("已关联" if l["coupled"] else "已解链")
                    if l["matte_enabled"]
                    else "蒙版停用"
                )
            else:
                status += "文字" if l["text"] else "粒子" if l["particles"] else "图片"
            if slot:
                badge = "可改文字" if l["text"] or l["slot_type"] == "text" else "可替换图片"
                if width < 83:
                    badge = "可替换"
                rect = QRectF(x,29,min(width,p.fontMetrics().horizontalAdvance(badge)+14),21)
                p.setPen(Qt.NoPen)
                p.setBrush(QColor("#85daff"))
                p.drawRoundedRect(rect,4,4)
                p.setPen(QColor("#102738"))
                p.drawText(rect, Qt.AlignCenter, badge)
            else:
                p.setPen(QColor(theme_color("muted", "#92afc4")))
                p.drawText(x, 43, p.fontMetrics().elidedText(status,Qt.ElideRight,width))
        finally:
            p.restore()


class LayerList(QListWidget):
    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        self.setItemDelegate(LayerDelegate(self))
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setMouseTracking(True)

    def part(self, event):
        item = self.itemAt(event.position().toPoint())
        if not item:
            return ""
        l = self.editor.items[self.row(item)]
        rect = self.visualItemRect(item)
        x = event.position().x() - rect.x()
        if x >= rect.width() - 32:
            return "eye"
        if l["matte"] and not l["particles"]:
            if 50 <= x < 77:
                return "chain"
            if 77 <= x <= 122:
                return "mask"
        return "image"

    def mousePressEvent(self, event):
        part = self.part(event)
        if part and event.button() == Qt.LeftButton:
            self.setCurrentItem(self.itemAt(event.position().toPoint()))
            if part == "chain":
                self.editor.toggle_chain()
                event.accept()
                return
            if part == "eye":
                if self.editor.current:
                    self.editor.fields["visible"].setChecked(
                        not self.editor.current["visible"]
                    )
                event.accept()
                return
            self.editor.target(part == "mask")
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        part = self.part(event)
        if part == "mask":
            self.editor.edit_mask()
            return
        if part != "chain" and part != "eye":
            super().mouseDoubleClickEvent(event)

    def contextMenuEvent(self, event):
        e = self.editor
        item = self.itemAt(event.pos())
        if item is None:
            event.ignore()
            return
        self.setCurrentItem(item)
        if e.current is None:
            event.ignore()
            return
        n, r = self.count(), self.currentRow()
        use = e.use_mode
        menu = QMenu(self)
        a_copy = menu.addAction("复制图层")
        a_del = menu.addAction("删除图层")
        menu.addSeparator()
        a_up = menu.addAction("上移一层")
        a_down = menu.addAction("下移一层")
        a_front = menu.addAction("置顶")
        a_back = menu.addAction("置底")
        menu.addSeparator()
        a_vis = menu.addAction("隐藏图层" if e.current["visible"] else "显示图层")
        a_lock = menu.addAction("解锁图层" if e.current["locked"] else "锁定图层")

        a_copy.setEnabled(not use)
        a_del.setEnabled(not use)
        a_up.setEnabled(not use and r > 0)
        a_down.setEnabled(not use and r < n - 1)
        a_front.setEnabled(not use and r > 0)
        a_back.setEnabled(not use and r < n - 1)
        a_vis.setEnabled(not use)
        a_lock.setEnabled(not use)

        chosen = menu.exec(event.globalPos())
        if chosen is a_copy:
            e.duplicate()
        elif chosen is a_del:
            e.remove()
        elif chosen is a_up:
            e.layer_move_up()
        elif chosen is a_down:
            e.layer_move_down()
        elif chosen is a_front:
            e.layer_bring_front()
        elif chosen is a_back:
            e.layer_send_back()
        elif chosen is a_vis:
            e.layer_toggle_visible()
        elif chosen is a_lock:
            e.layer_toggle_locked()
