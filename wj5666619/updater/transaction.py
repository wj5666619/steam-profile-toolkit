"""更新事务编排：补丁选择、安装分流与启动确认状态文件。

不负责：下载、验签、差分重建、实际替换；不出现 Qt。
调用方：jobs.update_jobs
"""
import os

from wj5666619.updater import script

# 新进程启动确认超时（秒）：更新器拉起新程序后写 ready.tmp，超时未确认按失败处理。
READY_TIMEOUT = 120


def select_patch(local_sha, patches):
    """按 ``from_sha256`` 选匹配当前本地版本的补丁；无匹配返回 None。"""
    local_sha = str(local_sha or "").strip().lower()
    for patch in patches or []:
        if str(patch.get("from_sha256") or "").strip().lower() == local_sha:
            return patch
    return None


def install_kind(path):
    """下载物类型分流：``inno`` 安装包 / ``exe`` 顶替。"""
    return "inno" if script.is_inno_setup(path) else "exe"


def status_path(update_dir):
    """更新事务状态文件（status.txt）路径。"""
    return os.path.join(update_dir, "status.txt")


def ready_marker(update_dir):
    """新进程启动确认标记（ready.tmp）路径。"""
    return os.path.join(update_dir, "ready.tmp")
