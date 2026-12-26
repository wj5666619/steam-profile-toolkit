"""GIF 智能压缩：gifsicle 优化封装 + 帧间误差评估与多档网格搜索。

可离线可靠验证的部分已落地：gifsicle 调用、帧采样误差、颜色数/有损档网格
择优。手写帧块差分编码器复用 `.template_gif.GifWriter`；有损画质是否可接受
仍需真实动图素材对标体积/帧数/时长/画面，见 docs/UPSTREAM_ALIGNMENT.md。

不负责：帧调色板编排（见 template_gif.fit_files）；视频转码；不碰 ffmpeg。
调用方：jobs（待接线）
"""

import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np
from PIL import Image

from wj5666619.common.proc import NW
from wj5666619.common.paths import gifsicle_path
from .template_gif import GifWriter

# 误差采样缩略到 80×80，与上游反汇编一致。
SAMPLE_SIZE = (80, 80)
# 通道值域，用于把差分误差归一到 0..255 量级。
_SPAN = 255
# 候选 (颜色数, 有损档)；scale/fps 维度沿用既有 fit_files 兜底，不在此重搜。
COLOR_RATE = ((96, 10), (48, 7), (24, 5), (12, 3), (6, 1), (3, 1))
LOSSY_LEVELS = (0, 30, 60)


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


# ------------------------------------------------------- 帧采样与误差 ----

def _read_frames(path):
    """读帧为 RGBA 列表与逐帧时长(ms)；单帧也正常返回。"""
    frames, delays = [], []
    with Image.open(path) as im:
        i = 0
        while True:
            try:
                im.seek(i)
            except (EOFError, IndexError):
                # 部分 Steam 导出 GIF 尾部是非标准 trailer，PIL 越界时抛
                # IndexError 而不是 EOFError；能读到的帧即到此为止。
                break
            frames.append(im.convert("RGBA"))
            delays.append(max(10, int(im.info.get("duration", 100) or 100)))
            i += 1
    return frames, delays


def _signature(path):
    """GIF 帧签名：(帧数, 总时长 ms)；用于校验编码 trial 没丢帧/改时长。"""
    with Image.open(path) as im:
        n = 0
        ms = 0
        while True:
            try:
                im.seek(n)
            except (EOFError, IndexError):
                break
            ms += int(im.info.get("duration", 100) or 100)
            n += 1
        return n, ms


def _sample(image):
    """缩到 80×80 的 RGBA int16 数组，供帧间误差比较。"""
    small = image.convert("RGBA").resize(SAMPLE_SIZE)
    return np.asarray(small, dtype=np.int16)


def frame_error(a, b, span=_SPAN):
    """相邻帧误差 = span·(mean|diff| + 0.012·mean(diff²))；尺寸不符返回 None。"""
    if a.shape != b.shape:
        return None
    diff = np.abs(a.astype(np.int16) - b.astype(np.int16))
    return float(span * (diff.mean() + 0.012 * np.square(diff).mean()))


def timeline_error(samples):
    """整段相邻帧平均误差；少于 2 帧返回 0；采样尺寸不一致返回 None。"""
    if len(samples) < 2:
        return 0.0
    errs = []
    prev = samples[0]
    for cur in samples[1:]:
        e = frame_error(prev, cur)
        if e is None:
            return None
        errs.append(e)
        prev = cur
    return float(sum(errs) / len(errs))


def candidate_plans():
    """枚举 (颜色数, 有损档) 候选；先高颜色数/无损后低质量，供择优兜底。"""
    return [(colors, loss) for colors, _ in COLOR_RATE for loss in LOSSY_LEVELS]


def _encode_trial(frames, delays, colors, out_path, cancel):
    """按候选调色板写 trial GIF（画布尺寸与总时长保持不变）。"""
    with open(out_path, "wb") as f:
        writer = GifWriter(f, colors)
        for idx, im in enumerate(frames):
            if cancel and cancel():
                raise ValueError("已取消")
            writer.add(im, delays[idx])
        writer.finish()


def _rank_key(size, err, limit):
    """达标方案优先；达标内按误差从小到大，未达标按体积从小到大。"""
    ok = (not limit) or size < limit
    return (0 if ok else 1, err if ok else size)


def search_best(source, dest, limit, cancel=None, notify=None):
    """网格枚举颜色数 / 有损档，挑满足 limit 且帧间误差最小的方案写回 dest。

    保留画布尺寸与总时长；trial 丢帧/改时长、gifsicle 不可用或失败都跳过。
    全部候选都不优于原文件时回退原文件，不破坏已有产物。
    返回 True 表示写入了更优（或达标）的压缩结果。
    """
    source = Path(source)
    dest = Path(dest)
    _check(cancel)
    frames, delays = _read_frames(source)
    src_sig = _signature(source)
    base_size = source.stat().st_size
    base_err = timeline_error([_sample(im) for im in frames]) or 0.0

    best = (None, base_size, base_err)  # (path, size, error)
    with tempfile.TemporaryDirectory(dir=os.path.dirname(dest) or None) as folder:
        for colors, loss in candidate_plans():
            if cancel and cancel():
                raise ValueError("已取消")
            trial = Path(folder) / f"trial_{colors}_{loss}.gif"
            try:
                _encode_trial(frames, delays, colors, trial, cancel)
                optimized = trial.with_name("opt.gif")
                if not optimize_gif(trial, optimized, loss=loss, cancel=cancel):
                    continue
                if _signature(optimized) != src_sig:
                    continue
                size = optimized.stat().st_size
                # 误差必须取自优化后产物：调色板/有损压缩造成的失真体现在输出帧上，
                # 沿用源帧采样会让误差维度恒定、择优退化成只按体积排序。
                opt_frames, _ = _read_frames(optimized)
                err = timeline_error([_sample(im) for im in opt_frames]) or 0.0
                if best[0] is None or _rank_key(size, err, limit) < _rank_key(
                        best[1], best[2], limit):
                    best = (optimized, size, err)
            except ValueError:
                raise
            except OSError:
                continue

        if best[0] is not None:
            shutil.move(str(best[0]), str(dest))
            return True
        shutil.copyfile(source, dest)
        return False
