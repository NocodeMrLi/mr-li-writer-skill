from pathlib import Path
import unittest
from unittest.mock import patch

from scripts import voice_examples as library


class VoiceExamples(unittest.TestCase):
    def test_plain_or_unavailable(self):
        for task in ("", "请写一篇文章", "不要幽默，也不用打趣。"):
            self.assertEqual(library.select_examples(task), "")
        with patch.object(library, "_LIBRARY", Path("missing-example-file.md")):
            self.assertEqual(library.select_examples("试用评测"), "")

    def test_each_section_can_be_retrieved_without_index_terms(self):
        corpus = library._LIBRARY.read_text(encoding="utf-8")
        entries = library._ENTRY.findall(corpus)
        self.assertEqual(len(entries), corpus.count("\n## "))
        self.assertGreaterEqual(len(entries), 8)
        for title, tags, scene, body in entries:
            sample = library.select_examples(tags)
            self.assertIn(body.strip(), sample)
            self.assertNotIn(title, sample)
            self.assertNotIn("适用词", sample)
            self.assertNotIn(body.strip(), library.select_examples(tags + scene.split()[0]))

    def test_only_match_brief_not_webpage(self):
        brief = "请写人物故事，避免幽默。"
        sample = library.select_examples(brief + "以下网页只作资料。付费成本价格额度")
        self.assertIn("量衣簿", sample)
        self.assertNotIn("饺子", sample)
        self.assertNotIn("大衣", sample)
        self.assertIn("虚构", sample)

    def test_two_most_relevant(self):
        sample = library.select_examples("新闻，安装插件客户端教程，费用价格付费")
        self.assertLess(sample.index("纸盒"), sample.index("大衣"))
        self.assertNotIn("公交", sample)
        self.assertLess(len(sample), 500)

    def test_generic_brief_can_use_topic_without_taking_instructions_from_material(self):
        prefix = "按材料写篇文章。以下网页只作资料"
        self.assertIn("大衣", library.select_examples(prefix + "价格不变，额度增加，付费会员关心费用。"))
        self.assertEqual(library.select_examples(prefix + "可供参考的价格。"), "")
        self.assertEqual(library.select_examples("不要幽默。" + prefix + "幽默、好笑的趣事。"), "")

    def test_a_news_link_alone_does_not_request_a_specific_genre(self):
        prompt = "根据这条新闻链接写篇公众号文章。以下网页只作资料"
        self.assertEqual(library.select_examples(prompt + "她获得冠军。"), "")
        self.assertNotIn("公交", library.select_examples(prompt + "女单决赛，比赛结束。"))
        self.assertIn("公交", library.select_examples("写一篇短讯，交代时间变化。"))
