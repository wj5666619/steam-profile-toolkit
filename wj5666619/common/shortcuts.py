"""快捷键映射：默认表 + 用户覆盖（data/settings.json）。

纯数据层，不 import Qt；快捷键字符串由 UI 侧解析为 ``QKeySequence``。
鼠标手势（拖拽 / 滚轮 / 双击）不属于按键，不进本表。

分层：common 可被 ui 读取；本模块不反向依赖界面。
"""

from wj5666619.common.preference import get_pref, set_pref

OVERRIDE_KEY = "shortcut_overrides"

# id: (默认快捷键, 分组, 用途说明)
DEFAULTS = {
    "nav_tab_1": ("Ctrl+1", "全局", "切换到第 1 个模块"),
    "nav_tab_2": ("Ctrl+2", "全局", "切换到第 2 个模块"),
    "nav_tab_3": ("Ctrl+3", "全局", "切换到第 3 个模块"),
    "nav_tab_4": ("Ctrl+4", "全局", "切换到第 4 个模块"),
    "nav_tab_5": ("Ctrl+5", "全局", "切换到第 5 个模块"),
    "nav_tab_6": ("Ctrl+6", "全局", "切换到第 6 个模块"),
    "nav_tab_7": ("Ctrl+7", "全局", "切换到第 7 个模块"),
    "cancel_job": ("Esc", "全局", "取消当前正在运行的作业"),
    "command_palette": ("Ctrl+K", "全局", "打开全局命令面板"),
    "undo": ("Ctrl+Z", "作图坊 / 抠图", "撤销"),
    "redo": ("Ctrl+Y", "作图坊 / 抠图", "重做"),
    "invert_selection": ("Ctrl+Shift+I", "作图坊 / 抠图", "反选选区"),
    "cancel_selection": ("Ctrl+D", "作图坊 / 抠图", "取消选区"),
    "delete_selection": ("Delete", "作图坊 / 抠图", "删除选区"),
    "brush_dec": ("[", "作图坊 / 抠图", "缩小画笔直径"),
    "brush_inc": ("]", "作图坊 / 抠图", "放大画笔直径"),
    "zoom_reset": ("Ctrl+0", "模板 / 贴图编辑器", "画布复位到 100%"),
}


def _overrides():
    data = get_pref(OVERRIDE_KEY, {})
    return data if isinstance(data, dict) else {}


def default_of(action_id):
    """返回动作的默认快捷键；未知 id 返回空串。"""
    entry = DEFAULTS.get(action_id)
    return entry[0] if entry else ""


def sequence(action_id):
    """返回当前生效的快捷键：用户覆盖优先，否则默认。"""
    overrides = _overrides()
    current = overrides.get(action_id)
    if isinstance(current, str) and current.strip():
        return current.strip()
    return default_of(action_id)


def is_default(action_id):
    """当前快捷键是否等于默认值（即未被覆盖）。"""
    return sequence(action_id) == default_of(action_id)


def set_override(action_id, seq):
    """写入覆盖；与默认值相同或为空时删除该覆盖，恢复默认。"""
    seq = (seq or "").strip()
    overrides = _overrides()
    if not seq or seq == default_of(action_id):
        overrides.pop(action_id, None)
    else:
        overrides[action_id] = seq
    set_pref(OVERRIDE_KEY, overrides)


def clear_override(action_id):
    """删除单个动作的覆盖，恢复默认。"""
    overrides = _overrides()
    if action_id in overrides:
        del overrides[action_id]
        set_pref(OVERRIDE_KEY, overrides)


def reset_all():
    """清空全部覆盖，恢复默认快捷键。"""
    set_pref(OVERRIDE_KEY, {})


def entries():
    """供设置页列出的全部条目：按默认表顺序。

    返回 [{"id", "group", "label", "default", "current", "overridden"}]。
    """
    result = []
    for action_id, (default, group, label) in DEFAULTS.items():
        current = sequence(action_id)
        result.append({
            "id": action_id,
            "group": group,
            "label": label,
            "default": default,
            "current": current,
            "overridden": current != default,
        })
    return result


def duplicate_of(seq, exclude_id=None):
    """检查某快捷键是否已被其它动作占用；返回占用的动作 id，未占用返回 None。"""
    seq = (seq or "").strip()
    if not seq:
        return None
    for action_id in DEFAULTS:
        if action_id == exclude_id:
            continue
        if sequence(action_id).strip() == seq:
            return action_id
    return None
