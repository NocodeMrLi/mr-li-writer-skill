import json
import unittest
from unittest.mock import Mock

from scripts.story_check import audit_story


def verdict(article, **fields):
    count = len([s for s in article.splitlines() if s.strip()])
    return json.dumps({"checks": ["依据已核"] * count, "edits": [], **fields})


class FeatureAuditTests(unittest.TestCase):
    source = "雨天改在室内。观众需要重新选座。未确认座位可以申请退款。" * 12
    brief = "根据链接写一篇公众号文章"
    news = "# 演出改在室内\n\n下雨了，演出改在室内。"
    article = "# 要不要重新选座\n\n" + "买票时看中的座位换了，观众还有重新选择的机会。" * 9

    def test_unfinished_or_copied_draft_resubmitted_even_if_cleared(self):
        for initial in (self.news, "# 演出调整\n\n" + self.source):
            respond = Mock(side_effect=[verdict(initial), self.article, verdict(self.article)])
            result = audit_story(self.brief, self.source, initial, respond)
            self.assertEqual(result, self.article)
            self.assertEqual([c.args[0] for c in respond.call_args_list],
                             ["audit", "feature-redraft", "audit-2"])
            self.assertIn(self.article, respond.call_args.args[1])

    def test_editor_can_return_whole_story_for_missing_reasoning(self):
        reason = "作者靠虚构亲历支撑判断"
        reply = verdict(self.article, redraft=reason)
        corrected = self.article.replace("观众", "大家")
        respond = Mock(side_effect=[reply, corrected, verdict(corrected)])
        self.assertEqual(audit_story(self.brief, self.source, self.article, respond), corrected)
        self.assertIn(reason, respond.call_args_list[1].args[1])
        self.assertIn("redraft", respond.call_args_list[0].args[1])

    def test_never_deliver_unsafe_or_unresolved_rewrite(self):
        for replies in ([self.article + "退99元。"], [self.news], ["# 标题"],
                        [self.article, verdict(self.article, redraft="仍然只是复述")]):
            with self.assertRaises(ValueError):
                audit_story(self.brief, self.source, self.news,
                            Mock(side_effect=[verdict(self.news), *replies]))

    def test_explicit_short_news_does_not_expand(self):
        respond = Mock(return_value=verdict(self.news))
        self.assertEqual(audit_story("写一条简讯", self.source, self.news, respond), self.news)
        self.assertNotIn("redraft", respond.call_args.args[1])
        self.assertEqual(respond.call_count, 1)

    def test_null_redraft_still_requires_valid_edits_and_recheck(self):
        edit = {"old": "改在室内", "new": "转到室内"}
        draft = "# 通知\n\n下雨了，演出改在室内。"
        corrected = draft.replace("改在室内", "转到室内")
        respond = Mock(side_effect=[verdict(draft, redraft=None, edits=[edit]),
                                    verdict(corrected, redraft=None)])
        self.assertEqual(audit_story(self.brief, "下雨，改到室内。", draft, respond), corrected)
        self.assertEqual(respond.call_args.args[0], "audit-2")
        for malformed in (False, {}, 1):
            bad = Mock(return_value=verdict(draft, redraft=malformed))
            with self.assertRaises(ValueError):
                audit_story(self.brief, self.source, draft, bad)

    def test_count_mismatch_retries_with_line_index_and_no_partial_edits(self):
        draft = self.article + "\n\n## 选座\n\n- 当日可以改座。"
        reply = verdict(draft, checks=["标题", "正文"],
                        edits=[{"old": "当日", "new": "隔日"}])
        respond = Mock(side_effect=[reply, verdict(draft)])
        self.assertEqual(audit_story(self.brief, self.source, draft, respond), draft)
        retry = respond.call_args.args[1]
        self.assertIn("3. ## 选座", retry)
        self.assertIn("4. - 当日可以改座。", retry)
        with self.assertRaises(ValueError):
            audit_story(self.brief, self.source, draft, Mock(return_value=reply))

    def test_author_reads_long_draft_and_audit_sees_edited_text(self):
        draft = self.article + "\n\n" + "\n".join(["座位到底怎么选？"] * 5)
        revised = draft.replace("座位到底怎么选？", "原先选的座位还能坐吗？")
        respond = Mock(side_effect=["请核对题目", revised, verdict(revised)])
        self.assertEqual(audit_story(self.brief, self.source, draft, respond), revised)
        self.assertEqual([c.args[0] for c in respond.call_args_list], ["challenge", "author-edit", "audit"])
        self.assertIn("〔6〕原先选的座位还能坐吗", respond.call_args.args[1])
        self.assertNotIn("座位到底怎么选", respond.call_args.args[1])

    def test_unverified_author_edit_does_not_skip_audit(self):
        draft = self.article + "\n" + "\n".join(["有人问座位的事。"] * 5)
        for reply in ("KEEP", draft + "票价99元。"):
            respond = Mock(side_effect=["核实", reply, verdict(draft)])
            self.assertEqual(audit_story(self.brief, self.source, draft, respond), draft)
            self.assertNotIn("99元", respond.call_args.args[1])

    def test_reader_queries_follow_the_actual_draft(self):
        from scripts.story_check import _questions
        draft = "这条消息不长。最让我在意的一个细节。平均每人花了600元。"
        notes = "".join(_questions(self.source, draft))
        self.assertIn("平均每人花了600元", notes)
        self.assertIn("最让我在意", notes)
        self.assertNotIn("平均每人", "".join(_questions(self.source, self.article)))

    def test_reviewer_sees_the_revised_copy_not_only_the_first_draft(self):
        original = self.article + "\n" + "\n".join(["文章讲到了选座。"] * 5)
        revised = original + "\n这个比例值得多说一句。"
        respond = Mock(side_effect=["请核对题目", revised, verdict(revised)])
        self.assertEqual(audit_story(self.brief, self.source, original, respond), revised)
        self.assertIn("特别检查", respond.call_args.args[1])
        self.assertTrue(respond.call_args.args[1].endswith("这个比例值得多说一句。"))

    def test_unresolved_objection_reaches_final_editor(self):
        draft = self.article + "\n" + "\n".join(["有人问座位的事。"] * 5)
        complaint = "请核实观众是不是必须付费才能重新选座"
        for proposed in ("KEEP", draft + "票价99元。"):
            respond = Mock(side_effect=[complaint, proposed, verdict(draft)])
            self.assertEqual(audit_story(self.brief, self.source, draft, respond), draft)
            self.assertIn(complaint, respond.call_args.args[1])
            self.assertNotIn("票价99元", respond.call_args.args[1])

    def test_reader_clearance_never_replaces_audit(self):
        draft = self.article + "\n" + "\n".join(["有人问座位的事。"] * 5)
        respond = Mock(side_effect=["KEEP", verdict(draft)])
        self.assertEqual(audit_story(self.brief, self.source, draft, respond), draft)
        self.assertEqual([c.args[0] for c in respond.call_args_list], ["challenge", "audit"])
        with self.assertRaises(ValueError):
            audit_story(self.brief, self.source, draft, Mock(return_value=""))

    def test_language_pass_only_reads_copy_and_does_not_invent(self):
        from scripts.story_check import _line_edit
        article = "# 演出调整\n\n" + "演出将改在室内。\n" * 60 + "原来选的座位如何处理？"
        old = "原来选的座位如何处理？"
        for new in ("一个自然的疑问是，原来的座位还算数吗？", "一个场馆还能坐下吗？", "十一个疑问是这些吗？"):
            respond = Mock(return_value=json.dumps([{"line": 62, "new": new}]))
            value = _line_edit(article, self.source, respond)
            expected = article.replace(old, new) if new.startswith("一个自然") else article
            self.assertEqual(value, expected)
            self.assertNotIn(self.source, respond.call_args.args[1])

    def test_same_paragraph_quote_restored_only_if_words_match(self):
        from scripts.story_check import _line_edit
        article = "# 雨天\n\n" + "演出将改在室内。\n" * 60 + "我觉得“重新选座”值得多说一句。"
        for quote in ("重新选座", "无需选座"):
            respond = Mock(return_value=json.dumps([{"line": 62, "new": f'可以"{quote}"。'}]))
            result = _line_edit(article, self.source, respond)
            if quote == "重新选座":
                self.assertTrue(result.endswith("可以“重新选座”。"))
            else:
                self.assertEqual(result, article)

    def test_numbered_repair_must_cover_the_exact_lines(self):
        from scripts.story_check import _apply
        for keys in ({"1": "标题", "3": "正文"}, {"2": "正文"}, {"1": "", "2": "正文"}):
            with self.assertRaises(ValueError):
                _apply(verdict(self.article, checks=keys), self.source, self.article)
        reply = verdict(self.article, checks={"2": "正文", "1": "标题"})
        self.assertEqual(_apply(reply, self.source, self.article), (self.article, ""))

    def test_malformed_json_gets_numbered_retry(self):
        reply = verdict(self.article, checks={"1": "题目", "2": "正文"})
        respond = Mock(side_effect=['{"redraft": 未使用}', reply])
        self.assertEqual(audit_story(self.brief, self.source, self.article, respond), self.article)
        schema = json.loads(respond.call_args.args[1].splitlines()[-1])
        self.assertEqual(schema, {"checks": {"1": "", "2": ""}, "edits": [], "redraft": ""})
