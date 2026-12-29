import io
import os
import tempfile
import unittest
import zipfile

from PIL import Image

from wj5666619.media.image.icon_pack import AVATAR_SIZES, ICON_SIZES, pack_icons, render_icon
from wj5666619.media.image.contact_sheet import contact_sheet
from wj5666619.media.image.grid import overlay_grid
from wj5666619.media.image.sticker_outline import outline_sticker


def _solid(w, h, color=(180, 90, 40, 255)):
    return Image.new("RGBA", (w, h), color)


class IconPackTests(unittest.TestCase):
    def test_render_icon_size(self):
        im = _solid(120, 120)
        self.assertEqual(render_icon(im, 64).size, (64, 64))
        self.assertEqual(render_icon(im, 256).size, (256, 256))

    def test_pack_icons_zip(self):
        im = _solid(100, 100)
        tmp = tempfile.mkdtemp()
        zip_path = pack_icons(im, os.path.join(tmp, "icons.zip"))
        with zipfile.ZipFile(zip_path) as z:
            names = z.namelist()
            self.assertEqual(len(names), len(ICON_SIZES))
            for name in names:
                with z.open(name) as f:
                    Image.open(io.BytesIO(f.read())).verify()

    def test_avatar_pack_prefix(self):
        im = _solid(100, 100)
        tmp = tempfile.mkdtemp()
        zip_path = pack_icons(im, os.path.join(tmp, "avatars.zip"),
                              sizes=AVATAR_SIZES, prefix="avatar")
        with zipfile.ZipFile(zip_path) as z:
            names = z.namelist()
            self.assertEqual(len(names), len(AVATAR_SIZES))
            self.assertTrue(all(n.startswith("avatar_") for n in names))
            for name in names:
                with z.open(name) as f:
                    Image.open(io.BytesIO(f.read())).verify()

    def test_empty_sizes_raises(self):
        im = _solid(40, 40)
        tmp = tempfile.mkdtemp()
        with self.assertRaises(ValueError):
            pack_icons(im, os.path.join(tmp, "x.zip"), sizes=[])


class ContactSheetTests(unittest.TestCase):
    def test_grid_layout(self):
        imgs = [_solid(60, 60) for _ in range(7)]
        sheet = contact_sheet(imgs, cols=3, thumb=100, labeled=True)
        self.assertEqual(sheet.size[0], 3 * 100 + 4 * 10)
        self.assertGreaterEqual(sheet.size[1], 2 * 100)

    def test_no_label_skips_label_height(self):
        imgs = [_solid(60, 60) for _ in range(2)]
        labeled = contact_sheet(imgs, cols=2, thumb=80, labeled=True)
        plain = contact_sheet(imgs, cols=2, thumb=80, labeled=False)
        self.assertLess(plain.size[1], labeled.size[1])

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            contact_sheet([])


class OutlineTests(unittest.TestCase):
    def test_expand_canvas_size(self):
        im = _solid(100, 100)
        out = outline_sticker(im, width=10, expand_canvas=True)
        self.assertEqual(out.size, (120, 120))
        # 角落描边存在且为白色
        self.assertGreater(out.getpixel((0, 0))[3], 0)
        self.assertEqual(out.getpixel((0, 0))[:3], (255, 255, 255))

    def test_keep_canvas_size(self):
        im = _solid(100, 100)
        out = outline_sticker(im, width=10, expand_canvas=False)
        self.assertEqual(out.size, (100, 100))

    def test_custom_color(self):
        im = _solid(80, 80)
        out = outline_sticker(im, width=6, color="#e74c3c", expand_canvas=True)
        self.assertEqual(out.getpixel((0, 0))[:3], (231, 76, 60))


class GridTests(unittest.TestCase):
    def test_keeps_size(self):
        im = _solid(120, 120)
        out = overlay_grid(im, spacing=30)
        self.assertEqual(out.size, im.size)

    def test_lines_add_alpha(self):
        im = _solid(100, 100, (10, 10, 10, 255))
        out = overlay_grid(im, spacing=25, color="#ffffff", alpha=160)
        # 网格交点附近存在比底色更亮、带线条 alpha 的像素
        self.assertGreaterEqual(out.getpixel((25, 50))[3], 160)

    def test_spacing_respected(self):
        im = _solid(120, 120)
        out = overlay_grid(im, spacing=60)
        # x=60 处应有竖线，x=30 处无竖线
        self.assertNotEqual(out.getpixel((60, 0)), out.getpixel((30, 0)))


if __name__ == "__main__":
    unittest.main()
