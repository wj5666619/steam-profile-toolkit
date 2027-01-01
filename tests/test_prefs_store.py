"""偏好与文字模板持久化离线测试：损坏降级、保留其它键、原子写无残留。

通过 WJ5666619_ROOT 把 data/ 重定向到临时目录，不碰真实用户配置。
"""
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from wj5666619.common import preference, json_store
from wj5666619.common.paths import settings_path, text_template_path


class PrefsStoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self._old_root = os.environ.get("WJ5666619_ROOT")
        os.environ["WJ5666619_ROOT"] = self.tmp.name

    def tearDown(self):
        if self._old_root is None:
            os.environ.pop("WJ5666619_ROOT", None)
        else:
            os.environ["WJ5666619_ROOT"] = self._old_root
        self.tmp.cleanup()

    def test_set_pref_keeps_other_keys(self):
        preference.set_pref("manual_proxy", "127.0.0.1:7890")
        preference.set_pref("auto_update", False)
        self.assertEqual(preference.get_pref("manual_proxy"), "127.0.0.1:7890")
        self.assertEqual(preference.get_pref("auto_update"), False)
        self.assertIsNone(preference.get_pref("missing"))

    def test_corrupt_settings_falls_back_empty(self):
        path = settings_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write("{ 这不是合法 JSON")
        self.assertEqual(preference.load_prefs(), {})
        self.assertIsNone(preference.get_pref("x"))

    def test_bool_coercion(self):
        preference.set_pref("on", "true")
        self.assertTrue(preference.get_bool("on", False))
        preference.set_pref("off", "0")
        self.assertFalse(preference.get_bool("off", True))

    def test_no_tmp_left_after_write(self):
        preference.set_pref("k", "v")
        self.assertFalse(os.path.exists(settings_path() + ".tmp"))
        json_store.save_text_templates(["第一条", "第二条"])
        self.assertFalse(os.path.exists(text_template_path() + ".tmp"))

    def test_templates_roundtrip_and_corrupt(self):
        items = ["预设 A", "预设 B"]
        self.assertTrue(json_store.save_text_templates(items))
        self.assertEqual(json_store.load_text_templates(), items)
        with open(text_template_path(), "w", encoding="utf-8") as f:
            f.write("[坏")
        self.assertEqual(json_store.load_text_templates(), [])

    def test_corrupt_settings_file_content(self):
        preference.set_pref("k", "v")
        with open(settings_path(), encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["k"], "v")


if __name__ == "__main__":
    unittest.main()
