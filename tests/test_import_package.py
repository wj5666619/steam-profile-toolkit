"""网站作品包解包校验：创意工坊(5图) / 指南(1图) / 艺术(切片图)。"""

import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from PIL import Image

from wj5666619.services.web_import import unpack_workshop


def make_package(path, fmt, kind, files, title="作品", desc="简介"):
    """files: [(name, png_bytes)]；manifest 用 ZIP_STORED 与网站端一致。"""
    manifest = {
        "format": fmt, "version": 1, "kind": kind,
        "ticket": "a" * 32, "post_id": "b" * 32,
        "title": title, "author": "作者", "description": desc,
        "tags": "", "files": [name for name, _ in files],
    }
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as z:
        for name, data in files:
            z.writestr(name, data)
        z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False))


def png(size=(160, 160)):
    buf = io.BytesIO()
    Image.new("RGB", size, (120, 60, 200)).save(buf, "PNG")
    return buf.getvalue()


class ImportPackageTests(unittest.TestCase):
    def test_workshop_package(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "w.zip"
            make_package(p, "wj5666619-workshop-import", "workshop",
                         [(f"seg-{i}.png", png()) for i in range(1, 6)])
            paths, meta = unpack_workshop(p, d)
            self.assertEqual(len(paths), 5)
            self.assertEqual(meta["title"], "作品")
            self.assertTrue(all(Path(x).suffix == ".png" for x in paths))

    def test_guide_package(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "g.zip"
            make_package(p, "wj5666619-guide-import", "guide",
                         [("seg-1.gif", png())], title="Newjeans", desc="播放器文字")
            paths, meta = unpack_workshop(p, d)
            self.assertEqual(len(paths), 1)
            self.assertEqual(meta["title"], "Newjeans")
            self.assertEqual(meta["description"], "播放器文字")

    def test_art_package(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.zip"
            make_package(p, "wj5666619-art-import", "art",
                         [("seg-1.png", png()), ("seg-2.png", png())], title="玛奇玛")
            paths, meta = unpack_workshop(p, d)
            self.assertEqual(len(paths), 2)
            self.assertEqual(meta["kind"], "art")
            self.assertEqual(meta["title"], "玛奇玛")

    def test_guide_rejects_multiple_files(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "g.zip"
            make_package(p, "wj5666619-guide-import", "guide",
                         [("a.gif", png()), ("b.gif", png())])
            with self.assertRaises(ValueError):
                unpack_workshop(p, d)

    def test_mismatched_kind_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.zip"
            make_package(p, "wj5666619-guide-import", "workshop", [("a.gif", png())])
            with self.assertRaises(ValueError):
                unpack_workshop(p, d)

    def test_path_traversal_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.zip"
            make_package(p, "wj5666619-workshop-import", "workshop",
                         [("../evil.png", png())])
            with self.assertRaises(ValueError):
                unpack_workshop(p, d)


if __name__ == "__main__":
    unittest.main()
