import unittest

from PIL import Image

from wj5666619.media.image.duotone import duotone
from wj5666619.media.image.background import fill_background
from wj5666619.media.image.join import join_images


class DuotoneTests(unittest.TestCase):
    def test_white_maps_to_light(self):
        im = Image.new("RGBA", (40, 40), (255, 255, 255, 255))
        out = duotone(im, dark=(40, 30, 80), light=(255, 210, 120))
        self.assertEqual(out.convert("RGB").getpixel((20, 20)), (255, 210, 120))

    def test_black_maps_to_dark(self):
        im = Image.new("RGBA", (40, 40), (0, 0, 0, 255))
        out = duotone(im, dark=(40, 30, 80), light=(255, 210, 120))
        self.assertEqual(out.convert("RGB").getpixel((20, 20)), (40, 30, 80))

    def test_keeps_alpha(self):
        im = Image.new("RGBA", (40, 40), (10, 20, 30, 128))
        out = duotone(im)
        self.assertEqual(out.getpixel((20, 20))[3], 128)


class BackgroundTests(unittest.TestCase):
    def test_solid_fill_transparent(self):
        im = Image.new("RGBA", (40, 40), (0, 0, 0, 0))
        out = fill_background(im, color=(255, 0, 0))
        self.assertEqual(out.convert("RGB").getpixel((20, 20)), (255, 0, 0))

    def test_gradient_size(self):
        im = Image.new("RGBA", (40, 30), (0, 0, 0, 0))
        out = fill_background(im, gradient=((20, 20, 20), (240, 240, 240)), direction="v")
        self.assertEqual(out.size, (40, 30))
        top = out.convert("RGB").getpixel((20, 0))
        bottom = out.convert("RGB").getpixel((20, 29))
        self.assertLess(top[0], bottom[0])


class JoinTests(unittest.TestCase):
    def test_join_horizontal(self):
        a = Image.new("RGBA", (60, 40), "red")
        b = Image.new("RGBA", (40, 60), "blue")
        out = join_images(a, b, direction="h", gap=10)
        self.assertEqual(out.size, (60 + 40 + 10, 60))

    def test_join_vertical(self):
        a = Image.new("RGBA", (60, 40), "red")
        b = Image.new("RGBA", (40, 60), "blue")
        out = join_images(a, b, direction="v", gap=8)
        self.assertEqual(out.size, (60, 40 + 60 + 8))


if __name__ == "__main__":
    unittest.main()
