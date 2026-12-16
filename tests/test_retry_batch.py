import json
import unittest
from unittest.mock import Mock

from scripts.story_check import audit_story


def review(*pairs):
    return json.dumps({"checks": ["标题", "正文"],
                       "edits": [{"old": a, "new": b} for a, b in pairs]}, ensure_ascii=False)


class BatchTest(unittest.TestCase):
    draft = "# 会场改到哪儿\n\n演出移到室内，旧票作废。"
    source = "演出改在剧院内，凭原票入场。"
    unsafe = review(("旧票作废", "原票仍能用"), ("会场改到哪儿", "演出转到3号厅"))
    safe = review(("旧票作废", "原票仍能用"), ("会场改到哪儿", "演出改到剧院"))

    def test_do_not_seed_retry_with_unsafe_replacement(self):
        respond = Mock(side_effect=[self.unsafe, self.safe, review()])
        result = audit_story("写公众号", self.source, self.draft, respond)
        self.assertEqual(result, "# 演出改到剧院\n\n演出移到室内，原票仍能用。")
        retry = respond.call_args_list[1].args[1]
        self.assertNotIn("3号厅", retry)
        self.assertNotIn("原票仍能用", retry)
        self.assertIn('["旧票作废", "会场改到哪儿"]', retry)
        self.assertIn(result, respond.call_args.args[1])
        self.assertEqual(respond.call_args.args[0], "audit-2")

    def test_do_not_lose_other_objections_or_accept_bad_numbers(self):
        for next_reply in (self.unsafe, review(), review(("会场改到哪儿", "演出改到剧院"))):
            with self.assertRaises(ValueError):
                audit_story("写公众号", self.source, self.draft, Mock(side_effect=[self.unsafe, next_reply]))

    def test_last_correction_needs_an_independent_read(self):
        edits = [review(("旧票作废", "旧票可用")), review(("演出移到室内", "演出改到剧院")),
                 review(("会场改到哪儿", "会场调整"))]
        respond = Mock(side_effect=edits + [review()])
        result = audit_story("写公众号", self.source, self.draft, respond)
        self.assertEqual(respond.call_args.args[0], "audit-confirm")
        self.assertIn(result, respond.call_args.args[1])
        with self.assertRaises(ValueError):
            audit_story("写公众号", self.source, self.draft,
                        Mock(side_effect=edits + [review(("旧票可用", "旧票作废"))]))

    def test_retry_may_expand_scope_but_not_keep_disputed_words(self):
        from scripts.story_check import _apply
        span = "旧票作废"
        for new in ("演出改在剧院，原票仍可用。", "改在室内，旧票作废。"):
            reply = review(("演出移到室内，旧票作废。", new))
            if span in new:
                with self.assertRaises(ValueError):
                    _apply(reply, self.source, self.draft, pending=[span])
            else:
                self.assertIn(new, _apply(reply, self.source, self.draft, pending=[span])[0])

    def test_retry_can_remove_only_the_offending_clause(self):
        from scripts.story_check import _apply
        changed, _ = _apply(review(("旧票作废。", "旧票仍然有效。")), self.source, self.draft,
                            pending=["演出移到室内，旧票作废。"])
        self.assertEqual(changed, "# 会场改到哪儿\n\n演出移到室内，旧票仍然有效。")

    def test_long_copy_can_recover_only_after_full_review(self):
        context = "观众在门口等着入场。" * 56
        original = self.draft + context
        fixed = "# 演出改到剧院\n\n演出移到室内，原票仍能用。" + context
        for revised in (fixed, original, fixed.replace("原票仍能用", "旧票作废")):
            respond = Mock(side_effect=["[]", self.unsafe, review(), revised, review()])
            if revised == fixed:
                self.assertEqual(audit_story("写公众号", self.source, original, respond), fixed)
                self.assertEqual(respond.call_args.args[0], "audit-2")
                self.assertIn(fixed, respond.call_args.args[1])
            else:
                with self.assertRaises(ValueError):
                    audit_story("写公众号", self.source, original, respond)

    def test_structured_reasons_trigger_redraft_not_clearance(self):
        from scripts.story_check import _apply
        report = json.loads(review())
        report["redraft"] = [{"缺陷":"把决定当动机", "edits":[]}, "前后矛盾"]
        self.assertEqual(_apply(json.dumps(report), self.source, self.draft),
                         (self.draft, "把决定当动机\n前后矛盾"))
        for reasons in ([], [""], [{"缺陷":"错", "edits":[{"old":"旧票"}]}], [True]):
            report["redraft"] = reasons
            with self.assertRaises(ValueError):
                _apply(json.dumps(report), self.source, self.draft)

    def test_discard_unsafe_retry_and_require_new_review(self):
        context = "观众在门口等着入场。" * 56
        fixed = "# 演出改到剧院\n\n演出移到室内，原票仍能用。" + context
        for second in (self.unsafe, '{"checks":["只看了标题"],"edits":[]}'):
            respond = Mock(side_effect=["[]", self.unsafe, second, fixed, review()])
            self.assertEqual(audit_story("写公众号", self.source, self.draft + context, respond), fixed)
            self.assertNotIn("3号厅", respond.call_args_list[-2].args[1])
            self.assertIn(fixed, respond.call_args.args[1])

    def test_last_review_syntax_failure_has_one_independent_retry(self):
        edits = [review(("旧票作废", "旧票可用")), review(("演出移到室内", "演出改到剧院")),
                 review(("会场改到哪儿", "会场调整"))]
        broken = '{"checks":["标题","他说"可以"入场"],"edits":[]}'
        respond = Mock(side_effect=edits + [broken, review()])
        result = audit_story("写公众号", self.source, self.draft, respond)
        self.assertEqual(respond.call_args.args[0], "audit-confirm-format")
        self.assertIn(result, respond.call_args.args[1])
        for unsafe in (broken.replace("[]", "[{"), broken.replace('"edits"', '"redraft":"重写","edits"')):
            with self.assertRaises(ValueError):
                audit_story("写公众号", self.source, self.draft, Mock(side_effect=edits+[unsafe]))
        for bad in [broken, review(("旧票可用", "旧票作废")), "{}"]:
            with self.assertRaises(ValueError):
                audit_story("写公众号", self.source, self.draft, Mock(side_effect=edits+[broken, bad]))
