"""渲染几种界面风格变体，用来选型。

只做「离屏渲染 + 拼对比图」，不改任何产品代码：每套风格都是一份临时配色 +
一份改写过的全局 QSS，渲染完就丢。

用法: python render_variants.py <输出目录>
"""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.abspath("."))

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtGui import QFont
from PySide6.QtGui import QImage
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QApplication

import wj5666619.ui.theme.apply as A
from wj5666619.ui.theme import palette as P
from wj5666619.ui.theme.apply import alpha
from wj5666619.ui.theme.apply import _rgb as rgb

out_dir = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "variants")
os.makedirs(out_dir, exist_ok=True)


# ---------------------------------------------------------------- 工具 ----
def mix(c1, c2, k):
    """两色线性混合，用来算不透明底（药丸底必须实色，否则边框会透过来）。"""
    r1, g1, b1 = rgb(c1)
    r2, g2, b2 = rgb(c2)
    return "#%02x%02x%02x" % (
        int(r1 + (r2 - r1) * k), int(g1 + (g2 - g1) * k), int(b1 + (b2 - b1) * k))


# -------------------------------------------------------------- 变体定义 ----
# 每套 = 一份临时主题（配色）+ 一份风格参数（几何与质感）
VARIANTS = [
    {
        "key": "v-minimal", "label": "① 极简细线",
        "theme": {
            "name": "极简细线", "window": "#101318", "panel": "#101318",
            "input": "#0b0e12", "text": "#e6eaef", "muted": "#8a929e",
            "accent": "#cfd8e3", "accent_light": "#eef3f8", "border": "#2a3138",
            "button": "#14181e", "button_hover": "#1a1f26",
            "button_active": "#262d36", "on_accent": "#101318",
        },
        "style": {"card_fill": "none", "r_card": 6, "r_inner": 5,
                  "border": ("text", 0.13), "title": "rule",
                  "btn": "outline", "r_btn": 6, "nav": "underline", "r_input": 4},
    },
    {
        "key": "v-glass", "label": "② 厚玻璃漂浮",
        "theme": {
            "name": "厚玻璃", "window": "#0b1120", "panel": "#131b2e",
            "input": "#0a1120", "text": "#e8eefc", "muted": "#94a6c4",
            "accent": "#7dd3fc", "accent_light": "#c4ecff", "border": "#2b3a56",
            "button": "#16203a", "button_hover": "#1e2a48",
            "button_active": "#27405f", "on_accent": "#071018",
        },
        "style": {"card_fill": "gradient", "r_card": 20, "r_inner": 16,
                  "border": ("text", 0.17), "title": "pill",
                  "btn": "glass", "r_btn": 14, "nav": "pill", "r_input": 12},
    },
    {
        "key": "v-neon", "label": "③ 霓虹暗夜",
        "theme": {
            "name": "霓虹", "window": "#05060b", "panel": "#0a0d14",
            "input": "#04060a", "text": "#e6f7ff", "muted": "#7d94ad",
            "accent": "#22d3ee", "accent_light": "#9cf0ff", "border": "#14343c",
            "button": "#0a1219", "button_hover": "#0f1e28",
            "button_active": "#123540", "on_accent": "#04161a",
        },
        "style": {"card_fill": "accent_soft", "r_card": 10, "r_inner": 8,
                  "border": ("accent", 0.30), "title": "pill_neon",
                  "btn": "neon", "r_btn": 8, "nav": "neon", "r_input": 8},
    },
    {
        "key": "v-soft", "label": "④ 柔灰新拟态",
        "theme": {
            "name": "柔灰", "window": "#2a2f37", "panel": "#2a2f37",
            "input": "#252a31", "text": "#e2e7ed", "muted": "#98a1ad",
            "accent": "#8fb3ff", "accent_light": "#c2d6ff", "border": "#3a4049",
            "button": "#2f353e", "button_hover": "#363d47",
            "button_active": "#3d4551", "on_accent": "#16202f",
        },
        "style": {"card_fill": "solid", "r_card": 16, "r_inner": 12,
                  "border": ("emboss", 0.0), "title": "plain",
                  "btn": "emboss", "r_btn": 12, "nav": "emboss", "r_input": 10},
    },
    {
        "key": "v-paper", "label": "⑤ 米白纸感",
        "theme": {
            "name": "米白纸感", "window": "#f4f1ea", "panel": "#fffdf8",
            "input": "#ffffff", "text": "#2b2a26", "muted": "#6f6a60",
            "accent": "#8a6a3b", "accent_light": "#6b4f2a", "border": "#d9d3c6",
            "button": "#efeae0", "button_hover": "#e7e0d3",
            "button_active": "#ded5c4", "on_accent": "#fffdf8",
        },
        "style": {"card_fill": "solid", "r_card": 10, "r_inner": 8,
                  "border": ("text", 0.22), "title": "pill_ink",
                  "btn": "outline", "r_btn": 8, "nav": "pill", "r_input": 8},
    },
]


def build_qss(t, s):
    """按风格参数拼全局 QSS。段落结构与 theme/apply.py 保持一致，
    只替换卡片 / 标题 / 按钮 / 导航 / 输入这几处决定「风格」的地方。"""
    card_fill = {
        "none": "background: transparent;",
        "gradient": "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, "
                    "stop:0 %s, stop:0.55 %s, stop:1 %s);" % (
                        alpha(t["text"], 0.085), alpha(t["text"], 0.055), alpha(t["text"], 0.03)),
        "accent_soft": "background: qlineargradient(x1:0, y1:0, x2:0, y2:1, "
                       "stop:0 %s, stop:1 %s);" % (
                           alpha(t["accent"], 0.07), alpha(t["accent"], 0.02)),
        "solid": "background: %s;" % mix(t["panel"], t["text"], 0.085),
    }[s["card_fill"]]

    if s["border"][0] == "emboss":
        # 上左提亮、下右压暗 —— 单色边做不出「凸起」，只能分边写
        card_border = ("border-top: 1px solid %s; border-left: 1px solid %s; "
                       "border-right: 1px solid %s; border-bottom: 1px solid %s;" % (
                           alpha(t["text"], 0.24), alpha(t["text"], 0.20),
                           alpha("#000000", 0.45), alpha("#000000", 0.52)))
    else:
        card_border = "border: 1px solid %s;" % alpha(t[s["border"][0]], s["border"][1])

    title = {
        "rule": "background-color: %s; border: none; border-bottom: 1px solid %s;"
                " border-radius: 0px; color: %s;" % (
                    t["window"], alpha(t["text"], 0.22), t["muted"]),
        "pill": "background-color: %s; border: 1px solid %s; border-radius: 10px;"
                " color: %s;" % (t["panel"], alpha(t["text"], 0.13), t["accent_light"]),
        "pill_neon": "background-color: %s; border: 1px solid %s; border-radius: 8px;"
                     " color: %s;" % (mix(t["panel"], t["accent"], 0.14),
                                      alpha(t["accent"], 0.48), t["accent_light"]),
        "plain": "background-color: %s; border: none; border-radius: 0px;"
                 " color: %s;" % (t["window"], t["muted"]),
        "pill_ink": "background-color: %s; border: 1px solid %s; border-radius: 8px;"
                    " color: %s;" % (mix(t["panel"], t["text"], 0.07),
                                      alpha(t["text"], 0.25), t["text"]),
    }[s["title"]]

    btn = {
        "outline": "background: transparent; border: 1px solid %s; color: %s;" % (
            alpha(t["text"], 0.18), t["text"]),
        "glass": "background: %s; border: 1px solid %s; color: %s;" % (
            alpha(t["text"], 0.075), alpha(t["text"], 0.20), t["text"]),
        "neon": "background: %s; border: 1px solid %s; color: %s;" % (
            alpha(t["accent"], 0.07), alpha(t["accent"], 0.45), t["accent_light"]),
        "emboss": "background: %s; border-top: 1px solid %s; border-left: 1px solid %s;"
                  " border-right: 1px solid %s; border-bottom: 1px solid %s; color: %s;" % (
                      mix(t["panel"], t["text"], 0.06), alpha(t["text"], 0.18),
                      alpha(t["text"], 0.15), alpha("#000000", 0.30),
                      alpha("#000000", 0.38), t["text"]),
    }[s["btn"]]

    btn_hover = {
        "outline": "background: %s; border: 1px solid %s;" % (
            alpha(t["text"], 0.07), alpha(t["text"], 0.30)),
        "glass": "background: %s; border: 1px solid %s;" % (
            alpha(t["text"], 0.12), alpha(t["text"], 0.30)),
        "neon": "background: %s; border: 1px solid %s;" % (
            alpha(t["accent"], 0.16), alpha(t["accent"], 0.70)),
        "emboss": "background: %s;" % mix(t["panel"], t["text"], 0.09),
    }[s["btn"]]

    if s["nav"] == "underline":
        nav_rest = ("padding: 9px 12px; border: none; border-bottom: 2px solid transparent;"
                    " border-radius: 0px; color: %s; background: transparent;" % t["muted"])
        nav_on = ("border-bottom: 2px solid %s; color: %s; background: transparent;" % (
            t["accent"], t["text"]))
    elif s["nav"] == "neon":
        nav_rest = ("padding: 8px 14px; border: 1px solid %s; border-radius: 8px;"
                    " color: %s; background: transparent;" % (
                        alpha(t["accent"], 0.14), t["muted"]))
        nav_on = ("background: %s; border: 1px solid %s; color: %s;" % (
            alpha(t["accent"], 0.20), alpha(t["accent"], 0.80), t["accent_light"]))
    elif s["nav"] == "emboss":
        nav_rest = "padding: 8px 13px; border: none; border-radius: 11px; color: %s; background: transparent;" % t["muted"]
        nav_on = ("background: %s; border-top: 1px solid %s; border-left: 1px solid %s;"
                  " border-right: 1px solid %s; border-bottom: 1px solid %s; color: %s;" % (
                      mix(t["panel"], t["text"], 0.07), alpha("#000000", 0.30),
                      alpha("#000000", 0.26), alpha(t["text"], 0.14),
                      alpha(t["text"], 0.18), t["accent_light"]))
    else:   # pill
        nav_rest = "padding: 9px 14px; border: 1px solid transparent; border-radius: 12px; color: %s; background: transparent;" % t["muted"]
        nav_on = ("background: %s; border: 1px solid %s; color: %s;" % (
            alpha(t["accent"], 0.20), alpha(t["accent"], 0.55), t["accent_light"]))

    return """
QWidget { background: transparent; color: %(text)s; }
QMainWindow, QDialog { background: %(window)s; }
QLabel { background: transparent; color: %(text)s; }
QFrame { border: none; }

QGroupBox {
    %(card_fill)s
    %(card_border)s
    border-radius: %(r_card)dpx;
    margin-top: 18px;
    padding: 8px 10px 8px 10px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 14px;
    top: 2px;
    padding: 2px 11px;
    %(title)s
    font-size: 9pt;
}
QGroupBox QGroupBox {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 %(veil)s, stop:1 %(faint)s);
    border: 1px solid %(edge)s;
    border-radius: %(r_inner)dpx;
    margin-top: 12px;
    padding: 7px 7px 7px 7px;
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

QPushButton {
    %(btn)s
    border-radius: %(r_btn)dpx;
    padding: 6px 11px;
}
QPushButton:hover { %(btn_hover)s }
QPushButton:pressed { background: %(press)s; }
QPushButton:checked {
    background: %(acc_soft)s;
    color: %(text)s;
    border: 1px solid %(acc_edge)s;
}
QPushButton:disabled { background: %(faint)s; color: %(muted)s; border: 1px solid %(edge)s; }

QPushButton[role="tab"] { %(nav_rest)s }
QPushButton[role="tab"]:hover { color: %(text)s; }
QPushButton[role="tab"]:checked { %(nav_on)s }
QPushButton[role="avatar"] { border-radius: 20px; padding: 1px; background: %(veil)s; }
QPushButton[role="avatar"]:hover { background: %(hover)s; border: 1px solid %(acc_edge)s; }

QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QAbstractSpinBox,
QTextEdit, QPlainTextEdit, QListWidget {
    background: %(input_soft)s;
    color: %(text)s;
    border: 1px solid %(edge)s;
    border-radius: %(r_input)dpx;
    padding: 3px 8px;
    min-height: 18px;
    selection-background-color: %(acc_mid)s;
    selection-color: %(text)s;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus,
QTextEdit:focus, QPlainTextEdit:focus { border: 1px solid %(acc_edge)s; }
QLineEdit:disabled, QComboBox:disabled { color: %(muted)s; }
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
QTextEdit { min-height: 96px; }
QListWidget::item { padding: 4px 6px; border-radius: 8px; }
QListWidget::item:selected { background: %(acc_soft)s; color: %(text)s; }
QCheckBox { color: %(text)s; spacing: 8px; background: transparent; }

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

QFrame#navPanel {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                                stop:0 %(veil)s, stop:1 %(faint)s);
    border: 1px solid %(edge)s;
    border-radius: %(r_card)dpx;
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
""" % {
        "window": t["window"], "panel": t["panel"], "input": t["input"],
        "text": t["text"], "muted": t["muted"], "acc": t["accent"],
        "acc_light": t["accent_light"],
        "faint": alpha(t["text"], 0.035), "veil": alpha(t["text"], 0.055),
        "veil2": alpha(t["text"], 0.085), "edge": alpha(t["text"], 0.10),
        "hover": alpha(t["text"], 0.10), "press": alpha(t["text"], 0.15),
        "acc_soft": alpha(t["accent"], 0.18), "acc_mid": alpha(t["accent"], 0.45),
        "acc_edge": alpha(t["accent"], 0.55),
        "input_soft": alpha(t["input"], 0.92), "scroll": alpha(t["text"], 0.13),
        "scroll_hover": alpha(t["text"], 0.22),
        "card_fill": card_fill, "card_border": card_border, "title": title,
        "btn": btn, "btn_hover": btn_hover, "nav_rest": nav_rest, "nav_on": nav_on,
        "r_card": s["r_card"], "r_inner": s["r_inner"], "r_btn": s["r_btn"],
        "r_input": s["r_input"],
    }


def main():
    app = QApplication([])
    app.setStyle("Fusion")
    try:
        app.styleHints().setColorScheme(Qt.ColorScheme.Dark)
    except Exception:
        pass

    from wj5666619.app.shell import MainWindow
    from wj5666619.ui.dialogs.settings import SettingsDialog

    base_keys = list(P.THEMES.keys())

    for v in VARIANTS:
        key = v["key"]
        keep_all = dict(P.THEMES)
        # 临时主题只活在这次渲染里，不写回 palette.py
        P.THEMES[key] = dict(v["theme"])
        spec = v["style"]
        A.build_global_qss = lambda t, s=spec: build_qss(t, s)

        win = MainWindow()
        win.resize(1220, 830)
        win.show()
        A.apply_theme(app, key)
        for _ in range(8):
            app.processEvents()

        vdir = os.path.join(out_dir, key)
        os.makedirs(vdir, exist_ok=True)
        for idx, name in [(0, "1-crop"), (4, "5-upload")]:
            win.switch_mode(idx)
            for _ in range(6):
                app.processEvents()
            win.grab().save(os.path.join(vdir, name + ".png"))

        keep = {k: P.THEMES[k] for k in base_keys + [key] if k in P.THEMES}
        P.THEMES.clear()
        P.THEMES.update(keep)
        dlg = SettingsDialog(win)
        dlg.resize(840, 640)
        dlg.show()
        for _ in range(6):
            app.processEvents()
        dlg.grab().save(os.path.join(vdir, "6-settings.png"))
        dlg.close()
        dlg.deleteLater()
        P.THEMES.clear()
        P.THEMES.update(keep_all)

        win.close()
        win.deleteLater()
        for _ in range(4):
            app.processEvents()
        print("rendered", v["label"], "->", vdir)

    # 拼一张 4 宫格对比图（都用「背景切割」页，风格差异最直观）
    cells = []
    for v in VARIANTS:
        p = os.path.join(out_dir, v["key"], "1-crop.png")
        cells.append((v["label"], QImage(p)))
    w, h = cells[0][1].width(), cells[0][1].height()
    gap, header, cols = 14, 34, 2
    rows = (len(cells) + cols - 1) // cols
    board = QImage(w * cols + gap * (cols + 1), (h + header) * rows + gap * (rows + 1),
                   QImage.Format_ARGB32)
    board.fill(QColor("#171b22"))
    painter = QPainter(board)
    painter.setRenderHint(QPainter.Antialiasing, True)
    f = QFont("Microsoft YaHei")
    f.setPointSize(11)
    f.setBold(True)
    for i, (label, img) in enumerate(cells):
        col, row = i % cols, i // cols
        x = gap + col * (w + gap)
        y = gap + row * (h + header + gap)
        painter.setPen(QColor("#e6eaef"))
        painter.setFont(f)
        painter.drawText(x + 2, y + 22, label)
        painter.drawImage(x, y + header, img)
    painter.end()
    board.save(os.path.join(out_dir, "compare.png"))
    print("compare ->", os.path.join(out_dir, "compare.png"))


main()
