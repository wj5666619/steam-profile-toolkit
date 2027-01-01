"""离屏校验本轮 UI 骨架组件：页头、入口卡片、三层拖放区。

不打开桌面窗口，只验证控件能构造、对象名与文案落位正确，避免回归到
「缺元素 / 文字孤字占位」的旧形态。
"""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication

from wj5666619.ui.widgets.choice_menu import ChoiceMenu
from wj5666619.ui.widgets.dropzone import DropZone
from wj5666619.ui.widgets.empty_state import empty_html, empty_label
from wj5666619.ui.widgets.page_header import make_page_header


class UiChrome(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_page_header_title_and_subtitle(self):
        box = make_page_header("背景切割", "导入背景，按官方槽位裁切。")
        labels = box.findChildren(_label())
        names = [lab.objectName() for lab in labels]
        self.assertIn("pageTitle", names)
        self.assertIn("pageSubtitle", names)
        title_lab = next(l for l in labels if l.objectName() == "pageTitle")
        sub_lab = next(l for l in labels if l.objectName() == "pageSubtitle")
        self.assertEqual(title_lab.text(), "背景切割")
        self.assertEqual(sub_lab.text(), "导入背景，按官方槽位裁切。")

    def test_choice_menu_card_title_and_desc(self):
        menu = ChoiceMenu("选择作图方式")
        menu.add_choice("模板创作", "自由组合图层与动画", lambda: None)
        card = menu.grid.itemAt(0).widget()
        btn = card.findChildren(_btn())
        captions = card.findChildren(_label())
        self.assertTrue(btn)
        self.assertEqual(btn[0].text(), "模板创作")
        desc = next(c for c in captions if c.objectName() == "choiceCardDesc")
        self.assertEqual(desc.text(), "自由组合图层与动画")

    def test_dropzone_three_layers(self):
        zone = DropZone("拖入多个文件", "图片压缩 / GIF 压缩 / 视频转 GIF", "⬇")
        labels = zone.findChildren(_label())
        names = {lab.objectName() for lab in labels}
        self.assertEqual(names, {"dropIcon", "dropTitle", "dropHint"})
        title = next(l for l in labels if l.objectName() == "dropTitle")
        hint = next(l for l in labels if l.objectName() == "dropHint")
        self.assertEqual(title.text(), "拖入多个文件")
        self.assertIn("GIF", hint.text())

    def test_empty_label_three_layers_and_html(self):
        lab = empty_label("暂无图片", "选择或拖入图片后在此预览")
        self.assertIn("暂无图片", lab.text())
        self.assertIn("选择或拖入图片后在此预览", lab.text())
        html = empty_html("暂无图片", "说明")
        self.assertIn("暂无图片", html)
        self.assertIn("说明", html)


def _label():
    from PySide6.QtWidgets import QLabel
    return QLabel


def _btn():
    from PySide6.QtWidgets import QPushButton
    return QPushButton


if __name__ == "__main__":
    unittest.main()
