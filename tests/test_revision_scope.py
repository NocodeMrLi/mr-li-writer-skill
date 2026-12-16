"""A second opinion should not turn a local correction into a new article."""
import json
import re
import unittest
from unittest.mock import Mock

from scripts.writer import compose, finish


class ScopeTests(unittest.TestCase):
    voice = "怕他认错，我把左边那只袖口往上折了折。"
    aside = "变化的背后藏着什么？"
    replacement = "师傅还得找到同色的线。"
    article = ("# 一针的工夫\n\n" + voice + aside + "\n\n我在窗下等。\n\n"
               "他拉开抽屉，里面每一排都绕着线。\n\n我把衣服放下。\n\n" + "他又看看袖口。" * 65)
    source = "据当地报道，师傅要找同色的线。我把袖口往上折了折，放下衣服，在窗下等。"
    review = json.dumps({"passages": [{"span": aside, "meaning": "报幕", "effect": "无损"}]})

    def run_story(self, review, edit="KEEP", line="[]"):
        calls = []
        def respond(stage, prompt):
            calls.append(stage)
            if stage == "audit":
                count = int(re.search(r"共(\d+)个非空行", prompt)[1])
                return json.dumps({"checks": ["与材料相符"] * count, "edits": []})
            return {"draft": self.article, "challenge": review, "author-edit": edit,
                    "line-edit": line}[stage]
        final = compose("据报道写一篇公众号文章", self.source, respond, pre_read=False)
        self.assertEqual(calls[-1], "audit")
        return final, calls

    def test_reader_and_author_keep_do_not_reopen_copy(self):
        for opinion in ("KEEP", self.review):
            with self.subTest(review=opinion):
                final, calls = self.run_story(opinion, line='[{"line":2,"action":"delete"}]')
                self.assertEqual(final, self.article)
                self.assertNotIn("line-edit", calls)

    def test_resolved_passage_does_not_authorise_a_second_unscoped_edit(self):
        expected = self.article.replace(self.aside, self.replacement)
        final, calls = self.run_story(self.review, expected, '[{"line":2,"action":"delete"}]')
        self.assertEqual(final, expected)
        self.assertNotIn("line-edit", calls)

    def test_removing_filler_preserves_the_question_that_challenges_the_advice(self):
        question = "两只袖子都剪短了，等他长个儿了穿什么？"
        self.article = self.article.replace(self.voice, question)
        overedited = self.article.replace(question, "").replace(self.aside, self.replacement)
        patch = json.dumps([{"line": 2, "new": question}])
        final, calls = self.run_story(self.review, overedited, patch)
        self.assertEqual(final, self.article.replace(self.aside, ""))
        self.assertIn("line-edit", calls)

    def test_author_cannot_erase_neighbours_or_change_other_paragraphs(self):
        expected = self.article.replace(self.aside, self.replacement)
        for invalid in (expected.replace(self.voice, "我做了标记。"), expected.replace("我在窗下等。", "")):
            with self.subTest(revision=invalid[:85]):
                fallback = json.dumps([{"line": 2, "new": self.voice + self.replacement}])
                final, calls = self.run_story(self.review, invalid, fallback)
                self.assertEqual(final, expected)
                self.assertIn("line-edit", calls)

    def test_concrete_check_is_passed_to_deletion_fallback(self):
        draft = "# 裤脚\n\n两只脚，一只长一只短。我每回量两遍。细节决定成败。"
        note = "【稿中】细节决定成败。\n【理由】空泛概括"
        model = Mock(side_effect=[note, draft, "[4]"])
        self.assertEqual(finish("改随笔", draft, draft, model), draft.replace("细节决定成败。", ""))
        self.assertIn(note, model.call_args.args[1])
        for reply in ([note, draft, "[3,4]"], [note, "# 裤脚\n\n要仔细量。"]):
            with self.subTest(reply=reply), self.assertRaisesRegex(ValueError, "范围"):
                finish("改随笔", draft, draft, Mock(side_effect=reply))

    def test_no_matching_passage_never_grants_whole_article_edits(self):
        from scripts.story_check import _line_edit
        stale = json.dumps([{"稿中原句": "这一句改过了。"}])
        model = Mock(return_value='[{"line":3,"action":"delete"}]')
        self.assertEqual(_line_edit(self.article, "", model, review=stale), self.article)
        model.assert_not_called()

    def test_invalid_structured_reader_note_goes_to_audit_without_rewriting(self):
        note = json.dumps({"passages": [{"span": "原稿没有这句话。", "meaning": "重复", "effect": "无"}]})
        final, calls = self.run_story(note, self.article.replace(self.voice, ""))
        self.assertEqual(final, self.article)
        self.assertNotIn("author-edit", calls)

    def test_partial_sentence_match_cannot_hide_a_change_of_meaning(self):
        from scripts.revision_scope import kept_neighbours
        original = "小叶在等我。提醒大家关注。最后一班船开走了。"
        for revised in ("没说小叶在等我。最后一班船开走了。", "小叶在等我。好像最后一班船开走了。",
                        "小叶在等我。最后一班船开走了。听说还有一班。"):
            self.assertFalse(kept_neighbours(original, revised, ["提醒大家关注。"]))
        self.assertTrue(kept_neighbours(original, original.replace("提醒大家关注。", ""), ["提醒大家关注。"]))

    def test_unlocatable_audit_is_never_a_free_rewrite(self):
        for tag in ("【稿中】重复。", "【稿中】", "【稿中】改错了。"):
            model = Mock(return_value=tag)
            with self.assertRaisesRegex(ValueError, "范围"):
                finish("改随笔", "咱走吧。", "# 迟到\n\n重复。重复。", model)
            self.assertEqual(model.call_count, 1)

    def test_shared_comparison_concerns_reach_actual_editors_not_initial_drafting(self):
        from scripts.newsroom import stage_text
        from scripts.writer import draft_request, edit_request
        compare = stage_text("compare")
        self.assertNotIn(compare, draft_request("写随笔", self.source))
        self.assertIn(compare, edit_request("写随笔", self.source, self.article))
        self.assertIn(compare, stage_text("final"))
        model = Mock(side_effect=["删掉空话", self.article, "[]"])
        finish("改随笔", self.source, self.article, model)
        self.assertIn(compare, model.call_args_list[1].args[1])

    def test_audit_marker_never_appears_as_copy(self):
        original = "# 杂记\n\n搬走了。房间空了。"
        reply = original.replace("房间空了。", "【稿中】房间空了。")
        with self.assertRaisesRegex(ValueError, "标记"):
            finish("改随笔", original, original, Mock(side_effect=["【稿中】房间空了。", reply]))

    def test_commission_controls_the_reading_cue_even_with_numbers_present(self):
        from scripts.writer import draft_request
        for request, cue in [("写一段上台致辞", "听众"), ("整理成一篇人物特写", "人物"),
                             ("写一篇本地新闻短稿", "时间"), ("写给已经订货的用户的通知", "读者")]:
            with self.subTest(request=request):
                prompt = draft_request(request, "师傅说，上周每公斤便宜两块钱。")
                self.assertNotIn("价目表", prompt)
                self.assertIn(cue, prompt)
        self.assertIn("价目表", draft_request("做价格分析", "每公斤价格上涨。"))


class ReadingBoundaries(unittest.TestCase):
    def test_an_arrangement_is_not_a_witnessed_action(self):
        from scripts.reader_text import source_notes
        from scripts.story_check import _inspect
        for material, claim in [
            ("主办方为她留了靠窗的座位。", "她坐在靠窗的位置。"),
            ("班主任替阿杰预订了旅馆。", "阿杰已经入住旅馆。"),
            ("他们受邀参加发布会。", "他们出席了发布会。"),
        ]:
            with self.subTest(claim=claim):
                article = "# 所见\n\n" + claim
                self.assertTrue(any(claim in q for q in source_notes(material, article)))
                self.assertIn("实际发生", _inspect("写文章", material, article))
                self.assertFalse(any("实际发生" in q for q in source_notes(material + claim, article)))
                self.assertFalse(any("实际发生" in q for q in source_notes(material, "要是" + claim)))

    def test_a_profile_or_cultural_feature_is_not_always_a_service_notice(self):
        from scripts.editorial_focus import focus
        example = "现场灯光很暗。"
        self.assertNotEqual(focus("给文化版写本地新闻", example), focus("写本地新闻", example))
        self.assertIn("人物",focus("写人物短文", example))

    def test_reported_position_survives_an_unrelated_negative_in_another_clause(self):
        from scripts.reader_text import source_notes
        source = "当时他在楼里。给他留了靠窗的位子。"
        draft = "他坐在楼里。听不清你究竟说了什么，他坐在靠窗的位置，等你回话。"
        self.assertTrue(any("靠窗" in x for x in source_notes(source, draft)))

    def test_personal_voice_does_not_authorise_reconstructed_memories(self):
        from scripts.writer import draft_request
        for request in ("投一篇有点好笑的短文", "给我的工作专栏写一篇短评", "用第一人称写复盘"):
            prompt = draft_request(request, "我负责核对收据。那天一直忙到晚上九点。")
            self.assertIn("当时的打算", prompt)
            self.assertNotIn("能赶上吗", prompt)
        self.assertNotIn("当时的打算", draft_request("写一则活动通知", "我们九点开门。"))

    def test_editors_can_spot_invented_denials_and_misplaced_dates(self):
        from scripts.story_check import _inspect
        from scripts.writer import edit_request
        source = "五月开始排练。我报名时说自己会弹琴。后来琴师问我进度。"
        for claim in ("我五月报名。", "我连琴师都没问过。", "我特意留了半天。"):
            for editor in (_inspect, edit_request):
                with self.subTest(editor=editor, claim=claim):
                    draft = "# 合奏\n\n" + claim
                    self.assertIn("“" + claim + "”", editor("改这篇稿", source, draft))

    def test_verbatim_details_and_questions_do_not_trigger_personal_fact_cues(self):
        from scripts.reader_text import personal_claim_notes
        claim = "我故意留了两把椅子。"
        for source, draft in ((claim, claim), ("我去过。", "我故意留了两把椅子吗？"),
                              ("六月我开始练琴。", "我开始练琴。"), ("", "假如我没问过呢。")):
            self.assertEqual(list(personal_claim_notes(source, draft)), [])
