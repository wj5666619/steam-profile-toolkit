"""多语言翻译层（纯 Python，不依赖 Qt）。

职责：
- 维护中 / 英两套核心界面文案字典；
- 按 settings.json 里的 `lang` 偏好取当前语言，缺失回退中文；
- `t(key)` 取词：当前语言缺失 → 中文字典 → key 本身兜底。

分层约束（AGENTS.md）：
- 本模块在 common 层，只允许做纯数据与偏好读写，禁止 import PySide6；
- 文本接入只发生在 ui 层；动态业务文案（昵称、作品标题、评论）不进这里。

状态规则：当前语言不导出为模块级变量，一律走 `current_lang()` 访问函数，
避免导入时快照被后续 `set_lang` 顶掉（同主题色那条硬规则）。
"""

from wj5666619.common.preference import get_pref, set_pref

LANG_ZH = "zh"
LANG_EN = "en"
LANGS = (LANG_ZH, LANG_EN)

# 语言展示名（设置下拉用，本身不翻译，固定写死）
LANG_NAMES = {LANG_ZH: "简体中文", LANG_EN: "English"}

_STRINGS = {
    LANG_ZH: {
        # 顶部导航
        "tab.studio": "作图坊",
        "tab.crop": "背景切割",
        "tab.gif": "压缩 / 转换 GIF",
        "tab.quint": "五等分切割",
        "tab.fetch": "获取 Steam 背景",
        "tab.upload": "上传与管理",
        "tab.community": "社区",
        "nav.group.create": "创作",
        "nav.group.assets": "素材",
        "nav.group.publish": "发布",
        # 设置导航
        "set.theme": "主题",
        "set.prefs": "偏好",
        "set.history": "最近导出",
        "set.account": "账号",
        "set.shortcuts": "快捷键",
        "set.about": "关于",
        "set.update": "检查更新",
        # 偏好页
        "prefs.lang": "语言",
        "prefs.lang_hint": "切换后界面即时生效，下次启动保持选择。",
        # 通知动作
        "notif.action.like": "赞了你的作品",
        "notif.action.fav": "收藏了你的作品",
        "notif.action.reply": "回复了你",
        "notif.action.comment": "评论了你的作品",
        "notif.action.mention": "在评论中提到了你",
        "notif.action.follow": "关注了你",
        "notif.action.fallback": "互动了你的作品",
        "notif.title": "通知",
        "notif.empty.login": "未登录社区账号，暂无通知。",
        "notif.empty.loading": "加载中…",
        "notif.empty.none": "暂无通知。",
    },
    LANG_EN: {
        "tab.studio": "Studio",
        "tab.crop": "Crop",
        "tab.gif": "GIF Compress / Convert",
        "tab.quint": "Quint Split",
        "tab.fetch": "Get Steam BG",
        "tab.upload": "Upload & Manage",
        "tab.community": "Community",
        "nav.group.create": "CREATE",
        "nav.group.assets": "ASSETS",
        "nav.group.publish": "PUBLISH",
        "set.theme": "Theme",
        "set.prefs": "Preferences",
        "set.history": "Recent Exports",
        "set.account": "Account",
        "set.shortcuts": "Shortcuts",
        "set.about": "About",
        "set.update": "Check Update",
        "prefs.lang": "Language",
        "prefs.lang_hint": "Applies instantly; the choice persists after restart.",
        "notif.action.like": "liked your work",
        "notif.action.fav": "favorited your work",
        "notif.action.reply": "replied to you",
        "notif.action.comment": "commented on your work",
        "notif.action.mention": "mentioned you in a comment",
        "notif.action.follow": "followed you",
        "notif.action.fallback": "interacted with your work",
        "notif.title": "Notifications",
        "notif.empty.login": "Not signed in; no notifications.",
        "notif.empty.loading": "Loading…",
        "notif.empty.none": "No notifications.",
    },
}


def available_langs():
    """支持的语言代码列表。"""
    return tuple(LANGS)


def current_lang():
    """当前语言：读偏好，非法或缺失回退中文。"""
    code = get_pref("lang", LANG_ZH)
    return code if code in LANGS else LANG_ZH


def set_lang(code):
    """写入语言偏好；非法值忽略。"""
    if code in LANGS:
        set_pref("lang", code)


def t(key, **fmt):
    """取词。当前语言 → 中文兜底 → key；带 {占位} 时做格式化。"""
    table = _STRINGS.get(current_lang(), _STRINGS[LANG_ZH])
    text = table.get(key)
    if text is None:
        text = _STRINGS[LANG_ZH].get(key, key)
    if fmt:
        try:
            return text.format(**fmt)
        except (KeyError, IndexError, ValueError):
            return text
    return text
