"""社区账号头像缓存离线测试：下载后统一转 PNG，非法内容不落盘。

不联网、不起浏览器；伪造 opener 返回内存图片字节。
"""
import io
import os
import sys
import tempfile
import unittest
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


if __name__ == "__main__":
    unittest.main()
