import unittest

from scripts.length_review import length_issue, shortfall


class LengthBoundsTests(unittest.TestCase):
    def test_reports_explicit_body_maximum(self):
        for instruction in (
            "350到600字",
            "３５０～６００ 字",
            "三百五十至六百字",
            "不超过600字",
            "最多写600字",
            "最长600字",
            "600字以内",
            "上限为600字",
        ):
            with self.subTest(instruction=instruction):
                brief = "请写一篇短评，正文" + instruction
                note = length_issue(brief, "甲" * 635)
                for expected in ("635", "600", "35", "删", "保留"):
                    self.assertIn(expected, note)
                self.assertEqual(length_issue(brief, "甲" * 600), "")

    def test_counts_visible_body_without_main_title_or_link_target(self):
        article = "# 很长的标题\n\n**正文**[链接](https://example.test/detail)"
        self.assertEqual(length_issue("全文4字以内", article), "")
        self.assertIn("4", length_issue("全文3字以内", article))

    def test_does_not_turn_local_or_approximate_length_into_body_limit(self):
        for brief in (
            "标题12到18字，摘要不得超过30字，结尾控制在20字以内",
            "小标题最多8字，每段30字以内，每句不超过20字",
            "原稿最多800字，整理成一份材料",
            "原稿全文不超过800字，重新写一篇评论",
            "每段正文不超过30字",
            "根据下列素材写一篇评论，约800字",
            "正文600字左右",
            "正文最多600字节",
            "正文800到600字",
        ):
            with self.subTest(brief=brief):
                self.assertEqual(length_issue(brief, "甲" * 900), "")

    def test_whole_body_limit_after_local_limit_and_lower_bound(self):
        brief = "标题不超18字，正文不少于300字、最多600字"
        self.assertIn("600", length_issue(brief, "甲" * 635))
        self.assertEqual(length_issue(brief, "甲" * 200), shortfall(brief, "甲" * 200))
        self.assertEqual(shortfall(brief, "甲" * 635), "")

    def test_upper_bound_after_a_material_reference(self):
        self.assertIn("600", length_issue("用材料写一篇不超过600字的评论", "甲" * 601))

    def test_exclusive_bound_uses_the_largest_allowed_integer(self):
        self.assertEqual(length_issue("正文字数少于300字", "甲" * 299), "")
        self.assertIn("299", length_issue("正文字数少于300字", "甲" * 300))


if __name__ == "__main__":
    unittest.main()
