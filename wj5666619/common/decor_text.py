"""装饰分隔线与符号边框：本地 Unicode 纯文本生成，不联网、不依赖 Qt。

不负责：不复制到剪贴板、不画界面；那些由 UI 层处理。
调用方：作图坊「分隔线」工具（界面层）。

符号在不同客户端宽度不完全等宽，`length` 按字符数估算，仅供排版参考。
"""


LINE_STYLES = (
    ("dash", "细线", "─"),
    ("heavy", "粗线", "━"),
    ("double", "双线", "═"),
    ("dotted", "点线", "┈"),
    ("wave", "波浪", "∿"),
    ("star", "星线", "⋆"),
    ("heart", "心线", "♡"),
)

ORNAMENTS = (
    ("star", "✦"),
    ("sparkle", "✧"),
    ("flower", "❀"),
    ("heart", "♡"),
    ("diamond", "◇"),
    ("moon", "☾"),
    ("music", "♪"),
    ("none", ""),
)

WRAP_STYLES = (
    ("square", "【{t}】"),
    ("corner", "꧁༺ {t} ༻꧂"),
    ("diamond", "◈ {t} ◈"),
    ("bracket", "〖{t}〗"),
    ("round", "⟨ {t} ⟩"),
)


def line_options():
    """[(标识, 展示名, 字符), ...]。"""
    return list(LINE_STYLES)


def ornament_options():
    """[(标识, 符号), ...]。"""
    return list(ORNAMENTS)


def wrap_options():
    """[(标识, 模板), ...]。"""
    return list(WRAP_STYLES)


def divider(line_char, ornament="", length=24, gap=1):
    """生成一条水平分隔线：两侧线段 + 可选中心符号。

    line_char 为空时只返回中心符号；ornament 为空时返回纯线段。
    """
    if not line_char:
        return ornament or ""
    center = ((" " * gap) + ornament + (" " * gap)) if ornament else ""
    side = max(0, (int(length) - len(center)) // 2)
    return line_char * side + center + line_char * side


def wrap_text(text, style="square"):
    """用符号边框把文字包起来；未知样式退回方括号。"""
    fmt = dict(WRAP_STYLES).get(style, WRAP_STYLES[0][1])
    return fmt.format(t=text or "")
