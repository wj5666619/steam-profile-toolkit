import unittest

from PIL import Image

from wj5666619.media.image.adjust import adjust
from wj5666619.media.image.trim import trim
from wj5666619.media.image.circle import mask_circle


class AdjustTests(unittest.TestCase):
    def test_default_keeps_pixels(self):
        im = Image.new("RGBA", (32, 32), (120, 60, 200, 200))
        out = adjust(im)
        self.assertEqual(out.getpixel((16, 16)), (120, 60, 200, 200))

    def test_alpha_kept_through_filters(self):
        im = Image.new("RGBA", (32, 32), (20, 30, 40, 128))
        out = adjust(im, brightness=1.2, saturation=1.5, blur=1.0)
        self.assertEqual(out.getpixel((16, 16))[3], 128)

    def test_hue_keeps_alpha(self):
        im = Image.new("RGBA", (32, 32), (20, 30, 40, 128))
        out = adjust(im, hue=90.0)
        self.assertEqual(out.getpixel((16, 16))[3], 128)

    def test_blur_keeps_size(self):
        im = Image.new("RGBA", (32, 24), (20, 30, 40, 255))
        out = adjust(im, blur=2.0)
        self.assertEqual(out.size, (32, 24))

    def test_saturation_zero_grays(self):
        im = Image.new("RGBA", (32, 32), (180, 60, 90, 255))
        out = adjust(im, saturation=0.0)
        r, g, b, _ = out.getpixel((16, 16))
        self.assertAlmostEqual(r, g, delta=8)
        self.assertAlmostEqual(g, b, delta=8)


class TrimTests(unittest.TestCase):
    def test_trims_transparent_border(self):
        base = Image.new("RGBA", (40, 40), (0, 0, 0, 0))
        fg = Image.new("RGBA", (20, 20), (255, 0, 0, 255))
        base.paste(fg, (10, 10))
        out = trim(base)
        self.assertEqual(out.size, (20, 20))

    def test_trims_solid_background(self):
        im = Image.new("RGBA", (40, 30), (240, 240, 240, 255))
        fg = Image.new("RGBA", (16, 16), (10, 10, 10, 255))
        im.paste(fg, (12, 7))
        out = trim(im, tolerance=10, color=(240, 240, 240))
        self.assertEqual(out.size, (16, 16))

    def test_full_image_returns_copy(self):
        im = Image.new("RGBA", (24, 24), (255, 255, 255, 255))
        out = trim(im)
        self.assertEqual(out.size, (24, 24))
        self.assertIsNot(out, im)


class CircleTests(unittest.TestCase):
    def test_circle_corners_transparent(self):
        im = Image.new("RGBA", (40, 40), (255, 255, 255, 255))
        out = mask_circle(im, "circle")
        self.assertEqual(out.getpixel((0, 0))[3], 0)
        self.assertEqual(out.getpixel((20, 20))[3], 255)

    def test_ellipse_fills_canvas(self):
        im = Image.new("RGBA", (40, 24), (255, 255, 255, 255))
        out = mask_circle(im, "ellipse")
        self.assertEqual(out.size, (40, 24))
        self.assertEqual(out.getpixel((20, 12))[3], 255)

    def test_side_resize(self):
        im = Image.new("RGBA", (40, 30), (255, 255, 255, 255))
        out = mask_circle(im, "circle", side=184)
        self.assertEqual(out.size, (184, 184))


if __name__ == "__main__":
    unittest.main()
