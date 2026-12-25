r"""当前用户开机自启注册表项读写（HKCU Run 键）。

职责：只负责读写 `Software\Microsoft\Windows\CurrentVersion\Run` 下本程序的
自启条目，不碰界面、不碰业务。非 Windows / 源码运行态一律静默降级。

不负责：不设置开机延时、不做任务计划、不动公共启动目录。
调用方：ui.dialogs.settings
"""

import sys

from wj5666619.common import runtime

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "wj5666619"


def _exe_command():
    """自启条目要启动的命令；源码态没有 exe，返回 None。"""
    exe = runtime.exe_path()
    if not exe:
        return None
    return '"' + exe + '"'


def is_enabled():
    """注册表中是否已存在本程序的自启条目。读不到返回 False。"""
    if sys.platform != "win32":
        return False
    try:
        import winreg
    except ImportError:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, VALUE_NAME)
        return True
    except OSError:
        return False


def set_enabled(on):
    """写入或删除自启条目。返回是否最终处于开启状态。

    源码运行态没有可自启的 exe，即便勾选也不写注册表，返回 False。
    """
    if sys.platform != "win32":
        return False
    try:
        import winreg
    except ImportError:
        return False
    command = _exe_command()
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            if on:
                if not command:
                    return False
                winreg.SetValueEx(k, VALUE_NAME, 0, winreg.REG_SZ, command)
            else:
                try:
                    winreg.DeleteValue(k, VALUE_NAME)
                except OSError:
                    pass
        return is_enabled()
    except OSError:
        return False
