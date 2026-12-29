import os
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from wj5666619.media.image.convert import convert_image, fit_longest
from wj5666619.media.image.watermark import add_watermark


class ConvertTools(unittest.TestCase):
    def test_fit_longest_only_shrinks_keeps_ratio(self):
        big = Image.new("RGBA", (1000, 600), "navy")
        out = fit_longest(big, 300)
        self.assertEqual(max(out.size), 300)
        self.assertAlmostEqual(out.size[0] / out.size[1], 1000 / 600, places=2)

        small = Image.new("RGBA", (100, 100), "navy")
        out = fit_longest(small, 300)
        self.assertEqual(out.size, (100, 100))  # 不放大

    def test_convert_format_and_longest(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / "src.png"
            Image.new("RGBA", (800, 500), (20, 120, 200, 255)).save(src)

            jpg = Path(folder) / "out.jpg"
            convert_image(src, jpg, fmt="jpg", longest=300, quality=90)
            with Image.open(jpg) as im:
                self.assertEqual(im.mode, "RGB")
                self.assertEqual(max(im.size), 300)

            webp = Path(folder) / "out.webp"
            convert_image(src, webp, fmt="webp", longest=0)
            with Image.open(webp) as im:
                self.assertEqual(im.size, (800, 500))

    def test_invalid_format_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder) / "src.png"
            Image.new("RGBA", (10, 10), "navy").save(src)
            with self.assertRaises(ValueError):
                convert_image(src, Path(folder) / "x.bmp", fmt="bmp")


class WatermarkTools(unittest.TestCase):
    def _source(self):
        return Image.new("RGBA", (300, 200), (220, 40, 40, 255))

    def test_empty_text_returns_copy(self):
        src = self._source()
        out = add_watermark(src, "   ")
        self.assertEqual(out.size, src.size)
        self.assertEqual(out.tobytes(), src.tobytes())

    def test_all_anchors_render(self):
        for align in ("tl", "tr", "bl", "br", "center", "tile"):
            with self.subTest(align=align):
                out = add_watermark(self._source(), "Hi", align=align,
                                    font_size=24, opacity=200)
                self.assertEqual(out.mode, "RGBA")
                self.assertEqual(out.size, (300, 200))

    def test_tile_paints_ink(self):
        out = add_watermark(self._source(), "Hi", align="tile",
                            font_size=20, color=(255, 255, 255), opacity=255)
        rgb = out.convert("RGB")
        white = any(rgb.getpixel((x, y)) == (255, 255, 255)
                    for x in range(rgb.width) for y in range(rgb.height))
        self.assertTrue(white)

    def test_zero_opacity_is_identical(self):
        src = self._source()
        out = add_watermark(src, "Hi", opacity=0)
        self.assertEqual(out.tobytes(), src.tobytes())


if __name__ == "__main__":
    unittest.main()
