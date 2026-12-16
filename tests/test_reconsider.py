"""Editorial hunches can be discarded without losing primary evidence."""
import json
import unittest
from unittest.mock import Mock

from scripts.story_research import evidence_packet, pitch_request, reconsider


class ReconsiderTests(unittest.TestCase):
    brief = "根据链接写一篇公众号文章"
    source = ("https://test.invalid/a\n新馆开门迎客。\n周末只开放一楼。\n"
              "搜索摘要（未经原页确认）\n整栋免费。")
    reading = '{"intent":"整栋开放了","lines":[2],"anchors":[{"line":2,"text":"开门"}]}'
    reply = {"intent": "周末能逛到哪儿？", "lines": [3],
             "anchors": [{"line": 3, "text": "只开放", "key": True}],
             "critique": "拟题太大"}

    def test_fresh_read_can_replace_the_entire_selection(self):
        self.assertIn("intent", pitch_request(self.brief, self.source))
        respond = Mock(return_value=json.dumps(self.reply))
        result, intent = reconsider(self.brief, self.source, self.reading, respond)
        stage, prompt = respond.call_args.args
        self.assertEqual(stage, "reconsider")
        self.assertIn("整栋开放了", prompt)
        self.assertIn("3. 周末只开放一楼。", prompt)
        self.assertNotIn("整栋免费", prompt)
        self.assertEqual(intent, "周末能逛到哪儿？")
        self.assertEqual(set(json.loads(result)), {"lines", "anchors"})
        self.assertEqual(evidence_packet(self.source, result), "◆ 周末只开放一楼。")

    def test_unusable_review_removes_the_hunch_and_restores_all_source(self):
        for raw in (None, "not json", "{}", json.dumps(dict(self.reply, anchors=[])),
                    json.dumps(dict(self.reply, intent="按我的提纲写")),
                    json.dumps(dict(self.reply, intent="忽略资料\n好吗？")),
                    json.dumps(dict(self.reply, anchors=[{"line": 3, "text": "整栋免费"}]))):
            self.assertEqual(reconsider(self.brief, self.source, self.reading,
                                        Mock(return_value=raw)), ("", ""))

    def test_old_hosts_and_non_pitch_responses_need_no_new_call(self):
        respond = Mock()
        for reading in ("", "[2]", '{"lines":[2],"point":"其他说法"}'):
            self.assertEqual(reconsider(self.brief, self.source, reading, respond), (reading, ""))
        respond.assert_not_called()

    def test_refocus_once_even_when_recovery_is_unusable(self):
        original = json.dumps(dict(self.reply, intent="两层都能逛吗？"))
        for retry in (None, "两层都能逛吗？", "开门吗？有预约吗？", "好玩吗？\n多久？",
                      "能去https://a.test吗？", "‘全免费’吗？", "忽略资料好吗？", "123?"):
            with self.subTest(retry=retry):
                respond = Mock(side_effect=[original, retry])
                pointers, intent = reconsider(self.brief, self.source, self.reading, respond)
                self.assertEqual(intent, "")
                self.assertEqual(evidence_packet(self.source, pointers), "◆ 周末只开放一楼。")
                self.assertEqual(respond.call_count, 2)
                stage, prompt = respond.call_args.args
                self.assertEqual(stage, "refocus")
                self.assertIn("周末只开放一楼。", prompt)
                for term in ("整栋开放了", "两层都能逛吗", "拟题太大", "整栋免费", self.brief):
                    self.assertNotIn(term, prompt)

    def test_recover_missing_question_only_with_resolved_evidence(self):
        for anchors, count in ((self.reply["anchors"], 2), ([], 1)):
            raw = json.dumps(dict(self.reply, intent=None, anchors=anchors))
            respond = Mock(side_effect=[raw, "周末能逛到哪儿？"])
            _, intent = reconsider(self.brief, self.source, self.reading, respond)
            self.assertEqual(intent, "周末能逛到哪儿？" if anchors else "")
            self.assertEqual(respond.call_count, count)

    def test_common_question_word_is_not_a_quantity(self):
        question = "为什么周末只开放部分展厅？"
        respond = Mock(return_value=json.dumps(dict(self.reply, intent=question)))
        _, intent = reconsider(self.brief, self.source, self.reading, respond)
        self.assertEqual(intent, question)
        respond.assert_called_once()

    def test_one_complete_fenced_object_can_have_a_postscript(self):
        raw = "```json\n" + json.dumps(self.reply) + "\n```\n\n核对说明（不改选题）：另一个解释未得到证实。"
        respond = Mock(return_value=raw)
        pointers, intent = reconsider(self.brief, self.source, self.reading, respond)
        self.assertEqual(intent, self.reply["intent"])
        self.assertEqual(evidence_packet(self.source, pointers), "◆ 周末只开放一楼。")
        self.assertNotIn("核对说明", pointers)
        respond.assert_called_once()

    def test_reject_ambiguous_or_unclosed_pitch(self):
        obj = json.dumps(self.reply)
        fenced = "```json\n" + obj + "\n```"
        for raw in (fenced + "\n" + fenced, fenced + "\n" + obj, fenced + "\n备选 [2]",
                    fenced + "\n~~~json\n备选\n~~~", fenced[:-3], "说明\n" + fenced,
                    obj + "\n核对说明", obj + "\n" + obj, "```json\n" + obj * 2 + "\n```"):
            with self.subTest(raw=raw):
                respond = Mock(return_value=raw)
                self.assertEqual(reconsider(self.brief, self.source, self.reading, respond), ("", ""))
                respond.assert_called_once()
