"""更新守护与事务编排离线测试：mock tasklist 解析、补丁选择与分流。"""
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from wj5666619.updater import guard, transaction


def _tasklist_output(rows):
    header = '"Image Name","PID","Session Name","Mem Usage"'
    body = "\n".join(f'"{name}","{pid}",' for name, pid in rows)
    return header + "\n" + body


def test_running_images_parses_csv():
    out = Mock(stdout=_tasklist_output([("SteamCanvas.exe", "1234"), ("other.exe", "9")]))
    with patch.object(guard.subprocess, "run", return_value=out):
        names = guard.running_images("SteamCanvas.exe")
    assert names == {"steamcanvas.exe"}


def test_is_running_matches_image():
    out = Mock(stdout=_tasklist_output([("SteamCanvas.exe", "1234")]))
    with patch.object(guard.subprocess, "run", return_value=out):
        assert guard.is_running("SteamCanvas.exe") is True
        assert guard.is_running("missing.exe") is False


def test_wait_for_exit_completes_when_gone():
    gone = Mock(stdout=_tasklist_output([]))
    with patch.object(guard.subprocess, "run", return_value=gone):
        assert guard.wait_for_exit("SteamCanvas.exe", pid=1234, timeout=1) is True


def test_select_patch_matches_local_sha():
    patches = [
        {"from_sha256": "aaa", "sha256": "bbb", "size": 1},
        {"from_sha256": "ccc", "sha256": "ddd", "size": 2},
    ]
    picked = transaction.select_patch("CCC", patches)
    assert picked["sha256"] == "ddd"
    assert transaction.select_patch("zzz", patches) is None


def test_install_kind_from_magic():
    with tempfile.TemporaryDirectory() as tmp:
        setup = Path(tmp) / "setup.exe"
        setup.write_bytes(b"\x00" * (64 * 1024) + b"Inno Setup Setup Data")
        assert transaction.install_kind(str(setup)) == "inno"
        exe = Path(tmp) / "app.exe"
        exe.write_bytes(b"pe")
        assert transaction.install_kind(str(exe)) == "exe"
