import json
import unittest
from unittest.mock import Mock

from scripts.story_check import _echo_check, _line_edit, audit_story


class ReaderReviewTests(unittest.TestCase):
    article = "# 回信\n\n她又问了一声。\n\n事情由此有了另一层含义。\n\n" + "她没听清回话。" * 80

    def test_punctuated_delete_is_an_edit_not_copy(self):
        for reply in ("〔3〕删除此段。", '[{"line":3,"new":"删除此段."}]'):
            result = _line_edit(self.article, "", Mock(return_value=reply))
            self.assertEqual(result, self.article.replace("事情由此有了另一层含义。\n\n", ""))

    def test_ambiguous_instruction_does_not_replace_a_line(self):
        editor = Mock(return_value="〔2〕删除此段，因为重复了。")
        self.assertEqual(_line_edit(self.article, "", editor), self.article)

    def test_only_reader_gets_comparison_material_and_edit_reaches_audit(self):
        draft = "# 小店\n\n这里藏着一门生意。\n\n工人们来取饭。"
        revised = draft.replace("这里藏着一门生意。\n\n", "")
        source = "工人们来店里取饭。"
        reply = json.dumps({"checks": ["核实", "核实"], "edits": []})
        respond = Mock(side_effect=["开头照搬旧稿，下一段已经说清楚了。", revised, reply])
        result = audit_story("写篇文章", source, draft, respond, recent=["# 往期投稿\n这里藏着一段故事。"])
        self.assertEqual(result, revised)
        reader, editor, audit = [call.args[1] for call in respond.call_args_list]
        self.assertIn("往期投稿", reader)
        self.assertIn("复述", reader)
        self.assertNotIn("往期投稿", editor + audit)
        self.assertIn(revised, audit)

    def test_excerpts_limited_to_supplied_recent_copy(self):
        sample = "开头" + "甲" * 900 + "中间" + "乙" * 900 + "末尾"
        comparison = _echo_check(["过早"] + [sample] * 5)
        self.assertNotIn("过早", comparison)
        for part in ("开头", "中间", "末尾"):
            self.assertEqual(comparison.count(part), 5)
        self.assertNotIn("甲" * 200, comparison)
        self.assertEqual(_echo_check(["  "]), "")
        with self.assertRaises(ValueError):
            _echo_check("不应当成多篇")

    def test_stale_aside_and_dependent_claim_can_be_removed_together(self):
        source = "2021年年报载，老店接待了80人。现在改为预约制。"
        aside = "现在老店每天接待80人。"
        inference = "可见增加座位也不够。"
        draft = "# 老店改为预约制\n\n" + aside + inference + "以后要提前约。"
        def report(edits):
            return json.dumps({"checks": ["标题", "正文"], "edits": edits})
        unsafe = report([{"old": aside, "new": "2021年老店接待了80人。"},
                         {"old": inference, "new": ""}])
        deletion = report([{"old": aside + inference, "new": ""}])
        respond = Mock(side_effect=[unsafe, deletion, report([])])
        result = audit_story("写文章", source, draft, respond)
        self.assertEqual(result, "# 老店改为预约制\n\n以后要提前约。")
        retry = respond.call_args_list[1].args[1]
        self.assertIn("附带例子", retry)
        self.assertIn("不能补入年份", retry)
        self.assertNotIn("2021年老店接待", retry)
        self.assertIn(result, respond.call_args.args[1])
        for rejected in (unsafe, report([{"old": aside, "new": ""}])):
            with self.assertRaises(ValueError):
                audit_story("写文章", source, draft, Mock(side_effect=[unsafe, rejected]))
