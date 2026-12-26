"""GIF 智能压缩：gifsicle 单档有损优化封装。

本模块只复刻上游可离线可靠验证的部分——gifsicle 优化调用。
多档 (colors, lossy, scale) 网格搜索、手写帧块差分编码与画质误差评估仍挂起：
需要真实动图素材对标体积/帧数/时长/画面，见 docs/UPSTREAM_ALIGNMENT.md。

不负责：帧抽样/调色板（见 template_gif.fit_files）；视频转码；不碰 ffmpeg。
调用方：jobs（待接线）
"""

import os
import subprocess
import time

from wj5666619.common.proc import NW
from wj5666619.common.paths import gifsicle_path


def _check(cancel):
    """取消即抛 ValueError("已取消")，与上游取消语义一致。"""
    if callable(cancel) and cancel():
        raise ValueError("已取消")


def optimize_gif(src, dst, loss=None, cancel=None, timeout=60.0, poll=0.08):
    """用 gifsicle -O3 --careful 优化 src 写到 dst。

    返回 True 表示产出了合法且非空的 GIF；False 表示 gifsicle 不可用、失败、
    超时、被取消或输出为空，调用方应回退原文件，不得破坏产物。

    loss 为真时附加 --lossy=<loss>（有损强度）。stderr 全部丢弃，
    避免非 UTF-8 字节解码异常，也不占管道造成阻塞。
    """
    exe = gifsicle_path()
    if not os.path.isfile(exe):
        return False

    args = [str(exe), "-O3", "--careful"]
    if loss:
        args.append(f"--lossy={loss}")
    args += ["-o", os.fspath(dst), os.fspath(src)]

    deadline = time.monotonic() + timeout
    proc = None
    try:
        proc = subprocess.Popen(
            args,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            **NW,
        )
        while True:
            if proc.poll() is not None:
                break
            if (cancel and cancel()) or time.monotonic() > deadline:
                proc.kill()
                proc.wait()
                _check(cancel)
                return False
            time.sleep(poll)

        _check(cancel)
        return (proc.returncode == 0
                and os.path.isfile(dst)
                and os.path.getsize(dst) > 0)
    except OSError:
        if proc is not None:
            try:
                proc.kill()
                proc.wait()
            except OSError:
                pass
        return False
