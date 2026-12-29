"""模板创作特效库（5 组 22 个特效）与参数 schema。

设计（参考 bangen 的「可叠加 + 分组 + 每特效一份 config」）：
- 每个特效 = 一个生成器（根据 t 返回变换/绘制结果）+ 一份参数表；
- 图层的 `effects` 是一个有序列表，按顺序依次套用（先旋转再发光 ≠ 先发光再旋转）；
- 加新特效 = 在下面注册一条，不用改渲染器/编辑器。

数据格式（存在 template.json 的图层上）：
    "effects": [{"type": "rotate", "params": {"speed": 1.0, "direction": 0}}, ...]

不负责：把效果写入图层（编辑器负责）、渲染合成（scene 负责）。
调用方：media.image.scene、ui.widgets.effect_panel、media.image.template
"""



# ---- 参数类型 ----
# ("speed", "速度", "float", 0.1, 4.0, 1.0)  -> 浮点滑杆（最小/最大/默认）
# ("direction", "方向", (0, 1), 0)          -> 选项（0/1 两个数字选项的下拉）
# ("color", "颜色", "color", "#ffffff")      -> 颜色
# ("strength", "强度", "float", 0, 100, 40)  -> 浮点滑杆

GROUPS = (
    ("motion", "运动"),
    ("look", "外观"),
    ("time", "时间"),
    ("distort", "扭曲"),
    ("particles", "粒子"),
)

# 每个特效的默认参数（面板点卡片直接用它）
def _f(a, b, d):
    return ("float", a, b, d)


def _opt(values, d=0):
    return ("options", list(values), d)


def _color(d="#ffffff"):
    return ("color", d)


EFFECTS = {
    # ---------------- 运动 ----------------
    "rotate": {
        "timing": "cycle",
        "name": "旋转",
        "group": "motion",
        "params": [
            ("speed", "速度", _f(0.5, 20.0, 2.0)),
            ("direction", "方向", _opt(["顺时针", "逆时针"], 0)),
        ],
        "default": {"speed": 2.0, "direction": 0},
    },
    "sway": {
        "timing": "oscillate",
        "name": "摇摆",
        "group": "motion",
        "params": [
            ("amplitude", "角度（°）", _f(1, 60, 10.0)),
            ("speed", "速度", _f(0.5, 20.0, 2.0)),
        ],
        "default": {"amplitude": 10.0, "speed": 2.0},
    },
    "float": {
        "timing": "oscillate",
        "name": "浮动",
        "group": "motion",
        "params": [
            ("amplitude", "幅度（px）", _f(1, 100, 6.0)),
            ("speed", "速度", _f(0.5, 20.0, 2.0)),
        ],
        "default": {"amplitude": 6.0, "speed": 2.0},
    },
    "breath": {
        "timing": "oscillate",
        "name": "呼吸",
        "group": "motion",
        "params": [
            ("amplitude", "幅度（%）", _f(1, 50, 4.0)),
            ("speed", "速度", _f(0.5, 20.0, 2.0)),
        ],
        "default": {"amplitude": 4.0, "speed": 2.0},
    },
    "flip": {
        "timing": "oscillate",
        "name": "翻面",
        "group": "motion",
        "params": [
            ("speed", "速度", _f(0.5, 20.0, 2.0)),
        ],
        "default": {"speed": 2.0},
    },
    "move": {
        "timing": "oscillate",
        "name": "横移",
        "group": "motion",
        "params": [
            ("amplitude", "幅度（px）", _f(1, 400, 20.0)),
            ("speed", "速度", _f(0.5, 20.0, 2.0)),
            ("direction", "方向", _opt(["横向", "纵向"], 0)),
        ],
        "default": {"amplitude": 20.0, "speed": 2.0, "direction": 0},
    },
    "shake": {
        "timing": "oscillate",
        "name": "抖动",
        "group": "motion",
        "params": [
            ("strength", "强度（px）", _f(1, 30, 4.0)),
            ("speed", "速度", _f(0.2, 5.0, 0.5)),
        ],
        "default": {"strength": 4.0, "speed": 0.5},
    },
    # ---------------- 外观 ----------------
    "glow": {
        "timing": "static",
        "name": "发光",
        "group": "look",
        "params": [
            ("strength", "强度", _f(0, 100, 40.0)),
            ("radius", "半径（px）", _f(1, 40, 10.0)),
            ("color", "颜色", _color("#8fd0ff")),
        ],
        "default": {"strength": 40.0, "radius": 10.0, "color": "#8fd0ff"},
    },
    "outline": {
        "timing": "static",
        "name": "描边",
        "group": "look",
        "params": [
            ("width", "粗细（px）", _f(1, 20, 2.0)),
            ("color", "颜色", _color("#ffffff")),
            ("radius", "圆角", _f(0, 100, 0.0)),
        ],
        "default": {"width": 2.0, "color": "#ffffff", "radius": 0.0},
    },
    "shadow": {
        "timing": "static",
        "name": "阴影",
        "group": "look",
        "params": [
            ("dx", "偏移 X", _f(-100, 100, 4.0)),
            ("dy", "偏移 Y", _f(-100, 100, 6.0)),
            ("blur", "模糊", _f(0, 40, 8.0)),
            ("color", "颜色", _color("#000000")),
        ],
        "default": {"dx": 4.0, "dy": 6.0, "blur": 8.0, "color": "#000000"},
    },
    "blur": {
        "timing": "static",
        "name": "模糊",
        "group": "look",
        "params": [
            ("radius", "半径（px）", _f(0, 20, 4.0)),
        ],
        "default": {"radius": 4.0},
    },
    "brightness": {
        "timing": "static",
        "name": "亮度",
        "group": "look",
        "params": [
            ("level", "亮度（%）", _f(0, 200, 100.0)),
        ],
        "default": {"level": 100.0},
    },
    "contrast": {
        "timing": "static",
        "name": "对比度",
        "group": "look",
        "params": [
            ("level", "对比（%）", _f(0, 200, 100.0)),
        ],
        "default": {"level": 100.0},
    },
    "saturation": {
        "timing": "static",
        "name": "饱和度",
        "group": "look",
        "params": [
            ("level", "饱和（%）", _f(0, 200, 100.0)),
        ],
        "default": {"level": 100.0},
    },
    "sharpness": {
        "timing": "static",
        "name": "锐度",
        "group": "look",
        "params": [
            ("level", "锐化（%）", _f(0, 200, 100.0)),
        ],
        "default": {"level": 100.0},
    },
    "vibrance": {
        "timing": "static",
        "name": "自然饱和",
        "group": "look",
        "params": [
            ("level", "强度（%）", _f(0, 200, 100.0)),
        ],
        "default": {"level": 100.0},
    },
    "temperature": {
        "timing": "static",
        "name": "色温",
        "group": "look",
        "params": [
            ("level", "暖 / 冷", _f(-100, 100, 0.0)),
        ],
        "default": {"level": 0.0},
    },
    "tint": {
        "timing": "static",
        "name": "色调",
        "group": "look",
        "params": [
            ("strength", "强度", _f(0, 100, 40.0)),
            ("color", "颜色", _color("#67d5ff")),
        ],
        "default": {"strength": 40.0, "color": "#67d5ff"},
    },
    "grayscale": {
        "timing": "static",
        "name": "黑白",
        "group": "look",
        "params": [
            ("level", "去色（%）", _f(0, 200, 100.0)),
        ],
        "default": {"level": 100.0},
    },
    "invert": {
        "timing": "static",
        "name": "反色",
        "group": "look",
        "params": [
            ("strength", "强度", _f(0, 100, 0.0)),
        ],
        "default": {"strength": 0.0},
    },
    "vignette": {
        "timing": "static",
        "name": "暗角",
        "group": "look",
        "params": [
            ("strength", "强度", _f(0, 100, 40.0)),
        ],
        "default": {"strength": 40.0},
    },
    "pixelate": {
        "timing": "static",
        "name": "像素化",
        "group": "look",
        "params": [
            ("size", "块大小（px）", _f(2, 40, 8.0)),
        ],
        "default": {"size": 8.0},
    },
    "sepia": {
        "timing": "static",
        "name": "棕褐",
        "group": "look",
        "params": [
            ("level", "强度（%）", _f(0, 200, 100.0)),
        ],
        "default": {"level": 100.0},
    },
    "fade": {
        "timing": "static",
        "name": "褪色",
        "group": "look",
        "params": [
            ("level", "褪色（%）", _f(0, 100, 40.0)),
        ],
        "default": {"level": 40.0},
    },
    # ---------------- 时间 ----------------
    "flicker": {
        "timing": "cycle",
        "name": "闪烁",
        "group": "time",
        "params": [
            ("speed", "速度", _f(0.2, 5.0, 0.5)),
            ("min", "最小亮度（%）", _f(0, 100, 30.0)),
        ],
        "default": {"speed": 0.5, "min": 30.0},
    },
    "fadein": {
        "timing": "envelope",
        "name": "淡入",
        "group": "time",
        "params": [
            ("duration", "时长（%）", _f(5, 100, 20.0)),
            ("delay", "延迟（%）", _f(0, 90, 0.0)),
        ],
        "default": {"duration": 20.0, "delay": 0.0},
    },
    # ---------------- 扭曲 ----------------
    "glitch": {
        "timing": "random",
        "name": "故障",
        "group": "distort",
        "params": [
            ("strength", "强度（px）", _f(1, 60, 8.0)),
            ("speed", "速度", _f(0.2, 5.0, 0.5)),
        ],
        "default": {"strength": 8.0, "speed": 0.5},
    },
    "wave": {
        "timing": "cycle",
        "name": "波浪",
        "group": "distort",
        "params": [
            ("strength", "强度（px）", _f(1, 40, 6.0)),
            ("speed", "速度", _f(0.5, 20.0, 2.0)),
        ],
        "default": {"strength": 6.0, "speed": 2.0},
    },
    # ---------------- 粒子 ----------------
    "snow": {
        "timing": "particles",
        "name": "飘雪",
        "group": "particles",
        "params": [
            ("count", "数量", _f(1, 200, 42.0)),
            ("speed", "速度", _f(0.2, 5.0, 2.0)),
            ("size", "大小", _f(1, 20, 12.0)),
            ("drift", "飘移", _f(-200, 200, 30.0)),
            ("color", "颜色", _color("#ffffff")),
        ],
        "default": {"count": 42.0, "speed": 2.0, "size": 12.0, "drift": 30.0, "color": "#ffffff"},
    },
    "petal": {
        "timing": "particles",
        "name": "樱花",
        "group": "particles",
        "params": [
            ("count", "数量", _f(1, 200, 42.0)),
            ("speed", "速度", _f(0.2, 5.0, 2.0)),
            ("size", "大小", _f(1, 20, 12.0)),
            ("drift", "飘移", _f(-200, 200, 30.0)),
            ("color", "颜色", _color("#ffa8cf")),
        ],
        "default": {"count": 42.0, "speed": 2.0, "size": 12.0, "drift": 30.0, "color": "#ffa8cf"},
    },
    "bubble": {
        "timing": "particles",
        "name": "气泡",
        "group": "particles",
        "params": [
            ("count", "数量", _f(1, 200, 36.0)),
            ("speed", "速度", _f(0.2, 5.0, 1.5)),
            ("size", "大小", _f(1, 20, 10.0)),
            ("drift", "飘移", _f(-200, 200, 20.0)),
            ("color", "颜色", _color("#bfe9ff")),
        ],
        "default": {"count": 36.0, "speed": 1.5, "size": 10.0, "drift": 20.0, "color": "#bfe9ff"},
    },
}

# 面板分组顺序（没排到的组放最后）
GROUP_ORDER = [g for g, _ in GROUPS]


def effects_in_order():
    """按分组顺序返回 [(type, 定义)]，供面板排卡片。"""
    order = {g: i for i, g in enumerate(GROUP_ORDER)}
    return sorted(EFFECTS.items(), key=lambda kv: (order.get(kv[1]["group"], 99), kv[0]))


def defaults(type_):
    """该特效的默认参数（深拷贝，避免共享引用）。"""
    return dict(EFFECTS[type_]["default"])


def add(effects, type_, params=None):
    """在 effects 列表里加一条并返回新列表（不改原列表）。"""
    out = list(effects or [])
    out.append({"type": type_, "params": dict(params) if params is not None else defaults(type_)})
    return out


def normalize_effects(raw):
    """清洗一段 effects：list of {type, params}。

    返回 (clean_effects, errors)；errors 是给 validate 用的错误信息，空表示合法。
    clean_effects 里每个特效只保留 schema 里认识的参数，并补默认。
    """
    clean, errors = [], []
    if not isinstance(raw, list):
        return [], ["effects 必须是列表"]
    if len(raw) > 12:
        return [], ["特效数量不能超过 12 个"]
    for item in raw:
        if not isinstance(item, dict) or type(item) != dict:
            errors.append("特效项必须是对象")
            continue
        t = item.get("type")
        spec = EFFECTS.get(t)
        if not spec:
            errors.append(f"未知特效 {t!r}")
            continue
        params = item.get("params")
        if type(params) != dict:
            params = {}
        out = dict(spec["default"])  # 补齐默认
        for key, val in params.items():
            if key not in spec["default"]:
                errors.append(f"特效 {t} 没有参数 {key}")
                continue
            if type(val) is not type(spec["default"][key]):
                # 数字统一转 float/int 宽松处理
                if isinstance(spec["default"][key], (int, float)) and isinstance(val, (int, float)):
                    val = float(val)
                else:
                    errors.append(f"特效 {t}.{key} 类型不对")
                    continue
            out[key] = val
        effect = {"type": t, "params": out}
        if item.get("fit_loop") is False and "speed" in spec["default"]:
            effect["fit_loop"] = False
        clean.append(effect)
    return clean, errors


def effects_from_legacy(layer):
    """把 v6 及以前的旧字段（fx: [0,4] + amount/cycles/particles/glow...）迁成 effects 列表。

    老模板打开后行为大致不变（同一效果的近似参数）；新模板不再写旧字段。
    """
    out = []
    fx = layer.get("fx") or []
    amount = float(layer.get("amount", 10) or 10)
    cycles = float(layer.get("cycles", 1) or 1)
    reverse = bool(layer.get("reverse"))
    for code in fx:
        # 旧字段 cycles = 「每段循环次数」= 每周期几次 → 新语义「一次需要几秒」= 周期秒数 / 次数
        sec = max(0.5, min(20.0, 2.0 / max(0.1, cycles)))
        if code == 0:      # 旋转
            out.append({"type": "rotate", "params": {"speed": sec, "direction": 1 if reverse else 0}})
        elif code == 1:    # 摇摆
            out.append({"type": "sway", "params": {"amplitude": float(amount), "speed": sec}})
        elif code == 2:    # 浮动
            out.append({"type": "float", "params": {"amplitude": float(amount), "speed": sec}})
        elif code == 3:    # 横移
            out.append({"type": "move", "params": {"amplitude": float(amount) * 2, "speed": sec, "direction": 0}})
        elif code == 4:    # 呼吸
            out.append({"type": "breath", "params": {"amplitude": float(amount), "speed": sec}})
        elif code == 5:    # 渐变
            out.append({"type": "flicker", "params": {"speed": max(0.2, min(5.0, 1.0 / max(0.1, cycles))), "min": 20.0}})
        elif code == 6:    # 闪烁
            out.append({"type": "flicker", "params": {"speed": max(0.2, min(5.0, 0.5 / max(0.1, cycles))), "min": 40.0}})
        elif code == 7:    # 滚动
            out.append({"type": "move", "params": {"amplitude": 60.0, "speed": sec, "direction": 0}})
        elif code == 8:    # 扫光
            out.append({"type": "wave", "params": {"strength": 3.0, "speed": sec}})
        elif code == 9:    # 打字（无对应新特效 → 忽略，文字照常显示）
            pass
    # 粒子（旧图层级字段）
    p = layer.get("particles") or 0
    if p in (1, 2):
        out.append({
            "type": "snow" if p == 1 else "petal",
            "params": {
                "count": float(layer.get("density", 42) or 42),
                "speed": float(layer.get("speed", 1) or 1),
                "size": float(layer.get("radius", 12) or 12),
                "drift": float(layer.get("drift", 30) or 30),
                "color": layer.get("color", "#ffffff") if p == 1 else layer.get("color", "#ffa8cf"),
            },
        })
    # 旧的 glow 数值字段
    g = layer.get("glow") or 0
    if g:
        out.append({"type": "glow", "params": {"strength": min(100.0, float(g) * 3), "radius": float(max(2, int(g))), "color": layer.get("color", "#8fd0ff")}})
    # 旧的 stroke 字段（画面边框）在这次迁移里保留原字段，不再重复加 outline 特效
    return out


def schema_range(type_, key):
    """Read the same parameter bounds as the UI and the preview worker."""
    for name, _, spec in EFFECTS[type_]["params"]:
        if key == name and spec[0] == "float":
            return spec[1], spec[2]
    return None
