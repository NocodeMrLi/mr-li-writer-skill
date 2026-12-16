"""A narrow commission must not turn into another pass of generative rewriting."""
import unittest
from unittest.mock import Mock

from scripts.edit_copy import edit_notes, polish_excerpt


class PreserveCopyVoice(unittest.TestCase):
    def test_cut_only_never_paraphrases_what_survives(self):
        source = "面醒着呢。我也醒着呢。静待美好发生。"
        for editor in (edit_notes, polish_excerpt):
            for replacement in ("我在等面醒。", "我也醒着呢。面醒着呢。", "面醒着呢。别急。"):
                with self.subTest(editor=editor, replacement=replacement):
                    self.assertEqual(editor("只删空话。", source, lambda *_: replacement), source)
            good = "面醒着呢。我也醒着呢。"
            self.assertEqual(editor("只删空话。", source, lambda *_: good), good)

    def test_cutting_the_end_cannot_shorten_a_refrain_near_the_start(self):
        source = "抢着洗。抢着洗。轮到刷锅，都散了。家的意义尽在其中。"
        for editor in (edit_notes, polish_excerpt):
            for good in (True, False):
                expected = "抢着洗。抢着洗。轮到刷锅，都散了。"
                proposed = expected if good else expected[4:]
                self.assertEqual(editor("只删掉结尾的套话", source, lambda *_: proposed),
                                 expected if good else source)

    def test_a_cut_preserves_the_heading_and_only_removes_the_requested_sentence(self):
        source = "###  东市收摊\r\n\r\n这就叫双向奔赴。小摊撤了，我的凳子还在。"
        draft = "## 散场\n\n小摊撤了，我的凳子还在。"
        self.assertEqual(polish_excerpt("只删开头那句空话", source, lambda *_: draft),
                         source.replace("这就叫双向奔赴。", ""))

    def test_unmarked_rewrite_is_not_a_deletion_request(self):
        original = "面已经发完了，我也已经醒了。"
        rewrite = "面醒了，我也醒了。"
        for editor in (edit_notes, polish_excerpt):
            for brief in ("别只删套话，请重写。", "只去掉 AI 味，换个说法。", "只去掉最后一段的公文腔。"):
                self.assertEqual(editor(brief, original, lambda *_: rewrite), rewrite)

    def test_synonyms_for_single_sentence_cuts_never_allow_rewrites(self):
        source = "我给他留了碗面。天冷了。"
        for editor in (edit_notes, polish_excerpt):
            for order, expected in (("只去掉最后一句。", "我给他留了碗面。"), ("只拿掉第一句。", "天冷了。")):
                with self.subTest(editor=editor.__name__, order=order):
                    self.assertEqual(editor(order, source, lambda *_: expected), expected)
                    self.assertEqual(editor(order, source, lambda *_: "他吃面去了。"), source)

    def test_single_cut_rejects_a_second_loss_even_when_an_entire_prefix_matches(self):
        source = "该开门了。门口的雪，我先扫。一起为美好努力。"
        for editor in (edit_notes, polish_excerpt):
            for brief in ("只删最后一句，不要重写。", "末尾只删一句。"):
                self.assertEqual(editor(brief, source, lambda *_: "该开门了。"), source)

    def test_a_last_sentence_cut_cannot_take_the_preceding_dialogue(self):
        opening = "摊主收了秤。"
        for dialogue in ("她问：“下回还来吗？”", "她说：「先别走。把葱带上！」",
                         "“下回还来吗？”她问，“下雨也来吗？”"):
            expected = opening + dialogue
            source = expected + "这就是烟火气。"
            for editor in (edit_notes, polish_excerpt):
                for reply in (expected, opening):
                    with self.subTest(editor=editor.__name__, dialogue=dialogue, reply=reply):
                        result = editor("只删最后一句。", source, lambda *_: reply)
                        self.assertEqual(result, expected if reply == expected else source)

    def test_quotes_stay_with_their_speaker_or_host_sentence(self):
        for quote, rest in (("“下回还来吗？”", "她问。"), ("“下回还来吗？”", "我问她。"),
                            ("听见“下回还来吗？”", "这句话，我笑了。")):
            source = quote + rest + "雨停了。"
            for editor in (edit_notes, polish_excerpt):
                with self.subTest(editor=editor.__name__, quote=quote):
                    self.assertEqual(editor("只删第一句。", source, lambda *_: "雨停了。"), "雨停了。")
                    self.assertEqual(editor("只删第一句。", source, lambda *_: rest + "雨停了。"), source)

    def test_a_new_speaker_starts_a_turn_and_a_keep_request_is_not_a_deletion(self):
        first = "她问：“下回还来吗？”"
        source = first + "我答：“来。”"
        for editor in (edit_notes, polish_excerpt):
            for sep in ("，", ",", "；", ";"):
                with self.subTest(editor=editor.__name__, separator=sep):
                    request = f"只删最后一句{sep}保留“下回还来吗？”"
                    self.assertEqual(editor(request, source, lambda *_: first), first)

    def test_spoken_delete_can_still_fulfil_an_independent_title_request(self):
        source = "我把橘子剥好，他捡走了皮。此情此景，让我感慨万千。"
        draft = "# 橘子皮\n\n我把橘子剥好，他捡走了皮。"
        self.assertEqual(edit_notes("拟个标题，正文只删最后一句", source, lambda *_: draft), draft)

    def test_paragraphing_plain_speech_must_not_paraphrase_it(self):
        source = "昨日借的伞，今日轮到我送了。送回去的时候，天晴了。"
        for candidate in ("# 那把伞\n\n今天我去还伞了。", "# 那把伞\n\n" + source):
            self.assertEqual(edit_notes("只按原话分段，拟个标题", source, lambda *_: candidate),
                             "# 那把伞\n\n" + source)

    def test_keep_stage_can_protect_exact_words_through_both_review_paths(self):
        body = "这枚章磨得只剩个圈了。我还舍得叫它退休？"
        generic = "我舍不得扔掉磨旧的印章。"
        for title in ("", "## 旧物\n\n"):
            source = title + body
            def respond(stage, prompt):
                if stage == "keep":
                    return "【原样】我还舍得叫它退休？"
                return title + generic
            self.assertEqual(polish_excerpt("帮我改顺，保留我的口气", source, respond), source)

    def test_bad_readback_does_not_lose_the_first_good_edit(self):
        source = "袜子怎么总少一只。真是令人深思。我管洗衣机叫吞袜兽。"
        draft = source.replace("真是令人深思。", "")
        for bad in ("洗衣机又吃袜子了。", draft + "我试了3次。"):
            def respond(stage, _):
                return {"keep": "【原样】吞袜兽", "short": draft, "readback": bad}[stage]
            self.assertEqual(polish_excerpt("去掉多余的评价", source, respond), draft)

    def test_keep_does_not_import_words_from_a_model_or_override_a_rewrite(self):
        original = "盖戳的事儿，被我耽搁了。"
        draft = "我把盖戳的事耽搁了。"
        for brief, phrase in (("改顺", "多出来的提醒"), ("请重写为书面语", "事儿")):
            def respond(stage, _):
                return "【原样】" + phrase if stage == "keep" else draft
            self.assertEqual(polish_excerpt(brief, original, respond), draft)

    def test_internal_voice_marker_cannot_turn_up_in_readers_copy(self):
        source = "我那点手艺也就够我自己吃。"
        marked = "【原样】" + source
        self.assertEqual(polish_excerpt("改得自然点", source, lambda *_: marked), source)

    def test_oral_title_cannot_steal_a_body_edit(self):
        source = "我吃的是这家的馄饨，惦记的是那勺虾皮。"
        reply = Mock(return_value="# 那勺虾皮\n\n我想吃馄饨。")
        self.assertEqual(edit_notes("只拟标题，正文不动", source, reply), "# 那勺虾皮\n\n" + source)
        reply.assert_called_once()

    def test_oral_title_must_obey_the_author_even_when_the_host_disagrees(self):
        source = "总是我最后走，得把椅子搬回去。"
        reply = Mock(return_value="# 最后离开的人\n\n" + source)
        self.assertEqual(edit_notes("标题用《不急着走》，正文不动", source, reply),
                         "# 不急着走\n\n" + source)
        self.assertEqual(edit_notes("不要标题，帮我改顺", source, reply), source)

    def test_story_cannot_borrow_a_first_hand_trial(self):
        source = "师傅说，用完再洗就好。"
        self.assertEqual(edit_notes("整理成随笔。", source, lambda *_: source + "我也试过。"), source)

    def test_oral_edit_cannot_invent_claims_or_drop_real_uncertainty(self):
        original = "我猜周四也许能收工。"
        for proposal in ("我猜周四能收工。", original + "只用了3天。", "# 我亲测过了\n\n" + original):
            self.assertEqual(edit_notes("改顺，保留原意", original, lambda *_: proposal), original)

    def test_a_body_voice_request_still_allows_a_real_edit(self):
        original = "## 绕路\n\n关于那条路，我才懒得走呢。"
        draft = "## 绕路\n\n那条路，我才懒得走呢。"
        self.assertEqual(polish_excerpt("保留正文的口气，去掉公文腔", original, lambda *_: draft), draft)

    def test_explicit_sentence_cut_can_remove_its_own_qualifiers_and_numbers(self):
        for editor in (edit_notes, polish_excerpt):
            for brief, original in (("只删最后一句", "明天见。我的号码是12345。"),
                                    ("只删第一句", "不必多说。明天见。")):
                with self.subTest(editor=editor.__name__, brief=brief):
                    self.assertEqual(editor(brief, original, lambda *_: "明天见。"), "明天见。")
                    self.assertEqual(editor(brief, original, lambda *_: "改天见。"), original)
            self.assertEqual(editor("只删空话", "明天见。仅限会员。", lambda *_: "明天见。"),
                             "明天见。仅限会员。")

    def test_literal_cut_inside_a_sentence_cannot_lead_to_paraphrase(self):
        original = "我放下包，然后然后去排队。"
        brief = "只删掉多余的‘然后’"
        expected = "我放下包，然后去排队。"
        for editor in (edit_notes, polish_excerpt):
            for reply in (expected, "我放下包，去排队。", "我放下包，接着去排队。"):
                with self.subTest(editor=editor.__name__, reply=reply):
                    self.assertEqual(editor(brief, original, lambda *_: reply),
                                     expected if reply == expected else original)

    def test_a_quoted_cut_includes_its_punctuation_but_not_a_later_keep_request(self):
        expected = "我把勺子给他。"
        for literal, order in (("说真的，", "只删掉“说真的，”"), ("唉；算了。", "只去掉‘唉；算了。’"),
                               ("请重写。", "只删「请重写。」"), ("她说：“好。”", "只拿掉『她说：“好。”』")):
            source = literal + expected
            brief = f"{order}，保留“勺子”。"
            for editor in (edit_notes, polish_excerpt):
                for reply in (expected, "我递上汤勺。", literal + "我把碗给他。"):
                    with self.subTest(editor=editor.__name__, brief=brief, reply=reply):
                        result = editor(brief, source, lambda *_: reply)
                        self.assertEqual(result, expected if reply == expected else source)

    def test_keep_voice_does_not_freeze_body_in_either_word_order(self):
        original = "关于那条路，我才懒得走呢。"
        expected = "那条路，我才懒得走呢。"
        for editor in (edit_notes, polish_excerpt):
            for request in ("保留正文的口气", "正文保留我的口气", "正文保留原意"):
                self.assertEqual(editor(request + "，改顺", original, lambda *_: expected), expected)
            self.assertEqual(editor("正文保留，只改标题", original, lambda *_: expected), original)
