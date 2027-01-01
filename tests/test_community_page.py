"""社区页离线 UI 测试：列表渲染、计数更新、文件名清洗、类型选项。

不联网、不起线程；直接调页面回调喂入本地数据，验证纯 UI 填充与计数逻辑。
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from PIL import Image
from PySide6.QtWidgets import QApplication, QMessageBox, QWidget

from wj5666619.ui.pages.community_page import COMMUNITY_TYPES, CommunityPageMixin
from wj5666619.ui.pages.guide_page import GuidePageMixin
from wj5666619.media.image.template import GUIDE, preset, save_bundle
from wj5666619.services.community import client as community_client


class CommunityStub(CommunityPageMixin, QWidget):
    pass


class StudioStub(GuidePageMixin, QWidget):
    """只套用作图坊 mixin 方法；open_studio / open_editor / editors 由测试桩填。"""
    pass


def _post(**overrides):
    base = {
        "id": "p1", "type": "artwork", "title": "霓虹夜景", "cover": "", "images": [],
        "author_id": "u", "author": "en", "avatar": "", "level": 1, "body": "展示效果",
        "url": "https://example.com/neko.neko", "tags": ["夜景", "卡通"],
        "visibility": "public", "likes": 3, "favs": 2, "views": 11, "downloads": 5,
        "created_at": "",
    }
    base.update(overrides)
    return base


class CommunityPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.w = CommunityStub()
        self.page = self.w._build_community_page()
        self.w.setLayout(self.page.layout())

    def test_render_list_and_select_detail(self):
        posts = [_post(), _post(id="p2", title="第二张", type="template")]
        self.w._community_render(posts)
        self.assertEqual(self.w.community_list.count(), 2)
        self.assertEqual(self.w.community_list.currentRow(), 0)
        detail = self.w.community_detail.text()
        self.assertIn("霓虹夜景", detail)
        self.assertIn("en", detail)

    def test_toggle_updates_like_count(self):
        post = _post()
        self.w._community_render([post])
        self.w._community_on_toggle_done("like", post, True)
        self.assertEqual(post["likes"], 4)
        self.assertEqual(self.w.btn_community_like.text(), "已点赞")
        self.w._community_on_toggle_done("like", post, False)
        self.assertEqual(post["likes"], 3)
        self.assertEqual(self.w.btn_community_like.text(), "点赞")

    def test_toggle_fav_count_floored_at_zero(self):
        post = _post(favs=0)
        self.w._community_render([post])
        self.w._community_on_toggle_done("fav", post, False)
        self.assertEqual(post["favs"], 0)

    def test_download_name_cleans_title_and_extension(self):
        p = _post(title=' 夜/视:频?A*B ')
        name = CommunityStub._community_download_name(p, "https://example.com/x.neko")
        self.assertTrue(name.endswith(".neko"))
        self.assertNotIn("/", name)
        self.assertNotIn("?", name)

    def test_download_name_falls_back_neko(self):
        p = _post(url="https://example.com/noext")
        name = CommunityStub._community_download_name(p, p["url"])
        self.assertTrue(name.endswith(".neko"))

    def test_type_filter_options_match_site(self):
        self.assertEqual(self.w.community_type.count(), len(COMMUNITY_TYPES))
        self.assertEqual(self.w.community_pub_type.count(), len(COMMUNITY_TYPES) - 1)

    def test_status_hint_when_logged_out(self):
        orig = community_client.current_session
        community_client.current_session = lambda: None
        try:
            self.w._community_refresh_status()
            self.assertIn("未登录", self.w.community_status.text())
        finally:
            community_client.current_session = orig

    # -------------------------------------------------- 模板一键套用 ----
    def _make_neko(self, folder, name="t.neko"):
        p = Path(folder) / name
        save_bundle(p, preset(GUIDE, "无"), {}, Image.new("RGBA", (160, 160)))
        return str(p)

    def test_download_done_applies_neko_pack(self):
        applied = []
        self.w.apply_template_bundle = lambda p: applied.append(p) or True
        post = _post(type="template", url="https://example.com/a.neko")
        self.w._community_render([post])
        with tempfile.TemporaryDirectory() as tmp:
            dest = self._make_neko(tmp)
            with patch.object(QMessageBox, "information", lambda *a, **k: None):
                self.w._community_on_download_done(dest)
        self.assertEqual(applied, [dest])

    def test_download_done_skips_non_template(self):
        applied = []
        self.w.apply_template_bundle = lambda p: applied.append(p) or True
        post = _post(type="artwork", url="https://example.com/a.png")
        self.w._community_render([post])
        with patch.object(QMessageBox, "information", lambda *a, **k: None):
            self.w._community_on_download_done("C:/out/a.png")
        self.assertEqual(applied, [])

    def test_apply_bundle_opens_studio_and_loads(self):
        host = StudioStub()
        host.editors = {}
        opened = []
        host.open_studio = lambda: opened.append("studio")
        captured = {}

        def fake_open_editor(kind):
            captured["kind"] = kind
            editor = SimpleNamespace(
                load=lambda p: captured.setdefault("path", p))
            host.editors[kind] = editor

        host.open_editor = fake_open_editor
        with tempfile.TemporaryDirectory() as tmp:
            dest = self._make_neko(tmp)
            ok = host.apply_template_bundle(dest)
        self.assertTrue(ok)
        self.assertEqual(opened, ["studio"])
        self.assertEqual(captured["kind"], GUIDE)
        self.assertEqual(captured["path"], dest)

    def test_apply_bundle_rejects_broken_file(self):
        host = StudioStub()
        host.editors = {}
        host.open_studio = lambda: None
        host.open_editor = lambda kind: None
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "bad.neko"
            dest.write_bytes(b"not a zip")
            with patch.object(QMessageBox, "warning", lambda *a, **k: None):
                ok = host.apply_template_bundle(str(dest))
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()
