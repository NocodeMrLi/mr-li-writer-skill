import json
import unittest
from unittest.mock import Mock
from scripts.story_research import research, selection, queries, pitch_request
from scripts.writer import draft_request, compose
from scripts.editorial_focus import focus


def audit(*edits):
    return json.dumps({"checks": ["标题有据", "正文已核对"], "edits": list(edits)})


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
                    "desk":article, "review":"OK", "audit":audit()}[key]
        self.assertEqual(compose(self.brief, self.source, respond, feedback=lambda _: ""), article)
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
                        "revise-retry": article, "audit": audit()}[key]
            editor = Mock(return_value="标题重复") if external else ""
            self.assertEqual(compose(self.brief, self.source, respond, feedback=editor), article)
            self.assertNotIn("review", calls)
            self.assertEqual("audit" in calls, not external)
            if external:
                editor.assert_called_once_with(article)
                self.assertIn("标题重复", calls["revise"])
                self.assertNotIn("开馆延后", calls["revise-retry"])
            else:
                self.assertEqual(list(calls), ["read", "draft", "audit"])
                self.assertIn("开馆延后", calls["audit"])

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

    def test_check_without_editor(self):
        article = "# 旧馆仍开门\n\n旧馆仍开门。"
        calls = {}
        def respond(key, prompt):
            calls[key] = prompt
            return {"read": '{"lines":[4]}', "draft": article + "新馆不会开了。",
                    "audit": audit({"old": "新馆不会开了。", "new": ""}),
                    "audit-2": audit()}[key]
        self.assertEqual(compose(self.brief, self.source, respond), article)
        self.assertIn("新馆不会开了。", calls["audit"])
        self.assertIn("开馆延后", calls["audit"])
        self.assertNotIn("新馆不会开了。", calls["audit-2"])

    def test_bounded_rechecks_and_atomic_retry(self):
        from scripts.story_check import audit_story
        article = "# 旧馆仍开门\n\n旧馆仍开门。"
        swap = audit({"old": "仍开门。", "new": "还开着。"})
        respond = Mock(side_effect=[audit({"old": "仍开门。", "new": "开门到10点。"}),
                                    swap, audit()])
        self.assertTrue(audit_story(self.brief, self.source, article, respond).endswith("还开着。"))
        self.assertEqual([c.args[0] for c in respond.call_args_list], ["audit", "audit-fix-1", "audit-2"])
        self.assertNotIn("10点", respond.call_args.args[1])
        for replies in (["缺答", "oops"], ["OK", '{"checks":["标题"],"edits":[]}'],
                        [swap, audit({"old": "还开着。", "new": "仍开门。"})]):
            with self.assertRaises(ValueError):
                audit_story(self.brief, self.source, article, Mock(side_effect=replies))

    def test_audit_tolerates_only_structural_trailing_commas(self):
        from scripts.story_check import audit_story
        article = "# 旧馆仍开门\n\n旧馆仍开门。"
        reply = '{"checks":["标题","正文",],"edits":[{"old":"旧馆仍开门。","new":"旧馆照常开门。",},],}'
        respond = Mock(side_effect=[reply, audit()])
        self.assertTrue(audit_story(self.brief, self.source, article, respond).endswith("旧馆照常开门。"))
        respond = Mock(side_effect=[audit({"old": "旧馆仍开门。", "new": "代码为a,]b。"}), audit()])
        self.assertIn("a,]b", audit_story(self.brief, self.source, article, respond))

    def test_public_account_short_request_uses_same_automatic_review(self):
        from scripts.writer import _story
        self.assertTrue(_story("根据链接写篇公众号", self.source))
        for brief in ("只改标点", "把链接改写成公众号", "根据链接给公众号写详细对比"):
            self.assertFalse(_story(brief, self.source))

    def test_selected_excerpt_keeps_identity_and_date_from_own_page(self):
        source = "https://a.test\n开馆\n2026-05-01\n甲馆\nhttps://b.test\n闭馆\n2026-06-15\n本馆维修。"
        self.assertEqual(selection(source, '{"lines":[8]}'),
                         ["https://b.test", "闭馆", "2026-06-15", "本馆维修。"])
        self.assertEqual(selection(source, '{"lines":[2,3,4]}'),
                         ["https://a.test", "开馆", "2026-05-01", "甲馆"])

    def test_keep_lead_for_anaphora_and_check_publication_date(self):
        from scripts.story_check import audit_story
        lead = "市美术馆面向全市中学生举办了一次公益展览。"
        source = "https://x.test\n画展\n2026-06-01\n日报\n" + lead + "\n本次展览免费。"
        self.assertIn(lead, selection(source, '{"lines":[6]}'))
        bad = "# 画展\n\n市美术馆6月1日举行画展。"
        respond = Mock(side_effect=[audit(), audit({"old": "6月1日", "new": ""}), audit()])
        self.assertNotIn("6月1日", audit_story(self.brief, source, bad, respond))
        self.assertEqual(bad, audit_story(self.brief, source + "\n6月1日举行画展。", bad, Mock(return_value=audit())))


class HostLookupTests(unittest.TestCase):
    def test_search_output_formats(self):
        for raw in ('["旧版公告"\n"同行实测"]', '```json\n["旧版公告", "同行实测"]\n```',
                    '["旧版公告"]\n["同行实测"]', '```\n旧版公告\n同行实测\n```'):
            self.assertEqual(queries(raw), ["旧版公告", "同行实测"])

    def test_lookup_precedes_selection_and_audit(self):
        replies = {"search": "旧版公告", "read": "[]", "draft": "# 开馆\n\n旧馆仍开门。", "audit": audit()}
        calls = {}
        def respond(stage, text):
            calls[stage] = text
            return replies[stage]
        lookup = Mock(return_value=[("https://example.org/old", "旧馆此前也开放。")])
        compose(StoryTests.brief, StoryTests.source, respond, lookup=lookup)
        lookup.assert_called_once_with(["旧版公告"])
        self.assertEqual(list(calls), list(replies))
        for stage in ("read", "draft", "audit"):
            self.assertIn("旧馆此前也开放", calls[stage])
        calls.clear()
        compose("只根据原文写公众号文章", StoryTests.source, respond, lookup=lookup)
        self.assertNotIn("search", calls)
        self.assertEqual(lookup.call_count, 1)
