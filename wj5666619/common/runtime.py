"""PyInstaller 运行时路径与内置资源定位。"""

import os
import sys

SOURCE = "source"
PYINSTALLER = "pyinstaller"


def clear_bundle_environment(env):
    """不要让浏览器等长寿命进程把本次解包目录传回下次启动的客户端。"""
    for name in tuple(env):
        key = name.upper()
        if key.startswith("_PYI_") or key in ("_MEIPASS", "_MEIPASS2"):
            env.pop(name, None)


def packer():
    """返回当前运行形态，用于诊断输出。"""
    return PYINSTALLER if is_packed() else SOURCE


def is_packed():
    return hasattr(sys, "_MEIPASS") or bool(getattr(sys, "frozen", False))


def exe_path():
    """返回打包后的 exe 路径，源码运行时返回 None。"""
    return os.path.abspath(sys.executable) if is_packed() else None


def exe_dir():
    """真实 exe 所在目录（= 程序根）；源码运行返回 None。"""
    p = exe_path()
    return os.path.dirname(p) if p else None


def bundle_dir():
    """返回 PyInstaller 解包后的内置资源根目录。"""
    return getattr(sys, "_MEIPASS", None)


def find_bundled(name, max_up=4):
    """从解包目录和包的上级目录查找内置资源。"""
    rel = str(name).replace("/", os.sep)
    roots = []
    bd = bundle_dir()
    if bd:
        roots.append(bd)
    cur = os.path.dirname(os.path.abspath(__file__))
    for _ in range(max_up + 1):
        roots.append(cur)
        cur = os.path.dirname(cur)
    for root in roots:
        p = os.path.join(root, rel)
        if os.path.exists(p):
            return p
    return None
