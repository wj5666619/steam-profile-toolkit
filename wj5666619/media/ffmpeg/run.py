"""带进度、可取消的 ffmpeg 执行。

不负责：不构造参数。
调用方：jobs"""

import subprocess
import tempfile

from wj5666619.common.proc import NW
from wj5666619.media.ffmpeg.locate import ffmpeg_path



def run_ffmpeg(args, cancel_flag=None, progress_cb=None):
    """
    执行 ffmpeg，实时读 -progress 输出；stderr 落临时文件避免管道阻塞。
    返回 (returncode, 错误文本)。cancel_flag 是 callable，返回 True 时终止进程。
    """
    cmd = [ffmpeg_path(), "-hide_banner", "-loglevel", "error",
           "-nostats", "-progress", "pipe:1"] + args
    proc = None
    with tempfile.TemporaryFile(mode="w+", encoding="utf-8", errors="replace") as errf:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=errf,
                                text=True, errors="replace", **NW)
        for line in proc.stdout:
            if cancel_flag and cancel_flag():
                proc.terminate()
                break
            if progress_cb:
                progress_cb(line.strip())
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        errf.seek(0)
        err = errf.read()
    return proc.returncode, err[-600:]




def parse_progress(line):
    """从 ffmpeg -progress 行里取 (微秒, 帧号)；非进度行返回 (None, None)。"""
    if line.startswith("out_time_us="):
        try:
            return int(line.split("=", 1)[1]), None
        except ValueError:
            pass
    if line.startswith("frame="):
        try:
            return None, int(line.split("=", 1)[1])
        except ValueError:
            pass
    return None, None
