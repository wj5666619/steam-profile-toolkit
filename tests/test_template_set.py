"""组合包（多展柜模板一键打包）往返与校验，纯 media 层，不启 GUI。"""
import os
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from wj5666619.media.image.template import (
    ART,
    GUIDE,
    preset,
    save_bundle,
    save_set,
    load_bundle,
    read_set,
)


def _neko(path, kind, name):
    doc = preset(kind, name)
    save_bundle(path, doc, {}, Image.new("RGBA", (doc["w"], doc["h"]), "navy"))
    return path


class TemplateSetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_set_roundtrip(self):
        a = _neko(self.root / "art.neko", ART, "主展柜")
        b = _neko(self.root / "guide.neko", GUIDE, "指南")
        out = self.root / "套装.neko-set"
        save_set(out, [
            {"file": str(a), "kind": ART, "name": "主展柜"},
            {"file": str(b), "kind": GUIDE, "name": "指南"},
        ])
        manifest, folder = read_set(out)
        self.assertEqual(manifest["format"], "neko-set")
        self.assertEqual(manifest["count"], 2)
        items = manifest["items"]
        self.assertEqual([it["order"] for it in items], [0, 1])
        self.assertEqual(items[0]["kind"], ART)
        self.assertEqual(items[1]["name"], "指南")
        # 解包后的 .neko 仍可直接载入
        for it in items:
            d, assets = load_bundle(os.path.join(folder, it["file"]))
            self.assertEqual(d["kind"], it["kind"])

    def test_empty_entries_rejected(self):
        with self.assertRaises(ValueError):
            save_set(self.root / "x.zip", [])

    def test_missing_source_rejected(self):
        with self.assertRaises(ValueError):
            save_set(self.root / "x.zip", [{"file": str(self.root / "不存在.neko")}])

    def test_non_set_rejected(self):
        plain = self.root / "plain.neko"
        _neko(plain, ART, "x")
        with self.assertRaises(ValueError):
            read_set(plain)


if __name__ == "__main__":
    unittest.main()
