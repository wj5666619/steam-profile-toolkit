"""更新下载源选择弹窗。

不负责：不联网、不下载。仅依据清单里的官网 / GitHub 双源让用户选择。
调用方：app.shell、ui.dialogs.settings
"""
from PySide6.QtWidgets import QMessageBox

from wj5666619.updater.manifest import update_sources
from wj5666619.version import APP_VERSION


def choose_update(parent, info):
    """选择更新下载源，返回 ``"site"`` / ``"github"`` / ``None``（以后再说）。

    - 清单无可用直链：返回 None。
    - 只有一个源：不弹窗打扰，直接返回该源标识。
    - 双源：弹窗给出「官网下载源（推荐）」「GitHub 下载源」「以后再说」。
    """
    sources = update_sources(info)
    if not sources:
        return None
    if len(sources) == 1:
        return sources[0][0]

    remote = str((info or {}).get("version", "?")).strip() or "?"
    box = QMessageBox(parent)
    box.setWindowTitle(f"发现新版本 v{remote} · 当前版本 v{APP_VERSION}")
    box.setIcon(QMessageBox.Question)
    box.setText(
        "官网和 GitHub 均支持本次更新。\n"
        "更新完成后会自动重启，请先保存作品；选择「以后再说」将在下次启动时再次提醒。"
    )
    site_btn = box.addButton("官网下载源（推荐）", QMessageBox.AcceptRole)
    github_btn = box.addButton("GitHub 下载源", QMessageBox.ActionRole)
    box.addButton("以后再说", QMessageBox.RejectRole)
    box.setDefaultButton(site_btn)
    box.exec()

    clicked = box.clickedButton()
    if clicked is site_btn:
        return "site"
    if clicked is github_btn:
        return "github"
    return None
