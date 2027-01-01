"""特效面板：卡片网格（点一下给当前图层加特效）+ 已加特效列表（带参数滑杆）。

不负责：渲染（effects_render 负责）、写入图层（编辑器负责）。
调用方：ui.widgets.template_editor
"""

from math import log
from PySide6.QtCore import Qt, Signal
from PySide6.QtCore import QPointF
from PySide6.QtGui import QPolygonF
from PySide6.QtGui import QColor, QPainter, QPen, QIcon, QPixmap
from PySide6.QtCore import QSize
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSlider,
    QDoubleSpinBox,
    QCheckBox,
    QComboBox,
    QColorDialog,
    QFrame,
)

from wj5666619.media.image.effects import EFFECTS, GROUPS, effects_in_order
from wj5666619.media.image.animation import effect_seconds, effect_track
from wj5666619.ui.theme.apply import theme_color

_GROUP_NAMES = dict(GROUPS)


def action_icon(kind):
    pix = QPixmap(36,36)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.scale(2,2)
    pen = QPen(QColor(theme_color("danger", "#ff9da8") if kind == "remove" else theme_color("accent_light", "#a7dfff")))
    pen.setWidthF(1.7)
    pen.setCapStyle(Qt.RoundCap)
    painter.setPen(pen)
    lines = {
        "up": [(4,11,9,6),(9,6,14,11)],
        "down": [(4,7,9,12),(9,12,14,7)],
        "right": [(7,4,12,9),(12,9,7,14)],
        "remove": [(3,5,15,5),(7,3,11,3),(5,7,6,15),(13,7,12,15),(6,15,12,15),(9,8,9,12)],
    }
    for line in lines[kind]:
        painter.drawLine(*line)
    painter.end()
    return QIcon(pix)


def motion_icon(kind):
    """运动类特效的小线条图标，配色与 action_icon 保持一致。"""
    pix = QPixmap(36, 36)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.scale(2, 2)
    pen = QPen(QColor(theme_color("accent_light", "#a7dfff")))
    pen.setWidthF(1.7)
    pen.setCapStyle(Qt.RoundCap)
    painter.setPen(pen)
    if kind == "rotate":
        painter.drawArc(3, 3, 12, 12, 40 * 16, 300 * 16)
        painter.drawLine(13, 4, 13, 8)
        painter.drawLine(13, 4, 9, 5)
    elif kind == "sway":
        painter.drawLine(4, 13, 9, 6)
        painter.drawLine(9, 6, 14, 13)
    else:  # float
        painter.drawLine(9, 5, 9, 13)
        painter.drawPolygon(QPolygonF([QPointF(6, 7), QPointF(9, 4), QPointF(12, 7)]))
        painter.drawPolygon(QPolygonF([QPointF(6, 11), QPointF(9, 14), QPointF(12, 11)]))
    painter.end()
    return QIcon(pix)


class EffectCard(QPushButton):
    """一个特效卡片（名字 + 分组小字）。"""

    _MOTION_ICONS = ("rotate", "sway", "float")
    _DESC = {
        "rotate": "图层绕中心持续转动",
        "sway": "左右小幅摆动",
        "float": "上下轻微浮动",
    }

    def __init__(self, type_, parent=None):
        spec = EFFECTS[type_]
        super().__init__(spec["name"], parent)
        self.type_ = type_
        group = _GROUP_NAMES.get(spec["group"], spec["group"])
        tip = f"{spec['name']}（{group}）"
        if type_ in self._DESC:
            tip += " · " + self._DESC[type_]
        self.setToolTip(tip)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(22)
        self.setFlat(True)
        if type_ in self._MOTION_ICONS:
            self.setIcon(motion_icon(type_))
            self.setIconSize(QSize(16, 16))


def speed_controls(layout, slider):
    slider.setAccessibleName("速度，向右加快")
    slider.setToolTip("向右加快，也可以直接输入每次循环需要的秒数")
    layout.addWidget(QLabel("慢"))
    layout.addWidget(slider,1)
    layout.addWidget(QLabel("快"))


class ParamRow(QWidget):
    """一个参数的控件行：标签 + 滑杆（或下拉/颜色）。"""

    changed = Signal(str, object)  # (key, value)

    def __init__(self, key, label, spec, value, parent=None):
        super().__init__(parent)
        self.key = key
        self._kind = spec[0]
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        if key == "speed" and spec[0] == "float":
            # The bundle field is seconds per cycle. Present a logarithmic
            # speed scale so short periods are still easy to fine-tune.
            _, lo, hi, _default = spec
            lay.addWidget(QLabel(label))
            lay.addSpacing(8)
            self.slider = QSlider(Qt.Horizontal)
            self.slider.setRange(0,100)
            period = max(lo,min(hi,float(value)))
            self.slider.setValue(round(100*log(hi/period)/log(hi/lo)))
            speed_controls(lay,self.slider)
            self.spin = QDoubleSpinBox()
            self.spin.setDecimals(3)
            self.spin.setRange(lo, hi)
            self.spin.setSingleStep(.1)
            self.spin.setKeyboardTracking(False)
            self.spin.setValue(period)
            self.spin.setAccessibleName("每次循环秒数")
            self.spin.setSuffix(" 秒")
            lay.addWidget(self.spin)
            def sync(value):
                self.slider.blockSignals(True)
                self.slider.setValue(round(100*log(hi/value)/log(hi/lo)))
                self.slider.blockSignals(False)
                self.changed.emit(key, value)
            self.slider.valueChanged.connect(lambda n: self.spin.setValue(hi*(lo/hi)**(n/100)))
            self.spin.valueChanged.connect(sync)
            return
        lay.addWidget(QLabel(label), 1)
        if spec[0] == "float":
            _, lo, hi, _default = spec
            self.slider = QSlider(Qt.Horizontal)
            self.slider.setRange(int(lo * 100), int(hi * 100))
            self.slider.setValue(int(round(float(value) * 100)))
            self.slider.valueChanged.connect(self._on_slider)
            self.slider.setFixedWidth(90)
            self.spin = QDoubleSpinBox()
            self.spin.setRange(lo, hi)
            self.spin.setDecimals(1)
            self.spin.setSingleStep(0.1)
            self.spin.setValue(float(value))
            self.spin.setFixedWidth(56)
            self.spin.valueChanged.connect(self._on_spin)
            lay.addWidget(self.slider)
            lay.addWidget(self.spin)
        elif spec[0] == "options":
            _, values, _default = spec
            self.combo = QComboBox()
            self.combo.addItems([str(v) for v in values])
            idx = int(value) if isinstance(value, (int, float)) else 0
            if 0 <= idx < self.combo.count():
                self.combo.setCurrentIndex(idx)
            self.combo.currentIndexChanged.connect(lambda i: self.changed.emit(self.key, i))
            self.combo.setFixedWidth(110)
            lay.addWidget(self.combo)
        elif spec[0] == "color":
            self.color = str(value or "#ffffff")
            self.btn = QPushButton(self.color)
            self.btn.setFixedWidth(90)
            self.btn.clicked.connect(self._pick_color)
            self.btn.setStyleSheet(
                f"background:{self.color}; color:#111; border:1px solid #3a4a60; border-radius:6px;"
            )
            lay.addWidget(self.btn)

    def _on_slider(self, v):
        val = round(v / 100.0, 2)
        self.spin.blockSignals(True)
        self.spin.setValue(val)
        self.spin.blockSignals(False)
        self.changed.emit(self.key, val)

    def _on_spin(self, v):
        self.slider.blockSignals(True)
        self.slider.setValue(int(round(v * 100)))
        self.slider.blockSignals(False)
        self.changed.emit(self.key, round(float(v), 2))

    def _pick_color(self):
        c = QColorDialog.getColor(QColor(self.color), self, "选择颜色")
        if c.isValid():
            self.color = c.name()
            self.btn.setText(self.color)
            self.btn.setStyleSheet(
                f"background:{self.color}; color:#111; border:1px solid #3a4a60; border-radius:6px;"
            )
            self.changed.emit(self.key, self.color)


class EffectPanel(QWidget):
    duration_requested = Signal(float)
    """特效面板：上排卡片网格；下排已加特效列表（顺序生效，可上下移动/删除）。"""

    add_requested = Signal(str)        # 点击卡片
    changed = Signal()                 # 任何改动后让编辑器刷新画面

    def __init__(self, parent=None):
        super().__init__(parent)
        self.layer = None
        outer = QVBoxLayout(self)
        outer.setContentsMargins(7, 8, 7, 6)
        self.active = None
        self.icons = {k:action_icon(k) for k in ("up","down","right","remove")}
        outer.addWidget(QLabel("添加特效   ·   点击可叠加"))

        # ---- 卡片网格（按分组排列）----
        scroll = self.palette_scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setMinimumHeight(80)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        box = QWidget()
        self.grid = QGridLayout(box)
        self.grid.setContentsMargins(2, 2, 2, 2)
        self.grid.setHorizontalSpacing(6)
        self.grid.setVerticalSpacing(0)
        self.grid.setAlignment(Qt.AlignTop)
        self.cards = {}
        group_names = dict(GROUPS)
        row = 0
        # Keep group names beside their buttons. Only the parameter list
        # expands when more effects are added.
        for group, name in group_names.items():
            entries = [key for key,spec in effects_in_order() if spec["group"] == group]
            if not entries:
                continue
            label = self._group_label(name)
            self.grid.addWidget(label,row,0,Qt.AlignVCenter)
            for i, key in enumerate(entries):
                card = EffectCard(key)
                card.setMinimumWidth(0)
                card.clicked.connect(lambda _=False, t=key: self.add_requested.emit(t))
                self.cards[key] = card
                self.grid.addWidget(card, row + i // 3, 1 + i % 3)
            row += (len(entries) + 2) // 3
        for column in range(1, 4):
            self.grid.setColumnStretch(column, 1)
        scroll.setWidget(box)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setMaximumHeight(self.grid.sizeHint().height()+2)
        outer.addWidget(scroll, 1)

        # ---- 已加特效列表 ----
        self.added_label = QLabel("已加特效（从上到下依次生效）")
        outer.addWidget(self.added_label)
        self.details = QScrollArea()
        self.details.setWidgetResizable(True)
        content = QWidget()
        self.details.setWidget(content)
        self.list_box = QVBoxLayout(content)
        self.list_box.setAlignment(Qt.AlignTop)
        self.list_box.setContentsMargins(0, 0, 0, 0)
        self.list_box.setSpacing(7)
        self.details.setMinimumHeight(96)
        self.details.setMaximumHeight(150)
        outer.addWidget(self.details)
        self.details.setFrameShape(QFrame.NoFrame)
        self.empty_space = QWidget()
        outer.addWidget(self.empty_space)
        self.added_label.setStyleSheet("color:#96d8ff;font-weight:600;padding:4px 0;")

    def reveal(self, index):
        effects = (self.layer or {}).get("effects", [])
        if not 0 <= index < len(effects):
            return
        if self.active is not effects[index]:
            self.active = effects[index]
            self.rebuild()
        from PySide6.QtCore import QTimer
        def scroll():
            item = self.list_box.itemAt(index)
            if item:
                self.details.ensureWidgetVisible(item.widget(),0,6)
        QTimer.singleShot(0, self, scroll)

    def _group_label(self, name):
        lbl = QLabel(name)
        lbl.setStyleSheet("color:#8fd0ff; font-weight:600; margin-top:2px;")
        return lbl

    def set_layer(self, layer):
        if layer is not self.layer:
            effects = (layer or {}).get("effects", [])
            self.active = effects[0] if effects else None
        self.layer = layer
        self.rebuild()

    def rebuild(self):
        self.timing_hint = None
        # 清空已加列表
        while self.list_box.count():
            item = self.list_box.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()
                w.deleteLater()
        l = self.layer
        effects = (l or {}).get("effects") or []
        self.added_label.setText(f"已应用  {len(effects)} / 12    ·    从上到下生效")
        self.added_label.setVisible(bool(effects))
        self.details.setVisible(bool(effects))
        self.empty_space.setVisible(not effects)
        for i, e in enumerate(effects):
            self.list_box.addWidget(self._effect_row(i, e))

    def _effect_row(self, i, e):
        box = QFrame()
        expanded = self.active is e
        box.setObjectName("fx")
        line = "#4595c4" if expanded else "#30475e"
        box.setStyleSheet("QFrame#fx{background:#142537;border:1px solid "+line+";border-radius:9px;}"
                          "QPushButton{border:none;background:transparent;padding:0;color:#d7edff;text-align:left;}"
                          "QPushButton:hover{background:#264460;border-radius:5px;}")
        lay = QVBoxLayout(box)
        lay.setContentsMargins(8,5,8,5)
        head = QHBoxLayout()
        head.setSpacing(3)
        spec = EFFECTS.get(e.get("type"), {})
        title = QPushButton(f"  {i+1:02}    {spec.get('name',e.get('type'))}")
        title.setIcon(self.icons["down" if expanded else "right"])
        title.setCursor(Qt.PointingHandCursor)
        title.setFixedHeight(30)
        title.setToolTip("收起参数" if expanded else "展开参数")
        title.clicked.connect(lambda: self._toggle(i))
        head.addWidget(title,1)
        for kind,tip,fn,enabled in (
            ("up","上移，提前生效",lambda: self._move(i,-1),i>0),
            ("down","下移，延后生效",lambda: self._move(i,1),i+1<len(self.layer["effects"])),
            ("remove","移除特效",lambda: self._remove(i),True)):
            btn = QPushButton()
            btn.setFixedSize(28,28)
            btn.setStyleSheet("QPushButton{text-align:center;}")
            btn.setIcon(self.icons[kind])
            btn.setIconSize(QSize(18,18))
            btn.setToolTip(tip)
            btn.setAccessibleName(tip)
            btn.setEnabled(enabled)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(fn)
            head.addWidget(btn)
        lay.addLayout(head)
        if not expanded:
            return box
        for key, label, spec_p in spec.get("params", []):
            val = (e.get("params") or {}).get(key, spec.get("default", {}).get(key))
            if key == "speed":
                label = "每圈" if e["type"] == "rotate" else "周期"
            row = ParamRow(key, label, spec_p, val)
            row.changed.connect(lambda k, v, idx=i: self._param(idx, k, v))
            lay.addWidget(row)
            if key == "speed":
                controls = QHBoxLayout()
                self.fit = QCheckBox("无缝循环")
                self.fit.setChecked(e.get("fit_loop", True))
                self.fit.setToolTip("开启时按作品时长调整为整数次循环。关闭后按设定速度播放，首尾可能跳变。")
                def toggle(checked):
                    if checked:
                        e.pop("fit_loop", None)
                    else:
                        e["fit_loop"] = False
                    self.changed.emit()
                self.fit.toggled.connect(toggle)
                controls.addWidget(self.fit)
                controls.addStretch()
                self.match = QPushButton("总长设为一圈" if e["type"] == "rotate" else "总长设为一个周期")
                self.match.setStyleSheet("QPushButton{background:#224766;color:#a4e2ff;border-radius:5px;padding:4px 7px;} QPushButton:hover{background:#315e82;}")
                self.match.setToolTip("把整个作品的总时长设为这里填写的秒数")
                self.match.clicked.connect(lambda: self.duration_requested.emit(effect_seconds(e)))
                controls.addWidget(self.match)
                lay.addLayout(controls)
                self.timing_hint = QLabel()
                self.timing_hint.setWordWrap(True)
                lay.addWidget(self.timing_hint)
                self.update_timing(getattr(self, "total", 2.0))
        return box

    def update_timing(self, total):
        self.total = total
        if getattr(self, "timing_hint", None) is None or not self.active:
            return
        track = effect_track(self.active, total)
        unit = "圈" if self.active["type"] == "rotate" else "次"
        partial = abs(track.cycles - round(track.cycles)) > 1e-6
        text = f"实际 {track.period:.3f} 秒 / {unit}   ·   {track.cycles:.3g} {unit}"
        if partial:
            text += "，末尾未播完"
        elif abs(track.period - effect_seconds(self.active)) > .0005:
            text += "，已对齐"
        self.timing_hint.setText(text)
        self.timing_hint.setStyleSheet("color:" + ("#ffbe73" if partial else "#8fd0ff"))

    def _toggle(self, i):
        if self.active is self.layer["effects"][i]:
            self.active = None
            self.rebuild()
        else:
            self.reveal(i)

    def _move(self, i, delta):
        effects = self.layer.setdefault("effects", [])
        j = i + delta
        if not (0 <= j < len(effects)):
            return
        effects[i], effects[j] = effects[j], effects[i]
        self.rebuild()
        self.reveal(j)
        self.changed.emit()

    def _remove(self, i):
        effects = self.layer.setdefault("effects", [])
        if 0 <= i < len(effects):
            if effects.pop(i) is self.active:
                self.active = effects[min(i,len(effects)-1)] if effects else None
        self.rebuild()
        self.changed.emit()

    def _param(self, i, key, value):
        effects = self.layer.setdefault("effects", [])
        if 0 <= i < len(effects):
            effects[i].setdefault("params", {})[key] = value
        self.changed.emit()
