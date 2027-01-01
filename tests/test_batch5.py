import unittest

from PIL import Image

from wj5666619.media.image.chroma import chroma_key
from wj5666619.media.image.feather import feather_edges
from wj5666619.media.image.shadow import drop_shadow
from wj5666619.media.image.symmetry import symmetric


def _solid(w, h, color=(180, 90, 40, 255)):
    return Image.new("RGBA", (w, h), color)


class ChromaTests(unittest.TestCase):
    def test_target_color_becomes_transparent(self):
        im = _solid(40, 40, (200, 60, 60, 255))
        out = chroma_key(im, color="#c83c3c", tolerance=20, softness=0)
        self.assertEqual(out.getpixel((20, 20))[3], 0)

    def test_keep_unrelated_color(self):
        im = _solid(40, 40, (30, 120, 200, 255))
        out = chroma_key(im, color="#c83c3c", tolerance=20, softness=0)
        self.assertEqual(out.getpixel((20, 20))[3], 255)

    def test_softness_partial_alpha(self):
        im = _solid(20, 20, (180, 90, 40, 255))
        out = chroma_key(im, color="#c83c3c", tolerance=10, softness=30)
        self.assertGreaterEqual(out.getpixel((10, 10))[3], 0)
        self.assertLessEqual(out.getpixel((10, 10))[3], 255)


class ShadowTests(unittest.TestCase):
    def test_expand_canvas_larger(self):
        im = _solid(80, 80)
        out = drop_shadow(im, offset=(8, 10), blur=8, opacity=128)
        self.assertGreater(out.size[0], im.width)
        self.assertGreater(out.size[1], im.height)

    def test_keep_canvas_size(self):
        im = _solid(80, 80)
        out = drop_shadow(im, offset=(8, 10), blur=8, expand_canvas=False)
        self.assertEqual(out.size, im.size)

    def test_shadow_has_nonzero_alpha(self):
        im = _solid(60, 60, (255, 255, 255, 255))
        out = drop_shadow(im, offset=(12, 12), blur=4, opacity=180, color="#000000")
        alpha = out.getchannel("A")
        self.assertGreater(alpha.getextrema()[1], 0)


class SymmetryTests(unittest.TestCase):
    def test_mode_sizes(self):
        im = _solid(60, 40)
        self.assertEqual(symmetric(im, "h").size, (120, 40))
        self.assertEqual(symmetric(im, "v").size, (60, 80))
        self.assertEqual(symmetric(im, "both").size, (120, 80))

    def test_illegal_mode_raises(self):
        with self.assertRaises(ValueError):
            symmetric(_solid(20, 20), "diag")

    def test_mirror_present(self):
        im = Image.new("RGBA", (40, 40), (200, 60, 60, 255))
        hflip = Image.new("RGBA", (40, 40), (60, 200, 60, 255))
        im.paste(hflip, (20, 0), hflip)
        out = symmetric(im, "h")
        # 右半应是左半的镜像
        self.assertEqual(out.getpixel((1, 20)), out.getpixel((78, 20)))


class FeatherTests(unittest.TestCase):
    def test_corner_faded_center_opaque(self):
        im = _solid(60, 60, (10, 10, 10, 255))
        out = feather_edges(im, radius=15)
        self.assertEqual(out.getpixel((0, 0))[3], 0)
        self.assertEqual(out.getpixel((30, 30))[3], 255)

    def test_zero_radius_keeps_copy(self):
        im = _solid(30, 30, (10, 10, 10, 255))
        out = feather_edges(im, radius=0)
        self.assertEqual(out.size, im.size)
        self.assertEqual(out.getpixel((0, 0))[3], 255)

    def test_radius_clamped(self):
        im = _solid(20, 20)
        out = feather_edges(im, radius=100)
        self.assertEqual(out.size, im.size)


if __name__ == "__main__":
    unittest.main()
