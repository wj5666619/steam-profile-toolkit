"""主页截图任务离线测试：链接校验、编排与 mock 浏览器交互。"""
import base64
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from wj5666619.jobs.profile_capture import ProfileCaptureJob, public_profile
from wj5666619.media.ffmpeg.profile_recording import Recording


def test_public_profile_normalizes():
    assert public_profile("https://steamcommunity.com/id/EN54188/") == \
        "https://steamcommunity.com/id/EN54188"
    assert public_profile("profiles/76561199528671569") == \
        "https://steamcommunity.com/profiles/76561199528671569"
    assert public_profile("steamcommunity.com/id/EN54188") == \
        "https://steamcommunity.com/id/EN54188"
    assert public_profile("id/EN54188") == "https://steamcommunity.com/id/EN54188"
    assert public_profile("76561199528671569") == \
        "https://steamcommunity.com/profiles/76561199528671569"


def test_public_profile_rejects_invalid():
    assert public_profile("") is None
    assert public_profile("https://steamcommunity.com/settings") is None
    assert public_profile("https://steamcommunity.com/id/abc!") is None
    assert public_profile("https://example.com/id/EN54188") is None
    assert public_profile("7656119952867156") is None
    assert public_profile("765611995286715690") is None


def _mock_driver():
    driver = Mock()
    shot = base64.b64encode(b"png-bytes").decode()
    driver.execute_cdp_cmd.return_value = {"data": shot}
    return driver


def test_init_normalizes_url_and_recording():
    job = ProfileCaptureJob("Chrome", "out.png", url="id/EN54188",
                            recording=Recording(seconds=5, fps=8))
    assert job.url == "https://steamcommunity.com/id/EN54188"
    assert job.recording.seconds == 5
    assert job.recording.fps == 8
    assert job.full is True


def test_static_capture_writes_png():
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "shot.png"
        job = ProfileCaptureJob("Chrome", str(out))
        job._driver = _mock_driver()
        job._capture_static(job._driver)
        assert out.read_bytes() == b"png-bytes"


def test_record_encodes_gif():
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "anim.gif"
        job = ProfileCaptureJob("Chrome", str(out), recording=Recording(seconds=1, fps=2))
        job._driver = _mock_driver()
        with patch("wj5666619.jobs.profile_capture.run_ffmpeg",
                   return_value=(0, "")) as run:
            job._record(job._driver, job.recording)
        assert run.called
        args = run.call_args.args[0]
        assert str(out) in args
        input_idx = args.index("-i") + 1
        assert "%04d" in args[input_idx] and "*" not in args[input_idx]
        # 两帧 → 两次 captureScreenshot
        assert job._driver.execute_cdp_cmd.call_count == 2


def test_cancel_raises():
    job = ProfileCaptureJob("Chrome", "out.gif", recording=Recording(seconds=1, fps=2))
    job.cancel()
    try:
        job._record(job._driver, job.recording)
        raise AssertionError("应当抛已取消")
    except RuntimeError as e:
        assert "已取消" in str(e)
