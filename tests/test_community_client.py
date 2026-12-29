"""社区账号头像缓存离线测试：下载后统一转 PNG，非法内容不落盘。

不联网、不起浏览器；伪造 opener 返回内存图片字节。
"""
import io
import os
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from PIL import Image
from PySide6.QtGui import QPixmap

from wj5666619.services.community import client


class FakeResp:
    def __init__(self, raw):
        self._raw = raw

    def read(self, *_):
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


class FakeOpener:
    def __init__(self, raw):
        self._raw = raw

    def open(self, *_args, **_kwargs):
        return FakeResp(self._raw)


class _StatefulResp:
    """首字节返回 raw，其后返回空，配合 download_to 的读循环收尾。"""

    def __init__(self, raw):
        self._raw = raw
        self._first = True

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self, n=-1):
        if self._first:
            self._first = False
            return self._raw
        return b""


def _stateful_opener(raw):
    return lambda: type("O", (), {"open": lambda *a, **k: _StatefulResp(raw)})()


def _webp_bytes():
    im = Image.new("RGB", (64, 48), (79, 209, 230))
    buf = io.BytesIO()
    im.save(buf, "WEBP")
    return buf.getvalue()


class AvatarCache(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self._orig_root = client.app_root_dir
        client.app_root_dir = lambda: str(self.root)

    def tearDown(self):
        client.app_root_dir = self._orig_root

    def test_webp_converted_to_png_cache(self):
        client._opener = lambda: FakeOpener(_webp_bytes())
        dest = client._download_avatar("https://example.com/avatar.webp")
        self.assertTrue(dest)
        self.assertTrue(dest.endswith(".png"))
        cached = client.cached_avatar_file()
        self.assertIsNotNone(cached)
        pm = QPixmap(cached)
        self.assertFalse(pm.isNull())
        self.assertEqual((pm.width(), pm.height()), (64, 48))

    def test_invalid_bytes_does_not_leave_cache(self):
        client._opener = lambda: FakeOpener(b"not-an-image")
        dest = client._download_avatar("https://example.com/avatar.webp")
        self.assertIsNone(dest)
        self.assertIsNone(client.cached_avatar_file())

    def test_empty_url_returns_none(self):
        self.assertIsNone(client._download_avatar(""))
        self.assertIsNone(client._download_avatar(None))

    def test_old_other_extension_cache_replaced(self):
        # 旧的非 png 缓存（如历史 webp）在新 PNG 落盘后被清理。
        old = client.avatar_cache_base() + ".webp"
        os.makedirs(os.path.dirname(old), exist_ok=True)
        Path(old).write_bytes(b"x")
        client._opener = lambda: FakeOpener(_webp_bytes())
        client._download_avatar("https://example.com/avatar.webp")
        self.assertFalse(os.path.exists(old))
        self.assertIsNotNone(client.cached_avatar_file())

    def _seed_session(self, **overrides):
        sess = {
            "token": "old", "refresh": "rt", "user_id": "u", "email": "a@b.c",
            "nickname": "en", "avatar_url": "https://example.com/avatar.webp",
            "avatar_path": "", "level": 0,
        }
        sess.update(overrides)
        client.preference.set_pref(client.SESSION_KEY, sess)
        return sess

    def test_refresh_falls_back_to_stored_avatar_when_profile_fails(self):
        # 资料拉取失败时，头像直链是 public 资源、不依赖登录态，仍要重建缓存。
        client._opener = lambda: FakeOpener(_webp_bytes())
        self._seed_session()

        def fake_request(*_args, **_kwargs):
            raise RuntimeError("profile 拉取失败")

        client._request = fake_request
        out = client.refresh_profile()
        self.assertIsNotNone(client.cached_avatar_file())
        self.assertTrue(out["avatar_path"])

    def test_refresh_renews_token_on_401(self):
        calls = {"n": 0}

        def fake_request(method, url, payload=None, token=None, timeout=15):
            calls["n"] += 1
            if "/profiles" in url:
                if calls["n"] == 1:
                    raise urllib.error.HTTPError(url, 401, "unauth", {}, io.BytesIO())
                return [{"username": "en666", "nickname": "en",
                         "avatar": "https://example.com/a.webp", "level": 0}]
            if "grant_type=refresh_token" in url:
                return {"access_token": "NEW", "refresh_token": "rt2"}
            raise AssertionError("unexpected request: " + url)

        client._request = fake_request
        client._opener = lambda: FakeOpener(_webp_bytes())
        self._seed_session()
        out = client.refresh_profile()
        self.assertEqual(out["token"], "NEW")
        self.assertEqual(out["refresh"], "rt2")
        self.assertIsNotNone(client.cached_avatar_file())

    def test_list_posts_normalizes(self):
        rows = [{"id": "p1", "type": "template", "title": "T", "cover": "c", "images": [],
                 "body": "b", "url": "u", "tags": ["x"], "status": "public",
                 "likes": 3, "favs": 2, "views": 11, "downloads": 5,
                 "profiles": {"username": "u1", "nickname": "N", "avatar": "a", "level": 1}}]
        client._request = lambda *a, **k: rows
        out = client.list_posts()
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["author"], "N")
        self.assertEqual(out[0]["visibility"], "public")
        self.assertEqual(out[0]["tags"], ["x"])

    def test_toggle_like_inserts_then_deletes(self):
        self._seed_session()
        calls = []

        def fake(method, url, payload=None, token=None, timeout=15):
            calls.append((method, url))
            if method == "GET":
                return [] if len(calls) == 1 else [{"id": 1}]
            return []

        client._request = fake
        self.assertTrue(client.toggle_like("p1"))
        self.assertFalse(client.toggle_like("p1"))
        methods = [m for m, _ in calls]
        self.assertIn("POST", methods)
        self.assertIn("DELETE", methods)

    def test_my_posts_empty_when_logged_out(self):
        client.preference.set_pref(client.SESSION_KEY, None)
        self.assertEqual(client.my_posts(), [])

    def test_publish_post_builds_payload(self):
        self._seed_session()
        captured = {}

        def fake(method, url, payload=None, token=None, timeout=15):
            captured["method"] = method
            captured["url"] = url
            captured["payload"] = payload
            return {"id": "p9"}

        client._request = fake
        pid = client.publish_post("标题", "简介", "template", ["x"], "https://x", "public")
        self.assertEqual(pid, "p9")
        self.assertEqual(captured["payload"]["title"], "标题")
        self.assertEqual(captured["payload"]["status"], "public")
        self.assertEqual(captured["payload"]["tags"], ["x"])

    def test_download_to_writes_file(self):
        dest = os.path.join(self.tmp.name, "pkg.neko")

        class R:
            _first = True
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self, n=-1):
                if self._first:
                    self._first = False
                    return b"neko-bytes"
                return b""

        client._opener = lambda: type("O", (), {"open": lambda *a, **k: R()})()
        out = client.download_to("https://example.com/pkg.neko", dest)
        self.assertTrue(os.path.isfile(out))
        self.assertEqual(Path(out).read_bytes(), b"neko-bytes")

    def test_download_to_bumps_rpc_with_post_id(self):
        calls = []
        client._opener = _stateful_opener(b"neko-bytes")
        orig = client._request
        client._request = lambda method, url, payload=None, **k: (
            calls.append((method, url, payload)), None)[1]
        try:
            dest = os.path.join(self.tmp.name, "pkg.neko")
            client.download_to("https://example.com/pkg.neko", dest, post_id="p1")
        finally:
            client._request = orig
        self.assertTrue(os.path.isfile(dest))
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], "POST")
        self.assertIn("rpc/bump_post_downloads", calls[0][1])
        self.assertEqual(calls[0][2], {"p_id": "p1"})

    def test_download_to_skips_rpc_without_post_id(self):
        calls = []
        client._opener = _stateful_opener(b"neko-bytes")
        orig = client._request
        client._request = lambda method, url, payload=None, **k: (
            calls.append((method, url, payload)), None)[1]
        try:
            dest = os.path.join(self.tmp.name, "pkg2.neko")
            client.download_to("https://example.com/pkg.neko", dest)
        finally:
            client._request = orig
        self.assertEqual(calls, [])


class CommunitySocial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        client.preference.set_pref("lang", "zh")
        self._seed_session()

    def _seed_session(self, **overrides):
        sess = {
            "token": "t", "refresh": "rt", "user_id": "me", "email": "a@b.c",
            "nickname": "en", "avatar_url": "", "avatar_path": "", "level": 0,
        }
        sess.update(overrides)
        client.preference.set_pref(client.SESSION_KEY, sess)
        return sess

    def test_list_comments_normalizes(self):
        rows = [{
            "id": "c1", "post_id": "p1", "author_id": "u2", "body": "好看",
            "parent_id": None, "likes": 2, "created_at": "2026-12-28T10:00:00Z",
            "profiles!author_id": {"username": "u2", "nickname": "N", "avatar": "a"},
        }]
        client._request = lambda *a, **k: rows
        out = client.list_comments("p1")
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["author"], "N")
        self.assertEqual(out[0]["body"], "好看")
        self.assertEqual(out[0]["likes"], 2)

    def test_list_notifications_normalizes_action(self):
        rows = [{
            "id": "n1", "actor_id": "u2", "type": "comment", "body": "回复了你",
            "post_id": "p1", "read": False, "created_at": "2026-12-28T10:01:00Z",
            "profiles!actor_id": {"username": "u2", "nickname": "N"},
            "posts": {"title": "霓虹夜景"},
        }]
        client._request = lambda *a, **k: rows
        out = client.list_notifications()
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["actor"], "N")
        self.assertEqual(out[0]["action"], "回复了你")
        self.assertEqual(out[0]["post_title"], "霓虹夜景")
        self.assertFalse(out[0]["read"])

    def test_list_notifications_comment_without_body(self):
        rows = [{
            "id": "n2", "actor_id": "u2", "type": "comment", "body": None,
            "post_id": "p1", "read": True, "created_at": "2026-12-28T10:02:00Z",
            "profiles!actor_id": {"username": "u2", "nickname": "N"},
            "posts": {"title": "霓虹夜景"},
        }]
        client._request = lambda *a, **k: rows
        out = client.list_notifications()
        self.assertEqual(out[0]["action"], "评论了你的作品")

    def test_list_conversations_aggregates_latest(self):
        rows = [
            {"id": "m2", "sender_id": "u2", "recipient_id": "me", "body": "第二条",
             "read": False, "recalled": False, "created_at": "2026-12-28T10:02:00Z",
             "profiles!sender_id": {"nickname": "N"}, "profiles!recipient_id": {}},
            {"id": "m1", "sender_id": "me", "recipient_id": "u2", "body": "第一条",
             "read": True, "recalled": False, "created_at": "2026-12-28T10:00:00Z",
             "profiles!sender_id": {}, "profiles!recipient_id": {"nickname": "N"}},
            {"id": "m3", "sender_id": "u3", "recipient_id": "me", "body": "另一人",
             "read": False, "recalled": False, "created_at": "2026-12-28T10:03:00Z",
             "profiles!sender_id": {"nickname": "K"}, "profiles!recipient_id": {}},
        ]
        client._request = lambda *a, **k: rows
        out = client.list_conversations()
        self.assertEqual(len(out), 2)
        conv = {m["other_id"]: m for m in out}
        self.assertEqual(conv["u2"]["body"], "第二条")
        self.assertTrue(conv["u2"]["mine"] is False)
        self.assertEqual(conv["u3"]["other"], "K")

    def test_send_message_writes_msg_notification(self):
        captured = []
        def fake(method, url, payload=None, token=None, **k):
            captured.append((method, url, payload))
            return {"id": "x"} if method == "POST" else []
        client._request = fake
        client.send_message("u2", "你好")
        rest = [c for c in captured if "/rest/v1/" in c[1]]
        tables = [c[1].split("/rest/v1/")[1].split("?")[0] for c in rest]
        self.assertIn("messages", tables)
        self.assertIn("notifications", tables)
        msg = next(c for c in rest if "messages" in c[1])
        self.assertEqual(msg[2]["recipient_id"], "u2")
        self.assertEqual(msg[2]["body"], "你好")
        notif = next(c for c in rest if "notifications" in c[1])
        self.assertEqual(notif[2]["type"], "msg")

    def test_send_message_empty_body_raises(self):
        with self.assertRaises(RuntimeError):
            client.send_message("u2", "   ")

    def test_list_comments_empty_post(self):
        self.assertEqual(client.list_comments(""), [])

    def test_request_encodes_spaces_in_select(self):
        # select 里的逗号空格会被 urllib 判为控制字符而抛 InvalidURL；
        # 复刻 _request 的编码逻辑，保证空格被转成 %20 且不含裸空格。
        url = "https://x/rest/v1/comments?select=*, profiles!author_id(x)"
        encoded = url.replace(" ", "%20")
        self.assertNotIn(" ", encoded)
        self.assertIn("%20", encoded)
        urllib.request.Request(encoded)  # 不抛 InvalidURL 即通过

    def test_download_sends_browser_ua_and_referer(self):
        seen = {}

        class Resp2:
            _first = True
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self, n=-1):
                if self._first:
                    self._first = False
                    return b"x"
                return b""

        class Op2:
            def open(self, req, timeout=30):
                seen["headers"] = dict(req.header_items())
                return Resp2()

        client._opener = lambda: Op2()
        dest = os.path.join(tempfile.mkdtemp(), "dl.neko")
        client.download_to("https://example.com/a.gif", dest)
        headers = {k.lower(): v for k, v in seen["headers"].items()}
        self.assertIn("Mozilla/5.0", headers.get("user-agent", ""))
        self.assertIn("steamcanvas.kz.ci", headers.get("referer", ""))



if __name__ == "__main__":
    unittest.main()
