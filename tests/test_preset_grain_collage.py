import unittest

import numpy as np
from PIL import Image

from wj5666619.media.image.preset import PRESETS, preset_crop, preset_size
from wj5666619.media.image.grain import grain
from wj5666619.media.image.collage import compose, LAYOUTS


def _solid(w, h, color=(200, 120, 60, 255)):
    return Image.new("RGBA", (w, h), color)


class PresetTests(unittest.TestCase):
    def test_all_presets_returns_target_size(self):
        im = _solid(600, 400)
        for key, (_, w, h) in PRESETS.items():
            out = preset_crop(im, key)
            self.assertEqual(out.size, (w, h), key)
            self.assertEqual(out.mode, "RGBA", key)

    def test_cover_does_not_distort(self):
        # 竖图裁到宽幅封面，应填满画幅而不是拉伸变形
        im = _solid(200, 600)
        out = preset_crop(im, "cover")
        self.assertEqual(out.size, preset_size("cover"))

    def test_unknown_preset_raises(self):
        with self.assertRaises(ValueError):
            preset_crop(_solid(32, 32), "nope")

    def test_showcase_presets_align_with_geometry(self):
        from wj5666619.media.geometry import SHOWCASE_PRESETS
        self.assertEqual(
            preset_size("featured"),
            (SHOWCASE_PRESETS["single"]["w"], SHOWCASE_PRESETS["single"]["h"]))
        self.assertEqual(
            preset_size("screenshot"),
            (SHOWCASE_PRESETS["screenshot"]["w"], SHOWCASE_PRESETS["screenshot"]["h"]))


class GrainTests(unittest.TestCase):
    def test_zero_amount_keeps_pixels(self):
        im = _solid(40, 40, (30, 60, 90, 128))
        out = grain(im, amount=0)
        self.assertEqual(out.size, im.size)
        self.assertEqual(out.getpixel((20, 20)), (30, 60, 90, 128))
        self.assertIsNot(out, im)

    def test_keeps_size_and_alpha(self):
        im = _solid(32, 24, (20, 30, 40, 128))
        out = grain(im, amount=20)
        self.assertEqual(out.size, (32, 24))
        self.assertEqual(out.getpixel((16, 12))[3], 128)

    def test_colored_mode_runs(self):
        im = _solid(24, 24, (120, 120, 120, 255))
        out = grain(im, amount=25, colored=True)
        self.assertEqual(out.size, (24, 24))

    def test_noise_changes_pixels(self):
        im = _solid(32, 32, (128, 128, 128, 255))
        out = grain(im, amount=60)
        arr = np.asarray(out)
        self.assertGreater(arr[:, :, :3].std(), 1.0)


class CollageTests(unittest.TestCase):
    def test_layouts_render_target_size(self):
        images = [_solid(120, 120, (i * 40, 80, 160, 255)) for i in range(4)]
        for layout in LAYOUTS:
            out = compose(images, layout=layout, size=(600, 600), gap=8)
            self.assertEqual(out.size, (600, 600), layout)
            self.assertEqual(out.mode, "RGBA", layout)

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            compose([])

    def test_single_image_fills_canvas(self):
        out = compose([_solid(100, 100)], layout="grid", size=(300, 300), gap=0)
        self.assertEqual(out.size, (300, 300))


if __name__ == "__main__":
    unittest.main()
