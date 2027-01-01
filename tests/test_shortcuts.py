"""快捷键映射数据层单测：默认表、覆盖读写、冲突检测。"""

import pytest

from wj5666619.common import preference, shortcuts


@pytest.fixture
def isolated(monkeypatch, tmp_path):
    monkeypatch.setattr(
        preference, "settings_path", lambda: str(tmp_path / "settings.json"))
    return tmp_path


def test_default_sequence_when_no_override(isolated):
    for action_id, (default, _, _) in shortcuts.DEFAULTS.items():
        assert shortcuts.sequence(action_id) == default
        assert shortcuts.is_default(action_id) is True


def test_set_override_takes_effect(isolated):
    shortcuts.set_override("undo", "Ctrl+Alt+Z")
    assert shortcuts.sequence("undo") == "Ctrl+Alt+Z"
    assert shortcuts.is_default("undo") is False


def test_setting_default_value_clears_override(isolated):
    shortcuts.set_override("undo", "Ctrl+Alt+Z")
    shortcuts.set_override("undo", shortcuts.default_of("undo"))
    assert shortcuts.is_default("undo") is True
    assert shortcuts.sequence("undo") == "Ctrl+Z"


def test_clear_override_restores_default(isolated):
    shortcuts.set_override("redo", "Ctrl+R")
    shortcuts.clear_override("redo")
    assert shortcuts.is_default("redo") is True


def test_reset_all_clears_everything(isolated):
    shortcuts.set_override("undo", "Ctrl+Alt+Z")
    shortcuts.set_override("zoom_reset", "Ctrl+00")
    shortcuts.reset_all()
    for action_id in shortcuts.DEFAULTS:
        assert shortcuts.is_default(action_id) is True


def test_duplicate_detection_excludes_self(isolated):
    # 把 redo 改成与 undo 默认键相同 → 占用 undo；排除 redo 自身不算冲突。
    shortcuts.set_override("redo", shortcuts.default_of("undo"))
    assert shortcuts.duplicate_of(shortcuts.default_of("undo"), exclude_id="redo") == "undo"
    assert shortcuts.duplicate_of(shortcuts.default_of("redo"), exclude_id="redo") is None
    assert shortcuts.duplicate_of("Ctrl+Shift+F9") is None


def test_entries_complete_and_ordered(isolated):
    entries = shortcuts.entries()
    assert [e["id"] for e in entries] == list(shortcuts.DEFAULTS)
    for entry in entries:
        assert set(entry) == {"id", "group", "label", "default", "current", "overridden"}
        assert entry["current"] == entry["default"]
        assert entry["overridden"] is False


def test_unknown_id_returns_empty(isolated):
    assert shortcuts.default_of("nope") == ""
    assert shortcuts.sequence("nope") == ""
