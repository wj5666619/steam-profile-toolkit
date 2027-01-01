import unittest
from urllib.parse import urlencode

from wj5666619.services.web_import import parse_link, LOCAL


class WebImportTests(unittest.TestCase):
    def test_media(self):
        for kind in ("jpg", "webm", "mp4"):
            url = (
                "https://shared.akamai.steamstatic.com/community_assets/images/items/774171/sample."
                + kind
            )
            link = "wj5666619://crop?" + urlencode({"appid": 774171, "url": url})
            self.assertEqual(parse_link(link), (url, kind))
        url = "https://community.fastly.steamstatic.com/economy/image/" + "x" * 70
        self.assertEqual(parse_link("wj5666619://crop?url=" + url), (url, "image"))

    def test_local_template(self):
        ticket = "a" * 32
        self.assertEqual(
            parse_link("wj5666619://template?ticket=" + ticket),
            (LOCAL + ticket, "wj5666619"),
        )

    def test_workshop_import(self):
        ticket = "b" * 32
        for base in ("http://127.0.0.1:5173", "https://github.com/wj5666619"):
            link = "wj5666619://import?" + urlencode({
                "ticket": ticket, "kind": "workshop", "base": base,
            })
            self.assertEqual(
                parse_link(link),
                (base.rstrip("/") + "/api/import-package/" + ticket + ".zip",
                 "workshop"),
            )

    def test_guide_import(self):
        ticket = "d" * 32
        for base in ("http://127.0.0.1:8135", "https://github.com/wj5666619"):
            link = "wj5666619://import?" + urlencode({
                "ticket": ticket, "kind": "guide", "base": base,
            })
            self.assertEqual(
                parse_link(link),
                (base.rstrip("/") + "/api/import-package/" + ticket + ".zip",
                 "guide"),
            )

    def test_art_import(self):
        ticket = "f" * 32
        for base in ("http://127.0.0.1:5173", "https://github.com/wj5666619"):
            link = "wj5666619://import?" + urlencode({
                "ticket": ticket, "kind": "art", "base": base,
            })
            self.assertEqual(
                parse_link(link),
                (base.rstrip("/") + "/api/import-package/" + ticket + ".zip",
                 "art"),
            )

    def test_unsupported_sources(self):
        bad_imports = [
            "import?" + urlencode({
                "ticket": "c" * 32, "kind": "workshop",
                "base": "http://example.com",
            }),
            "import?" + urlencode({
                "ticket": "c" * 32, "kind": "workshop",
                "base": "http://127.0.0.1:9999",
            }),
        ]
        for link in (
            "crop?url=file:///foo",
            "template?ticket=../test",
            "template?url=https://example.com/a.neko",
            "crop?url=https://example.com/a.jpg",
            "crop?appid=1&url=https://shared.akamai.steamstatic.com/community_assets/images/items/2/a.jpg",
            *bad_imports,
        ):
            with self.assertRaises(ValueError):
                parse_link("wj5666619://" + link)

    def test_malformed_links(self):
        good = "c" * 32
        cases = [
            # scheme 错误
            "http://127.0.0.1:5173/template?ticket=" + good,
            # fragment 非空
            "wj5666619://template?ticket=" + good + "#frag",
            # 参数重复（同一键出现两次）
            "wj5666619://import?" + urlencode(
                {"ticket": good, "kind": "workshop", "base": "https://a.com"}
            ) + "&ticket=" + good,
            # 非法 kind
            "wj5666619://import?" + urlencode(
                {"ticket": good, "kind": "shop", "base": "https://a.com"}),
            # ticket 非十六进制
            "wj5666619://import?" + urlencode(
                {"ticket": "z" * 32, "kind": "workshop", "base": "https://a.com"}),
            # 缺 base
            "wj5666619://import?" + urlencode({"ticket": good, "kind": "workshop"}),
        ]
        for link in cases:
            with self.assertRaises(ValueError):
                parse_link(link)

        # 超长链接
        with self.assertRaises(ValueError):
            parse_link("wj5666619://crop?url=" + "a" * 4100)
        # 含控制字符
        with self.assertRaises(ValueError):
            parse_link("wj5666619://crop?url=http://x\t")
