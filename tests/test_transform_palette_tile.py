import unittest

from PIL import Image

from wj5666619.media.image.transform import apply_transform
from wj5666619.media.image.tile import tile_image
from wj5666619.media.image.palette import (
    extract_colors, make_swatch, hex_of, recommended_background,
)


class TransformTests(unittest.TestCase):
    def test_transpose_90_and_180(self):
        im = Image.new("RGBA", (100, 50), "navy")
        self.assertEqual(apply_transform(im, "rot90").size, (50, 100))
        self.assertEqual(apply_transform(im, "rot270").size, (50, 100))
        self.assertEqual(apply_transform(im, "rot180").size, (100, 50))
        self.assertEqual(apply_transform(im, "flip_h").size, (100, 50))
        self.assertEqual(apply_transform(im, "flip_v").size, (100, 50))

    def test_free_rotate_expands(self):
        im = Image.new("RGBA", (100, 50), "navy")
        out = apply_transform(im, "rotate", angle=90)
        self.assertEqual(out.size, (50, 100))
        wide = apply_transform(im, "rotate", angle=45)
        self.assertGreater(max(wide.size), 100)

    def test_invalid_op(self):
        with self.assertRaises(ValueError):
            apply_transform(Image.new("RGBA", (10, 10), "navy"), "spin")


class TileTests(unittest.TestCase):
    def test_tile_grid(self):
        im = Image.new("RGBA", (100, 80), "navy")
        sheet = tile_image(im, 2, 2)
        self.assertEqual(sheet.size, (200, 160))
        cropped = tile_image(im, 3, 1, target_size=(300, 100))
        self.assertEqual(cropped.size, (300, 100))

    def test_invalid_grid(self):
        with self.assertRaises(ValueError):
            tile_image(Image.new("RGBA", (10, 10), "navy"), 0, 2)


class PaletteTests(unittest.TestCase):
    def test_extract_single_color(self):
        im = Image.new("RGBA", (60, 60), (20, 120, 200, 255))
        colors = extract_colors(im, count=6)
        self.assertLessEqual(len(colors), 6)
        self.assertEqual(colors[0], (20, 120, 200))

    def test_hex_and_swatch(self):
        self.assertEqual(hex_of((20, 120, 200)), "#1478c8")
        colors = extract_colors(Image.new("RGBA", (60, 60), "navy"), count=4)
        swatch = make_swatch(colors)
        self.assertEqual(swatch.width, len(colors) * 90 + (len(colors) + 1) * 12)
        self.assertEqual(swatch.mode, "RGBA")

    def test_recommended_background(self):
        im = Image.new("RGBA", (60, 60), (20, 120, 200, 255))
        for direction in ("vertical", "horizontal", "diagonal"):
            with self.subTest(direction=direction):
                bg = recommended_background(im, size=(40, 30), direction=direction)
                self.assertEqual(bg.size, (40, 30))
                self.assertEqual(bg.mode, "RGBA")
                # 暗端与亮端都不透明
                self.assertGreater(bg.getpixel((2, 2))[3], 0)
                self.assertGreater(bg.getpixel((38, 27))[3], 0)


if __name__ == "__main__":
    unittest.main()
