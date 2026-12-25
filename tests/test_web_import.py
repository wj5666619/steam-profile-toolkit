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
