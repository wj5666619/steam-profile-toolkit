"""主页文案模板：About me 三行简介、信息框边框、指南封面标题组合。

纯本地 Unicode 文本生成，不联网、不依赖 Qt。
不负责：不复制到剪贴板、不画界面；由 UI 层处理。

字段以 {key} 占位；模板缺字段时回退空串，保证不残留花括号。
"""


# ---------------------------------------------------------------- About me ----
# fields: [(key, 字段名, 占位提示)]；lines: 用 {key} 占位的行模板。
ABOUT_ME_TEMPLATES = [
    {
        "id": "three_lines",
        "label": "三行简介",
        "fields": [
            ("name", "昵称", "我的昵称"),
            ("status", "状态", "在线 / 离线 / 忙碌"),
            ("game", "正在玩", "当前常玩的游戏"),
        ],
        "lines": ["{name}", "{status}", "🎮 {game}"],
    },
    {
        "id": "ornament_status",
        "label": "装饰签名",
        "fields": [
            ("name", "昵称", "我的昵称"),
            ("status", "一句话", "这里写一句心情签名"),
        ],
        "lines": ["✦ {name} ✦", "{status}"],
    },
    {
        "id": "bullet_about",
        "label": "项目清单",
        "fields": [
            ("hobby", "爱好", "收集成就、打 Boss"),
            ("platform", "平台", "Steam / PC"),
            ("note", "备注", "欢迎加好友"),
        ],
        "lines": ["◆ 爱好：{hobby}", "◆ 平台：{platform}", "◆ 备注：{note}"],
    },
    {
        "id": "minimal",
        "label": "极简两行",
        "fields": [
            ("name", "昵称", "我的昵称"),
            ("motto", "座右铭", "慢慢来，比较快"),
        ],
        "lines": ["{name}", "— {motto}"],
    },
    {
        "id": "stats",
        "label": "数据名片",
        "fields": [
            ("achievements", "成就数", "已解锁成就"),
            ("hours", "游玩时长", "累计时长"),
            ("friends", "好友数", "Steam 好友"),
        ],
        "lines": ["🏆 成就：{achievements}", "⏱ 时长：{hours}", "👥 好友：{friends}"],
    },
    {
        "id": "divider",
        "label": "分隔签名",
        "fields": [
            ("name", "昵称", "我的昵称"),
            ("motto", "一句话", "这里写一句签名"),
        ],
        "lines": ["────── {name} ──────", "{motto}"],
    },
    {
        "id": "quote",
        "label": "引用一句",
        "fields": [
            ("quote", "句子", "一句喜欢的话"),
            ("author", "出处", "谁说的"),
        ],
        "lines": ["「{quote}」", "— {author}"],
    },
]

# --------------------------------------------------------------- 信息框 -------
# 边框：ASCII 直角框、符号装饰框、尖角括框、方括号、对话气泡。
BOX_STYLES = (
    ("ascii", "直角框"),
    ("ornament", "星星装饰"),
    ("corner", "尖角括框"),
    ("bracket", "方括号"),
    ("bubble", "对话气泡"),
)


def _disp_width(text):
    """显示宽度估算：中文 / 全角按 1，拉丁数字按 0.56。"""
    return sum(1 if ord(c) > 0x2E7F else 0.56 for c in (text or ""))


def _pad_to(text, width):
    """按显示宽度右侧补空格到 width（对齐用，允许少量 CJK 误差）。"""
    gap = max(0, int(round(width - _disp_width(text))))
    return text + " " * gap


def render_info_box(style, lines):
    """把若干行文字包进装饰边框，返回纯文本多行字符串。

    lines 为空返回空串；style 未知时退回直角框。
    """
    lines = [ln for ln in lines if ln]
    if not lines:
        return ""
    style = style if style in dict(BOX_STYLES) else "ascii"
    if style == "ornament":
        body = "\n".join(f"⋆ {ln}" for ln in lines)
        return f"✦────────────✦\n{body}\n✦────────────✦"
    if style == "corner":
        return "\n".join(f"꧁༺ {ln} ༻꧂" for ln in lines)
    if style == "bracket":
        return "\n".join(f"【 {ln} 】" for ln in lines)

    width = max(_disp_width(ln) for ln in lines)
    w = max(8, int(round(width)))
    rows = ["│ " + _pad_to(ln, width) + " │" for ln in lines]
    if style == "bubble":
        top = "╭" + "─" * (w + 2) + "╮"
        bottom = "╰" + "─" * (w + 2) + "╯"
        return "\n".join([top, *rows, bottom, "  ╰─"])

    top = "┌" + "─" * (w + 2) + "┐"
    bottom = "└" + "─" * (w + 2) + "┘"
    return "\n".join([top, *rows, bottom])


# ------------------------------------------------------------- 指南封面 ------
# 标题 / 副标题 / 强调色建议（色值供封面渲染取用；这里只给文案组合）。
GUIDE_COVER_PRESETS = [
    {"id": "neon", "label": "霓虹", "title": "霓虹指南", "subtitle": "精选推荐 · 持续更新", "accent": (90, 150, 255, 255)},
    {"id": "warm", "label": "暖调", "title": "暖心合集", "subtitle": "好物分享", "accent": (255, 150, 90, 255)},
    {"id": "mono", "label": "黑白", "title": "极简清单", "subtitle": "No.01", "accent": (230, 236, 242, 255)},
    {"id": "nature", "label": "青绿", "title": "林间漫步", "subtitle": "风景收录", "accent": (120, 200, 150, 255)},
    {"id": "purple", "label": "紫罗兰", "title": "梦境合集", "subtitle": "幻想收录", "accent": (170, 120, 255, 255)},
    {"id": "crimson", "label": "绯红", "title": "热血清单", "subtitle": "动作推荐", "accent": (235, 90, 110, 255)},
    {"id": "ocean", "label": "深海", "title": "航线图鉴", "subtitle": "探索记录", "accent": (70, 130, 200, 255)},
]


def about_templates():
    """[(标识, 展示名, 字段表), ...]。"""
    return [(t["id"], t["label"], t["fields"]) for t in ABOUT_ME_TEMPLATES]


def render_about(template_id, fields):
    """按模板把字段填成多行简介；缺字段回退空串。"""
    template = next((t for t in ABOUT_ME_TEMPLATES if t["id"] == template_id), None)
    if template is None:
        return ""
    fields = fields or {}
    keys = [k for k, _label, _ph in template["fields"]]
    out = []
    for line in template["lines"]:
        out.append(line.format(**{k: fields.get(k, "") for k in keys}))
    return "\n".join(ln for ln in out)
