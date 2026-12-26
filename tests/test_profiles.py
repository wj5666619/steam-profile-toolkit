"""profiles 文件层离线测试：目录分流 / 参数套用 / 凭证读写 / 识别 / 清理语义。

替身 options 与 driver，隔离临时目录；不启动浏览器、不联网。
用法: python -m pytest tests/test_profiles.py -q
"""
import json
import os
import sys
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from wj5666619.services.workshop import profiles


class FakeOptions:
    def __init__(self):
        self.args = []
        self.prefs = None

    def add_argument(self, arg):
        self.args.append(arg)

    def add_experimental_option(self, key, value):
        self.prefs = value


class FakeDriver:
    def __init__(self, result):
        self._result = result

    def execute_script(self, _js):
        return self._result


@pytest.fixture
def isolated_root(monkeypatch):
    with tempfile.TemporaryDirectory() as folder:
        monkeypatch.setattr(profiles, "steam_browser_root", lambda: __import__("pathlib").Path(folder))
        yield folder


def test_directory_split(isolated_root):
    assert profiles.directory("chrome").name == "Chrome"
    assert profiles.directory("edge").name == "Edge"
    with pytest.raises(RuntimeError):
        profiles.directory("firefox")


def test_configure_applies_options(isolated_root):
    folder = profiles.directory("chrome")
    opt = FakeOptions()
    profiles.configure(opt, folder)
    assert any(a.startswith(f"--user-data-dir={folder}") for a in opt.args)
    assert "--profile-directory=Default" in opt.args
    assert opt.prefs == {
        "credentials_enable_service": False,
        "profile.password_manager_enabled": False,
        "autofill.profile_enabled": False,
    }


def test_save_and_account_roundtrip(isolated_root):
    folder = profiles.directory("chrome")
    profiles.save(folder, {"id": "76561198000000000", "name": "测试昵称"})
    info = profiles.account("chrome")
    assert info == {"id": "76561198000000000", "name": "测试昵称"}


def test_account_invalid_or_missing(isolated_root):
    assert profiles.account("chrome") is None
    folder = profiles.directory("chrome")
    folder.mkdir(parents=True)
    (folder / profiles._ACCOUNT_FILE).write_text("{not json", encoding="utf8")
    assert profiles.account("chrome") is None
    (folder / profiles._ACCOUNT_FILE).write_text(
        json.dumps({"id": "123", "name": "x"}), encoding="utf8")
    assert profiles.account("chrome") is None


def test_identify():
    drv = FakeDriver(["76561198000000000", "  昵称  "])
    assert profiles.identify(drv) == {"id": "76561198000000000", "name": "昵称"}
    assert profiles.identify(FakeDriver(None)) is None
    assert profiles.identify(FakeDriver(["not-a-steamid", "x"])) is None


def test_discard_unconfirmed_keeps_saved(isolated_root):
    folder = profiles.directory("chrome")
    profiles.save(folder, {"id": "76561198000000000", "name": "n"})
    profiles.discard_unconfirmed(folder)
    assert folder.exists()
    assert profiles.account("chrome") is not None

    fresh = profiles.directory("edge")
    fresh.mkdir(parents=True)
    (fresh / profiles._OWNER_MARK).touch()
    profiles.discard_unconfirmed(fresh)
    assert not fresh.exists()


def test_trim_clears_cache_keeps_identity(isolated_root):
    folder = profiles.directory("chrome")
    profiles.save(folder, {"id": "76561198000000000", "name": "n"})
    cache = folder / "Default" / "Cache"
    cache.mkdir(parents=True)
    (cache / "junk.tmp").write_bytes(b"x")
    (folder / profiles._DEVTOOLS_PORT_FILE).write_text("3472\n/devtools/browser/x\n", encoding="utf8")
    profiles.trim(folder)
    assert not cache.exists()
    assert not (folder / profiles._DEVTOOLS_PORT_FILE).exists()
    assert (folder / profiles._ACCOUNT_FILE).exists()


def test_exclusive_lock_reentrance(isolated_root):
    with profiles.exclusive("chrome") as f1:
        with pytest.raises(RuntimeError):
            with profiles.exclusive("chrome"):
                pass
    # 锁释放后可再次进入
    with profiles.exclusive("chrome"):
        pass
