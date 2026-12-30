"""昵称字体 / 文字展示柜 / dot art 纯函数离线单测。"""
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from wj5666619.common import fonts_text, profile_templates
from wj5666619.media.image import text_showcase, dotart


class FontsTextTests(unittest.TestCase):
    def test_plain_is_identity(self):
        for _key, label, text in fonts_text.variants("Steam 123"):
            with self.subTest(label=label):
                self.assertIsInstance(text, str)

    def test_plain_style_keeps_text(self):
        plain = next(t for k, _l, t in fonts_text.variants("abc") if k == "plain")
        self.assertEqual(plain, "abc")

    def test_bold_uses_math_alnum(self):
        bold = next(t for k, _l, t in fonts_text.variants("Abc") if k == "bold")
        self.assertNotEqual(bold, "Abc")
        self.assertTrue(any(ord(c) > 0x2000 for c in bold))

    def test_chinese_preserved(self):
        comb = {0x0332, 0x0336}
        framed = {"reversed", "frame_bracket", "frame_star"}
        for key, _l, text in fonts_text.variants("昵称展示柜"):
            stripped = "".join(c for c in text if ord(c) not in comb)
            with self.subTest(style=key):
                if key == "blank":
                    self.assertEqual(stripped, fonts_text._BLANK)
                elif key in framed:
                    for ch in "昵称展示柜":
                        self.assertIn(ch, stripped)
                else:
                    self.assertEqual(stripped, "昵称展示柜")

    def test_fullwidth_maps_ascii(self):
        fw = next(t for k, _l, t in fonts_text.variants("A0") if k == "fullwidth")
        self.assertEqual(fw, "Ａ０")

    def test_blank_variant(self):
        blank = next(t for k, _l, t in fonts_text.variants("x") if k == "blank")
        self.assertEqual(blank, fonts_text._BLANK)
        empty = next(t for k, _l, t in fonts_text.variants("") if k == "blank")
        self.assertEqual(empty, "")

    def test_display_units(self):
        self.assertEqual(fonts_text.display_units("abc"), 3)
        self.assertEqual(fonts_text.display_units("𝕒𝕓"), 4)

    def test_empty_input(self):
        results = fonts_text.variants("")
        self.assertEqual(len(results), len(fonts_text.STYLES))
        self.assertTrue(all(t == "" for _k, _l, t in results))

    def test_reversed_round_takes_chars(self):
        rev = next(t for k, _l, t in fonts_text.variants("ab") if k == "reversed")
        self.assertEqual(len(rev), 2)


class ShowcaseTests(unittest.TestCase):
    def test_render_size_and_mode(self):
        im = text_showcase.render_showcase(["Hello", "世界"], {"width": 600, "height": 220})
        self.assertEqual(im.size, (600, 220))
        self.assertEqual(im.mode, "RGBA")

    def test_transparent_bg_keeps_alpha(self):
        im = text_showcase.render_showcase(["x"], {"width": 200, "height": 80, "bg": None})
        self.assertEqual(im.getpixel((5, 5))[3], 0)

    def test_estimated_size_positive(self):
        size = text_showcase.estimate_size(["我的昵称"], 600)
        self.assertGreater(size, 0)

    def test_align_variants(self):
        for align in ("left", "center", "right"):
            with self.subTest(align=align):
                im = text_showcase.render_showcase(["ab"], {"width": 300, "height": 100, "align": align})
                self.assertEqual(im.size, (300, 100))

    def test_card_render(self):
        im = text_showcase.render_card("SteamCanvas", "在线 · 收集成就",
                                       {"width": 600, "height": 260})
        self.assertEqual(im.size, (600, 260))
        self.assertEqual(im.mode, "RGBA")
        # 卡片底不透明，角部被填充
        self.assertGreater(im.getpixel((10, 10))[3], 0)

    def test_card_without_subtitle(self):
        im = text_showcase.render_card("标题", "", {"width": 400, "height": 180})
        self.assertEqual(im.size, (400, 180))

    def test_cover_card_preset(self):
        im = text_showcase.render_cover_card("ocean", (600, 260))
        self.assertEqual(im.size, (600, 260))
        self.assertEqual(im.mode, "RGBA")
        # 未知预设退回首条，不崩
        im2 = text_showcase.render_cover_card("nope", (400, 200))
        self.assertEqual(im2.size, (400, 200))


class ProfileTemplatesTests(unittest.TestCase):
    def test_render_about_fills_fields(self):
        out = profile_templates.render_about(
            "three_lines", {"name": "阿伟", "status": "在线", "game": "CS2"})
        self.assertIn("阿伟", out)
        self.assertIn("在线", out)
        self.assertIn("CS2", out)

    def test_missing_field_blank_no_braces(self):
        out = profile_templates.render_about("three_lines", {"name": "阿伟"})
        self.assertNotIn("{", out)
        self.assertNotIn("}", out)

    def test_unknown_template_empty(self):
        self.assertEqual(profile_templates.render_about("nope", {}), "")

    def test_box_ascii_borders(self):
        box = profile_templates.render_info_box("ascii", ["Hello", "世界"])
        self.assertTrue(box.startswith("┌"))
        self.assertIn("│", box)
        self.assertTrue(box.rstrip().endswith("┘"))

    def test_box_ornament_and_corner(self):
        self.assertIn("✦", profile_templates.render_info_box("ornament", ["x"]))
        self.assertIn("꧁༺", profile_templates.render_info_box("corner", ["x"]))

    def test_box_bracket_and_bubble(self):
        self.assertIn("【", profile_templates.render_info_box("bracket", ["x"]))
        bubble = profile_templates.render_info_box("bubble", ["x"])
        self.assertTrue(bubble.startswith("╭"))
        self.assertIn("╰─", bubble)

    def test_extra_about_templates(self):
        out = profile_templates.render_about("stats", {"achievements": "120", "hours": "300", "friends": "20"})
        self.assertIn("120", out)
        self.assertIn("300", out)
        quote = profile_templates.render_about("quote", {"quote": "慢慢来", "author": "我"})
        self.assertIn("「慢慢来」", quote)

    def test_box_empty(self):
        self.assertEqual(profile_templates.render_info_box("ascii", []), "")

    def test_cover_presets_have_accent(self):
        for preset in profile_templates.GUIDE_COVER_PRESETS:
            with self.subTest(preset=preset["id"]):
                self.assertEqual(len(preset["accent"]), 4)
                self.assertTrue(preset["title"])
                for c in preset["accent"][:3]:
                    self.assertTrue(0 <= c <= 255)

    def test_cover_preset_count(self):
        self.assertGreaterEqual(len(profile_templates.GUIDE_COVER_PRESETS), 7)

    def test_template_listing(self):
        ids = [i for i, _l, _f in profile_templates.about_templates()]
        self.assertIn("three_lines", ids)
        self.assertIn("stats", ids)


class DotArtTests(unittest.TestCase):
    def test_new_grid_empty(self):
        g = dotart.new_grid(3, 4)
        self.assertEqual(len(g), 3)
        self.assertTrue(all(v == 0 for row in g for v in row))

    def test_toggle_flips(self):
        g = dotart.new_grid(2, 2)
        dotart.toggle(g, 0, 0)
        self.assertEqual(g[0][0], 1)
        dotart.toggle(g, 0, 0)
        self.assertEqual(g[0][0], 0)

    def test_render_dimensions(self):
        g = dotart.new_grid(4, 6)
        dotart.toggle(g, 1, 1)
        im = dotart.render(g, cell=12)
        self.assertEqual(im.size, (6 * 12, 4 * 12))
        self.assertEqual(im.mode, "RGBA")

    def test_clear(self):
        g = dotart.new_grid(2, 2)
        g[0][0] = 1
        dotart.clear(g, 0)
        self.assertTrue(all(v == 0 for row in g for v in row))


if __name__ == "__main__":
    unittest.main()
