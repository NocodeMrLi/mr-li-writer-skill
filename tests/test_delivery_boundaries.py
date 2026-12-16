import json
import unittest
from unittest.mock import Mock
from scripts.story_check import audit_story


def ok(evidence=None):
    return json.dumps(dict(checks=["检查标题", "检查正文"], edits=[], interval_evidence=evidence))


class DeliveryBoundaries(unittest.TestCase):
    def test_separate_production_notes_removed_before_check(self):
        body = "# 村里的球场\n\n村里的球场开门了。"
        note = "\n---\n\n**写作说明：**\n\n- 全文约千字。\n- 如需调整选题，可告诉我。"
        reply = Mock(return_value=ok())
        self.assertEqual(audit_story("写文章", body, body + note, reply), body)
        self.assertNotIn("如需调整选题", reply.call_args.args[1])

    def test_author_postscript_preserved(self):
        for task, note in [("写文章", "几点说明：村里只有一片球场。"),
                           ("写文章并另附说明", "创作说明：选题缘起，如需可补。")]:
            draft = "# 开放\n\n球场开门了。\n---\n" + note
            check = json.dumps(dict(checks=["检查"] * 4, edits=[]))
            self.assertEqual(audit_story(task, "球场开门了。", draft, Mock(return_value=check)), draft)

    def test_event_interval_must_match(self):
        first = "2026年1月2日动工。"
        last = "2026年7月9日开放。"
        source = first + last + "开门一周前完成验收。"
        draft = "# 动工一周后开放\n\n场馆开放。"
        for spans in (None, [first, last], ["一周后开放。"]):
            with self.assertRaisesRegex(ValueError, "interval_evidence"):
                audit_story("写文章", source, draft, Mock(return_value=ok(spans)))
        end = "2026年1月9日开放。"
        self.assertEqual(audit_story("写文章", first + end, draft,
                                     Mock(return_value=ok([first, end]))), draft)

    def test_recover_with_corrected_title(self):
        draft = "# 动工一周后开放\n\n场馆开放。"
        corrected = draft.replace("动工一周后", "场馆")
        fix = json.dumps(dict(checks=["核实", "核实"], edits=[dict(old="动工一周后", new="场馆")]))
        result = audit_story("写文章", "场馆开放。", draft, Mock(side_effect=[ok(), fix, ok()]))
        self.assertEqual(result, corrected)

    def test_interval_in_body_cannot_borrow_another_event(self):
        draft = "# 开馆\n\n动工一周之后开馆。"
        source = "开馆一周前开始预约。"
        with self.assertRaisesRegex(ValueError, "interval_evidence"):
            audit_story("写文章", source, draft, Mock(return_value=ok([source])))
        self.assertEqual(audit_story("写文章", draft, draft, Mock(return_value=ok())), draft)
