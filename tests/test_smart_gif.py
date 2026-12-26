"""gifsicle 优化封装离线测试：合成 GIF 保真度 + 不可用/取消/失败分支。

用法: python -m pytest tests/test_smart_gif.py -q
"""
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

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
