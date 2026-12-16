"""Regression cases for misleading excerpts and incomplete publication checks."""
import json
import unittest
from unittest.mock import Mock

from scripts.story_check import _reader_risks, audit_story
from scripts.story_research import evidence_packet, reconsider, research, verified_text


def review(*pairs, **fields):
    return json.dumps({
        "checks": ["核对标题", "核对正文"],
        "edits": [{"old": old, "new": new} for old, new in pairs],
        **fields,
    }, ensure_ascii=False)


class LateReviewTests(unittest.TestCase):
    source = "剧院照常开门，旧票仍可使用。"
    initial = "# 新通知\n演出改期，旧票作废。有人没赶上。"
    changes = [review(("旧票作废", "旧票可用")), review(("演出改期", "剧院开门")),
               review(("新通知", "剧院通知")), review(("有人没赶上。", ""))]
    broken = '{"checks":["标题","原文说"旧票有效""],"edits":[]}'

    def run_audit(self, replies):
        return audit_story("写文章", self.source, self.initial, Mock(side_effect=replies))

    def test_a_final_syntax_retry_reads_the_actual_article_only_once(self):
        stages = {}
        replies = iter(self.changes + [self.broken, review()])

        def respond(stage, prompt):
            stages[stage] = prompt
            return next(replies)

        result = audit_story("写文章", self.source, self.initial, respond)
        self.assertEqual(result, "# 剧院通知\n剧院开门，旧票可用。")
        self.assertIn(result, stages["audit-final-format"])
        self.assertNotIn(self.broken, stages["audit-final-format"])
        for bad in (self.broken, review(("旧票可用", "旧票作废")), review(redraft="事实存疑")):
            with self.assertRaisesRegex(ValueError, "audit-final"):
                self.run_audit(self.changes + [self.broken, bad])

    def test_a_trailing_concern_cannot_be_erased_by_a_new_vote(self):
        for reply in (review() + "\n票据存疑", "```json\n" + review() + "\n```\n还有异议",
                      self.broken + "\n原文没有说过能用旧票。"):
            with self.subTest(reply=reply), self.assertRaises(ValueError):
                self.run_audit(self.changes[:3] + [reply, review()])

    def test_clearance_shape_does_not_depend_on_field_order(self):
        broken = self.broken.replace('{"checks"', '{"redraft": null, "checks"')
        result = self.run_audit(self.changes + [broken, review()])
        self.assertEqual(result, "# 剧院通知\n剧院开门，旧票可用。")

    def test_a_second_edits_field_must_not_replace_an_objection(self):
        response = review(("旧票可用", "旧票不一定能用"))[:-1] + ', "edits":[]}'
        for reply in (response, '{"checks":["标题","正文","redraft":"内容不实"],"edits":[]}'):
            with self.subTest(reply=reply), self.assertRaises(ValueError):
                self.run_audit(self.changes[:3] + [reply, review()])

    def test_invented_dialogue_in_a_first_draft_requires_a_new_review(self):
        source = "工作人员表示，演出当晚可凭旧票入场。"
        line = "工作人员说：“拿旧票随时都能进。”"
        draft = "# 旧票怎么办\n" + line
        with self.assertRaisesRegex(ValueError, "引语"):
            audit_story("写文章", source, draft, Mock(return_value=review()))
        respond = Mock(side_effect=[review(), review((line, source)), review()])
        revised = audit_story("写文章", source, draft, respond)
        self.assertEqual(revised, "# 旧票怎么办\n" + source)
        self.assertIn(revised, respond.call_args.args[1])

    def test_direct_speech_attested_in_the_source_can_pass(self):
        source = "“凭旧票入场。”工作人员说。"
        draft = "# 旧票怎么办\n工作人员说：“凭旧票入场。”"
        self.assertEqual(audit_story("写文章", source, draft, Mock(return_value=review())), draft)

    def test_a_search_lead_is_not_a_source_for_an_attributed_quote(self):
        source = "记者在门口见到工作人员。\n搜索摘要（未经原页确认）\n工作人员说：“凭旧票入场。”"
        draft = "# 旧票怎么办\n工作人员说：“凭旧票入场。”"
        with self.assertRaisesRegex(ValueError, "引语"):
            audit_story("写文章", source, draft, Mock(return_value=review()))


class IntervalTests(unittest.TestCase):
    def test_partial_evidence_cannot_shorten_a_wait(self):
        for raw, claimed in (("11天后", "1天后"), ("十二周后", "二周后"), ("1.5天后", "5天后")):
            source = f"报名{raw}开赛。"
            for evidence in (source, claimed + "开赛。"):
                for title in (claimed + "开赛", "报名" + claimed + "开赛"):
                    draft = f"# {title}\n正式开赛。"
                    with self.subTest(source=source, evidence=evidence, title=title), \
                            self.assertRaisesRegex(ValueError, "interval_evidence"):
                        audit_story("写文章", source, draft, Mock(return_value=review(interval_evidence=[evidence])))

    def test_complete_evidence_does_not_require_copying_the_whole_line(self):
        source = "主办方确认报名11天后正式开赛。"
        draft = "# 报名11天后比赛开始\n正式开赛。"
        reply = review(interval_evidence=["11天后正式开赛"])
        self.assertEqual(audit_story("写文章", source, draft, Mock(return_value=reply)), draft)


class EventStatusTests(unittest.TestCase):
    def test_reservations_cannot_turn_into_arrivals_through_formatting_or_a_role(self):
        for source, story in (
            ("37位志愿者报名。", "37位志愿者实际到场。"),
            ("1,230人完成预约。", "1230人已全部到场。"),
            ("37人已报名。", "**37人**到场。"),
            ("37人已报名。", "演出怎么样？37人已到场。"),
        ):
            with self.subTest(story=story), self.assertRaisesRegex(ValueError, "进展"):
                audit_story("写文章", source, "# 活动现场\n" + story, Mock(return_value=review()))

    def test_uncertainty_and_unrelated_counts_do_not_trigger_a_veto(self):
        for source, story in (
            ("37人已报名。", "还不知道有没有37人到场。"),
            ("37位志愿者报名。", "无法确认37位志愿者实际到场。"),
            ("1,230人完成预约。", "230人到场。"),
            ("第37人完成登记。", "37人到场。"),
            ("37位志愿者报名。", "37位观众到场。"),
        ):
            draft = "# 活动现场\n" + story
            with self.subTest(story=story):
                self.assertEqual(audit_story("写文章", source, draft, Mock(return_value=review())), draft)

    def test_implied_old_rules_and_inferred_intent_reach_the_editor(self):
        for source, claim in (
            ("新增团体预约。", "现在不再只限于个人预约了。"),
            ("她说下次会考虑换路线。", "她这次是有意绕远的。"),
        ):
            self.assertIn(claim, [sentence for _, sentence in _reader_risks(source, claim)])
            self.assertFalse(list(_reader_risks(source + claim, claim)))


class SourceHandoffTests(unittest.TestCase):
    def test_explicit_search_restrictions_are_respected_by_the_lookup_hook(self):
        source = "https://example.org/a\n周五开馆。"
        for brief in ("不要搜索", "请勿上网查证", "禁止网络检索", "不许搜资料", "只看原文写", "无需联网",
                      "只基于这些材料", "不要外查"):
            with self.subTest(brief=brief):
                result = research(brief, source, lambda *_: "开放时间查询",
                                  lambda _: self.fail("不应触发补充检索"))
                self.assertEqual(result, source)

    def test_a_restriction_on_the_article_does_not_cancel_an_explicit_lookup(self):
        source = "https://example.org/a\n周五开馆。"
        for brief in ("不要写宣传语，联网检索原公告", "不要只根据原文，补查公告", "报道说“不联网”，请搜公告"):
            with self.subTest(brief=brief):
                result = research(brief, source, lambda *_: "开放时间查询",
                                  lambda _: [("https://b.test/", "须凭预约前往。")])
                self.assertIn("须凭预约前往。", result)

    def test_embedded_leads_are_excluded_even_in_direct_research(self):
        report = "https://a.test/\n周五开馆。"
        snippet = "\n搜索摘要（未经原页确认）\n全天免费。"
        def respond(stage, text):
            self.assertNotIn("全天免费", text)
            return "开放时间查询"
        result = research("写一篇文章", report + snippet, respond,
                          lambda _: [("https://b.test/", "凭预约入馆。" + snippet)])
        self.assertEqual(result, report + "\nhttps://b.test/\n凭预约入馆。")
        with self.assertRaisesRegex(ValueError, "缺少报道正文"):
            research("只用原文", "https://a.test/" + snippet, respond)

    def test_numbered_or_ascii_snippet_markers_end_at_the_next_source(self):
        for marker in ("L12: 搜索摘要（未经原页确认）", "搜索摘要(未经原页确认)"):
            source = f"周一闭馆。\n{marker}\n全年开放。\nhttps://example.org/b\n周日照常。"
            self.assertEqual(verified_text(source), "周一闭馆。\nhttps://example.org/b\n周日照常。")

    def test_unit_changes_are_not_passed_to_the_author_as_an_explanation(self):
        for measured, claimed in (("37人次", "37人"), ("2个小时", "2个月"), ("6辆", "6台"), ("37 人次", "37 人"),
                                  ("12万元", "12万户"), ("五万户", "五万人"), ("12%", "12‰")):
            source = f"https://a.test/\n到目前为止共计{measured}。"
            idea = f"按这个说法，已有{claimed}。"
            data = {"lines": [2], "anchors": [{"line": 2, "text": "到目前为止"}],
                    "understanding": {"answer": idea, "basis": [2]}}
            def respond(stage, prompt):
                return json.dumps(data) if stage == "reconsider" else "{}"
            with self.subTest(measured=measured, claimed=claimed):
                pointers, view = reconsider("写文章", source, '{"intent":"总体进展"}', respond)
                self.assertFalse(view)
                self.assertIn(measured, evidence_packet(source, pointers))

    def test_explicit_exceptions_in_a_selected_paragraph_stay_with_the_claim(self):
        selection = '{"lines":[2],"anchors":[{"line":2,"text":"入场免费"}]}'
        for separator in ("", "\n"):
            for condition in ("但须提前两天预约。", "仅限本市居民。", "未满十六岁者需监护人陪同。"):
                source = "https://a.test/\n入场免费。" + separator + condition
                self.assertIn(condition, evidence_packet(source, selection))
        other = "https://a.test/\n入场免费。\nhttps://b.test/\n仅限本市居民。"
        self.assertNotIn("本市居民", evidence_packet(other, selection))
