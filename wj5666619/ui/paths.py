"""界面用的默认输出目录。

不负责：不做路径拼接（见 common.paths）。
调用方：ui.pages"""

import os
import re

from PySide6.QtCore import QStandardPaths

from wj5666619.common.preference import get_pref, set_pref



def default_output_dir():
    """所有输出目录的统一默认值：桌面/艺术作品（不存在就创建）。

    用 Qt 的 DesktopLocation 取真实桌面（兼容 OneDrive 重定向），
    失败时退回 ~/Desktop。目录不存在时自动建好，用户不用手动建。
    """
    desktop = QStandardPaths.writableLocation(QStandardPaths.DesktopLocation)
    if not desktop:
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    path = os.path.normpath(os.path.join(desktop, "艺术作品"))
    try:
        os.makedirs(path, exist_ok=True)
    except OSError:
        pass
    return path


def template_export_dir():
    """模板导出默认目录：桌面/艺术作品/模板（不存在就创建）。"""
    path = os.path.normpath(os.path.join(default_output_dir(), "模板"))
    try:
        os.makedirs(path, exist_ok=True)
    except OSError:
        pass
    return path


def template_store_dir():
    """模板库目录：客户端根目录/data/template/Neko_tpl（不存在就创建）。

    导出的 .neko 会静默保存一份到这里，模板创作里的「打开」下拉也从这里读。
    """
    from wj5666619.common.paths import app_root_dir

    path = os.path.normpath(
        os.path.join(app_root_dir(), "data", "template", "Neko_tpl")
    )
    try:
        os.makedirs(path, exist_ok=True)
    except OSError:
        pass
    return path


def template_draft_dir():
    """未导出/未保存编辑的本地草稿目录：data/template/_draft（不随安装包分发）。"""
    from wj5666619.common.paths import app_root_dir

    path = os.path.normpath(os.path.join(app_root_dir(), "data", "template", "_draft"))
    try:
        os.makedirs(path, exist_ok=True)
    except OSError:
        pass
    return path


def template_draft_path(key):
    """某工程对应的草稿文件路径；key 归一化为安全文件名（兼容展柜类型或工程 id）。"""
    text = str(key or "").strip()
    safe = re.sub(r"[^a-z0-9_]", "", text.lower()) or "guide"
    return os.path.join(template_draft_dir(), safe + ".neko")


def saved_output_dir():
    """上次手动选择并记住的输出目录；目录已不存在或没选过时回退默认目录。"""
    p = str(get_pref("default_output_dir", "") or "").strip()
    if p and os.path.isdir(p):
        return os.path.normpath(p)
    return default_output_dir()


def remember_output_dir(path):
    """把本次选用的输出目录写进偏好，下次启动与各页复用。"""
    p = str(path or "").strip()
    if p and os.path.isdir(p):
        set_pref("default_output_dir", os.path.normpath(p))


def resolve_output_dir(text):
    """按控件文本解析有效输出目录。

    文本为空 → 记住的目录（再回退默认）；文本指向不存在目录 → 返回 None，
    由调用方提示重选。
    """
    p = str(text or "").strip()
    if not p:
        return saved_output_dir()
    if os.path.isdir(p):
        return os.path.normpath(p)
    return None
