"""更新脚本生成与安装包判定的离线测试（不联网、不启动进程）。

覆盖：is_inno_setup 头部嗅探、顶替 bat 与安装包 bat 的关键标签、CRLF 换行。
用法: python -m pytest tests/test_updater_script.py -q
"""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from wj5666619.updater import script


def _write(path, data):
    with open(path, "wb") as f:
        f.write(data)


def test_is_inno_setup_detects_magic():
    tmp = tempfile.mkdtemp()
    path = os.path.join(tmp, "setup.exe")
    _write(path, b"\x00" * (64 * 1024) + script.INNO_MAGIC + b" tail")
    assert script.is_inno_setup(path) is True


def test_is_inno_setup_small_file_false():
    tmp = tempfile.mkdtemp()
    path = os.path.join(tmp, "setup.exe")
    _write(path, b"Inno Setup Setup Data"[:20])  # 不足 64KB
    assert script.is_inno_setup(path) is False


def test_is_inno_setup_absent_false():
    assert script.is_inno_setup(os.path.join(tempfile.mkdtemp(), "nope.exe")) is False


def test_is_inno_setup_random_bytes_false():
    tmp = tempfile.mkdtemp()
    path = os.path.join(tmp, "setup.exe")
    _write(path, b"".join(b"%02x" % i for i in range(100000)))
    assert script.is_inno_setup(path) is False


def _read_bat(path):
    with open(path, "rb") as f:
        return f.read()


def test_updater_script_tags_and_crlf():
    tmp = tempfile.mkdtemp()
    old = os.path.join(tmp, script.LEGACY_EXE_NAME)
    new = os.path.join(tmp, "SteamCanvas_new.exe")
    bat = os.path.join(tmp, "updater.bat")
    extra = [(os.path.join(tmp, "ffmpeg.exe"), os.path.join(tmp, "data", "bin", "ffmpeg.exe"))]
    script.write_updater_script(old, new, 12345, bat, extra_copies=extra)

    raw = _read_bat(bat)
    text = raw.decode("utf-8")
    for tag in (":wait_loop", ":wait_image_loop", ":settle", ":do_replace",
                ":restore_backup", ":cleanup_new", ":extra_0_done"):
        assert tag in text
    assert "EXTRA_SRC_0" in text and "EXTRA_DST_0" in text
    # 三重等待：等 PID、等同名镜像、再空等；新/旧名都要认
    assert "tasklist /FI \"PID eq" in text
    assert "IMAGENAME eq %NEW_IMG%" in text and "IMAGENAME eq %OLD_IMG%" in text
    assert script.CURRENT_EXE_NAME in text and script.LEGACY_EXE_NAME in text
    # 改名迁移：新名落盘，成功后清理旧名并启动新名
    assert 'set "TARGET_EXE=' + os.path.join(tmp, script.CURRENT_EXE_NAME) in text
    assert 'del "%OLD_EXE%"' in text
    assert 'start "" "%TARGET_EXE%"' in text
    # CRLF 分行，无孤立 LF
    assert raw.count(b"\r\n") >= 3
    assert raw.replace(b"\r\n", b"").count(b"\n") == 0


def test_installer_script_tags_and_crlf():
    tmp = tempfile.mkdtemp()
    setup = os.path.join(tmp, "setup.exe")
    install_dir = os.path.join(tmp, "app")
    bat = os.path.join(tmp, "installer.bat")
    updater_log = os.path.join(tmp, "updater.log")
    install_log = os.path.join(tmp, "install.log")
    script.write_installer_script(setup, install_dir, 12345, bat, updater_log, install_log)

    raw = _read_bat(bat)
    text = raw.decode("utf-8")
    for tag in (":wait_pid", ":wait_image_loop", ":settle", ":reopen"):
        assert tag in text
    assert "/VERYSILENT" in text
    assert updater_log in text and install_log in text
    # 三重等待：等 PID、等同名镜像、再空等；新/旧名都要认
    assert "tasklist /FI \"PID eq" in text
    assert "IMAGENAME eq %NEW_EXE%" in text
    assert "IMAGENAME eq %OLD_EXE%" in text
    assert script.CURRENT_EXE_NAME in text and script.LEGACY_EXE_NAME in text
    assert raw.count(b"\r\n") >= 3
    assert raw.replace(b"\r\n", b"").count(b"\n") == 0
