"""主题配色表与语义映射（纯数据）。

不负责：不含应用逻辑。
调用方：ui.theme.apply"""





# ---------------------------------------------------------------- 主题配色 ----
# 切换分两层：①全局 QSS 管没写局部样式的控件；②把已有局部样式里的默认色按语义
# 换成主题色。首次记录原文，切回「经典 Steam」时原样恢复 —— 老外观零变化。
THEMES = {
    "steam": {
        "name": "经典 Steam", "window": "#1b2838", "panel": "#1b2838",
        "input": "#0d1117", "text": "#c9d1d9", "muted": "#8fa8bd",
        "accent": "#66a3d2", "accent_light": "#8fd0ff", "border": "#365264",
        "button": "#1b2838", "button_hover": "#243549",
        "button_active": "#2a475e", "on_accent": "#ffffff",
    },
    "sakura": {
        "name": "樱花粉", "window": "#2b1b28", "panel": "#33202f",
        "input": "#1e1420", "text": "#f7e6f0", "muted": "#d8a7c4",
        "accent": "#ff8ab5", "accent_light": "#ffc2d8", "border": "#7a4763",
        "button": "#3a2436", "button_hover": "#4d2f46",
        "button_active": "#8a4a6b", "on_accent": "#ffffff",
    },
    "mint": {
        "name": "薄荷清新", "window": "#12262a", "panel": "#1a3338",
        "input": "#0d1c20", "text": "#dceef0", "muted": "#8fc2c6",
        "accent": "#4fd1b5", "accent_light": "#9bf0dc", "border": "#2e5c60",
        "button": "#1a3338", "button_hover": "#234449",
        "button_active": "#237a6b", "on_accent": "#0b1c1f",
    },
    "violet": {
        "name": "暗夜紫", "window": "#1a1526", "panel": "#241d35",
        "input": "#100d18", "text": "#e6dcf7", "muted": "#a794c9",
        "accent": "#a78bfa", "accent_light": "#c9b8ff", "border": "#453766",
        "button": "#241d35", "button_hover": "#312747",
        "button_active": "#5b45a0", "on_accent": "#ffffff",
    },
    "sunset": {
        "name": "暖阳橙", "window": "#2b1f19", "panel": "#3a2a20",
        "input": "#1c1410", "text": "#f7e9dc", "muted": "#d2a884",
        "accent": "#ffab5c", "accent_light": "#ffd0a0", "border": "#75503a",
        "button": "#3a2a20", "button_hover": "#4d392a",
        "button_active": "#9c5f2e", "on_accent": "#2b1f19",
    },
    "light": {
        "name": "明亮白天", "window": "#f0f3f7", "panel": "#ffffff",
        "input": "#ffffff", "text": "#1f2937", "muted": "#64748b",
        "accent": "#2563eb", "accent_light": "#60a5fa", "border": "#cbd5e1",
        "button": "#e2e8f0", "button_hover": "#d5dde8",
        "button_active": "#2563eb", "on_accent": "#ffffff",
        "danger": "#dc2626",
    },
    "glaze": {
        # 液体琉璃：深琉璃底 + 极光青/紫强调，半透明叠层叠出通透折射感。
        "name": "液体琉璃", "window": "#0e1622", "panel": "#152233",
        "input": "#0a121c", "text": "#e8f1f8", "muted": "#a9c4d8",
        "accent": "#4fd1e6", "accent_light": "#9beaff", "accent_2": "#a78bfa",
        "border": "#2f5568",
        "button": "#16263a", "button_hover": "#1f3550",
        "button_active": "#2b6f86", "on_accent": "#06202a",
    },
}


DEFAULT_THEME = "glaze"



# 旧代码里散落的默认色 → 语义键，用于替换局部 stylesheet
THEME_REMAP = {
    "#1b2838": "panel", "#0d1117": "input", "#c9d1d9": "text",
    "#8fa8bd": "muted", "#8fa8bf": "muted", "#a9c4dc": "muted",
    "#66a3d2": "accent", "#4fc3f7": "accent", "#8fd0ff": "accent_light",
    "#3d6c8c": "border", "#365264": "border",
    "#243549": "button_hover", "#2a475e": "button_active",
    # #fff 一律当正文色，不当 on_accent：on_accent 是「强调色底上的字」，
    # 部分主题的 on_accent 是深色，直接套到深底按钮上就成了深字深底，糊成一片。
    "#666": "muted", "#fff": "text",
    # 散落的次要说明 / 正文 / 浅强调文字，按语义归到对应角色，切主题时跟随。
    "#888": "muted", "#6e8296": "muted", "#b1c7da": "muted",
    "#c7d6e5": "muted", "#9ac9eb": "muted",
    "#e6edf3": "text", "#edf6ff": "text", "#d1eafa": "text",
    "#8cd8ff": "accent_light", "#79ccff": "accent_light",
    "#96d8ff": "accent_light", "#a4e2ff": "accent_light",
    # 其余散落的中性底/边/次要文字：归到对应语义，避免浅色主题下留深色块。
    "#6b8299": "border", "#2a3f52": "border", "#30445c": "border",
    "#142638": "border", "#111820": "input", "#12151a": "input",
    "#101722": "input", "#101924": "input", "#2b3038": "button",
    "#142131": "panel", "#555": "muted",
    # 特效面板：行卡片底 / 行内 hover / 行标题字 / 边框（含展开态强调边）/ 按钮底与 hover
    "#142537": "panel", "#264460": "button_hover", "#d7edff": "text",
    "#30475e": "border", "#4595c4": "accent", "#224766": "button_active",
    "#315e82": "button_hover", "#3a4a60": "border",
    # 各编辑器手写的碎片化蓝操作按钮：主底 / hover / 深底面板 / 浅青字 / 强调边，统一归到语义
    "#246b99": "button_active", "#237aac": "button_active", "#2776ab": "button_active",
    "#236e94": "button_active", "#246e9f": "button_active", "#256b9d": "button_active",
    "#307fae": "button_hover", "#3291ce": "button_hover", "#3589af": "button_hover",
    "#206da2": "button_hover", "#3089c2": "button_hover",
    "#153957": "panel", "#101a25": "panel", "#173f57": "panel",
    "#99e2ff": "accent_light", "#e0f7ff": "accent_light",
    "#3e89ae": "accent", "#77cbf8": "accent", "#84d6ff": "accent",
    # 编辑器 / 裁剪窗标题与提示字、按钮 hover
    "#225879": "button_hover", "#83d3ff": "accent_light",
    "#91d6ff": "accent_light", "#8fdcff": "accent_light",
}
