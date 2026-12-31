"""更新守护：进程锁、阻塞进程检测、退出等待与系统通知。

不负责：下载、替换、验签；不出现 Qt。
调用方：updater.transaction、jobs.update_jobs
"""
import csv
import ctypes
import msvcrt
import os
import subprocess
import time
from contextlib import contextmanager

from wj5666619.common.proc import NW


def running_images(image):
    """解析 tasklist CSV，返回当前运行中同名镜像进程名集合（小写）。

    tasklist 不可用/超时时返回空集合，交由调用方按"未阻塞"处理。
    """
    target = str(image).strip().lower()
    try:
        out = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {image}", "/FO", "CSV"],
            capture_output=True, text=True, errors="replace", timeout=10, **NW)
    except (OSError, subprocess.TimeoutExpired):
        return set()
    names = set()
    for line in (out.stdout or "").splitlines()[1:]:
        parts = next(csv.reader([line]), [])
        if parts and parts[0].strip().lower() == target:
            names.add(parts[0].strip().lower())
    return names


def is_running(image, pid=None):
    """目标镜像是否仍在运行；给了 pid 时同时核对 PID 列。"""
    image = str(image).strip().lower()
    names = running_images(image)
    if image not in names:
        return False
    if not pid:
        return True
    try:
        out = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV"],
            capture_output=True, text=True, errors="replace", timeout=10, **NW)
        return str(pid) in (out.stdout or "")
    except (OSError, subprocess.TimeoutExpired):
        return True


def wait_for_exit(image, pid=None, timeout=60, poll=0.5):
    """等待 PID 与同名镜像全部退出；超时返回 False。"""
    deadline = time.monotonic() + timeout
    while True:
        if not is_running(image, pid):
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(poll)


@contextmanager
def exclusive_lock(path):
    """更新器单实例锁：msvcrt 文件锁，退出自动释放；文件残留不影响下次加锁。"""
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    lock = open(path, "a+b")
    try:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as e:
            raise RuntimeError("更新程序已在运行，请稍候。") from e
        yield
    finally:
        try:
            lock.close()
        except OSError:
            pass


def notify(message, title="SteamCanvas"):
    """弹出系统提示框（MessageBoxW）；非 Windows 或失败时静默返回。"""
    if os.name != "nt":
        return
    try:
        ctypes.windll.user32.MessageBoxW(0, str(message), str(title), 0x40)
    except OSError:
        pass
