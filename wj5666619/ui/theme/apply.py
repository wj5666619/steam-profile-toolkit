"""主题应用与 QSS 生成；CURRENT_THEME 的唯一持有者。

不负责：不定义配色数据。
调用方：全部界面"""

import json
import os
import re

from PySide6.QtWidgets import QWidget

from wj5666619.common.paths import settings_path
from wj5666619.ui.theme.palette import DEFAULT_THEME
from wj5666619.ui.theme.palette import THEMES
from wj5666619.ui.theme.palette import THEME_REMAP

CURRENT_THEME = DEFAULT_THEME




def current_theme():
    """当前主题键。

    必须通过函数取值，不能 `from ... import CURRENT_THEME`：那是导入那一刻的快照，
    apply_theme 改的是本模块的模块级变量，外部那份副本永远停在默认主题。
    v1.0 的「点完别的主题、再点一次设置又跳回经典 Steam」就是设置对话框拿着旧副本，
    在 showEvent 里重新 apply 了一遍默认主题造成的。
    """
    return CURRENT_THEME




def load_theme_pref():
    try:
        with open(settings_path(), "r", encoding="utf-8") as f:
            data = json.load(f)
        key = str(data.get("theme", DEFAULT_THEME))
        return key if key in THEMES else DEFAULT_THEME
    except Exception:
        return DEFAULT_THEME




def save_theme_pref(key):
    try:
        p = settings_path()
        os.makedirs(os.path.dirname(p), exist_ok=True)
        data = {}
        if os.path.exists(p):
            try:
                with open(p, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if not isinstance(data, dict):
                    data = {}
            except Exception:
                data = {}
        data["theme"] = key
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, p)
        return True
    except Exception:
        return False




def theme_color(key, fallback):
    return THEMES.get(CURRENT_THEME, THEMES[DEFAULT_THEME]).get(key, fallback)




def _rgb(hexcolor):
    """#rgb / #rrggbb → (r, g, b)；脏数据不抛异常，退化成中灰。"""
    h = str(hexcolor or "").lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    try:
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    except (ValueError, IndexError):
        return 128, 128, 128




def alpha(hexcolor, a):
    """把主题色变成带透明度的 rgba()。玻璃层全靠这个叠出来。"""
    r, g, b = _rgb(hexcolor)
    a = max(0.0, min(1.0, float(a)))
    return "rgba(%d,%d,%d,%d)" % (r, g, b, int(round(a * 255)))




def build_global_qss(t):
    """全局样式：圆角 + 半透明叠层做出的「毛边玻璃」。

    没有用真正的背景模糊 —— Qt 没有 backdrop blur，硬做得去拉 DWM 私有接口
    (SetWindowCompositionAttribute)，一旦系统合成器罢工就是全黑窗口。这里的
    玻璃感是靠三层叠出来的，稳定且跟任意主题兼容：

      ① 卡片填充 = text 色的 3%~7% 透明度纵向渐变。深色主题下是提亮、浅色
         主题下是压暗，同一套数值两种主题都成立，不用给每个主题写两遍；
      ② 边框只有 10% 左右透明度的 1px 细线，接近玻璃边缘的高光，不抢视线；
      ③ 圆角分两档：控件 10px、卡片 14px。圆角越大越像"浮在上面的板"。

    标题做成压在上边框的小药丸（QGroupBox::title 加底色和圆角），视觉上把
    边框"切开"，就是截图里那种分组标签。
    """
    c = {
        "window": t["window"],
        "disabled_gray": "#686e77" if t["window"] == "#f0f3f7" else "#a3a8af",
        "panel": t["panel"],
        "input": t["input"],
        "text": t["text"],
        "muted": t["muted"],
        "acc": t["accent"],
        "acc_light": t["accent_light"],
        "acc_2": t.get("accent_2", t["accent"]),
        # 三层透明度：faint 最淡（次要区域）、veil 常规、edge 描边
        "faint": alpha(t["text"], 0.035),
        "veil": alpha(t["text"], 0.055),
        "veil2": alpha(t["text"], 0.075),
        "edge": alpha(t["text"], 0.10),
        "edge2": alpha(t["text"], 0.18),
        "hover": alpha(t["text"], 0.10),
        "press": alpha(t["text"], 0.15),
        "sheen": alpha(t["text"], 0.16),
        "acc_soft": alpha(t["accent"], 0.18),
        "acc_mid": alpha(t["accent"], 0.45),
        "acc_edge": alpha(t["accent"], 0.55),
        "on_accent": t["on_accent"],
        "danger": t.get("danger", "#ff6b6b"),
        "input_soft": alpha(t["input"], 0.92),
        "scroll": alpha(t["text"], 0.13),
        "scroll_hover": alpha(t["text"], 0.22),
    }
    return """
QWidget { background: transparent; color: %(text)s; font-size: 13px; }
QMainWindow, QDialog {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 %(window)s, stop:1 %(panel)s);
}
QLabel { background: transparent; color: %(text)s; }
QLabel[danger="true"] { color: %(danger)s; }
QFrame { border: none; }

/* ---- 页面页头：主标题 + 次级说明 ---- */
QLabel#pageTitle { font-size: 17pt; font-weight: 700; color: %(text)s; }
QLabel#pageSubtitle { font-size: 12px; color: %(muted)s; }

/* ---- 卡片：平涂面板 + 细弱边 + 顶部高光，靠明度阶梯分层而非叠渐变 ---- */
QGroupBox {
    background: %(veil)s;
    border: 1px solid %(edge)s;
    border-top: 1px solid %(sheen)s;
    border-radius: 14px;
    margin-top: 16px;
    padding: 10px 12px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 14px;
    top: 3px;
    padding: 3px 11px;
    color: %(acc_light)s;
    background-color: %(panel)s;
    border: 1px solid %(edge)s;
    border-radius: 8px;
    font-size: 10pt;
    font-weight: 600;
}
/* 卡片里再套的卡片（自定义贴图 / 导出选项 这类）不当主角：
   标题退成普通小字，只留一层更淡的圆角底，别抢外层的药丸。 */
QGroupBox QGroupBox {
    background: %(faint)s;
    border: 1px solid %(edge)s;
    border-radius: 12px;
    margin-top: 12px;
    padding: 8px 8px 8px 8px;
}
QGroupBox QGroupBox::title {
    background: transparent;
    border: none;
    border-radius: 0px;
    color: %(muted)s;
    font-size: 9pt;
    left: 6px;
    top: 0px;
    padding: 0px;
}

/* ---- 作图坊 / 上传菜单：标题与入口卡片 ---- */
QLabel#menuHeading { font-size: 17pt; font-weight: 700; color: %(text)s; }
QLabel#menuSubtitle { font-size: 12px; color: %(muted)s; }
QWidget#choiceCard {
    background: %(veil)s;
    border: 1px solid %(edge)s;
    border-radius: 12px;
}
QWidget#choiceCard:hover { background: %(hover)s; border: 1px solid %(edge2)s; }
QPushButton#choiceCardBtn {
    background: transparent; color: %(text)s; border: none;
    text-align: left; padding: 11px 12px 3px; font-size: 11pt; font-weight: 600;
}
QPushButton#choiceCardBtn:hover { background: transparent; }
QLabel#choiceCardDesc { color: %(muted)s; font-size: 9pt; padding: 0 12px 10px; }

/* ---- 拖放区：图标 / 标题 / 说明三层 ---- */
QLabel#dropIcon { font-size: 18pt; color: %(muted)s; }
QLabel#dropTitle { font-size: 13px; font-weight: 600; color: %(text)s; }
QLabel#dropHint { font-size: 12px; color: %(muted)s; }

/* ---- 按钮：次要按钮纯色平涂，主操作保留强调渐变拉开层级 ---- */
QPushButton {
    background: %(veil)s;
    color: %(text)s;
    border: 1px solid %(edge)s;
    border-radius: 10px;
    padding: 7px 14px;
    font-weight: 500;
}
QPushButton:hover { background: %(hover)s; border: 1px solid %(edge2)s; }
QPushButton:pressed { background: %(press)s; }
QPushButton:focus { border: 1px solid %(acc_edge)s; }
QPushButton:checked {
    background: %(acc_soft)s;
    color: %(text)s;
    border: 1px solid %(acc_edge)s;
}
QPushButton:disabled { background: %(faint)s; color: %(muted)s; border: 1px solid %(edge)s; }

/* 主操作按钮：实心强调渐变，与玻璃描边的次要按钮拉开层级 */
QPushButton[role="primary"] {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                                stop:0 %(acc)s, stop:1 %(acc_2)s);
    color: %(on_accent)s;
    border: none;
    font-weight: 700;
    border-radius: 10px;
    padding: 8px 18px;
}
QPushButton[role="primary"]:hover { background: %(acc_mid)s; }
QPushButton[role="primary"]:pressed { background: %(acc_edge)s; }
QPushButton[role="primary"]:disabled {
    background: %(faint)s; color: %(muted)s; border: 1px solid %(edge)s;
}

/* 顶栏导航：胶囊；当前页用强调色淡底 */
QPushButton[role="tab"] {
    padding: 8px 14px; font-weight: 600; font-size: 13px;
    border-radius: 10px; color: %(muted)s;
}
QPushButton[role="tab"]:hover { color: %(text)s; background: %(hover)s; }
QPushButton[role="tab"]:checked {
    background: %(acc_soft)s;
    border: 1px solid %(acc_edge)s;
    color: %(acc_light)s;
}
/* 作图坊多标签：圆角胶囊，选中态与顶栏导航一致 */
QTabBar { background: transparent; }
QTabBar::tab {
    background: %(veil)s; color: %(muted)s; border: 1px solid %(edge)s;
    border-radius: 9px; padding: 6px 12px; margin-right: 4px;
}
QTabBar::tab:hover { color: %(text)s; background: %(hover)s; }
QTabBar::tab:selected {
    background: %(acc_soft)s; border: 1px solid %(acc_edge)s; color: %(acc_light)s;
}
QTabWidget::pane {
    border: 1px solid %(edge)s; border-radius: 12px; background: transparent; top: -1px;
}
/* 右上角头像：正圆 */
QPushButton[role="avatar"] { border-radius: 20px; padding: 1px; background: %(veil)s; }
QPushButton[role="avatar"]:hover { background: %(hover)s; border: 1px solid %(acc_edge)s; }
/* 导航分组竖线 */
QFrame[role="tabsep"] { background: %(edge)s; border: none; color: %(edge)s; max-width: 1px; }

/* ---- 输入控件 ---- */
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QAbstractSpinBox,
QTextEdit, QPlainTextEdit, QListWidget {
    background: %(input_soft)s;
    color: %(text)s;
    border: 1px solid %(edge)s;
    border-radius: 10px;
    padding: 6px 10px;
    min-height: 18px;
    selection-background-color: %(acc_mid)s;
    selection-color: %(text)s;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus,
QTextEdit:focus, QPlainTextEdit:focus {
    border: 1px solid %(acc_edge)s;
    background: %(input_soft)s;
}
QLineEdit:hover, QComboBox:hover, QSpinBox:hover, QDoubleSpinBox:hover,
QTextEdit:hover, QPlainTextEdit:hover { border: 1px solid %(edge2)s; }
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled,
QDoubleSpinBox:disabled, QTextEdit:disabled, QPlainTextEdit:disabled,
QListWidget:disabled { color: %(muted)s; }
QComboBox::drop-down { border: none; width: 18px; }
QComboBox QAbstractItemView {
    background: %(input_soft)s;
    border: 1px solid %(edge)s;
    border-radius: 8px;
    padding: 4px;
    selection-background-color: %(acc_soft)s;
    selection-color: %(text)s;
    outline: none;
}
/* 日志区至少留住一块可读的高度，别被上方卡片挤成一条缝 */
QTextEdit { min-height: 96px; }
QListWidget::item { padding: 4px 6px; border-radius: 8px; }
QListWidget::item:selected { background: %(acc_soft)s; color: %(text)s; }
QCheckBox { color: %(text)s; spacing: 8px; background: transparent; }
QCheckBox#gifExtreme { font-weight: bold; spacing: 9px; padding: 3px 0; }
QCheckBox[outlined="true"]::indicator {
    width: 17px; height: 17px; border-radius: 5px;
    border: 2px solid %(text)s; background: %(input)s;
}
QCheckBox[outlined="true"]::indicator:hover { border-color: %(acc)s; }
QCheckBox[outlined="true"]::indicator:checked { background: %(acc)s; border-color: %(acc)s; }
QRadioButton { color: %(text)s; spacing: 8px; background: transparent; }
QRadioButton::indicator {
    width: 15px; height: 15px; border-radius: 8px;
    border: 2px solid %(text)s; background: %(input)s;
}
QRadioButton::indicator:hover { border-color: %(acc)s; }
QRadioButton::indicator:checked { background: %(acc)s; border-color: %(acc)s; }
QLabel#gifColorsLabel:disabled { color: %(disabled_gray)s; }
QSpinBox#gifColors:disabled {
    color: %(disabled_gray)s; background: rgba(128,128,128,0.22);
    border: 1px solid rgba(128,128,128,0.42);
}

QSlider::groove:horizontal { height: 5px; border-radius: 3px; background: %(veil)s; }
QSlider::sub-page:horizontal { height: 5px; border-radius: 3px; background: %(acc_mid)s; }
QSlider::handle:horizontal {
    width: 15px; height: 15px; margin: -6px 0;
    border-radius: 7px; background: %(acc)s; border: 1px solid %(acc_light)s;
}
QSlider::handle:horizontal:hover { background: %(acc_light)s; }
QSlider::groove:vertical { width: 5px; border-radius: 3px; background: %(veil)s; }
QSlider::handle:vertical {
    width: 15px; height: 15px; margin: 0 -6px;
    border-radius: 7px; background: %(acc)s; border: 1px solid %(acc_light)s;
}

QProgressBar {
    background: %(veil)s;
    border: 1px solid %(edge)s;
    border-radius: 8px;
    min-height: 16px;
    max-height: 16px;
    text-align: center;
    color: %(muted)s;
    font-size: 8pt;
}
QProgressBar::chunk { background: %(acc_mid)s; border-radius: 7px; }

/* ---- 设置窗口左侧导航：一块独立的圆角玻璃板 ---- */
QFrame#navPanel {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 %(veil)s, stop:1 %(faint)s);
    border: 1px solid %(edge)s;
    border-radius: 14px;
}
QListWidget#navList { background: transparent; border: none; padding: 4px; }
QListWidget#navList::item { padding: 8px 10px; border-radius: 9px; color: %(muted)s; }
QListWidget#navList::item:hover { color: %(text)s; background: %(veil2)s; }
QListWidget#navList::item:selected { background: %(acc_soft)s; color: %(acc_light)s; }

QScrollArea { background: transparent; border: none; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: %(scroll)s; border-radius: 5px; min-height: 24px; }
QScrollBar::handle:vertical:hover { background: %(scroll_hover)s; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }
QScrollBar::handle:horizontal { background: %(scroll)s; border-radius: 5px; min-width: 24px; }
QScrollBar::handle:horizontal:hover { background: %(scroll_hover)s; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0px; width: 0px; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }

QMenu {
    background: %(input_soft)s;
    color: %(text)s;
    border: 1px solid %(edge)s;
    border-radius: 10px;
    padding: 6px;
}
QMenu::item { padding: 6px 18px; border-radius: 7px; }
QMenu::item:selected { background: %(acc_soft)s; color: %(text)s; }
QMenu::separator { height: 1px; background: %(edge)s; margin: 5px 8px; }
QToolTip {
    background: %(input_soft)s;
    color: %(text)s;
    border: 1px solid %(edge)s;
    border-radius: 8px;
    padding: 5px 9px;
}
""" % c




# 局部样式里的圆角一律按这张表放大：页面代码写的是 3~5px 的直角风，
# 逐个文件去改既容易漏，也会把「哪天想再调一次」变成 25 处搜索。
RADIUS_REMAP = {"2": "8", "3": "10", "4": "10", "5": "12", "6": "12"}


def _reshape_style(style):
    """把局部样式里的 border-radius 统一放大到新设计体系。"""
    def _fix(m):
        old = m.group(1)
        return "border-radius:%spx" % RADIUS_REMAP.get(old, old)
    return re.sub(r"border-radius:\s*(\d+)px", _fix, style, flags=re.I)




def _recolor_style(style, t):
    out = style
    for old, key in THEME_REMAP.items():
        new = t.get(key)
        if not new:
            continue
        if old == "#fff":
            # 只匹配独立的 #fff，别把 #ffffff 里的前缀换掉
            out = re.sub(r"#fff(?![\da-fA-F])", new, out, flags=re.I)
        else:
            out = re.sub(re.escape(old), new, out, flags=re.I)
    return _reshape_style(out)




def restyle_widget(w, t):
    """把某个控件自己的局部样式按当前主题重写一遍（颜色 + 圆角）。"""
    if getattr(w, "_theme_swatch", False):
        return
    orig = getattr(w, "_orig_stylesheet", None)
    if not orig:
        return
    new = _recolor_style(orig, t)
    if new != w.styleSheet():
        try:
            w.setStyleSheet(new)
        except Exception:
            pass




def _all_widgets(app):
    widgets = []
    seen = set()
    for top in app.topLevelWidgets():
        for w in [top] + list(top.findChildren(QWidget)):
            if id(w) not in seen:
                seen.add(id(w))
                widgets.append(w)
    return widgets




def apply_theme(app, key):
    """切换全局配色。

    每次都从 _orig_stylesheet 重新推导，而不是在已经改过的字符串上再改一遍：
    反复切换不会让颜色越改越偏，这一点和 v1.0 的行为保持一致。
    """
    global CURRENT_THEME
    t = THEMES.get(key, THEMES[DEFAULT_THEME])
    CURRENT_THEME = key if key in THEMES else DEFAULT_THEME

    widgets = _all_widgets(app)
    for w in widgets:
        try:
            if not hasattr(w, "_orig_stylesheet"):
                w._orig_stylesheet = w.styleSheet()
        except Exception:
            pass

    app.setStyleSheet(build_global_qss(t))
    for w in widgets:
        restyle_widget(w, t)
