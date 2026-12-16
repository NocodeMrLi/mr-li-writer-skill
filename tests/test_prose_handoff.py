"""The author's first lines are editable prose, never a new source."""
import json
import unittest

from scripts.story_research import reconsider
from scripts.writer import draft_request, write


class ProseHandoff(unittest.TestCase):
    brief = "根据链接写一篇公众号文章"
    source = "https://news.test/report\n周六开放书库。周日只开放阅览室。"
    answer = "要是想去书库翻翻，别等到周日。"

    def test_author_can_keep_explanation_without_new_calls_or_position(self):
        stages = []
        article = "# 借书选哪天\n\n周末两天都能看书。\n\n" + self.answer

        def respond(stage, prompt):
            stages.append(stage)
            if stage == "read":
                return '{"intent":"周末两天都能借书"}'
            if stage == "reconsider":
                self.assertIn("一小段正文", prompt)
                return json.dumps(dict(lines=[2], anchors=[dict(line=2, text="周六开放"),
                                                            dict(line=2, text="只开放阅览室")],
                                       understanding=dict(answer=self.answer, basis=[2])))
            self.assertEqual(stage, "draft")
            self.assertIn("◆ 周六开放书库。周日只开放阅览室。", prompt)
            self.assertNotIn("周末两天都能借书", prompt)
            self.assertEqual(prompt.count(self.answer), 1)
            self.assertIn("正文草稿", prompt)
            return article
        self.assertEqual(write(self.brief, self.source, respond), article)
        self.assertEqual(stages, ["read", "reconsider", "draft"])

    def test_missing_qualification_does_not_promote_a_partial_explanation(self):
        view = dict(answer=self.answer, basis=["周六开放"], qualification="周日闭馆")
        prompt = draft_request(self.brief, self.source, intent=view)
        self.assertNotIn(self.answer, prompt)
        self.assertNotIn("正文草稿", prompt)

    def test_draft_is_not_spliced_in_after_author_discards_it(self):
        def respond(stage, prompt):
            if stage == "read":
                return '{"intent":"借书"}'
            if stage == "reconsider":
                return json.dumps(dict(lines=[2], anchors=[dict(line=2, text="只开放阅览室")],
                                       understanding=dict(answer=self.answer, basis=[2])))
            return "# 去哪儿看书\n\n周日只开放阅览室。"
        self.assertNotIn(self.answer, write(self.brief, self.source, respond))

class FragmentRecovery(unittest.TestCase):
    def test_partial_reply_keeps_qualifier_and_checks_number_as_a_whole(self):
        src = "https://example.org/a\n报名人数达到120人。\n只有12人到场。"
        first = json.dumps(dict(lines=[2,3], anchors=[dict(line=2,text="报名人数"),dict(line=3,text="只有12人")],
                                understanding="缺少依据"))
        for count in ("12","2","120","1200"):
            reply = json.dumps(dict(understanding=dict(answer=f"最后只有{count}人到场。",basis=[3],qualify=[2])))
            replies = iter([first,reply])
            reading, idea = reconsider("按链接写篇文章",src,'{"intent":"到场情况"}',lambda *_:next(replies))
            if count=="12":
                self.assertEqual(idea["qualification"], "报名人数达到120人。")
                self.assertIn("正文草稿",draft_request("根据链接写一篇公众号文章",src,reading,intent=idea))
            else:
                self.assertFalse(idea)
