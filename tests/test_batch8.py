import unittest

from PIL import Image

from wj5666619.media.image import filters, text_style, tile


def _solid(w, h, color=(200, 60, 60, 255)):
    return Image.new("RGBA", (w, h), color)


class FilterPresetTests(unittest.TestCase):
    def test_all_presets_keep_size(self):
        im = _solid(120, 100)
        for key in filters.preset_keys():
            out = filters.apply_preset(im, key)
            self.assertEqual(out.size, im.size)
            self.assertEqual(out.mode, "RGBA")

    def test_bw_is_gray(self):
        im = _solid(80, 80, (200, 60, 60, 255))
        out = filters.apply_preset(im, "bw")
        r, g, b, _ = out.getpixel((40, 40))
        self.assertLess(max(abs(r - g), abs(g - b)), 5)

    def test_unknown_key_returns_copy(self):
        im = _solid(40, 40, (30, 120, 200, 255))
        out = filters.apply_preset(im, "nope")
        self.assertEqual(out.getpixel((20, 20)), (30, 120, 200, 255))

    def test_label_nonempty(self):
        for key in filters.preset_keys():
            self.assertTrue(filters.preset_label(key))


class SeamlessTileTests(unittest.TestCase):
    def test_keeps_size(self):
        im = Image.effect_noise((100, 90), 80).convert("RGBA")
        out = tile.seamless_tile(im)
        self.assertEqual(out.size, im.size)
        self.assertEqual(out.mode, "RGBA")

    def test_tiny_image_returns_copy(self):
        im = _solid(3, 3)
        out = tile.seamless_tile(im)
        self.assertEqual(out.size, im.size)

    def test_tile_image_grid(self):
        im = _solid(20, 20, (255, 255, 255, 255))
        sheet = tile.tile_image(im, 3, 2)
        self.assertEqual(sheet.size, (60, 40))


class TextStyleTests(unittest.TestCase):
    def test_plain_render(self):
        out = text_style.render_styled(["Hi"], {"width": 200, "height": 80})
        self.assertEqual(out.size, (200, 80))

    def test_shadow_glow_gradient(self):
        out = text_style.render_styled(["Hello", "世界"], {
            "width": 300, "height": 120,
            "gradient": [(255, 120, 120), (120, 120, 255)],
            "shadow": {"color": (0, 0, 0, 200), "dx": 2, "dy": 2, "blur": 2},
            "glow": {"color": (120, 200, 255, 160), "radius": 4},
        })
        self.assertEqual(out.size, (300, 120))

    def test_outline(self):
        out = text_style.render_styled(["Abc"], {
            "width": 200, "height": 80, "color": (255, 255, 255, 255),
            "outline": ((0, 0, 0, 255), 3),
        })
        self.assertEqual(out.size, (200, 80))


if __name__ == "__main__":
    unittest.main()
