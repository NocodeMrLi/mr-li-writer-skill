import json
import unittest
from unittest.mock import Mock

from scripts.story_check import _apply, _keep_count_spelling, audit_story


def review(*pairs):
    return json.dumps({"checks": ["标题", "正文"],
                       "edits": [{"old": a, "new": b} for a, b in pairs]}, ensure_ascii=False)


class AuditPreserve(unittest.TestCase):
    def test_keep_existing_count_in_unchanged_clause(self):
        draft = "# 巡演\n40多场演完了。演员全换了。"
        clean = review(("40多场演完了。演员全换了。", "四十多场演完了。谁还在演？"))
        revised, issue = _apply(clean, "巡演已超40场。", draft)
        self.assertEqual(revised, "# 巡演\n40多场演完了。谁还在演？")
        self.assertFalse(issue)
        for replacement in ("四十一多场演完了。", "四十场演完了。", "四十多次演完了。",
                            "“四十多场演完了。”", "四十多场演完了吗？"):
            edit = {"old": "40多场演完了。", "new": replacement}
            self.assertEqual(_keep_count_spelling(edit), edit)

    def test_late_correction_cannot_skip_independent_review(self):
        draft = "# 会场改到哪儿\n演出移到室内，旧票作废。有人没赶上。"
        source = "演出改在剧院内，凭原票入场。"
        changes = [review(("旧票作废", "旧票可用")), review(("演出移到室内", "演出改到剧院")),
                   review(("会场改到哪儿", "会场调整")), review(("有人没赶上。", ""))]
        respond = Mock(side_effect=changes + [review()])
        revised = audit_story("写公众号", source, draft, respond)
        self.assertEqual(respond.call_args.args[0], "audit-final")
        self.assertIn(revised, respond.call_args.args[1])
        self.assertNotIn("有人没赶上", revised)
        for refusal in (review(("旧票可用", "旧票作废")), "{}", review(("会场调整", "改动"))):
            with self.assertRaises(ValueError):
                audit_story("写公众号", source, draft, Mock(side_effect=changes + [refusal]))

    def test_late_unsafe_fix_must_cover_the_original_objection(self):
        source = "剧院演出，旧票可用。"
        draft = "# 新通知\n演出改期，旧票作废。有人没赶上。"
        replies = [review(("旧票作废","旧票可用")),review(("演出改期","剧院演出")),
                   review(("新通知","演出通知")),review(("有人没赶上。","3人没赶上。"))]
        for retry in (review(), review(("有人没赶上。","4人没赶上。"))):
            with self.assertRaises(ValueError):
                audit_story("写公众号",source,draft,Mock(side_effect=replies+[retry]))
        respond=Mock(side_effect=replies+[review(("有人没赶上。","")),review()])
        self.assertNotIn("没赶上", audit_story("写公众号",source,draft,respond))
        self.assertEqual([x.args[0] for x in respond.call_args_list][-2:],["audit-confirm-fix","audit-final"])

    def test_old_conditions_require_their_own_support(self):
        from scripts.story_check import _inspect
        for source, sentence in [
            ("比赛从三轮减到两轮，两轮都计分。", "老赛制下三轮取最好成绩。"),
            ("新增代开服务。", "以前只能本人办理。"),
            ("现在周末也有车。", "过去周末必须包车。"),
        ]:
            prompt = _inspect("公众号",source,sentence)
            self.assertIn("旧办法",prompt)
            self.assertIn("原句片段："+sentence,prompt)
            self.assertNotIn("原句片段："+sentence,_inspect("公众号",source+sentence,sentence))

    def test_navigation_only_heading_before_review(self):
        from scripts.story_check import _section_text
        sample = "# 办票\n\n购票人能代办。\n\n## 有一句话，值得多看两眼\n\n窗口还能申请。\n\n## 说到底\n\n记得带证件。"
        self.assertEqual(_section_text("写文章","",sample),
                         "# 办票\n\n购票人能代办。\n\n窗口还能申请。\n\n记得带证件。")
        for title in ("哪些人能办？","有句话值得记住，退票后也能办","这笔钱值得花吗","说到底是谁买的票"):
            doc = "# 办票\n\n## "+title+"\n\n正文。"
            self.assertEqual(_section_text("写文章","",doc),doc)
        for brief, src, doc in [("保留小标题","",sample),("写文章", sample,sample),
                                ("写文章","","~~~md\n"+sample+"\n~~~")]:
            self.assertEqual(_section_text(brief,src,doc),doc)

    def test_ranges_are_read_in_context_not_auto_replaced(self):
        from scripts.story_check import _inspect
        for sentence in ("哪怕少二三十分，再得三四十分就能反超。",
                         "如果一天有20到30人，50本两天就一定够。"):
            prompt = _inspect("写文章","只知道两天的总量。",sentence)
            self.assertIn("最不利",prompt)
            self.assertIn(sentence,prompt)

    def test_unsupported_quote_retries_from_source_not_bad_draft(self):
        from scripts.story_check import _redraft
        source = "新样式让字更清楚。"
        draft = "# 票面\n\n换了底色。"
        rejected = "# 票面\n\n他说：“随便换颜色。”"
        corrected = "# 票面\n\n字能看得更清楚了。"
        respond = Mock(side_effect=[rejected, corrected])
        self.assertEqual(_redraft("写文章", source, draft, "未说清", respond), corrected)
        self.assertNotIn("随便换颜色", respond.call_args.args[1])
        for unsafe in (rejected, "# 票面\n\n多了99种颜色。", ""):
            with self.assertRaises(ValueError):
                _redraft("写文章", source, draft, "未说清", Mock(side_effect=[rejected, unsafe]))

    def test_number_created_by_join_rejects_the_batch(self):
        from scripts.story_check import _UnsafeBatch
        with self.assertRaises(_UnsafeBatch):
            _apply(review(("和","")), "两笔账。", "# 合计\n1和2元。")

    def test_new_story_has_its_own_local_history(self):
        source = "雨天改到剧院，旧票可用。"
        draft = "# 原稿\n明天改期。"
        new = "# 新通知\n演出改期，旧票作废。有人没赶上。"
        respond = Mock(side_effect=[json.dumps({"redraft":"信息不完整","edits":[],"checks":["标题","内容"]}),
                                     new, review(("旧票作废","旧票可用")),review(("演出改期","剧院演出")),
                                     review(("有人没赶上。","")),review()])
        self.assertEqual(audit_story("写公众号",source,draft,respond),"# 新通知\n剧院演出，旧票可用。")
        self.assertEqual(respond.call_args.args[0],"audit-final")

    def test_adjacent_cut_cannot_overwrite_changed_text(self):
        old = "# 余票\n余票不多。此处存疑。下一场明天开。"
        now = old.replace("此处存疑。", "")
        revised, _ = _apply(review(("余票不多。下一场明天开。", "下一场明天开。")),
                            "",now,untouched=[old])
        self.assertEqual(revised,"# 余票\n下一场明天开。")
        with self.assertRaises(ValueError):
            _apply(review(("余票不多。下一场明天开。","余票充足。")),"",now,untouched=[old])

    def test_final_commentary_cannot_clear_or_hide_an_objection(self):
        draft = "# 会场\n临时改期。旧票作废。有人没赶上。"
        changes = [review(("旧票作废","旧票可用")),review(("临时改期","移到剧院")),
                   review(("会场","通知")),review(("有人没赶上。",""))]
        for final in (review(),review(("移到剧院","移到大厅"))):
            reply = "```json\n"+final+"\n```\n复核说明：还有疑问。"
            with self.assertRaisesRegex(ValueError, "audit-final"):
                audit_story("写公众号","在剧院演出，旧票可用。",draft,Mock(side_effect=changes+[reply]))
