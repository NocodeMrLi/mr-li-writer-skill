"""A local edit or a word limit must not silently change an instruction."""
import json
import unittest
from unittest.mock import Mock

from scripts.verified_edits import verify_revision
from scripts.writer import edit_article


class EditorialMeaningTests(unittest.TestCase):
    def test_same_action_different_commitment(self):
        for old, new in [
            ("家属可以代领。", "家属必须代领。"),
            ("游客不得进入后台。", "游客可以进入后台。"),
            ("退票无需附证明。", "退票必须附证明。"),
            ("周末预计开放。", "周末开放。"),
            ("窗口尚未开放。", "窗口开放。"),
            ("每天最多接待两组。", "每天至少接待两组。"),
            ("# 周五预计通车\n\n从南站出发。", "# 周五通车\n\n从南站出发。"),
        ]:
            with self.subTest(new=new), self.assertRaisesRegex(ValueError, "原意"):
                verify_revision(old, old, new)

    def test_correction_and_unrelated_phrasing_survive(self):
        for old, new, source in [
            ("家属可以代领。", "家属必须代领。", "家属必须代领。"),
            ("我可以，我可以。", "我可以。", ""),
            ("这样也可以。", "这样也行。", ""),
            ("退票无需证明。", "退票不必证明。", ""),
            ("周末预计开放。", "周末预计开放。", ""),
            ("东门不得入内。西门可以入内。", "西门可以入内。", ""),
            ("甲组必须登记。乙组可以登记。", "乙组可以登记。甲组必须登记。", ""),
        ]:
            with self.subTest(new=new):
                self.assertEqual(verify_revision(source, old, new), new)

    def test_commissioned_copy_uses_material_not_the_invented_claim(self):
        wrong = "访客必须预约。"
        host = Mock(side_effect=[wrong, wrong, "保留", "原稿照发"])
        with self.assertRaisesRegex(ValueError, "可以.*必须"):
            edit_article("不要标题", "访客可以预约。", wrong, host, origin="commissioned")
        self.assertIn("原稿请核实", host.call_args.args[1])

    def test_local_exception_is_not_permission_for_everyone(self):
        source = "周末，家属可以代领。工作日，家属必须代领。"
        with self.assertRaisesRegex(ValueError, "原意"):
            verify_revision(source, "", "周末，家属必须代领。")

    def test_patch_is_checked_against_the_selected_draft(self):
        base = "持票人可以改期。"
        patch = {"base": "甲稿", "edits": [{"old": "可以", "new": "必须"}]}
        host = Mock(side_effect=[base, "可以改期。", "保留", json.dumps(patch)])
        with self.assertRaisesRegex(ValueError, "可以.*必须"):
            edit_article("不要标题", "允许持票人调整日期。", "票能改期。", host, origin="commissioned")

    def test_fit_compares_with_selected_copy_even_for_commissioned_drafts(self):
        full = "# 领卡\n\n家属可以代领。请在办公时间前往服务台领取。"
        host = Mock(side_effect=[full, full, "保留", "甲稿照发", "# 领卡\n\n家属必须代领。"])
        with self.assertRaisesRegex(ValueError, "可以.*必须"):
            edit_article("首行 # 标题。正文最多12字。", "允许家人代领卡片。", full, host, origin="commissioned")
        self.assertEqual(host.call_args.args[0], "copy-fit")

    def test_only_the_damaged_alternative_is_flagged(self):
        source = "周一可以换票。"
        host = Mock(side_effect=["周一必须换票。", source, "甲稿好。", "乙稿照发"])
        self.assertEqual(edit_article("不要标题", source, source, host, origin="author"), source)
        prompt = host.call_args.args[1]
        self.assertIn("甲稿请核实", prompt)
        self.assertNotIn("乙稿请核实", prompt)
        self.assertEqual(host.call_count, 4)

    def test_material_correction_survives_shortening(self):
        source = "报名不必带照片。"
        full = "# 报名\n\n报名无需带照片。到了门口再问问窗口在哪儿。"
        short = "# 报名\n\n" + source
        host = Mock(side_effect=[full, full, "保留", "乙稿照发", short])
        result = edit_article("首行 # 标题。正文最多12字。", source, full, host, origin="commissioned")
        self.assertEqual(result, short)
        self.assertEqual(host.call_args.args[0], "copy-fit")
