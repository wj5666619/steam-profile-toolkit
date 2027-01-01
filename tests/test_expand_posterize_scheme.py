import unittest

from PIL import Image

from wj5666619.media.image.expand import expand
from wj5666619.media.image.posterize import posterize, threshold
from wj5666619.media.image.scheme import scheme_colors


def _solid(w, h, color=(180, 90, 40, 255)):
    return Image.new("RGBA", (w, h), color)


class ExpandTests(unittest.TestCase):
    def test_individual_margins(self):
        im = _solid(40, 30)
        out = expand(im, top=5, right=8, bottom=3, left=2)
        self.assertEqual(out.size, (40 + 2 + 8, 30 + 5 + 3))
        # 原图贴在 (2,5)
        self.assertEqual(out.getpixel((2, 5)), (180, 90, 40, 255))

    def test_margin_uniform(self):
        im = _solid(20, 20)
        out = expand(im, margin=10)
        self.assertEqual(out.size, (40, 40))

    def test_background_color(self):
        im = _solid(20, 20, (10, 10, 10, 255))
        out = expand(im, margin=6, color=(255, 255, 255))
        self.assertEqual(out.getpixel((0, 0))[:3], (255, 255, 255))

    def test_zero_margin_returns_copy(self):
        im = _solid(16, 16)
        out = expand(im)
        self.assertEqual(out.size, im.size)
        self.assertIsNot(out, im)


class PosterizeTests(unittest.TestCase):
    def test_keeps_size_and_alpha(self):
        im = _solid(32, 24, (60, 120, 200, 128))
        out = posterize(im, levels=4)
        self.assertEqual(out.size, (32, 24))
        self.assertEqual(out.getpixel((16, 12))[3], 128)

    def test_posterize_reduces_colors(self):
        im = Image.effect_noise((40, 40), 60).convert("RGBA")
        out = posterize(im, levels=2)
        colors = out.convert("RGB").getcolors(maxcolors=1000)
        self.assertLessEqual(len(colors), 8)

    def test_threshold_binary(self):
        im = _solid(32, 32, (200, 200, 200, 255))
        out = threshold(im, level=128)
        # 亮于阈值 → 白色剪影
        self.assertEqual(out.getpixel((16, 16)), (255, 255, 255, 255))

    def test_threshold_inverse_and_alpha(self):
        im = _solid(20, 20, (30, 30, 30, 128))
        out = threshold(im, level=128, inverse=True)
        self.assertEqual(out.size, (20, 20))
        self.assertLessEqual(out.getpixel((10, 10))[3], 128)


class SchemeTests(unittest.TestCase):
    def test_mode_lengths(self):
        base = "#3a7bd5"
        self.assertEqual(len(scheme_colors(base, "monochrome")), 4)
        self.assertEqual(len(scheme_colors(base, "complement")), 2)
        self.assertEqual(len(scheme_colors(base, "analogous")), 3)
        self.assertEqual(len(scheme_colors(base, "triadic")), 3)
        self.assertEqual(len(scheme_colors(base, "tetradic")), 4)

    def test_complement_opposite_hue(self):
        a = scheme_colors("#3a7bd5", "complement")
        # 互补色 R 通道与基色差异明显
        self.assertNotEqual(a[0], a[1])

    def test_rgb_input(self):
        colors = scheme_colors((58, 123, 213), "analogous")
        self.assertEqual(len(colors), 3)
        for c in colors:
            self.assertTrue(all(0 <= x <= 255 for x in c))

    def test_unknown_mode_raises(self):
        with self.assertRaises(ValueError):
            scheme_colors("#3a7bd5", "rainbow")


if __name__ == "__main__":
    unittest.main()
