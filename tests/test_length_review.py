import unittest

from scripts.length_review import shortfall


class LengthReviewTests(unittest.TestCase):
    def test_concrete_range_and_gap(self):
        for spec in ("350到600字", "３５０～６００ 字", "350 字 — 600 字",
                     "三百五十至六百字", "至少写350字", "350字以上"):
            with self.subTest(spec=spec):
                note = shortfall("写一篇短评，" + spec, "# 测试\n\n" + "甲" * 200)
                for expected in ("350", "200", "150", "凑字"):
                    self.assertIn(expected, note)

    def test_tolerance_and_visible_prose(self):
        brief = "正文 1,000-1,500 字"
        self.assertEqual(shortfall(brief, "文" * 850), "")
        self.assertEqual(shortfall(brief, "文" * 1700), "")
        article = "# " + "题" * 100 + "\n\n" + "**正文** " * 400
        self.assertIn("800", shortfall(brief, article))

    def test_no_invented_minimum(self):
        for spec in ("写篇随笔", "约800字", "最多800字", "800字以内", "少于800字",
                     "300-500字节", "800至300字", "标题12到18字", "每段100到200字",
                     "原稿有1000到1200字，改成一句话", "篇幅不限"):
            with self.subTest(spec=spec):
                self.assertEqual(shortfall(spec, "甲"), "")

    def test_distinguish_title_and_article(self):
        self.assertIn("600", shortfall("标题12-18字，正文不少于600字", "甲" * 300))
