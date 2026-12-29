import unittest

from PIL import Image

from wj5666619.media.image.grayscale import grayscale
from wj5666619.media.image.pixelate import pixelate
from wj5666619.media.image.sepia import sepia
from wj5666619.media.image.vignette import vignette


def _solid(w, h, color=(200, 60, 60, 255)):
    return Image.new("RGBA", (w, h), color)


class PixelateTests(unittest.TestCase):
    def test_keeps_size(self):
        im = _solid(120, 100)
        out = pixelate(im, cell=10)
        self.assertEqual(out.size, im.size)

    def test_different_cells_run(self):
        im = Image.effect_noise((120, 100), 80).convert("RGBA")
        for cell in (4, 16):
            out = pixelate(im, cell=cell)
            self.assertEqual(out.size, im.size)


class SepiaTests(unittest.TestCase):
    def test_strength_one_tints(self):
        im = _solid(80, 80)
        out = sepia(im, strength=1.0)
        r, g, b, _ = out.getpixel((40, 40))
        # 棕褐偏暖：R 明显大于 B
        self.assertGreater(r - b, 20)

    def test_zero_strength_keeps_copy(self):
        im = _solid(30, 30, (30, 120, 200, 255))
        out = sepia(im, strength=0.0)
        self.assertEqual(out.getpixel((15, 15)), (30, 120, 200, 255))


class VignetteTests(unittest.TestCase):
    def test_keeps_size(self):
        im = _solid(100, 100)
        self.assertEqual(vignette(im, strength=0.6).size, im.size)

    def test_corner_darker_than_center(self):
        im = Image.new("RGBA", (120, 100), (200, 200, 200, 255))
        out = vignette(im, strength=0.8, margin=0.15)
        corner = sum(out.getpixel((2, 2))[:3])
        center = sum(out.getpixel((60, 50))[:3])
        self.assertLess(corner, center)

    def test_zero_strength_keeps(self):
        im = _solid(40, 40)
        out = vignette(im, strength=0.0)
        self.assertEqual(out.size, im.size)


class GrayscaleTests(unittest.TestCase):
    def test_strength_one_is_gray(self):
        im = _solid(60, 60, (200, 60, 60, 255))
        out = grayscale(im, strength=1.0)
        r, g, b, _ = out.getpixel((30, 30))
        self.assertLess(max(abs(r - g), abs(g - b)), 4)

    def test_zero_strength_keeps_color(self):
        im = _solid(30, 30, (30, 120, 200, 255))
        out = grayscale(im, strength=0.0)
        self.assertEqual(out.getpixel((15, 15)), (30, 120, 200, 255))


if __name__ == "__main__":
    unittest.main()
