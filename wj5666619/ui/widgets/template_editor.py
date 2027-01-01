"""Studio editor shared by guide, artwork and template entry points."""

import math
import copy
import os
import shutil
import time
import uuid
from pathlib import Path
from PIL import Image
from PySide6.QtCore import Qt, QTimer, QRectF, QPointF, QStandardPaths
from PySide6.QtGui import (
    QFontDatabase,
    QFontInfo,
    QFont,
    QPainter,
    QColor,
    QImage,
    QPen,
    QShortcut,
    QKeySequence,
)
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QGridLayout,
    QListWidget,
    QLineEdit,
    QComboBox,
    QSpinBox,
    QDoubleSpinBox,
    QMessageBox,
    QFileDialog,
    QColorDialog,
    QScrollArea,
    QTabWidget,
    QSlider,
    QMenu,
    QProgressBar,
    QSizePolicy,
    QSplitter,
)
from wj5666619.media.image.template import (
    effective_seconds,
    effective_fps,
    GUIDE,
    ART,
    FEATURE,
    FREE,
    KINDS,
    MASKS,
    layer,
    preset,
    read_picture,
    load_bundle,
    save_bundle,
    save_set,
    read_set,
    refs,
    validate,
    RIGHT,
)
from wj5666619.media.image.effects_render import particle_layer
from wj5666619.media.image.animation import is_particle, loop_document
from .mask_editor import MaskEditor
from .crop_editor import CropDialog
from .effect_panel import EffectPanel
from wj5666619.common import shortcuts
from wj5666619.common.edition import AUTHOR
if AUTHOR:
    from .author_tools import AuthorTools
else:
    class AuthorTools:
        pass
from .template_timeline import LoopTracks
from wj5666619.media.image.artwork import artwork_base, settings, EDGE, split_legacy_frames
from .template_use import TemplateUsePanel, adjustable, fixed_base, custom_base
from .background_crop import BackgroundCrop, choose_mode, pan, FILES
from .layer_list import LayerList
from .template_history import TemplateHistory
from wj5666619.media.image.scene import picture, Scene, background, bg_box, size_of, slices
from wj5666619.media.image.gif import is_dynamic_file
from wj5666619.media.ffmpeg.probe import extract_frame
from wj5666619.jobs.template_job import TemplateJob, render_text
from wj5666619.common.paths import unique_batch
from wj5666619.common.paths import unique_path
from wj5666619.ui.paths import template_export_dir, template_store_dir, template_draft_path
from .checkbox import OutlinedCheckBox

IMAGES = "素材 (*.png *.jpg *.jpeg *.webp *.bmp *.gif *.webm *.mp4)"
PACK = "SteamCanvas 模板 (*.neko)"
SET_PACK = "套装模板 (*.neko-set)"
MAX_GIF_FRAMES = 400  # 与模板校验一致，另受总像素限制

# 模板类型下拉：值 -> (显示名, 是否已开放)
KIND_OPTIONS = (
    (GUIDE, "指南展柜模板创作", True),
    (FEATURE, "精选艺术展柜模板创作", True),
    (ART, "艺术展柜模板创作", True),
)
KIND_LABELS = {k: label for k, label, _ in KIND_OPTIONS}
KIND_AVAILABLE = {k: ok for k, _, ok in KIND_OPTIONS}


def button(label, fn):
    b = QPushButton(label)
    b.clicked.connect(lambda: fn())
    return b


def combo(values):
    c = QComboBox()
    c.addItems(values)
    c.setMinimumContentsLength(4)
    c.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    return c


def row(*widgets):
    layout = QHBoxLayout()
    for w in widgets:
        if w is None:
            layout.addStretch()
        else:
            layout.addWidget(w)
    return layout


def pix(im):
    return QImage(im.tobytes(), *im.size, QImage.Format_RGBA8888).copy()


def load_picture_file(path, budget=24000000):
    """读取图片素材。GIF 动图拆帧横向拼成雪碧图，返回 (sprite, durations)。

    durations 为空表示静态图（单帧 GIF 也按静态处理）。
    """
    suffix = Path(path).suffix.lower()
    if suffix in (".webm",".mp4"):
        from wj5666619.media.ffmpeg.video_layer import video_layer
        return video_layer(path, budget)
    if suffix == ".gif":
        try:
            with Image.open(path) as im:
                n = getattr(im, "n_frames", 1)
                if n > 1:
                    if im.width * im.height > 32000000:
                        raise ValueError("单张图片过大，请缩小后导入")
                    if n > MAX_GIF_FRAMES:
                        raise ValueError(f"GIF 超过 {MAX_GIF_FRAMES} 帧，请减少帧数后导入")
                    count = n
                    # 雪碧图总像素 = 帧数 × 单帧像素，需落在模板 3200 万像素上限内
                    if im.width * im.height * count > 32000000:
                        raise ValueError("GIF 动图过大（帧数×尺寸超限），请减少帧数或缩小后再导入")
                    frames, durations = [], []
                    for i in range(count):
                        im.seek(i)
                        frame = im.convert("RGBA")
                        frames.append(frame)
                        durations.append(
                            max(10, int(im.info.get("duration", 100) or 100))
                        )
                    if max(durations) > 10000 or sum(durations) > 20000:
                        raise ValueError("GIF 总时长须在 20 秒内，单帧停留不能超过 10 秒。")
                    sprite = Image.new("RGBA", (frames[0].width * count, frames[0].height))
                    for i, frame in enumerate(frames):
                        sprite.paste(frame, (i * frames[0].width, 0))
                    return sprite, durations
        except ValueError:
            raise
        except Exception:
            pass  # 解析失败则退回静态读取
    return read_picture(path), []


class Canvas(QWidget):
    SNAP_PX = 8  # 吸附阈值（屏幕像素）：图层中心距画布中线 8px 内就吸附

    def __init__(self, editor):
        super().__init__()
        self.e = editor
        self.drag = None
        # 当前吸附到的居中辅助线：(竖直中线, 水平中线)，拖拽时更新
        self.snap = (False, False)
        # 画布视图缩放倍率（仅影响预览，不改图层几何）；Ctrl+滚轮缩放，Ctrl+0 复位
        self.view_zoom = 1.0
        self.setMinimumSize(220, 200)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        b = self.e.pick_on_canvas
        b.move((self.width()-b.width())//2,(self.height()-b.height())//2)

    def paintEvent(self, event):
        e = self.e
        if not hasattr(e, "scene"):
            return
        d = e.doc
        w, h = d["w"], d["h"]
        home = e.home.isChecked()
        W, H = (1000, h + 240) if home else (w, h)
        self.k = k = min((self.width() - 28) / W, (self.height() - 28) / H) * self.view_zoom
        self.x = (self.width() - W * k) / 2 + (35 * k if home else 0)
        self.y = (self.height() - H * k) / 2 + (180 * k if home else 0)
        with QPainter(self) as p:
            p.fillRect(self.rect(), QColor("#101924"))
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.translate(self.x, self.y)
            p.scale(k, k)
            if home:
                if e.wall is not None:
                    bx, by, _ = bg_box(e.wall.size)
                    p.drawImage(
                        QRectF(-35, -180, 1000, H),
                        pix(e.wall.crop((bx - 35, by - 180, bx + 965, by + H - 180))),
                    )
                p.fillRect(QRectF(-18, -165, 966, 125), QColor("#dd192838"))
                p.fillRect(QRectF(656, -20, 292, h + 40), QColor("#dd192838"))
                self._draw_home_guides(p, w, h)
                f = p.font()
                f.setPixelSize(23)
                p.setFont(f)
                p.setPen(QColor("#d1eaff"))
                p.drawText(22, -93, "SteamCanvas     /     个人主页预览")
                p.drawText(685, 40, "徽章    ·    游戏    ·    好友")
            else:
                p.fillRect(QRectF(0, 0, w, h), QColor("#c5ccd4"))
                s = max(1, round(13 / k))
                for y in range(0, h, s):
                    for x in range((y // s % 2) * s, w, s * 2):
                        p.fillRect(
                            QRectF(x, y, min(w - x, s), min(h - y, s)),
                            QColor("#eef1f5"),
                        )
            try:
                factor = e.preview_factor(k * self.devicePixelRatioF())
                im = pix(e.frame(factor))
            except Exception as err:
                e.timer.stop()
                e.status.setText(str(err))
                return
            for _, x, end in slices(d):
                rect = QRectF(x, 0, end - x, h)
                p.drawImage(
                    rect, im, QRectF(x * factor, 0, (end - x) * factor, h * factor)
                )
            if d["kind"] == ART and not home:
                p.fillRect(QRectF(506, 0, RIGHT - 506, h), QColor("#152131"))
            # 居中吸附辅助线：拖动图层中心靠近画布中线时显示（竖直/水平/两者同时）
            if not home and any(self.snap):
                p.save()
                pen = QPen(QColor("#ff4fd8"), 1.6 / k, Qt.DashLine)
                p.setPen(pen)
                if self.snap[0]:
                    p.drawLine(QPointF(w / 2, 0), QPointF(w / 2, h))
                if self.snap[1]:
                    p.drawLine(QPointF(0, h / 2), QPointF(w, h / 2))
                p.restore()
            if (
                e.current
                and (not e.use_mode or adjustable(e.current, e.assets))
                and not home
                and e.current["visible"]
                and not e.timer.isActive()
            ):
                l = e.current
                a, b = size_of(l)
                p.setPen(QPen(QColor("#38caff"), 1.6 / k, Qt.DashLine))
                p.translate(l["x"], l["y"])
                p.rotate(l["angle"])
                if e.mask_target and not e.use_mode:
                    p.translate(l["mx"], l["my"])
                    p.scale(l["ms"] / l["scale"], l["ms"] / l["scale"])
                p.drawRect(QRectF(-a / 2, -b / 2, a, b))

    def _draw_home_guides(self, p, w, h):
        """主页模拟占位框线：资料卡顶栏、右侧信息栏、主体展柜区。

        坐标沿用现有占位色块，仅补虚线边框与区域标签，帮助判断素材落点；
        与真实 Steam 页面的对齐细节需在真机预览里核对。
        """
        p.save()
        p.setPen(QPen(QColor("#9fc6e6"), 1.0 / self.k, Qt.DashLine))
        p.setBrush(Qt.NoBrush)
        p.drawRect(QRectF(-18, -165, 966, 125))   # 资料卡（头像 / 昵称）
        p.drawRect(QRectF(656, -20, 292, h + 40))  # 信息栏（徽章 / 游戏 / 好友）
        p.drawRect(QRectF(0, 0, 656, h))           # 主体展柜区
        f = p.font()
        f.setPixelSize(11)
        p.setFont(f)
        p.setPen(QColor("#9fc6e6"))
        p.drawText(22, -150, "资料卡 · 头像 / 昵称")
        p.drawText(16, h - 12, "展柜区")
        p.restore()

    def mouseDoubleClickEvent(self, event):
        if self.e.use_mode:
            self.drag = None
            if self.e.home.isChecked():
                return
            l = self.e.current
            if l:
                if l["text"] or l["slot_type"] == "text":
                    self.e._use_edit_text(l)
                else:
                    self.e._use_pick_image(l)
            return
        if self.e.home.isChecked() or not hasattr(self, "k"):
            return
        x = (event.position().x() - self.x) / self.k
        y = (event.position().y() - self.y) / self.k
        for item in self.e.items:
            if item["visible"] and item["text"]:
                w, h = size_of(item)
                if abs(x - item["x"]) <= w / 2 and abs(y - item["y"]) <= h / 2:
                    self.e.focus_layer(item)
                    self.e.edit_layer(None)
                    self.drag = None
                    return

    def _slot_at(self, pos):
        e = self.e
        x, y = (pos.x()-self.x)/self.k, (pos.y()-self.y)/self.k
        if not (0 <= x < e.doc["w"] and 0 <= y < e.doc["h"]):
            return None
        for item in [e.current, *e.items]:
            if not adjustable(item,e.assets):
                continue
            dx, dy = x-item["x"], y-item["y"]
            a = math.radians(item["angle"])
            c, s = math.cos(a), math.sin(a)
            w,h = size_of(item)
            if abs(dx*c+dy*s)<=w/2 and abs(dy*c-dx*s)<=h/2:
                return item
        return None

    def mousePressEvent(self, event):
        e = self.e
        if e.home.isChecked() or not hasattr(self, "k"):
            return
        l = e.current
        if e.use_mode:
            if event.button() != Qt.LeftButton:
                return
            l = self._slot_at(event.position())
            if not l:
                return
            if l is not e.current:
                e.focus_layer(l)
            keys = ("x", "y")
        elif not l:
            return
        elif e.mask_target and not l["coupled"] and not l["locked"]:
            keys = ("mx", "my")
        elif l["locked"]:
            if l["text"] or e.mask_target:
                return
            keys = ("ox", "oy")
        else:
            keys = ("x", "y")
        if custom_base(l):
            keys = ("ox", "oy")
        e.pause()
        e.setFocus()
        self.drag = (event.position(), keys, [l[key] for key in keys])

    def mouseMoveEvent(self, event):
        if self.drag:
            start, keys, values = self.drag
            delta = event.position() - start
            dx, dy = delta.x(), delta.y()
            if keys[0] == "mx":
                angle = math.radians(self.e.current["angle"])
                dx, dy = dx * math.cos(angle) + dy * math.sin(angle), dy * math.cos(
                    angle
                ) - dx * math.sin(angle)
            item = self.e.current
            if custom_base(item):
                vals, self.snap = pan(self.e.assets[item["asset"]].size, (item["w"],item["h"]),
                                      item["zoom"],values,(dx,dy),self.k)
                for key,val in zip(keys,vals):
                    self.e.fields[key].setValue(val)
                self.update()
                return
            snap_x = snap_y = False
            for key, v, d in zip(keys, values, (dx, dy)):
                nv = v + d / self.k * (-1 if key.startswith("o") else 1)
                # 拖 x/y 时贴近画布中线就吸附（对应 竖直/水平 居中辅助线）
                if keys == ("x", "y"):
                    tol = self.SNAP_PX / self.k
                    if key == "x" and abs(nv - self.e.doc["w"] / 2) <= tol:
                        nv = self.e.doc["w"] / 2
                        snap_x = True
                    elif key == "y" and abs(nv - self.e.doc["h"] / 2) <= tol:
                        nv = self.e.doc["h"] / 2
                        snap_y = True
                self.e.fields[key].setValue(round(nv))
            snap = (snap_x, snap_y)
            if snap != self.snap:
                self.snap = snap
                self.update()

    def mouseReleaseEvent(self, event):
        if self.drag:
            self.drag = None
            self.e.history.record()
        if any(self.snap):
            self.snap = (False, False)
            self.update()

    def wheelEvent(self, event):
        e = self.e
        # Ctrl+滚轮：画布视图缩放（区别于普通滚轮的图层缩放）；Ctrl+0 在编辑器里复位
        if event.modifiers() & Qt.ControlModifier:
            if not event.angleDelta().y():
                event.ignore()
                return
            step = 1.1 if event.angleDelta().y() > 0 else 1 / 1.1
            self.view_zoom = max(0.3, min(4.0, self.view_zoom * step))
            self.update()
            event.accept()
            return
        if custom_base(e.current) and not e.home.isChecked() and event.angleDelta().y():
            e.pause()
            e.fields["zoom"].stepBy(5 if event.angleDelta().y()>0 else -5)
            return
        if e.use_mode:
            if (e.home.isChecked() or not adjustable(e.current,e.assets)
                    or not event.angleDelta().y()):
                event.ignore()
                return
            rotate = bool(event.modifiers() & Qt.ShiftModifier)
            key = "angle" if rotate else "scale"
            step = 1 if rotate else 5
            e.pause()
            e.fields[key].setValue(e.current[key] + (step if event.angleDelta().y()>0 else -step))
            event.accept()
            return
        if e.current and not e.home.isChecked():
            if e.mask_target and e.current["locked"]:
                return
            field = e.fields[
                (
                    "ms"
                    if e.mask_target and not e.current["coupled"]
                    else "zoom" if e.current["locked"] else "scale"
                )
            ]
            field.setValue(field.value() + (5 if event.angleDelta().y() > 0 else -5))


def blank_document(kind, height=None):
    if height is None:
        height = 824 if kind in (ART, FEATURE) else 944
    doc = preset(kind, "无", height)
    doc["layers"] = []
    doc["duration_mode"] = "manual"
    return doc


class TemplateEditor(AuthorTools, QWidget):
    def __init__(self, back, cutout, kind=GUIDE, open_kind=None, draft_key=None):
        super().__init__()
        self.setAcceptDrops(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.cutout = cutout
        # 本编辑器固定服务的展柜类型（由作图坊入口决定，不再有下拉选择）
        self.fixed_kind = kind if kind in KINDS else GUIDE
        # 草稿隔离键：单实例下等于展柜类型；多工程时每个工程用独立 id，避免互相覆盖草稿。
        self.draft_key = draft_key or self.fixed_kind
        # 回调 open_kind(kind, doc, assets)：切换到其它展柜的编辑器并载入模板
        self.open_kind = open_kind
        self.mask_target = False
        # 使用态：打开别人模板时只显示「替换清单」，编辑按钮可切回制作态
        self.use_mode = False
        self.history = TemplateHistory(self)
        self.undo_button = button("撤销", lambda: self.history.step(-1))
        # 重做按钮改为裁剪：裁剪选中的图片 / GIF 图层（Ctrl+Y 重做快捷键仍可在历史模块生效）
        self.crop_button = button("裁剪", self.crop_layer)
        self.undo_button.setToolTip("Ctrl+Z")
        self.crop_button.setToolTip("裁剪当前图层的图片 / GIF 动图")
        self.families = QFontDatabase.families() or ["Microsoft YaHei"]
        self.job = self.wall = self.bg = self.current = None
        self.video = ""
        self.proxy = []
        self.busy = True
        self.dirty = False
        # 裁剪前的原始素材记录：当前 asset key -> (orig_key, orig_image, orig_gif)
        self._crop_originals = {}
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        # 自动保存：空闲且有未保存改动时，周期性把草稿落盘，崩溃 / 断电不丢稿。
        self.autosave_timer = QTimer(self)
        self.autosave_timer.setInterval(30000)
        self.autosave_timer.timeout.connect(self._autosave_draft)
        self.autosave_timer.start()
        self.library = Path(template_store_dir())
        self.legacy_library = (
            Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
            / "templates"
        )
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        # 顶部：返回 / 模板类型下拉 / 导入 / 保存（下拉：保存到我的模板 / 导出 .neko）/ 导出作品
        self.kind_box = combo(self.kinds())
        self.kind_box.setCurrentIndex(
            [k for k, _, _ in KIND_OPTIONS].index(self.fixed_kind)
        )
        self.kind_box.currentIndexChanged.connect(self._kind_changed)
        self.kind_box.setMinimumContentsLength(7)
        self.kind_box.setToolTip("切换模板展柜类型")
        self.save_btn = QPushButton("保存模板")
        save_menu = QMenu(self.save_btn)
        save_menu.addAction("保存到我的模板", lambda: self.save())
        save_menu.addAction("导出 .neko（分享给他人）", lambda: self.save(True))
        self.save_btn.setMenu(save_menu)
        self.save_btn.setToolTip("保存到本机模板库，或导出 .neko 分享给他人")
        self.base_btn = button("载入底图", self._choose_base)
        self.base_btn.setToolTip("选择完整背景、精选切图，或依次选择主图与侧图。画布高度自动匹配。")
        self.export_btn = button("导出作品", self.export)
        self.export_btn.setStyleSheet("QPushButton{background:#2776ab;color:white;font-weight:600;} QPushButton:hover{background:#3291ce;}")
        self.edit_toggle = button("编辑模板", self.toggle_use_mode)
        self.edit_toggle.hide()
        self.kind_title = QLabel("展柜")
        self.base_btn.setStyleSheet("QPushButton{background:#173f57;color:#99e2ff;border:1px solid #3e89ae;font-weight:600;} QPushButton:hover{background:#225879;}")
        root.addLayout(
            row(
                button("← 作图坊", back),
                self.kind_title,
                self.kind_box,
                self.base_btn,
                None,
                button("导入模板", self.import_pack),
                self.save_btn,
                self.edit_toggle,
                self.export_btn,
            )
        )
        body = QSplitter(Qt.Horizontal)
        body.setChildrenCollapsible(False)
        body.setHandleWidth(6)
        root.addWidget(body, 1)
        self.use_bar = TemplateUsePanel(self)
        body.addWidget(self.use_bar)
        body.setCollapsible(0, True)
        self.imported = False
        left = self.editor_left = QWidget()
        left.setMinimumWidth(180)
        left.setMaximumWidth(320)
        col = QVBoxLayout(left)
        col.setContentsMargins(0, 0, 0, 0)
        # 模板库：类型下拉（指南展柜 / 精选艺术作品展柜 / 艺术作品展柜）
        #          + 该类型下 data/template/Neko_tpl 里可用的模板 + 打开按钮
        self.preset_kind = combo(
            ("指南展柜", "精选艺术作品展柜", "艺术作品展柜")
        )
        self.preset_kind.setMinimumContentsLength(9)
        self.preset_kind.currentIndexChanged.connect(self.list_presets)
        self.preset_box = combo([])
        self.preset_kind.setParent(left)
        self.preset_kind.hide()
        self.preset_box.setToolTip("当前展柜的本地模板，切换顶部展柜可查看其他类型")
        col.addLayout(row(self.preset_box, button("打开", self.open_preset)))
        col.addLayout(row(button("打包套装", self.export_set),
                          button("导入套装", self.import_set)))
        self.layer_heading = QLabel()
        self.layer_heading.setStyleSheet("color:#91d6ff;font-weight:600;padding-top:5px;")
        col.addWidget(self.layer_heading)
        self.layers = LayerList(self)
        self.layers.setToolTip(
            "点左图选图片，点链条切换关联，点右图选蒙版，双击蒙版修边。拖动排序。"
        )
        self.layers.setDragDropMode(QListWidget.InternalMove)
        self.layers.setDefaultDropAction(Qt.MoveAction)
        self.layers.model().rowsMoved.connect(self.reordered)
        self.layers.itemDoubleClicked.connect(self.edit_layer)
        self.layers.setMinimumHeight(86)
        self.layers.currentRowChanged.connect(self.select)
        col.addWidget(self.layers, 1)
        self.tools = QWidget()
        grid = QGridLayout(self.tools)
        grid.setContentsMargins(0, 0, 0, 0)
        for i, (label, fn) in enumerate(
            [
                ("＋ 素材", self.add_image),
                ("＋ 文字", lambda: self.add(text="SteamCanvas")),
                ("＋ 图层", self.add_blank_layer),
                ("＋ 蒙版", self.edit_mask),
                ("复制", self.duplicate),
                ("删除", self.remove),
            ]
        ):
            action = button(label, fn)
            if fn == self.edit_mask:
                self.mask_btn = action
            if fn == self.add_image:
                action.setStyleSheet("QPushButton{background:#246b99;color:white;font-weight:bold;} QPushButton:hover{background:#307fae;}")
                action.setToolTip("图片、GIF 或视频（MP4 / WebM，最长 20 秒，静音导入）")
            grid.addWidget(action, i // 2, i % 2)
        col.addWidget(self.tools)
        col.addLayout(row(self.undo_button, self.crop_button))
        body.addWidget(left)
        body.setCollapsible(1, False)
        center_widget = QWidget()
        center = QVBoxLayout(center_widget)
        center.setContentsMargins(0, 0, 0, 0)
        center.setSpacing(6)
        self.home = OutlinedCheckBox("主页模拟")
        self.home.toggled.connect(self.redraw)
        self.info = QLabel()
        center.addLayout(row(self.info, None, self.home))
        self.canvas = Canvas(self)
        self._zoom_reset = None
        self._bind_zoom_reset_shortcut()
        self.pick_on_canvas = QPushButton("＋  选择你的素材",self.canvas)
        self.pick_on_canvas.setStyleSheet("QPushButton{background:#153957;color:#e0f7ff;border:1px solid #77cbf8;border-radius:9px;font-weight:bold;} QPushButton:hover{background:#206da2;}")
        self.pick_on_canvas.setFixedSize(164,42)
        self.pick_on_canvas.clicked.connect(lambda: self._use_pick_image(self.current) if self.use_mode else self.add_image())
        self.pick_on_canvas.hide()
        center.addWidget(self.canvas, 1)
        self.play = button("▶ 播放", self.toggle)
        self.seek = QSlider(Qt.Horizontal)
        self.seek.setRange(0, 999)
        self.seek.sliderPressed.connect(self.pause)
        self.seek.valueChanged.connect(self.redraw)
        self.clock = QLabel()
        self.track_toggle = QPushButton("时间轴")
        self.track_toggle.setCheckable(True)
        self.track_toggle.setToolTip("展开时间轴，拖动蓝色末端调整作品时长，橙色表示未播完的一轮")
        self.duration_box = QDoubleSpinBox()
        self.duration_box.setDecimals(3)
        self.duration_box.setRange(.1, 20.)
        self.duration_box.setSingleStep(.1)
        self.duration_box.setKeyboardTracking(False)
        self.duration_box.setPrefix("总长 ")
        self.duration_box.setSuffix(" 秒")
        self.duration_box.setToolTip("作品总时长 · 输入秒数后固定，添加或替换图层不会改变时长")
        self.duration_box.valueChanged.connect(self.set_work_seconds)
        center.addLayout(row(self.play, self.seek, self.clock, self.duration_box, self.track_toggle))
        self.tracks = LoopTracks(self)
        self.track_area = QScrollArea()
        self.track_area.setWidgetResizable(True)
        self.track_area.setWidget(self.tracks)
        self.track_area.setFixedHeight(144)
        self.track_area.setStyleSheet("QScrollArea { background:#101a25; }")
        self.track_area.hide()
        center.addWidget(self.track_area)
        self.track_toggle.toggled.connect(self.track_area.setVisible)
        self.seek.valueChanged.connect(lambda _: self.tracks.update())
        body.addWidget(center_widget)
        body.setCollapsible(2, False)
        body.setStretchFactor(2, 1)
        panel = self.editor_right = QWidget()
        panel.setMinimumWidth(250)
        panel.setMaximumWidth(420)
        right = QVBoxLayout(panel)
        right.setContentsMargins(0, 0, 0, 0)
        body.addWidget(panel)
        body.setCollapsible(3, False)
        body.setStretchFactor(0, 0)
        body.setStretchFactor(1, 0)
        body.setStretchFactor(3, 0)
        body.setSizes([302, 248, 620, 340])
        self.replace_btn = button("替换素材", self.replace)
        self.cut_btn = button("使用抠图结果", self.use_cutout)
        right.addLayout(row(self.replace_btn, self.cut_btn))
        self.tabs = QTabWidget()
        right.addWidget(self.tabs, 1)
        self.fields = {}
        self.labels = {}
        self.checks = []
        self.build_props()
        # 特效卡片面板：做成「特效」标签页，不再和属性面板上下挤在一列
        self.effect_panel = EffectPanel()
        self.effect_panel.add_requested.connect(self._add_effect)
        self.effect_panel.changed.connect(self._effect_changed)
        self.effect_panel.duration_requested.connect(self.set_work_seconds)
        effect_tab = QWidget()
        effect_layout = QVBoxLayout(effect_tab)
        effect_layout.setContentsMargins(0, 0, 0, 0)
        effect_layout.addWidget(self.effect_panel)
        self.tabs.addTab(effect_tab, "特效")
        if AUTHOR:
            self._setup_author_tools()
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.status.setTextFormat(Qt.PlainText)
        self.progress = QProgressBar()
        self.cancel = button("取消任务", self.stop)
        self.progress.hide()
        self.cancel.hide()
        root.addLayout(row(self.status, self.progress, self.cancel))
        self.reset(
            blank_document(self.fixed_kind),
            {},
        )

    def dragEnterEvent(self, event):
        if any(
            u.toLocalFile()
            .lower()
            .endswith((".neko", ".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".mp4", ".webm"))
            for u in event.mimeData().urls()
        ):
            event.acceptProposedAction()

    def dropEvent(self, event):
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if not path:
                continue
            try:
                if path.lower().endswith(".neko"):
                    self.load(path)
                elif self.use_mode:
                    target = self.current
                    if not target or fixed_base(target) or custom_base(target) or target["text"] or target["slot_type"] == "text":
                        target = next((l for l in self.items if l["slot"] and not fixed_base(l) and not custom_base(l) and not l["text"] and l["slot_type"] == "image"),None)
                    if target is None:
                        return self.warn("此模板没有图片槽，请先点击「编辑模板」。")
                    self.focus_layer(target)
                    self._fill_slot(target, path)
                elif self.replace_btn.isEnabled():
                    # 当前选中的是图片类图层：询问替换还是作为新图层
                    box = QMessageBox(self)
                    box.setWindowTitle("作图坊")
                    box.setText(f"要如何处理「{Path(path).name}」？")
                    replace_btn = box.addButton("替换当前图层", QMessageBox.YesRole)
                    new_btn = box.addButton("作为新图层", QMessageBox.NoRole)
                    box.addButton("取消", QMessageBox.RejectRole)
                    box.exec()
                    clicked = box.clickedButton()
                    if clicked is replace_btn:
                        im, durations = self._read_media(path,self.current)
                        self.assign(im, durations)
                    elif clicked is new_btn:
                        self.add_image_file(path)
                else:
                    # 当前没有可替换的图片图层（文字/粒子/无选中）：直接作为新图层添加
                    self.add_image_file(path)
                event.acceptProposedAction()
            except Exception as exc:
                self.warn(exc)
            break

    def tab(self, name):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        widget = QWidget()
        scroll.setWidget(widget)
        self.tabs.addTab(scroll, name)
        form = QFormLayout(widget)
        form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        form.setVerticalSpacing(9)
        return form

    def field(self, form, key, label, options=None):
        if options is None:
            w = QLineEdit()
            w.setMaxLength(128)
            signal = w.textEdited
        elif options is True:
            w = OutlinedCheckBox(label)
            signal = w.toggled
        elif type(options[0]) == int:
            w = QSpinBox()
            w.setRange(*options)
            w.setKeyboardTracking(False)
            signal = w.valueChanged
        elif type(options[0]) == float:
            w = QDoubleSpinBox()
            w.setRange(*options)
            w.setDecimals(1)
            w.setSingleStep(0.1)
            w.setKeyboardTracking(False)
            signal = w.valueChanged
        else:
            w = combo(options)
            signal = (
                w.currentTextChanged if key == "typeface" else w.currentIndexChanged
            )
        signal.connect(lambda v: self.change(key, v))
        if key == "typeface":
            w.setMaxVisibleItems(16)
            w.setToolTip("模板仅保存字体名称，分享时不附带字体文件")
        self.fields[key] = w
        if options is True:
            form.addRow(w)
        else:
            form.addRow(label, w)
            self.labels[key] = form.labelForField(w)
        return w

    def build_props(self):
        f = self.tab("基础")
        self.field(f, "name", "名称")
        for k, name, lo, hi in [
            ("x", "中心 X", -4000, 4000),
            ("y", "中心 Y", -4000, 4000),
            ("w", "宽度", 1, 2000),
            ("h", "高度", 1, 2000),
            ("scale", "缩放 %", 5, 300),
            ("angle", "旋转 °", -360, 360),
            ("opacity", "不透明度", 0, 100),
        ]:
            self.field(f, k, name, (lo, hi))
        self.field(f, "contain", "完整显示原图", True)
        self.field(f, "visible", "显示图层", True)
        self.field(f, "locked", "锁定图层（不可编辑）", True)
        self.field(f, "slot", "可替换素材（标记为给用户替换的槽位）", True)
        self.field(f, "slot_name", "槽位名称（使用者看到的）")
        slot_type = combo(("图片", "文字"))
        self.fields["slot_type"] = slot_type
        slot_type.setToolTip("图片槽：使用者换图；文字槽：使用者只改文字")
        f.addRow("槽位类型", slot_type)
        self.labels["slot_type"] = f.labelForField(slot_type)
        slot_type.currentIndexChanged.connect(
            lambda i: self.change("slot_type", "image" if i == 0 else "text")
        )
        slot_fit = combo(("跟随素材", "保持模板原时长"))
        self.fields["slot_fit"] = slot_fit
        slot_fit.setToolTip("仅限编辑模式。使用模板时换入动态素材会自动跟随素材时长。")
        f.addRow("替换后时长", slot_fit)
        self.labels["slot_fit"] = f.labelForField(slot_fit)
        slot_fit.currentIndexChanged.connect(
            lambda i: self.change("slot_fit", "follow" if i == 0 else "fixed")
        )
        # 提示条放在「可替换素材」勾选框下方，只在有可替换图层时显示
        self.slot_hint = QLabel(
            "带蓝色「可替换」标签的图层会出现在使用者的素材清单中。"
        )
        self.slot_hint.setWordWrap(True)
        self.slot_hint.setStyleSheet("color:#8fdcff; font-size:9pt; padding:2px 4px;")
        self.slot_hint.setVisible(False)
        f.addRow(self.slot_hint)
        f.addRow(QLabel("拖动画布调整位置 · 滚轮缩放"))
        # 特效（原「动画」标签页）已移到右侧下方的特效卡片面板（EffectPanel）
        f = self.tab("输出")
        size_row = QHBoxLayout()
        self.size_label = QLabel()
        size_row.addWidget(QLabel("画布尺寸"))
        size_row.addWidget(self.size_label)
        f.addRow(size_row)
        self.field(f, "width", "宽度", (64, 1600))
        self.field(f, "height", "高度", (64, 2000))
        self.duration_mode = combo(("自动（跟随素材）", "固定作品时长"))
        self.duration_mode.currentIndexChanged.connect(self._duration_mode_changed)
        f.addRow("时长", self.duration_mode)
        self.field(f, "seconds", "总时长（秒）", (0.1, 20.0)).setDecimals(3)
        self.duration_info = QLabel("")
        self.duration_info.setWordWrap(True)
        self.duration_info.setStyleSheet("color:#8fd0ff; font-size:9pt;")
        f.addRow(self.duration_info)
        self.match_clip = button("采用当前素材时长", self._match_clip)
        f.addRow(self.match_clip)
        self.field(f, "fps", "输出 FPS", (5, 60))
        self.colors = combo(("256", "128", "64", "32"))
        f.addRow("GIF 颜色数", self.colors)
        self.field(f, "transparent", "透明底", True)
        f.addRow(button("设置纯色背景", lambda: self.color("bg")))
        hint = QLabel(
            "蒙版仅影响选中图层，替换图片时会保留。模板包含各层原始图片，分享前请检查素材。"
        )
        hint.setWordWrap(True)
        f.addRow(hint)
        f = self.tab("高级")
        self.field(f, "radius", "圆角 / 粒径", (1, 100))
        self.field(f, "stroke", "边框", (0, 40))
        self.field(f, "glow", "呼吸发光", (0, 32))
        self.field(f, "mask", "裁剪", MASKS)
        self.field(f, "matte_enabled", "启用图层蒙版", True)
        self.field(f, "link", "空图使用上方图片", True)
        for key, label, low, high in (
            ("mx", "蒙版偏移 X", -4000, 4000),
            ("my", "蒙版偏移 Y", -4000, 4000),
            ("ms", "蒙版缩放 %", 1, 1200),
        ):
            self.field(f, key, label, (low, high))
        for k, name in [("zoom", "图片缩放 %"), ("ox", "左右取景"), ("oy", "上下取景")]:
            self.field(f, k, name, (100, 400) if k == "zoom" else (-100, 100))
        edit = self.field(f, "text", "文字内容")
        edit.editingFinished.connect(self.finish_text)
        self.field(f, "font", "字号", (8, 200))
        self.field(f, "outline", "文字描边 px", (0, 24))
        self.outline_button = button("描边颜色", lambda: self.color("outline_color"))
        f.addRow(self.outline_button)
        self.field(f, "typeface", "系统字体", self.families)
        f.addRow(button("文字 / 描边 / 光效颜色", lambda: self.color("color")))

    def kinds(self):
        """当前可用的模板类型（按 KIND_OPTIONS 顺序）。"""
        return [k for k, _, _ in KIND_OPTIONS]

    def _border_layer(self, edge=False):
        for item in reversed(self.doc["layers"]):
            config = settings(self.assets.get(item["asset"]))
            if config and (config[0] == EDGE) == edge:
                return item
        return None

    def _choose_base(self):
        mode = choose_mode(self)
        if not mode:
            return
        title = "选择自定义背景" if mode == "custom" else "选择完整背景、精选图或主图"
        path = QFileDialog.getOpenFileName(self,title,"",FILES)[0]
        if not path:
            return
        try:
            image = read_picture(path)
            if mode == "custom":
                self._crop_base(image)
            else:
                self._load_base_picture(path,image)
        except Exception as exc:
            self.warn(exc)

    def _crop_base(self, image, item=None):
        dlg = BackgroundCrop(self,self.doc["kind"],image,self.doc["h"],item)
        try:
            if dlg.exec():
                self._apply_base(image, height=dlg.pixels.value(), zoom=dlg.zoom.value(),
                                 offsets=[f.value() for f in dlg.offsets], target=item)
        finally:
            dlg.deleteLater()

    def _load_base_picture(self, path, image):
        side = None
        if self.doc["kind"] == ART and image.width == 506:
            path2 = QFileDialog.getOpenFileName(self, "选择配套侧图（100px）",
                                                str(Path(path).parent), "侧图 (*.png *.jpg *.jpeg *.webp *.bmp)")[0]
            if not path2:
                return
            side = read_picture(path2)
        self._apply_base(artwork_base(self.doc["kind"], image, side))

    def _apply_base(self, image, *, height=None, zoom=100, offsets=(0,0), target=None):
        layers = self.doc["layers"]
        base = target or next((l for l in layers if (fixed_base(l) or custom_base(l)) and not l["text"]), None)
        if base is None:
            base = next((l for l in layers if l["slot"] and not l["text"]
                         and l["slot_type"] == "image" and not l["asset"]
                         and l["slot_name"] in ("","作品","底图","背景") and not l["effects"]
                         and (l["w"],l["h"]) == (self.doc["w"],self.doc["h"])), None)
        if base is None:
            if len(layers) >= 32:
                return self.warn("最多 32 个图层")
            base = layer("展柜底图", 1, 1, 0, 0)
            layers.insert(0, base)
        w,h = (self.doc["w"],height) if height else image.size
        self.history.restoring = True
        try:
            self.fields["height"].setValue(h)
            key = target["asset"] if target else self.store(image, prefix="custom" if height else "base")
            base.update(scale=100,angle=0,zoom=zoom,ox=offsets[0],oy=offsets[1],
                        name="自定义背景" if height else "展柜底图", locked=False, contain=False,
                        asset=key, gif=[], slot=True, slot_name="",
                        w=w,h=h,x=w//2,y=h//2,visible=True)
            self.prune()
            self.refresh()
            self.focus_layer(base)
        finally:
            self.history.restoring = False
        self.history.record()
        self.status.setText(f"底图已载入 · {w} × {h}  " + ("拖动取景，滚轮缩放。" if height else "Steam 背景已定位。"))

    def _sync_artwork(self):
        kind = self.doc["kind"]
        enabled = kind in (ART, FEATURE)
        self.base_btn.setVisible(enabled)
        self.base_btn.setEnabled(enabled)
        if not AUTHOR:
            return
        self.tabs.setTabVisible(4, enabled and not self.use_mode)
        self.tabs.setTabVisible(5, enabled and not self.use_mode)
        if enabled:
            def config(edge):
                item = self._border_layer(edge)
                return settings(self.assets[item["asset"]]) if item else None
            self.border_panel.sync(kind, config(False), config(True))

    def _kind_changed(self, index):
        if self.busy or index < 0:
            return
        kind = self.kinds()[index]
        if kind == self.fixed_kind:
            return
        if self.confirm():
            self.reset(blank_document(kind), {})
        else:
            self.busy = True
            self.kind_box.setCurrentIndex(self.kinds().index(self.fixed_kind))
            self.busy = False

    def warn(self, msg):
        QMessageBox.warning(self, "作图坊", str(msg))

    def confirm(self):
        if self.job:
            self.warn("请先等待任务结束或取消任务")
            return False
        return (
            not self.dirty
            or QMessageBox.question(self, "切换模板", "放弃未保存的修改？")
            == QMessageBox.Yes
        )

    def create(self):
        if self.confirm():
            kind = self.fixed_kind
            wall, video = self.wall, self.video
            height = self.doc["h"] if self.doc["kind"] != GUIDE else 944
            self.reset(blank_document(kind, height), {})
            if wall is not None and kind != GUIDE:
                self.wall, self.video = wall, video
                self.sync_bg()
                self.proxy_start()

    def reset(self, doc, assets):
        self.pause()
        self.busy = True
        split_legacy_frames(doc, assets)
        self.doc, self.assets = doc, assets
        self._crop_originals.clear()
        self.loop_modes = {}
        self.fixed_kind = doc["kind"]
        self.use_mode = False
        self.imported = False
        self._show_workspace()
        if self.fixed_kind in self.kinds():
            idx = self.kinds().index(self.fixed_kind)
            self.kind_box.setCurrentIndex(idx)
            self.preset_kind.setCurrentIndex(idx)
        self.wall = self.bg = None
        self.proxy = []
        self.video = ""
        self.list_presets()
        self.seek.setValue(0)
        self.busy = False
        self.refresh()
        self.history.reset()
        missing = {
            l["typeface"]
            for l in doc["layers"]
            if l["text"]
            and l["typeface"] not in self.families
            and not QFontInfo(QFont(l["typeface"])).exactMatch()
        }
        self.status.setText(
            "缺少字体，已临时替代，原字体名称保留：" + "、".join(sorted(missing))
            if missing
            else "拖动图层排序，双击文字编辑内容，双击图片替换素材。" if self.items
            else "点击「＋ 素材」「＋ 文字」或「＋ 图层」开始创作，也可以直接拖入素材。"
        )

    def refresh(self, *args):
        if self.busy:
            return
        self.busy = True
        self._sync_artwork()
        self.layers.itemDelegate().cache.clear()
        self.layers.clear()
        self.items = list(reversed(self.doc["layers"]))
        self.layer_heading.setText(f"图层   {len(self.items)}      ·      拖动排序")
        for l in self.items:
            self.layers.addItem(self.caption(l))
        self.busy = False
        if hasattr(self, "slot_hint"):
            self.slot_hint.setVisible(any(l.get("slot") for l in self.doc["layers"]))
        if self.use_mode:
            self._rebuild_use_list()
        self.focus_layer(next((l for l in self.items if not settings(self.assets.get(l["asset"]))),
                              self.items[0] if self.items else None))

    def caption(self, l):
        return (
            ("● " if l.get("slot") else "")
            + ("隐 · " if not l["visible"] else "")
            + (
                ("蒙版 · " if l["matte_enabled"] else "蒙版停用 · ")
                if l["matte"]
                else ""
            )
            + ("锁 · " if l["locked"] else "")
            + (l["name"] + " · " + l["text"][:16] if l["text"] else l["name"])
        )

    def focus_layer(self, l):
        index = next((i for i, item in enumerate(self.items) if item is l), -1)
        if index == self.layers.currentRow():
            self.select(index)
        else:
            self.layers.setCurrentRow(index)

    def select(self, i):
        if self.busy:
            return
        l = self.items[i] if i >= 0 else None
        if self.use_mode and l is not None and not l.get("slot"):
            l = None
        if l is not self.current:
            self.mask_target = False
        no_previous = self.current is None
        self.current = l
        self.outline_button.setVisible(bool(l and l["text"]))
        if l:
            self.outline_button.setText("描边颜色   " + l["outline_color"])
        self.busy = True
        # tab 顺序：基础(0) / 输出(1) / 高级(2) / 特效(3)。「输出」不依赖选中图层。
        for n in range(4):
            self.tabs.setTabEnabled(n, n in (1, 3) or bool(l))
        if no_previous and l and self.tabs.currentIndex() == 1:
            self.tabs.setCurrentIndex(0)
        for key, card in self.effect_panel.cards.items():
            card.setEnabled(is_particle(key) or bool(l and not l["locked"] and not particle_layer(l)))
        if l and self.tabs.currentIndex() == 3 and self.layers.hasFocus():
            self.tabs.setCurrentIndex(0)
        is_frame = l and settings(self.assets.get(l["asset"]))
        self.replace_btn.setEnabled(bool(l and not l["text"] and not particle_layer(l) and not is_frame))
        self.cut_btn.setEnabled(self.replace_btn.isEnabled())
        self.sync_mask_button()
        if hasattr(self, "size_label"):
            self.size_label.setText(f"{self.doc['w']} × {self.doc['h']}")
        d = self.doc
        for key, w in self.fields.items():
            if key in ("width", "height", "fps", "seconds", "transparent"):
                value = d[{"width": "w", "height": "h"}.get(key, key)]
                if key == "width":
                    w.setEnabled(d["kind"] == FREE)
                if key == "height":
                    w.setEnabled(d["kind"] != GUIDE and (AUTHOR or not self._border_layer()))
            elif l:
                value = l[key]
                w.setEnabled(
                    not l["locked"]
                    or key in ("locked", "visible", "zoom", "ox", "oy", "text")
                )
                if key in ("zoom", "ox", "oy"):
                    w.setVisible(not l["text"])
                    self.labels[key].setVisible(not l["text"])
                if key in ("text", "font", "typeface", "outline"):
                    w.setVisible(bool(l["text"]))
                    self.labels[key].setVisible(bool(l["text"]))
                if key in ("slot_name", "slot_type", "slot_fit"):
                    w.setVisible(bool(l["slot"]))
                    self.labels[key].setVisible(bool(l["slot"]))
            else:
                continue
            if isinstance(w, QLineEdit):
                w.setText(value)
            elif isinstance(w, QComboBox):
                if key == "typeface":
                    w.setCurrentText(
                        QFontInfo(QFont(value)).family()
                        if value not in self.families
                        else value
                    )
                    if (
                        w.findText(value) < 0
                        and w.findText(QFontInfo(QFont(value)).family()) < 0
                    ):
                        w.setCurrentIndex(-1)
                        w.setPlaceholderText("系统默认字体")
                elif key in ("slot_type", "slot_fit"):
                    if key == "slot_type":
                        w.setCurrentIndex(0 if value == "image" else 1)
                    else:
                        w.setCurrentIndex(0 if value == "follow" else 1)
                else:
                    w.setCurrentIndex(value)
            elif isinstance(w, QSpinBox):
                w.setValue(value)
            elif isinstance(w, QDoubleSpinBox):
                w.setValue(float(value))
            else:
                w.setChecked(value)
        self._sync_anim_fields(l)
        self._sync_duration_ui()
        if hasattr(self, "effect_panel"):
            self.effect_panel.set_layer(l)
        self.busy = False
        self.invalidate(False)

    # 每个动画效果勾选框 → 它才需要的参数控件（「每段循环次数」「幅度」「反向」为通用）
    ANIM_PARAMS = {
        0: ("pivotX", "pivotY"),          # 旋转
        1: ("amount",),                   # 摇摆
        2: ("amount",),                   # 浮动
        3: ("amount",),                   # 横移
        4: ("amount",),                   # 呼吸
        5: ("amount",),                   # 渐变
        6: ("amount",),                   # 闪烁
        7: ("cycles", "amount", "reverse"),  # 滚动
        8: ("cycles", "reverse"),         # 扫光
        9: ("cycles", "reverse"),         # 打字
    }

    def _sync_anim_fields(self, l):
        """旧「动画」勾选框已移除，特效参数改由 EffectPanel 按 schema 生成，这里留空兼容。"""
        return

    # ---------- 使用态（替换清单） ----------
    def set_use_mode(self, on):
        """进入/退出「使用模板」态：只显示可替换槽位，其它图层锁定。"""
        if self.use_mode and not on and self.doc["duration_mode"] == "auto":
            self.doc.update(seconds=max(.1,effective_seconds(self.playback_doc())), duration_mode="manual")
            self.history.record()
        self.imported = True
        self.use_mode = bool(on)
        if not self.use_mode:
            self.loop_modes.clear()
        self.mask_target = False
        self._show_workspace()
        self.refresh()
        if self.use_mode:
            self.focus_layer(next((l for l in self.items if l["slot"]),None))
        self.status.setText("从左侧选择素材，或用「载入底图」选择 Steam 或自定义背景。" if self.use_mode and self.fixed_kind != GUIDE
                            else "从左侧选择要替换的素材。" if self.use_mode
                            else "编辑模式 · 可单独删除边框和贴边特效，按 Ctrl+Z 撤销。")

    def _show_workspace(self):
        self.duration_box.setVisible(not self.use_mode)
        self._sync_artwork()
        self.use_bar.setVisible(self.use_mode)
        for widget in (self.editor_left,self.editor_right,self.kind_title,self.kind_box,self.save_btn):
            widget.setVisible(not self.use_mode)
        self.edit_toggle.setVisible(self.imported)
        self.edit_toggle.setText("编辑模板" if self.use_mode else "返回使用模板")

    def toggle_use_mode(self):
        self.set_use_mode(not self.use_mode)

    def _rebuild_use_list(self):
        if self.use_mode:
            self.use_bar.rebuild()

    def _use_pick_image(self, l):
        if custom_base(l):
            return self._crop_base(self.assets[l["asset"]],l)
        if fixed_base(l):
            return self._choose_base()
        path = QFileDialog.getOpenFileName(self, "替换素材", "", IMAGES)[0]
        if not path:
            return
        try:
            self._fill_slot(l, path)
        except Exception as e:
            self.warn(e)

    def _fill_slot(self, item, path):
        im, durations = self._read_media(path, item)
        self.focus_layer(item)
        self.assign(im, durations)

    def _use_edit_text(self, l):
        from PySide6.QtWidgets import QInputDialog
        text, ok = QInputDialog.getText(self, "改文字", "文字内容：", text=l.get("text", ""))
        if ok:
            l["text"] = text
            self.refresh()
            self.focus_layer(l)
            self.history.record()

    def _sync_duration_ui(self):
        """根据 duration_mode 同步「时长」下拉与「手动时长」输入框，并显示有效时长。"""
        mode = self.doc.get("duration_mode", "auto")
        eff = effective_seconds(self.playback_doc())
        clip = sum(self.current["gif"])/1000 if self.current else 0
        self.match_clip.setVisible(bool(clip))
        self.match_clip.setText(f"采用当前素材时长 · {clip:g} 秒")
        combo = self.duration_mode
        old = combo.blockSignals(True)
        combo.setCurrentIndex(0 if mode == "auto" else 1)
        combo.blockSignals(old)
        self.duration_box.setPrefix("自动 " if mode == "auto" else "总长 ")
        for spin in (self.duration_box, self.fields["seconds"]):
            old = spin.blockSignals(True)
            spin.setValue(eff)
            spin.blockSignals(old)
        self.effect_panel.update_timing(eff)
        sec = self.fields.get("seconds")
        if sec is not None:
            sec.setEnabled(mode == "manual")
            lbl = self.labels.get("seconds")
            if lbl is not None:
                lbl.setEnabled(mode == "manual")
        info = getattr(self, "duration_info", None)
        if info is not None:
            if mode == "auto":
                info.setText(
                    f"输出时长：{eff:.2f} 秒（自动计算，参考帧率 {effective_fps(self.doc)}）"
                )
            else:
                note = "动图原速循环，添加素材不改变时长。"
                if clip and abs(eff/clip - round(eff/clip)) > 1e-6:
                    note = f"当前素材最后一轮只播放 {eff % clip:.2f} 秒，首尾可能跳变。"
                info.setText(f"作品 {eff:.2f} 秒 · " + note)

    def _match_clip(self):
        if self.current and self.current["gif"]:
            self.set_work_seconds(sum(self.current["gif"])/1000)

    def set_work_seconds(self, seconds):
        if self.busy or self.use_mode:
            return
        self.pause()
        self.doc["duration_mode"] = "manual"
        self.change("seconds", max(.1, min(20., round(float(seconds), 3))))

    def _duration_mode_changed(self):
        if self.busy:
            return
        if self.duration_mode.currentIndex() == 1:
            self.set_work_seconds(effective_seconds(self.playback_doc()))
            return
        self.doc["duration_mode"] = "auto"
        self._sync_duration_ui()
        self.history.record()
        self.invalidate(False)

    def change(self, key, v):
        if self.busy:
            return
        if key in ("width", "height", "fps", "seconds", "transparent"):
            axis = {"width": "w", "height": "h"}.get(key, key)
            if key in ("width", "height"):
                anchor = "x" if axis == "w" else "y"
                old_size = self.doc[axis]
                for item in self.doc["layers"]:
                    if (
                        item[axis] == old_size
                        and item[anchor] == old_size // 2
                        and item["scale"] == 100
                    ):
                        item[axis] = v
                        item[anchor] = v // 2
                    elif item[anchor] == old_size // 2:
                        item[anchor] = v // 2
            self.doc[axis] = v
            if key == "height" and self.doc["kind"] in (ART, FEATURE):
                for item in self.doc["layers"]:
                    cfg = settings(self.assets.get(item["asset"]))
                    if cfg and AUTHOR:
                        visible = item["visible"]
                        self._render_border(item, cfg)
                        item["visible"] = visible
                    elif cfg:
                        im = self.assets[item["asset"]]
                        item["asset"] = self.store(im.resize((self.doc["w"], v),Image.Resampling.LANCZOS))
                self.prune()
            if key in ("width", "height") and self.current:
                self.busy = True
                for prop in (anchor, axis):
                    self.fields[prop].setValue(self.current[prop])
                self.busy = False
            if key in ("width", "height", "seconds"):
                self.proxy = []
                self.sync_bg()
                if self.video:
                    self.status.setText(
                        "尺寸或时长已改变，请在「输出」重新生成动态预览。"
                    )
        elif key == "duration_mode":
            self.doc["duration_mode"] = v
        elif self.current:
            l = self.current
            old = l[key]
            l[key] = v
            if (
                key in ("w", "h", "scale")
                and l["w"] * l["h"] * l["scale"] ** 2 > 60000000000
            ):
                l[key] = old
                self.fields[key].setValue(old)
                self.status.setText("单层缩放后最多支持 600 万像素")
                return
            if l["matte"] and key in ("x", "y", "scale"):
                if l["coupled"]:
                    if key == "scale":
                        for attr in ("mx", "my", "ms"):
                            limit = 1200 if attr == "ms" else 4000
                            l[attr] = min(
                                limit,
                                max(
                                    1 if attr == "ms" else -limit,
                                    round(l[attr] * v / old),
                                ),
                            )
                elif key in ("x", "y"):
                    attr = "m" + key
                    l[attr] = min(4000, max(-4000, l[attr] + old - v))
                self.busy = True
                for attr in ("mx", "my", "ms"):
                    self.fields[attr].setValue(l[attr])
                self.busy = False
            self.layers.currentItem().setText(self.caption(l))
            self.sync_mask_button()
            if key == "locked":
                self.select(self.layers.currentRow())
            if key == "fx":
                self._sync_anim_fields(l)
            if key == "slot":
                self.layers.viewport().update()
                if hasattr(self, "slot_hint"):
                    self.slot_hint.setVisible(
                        any(x.get("slot") for x in self.doc["layers"])
                    )
                for k2 in ("slot_name", "slot_type", "slot_fit"):
                    w2 = self.fields.get(k2)
                    if w2 is not None:
                        w2.setVisible(bool(l["slot"]))
                        lbl2 = self.labels.get(k2)
                        if lbl2 is not None:
                            lbl2.setVisible(bool(l["slot"]))
        self.invalidate(
            group=(
                key
                if key in ("text", "name", "scale", "angle", "zoom", "ms", "font", "outline")
                else None
            )
        )

    def _add_particle(self, type_):
        from wj5666619.media.image.effects import add, EFFECTS
        w, h = self.doc["w"], self.doc["h"]
        self.insert(layer(EFFECTS[type_]["name"], w, h, w // 2, h // 2,
                          particles=2 if type_ == "petal" else 1,
                          effects=add([], type_), slot=False))

    def _add_effect(self, type_):
        """卡片点击：给当前图层加一条特效。"""
        if is_particle(type_):
            return self._add_particle(type_)
        if not self.current or self.current.get("locked"):
            return
        if particle_layer(self.current):
            return self.warn("请在图片或文字图层添加这个特效")
        if len(self.current["effects"]) >= 12:
            return self.warn("每个图层最多添加 12 个特效")
        from wj5666619.media.image.effects import add as effect_add
        self.current["effects"] = effect_add(self.current.get("effects") or [], type_)
        if hasattr(self, "effect_panel"):
            self.effect_panel.set_layer(self.current)
            self.effect_panel.reveal(len(self.current["effects"])-1)
        self.invalidate()

    def _effect_changed(self):
        """特效面板里改了参数/顺序/删除：立刻重绘并记录历史。"""
        if (self.current and self.current["particles"] and not self.current["effects"]
                and not self.current["asset"] and not self.current["text"]):
            self.remove()
            return
        self.invalidate(group="effects")

    def color(self, key):
        l = self.doc if key == "bg" else self.current
        if not l or l.get("locked"):
            return
        c = QColorDialog.getColor(QColor(l[key]), self)
        if c.isValid():
            l[key] = c.name()
            if key == "outline_color":
                self.outline_button.setText("描边颜色   " + c.name())
            if key == "bg":
                self.fields["transparent"].setChecked(False)
            self.invalidate()

    def playback_doc(self):
        return loop_document(self.doc,self.loop_modes) if self.use_mode else self.doc

    def invalidate(self, dirty=True, group=None):
        if dirty:
            self.history.record(group)
        if self.use_mode:
            self.use_bar.sync_adjusters()
            self.use_bar.update_clock()
        self.layers.viewport().update()
        d = self.playback_doc()
        self._sync_duration_ui()
        self.tracks.refresh()
        self.scene = Scene(d, self.assets, render_text)
        self.preview_scene = None
        dimensions = f"{d['w']} × {d['h']}"
        self.size_label.setText(dimensions)
        if d["kind"] == ART:
            dimensions = f"主 506  ·  缝 {RIGHT-506}  ·  侧 100  ×  {d['h']}"
        self.info.setText(f"{d['kind']}    {dimensions}   ·   {effective_fps(d)} FPS")
        self.redraw()

    def redraw(self):
        if self.busy:
            return
        sec = effective_seconds(self.playback_doc())
        now = self.seek.value()/1000*sec
        self.clock.setText(f"{now:.2f} / {sec:g} 秒" if self.use_mode else f"{now:.2f} 秒")
        self.pick_on_canvas.setVisible((not self.items and not self.use_mode and not self.home.isChecked()) or bool(self.use_mode and self.current
            and not self.current["asset"] and not self.current["text"] and self.current["slot_type"]=="image"
            and not self.home.isChecked() and not self.current["link"]))
        self.canvas.update()

    def preview_factor(self, zoom):
        pixels = max(
            [self.doc["w"] * self.doc["h"]]
            + [math.prod(size_of(l)) for l in self.doc["layers"]]
        )
        return max(1, min(math.ceil(zoom), int(math.sqrt(6000000 / pixels))))

    def frame(self, factor=1):
        t = self.seek.value() / 1000
        bg = self.bg
        if self.proxy:
            bg = self.proxy[int(t * len(self.proxy))].resize(
                (self.doc["w"], self.doc["h"])
            )
        if factor == 1:
            return self.scene.frame(t, bg)
        if not self.preview_scene or self.preview_scene.factor != factor:
            self.preview_scene = self.scene.enlarged(factor)
        if bg is not None:
            bg = bg.resize(
                (bg.width * factor, bg.height * factor), Image.Resampling.LANCZOS
            )
        return self.preview_scene.frame(t, bg)

    def toggle(self):
        if self.timer.isActive():
            self.pause()
        else:
            self.origin = (
                time.monotonic() - self.seek.value() / 1000 * effective_seconds(self.playback_doc())
            )
            self.timer.start(40)
            self.play.setText("Ⅱ 暂停")

    def tick(self):
        sec = effective_seconds(self.playback_doc()) or 1.0
        self.seek.setValue(
            int((time.monotonic() - self.origin) * 1000 / sec) % 1000
        )

    def pause(self):
        self.timer.stop()
        self.play.setText("▶ 播放")

    def hideEvent(self, event):
        self.pause()
        super().hideEvent(event)

    def showEvent(self, event):
        self.list_local()
        super().showEvent(event)

    def add_blank_layer(self):
        if len(self.items) >= 32:
            return self.warn("最多 32 个图层")
        # A transparent pixel is portable in v7 and never hides layers below it.
        self.add(name="空白图层", asset=self.store(Image.new("RGBA", (1, 1))))
        self.tabs.setCurrentIndex(0)
        self.status.setText("已添加透明图层，点「替换素材」或拖入素材即可填充。")

    def add(self, **opts):
        w, h = self.doc["w"], self.doc["h"]
        name = "文字" if "text" in opts else "粒子" if "particles" in opts else "图片"
        l = layer(name, w, h, w // 2, h // 2, slot=name != "文字")
        l.update(opts)
        if l["text"]:
            l["font"] = min(48, max(8, w // 7))
        self.insert(l)

    def insert(self, l):
        if len(self.doc["layers"]) >= 32:
            self.warn("最多 32 个图层")
            return
        layers = self.doc["layers"]
        index = len(layers)
        while index and settings(self.assets.get(layers[index-1]["asset"])):
            index -= 1
        layers.insert(index,l)
        self.refresh()
        self.focus_layer(l)
        self.history.record()

    def duplicate(self):
        if self.current:
            self.insert(copy.deepcopy(self.current))

    def remove(self):
        if self.use_mode or not self.current:
            return
        if self.current["locked"] and not settings(self.assets.get(self.current["asset"])):
            self.status.setText("该图层已锁定，请在「基础」取消锁定后删除。")
            return
        self.doc["layers"].pop(-1 - self.layers.currentRow())
        self.prune()
        self.refresh()
        self.history.record()
        self.status.setText("图层已删除 · Ctrl+Z 可撤销")

    # ---------- 图层右键菜单：排序 / 显隐 / 锁定 ----------
    def _move_layer_row(self, target):
        """把当前图层在列表中移动到目标行；直接重排数据后刷新，
        避免部分 Qt 版本对相邻 moveRow 拒绝（拖拽排序链路仍走 rowsMoved）。"""
        if self.use_mode or not self.current:
            return
        n = len(self.items)
        target = max(0, min(n - 1, target))
        r = self.layers.currentRow()
        if n < 2 or target == r:
            return
        moved = self.items.pop(r)
        self.items.insert(target, moved)
        self.doc["layers"][:] = reversed(self.items)
        self.refresh()
        self.focus_layer(moved)
        self.history.record()

    def layer_move_up(self):
        self._move_layer_row(self.layers.currentRow() - 1)

    def layer_move_down(self):
        self._move_layer_row(self.layers.currentRow() + 1)

    def layer_bring_front(self):
        self._move_layer_row(0)

    def layer_send_back(self):
        self._move_layer_row(self.layers.count() - 1)

    def layer_toggle_visible(self):
        if not self.current or self.use_mode:
            return
        self.fields["visible"].setChecked(not self.current["visible"])

    def layer_toggle_locked(self):
        if not self.current or self.use_mode:
            return
        self.fields["locked"].setChecked(not self.current["locked"])

    def _bind_zoom_reset_shortcut(self):
        old = getattr(self, "_zoom_reset", None)
        if old is not None:
            old.deleteLater()
        self._zoom_reset = QShortcut(QKeySequence(shortcuts.sequence("zoom_reset")), self)
        self._zoom_reset.setContext(Qt.ApplicationShortcut)
        self._zoom_reset.activated.connect(self.reset_view_zoom)

    def apply_shortcuts(self):
        """改绑后重建本编辑器快捷键（缓存单实例，由外壳统一调用）。"""
        self._bind_zoom_reset_shortcut()

    def reset_view_zoom(self):
        """画布视图缩放回到 100%。"""
        self.canvas.view_zoom = 1.0
        self.canvas.update()

    def reordered(self, parent, first, last, dest, row):
        if self.busy:
            return
        moved = self.items.pop(first)
        self.items.insert(row - int(row > first), moved)
        self.doc["layers"][:] = reversed(self.items)
        self.focus_layer(moved)
        self.invalidate()

    def finish_text(self):
        if (
            not self.busy
            and self.current
            and not self.current["text"]
            and self.fields["text"].isVisible()
        ):
            self.fields["text"].setText("文字")
            self.change("text", "文字")

    def edit_layer(self, item):
        if self.current and self.current["text"]:
            self.tabs.setCurrentIndex(2)
            edit = self.fields["text"]
            edit.setFocus()
            edit.selectAll()
        elif self.replace_btn.isEnabled():
            self.replace()

    def prune(self):
        keep = refs(self.doc)
        self.assets = {k: self.assets[k] for k in keep}
        # 同步清理裁剪前原图副本中已无图层引用的孤儿条目，避免原图副本随裁剪/删除持续累积
        for k in list(self._crop_originals):
            if k not in keep:
                self._crop_originals.pop(k, None)

    def store(self, im, prefix=""):
        key = "assets/" + prefix + uuid.uuid4().hex + ".png"
        self.assets[key] = im
        return key

    def auto_fps(self, durations):
        """导入 GIF 动图时同步输出帧率：原图什么帧率，导出就是什么帧率。

        等效帧率 = 帧数 ÷ 总时长（秒），直接写进 doc["fps"]（不再「只升不降」）。
        保留用户指定的手动时长。
        （自动时长模式下 effective_seconds() 会按 GIF 周期自动算，不用改 seconds）
        """
        if not durations:
            return
        total_ms = sum(durations)
        if total_ms > 0:
            need = max(5, min(60, round(len(durations) * 1000 / total_ms)))
            if need != self.doc["fps"]:
                self.doc["fps"] = need
                if "fps" in self.fields:
                    self.busy = True
                    self.fields["fps"].setValue(need)
                    self.busy = False
                self.info.setText(
                    f"{self.doc['kind']}    {self.doc['w']} × {self.doc['h']}   ·   {need} FPS"
                )
        self._sync_duration_ui()

    def add_picture(self, im, durations, name):
        """把已解码的图片/雪碧图作为新图层添加（按画布比例自动缩放）。"""
        frame_w = im.width // len(durations) if durations else im.width
        k = min(
            self.doc["w"] / frame_w,
            self.doc["h"] / im.height,
            10,
        )
        self.add(
            name=name[:60],
            asset=self.store(im),
            gif=durations,
            w=max(1, round(frame_w * k)),
            h=max(1, round(im.height * k)),
        )
        self.auto_fps(durations)
        self.prune()

    def _read_media(self, path, replacing=None):
        if Path(path).suffix.lower() not in (".mp4", ".webm"):
            return load_picture_file(path)
        from concurrent.futures import ThreadPoolExecutor
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QProgressDialog
        retained = refs({"layers":[dict(l,asset="") if l is replacing else l for l in self.doc["layers"]]})
        budget = max(0,32000000 - sum(self.assets[k].width*self.assets[k].height for k in retained))
        dialog = QProgressDialog("正在导入视频，自动适配帧率和分辨率…", "", 0, 0, self)
        dialog.setWindowTitle("导入素材")
        dialog.setCancelButton(None)
        dialog.setMinimumDuration(0)
        timer = QTimer(dialog)
        with ThreadPoolExecutor(max_workers=1) as pool:
            job = pool.submit(load_picture_file,path,budget)
            timer.timeout.connect(lambda: dialog.accept() if job.done() else None)
            timer.start(50)
            dialog.exec()
            timer.stop()
            dialog.deleteLater()
            return job.result()

    def add_image(self):
        path = QFileDialog.getOpenFileName(self, "添加素材", "", IMAGES)[0]
        if path:
            try:
                im, durations = self._read_media(path)
                self.add_picture(im, durations, Path(path).stem)
            except Exception as e:
                self.warn(e)

    def add_image_file(self, path):
        """拖入文件：作为新图层添加。"""
        im, durations = self._read_media(path)
        self.add_picture(im, durations, Path(path).stem)

    def target(self, mask):
        l = self.current
        self.mask_target = bool(l and mask and l["matte"] and not l["particles"])
        if self.mask_target and not l["coupled"]:
            self.tabs.setCurrentIndex(2)
            self.tabs.widget(2).ensureWidgetVisible(self.fields["ms"])
        elif not self.mask_target and l and l["matte"]:
            self.tabs.setCurrentIndex(0)
        self.sync_mask_button()
        self.layers.viewport().update()
        self.canvas.update()
        if l and l["matte"]:
            self.status.setText(
                ("蒙版" if self.mask_target else "图片")
                + "已选中 · "
                + (
                    "已关联，拖动或滚轮缩放会同时调整两者"
                    if l["coupled"]
                    else "已解链，拖动或滚轮缩放只调整选中对象"
                )
                + " · 双击蒙版修边"
            )

    def toggle_chain(self):
        l = self.current
        if l and l["matte"] and not l["locked"]:
            l["coupled"] = not l["coupled"]
            self.target(self.mask_target)
            self.invalidate()

    def sync_mask_button(self):
        l = self.current
        independent = bool(l and l["matte"] and not l["coupled"] and not l["particles"])
        for attr in ("mx", "my", "ms"):
            self.fields[attr].setVisible(independent)
            self.labels[attr].setVisible(independent)
        self.fields["matte_enabled"].setVisible(
            bool(l and l["matte"] and not l["particles"])
        )
        self.mask_btn.setText("编辑蒙版" if l and l["matte"] else "＋ 蒙版")
        self.mask_btn.setEnabled(bool(l and not l["locked"] and not l["particles"]))
        self.mask_btn.setToolTip("请选择未锁定的图片或文字图层")

    def edit_mask(self):
        l = self.current
        if not l or l["locked"] or l["particles"]:
            return
        self.pause()
        try:
            # Keep the mask in local coordinates. The scene applies animation later.
            work = dict(l, matte="")
            work["scale"] = max(
                5,
                round(
                    min(1600 / max(l["w"], l["h"]), max(1, 1024 / max(l["w"], l["h"])))
                    * 100
                ),
            )
            src = self.scene.source(l)
            if l.get("gif") and src is not None:
                # GIF 素材取首帧做蒙版编辑（雪碧图不是单帧，不能直接当源图）
                src = self.scene.gif_source(l, src, 0.0)
            base = picture(
                work, src, self.assets, l["text"] or None, render_text
            )
            old = self.assets.get(l["matte"])
            if old is not None and (l["mx"] or l["my"] or l["ms"] != l["scale"]):
                ratio = l["ms"] / l["scale"]
                dx = base.width * (0.5 - 0.5 * ratio + l["mx"] / size_of(l)[0])
                dy = base.height * (0.5 - 0.5 * ratio + l["my"] / size_of(l)[1])
                base = base.transform(
                    base.size,
                    Image.Transform.AFFINE,
                    (ratio, 0, dx, 0, ratio, dy),
                    Image.Resampling.BICUBIC,
                )
            editor = MaskEditor(self, base, old.getchannel("A") if old else None,
                                output_size=size_of(l))
            try:
                if editor.exec():
                    self.set_matte(None if editor.removed else editor.mask)
            finally:
                editor.deleteLater()
        except Exception as exc:
            self.warn(exc)

    def set_matte(self, mask):
        if mask is None or not self.current["matte"]:
            self.current.update(mx=0, my=0, ms=self.current["scale"], coupled=True)
        if mask is None:
            self.mask_target = False
        if mask is None:
            self.current["matte"] = ""
        else:
            im = Image.new("RGBA", mask.size, "white")
            im.putalpha(mask)
            self.current["matte"] = self.store(im)
        self.prune()
        self.current["matte_enabled"] = True
        self.select(self.layers.currentRow())
        self.layers.currentItem().setText(self.caption(self.current))
        self.target(mask is not None)
        if mask is not None:
            idx = self.layers.currentRow()
            if (not self.doc["transparent"] or self.bg is not None or self.video
                    or any(item["visible"] for item in self.items[idx+1:])):
                self.status.setText("已应用图层蒙版。透明处会露出下层或背景，隐藏下层并启用透明底可检查孔位。")
        self.invalidate()

    def replace(self):
        if not self.current:
            return
        if custom_base(self.current) or fixed_base(self.current):
            return self._choose_base()
        path = QFileDialog.getOpenFileName(self, "选择素材", "", IMAGES)[0]
        if path:
            try:
                im, durations = self._read_media(path,self.current)
                self.assign(im, durations)
            except Exception as e:
                self.warn(e)

    def assign(self, im, gif=None):
        if self.current is None:
            if not self.items:
                self.add_picture(im, gif or [], "图片")
            return
        if gif and sum(gif) > 20000:
            raise ValueError("动画超过 20 秒，请先裁短再替换。")
        if gif and self.use_mode:
            self.doc["duration_mode"] = "auto"
        elif (not self.use_mode and self.doc["duration_mode"] == "auto"
              and self.current.get("slot_fit") == "fixed" and self.current.get("slot")):
            self.doc.update(seconds=max(.1, effective_seconds(self.playback_doc())), duration_mode="manual")
        if self.use_mode and self.current["name"] == "展柜底图":
            self.current["name"] = "替换素材"
        self.current["asset"] = self.store(im)
        if gif is not None:
            self.current["gif"] = gif
            self.auto_fps(gif)
        else:
            self.current["gif"] = []
        self.prune()
        self.select(self.layers.currentRow())
        self.history.record()
        self._rebuild_use_list()
        if self.use_mode and gif:
            self.status.setText(f"动画已载入 · {effective_seconds(self.playback_doc()):g} 秒 · 素材原速播放。")
        elif self.use_mode:
            self.status.setText("素材已替换，可直接拖动位置、滚轮缩放、Shift + 滚轮旋转。")

    def use_cutout(self):
        try:
            im = self.cutout()
            if im is None:
                return self.warn("请先在作图坊完成抠图，再返回这里。")
            self.assign(im)
        except Exception as e:
            self.warn(e)

    def crop_layer(self):
        """裁剪当前图片 / GIF 图层（重做按钮位置改成的功能）。"""
        l = self.current
        if not l or l["text"] or l["particles"] or l["locked"]:
            return self.warn("请选择未锁定的图片或 GIF 图层后再裁剪。")
        key = l["asset"]
        im = self.assets.get(key)
        if im is None:
            return self.warn("当前图层还没有图片素材。")
        gif = list(l.get("gif") or [])
        frame_w = im.width // len(gif) if gif else im.width
        # 记住原始素材：首次裁剪前保存，方便「恢复原图」回到最初状态
        original = self._crop_originals.get(key)
        if original is None:
            original = (key, im.copy(), list(gif))
            self._crop_originals[key] = original
        dlg = CropDialog(self, im, frame_w, gif)
        try:
            if not dlg.exec():
                return
            result = dlg.apply()
            if result is None:
                # 恢复原图：回到裁剪前素材（如果已裁剪过）
                orig_key, orig_im, orig_gif = original
                self.assets[orig_key] = orig_im
                l["asset"] = orig_key
                l["gif"] = list(orig_gif)
                self._crop_originals.pop(key, None)
                self.prune()
                self.select(self.layers.currentRow())
                self.history.record()
                self.status.setText("已恢复原图")
                return
            if dlg.is_gif:
                new_key = self.store(result)
                l["asset"] = new_key
                l["gif"] = list(gif)
                # 裁剪后的尺寸同步到图层显示尺寸（保持原比例缩放不变）
                x0, y0, x1, y1 = dlg.selection
                new_fw = max(1, x1 - x0)
                if frame_w:
                    ratio = new_fw / frame_w
                    l["w"] = max(1, round(l["w"] * ratio))
                    l["h"] = max(1, round(l["h"] * ratio))
                self._crop_originals[new_key] = original
            else:
                new_key = self.store(result)
                l["asset"] = new_key
                l["gif"] = []
                if im.width and im.height:
                    l["w"] = max(1, round(l["w"] * result.width / im.width))
                    l["h"] = max(1, round(l["h"] * result.height / im.height))
                self._crop_originals[new_key] = original
            self.prune()
            self.select(self.layers.currentRow())
            self.history.record()
            self.status.setText("裁剪已应用")
        finally:
            dlg.deleteLater()

    def set_bg(self, path):
        if not path:
            return self.warn("请选择背景文件")
        if self.job:
            return
        try:
            video = is_dynamic_file(path)
            im = extract_frame(path).convert("RGBA") if video else read_picture(path)
            self.video = path if video else ""
            self.wall = im
            self.proxy = []
            h = bg_box(im.size)[2]
            if self.doc["kind"] in (ART, FEATURE) and h >= 64:
                self.fields["height"].setValue(min(h, 2000))
            self.sync_bg()
            self.proxy_start()
        except Exception as e:
            self.warn(e)

    def sync_bg(self):
        self.bg = (
            background(self.wall, (self.doc["w"], self.doc["h"])) if self.wall else None
        )
        self.canvas.update()

    def clear_bg(self):
        if not self.job:
            self.video = ""
            self.wall = None
            self.proxy = []
            self.sync_bg()

    def proxy_start(self):
        if self.video and not self.job:
            self.start(None)

    def list_presets(self):
        """按「预设类型」下拉筛选 data/template/Neko_tpl 里可用的 .neko 模板。"""
        self.preset_box.clear()
        self.preset_box.setPlaceholderText("我的模板")
        index = self.preset_kind.currentIndex()
        kind = self.kinds()[index] if index >= 0 else GUIDE
        try:
            folder = self.library
            files = []
            for directory in dict.fromkeys((folder, Path(template_store_dir()), self.legacy_library)):
                files.extend(sorted(directory.glob("*.neko")))
        except Exception:
            files = []
        for p in files:
            try:
                d, _ = load_bundle(p)
            except Exception:
                continue
            if d.get("kind") == kind:
                self.preset_box.addItem(p.stem, str(p))
        self.preset_box.setCurrentIndex(-1)

    def open_preset(self):
        data = self.preset_box.currentData()
        if data:
            self.load(data)
        else:
            self.status.setText("请先选择要打开的模板。")

    def export_set(self):
        """多选本地模板打成一个套装 .neko-set，便于整套备份/分享。"""
        try:
            paths, _ = QFileDialog.getOpenFileNames(
                self, "选择要打包的模板", str(self.library), PACK)
            if not paths:
                return
            out = QFileDialog.getSaveFileName(
                self, "保存套装模板",
                str(Path(template_export_dir()) / "套装.neko-set"), SET_PACK)[0]
            if not out:
                return
            out = Path(out).with_suffix(".neko-set")
            entries = []
            for p in paths:
                try:
                    d, _ = load_bundle(p)
                except Exception:
                    continue
                entries.append({
                    "file": p, "kind": d.get("kind", ""),
                    "name": d.get("name", Path(p).stem),
                })
            if not entries:
                self.status.setText("所选模板无法打包。")
                return
            save_set(out, entries)
            self.status.setText(f"已打包 {len(entries)} 个模板 · {out}")
        except Exception as e:
            self.warn(e)

    def import_set(self):
        """导入套装：解包后把各模板放回本地模板库并刷新下拉。"""
        try:
            path = QFileDialog.getOpenFileName(self, "导入套装模板", "", SET_PACK)[0]
            if not path:
                return
            manifest, folder = read_set(path)
            try:
                store = Path(template_store_dir())
                store.mkdir(parents=True, exist_ok=True)
                imported = 0
                for it in manifest.get("items", []):
                    src = Path(folder) / it["file"]
                    if src.is_file():
                        shutil.copyfile(src, store / src.name)
                        imported += 1
                self.list_presets()
                self.status.setText(f"已导入 {imported} 个模板到我的模板。")
            finally:
                shutil.rmtree(folder, ignore_errors=True)
        except Exception as e:
            self.warn(e)

    def list_local(self):
        # 兼容旧调用：本质是刷新模板库下拉
        self.list_presets()

    def draft_path(self):
        return template_draft_path(self.draft_key)

    def has_draft(self):
        return os.path.isfile(self.draft_path())

    def _autosave_draft(self):
        """周期自动落草稿：仅在有未保存改动且空闲、无后台任务时执行。"""
        if self.dirty and not self.busy and not self.job:
            self.save_draft()

    def save_draft(self):
        """把当前未保存的文档静默落盘为本地草稿；空文档或失败不打扰用户。"""
        if self.job or self.busy:
            return
        try:
            if not any(l.get("visible") for l in self.doc["layers"]):
                return
            cover = self.scene.frame(0.25)
            save_bundle(self.draft_path(), self.doc, self.assets, cover)
        except Exception:
            pass

    def clear_draft(self):
        try:
            p = self.draft_path()
            if os.path.isfile(p):
                os.remove(p)
        except OSError:
            pass

    def restore_draft(self):
        """恢复上次草稿；成功返回 True，无草稿或读取失败返回 False。"""
        if not self.has_draft():
            return False
        try:
            d, assets = load_bundle(self.draft_path())
            self.reset(d, assets)
            self.set_use_mode(True)
            return True
        except Exception:
            return False

    def save(self, external=False):
        try:
            if external:
                path = QFileDialog.getSaveFileName(
                    self,
                    "导出模板（包含所有图层原始素材）",
                    str(Path(template_export_dir()) / "新模板.neko"),
                    PACK,
                )[0]
            else:
                self.library.mkdir(parents=True, exist_ok=True)
                path = QFileDialog.getSaveFileName(
                    self, "保存到我的模板", str(self.library / "新模板.neko"), PACK
                )[0]
            if not path:
                return
            path = Path(path).with_suffix(".neko")
            path.parent.mkdir(parents=True, exist_ok=True)
            cover = self.scene.frame(0.25)
            if self.doc["kind"] == ART:
                cover.paste("#152131", (506, 0, RIGHT, cover.height))
            cover.thumbnail((360, 400))
            save_bundle(path, self.doc, self.assets, cover)
            if external:
                # 导出后静默在客户端根目录/data/template/Neko_tpl 保存一份
                try:
                    backup_dir = Path(template_store_dir())
                    backup_dir.mkdir(parents=True, exist_ok=True)
                    save_bundle(backup_dir / path.name, self.doc, self.assets, cover)
                except Exception:
                    pass  # 静默备份失败不影响主导出
            self.list_presets()
            self.history.mark_saved()
            self.clear_draft()
            custom_timing = any(f.get("fit_loop") is False for l in self.doc["layers"] for f in l["effects"])
            self.status.setText(("已保存 · 部分特效关闭了无缝循环，旧版客户端可能无法读取此模板 · " if custom_timing else "已保存 ") + str(path))
        except Exception as e:
            self.warn(e)

    def import_pack(self):
        path = QFileDialog.getOpenFileName(self, "导入模板", "", PACK)[0]
        if path:
            self.load(path)

    def open_local(self):
        # 兼容旧调用：打开模板库里当前选中的模板
        if self.preset_box.currentData():
            self.load(self.preset_box.currentData())
        else:
            self.status.setText("请先从模板库选择模板，或导入 .neko 文件。")

    def load(self, path):
        try:
            d, assets = load_bundle(path)
            if d["kind"] != self.fixed_kind:
                return self._load_other_kind(d, assets)
            if self.confirm():
                self.reset(d, assets)
                self.set_use_mode(True)
        except Exception as e:
            self.warn(e)

    def _load_other_kind(self, d, assets):
        """导入的模板属于别的展柜：弹窗询问是否放弃当前创作并进入该展柜。"""
        kind = d["kind"]
        if kind not in self.kinds():
            return self.warn("该模板类型暂不支持")
        if self.confirm():
            self.reset(d, assets)
            self.set_use_mode(True)

    def export(self):
        if self.job:
            return
        for l in self.doc["layers"]:
            if not l["visible"]:
                continue
            if not particle_layer(l) and not l["text"] and self.scene.source(l) is None:
                return self.warn("请为「" + l["name"] + "」选择图片或隐藏该图层")
        if not any(l["visible"] for l in self.doc["layers"]) and not self.wall:
            return self.warn("请添加可见图层")
        path = QFileDialog.getSaveFileName(
            self,
            "导出作品",
            str(Path(template_export_dir()) / "作品.gif"),
            "GIF (*.gif);;PNG 当前帧 (*.png)",
        )[0]
        if path:
            target = Path(path)
            if target.suffix.lower() not in (".png", ".gif"):
                target = target.with_suffix(".gif")
            if self.doc["kind"] == ART:
                # 导出不覆盖：主图+侧图整套共用同一个序号（作品_1_主图.gif / 作品_1_侧图.gif）
                parts = [n for n, *_ in slices(self.doc)]
                def art_targets(idx):
                    stem = target.stem if idx == 0 else f"{target.stem}_{idx}"
                    return [str(target.with_stem(stem + "_" + n)) for n in parts]
                idx, _ = unique_batch(art_targets)
                if idx:
                    target = target.with_stem(f"{target.stem}_{idx}")
            else:
                target = Path(unique_path(str(target)))
            self.start(target)

    def start(self, target):
        try:
            validate(self.doc)
        except ValueError as e:
            return self.warn(e)
        self.pause()
        self.snapshot = (self.doc["w"], self.doc["h"], effective_seconds(self.playback_doc()))
        doc = copy.deepcopy(self.playback_doc())
        # 导出帧率 = 最长 GIF 的等效帧率（没有 GIF 才用文档里手动设的 fps）
        if any(l.get("gif") for l in doc.get("layers", []) if l.get("visible")):
            doc["fps"] = effective_fps(doc)
        self.job = TemplateJob(
            doc,
            dict(self.assets),
            self.bg,
            self.video,
            target,
            int(self.colors.currentText()),
        )
        self.job.phase = self.seek.value() / 1000
        self.progress.setValue(0)
        self.progress.show()
        self.cancel.show()
        self.status.setText("正在导出作品…" if target else "正在生成动态背景预览…")
        self.job.progress.connect(self.progress.setValue)
        self.job.stage.connect(self.status.setText)
        self.job.result.connect(self.completed)
        self.job.error.connect(self.job_error)
        self.job.finished.connect(self.finished)
        self.job.start()

    def job_error(self, msg):
        self.status.setText("任务失败 · " + msg)

    def completed(self, result):
        if isinstance(result[0], str):
            self.status.setText(
                (self.job.summary + "  " if self.job and self.job.summary else "") + "已导出  "
                + "   ".join(
                    f"{p} ({Path(p).stat().st_size/1048576:.2f} MB)" for p in result
                )
            )
        elif self.snapshot == (self.doc["w"], self.doc["h"], effective_seconds(self.playback_doc())):
            self.proxy = result
            self.canvas.update()
            self.status.setText("动态背景已就绪，点击播放。导出使用原视频。")

    def finished(self):
        self.job.deleteLater()
        self.job = None
        self.progress.hide()
        self.cancel.hide()

    def stop(self):
        if self.job:
            self.job.requestInterruption()
            self.status.setText("已请求取消")
