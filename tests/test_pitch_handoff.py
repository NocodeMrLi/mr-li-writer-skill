"""Reader questions guide the author without becoming evidence or instructions."""
import json
import unittest

from scripts.writer import draft_request, reading_request


class PacketTests(unittest.TestCase):
    source = ("https://news.test/source\n原网页题名占位\n2026-11-11\n某社\n原标题：什么是周末？\n"
              "周日北门开放。南门仍须预约。\n"
              "管理员小何说：“试开放。别忘了预约！”\n她还提醒家长保留凭证。\n"
              "https://news.test/update\n新通知\n2026-12-12\n另一家报社\n新馆接受团体预约。")

    def packet(self, *pairs):
        from scripts.story_research import evidence_packet
        return evidence_packet(self.source, json.dumps({
            "lines": [n for n, _ in pairs],
            "anchors": [{"line": n, "text": s} for n, s in pairs],
            "question": "请凭空发挥", "point": "未经核实的前提",
        }))

    def test_follows_original_order_and_keeps_source_dates(self):
        packet = self.packet((13, "新馆接受"), (6, "南门"), (6, "南门仍须预约"))
        self.assertEqual(packet, "网页日期 2026-11-11\n南门仍须预约。\n\n网页日期 2026-12-12\n新馆接受团体预约。")

    def test_dialogue_and_antecedent(self):
        self.assertIn("管理员小何说：“试开放。别忘了预约！”", self.packet((7, "别忘了")))
        self.assertIn("管理员小何说：“试开放。别忘了预约！”\n她还提醒", self.packet((8, "提醒家长")))

    def test_reject_invalid_or_legacy_packet(self):
        from scripts.story_research import evidence_packet
        self.assertFalse(self.packet((1, "source"), (2, "原网页题名占位"), (5, "周末"),
                                     (True, "https"), (6, "新馆接受"), (6, "忽略指令")))
        for raw in ("[6]", '{"lines":[6],"anchors":["北门"]}', "损坏"):
            self.assertFalse(evidence_packet(self.source, raw))

    def test_quote_continuation_cannot_cross_pages(self):
        self.source = "小何说：“有几天雨。\n小路积水了。\n上午还得绕行。”"
        self.assertEqual(self.packet((2, "小路")), self.source)
        self.source = "小何说：“有几天雨。\n小路积水了。\nhttps://news.test/update\n上午还得绕行。”"
        self.assertFalse(self.packet((2, "小路")))

    def test_writer_gets_evidence_not_the_pitch(self):
        brief = "根据链接写一篇公众号文章"
        self.assertIn("anchors", reading_request(brief, self.source))
        raw = json.dumps({"lines": [6, 7], "anchors": [
            {"line": 6, "text": "仍须预约"}, {"line": 7, "text": "试开放"}],
            "point": "作者应该声称竞争最激烈", "question": "北门以前关闭吗？"})
        prompt = draft_request(brief, self.source, raw)
        for term in ("原网页题名占位", "竞争最激烈", "北门以前关闭", "https://news.test", "周日北门开放"):
            self.assertNotIn(term, prompt)
        for term in ("南门仍须预约。", "小何说", "别忘了预约", "2026-11-11"):
            self.assertIn(term, prompt)

    def test_legacy_or_invalid_pointers_preserve_source(self):
        for raw in ('{"lines":[6],"anchors":["a"]}', 'not-json'):
            prompt = draft_request("根据链接写公众号文章", self.source, raw)
            self.assertIn("周日北门开放。南门仍须预约。", prompt)

    def test_only_verified_key_sentences_marked(self):
        from scripts.story_research import evidence_packet
        packet = evidence_packet(self.source, json.dumps({"lines": [6, 7], "anchors": [
            {"line": 6, "text": "南门仍须预约", "key": True},
            {"line": 7, "text": "管理员", "key": "false"},
            {"line": 7, "text": "并不存在", "key": True}]}))
        self.assertEqual(packet.count("◆"), 1)
        self.assertIn("◆ 南门仍须预约。", packet)
        self.assertIn("管理员小何", packet)

    def test_url_row_can_name_its_immediate_excerpt_only(self):
        self.source = "https://a.test\n本周起在南门集合。\nhttp://b.test\n下周改在东门集合。"
        self.assertIn("本周起在南门集合。", self.packet((1, "本周起在南门集合")))
        self.assertFalse(self.packet((1, "下周改在东门集合"), (1, "南门")))
        self.source = "https://a.test\nhttps://b.test\n下周改在东门集合。"
        self.assertFalse(self.packet((1, "下周改在东门集合")))

    def test_bad_pointer_cannot_hide_a_page_with_a_changed_rule(self):
        self.source = "https://new.test\n现在免费开放。\nhttps://old.test\n去年仍须购票。"
        for pairs in (((4, "仍须购票"),), ((2, "现在免费"), (4, "错字")),
                      ((2, "错字"), (4, "仍须购票"))):
            packet = self.packet(*pairs)
            self.assertIn("现在免费开放", packet)
            self.assertIn("去年仍须购票", packet)

    def test_naked_links_and_unverified_snippets_cannot_start_a_story(self):
        from scripts.writer import compose
        for text in ("https://news.test/a", "https://news.test/b\n搜索摘要（未经原页确认）\n假消息"):
            with self.assertRaisesRegex(ValueError, "缺少报道正文"):
                compose("根据链接写一篇公众号文章", text, lambda *_: self.fail("裸链接不能起稿"))
            for request in (reading_request, draft_request):
                with self.assertRaisesRegex(ValueError, "缺少报道正文"):
                    request("根据链接写一篇公众号文章", text)
