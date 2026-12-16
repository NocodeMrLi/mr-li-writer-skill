"""Regression tests for changes introduced after the local patch checks."""
import unittest
from unittest.mock import Mock

from scripts.writer import finish
from scripts.verified_edits import verify_revision


class FinalIntegrityTests(unittest.TestCase):
    source = "周日最多收12本书。志愿者说：“下午只换不收。”"
    brief = "根据原材料写一篇换书会通知，不补充其他信息。"
    clean = "# 周日换书\n\n" + source

    def test_resolution_cannot_change_quantity_or_invent_direct_speech(self):
        for changed in (self.clean.replace("12本", "120本"),
                        self.clean.replace("下午只换不收", "下午也能收书")):
            with self.subTest(changed=changed):
                callback = Mock(side_effect=["标题需要说清日期。", changed])
                with self.assertRaises(ValueError):
                    finish(self.brief, self.source, self.clean, callback)

    def test_resolution_can_restore_actual_quantity_and_direct_speech(self):
        candidate = "# 周日换书\n\n周日最多收120本书。志愿者说：“下午也能收书。”"
        callback = Mock(side_effect=["核对数量和收书时间。", self.clean])
        self.assertEqual(finish(self.brief, self.source, candidate, callback), self.clean)

    def test_final_selection_cannot_remove_a_protected_repetition(self):
        source = "慢一点。搬箱子时他说了好多次。慢一点。"
        candidate = "# 搬家\n\n" + source
        callback = Mock(side_effect=["末句有重复。", candidate, "[4]"])
        with self.assertRaises(ValueError):
            finish("保留所有重复的原话。", source, candidate, callback, keep=["慢一点。"])


class RevisionEvidenceTests(unittest.TestCase):
    def test_layout_normalization_still_allows_supported_edits(self):
        source = '志愿者说：“请带好书。” 已收３，６００.00本，少了12％。'
        result = '1. 志愿者说：「请带好书」\n2. 已收 **3600** 本，少了 12 %。'
        self.assertEqual(verify_revision(source, "", result), result)

    def test_term_or_ordinary_word_is_not_reported_as_made_up_speech(self):
        result = '“盲盒”里有一本书。谁也不知道是哪一本。'
        self.assertEqual(verify_revision("", "", result), result)

    def test_number_is_not_just_a_substring(self):
        for replacement in ("12%", "1200%", "1.2%", "-120%"):
            with self.subTest(replacement=replacement), self.assertRaises(ValueError):
                verify_revision("涨了120%。", "", f"涨了{replacement}。")

    def test_direct_quote_followed_by_speaker(self):
        with self.assertRaises(ValueError):
            verify_revision("只换不收。", "", "“今天能收。”志愿者说。")

    def test_speech_cannot_drop_negation_or_conditions(self):
        for source, result in [
            ("他说：“不行。”", "他说：“行。”"),
            ("志愿者：明天如果不下雨就开门。", "志愿者说：「开门」。"),
            ("他说了一句‘不用来。’", "“用来。”他说。"),
        ]:
            with self.subTest(source=source), self.assertRaisesRegex(ValueError, "引语"):
                verify_revision(source, source, result)

    def test_complete_source_quote_or_transcript_can_be_restored(self):
        result = "她说：「请带好书」。"
        for source in ["她提醒大家，‘请带好书。’", "志愿者：请带好书。", "请带好 书。"]:
            with self.subTest(source=source):
                self.assertEqual(verify_revision(source, "", result), result)


class IdentityClassifierTests(unittest.TestCase):
    def test_identity_is_not_a_new_count(self):
        from scripts.verified_edits import apply_edits
        old = "同一班车"
        self.assertIn("同一个班次", apply_edits("# 车次\n\n" + old, [{"old": old, "new": "同一个班次"}]))
        for new in ("同一班车多一个人", "同一个班次多两人"):
            with self.assertRaises(ValueError):
                apply_edits("# 车次\n\n" + old, [{"old": old, "new": new}])


class FullRecoveryTests(unittest.TestCase):
    def test_no_partial_edits_reach_independent_check(self):
        from scripts.writer import compose
        article = "# 通知\n\n上午换书。"
        invalid = '[{"old":"上午","new":"下午"},{"old":"不存在","new":"多余"}]'
        reply = Mock(side_effect=[article, invalid, invalid, "OK"])
        self.assertEqual(compose("写篇通知", "上午换书。", reply, pre_read=False), article)
        self.assertEqual([item.args[0] for item in reply.call_args_list],
                         ["draft", "edit", "repair", "check"])
        self.assertNotIn("下午", reply.call_args_list[-1].args[1])


class ReadbackTests(unittest.TestCase):
    def test_host_reads_current_candidate_and_has_no_obligation_to_rewrite(self):
        from scripts.writer import compose
        article = "# 读书\n\n上午收书。"
        for note in ("", "标题改准"):
            read = Mock(return_value=note)
            revised = article.replace("读书", "换书")
            callback = Mock(side_effect=[article, "[]", "OK", revised])
            value = compose("通知", "上午收书。", callback, pre_read=False, feedback=read)
            read.assert_called_once_with(article)
            self.assertEqual(value, revised if note else article)
            self.assertEqual(callback.call_args.args[0], "revise" if note else "check")

    def test_editor_cannot_make_up_a_number(self):
        from scripts.writer import compose
        draft = "# 换书\n\n上午收书。"
        callback = Mock(side_effect=[draft, "[]", "OK", draft + "限50本。"])
        with self.assertRaises(ValueError):
            compose("通知", "上午收书。", callback, pre_read=False, feedback="补上数量")


class FinalCutTests(unittest.TestCase):
    def test_local_cut_does_not_regenerate_article(self):
        from scripts.writer import compose
        draft = "# 雨天\n\n今天下雨。下面说说这件事。记得带伞。"
        callback = Mock(side_effect=[draft, "[]", "OK"])
        result = compose("写通知", "今天下雨。", callback, pre_read=False,
                         cuts=lambda article: ["下面说说这件事。"])
        self.assertEqual(result, "# 雨天\n\n今天下雨。记得带伞。")
        self.assertEqual(callback.call_count, 3)

    def test_cut_cannot_change_protected_or_ambiguous_text(self):
        from scripts.writer import compose
        draft = "# 下雨\n\n慢点。慢点。带伞。"
        for cuts in (["慢点。"], ["带伞。"], "今天"):
            cb = Mock(side_effect=[draft, "[]", "OK"])
            with self.assertRaises(ValueError):
                compose("写通知", "带伞。", cb, pre_read=False, keep=["带伞。"], cuts=cuts)
