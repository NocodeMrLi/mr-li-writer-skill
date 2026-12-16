import unittest
from unittest.mock import Mock
from scripts.story_research import research, selection, queries, pitch_request
from scripts.writer import draft_request, compose
from scripts.editorial_focus import focus


class StoryTests(unittest.TestCase):
    brief = "根据链接写一篇公众号文章"
    source = "https://example.org/a\nL0: 开馆延后。\nL3:  \nhttps://example.org/b\nL0: 旧馆仍开门。"

    def test_questions_are_not_facts(self):
        reply = '{"question":"去错地方怎么办？","point":"凭空推断", "lines":[2,4,99,false,2]}'
        prompt = draft_request(self.brief, self.source, reply)
        self.assertNotIn("去错地方", prompt)
        self.assertNotIn("凭空推断", prompt)
        self.assertIn("4. 旧馆仍开门", pitch_request(self.brief, self.source))
        self.assertIn("https://example.org/b\n旧馆仍开门。", prompt)
        self.assertEqual(selection(self.source, '{"lines":[0,-9,false]}'), [])
        self.assertIn(self.source, draft_request(self.brief, self.source, "损坏"))

    def test_private_and_offline(self):
        respond, lookup = Mock(), Mock()
        for brief in ("只根据原文写", "不要联网", "不要补充", "仅用给定资料"):
            self.assertEqual(research(brief, self.source, respond, lookup), self.source)
        self.assertEqual(research(self.brief, self.source, respond), self.source)
        with self.assertRaises(ValueError):
            research(self.brief, "https://example.org", respond, lookup)
        respond.assert_not_called()
        lookup.assert_not_called()

    def test_host_controls_retrieval(self):
        self.assertEqual(queries('["查原公告","查原公告","查新地址"]'), ["查原公告","查新地址"])
        lookup = Mock(return_value=[("https://example.org/new", "新版说明"), ("", "伪造")])
        source = research(self.brief, self.source, Mock(return_value="1. 查原公告"), lookup)
        lookup.assert_called_once_with(["查原公告"])
        self.assertTrue(source.endswith("https://example.org/new\n新版说明"))
        self.assertNotIn("赶上", focus(self.brief, "新版软件发布。下午四点关闭窗口。"))

    def test_draft_only_sees_selection_review_sees_everything(self):
        article = "# 旧馆仍开门\n\n旧馆仍开门。"
        calls = {}
        def respond(key, prompt):
            calls[key] = prompt
            return {"read": '{"lines":[4]}', "draft":article, "reader":"OK",
                    "desk":article, "review":"OK"}[key]
        self.assertEqual(compose(self.brief, self.source, respond), article)
        self.assertNotIn("开馆延后", calls["draft"])
        self.assertNotIn("example.org", calls["reader"])
        self.assertIn("开馆延后", calls["desk"])
        self.assertNotIn("resolve", calls)

    def test_unconfirmed_leads_cannot_reappear_in_fallback(self):
        from scripts.story_research import verified_text
        source = self.source + "\n搜索摘要（未经原页确认，不做事实依据）\n尚未核实的猜测\nhttps://example.org/c\n补充报道"
        self.assertNotIn("尚未核实", verified_text(source))
        for reading in ("", "invalid", "[1,2,3,4,5,6]"):
            prompt = draft_request(self.brief, source, reading)
            self.assertNotIn("尚未核实", prompt)
            self.assertIn("补充报道", prompt)

    def test_editor_reads_candidate_and_retry_does_not_reintroduce_sources(self):
        article = "# 旧馆仍开门\n\n旧馆仍开门。"
        for external in (True, False):
            calls = {}
            def respond(key, prompt):
                calls[key] = prompt
                return {"read": '{"lines":[4]}', "draft": article, "reader": "OK",
                        "desk": article, "review": "标题重复", "revise": article + "有988本书。",
                        "revise-retry": article}[key]
            editor = Mock(return_value="标题重复") if external else ""
            self.assertEqual(compose(self.brief, self.source, respond, feedback=editor), article)
            self.assertEqual("review" in calls, not external)
            if external:
                editor.assert_called_once_with(article)
            self.assertIn("标题重复", calls["revise"])
            self.assertNotIn("开馆延后", calls["revise-retry"])

    def test_followup_uses_latest_text_and_fails_closed(self):
        from scripts.writer import revise_story
        article = "# 旧馆仍开门\n\n旧馆仍开门。"
        respond = Mock(return_value=article + "有988本书。")
        with self.assertRaises(ValueError):
            revise_story(self.brief, self.source, article, "删掉重复", respond)
        self.assertIn(article, respond.call_args.args[1])
        self.assertEqual(respond.call_count, 2)

    def test_remove_before_repair(self):
        from scripts.writer import revise_story
        good = "# 旧馆仍开门\n\n旧馆仍开门。"
        extra = "新馆肯定不开了。"
        respond = Mock(side_effect=[good + extra, good])
        args = (self.brief, self.source, good + extra)
        self.assertEqual(revise_story(*args, "", respond, cuts=[extra]), good)
        respond.assert_not_called()
        self.assertEqual(revise_story(*args, "核对衔接", respond, cuts=[extra]), good)
        self.assertEqual(respond.call_count, 2)
        for call in respond.call_args_list:
            self.assertNotIn(extra, call.args[1])

    def test_release_checks_earlier_work(self):
        from scripts.story_research import search_request
        self.assertIn("旧版", search_request(self.brief, "软件上线新版本"))
        self.assertNotIn("旧版", search_request(self.brief, "音乐节开场"))
