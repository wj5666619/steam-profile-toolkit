import io
import os
import unittest
import zipfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PIL import Image

from wj5666619.media.image.upscale import upscale_image
from wj5666619.media.image.workshop_squares import make_squares
from wj5666619.media.image.long_workshop import split_long_workshop
from wj5666619.media.image.avatar_composite import compose_avatar
from wj5666619.media.image.icon_pack import pack_panels


class UpscaleTests(unittest.TestCase):
    def test_factor_two_doubles_size(self):
        im = Image.new("RGBA", (80, 60), "navy")
        out = upscale_image(im, factor=2)
        self.assertEqual(out.size, (160, 120))
        self.assertEqual(out.mode, "RGBA")

    def test_factor_three_and_four(self):
        im = Image.new("RGBA", (40, 40), "white")
        self.assertEqual(upscale_image(im, factor=3).size, (120, 120))
        self.assertEqual(upscale_image(im, factor=4).size, (160, 160))

    def test_out_of_range_factor_clamps(self):
        im = Image.new("RGBA", (30, 30), "red")
        self.assertEqual(upscale_image(im, factor=9).size, (120, 120))
        self.assertEqual(upscale_image(im, factor=1).size, (60, 60))

    def test_nearest_and_sharpen(self):
        im = Image.new("RGBA", (20, 20), "green")
        out = upscale_image(im, factor=2, method="nearest", sharpen=0.4)
        self.assertEqual(out.size, (40, 40))


class SquaresTests(unittest.TestCase):
    def test_one_tile_per_image(self):
        imgs = [Image.new("RGBA", (120, 90), "red"),
                Image.new("RGBA", (90, 120), "blue")]
        tiles = make_squares(imgs, size=150)
        self.assertEqual(len(tiles), 2)
        self.assertEqual(tiles[0].size, (150, 150))
        self.assertEqual(tiles[1].size, (150, 150))

    def test_empty_input(self):
        self.assertEqual(make_squares([]), [])

    def test_frame_enlarges_tile(self):
        im = Image.new("RGBA", (120, 120), "white")
        plain = make_squares([im], size=150)[0]
        framed = make_squares([im], size=150, frame_color="#ffffff",
                              frame_width=8)[0]
        self.assertEqual(framed.size, (166, 166))
        self.assertNotEqual(plain.size, framed.size)


class LongWorkshopTests(unittest.TestCase):
    def test_grid_panel_count(self):
        im = Image.new("RGBA", (300, 600), "navy")
        panels = split_long_workshop(im, cols=5, rows=3)
        self.assertEqual(len(panels), 15)
        self.assertEqual(panels[0].size, (150, 150))

    def test_single_row(self):
        im = Image.new("RGBA", (750, 200), "white")
        panels = split_long_workshop(im, cols=5, rows=1, panel_w=150, panel_h=200)
        self.assertEqual(len(panels), 5)
        self.assertEqual(panels[0].size, (150, 200))


class AvatarCompositeTests(unittest.TestCase):
    def test_output_size_and_mode(self):
        im = Image.new("RGBA", (200, 200), "red")
        out = compose_avatar(im, name="Frost")
        self.assertEqual(out.size, (512, 512))
        self.assertEqual(out.mode, "RGBA")

    def test_no_name_skips_text(self):
        im = Image.new("RGBA", (200, 200), "blue")
        out = compose_avatar(im, name="")
        self.assertEqual(out.size, (512, 512))

    def test_frame_and_square(self):
        im = Image.new("RGBA", (200, 200), "green")
        out = compose_avatar(im, name="x", opts={"circle": False,
                                                 "frame_color": "#ffffff",
                                                 "frame_width": 10, "size": 320})
        self.assertEqual(out.size, (340, 340))


class PackPanelsTests(unittest.TestCase):
    def test_writes_numbered_entries(self):
        imgs = [Image.new("RGBA", (150, 150), "red"),
                Image.new("RGBA", (150, 150), "blue")]
        buf = io.BytesIO()
        pack_panels(imgs, buf, prefix="square")
        with zipfile.ZipFile(buf) as z:
            names = sorted(z.namelist())
        self.assertEqual(names, ["square_01.png", "square_02.png"])

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            pack_panels([], io.BytesIO())


class WidgetSmokeTests(unittest.TestCase):
    """新增作图坊控件在离屏环境下可构造、可刷新、可抓取，无崩溃。"""

    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def _build(self):
        from wj5666619.ui.widgets.upscale_tool import UpscaleToolWidget
        from wj5666619.ui.widgets.avatar_composite_tool import AvatarCompositeToolWidget
        from wj5666619.ui.widgets.squares_tool import SquaresToolWidget
        from wj5666619.ui.widgets.long_workshop_tool import LongWorkshopToolWidget
        from wj5666619.ui.widgets.profile_templates_tool import ProfileTemplateToolWidget
        return [
            UpscaleToolWidget(), AvatarCompositeToolWidget(), SquaresToolWidget(),
            LongWorkshopToolWidget(), ProfileTemplateToolWidget(),
        ]

    def test_construct_and_grab(self):
        widgets = self._build()
        for w in widgets:
            with self.subTest(widget=type(w).__name__):
                w.show()
                self.app.processEvents()
                w.grab()
                w.close()

    def test_profile_template_switch(self):
        from wj5666619.ui.widgets.profile_templates_tool import ProfileTemplateToolWidget
        w = ProfileTemplateToolWidget()
        w.show()
        self.app.processEvents()
        for i in range(w.template_combo.count()):
            w.template_combo.setCurrentIndex(i)
            self.app.processEvents()
        for i in range(w.box_combo.count()):
            w.box_combo.setCurrentIndex(i)
            w.box_body.setPlainText("阿伟\n在线")
            self.app.processEvents()
            self.assertTrue(w.box_preview.toPlainText())
        for i in range(w.cover_combo.count()):
            w.cover_combo.setCurrentIndex(i)
            self.app.processEvents()
            self.assertFalse(w.cover_preview.pixmap().isNull())
        w.close()


class CommandPaletteTests(unittest.TestCase):
    """命令面板过滤与触发逻辑（离屏，无真实窗口）。"""

    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_filter_and_activate(self):
        from wj5666619.ui.widgets.command_palette import CommandPalette
        fired = []
        cmds = [
            ("首页", lambda: fired.append("home"), "回到首页"),
            ("设置", lambda: fired.append("settings"), "主题与关于"),
        ]
        pal = CommandPalette(cmds)
        pal.show()
        self.app.processEvents()

        pal.search.setText("首页")
        self.assertEqual(pal.list.count(), 1)
        pal._activate()
        self.assertEqual(fired, ["home"])
        self.assertFalse(pal.isVisible())

        pal.open_palette()
        pal.search.setText("主题")
        self.assertEqual(pal.list.count(), 1)
        pal._activate()
        self.assertEqual(fired, ["home", "settings"])
        pal.close()

    def test_empty_query_lists_all(self):
        from wj5666619.ui.widgets.command_palette import CommandPalette
        pal = CommandPalette([("A", lambda: None, ""), ("B", lambda: None, "")])
        self.assertEqual(pal.list.count(), 2)
        pal.close()


if __name__ == "__main__":
    unittest.main()
