"""The standalone skill must teach a choice without loading the host or scripts."""
import unittest
from pathlib import Path


class DialogueReaderTests(unittest.TestCase):
    def setUp(self):
        self.skill = (Path(__file__).resolve().parents[1] / "SKILL.md").read_text(encoding="utf-8")
        self.lesson = self.skill.split("## 新闻链接原创", 1)[1]

    def test_answer_and_reread_are_available_offline(self):
        pitch, reread = self.lesson.split("### 交稿前试读")
        self.assertIn("用大白话", pitch)
        self.assertIn("值得写", pitch)
        self.assertIn("换题", pitch)
        self.assertIn("还原", reread)
        self.assertIn("原文", reread)
        self.assertNotIn("references/", self.lesson)
        self.assertNotIn("scripts/", self.lesson)

    def test_contrast_is_labeled_and_stays_out_of_scripted_proofreading(self):
        from scripts.newsroom import stage_text

        self.assertIn("虚构", self.lesson)
        self.assertIn("保留", self.lesson)
        self.assertIn("别照搬", self.lesson)
        self.assertNotIn("虚构练习", stage_text("polish", self.skill))
