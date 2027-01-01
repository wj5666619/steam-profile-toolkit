"""拼版版式几何/合成 与 简介排版模板 的离线单测。"""
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PIL import Image

from wj5666619.media.image.collage import (
    LAYOUTS,
    layout_cells,
    compose,
    square_compose,
    square_size,
)
from wj5666619.media.image.template import bio_preset, validate


class CollageTests(unittest.TestCase):
    def setUp(self):
        self.frames = [Image.new("RGBA", (40, 40), (i * 30, i * 20, 120, 255))
                       for i in range(5)]

    def test_cell_counts(self):
        for layout in LAYOUTS:
            with self.subTest(layout=layout):
                cells = layout_cells(5, layout, (630, 720), gap=8)
                self.assertEqual(len(cells), 5)

    def test_row_one_row(self):
        cells = layout_cells(5, "row", (1000, 200), gap=10)
        ys = {cell[1] for cell in cells}
        self.assertEqual(len(ys), 1)  # 横排等高同行

    def test_column_one_column(self):
        cells = layout_cells(5, "column", (200, 1000), gap=10)
        xs = {cell[0] for cell in cells}
        self.assertEqual(len(xs), 1)  # 竖排等宽同列

    def test_grid_squareish(self):
        cells = layout_cells(4, "grid", (600, 600), gap=8)
        self.assertEqual(len(cells), 4)
        widths = {cell[2] for cell in cells}
        heights = {cell[3] for cell in cells}
        self.assertEqual(len(widths), 1)
        self.assertEqual(len(heights), 1)

    def test_compose_size_and_fill(self):
        for layout in LAYOUTS:
            with self.subTest(layout=layout):
                out = compose(self.frames, layout=layout, size=(630, 720), gap=8)
                self.assertEqual(out.size, (630, 720))
                self.assertEqual(out.mode, "RGBA")

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            compose([], size=(630, 720))

    def test_bad_layout_raises(self):
        with self.assertRaises(ValueError):
            compose(self.frames, layout="diagonal", size=(630, 720))

    def test_square_wall_size(self):
        # 5 张、每行 4 格 → 两行；格位 150，间距 8
        w, h = square_size(5, 150, cols=4, gap=8)
        self.assertEqual(w, 4 * 150 + 3 * 8)
        self.assertEqual(h, 2 * 150 + 1 * 8)
        out = square_compose(self.frames, cell=150, cols=4, gap=8)
        self.assertEqual(out.size, (w, h))
        self.assertEqual(out.mode, "RGBA")

    def test_square_wall_empty_raises(self):
        with self.assertRaises(ValueError):
            square_compose([], cols=4)


class BioPresetTests(unittest.TestCase):
    def test_preset_validates(self):
        doc = bio_preset()
        validate(doc)
        self.assertEqual(len(doc["layers"]), 3)
        texts = [layer["text"] for layer in doc["layers"]]
        self.assertEqual(texts, ["SteamCanvas", "在线 · 喜欢收集成就", "这里写一段简短的自我介绍"])

    def test_preset_custom_size(self):
        doc = bio_preset(width=400, height=500)
        validate(doc)
        self.assertEqual((doc["w"], doc["h"]), (400, 500))


if __name__ == "__main__":
    unittest.main()
