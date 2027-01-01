"""主页快照离线测试：槽位快照构造、规整、存取与删除。"""
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from wj5666619.services.workshop import profile_preset
from wj5666619.services.workshop import showcase


def _slot(slot, pfid, appid=None, ctype=None):
    data = {"slot": slot}
    if pfid is not None:
        data["publishedfileid"] = str(pfid)
    if appid is not None:
        data["appid"] = appid
    if ctype is not None:
        data["customization_type"] = ctype
    return json.dumps(data)


def _record(pfid, appid="480", ctype=12):
    return {"type": ctype, "appid": str(appid), "pfid": str(pfid), "purchaseid": "0"}


def test_build_snapshot_collects_occupied_slots():
    identity = {"id": "76561199528671569", "name": "EN54188"}
    slotjsons = [
        _slot(0, "111", appid="480", ctype=12),
        _slot(2, "222", appid="480", ctype=12),
        _slot(1, None),
        "not-json",
    ]
    snap = profile_preset.build_snapshot(identity, slotjsons, name="我的主页")
    assert snap["steamid"] == "76561199528671569"
    assert snap["steam_name"] == "EN54188"
    assert snap["name"] == "我的主页"
    # 空槽 / 非法 JSON 不计入；槽位按号排序，保留回挂要素
    assert snap["slots"] == {
        "0": _record("111"), "2": _record("222"),
    }
    assert snap["captured_at"]


def test_build_snapshot_default_name_and_empty_identity():
    snap = profile_preset.build_snapshot(None, [_slot(3, "999")])
    assert snap["steamid"] == ""
    assert snap["steam_name"] == ""
    assert snap["name"].startswith("主页快照")
    assert snap["slots"]["3"]["pfid"] == "999"


def test_normalize_rejects_bad():
    assert profile_preset.normalize_preset(None) is None
    assert profile_preset.normalize_preset({"slots": "x"}) is None
    # 旧版字符串槽位兼容：ID 字符串 → 记录
    legacy = profile_preset.normalize_preset({"slots": {"0": "123"}})
    assert legacy["slots"]["0"]["pfid"] == "123"
    good = profile_preset.normalize_preset({"slots": {"0": _record("1")}, "name": "x"})
    assert good["slots"] == {"0": _record("1")}


def test_add_get_remove_roundtrip():
    with tempfile.TemporaryDirectory() as folder:
        tmp_path = Path(folder) / "presets.json"
        with patch.object(profile_preset, "preset_path", lambda: str(tmp_path)):
            assert profile_preset.load_presets() == []
            snap = profile_preset.add_preset(
                profile_preset.build_snapshot({"id": "1", "name": "n"},
                                             [_slot(0, "123")]))
            assert snap is not None
            assert profile_preset.get_preset(snap["id"])["slots"]["0"]["pfid"] == "123"
            assert len(profile_preset.load_presets()) == 1
            assert profile_preset.remove_preset(snap["id"]) is True
            assert profile_preset.load_presets() == []


def test_load_corrupt_returns_empty():
    with tempfile.TemporaryDirectory() as folder:
        tmp_path = Path(folder) / "presets.json"
        tmp_path.write_text("{broken", encoding="utf-8")
        with patch.object(profile_preset, "preset_path", lambda: str(tmp_path)):
            assert profile_preset.load_presets() == []


def test_restore_params_preserve_snapshot_record():
    snap = profile_preset.build_snapshot({"id": "x", "name": "n"}, [
        json.dumps({"slot": 0, "publishedfileid": "111",
                    "appid": "480", "customization_type": 12}),
        json.dumps({"slot": 3, "publishedfileid": "999",
                    "appid": "781810", "customization_type": 13}),
    ])
    for slot, rec in snap["slots"].items():
        params = showcase.build_config(
            rec["type"] or showcase.DEFAULT_SHOWCASE_TYPE,
            rec["purchaseid"], int(slot), rec["appid"], rec["pfid"], "sid")
        assert params["slot"] == str(slot)
        assert params["publishedfileid"] == rec["pfid"]
        assert params["appid"] == rec["appid"]
        assert params["sessionid"] == "sid"
    # 端点按主页 URL 拼接，与 manager.js 一致
    assert showcase.endpoint("/profiles/76561199528671569/").endswith(
        showcase.ENDPOINT)
