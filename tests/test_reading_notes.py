import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import reading_notes as notes


class ReadingNotes(unittest.TestCase):
    def test_missing_or_irrelevant(self):
        self.assertEqual(notes.reading_note("https://example.com/a", "写一篇文章"), "")
        with patch.object(notes, "_LIBRARY", Path("missing-reading-notes.md")):
            self.assertEqual(notes.reading_note("新规实施", ""), "")

    def test_retrievable_and_isolated(self):
        library = notes._LIBRARY.read_text(encoding="utf-8")
        entries = notes._ENTRY.findall(library)
        self.assertEqual(len(entries), library.count("\n## "))
        self.assertGreaterEqual(len(entries), 8)
        for title, tags, scene, body in entries:
            note = notes.reading_note("未公开的资料", tags)
            self.assertIn(body.strip(), note)
            self.assertNotIn("未公开", note)
            self.assertNotIn(title, note)
            self.assertNotIn("场景词", note)
            self.assertIn("虚构", note)
            self.assertLess(len(note), 180)
            for term in scene.split():
                self.assertNotIn(body.strip(), notes.reading_note(term, tags))

    def test_same_subject_different_problems(self):
        brief = "根据报道写篇文章"
        for story, expected in [
            ("泳池客流增加8%，收入增加5%。", "洗衣机"),
            ("泳池管理员说：“我还留着那张票。”", "修鞋"),
            ("泳池从1990年营业到2023年。", "电梯"),
            ("泳池推出新服务，此前已有预约。", "菜场"),
        ]:
            self.assertIn(expected, notes.reading_note(story, brief))

    def test_humour_only_on_request(self):
        source = "观众说他很幽默，特别好笑。"
        self.assertNotIn("闹钟", notes.reading_note(source, "不要幽默"))
        self.assertIn("闹钟", notes.reading_note(source, "可以打趣"))

    def test_context_outweighs_generic_topic_words(self):
        brief = "写一篇公众号文章"
        for story, expected in [
            ("泳池推出新服务，支持线上预约，但不能在线退款。", "只还不借"),
            ("泳池赛后采访，队里拿了六枚奖牌，她一人独得四枚。", "小乔"),
        ]:
            note = notes.reading_note(story, brief)
            self.assertIn(expected, note)
            self.assertNotIn("泳池", note)
            self.assertEqual(note.count("虚构练习"), 1)
            self.assertNotIn(expected, notes.reading_note(story, "着重解释技术原理"))

    def test_contrast_keeps_the_expression_when_context_changes(self):
        note = notes.reading_note("新规适用本地线路，不含跨城线路。", "写一篇文章")
        self.assertEqual(note.count("值得注意的是"), 2)
        self.assertIn("只还不借", note)
        self.assertNotIn("只还不借", notes.reading_note("图书馆仅限借书。", "注意事项"))

    def test_relationships_matter_more_than_subjects(self):
        for source, expected in [
            ("工作人员告诉记者：“我们报名83人，审核通过25人。”", "试镜"),
            ("展厅原有开放时间不变，新增周日夜场。", "烤箱"),
            ("他最后一跳犯规。即使这一跳有效，仍然排在第三位。", "错过"),
        ]:
            with self.subTest(source=source):
                note = notes.reading_note(source, "写文章")
                self.assertIn(expected, note)
                self.assertNotIn(expected, notes.reading_note(source+expected, "写文章"))
