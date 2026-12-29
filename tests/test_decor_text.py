"""装饰分隔线 / 符号边框纯函数离线单测。"""
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from wj5666619.common import decor_text


class DividerTests(unittest.TestCase):
    def test_pure_line(self):
        line = decor_text.divider("─", "", 20)
        self.assertEqual(line, "─" * 20)

    def test_center_ornament(self):
        line = decor_text.divider("─", "✦", 20, gap=1)
        self.assertIn("✦", line)
        self.assertTrue(line.startswith("─"))
        self.assertTrue(line.endswith("─"))

    def test_empty_line_returns_ornament(self):
        self.assertEqual(decor_text.divider("", "✦", 20), "✦")
        self.assertEqual(decor_text.divider("", "", 20), "")

    def test_wrap_styles(self):
        for key, _ in decor_text.wrap_options():
            with self.subTest(style=key):
                out = decor_text.wrap_text("Steam", key)
                self.assertIn("Steam", out)
                self.assertNotEqual(out, "Steam")

    def test_unknown_wrap_falls_back(self):
        self.assertEqual(decor_text.wrap_text("x", "nope"), "【x】")

    def test_empty_text_wrap(self):
        self.assertEqual(decor_text.wrap_text("", "square"), "【】")

    def test_options_are_unique(self):
        self.assertEqual(len({k for k, _, _ in decor_text.line_options()}),
                         len(decor_text.line_options()))
        self.assertEqual(len({k for k, _ in decor_text.wrap_options()}),
                         len(decor_text.wrap_options()))


class DividerWidgetSmoke(unittest.TestCase):
    def test_widget_builds_and_compose(self):
        from PySide6.QtWidgets import QApplication
        from wj5666619.ui.widgets.divider_tool import DividerToolWidget
        app = QApplication.instance() or QApplication([])
        widget = DividerToolWidget()
        self.assertTrue(widget._compose())
        widget.text_input.setText("Steam")
        self.assertIn("Steam", widget._compose())
        widget.close()


if __name__ == "__main__":
    unittest.main()
