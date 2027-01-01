import unittest

from PIL import Image

from wj5666619.media.image.round_crop import round_crop
from wj5666619.media.image.blend import blend_layers
from wj5666619.media.image.ascii import ascii_art


class RoundCropTests(unittest.TestCase):
    def test_radius_zero_keeps_rect(self):
        im = Image.new("RGBA", (100, 80), "navy")
        out = round_crop(im, 0)
        self.assertEqual(out.size, (100, 80))
        self.assertEqual(out.getpixel((0, 0))[3], 255)

    def test_corners_transparent(self):
        im = Image.new("RGBA", (100, 80), "navy")
        out = round_crop(im, 20)
        self.assertEqual(out.getpixel((0, 0))[3], 0)
        self.assertEqual(out.getpixel((50, 40))[3], 255)


class BlendTests(unittest.TestCase):
    def test_normal_composites(self):
        base = Image.new("RGBA", (60, 60), "red")
        fg = Image.new("RGBA", (30, 30), "blue")
        out = blend_layers(base, fg, mode="normal", position=(15, 15))
        self.assertEqual(out.getpixel((30, 30))[:3], (0, 0, 255))

    def test_multiply_white_stays_white(self):
        base = Image.new("RGB", (60, 60), "white")
        fg = Image.new("RGB", (60, 60), "white")
        out = blend_layers(base, fg, mode="multiply")
        self.assertEqual(out.convert("RGB").getpixel((30, 30)), (255, 255, 255))

    def test_opacity_zero_keeps_base(self):
        base = Image.new("RGBA", (60, 60), "red")
        fg = Image.new("RGBA", (60, 60), "blue")
        out = blend_layers(base, fg, mode="screen", opacity=0.0)
        self.assertEqual(out.getpixel((30, 30))[:3], (255, 0, 0))

    def test_invalid_mode(self):
        with self.assertRaises(ValueError):
            blend_layers(Image.new("RGBA", (10, 10), "navy"),
                         Image.new("RGBA", (10, 10), "white"), mode="overlay")


class AsciiTests(unittest.TestCase):
    def test_output_size_and_mode(self):
        im = Image.new("RGBA", (120, 80), "navy")
        out = ascii_art(im, cols=40)
        self.assertEqual(out.width, 40 * 10)
        self.assertEqual(out.mode, "RGBA")

    def test_solid_image_uniform_chars(self):
        im = Image.new("RGBA", (120, 80), "white")
        out = ascii_art(im, cols=20)
        rgb = out.convert("RGB")
        white = any(rgb.getpixel((x, y)) == (255, 255, 255)
                    for x in range(rgb.width) for y in range(rgb.height))
        self.assertTrue(white)


if __name__ == "__main__":
    unittest.main()
