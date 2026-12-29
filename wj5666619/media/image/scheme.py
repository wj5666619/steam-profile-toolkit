"""配色生成器：由基色按色环规则生成互补 / 邻近 / 三色 / 四色 / 单色配色。

纯本地算法（colorsys），不碰 Qt、不调 ffmpeg；调用方：作图坊配色生成工具 widget。
"""
import colorsys

MODES = (
    ("monochrome", "单色"),
    ("complement", "互补"),
    ("analogous", "邻近"),
    ("triadic", "三色"),
    ("tetradic", "四色"),
)

_MODE_KEYS = tuple(k for k, _ in MODES)


def _parse(base):
    """接受 #rrggbb 或 (r,g,b)，返回 0-255 RGB 元组。"""
    if isinstance(base, str):
        hexc = base.lstrip("#")
        return tuple(int(hexc[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(int(v) for v in base[:3])


def scheme_colors(base, mode="analogous"):
    """按模式生成配色，返回 [(r, g, b), …]（0-255）。

    mode: monochrome / complement / analogous / triadic / tetradic。
    """
    if mode not in _MODE_KEYS:
        raise ValueError(f"未知配色模式 {mode!r}")
    r, g, b = (v / 255.0 for v in _parse(base))
    h, s, v = colorsys.rgb_to_hsv(r, g, b)

    def wrap(hh, ss=s, vv=v):
        rr, gg, bb = colorsys.hsv_to_rgb(hh % 1.0, ss, vv)
        return tuple(round(x * 255) for x in (rr, gg, bb))

    if mode == "monochrome":
        return [wrap(h, vv=val) for val in (0.25, 0.5, 0.75, 1.0)]
    if mode == "complement":
        return [wrap(h), wrap(h + 0.5)]
    if mode == "analogous":
        return [wrap(h - 1 / 12), wrap(h), wrap(h + 1 / 12)]
    if mode == "triadic":
        return [wrap(h), wrap(h + 1 / 3), wrap(h - 1 / 3)]
    # tetradic
    return [wrap(h), wrap(h + 1 / 6), wrap(h + 0.5), wrap(h + 2 / 3)]
