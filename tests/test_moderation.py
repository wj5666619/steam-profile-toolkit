import unittest

from wj5666619.common import moderation


class ModerationTest(unittest.TestCase):
    def test_hit_banned_word(self):
        self.assertEqual(moderation.hit("快来玩百家乐赚钱"), "百家乐")
        self.assertEqual(moderation.hit("加 微 信 赚 钱"), "加微信赚钱")

    def test_case_and_space_normalized(self):
        self.assertEqual(moderation.hit("SB"), "")
        self.assertEqual(moderation.hit("傻逼"), "傻逼")
        self.assertEqual(moderation.hit("  赌 博  "), "赌博")

    def test_clean_text_returns_empty(self):
        self.assertEqual(moderation.hit("这是一张好看的霓虹背景"), "")
        self.assertEqual(moderation.hit(""), "")
        self.assertEqual(moderation.hit(None), "")


if __name__ == "__main__":
    unittest.main()
