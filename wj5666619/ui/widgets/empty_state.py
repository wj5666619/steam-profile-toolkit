"""三层空态：图标 + 标题 + 说明。

用于预览画布 / 信息区在还没有素材时的占位，替换原来的单行孤字。
返回的仍是 QLabel：后续 ``setPixmap`` / ``setText`` 会照常覆盖空态，
因此可以直接替换各工具里的 ``QLabel("请选择图片")``。

颜色不在此写死：图标 / 标题 / 说明继承控件所在主题的文字色，说明靠字号与
留白区分层级；避免在富文本里硬编码 hex，切浅色主题时不会残留深色字。
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel


def empty_html(title, hint="", icon="🖼"):
    """三层空态的富文本，供 ``QLabel.setText`` 重置空态时复用。"""
    parts = [f'<div style="font-size:24px;line-height:1;opacity:.55">{icon}</div>']
    if title:
        parts.append(f'<div style="font-weight:600;margin-top:8px">{title}</div>')
    if hint:
        parts.append(f'<div style="font-size:12px;margin-top:5px;opacity:.8">{hint}</div>')
    return "".join(parts)


def empty_label(title, hint="", icon="🖼", parent=None):
    """生成居中三层空态标签。

    title: 标题（如「暂无图片」）。
    hint:  一句次级说明（如「选择或拖入素材后在此预览」）。
    icon:  顶部符号；选跨字体稳定的几何符号，避免 emoji 在缺字环境变成方块。
    """
    lab = QLabel(parent)
    lab.setAlignment(Qt.AlignCenter)
    lab.setWordWrap(True)
    lab.setProperty("role", "empty")
    lab.setText(empty_html(title, hint, icon))
    return lab
