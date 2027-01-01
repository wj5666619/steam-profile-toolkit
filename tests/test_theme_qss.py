"""主题样式单测：各主题 QSS 可生成、占位符全部替换、重映射目标键不缺。"""

import re
from pathlib import Path

from wj5666619.ui.theme import apply
from wj5666619.ui.theme.palette import THEMES, THEME_REMAP


# 自绘控件（paintEvent / QPainter）读取的语义键：除 danger 外每套主题都必须定义。
_PAINTER_KEYS = [
    "panel", "input", "button", "button_active", "button_hover", "on_accent",
    "muted", "accent", "accent_light", "border",
]


def test_each_theme_qss_has_no_reserved_placeholder():
    for key, t in THEMES.items():
        qss = apply.build_global_qss(t)
        assert "%(" not in qss, f"{key} 主题 QSS 残留未替换占位符"
        assert "QRadioButton" in qss
        assert "QTabBar::tab" in qss
        assert "QTabWidget::pane" in qss
        assert 'QPushButton[role="primary"]' in qss


def test_remap_target_keys_exist_in_every_theme():
    for key, t in THEMES.items():
        for target in THEME_REMAP.values():
            assert target in t, f"{key} 主题缺少语义键 {target}"


def test_recolor_style_maps_known_colors():
    sample = (
        "QPushButton{background:#246b99;color:#fff;} "
        "QFrame{background:#101a25;border:1px solid #3e89ae;}"
    )
    t = THEMES["steam"]
    recolored = apply._recolor_style(sample, t)
    # 手写蓝底 / 深底 / 青边都被换成主题语义色，原始碎片色不再出现
    assert "#246b99" not in recolored
    assert "#101a25" not in recolored
    assert "#3e89ae" not in recolored
    assert t["button_active"] in recolored
    assert t["panel"] in recolored
    assert t["accent"] in recolored


def test_painter_palette_keys_exist_in_every_theme():
    for theme, t in THEMES.items():
        for k in _PAINTER_KEYS:
            assert k in t, f"{theme} 主题缺少自绘语义键 {k}"


def test_painter_fallbacks_are_valid_colors():
    root = Path(__file__).resolve().parent.parent / "wj5666619"
    known_named = {"white", "black", "red", "gray", "grey"}
    pattern = re.compile(r'theme_color\(\s*"([^"]+)"\s*,\s*"([^"]+)"\)')
    for py in root.rglob("*.py"):
        for match in pattern.finditer(py.read_text(encoding="utf-8")):
            _key, fallback = match.group(1), match.group(2)
            assert fallback.startswith("#") or fallback in known_named, (
                f"{py.name} theme_color 兜底 {fallback} 不是合法颜色"
            )
