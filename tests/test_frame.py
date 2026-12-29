import unittest
from PIL import Image

from wj5666619.media.image.frame import apply_frame


class FrameTool(unittest.TestCase):
    def test_no_frame_keeps_size(self):
        src = Image.new("RGBA", (80, 60), "orange")
        out = apply_frame(src)
        self.assertEqual(out.size, (80, 60))
        self.assertEqual(out.mode, "RGBA")

    def test_border_expands_canvas(self):
        src = Image.new("RGBA", (80, 60), "orange")
        out = apply_frame(src, border=12, color="#ffffff")
        self.assertEqual(out.size, (104, 84))
        # 左上角落在白色外框上
        self.assertEqual(out.getpixel((0, 0))[:3], (255, 255, 255))

    def test_round_corners_transparent(self):
        src = Image.new("RGBA", (80, 60), "orange")
        out = apply_frame(src, radius=20)
        self.assertEqual(out.getpixel((0, 0))[3], 0)
        self.assertEqual(out.getpixel((79, 0))[3], 0)

    def test_inner_stroke_keeps_size(self):
        src = Image.new("RGBA", (80, 60), "orange")
        out = apply_frame(src, inner=4, color="#111111")
        self.assertEqual(out.size, (80, 60))
        # 左竖描边上的点应为深色
        self.assertEqual(out.getpixel((3, 30))[:3], (17, 17, 17))

    def test_source_not_mutated(self):
        src = Image.new("RGBA", (80, 60), "orange")
        apply_frame(src, border=10, radius=15)
        self.assertEqual(src.size, (80, 60))
        self.assertEqual(src.getpixel((0, 0)), (255, 165, 0, 255))


if __name__ == "__main__":
    unittest.main()
