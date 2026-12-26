"""gifsicle 优化封装离线测试：合成 GIF 保真度 + 不可用/取消/失败分支。

用法: python -m pytest tests/test_smart_gif.py -q
"""
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from wj5666619.common.paths import gifsicle_path
from wj5666619.media.image import smart_gif


def _make_gif(path, n=8, delay=100):
    frames = [Image.effect_noise((64, 64), 10 + i).convert("RGB") for i in range(n)]
    frames[0].save(path, save_all=True, append_images=frames[1:],
                   duration=delay, loop=0)


def _frames_ms(path):
    with Image.open(path) as im:
        n = im.n_frames
        ms = 0
        for i in range(n):
            im.seek(i)
            ms += im.info.get("duration", 0) or 0
        return n, ms


def test_check_raises_on_cancel():
    with pytest.raises(ValueError, match="已取消"):
        smart_gif._check(lambda: True)
    assert smart_gif._check(lambda: False) is None
    assert smart_gif._check(None) is None


def test_optimize_preserves_frames_and_duration():
    if not os.path.isfile(gifsicle_path()):
        pytest.skip("本机无外置 gifsicle.exe")
    with tempfile.TemporaryDirectory() as folder:
        src = Path(folder) / "in.gif"
        dst = Path(folder) / "out.gif"
        _make_gif(src)
        src_n, src_ms = _frames_ms(src)

        ok = smart_gif.optimize_gif(src, dst, loss=30, cancel=lambda: False)

        assert ok is True
        assert dst.stat().st_size > 0
        out_n, out_ms = _frames_ms(dst)
        assert out_n == src_n
        assert out_ms == src_ms


def test_missing_executable_returns_false():
    with tempfile.TemporaryDirectory() as folder:
        src = Path(folder) / "in.gif"
        dst = Path(folder) / "out.gif"
        _make_gif(src)
        with patch.object(smart_gif, "gifsicle_path",
                          return_value=os.path.join(folder, "nope.exe")):
            assert smart_gif.optimize_gif(src, dst) is False


def test_nonzero_returncode_returns_false():
    class FakeProc:
        returncode = 1

        def poll(self):
            return 0

        def wait(self):
            pass

        def kill(self):
            pass

    with tempfile.TemporaryDirectory() as folder:
        src = Path(folder) / "in.gif"
        dst = Path(folder) / "out.gif"
        _make_gif(src)
        with patch.object(smart_gif.subprocess, "Popen", return_value=FakeProc()):
            assert smart_gif.optimize_gif(src, dst) is False


def test_read_frames_and_signature():
    with tempfile.TemporaryDirectory() as folder:
        src = Path(folder) / "in.gif"
        _make_gif(src, n=6, delay=120)
        frames, delays = smart_gif._read_frames(src)
        assert len(frames) == 6
        assert delays == [120] * 6
        assert smart_gif._signature(src) == (6, 120 * 6)


def test_read_tolerates_indexerror_trailer():
    """部分 Steam 导出 GIF 尾部非标准，PIL 越界抛 IndexError 而非 EOFError，
    读取应停在已读到的帧上，不向上抛崩溃。"""
    p = Path(tempfile.mkdtemp()) / "in.gif"
    p.write_bytes(b"GIF89a")
    frames = [
        Image.new("RGBA", (8, 8), (255, 0, 0, 255)),
        Image.new("RGBA", (8, 8), (0, 255, 0, 255)),
    ]
    holder = {"i": 0}

    im = MagicMock()
    im.info = {"duration": 120}
    im.__enter__.return_value = im  # with 块内拿到的就是本 mock

    def seek(i):
        if i >= len(frames):
            raise IndexError("trailer")
        holder["i"] = i

    im.seek.side_effect = seek
    im.convert.side_effect = lambda mode: frames[holder["i"]]

    with patch.object(smart_gif.Image, "open", return_value=im):
        out, delays = smart_gif._read_frames(p)
        assert len(out) == 2
        assert delays == [120, 120]
        assert smart_gif._signature(p) == (2, 240)


def test_frame_error_zero_and_shape_mismatch():
    import numpy as np
    a = smart_gif._sample(Image.new("RGBA", (32, 32), (255, 0, 0, 255)))
    b = smart_gif._sample(Image.new("RGBA", (32, 32), (255, 0, 0, 255)))
    bad = np.zeros((80, 79, 4), dtype=np.int16)
    assert smart_gif.frame_error(a, b) == 0.0
    assert smart_gif.frame_error(a, bad) is None
    assert smart_gif.timeline_error([a]) == 0.0
    assert smart_gif.timeline_error([a, bad]) is None


def test_search_falls_back_when_gifsicle_missing():
    with tempfile.TemporaryDirectory() as folder:
        src = Path(folder) / "in.gif"
        dst = Path(folder) / "out.gif"
        _make_gif(src)
        with patch.object(smart_gif, "gifsicle_path",
                          return_value=os.path.join(folder, "nope.exe")):
            assert smart_gif.search_best(src, dst, None, cancel=lambda: False) is False
        assert dst.stat().st_size > 0
        assert smart_gif._signature(dst) == smart_gif._signature(src)


def test_search_preserves_frames_and_duration():
    if not os.path.isfile(gifsicle_path()):
        pytest.skip("本机无外置 gifsicle.exe")
    with tempfile.TemporaryDirectory() as folder:
        src = Path(folder) / "in.gif"
        dst = Path(folder) / "out.gif"
        _make_gif(src, n=8, delay=100)
        ok = smart_gif.search_best(src, dst, None, cancel=lambda: False)
        assert ok in (True, False)
        assert dst.stat().st_size > 0
        assert smart_gif._signature(dst) == smart_gif._signature(src)


def test_search_cancel_raises():
    with tempfile.TemporaryDirectory() as folder:
        src = Path(folder) / "in.gif"
        dst = Path(folder) / "out.gif"
        _make_gif(src)
        with pytest.raises(ValueError, match="已取消"):
            smart_gif.search_best(src, dst, None, cancel=lambda: True)


def test_search_error_reads_optimized_frames():
    """择优误差必须取自优化后产物：spy 记录 _read_frames 读取路径，
    除源文件外至少要对一个 optimized 产物读帧算失真。"""
    if not os.path.isfile(gifsicle_path()):
        pytest.skip("本机无外置 gifsicle.exe")
    with tempfile.TemporaryDirectory() as folder:
        src = Path(folder) / "in.gif"
        dst = Path(folder) / "out.gif"
        _make_gif(src, n=6, delay=100)
        reads = []
        orig = smart_gif._read_frames

        def spy(p):
            reads.append(str(Path(p).name))
            return orig(p)

        with patch.object(smart_gif, "_read_frames", side_effect=spy):
            smart_gif.search_best(src, dst, None, cancel=lambda: False)
        assert any(name != "in.gif" for name in reads)
