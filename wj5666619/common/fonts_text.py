"""昵称装饰字体：本地 Unicode 文本变换，不联网、不依赖 Qt。

不负责：不复制到剪贴板、不画界面；那些由 UI 层处理。
调用方：昵称字体页（界面层）。

只对拉丁字母与数字做装饰，中文、表情与其他字符原样保留；
某个风格块里没有对应字符时，同样回退原字符，保证不丢字。
"""


# 数学字母常块的码位（大写起点、小写起点、数字起点；None 表示该风格无数字块）
_BOLD = (0x1D5D4, 0x1D5EE, 0x1D7CE)
_ITALIC = (0x1D434, 0x1D44E, None)
_BOLD_ITALIC = (0x1D608, 0x1D622, None)
_SCRIPT = (0x1D49C, 0x1D4B6, None)
_DOUBLE = (0x1D538, 0x1D552, 0x1D7D8)
_MONO = (0x1D670, 0x1D68A, 0x1D7F6)
_CIRCLED = (0x24B6, 0x24D0, 0x24EA)
_FRAKTUR = (0x1D504, 0x1D51E, None)
_SANS = (0x1D5A0, 0x1D5BA, 0x1D7E0)


def _block(ch, spec):
    upper, lower, digit = spec
    o = ord(ch)
    if "A" <= ch <= "Z":
        return chr(upper + o - 65)
    if "a" <= ch <= "z":
        return chr(lower + o - 97)
    if "0" <= ch <= "9" and digit is not None:
        return chr(digit + o - 48)
    return ch


def _block_convert(spec):
    def _fn(text):
        return "".join(_block(ch, spec) for ch in text)
    return _fn


# 上标字母（部分字母无正式上标码位，用相近字符兜底；大写按小写处理）
_SUPERSCRIPT = {
    "a": "ᵃ", "b": "ᵇ", "c": "ᶜ", "d": "ᵈ", "e": "ᵉ", "f": "ᶠ",
    "g": "ᵍ", "h": "ʰ", "i": "ⁱ", "j": "ʲ", "k": "ᵏ", "l": "ˡ",
    "m": "ᵐ", "n": "ⁿ", "o": "ᵒ", "p": "ᵖ", "q": "q", "r": "ʳ",
    "s": "ˢ", "t": "ᵗ", "u": "ᵘ", "v": "ᵛ", "w": "ʷ", "x": "ˣ",
    "y": "ʸ", "z": "ᶻ",
}


def _superscript(text):
    out = []
    for ch in text:
        low = ch.lower()
        out.append(_SUPERSCRIPT.get(low, ch))
    return "".join(out)


# 倒转字母：先按字符映射，再把整串反过来，视觉上是上下颠倒的昵称。
_REVERSED = {
    "a": "ɐ", "b": "q", "c": "ɔ", "d": "p", "e": "ǝ", "f": "ɟ",
    "g": "ƃ", "h": "ɥ", "i": "ı", "j": "ɾ", "k": "ʞ", "l": "l",
    "m": "ɯ", "n": "u", "o": "o", "p": "d", "q": "b", "r": "ɹ",
    "s": "s", "t": "ʇ", "u": "n", "v": "ʌ", "w": "ʍ", "x": "x",
    "y": "ʎ", "z": "z", "0": "0", "1": "ı", "2": "z", "3": "ε",
    "4": "ɥ", "5": "ϛ", "6": "9", "7": "ㄥ", "8": "8", "9": "6",
}


def _reversed(text):
    mapped = [_REVERSED.get(ch.lower(), ch) for ch in text]
    return "".join(reversed(mapped))


def _underlined(text):
    # 逐字符叠加低位线下划组合符 U+0332
    return "".join(ch + "\u0332" for ch in text)


def _strike(text):
    # 逐字符叠加删除线组合符 U+0336
    return "".join(ch + "\u0336" for ch in text)


def _fullwidth(text):
    # 拉丁字母 / 数字转全角，其余原样
    out = []
    for ch in text:
        o = ord(ch)
        if "A" <= ch <= "Z":
            out.append(chr(0xFF21 + o - 65))
        elif "a" <= ch <= "z":
            out.append(chr(0xFF41 + o - 97))
        elif "0" <= ch <= "9":
            out.append(chr(0xFF10 + o - 48))
        else:
            out.append(ch)
    return "".join(out)


def _is_ascii_alnum(ch):
    return ch.isascii() and ch.isalnum()


def _spaced(text):
    # 仅在相邻 ASCII 字母/数字之间插空格，中文保持连续
    out = []
    for i, ch in enumerate(text):
        if i and _is_ascii_alnum(ch) and _is_ascii_alnum(text[i - 1]):
            out.append(" ")
        out.append(ch)
    return "".join(out)


def _frame_bracket(text):
    return f"【{text}】" if text else ""


def _frame_star(text):
    return f"✦ {text} ✦" if text else ""


# 空名：用兼容空白字符（U+3164）；空输入仍返回空串，保证不产生残留空格
_BLANK = "\u3164"


def _blank(text):
    return _BLANK if text else ""


# 对外暴露的风格表：(标识, 展示名, 变换函数)。顺序即界面展示顺序。
STYLES = [
    ("plain", "普通", lambda t: t),
    ("bold", "粗体", _block_convert(_BOLD)),
    ("italic", "斜体", _block_convert(_ITALIC)),
    ("bold_italic", "粗斜体", _block_convert(_BOLD_ITALIC)),
    ("script", "花体", _block_convert(_SCRIPT)),
    ("double", "黑板粗体", _block_convert(_DOUBLE)),
    ("mono", "等宽", _block_convert(_MONO)),
    ("circled", "圆圈", _block_convert(_CIRCLED)),
    ("superscript", "上标", _superscript),
    ("reversed", "倒转", _reversed),
    ("underlined", "下划线", _underlined),
    ("strike", "删除线", _strike),
    ("fraktur", "德文尖角", _block_convert(_FRAKTUR)),
    ("sans", "无衬线", _block_convert(_SANS)),
    ("fullwidth", "全角", _fullwidth),
    ("spaced", "加宽", _spaced),
    ("frame_bracket", "括号边框", _frame_bracket),
    ("frame_star", "星星边框", _frame_star),
    ("blank", "空名", _blank),
]


def display_units(text):
    """估算 Steam 昵称占用的 UTF-16 码元数（超出 BMP 的字符算 2 个）。"""
    return sum(2 if ord(c) > 0xFFFF else 1 for c in (text or ""))


def variants(text):
    """返回 [(标识, 展示名, 变换结果), ...]；空输入返回空串结果。"""
    text = text or ""
    return [(key, label, fn(text)) for key, label, fn in STYLES]
