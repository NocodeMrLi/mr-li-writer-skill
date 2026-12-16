import unittest
from unittest.mock import patch

from scripts.writer import draft_request, reading_request


class ReadingBoundary(unittest.TestCase):
    def test_contrast_never_appears_in_author_material(self):
        brief = "根据链接写一篇公众号文章"
        report = "https://news.test/\n票价上调，成人票涨幅8%。\n学生票涨幅5%。"
        with patch("scripts.writer.reading_note", return_value="这是虚构练习的特征词") as select:
            self.assertIn("虚构练习的特征词", reading_request(brief, report))
            draft = draft_request(brief, report)
            select.assert_called_once()
        self.assertNotIn("虚构练习的特征词", draft)
        self.assertIn("成人票涨幅8%", draft)
        self.assertIn("学生票涨幅5%", draft)

    def test_script_and_dialogue_share_choices_not_exercise_content(self):
        from scripts.writer import _author_guidance
        guidance = _author_guidance()
        self.assertIn("当时的条件", guidance)
        self.assertIn("已经知道的事在变", guidance)
        self.assertNotIn("头班车的司机", guidance)
        self.assertNotIn("references/", guidance)
        article = draft_request("根据链接写一篇公众号文章", "https://news.test/\n公交调整了路线。")
        self.assertIn(guidance, article)

    def test_recent_copy_informs_selection_without_becoming_draft_material(self):
        import json
        from scripts.writer import compose
        seen = {}
        def respond(stage, prompt):
            seen[stage] = prompt
            return {"read":"", "draft":"# 线路调整\n\n周末停开。",
                    "challenge":"KEEP", "audit":json.dumps({"checks":["标题","正文"], "edits":[]})}[stage]
        compose("根据链接写一篇公众号文章", "https://example.org/news\n周末停开。", respond,
                recent=["上次的类比是折纸飞机"])
        self.assertIn("折纸飞机", seen["read"])
        self.assertNotIn("折纸飞机", seen["draft"] + seen["audit"])
