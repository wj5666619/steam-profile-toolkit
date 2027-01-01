"""Focused template-application view, shared by both editions."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget, QLabel, QPushButton, QVBoxLayout, QScrollArea, QHBoxLayout, QGridLayout, QSpinBox, QComboBox)
from .checkbox import OutlinedCheckBox
from wj5666619.media.image.artwork import settings
from wj5666619.media.image.template import ART, FEATURE, effective_seconds, timing_layer


def custom_base(item):
    return bool(item and item["asset"].startswith("assets/custom"))


def fixed_base(item):
    return item["asset"].startswith("assets/base") or (item["name"] == "展柜底图" and bool(item["asset"]))


def adjustable(item, assets):
    return bool(item and item["slot"] and item["visible"]
                and (item["asset"] or item["text"])
                and not fixed_base(item) and not settings(assets.get(item["asset"])))


class TemplateUsePanel(QScrollArea):
    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        self.adjusters = []
        self.setMinimumWidth(250)
        self.setMaximumWidth(360)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setStyleSheet("QScrollArea {background:#142131;border:1px solid #30445c;border-radius:10px;}")
        self.hide()

    def sync_adjusters(self):
        for item, panel, fields, button in self.adjusters:
            active = item is self.editor.current
            panel.setVisible(active)
            button.setText("微调中" if active else "微调")
            if active:
                for key, field in fields.items():
                    field.blockSignals(True)
                    field.setValue(item[key])
                    field.blockSignals(False)

    def adjust(self, item, key, value):
        e = self.editor
        if e.use_mode and e.current is item and adjustable(item,e.assets):
            e.pause()
            e.fields[key].setValue(value)

    def add_adjuster(self, layout, item, button):
        panel = QWidget()
        grid = QGridLayout(panel)
        grid.setContentsMargins(0,0,0,0)
        fields = {}
        custom = custom_base(item)
        props = (("ox","水平",""),("oy","垂直",""),("zoom","缩放","%")) if custom else (
            ("x","水平",""),("y","垂直",""),("scale","缩放","%"),("angle","旋转","°"))
        for i,(key,title,suffix) in enumerate(props):
            source = self.editor.fields[key]
            field = QSpinBox()
            field.setRange(source.minimum(),source.maximum())
            field.setSuffix(suffix)
            field.setKeyboardTracking(False)
            field.setAccessibleName(title)
            field.valueChanged.connect(lambda v,k=key: self.adjust(item,k,v))
            fields[key] = field
            grid.addWidget(QLabel(title),i//2,2*(i%2))
            grid.addWidget(field,i//2,2*(i%2)+1)
        if custom:
            reset = QPushButton("重置铺满")
            reset.clicked.connect(lambda: self.editor._apply_base(
                self.editor.assets[item["asset"]],height=self.editor.doc["h"],target=item))
            grid.addWidget(reset,1,2,1,2)
        hint = QLabel("拖动取景 · 滚轮缩放 · 100% 刚好铺满" if custom else "拖动移动 · 滚轮缩放 · Shift + 滚轮旋转")
        hint.setStyleSheet("color:#9ac9eb")
        hint.setWordWrap(True)
        grid.addWidget(hint,2,0,1,4)
        layout.addWidget(panel)
        self.adjusters.append((item,panel,fields,button))
        button.clicked.connect(lambda: self.editor.focus_layer(item))

    def rebuild(self):
        self.adjusters = []
        e = self.editor
        previous_scroll = self.verticalScrollBar().value()
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(16,18,16,16)
        layout.setSpacing(10)

        def label(text, style="color:#b1c7da"):
            w = QLabel(text)
            w.setTextFormat(Qt.PlainText)
            w.setWordWrap(True)
            w.setStyleSheet(style)
            layout.addWidget(w)
            return w

        def heading(text):
            layout.addSpacing(8)
            label(text,"color:#8cd8ff;font-size:11pt;font-weight:600")

        e.use_hint = label("使用模板", "color:#79ccff;font-weight:600")
        label(e.doc["name"], "font-size:16pt;font-weight:bold;color:#edf6ff")
        label(f"{e.doc['kind']}   ·   {e.doc['w']} × {e.doc['h']} px")
        if e.doc["kind"] in (ART, FEATURE):
            base = QPushButton("载入底图")
            base.setMinimumHeight(40)
            base.setStyleSheet("QPushButton{background:#236e94;color:white;border-radius:8px;font-weight:bold;} QPushButton:hover{background:#3589af;}")
            base.clicked.connect(e._choose_base)
            layout.addWidget(base)
            label("Steam 背景自动定位，自定义背景可自由取景。")
            for item in e.doc["layers"]:
                if custom_base(item) and item["slot"]:
                    row = QHBoxLayout()
                    crop = QPushButton("重新取景")
                    crop.clicked.connect(lambda checked=False,l=item: e._use_pick_image(l))
                    row.addWidget(crop,1)
                    tune = QPushButton("微调")
                    row.addWidget(tune)
                    layout.addLayout(row)
                    self.add_adjuster(layout,item,tune)
                elif fixed_base(item):
                    label("Steam 底图已定位")
        slots = [l for l in e.doc["layers"] if l["slot"] and not fixed_base(l) and not custom_base(l)]
        if slots:
            heading("素材" if e.doc["kind"] in (ART, FEATURE) else "01   换成你的素材")
            for item in slots:
                name = item["slot_name"] or item["name"]
                text = item["slot_type"] == "text" or bool(item["text"])
                filled = bool(item["asset"] or item["text"])
                label(name + ("    ·    已有素材" if filled else "    ·    待添加"))
                action = "修改文字" if text else "更换素材" if filled else "选择素材"
                btn = QPushButton(action)
                btn.setMinimumHeight(38)
                btn.setStyleSheet("QPushButton{background:#246e9f;color:white;font-weight:600;border-radius:7px;} QPushButton:hover{background:#3089c2;}")
                handler = e._use_edit_text if text else e._use_pick_image
                btn.clicked.connect(lambda checked=False,l=item,f=handler: f(l))
                if adjustable(item,e.assets):
                    row = QHBoxLayout()
                    row.addWidget(btn,1)
                    tune = QPushButton("微调")
                    tune.setMinimumHeight(38)
                    row.addWidget(tune)
                    layout.addLayout(row)
                    self.add_adjuster(layout,item,tune)
                else:
                    layout.addWidget(btn)
                    if fixed_base(item):
                        label("底图位置已固定，跟随画布尺寸。")
            if any(not x["text"] and x["slot_type"] == "image" for x in slots):
                label("可拖入图片、GIF 或视频（MP4 / WebM，最长 20 秒，静音）。")
        elif not any(custom_base(l) or fixed_base(l) for l in e.doc["layers"]):
            label("此模板没有可替换素材。点击「编辑模板」可自行添加图层。")
        clock = timing_layer(e.doc)
        if clock or any(l["effects"] for l in e.doc["layers"]):
            heading("动画与循环")
            self.loop_label = label("", "color:#d1eafa;font-weight:600")
            if clock and clock["slot"] and len(clock["gif"])>1:
                choice = QComboBox()
                choice.setAccessibleName("立绘循环方式")
                choice.addItem("原始循环 · 保持原速","")
                delays = clock["gif"]
                if len(delays)>2 and sum(delays)+sum(delays[1:-1]) <= 20000:
                    choice.addItem("往返循环 · 原速倒放返回","reverse")
                if sum(delays)+200 <= 20000:
                    choice.addItem("柔和循环 · 追加 0.2 秒过渡","blend")
                choice.setCurrentIndex(max(0,choice.findData(e.loop_modes.get(clock["asset"],""))))
                choice.currentIndexChanged.connect(lambda _: self.choose_loop(clock,choice.currentData()))
                layout.addWidget(choice)
                label("仅作用于本次预览和作品导出。柔和过渡可能出现重影。")
            clips = [sum(l["gif"]) for l in e.doc["layers"] if l["visible"] and l["gif"]]
            if len(clips)>1:
                label("按最长可替换动画计时。其他动图保持原速，交界处可能跳帧。")
            if any(f["type"]=="fadein" for l in e.doc["layers"] for f in l["effects"]):
                label("淡入特效会在结尾短暂淡出。")
            self.update_clock()
        else:
            self.loop_label = None
        artwork = [l for l in e.doc["layers"] if settings(e.assets.get(l["asset"]))]
        if artwork:
            heading("02   选择装饰" if slots and e.doc["kind"] not in (ART, FEATURE) else "选择装饰")
            for item in artwork:
                check = OutlinedCheckBox(item["name"])
                check.setChecked(item["visible"])
                check.toggled.connect(lambda value,l=item: self.toggle(l,value))
                layout.addWidget(check)
            label("可单独关闭图案或动效。点击画布下方的「播放」预览。")
        layout.addStretch()
        label("满意后点击右上角「导出作品」，可保存 GIF 或当前帧 PNG。")
        undo = QPushButton("撤销上一步")
        undo.clicked.connect(lambda: e.history.step(-1))
        layout.addWidget(undo)
        old = self.takeWidget()
        if old:
            old.deleteLater()
        self.setWidget(body)
        self.sync_adjusters()
        self.verticalScrollBar().setValue(previous_scroll)

    def choose_loop(self, layer, mode):
        e = self.editor
        e.pause()
        e.loop_modes[layer["asset"]] = mode
        e.seek.setValue(0)
        e.invalidate(False)

    def update_clock(self):
        if getattr(self,"loop_label",None) is not None:
            d = self.editor.playback_doc()
            self.loop_label.setText(f"作品 {effective_seconds(d):g} 秒   ·   动态素材原速播放")

    def toggle(self, item, value):
        item["visible"] = value
        self.editor.invalidate()

