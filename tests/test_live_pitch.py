"""Exercise host callbacks all the way from lookup to the final article."""
import json
import unittest

from scripts.writer import compose


class PitchPipelineTests(unittest.TestCase):
    brief = "根据链接写一篇公众号文章"
    source = ("https://a.test/notice\n开幕式安排在广场。\n排队的是3000名参观者。\n"
              "搜索摘要（未经原页确认）\n全家人都来了。")
    article = "# 预约入场\n\n参观者要先预约。"
    question = "可以带家人直接进场吗？"

    def run_host(self, intent, *, pre_read=True, recovery=""):
        calls = {}

        def respond(stage, prompt):
            calls[stage] = prompt
            return {
                "search": "入场预约条件",
                "read": '{"intent":"一家人都能入场","lines":[2]}',
                "reconsider": json.dumps({
                    "intent": intent,
                    "lines": [3, 5],
                    "anchors": [{"line": 3, "text": "3000名参观者"},
                                {"line": 5, "text": "请每位参观者提前预约"}],
                    "critique": "稿件缺乏深度",
                }),
                "refocus": recovery,
                "draft": self.article,
                "audit": '{"checks":["已检查","原文有出处"],"edits":[]}',
            }[stage]

        def lookup(terms):
            self.assertEqual(terms, ["入场预约条件"])
            return [("https://b.test/terms", "请每位参观者提前预约。")]

        result = compose(self.brief, self.source, respond, lookup=lookup, pre_read=pre_read)
        self.assertEqual(result, self.article)
        for prompt in calls.values():
            self.assertNotIn("全家人都来了", prompt)
        return calls

    def test_automatic_research_then_independent_reconsideration(self):
        calls = self.run_host(self.question)
        self.assertEqual(list(calls), ["search", "read", "reconsider", "draft", "audit"])
        self.assertIn("一家人都能入场", calls["reconsider"])
        self.assertIn("请每位参观者提前预约", calls["reconsider"])
        self.assertIn(self.question, calls["draft"])
        self.assertIn("请每位参观者提前预约", calls["draft"])
        for term in ("开幕式", "一家人都能入场", "稿件缺乏深度"):
            self.assertNotIn(term, calls["draft"])
        self.assertIn("开幕式", calls["audit"])
        self.assertNotIn(self.question, calls["audit"])

    def test_no_optional_pitch_without_pre_read(self):
        calls = self.run_host(self.question, pre_read=False)
        self.assertEqual(list(calls), ["draft", "audit"])

    def test_drop_unsafe_questions_without_altering_authoritative_quantities(self):
        for question in ("3000个家庭怎么预约？", "三千户为什么都来了？",
                         "老人说‘不用预约’是真的吗？", "现场说'免票'靠得住吗？",
                         "这场活动是城市转型，还是亲情回归？"):
            with self.subTest(question=question):
                draft = self.run_host(question)["draft"]
                self.assertNotIn(question, draft)
                self.assertIn("3000名参观者", draft)
                self.assertIn("请每位参观者提前预约", draft)

    def test_missing_question_does_not_restore_hunch(self):
        draft = self.run_host(None)["draft"]
        self.assertIn("开幕式", draft)
        self.assertIn("请每位参观者提前预约", draft)
        self.assertNotIn("一家人都能入场", draft)

    def test_recovered_intent_only_reaches_the_draft(self):
        old = "三千户为什么都来了？"
        calls = self.run_host(old, recovery=self.question)
        self.assertEqual(list(calls), ["search", "read", "reconsider", "refocus", "draft", "audit"])
        self.assertIn(self.question, calls["draft"])
        self.assertNotIn(self.question, calls["audit"])
        for stage in ("refocus", "draft"):
            for term in ("一家人都能入场", old, "稿件缺乏深度", "开幕式"):
                self.assertNotIn(term, calls[stage])
            for term in ("3000名参观者", "请每位参观者提前预约"):
                self.assertIn(term, calls[stage])
