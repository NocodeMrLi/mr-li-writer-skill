"""Editing should recover the writer's intentions without inventing a persona."""
import unittest
from unittest.mock import Mock

from scripts.edit_copy import polish_excerpt
from scripts.final_read import reading_flags
from scripts.reader_text import plain_language_notes
from scripts.writer import compose, draft_request, edit_request


class VoiceReview(unittest.TestCase):
    def test_cluster_of_familiar_asides_reaches_both_review_paths(self):
        body = "说实话，排队的人少了。\n\n讲真，窗口多了一个。\n\n说白了，明天可以再来。"
        for notes in (list(plain_language_notes(body)), list(reading_flags("", body)),
                      [edit_request("改顺", "排队的人少了。", body)]):
            self.assertTrue(any("口头禅" in note and "说实话" in note and "讲真" in note for note in notes))

    def test_staged_conversation_and_generic_farewell_are_questions(self):
        for body, phrase in [
            ("你是不是也有这样的感觉？\n\n先别急，听我慢慢说。", "你是不是"),
            ("一次只能导出当前页。\n\n让我们一起拭目以待，期待更多可能。", "拭目以待"),
            ("假设你要报班，先查日期。\n\n假如你要换工作，先投简历。\n\n再假设你想加薪，先看补贴。", "假设你"),
        ]:
            notes = list(plain_language_notes(body))
            self.assertTrue(any(phrase in note and "？" in note for note in notes), notes)

    def test_real_uncertainty_signoff_and_quoted_examples_are_left_alone(self):
        for body in [
            "说实话，我没想好。周六可能还得去一趟。",
            "假设你买了两张票。退掉一张，剩下那张还能用吗？",
            "我希望周五之前能等到回信，好赶上末班车。",
            "他写道：“你是不是也有这样的感觉？先别急，听我慢慢说。”",
            "> 说实话，挺累。\n\n讲真，我想歇会儿。\n\n```\n说白了，就这样。\n```",
            "## 参考资料\n\n让我们一起拭目以待，期待更多可能。",
        ]:
            self.assertEqual(list(plain_language_notes(body)), [], body)

    def test_repeated_judgment_cues_and_stage_directions_are_checked_in_context(self):
        from scripts.story_check import _inspect
        text = "我觉得颜色偏淡。\n\n我倒觉得窗口更方便。\n\n我个人觉得，字号够大。"
        self.assertTrue(any("我觉得" in n and "判断" in n for n in plain_language_notes(text)))
        for sample in ("我上周实测了，新版能用。", "店门口的招牌上还挂着旧名字。"):
            self.assertIn("亲历或现场", _inspect("报道解读", "门店更名。", "# 门店安排\n" + sample))
        self.assertNotIn("亲历或现场", _inspect("报道解读", "店员说：“我上周实测了。”", "# 门店安排\n店员说：“我上周实测了。”"))

    def test_voice_guidance_reaches_both_drafts_without_example_facts(self):
        for brief in ("按新闻链接写一篇公众号文章", "用这份记录写随笔"):
            prompt = draft_request(brief, "店里今晚提早打烊。")
            self.assertIn("语气词", prompt)
            self.assertNotIn("成套的书", prompt)


class ExcerptFidelity(unittest.TestCase):
    def test_an_additive_slogan_is_not_a_negated_claim(self):
        original = "这不仅是一次升级，更是一次跨越。现在能导出当前页了。"
        expected = "现在能导出当前页了。"
        self.assertEqual(polish_excerpt("去掉空话", original, lambda *_: expected), expected)

    def test_local_edit_never_makes_up_a_trial_or_claim(self):
        original = "这里能导出当前页。"
        for line in ["我亲自试过，" + original, "我上周实测了，" + original,
                     original + "只花了3秒。", original + "编辑说：“快。”",
                     "这里不能导出当前页。", "这里可能能导出当前页。"]:
            self.assertEqual(polish_excerpt("去 AI 味", original, lambda *_: line), original, line)

    def test_an_invented_trial_in_a_heading_is_also_rejected(self):
        original = "## 新版\n\n这里能导出当前页。"
        for brief in ("只改标题", "改顺这个小节"):
            for headline in ("我亲测过了", "3秒就能导出"):
                with self.subTest(brief=brief, headline=headline):
                    result = polish_excerpt(brief, original, lambda *_: original.replace("新版", headline))
                    self.assertEqual(result, original)

    def test_a_natural_edit_keeps_the_scope_of_a_trial(self):
        original = "我用了两天，只有新机能用。"
        for proposed in ("我用了三天，只有新机能用。", "我用了两天，只有新机能用。实测只要三秒。"):
            self.assertEqual(polish_excerpt("改自然", original, lambda *_: proposed), original)

    def test_preserve_both_actual_denial_and_the_persons_voice(self):
        for original, replacement in [
            ("上周还不能用。", "上周还能用。"),
            ("他没说不去。", "他说不去。"),
            ("我也许能去。", "我能去。"),
            ("她说：“再等等。”", "她说：“等一下。”"),
        ]:
            self.assertEqual(polish_excerpt("改顺", original, lambda *_: replacement), original)
        original = "我实测过了，确实只能导出当前页。"
        expected = "我实测过了，只能导出当前页。"
        self.assertEqual(polish_excerpt("改顺", original, lambda *_: expected), expected)


class MaterialBoundary(unittest.TestCase):
    def test_citation_wrappers_alone_are_not_source_text(self):
        url = "https://example.com/a"
        for wrapper in ("来源：" + url, "[原文](" + url + ")", "<" + url + ">",
                        "1. " + url, "原文链接：" + url + "。", "来源：" + url + "\n- " + url):
            host = Mock()
            with self.subTest(wrapper=wrapper), self.assertRaisesRegex(ValueError, "缺少报道正文"):
                compose("根据链接写篇文章", wrapper, host)
            host.assert_not_called()
            material = wrapper + "\n周二开门。"
            self.assertIn("周二开门。", draft_request("根据链接写篇文章", material))


class ContextualReading(unittest.TestCase):
    def test_an_unspoken_question_followed_by_an_answer(self):
        source = "想告诉他一件事，话到嘴边又咽回去了。\n\n手上忙的人接了一句，等会儿。"
        self.assertTrue(any("听见" in note for note in plain_language_notes(source)))
        for text in ("话到嘴边又咽回去了。\n\n我继续吃饭。",
                     "话到嘴边又咽回去了。后来我告诉他了。\n\n他回了一句，谢谢。",
                     "> 话到嘴边又咽回去了。\n\n他回了一句。"):
            self.assertFalse(any("听见" in note for note in plain_language_notes(text)))

    def test_headline_quoting_only_the_confident_half_of_a_tentative_answer(self):
        source = "她说：“下次如果顺利，可能会再试一次。”"
        def warned(head):
            return any("摘引" in note for note in reading_flags(source, "# " + head + "\n\n" + source))
        self.assertTrue(warned("她决定“再试一次”"))
        self.assertFalse(warned("她说“可能会再试一次”"))
        self.assertFalse(warned("她可能会“再试一次”"))
        self.assertFalse(warned("第二次机会"))

    earlier = ("# 选书\n\n假如你在旧书摊遇到一本手抄本。", "假设今天要去滑冰。")
    article = "# 到站\n\n假设门口停了一辆大巴。\n\n先看车牌。"

    def test_non_news_compose_uses_the_pattern_but_no_private_names(self):
        prompts = {}
        def answer(stage, prompt):
            prompts[stage] = prompt
            return {"draft":self.article, "edit":"[]", "check":"OK"}[stage]
        result = compose("写一段出行提示", "假设门口停了一辆大巴。先看车牌。",
                         answer, recent=self.earlier, pre_read=False)
        self.assertEqual(result, self.article)
        self.assertIn("假设开场", prompts["edit"])
        self.assertNotIn("手抄本", str(prompts))
        self.assertNotIn("滑冰", str(prompts))

    def test_copy_comparison_excludes_duplicates_quotes_and_references(self):
        from scripts.reader_text import recurring_voice_notes
        def notes(*articles):
            return list(recurring_voice_notes(self.article, articles))
        self.assertTrue(notes(*self.earlier))
        self.assertFalse(notes(self.earlier[1], self.earlier[1]))
        self.assertFalse(notes(self.earlier[0], self.article))
        self.assertFalse(notes(self.earlier[0], "> 假设在等车。\n\n## 参考资料\n假设在开会。"))
        self.assertFalse(notes(self.earlier[0], "“假设她来不了。”"))
        self.assertFalse(notes(self.earlier[0], "不用设想。\n\n假设有雨。"))

    def test_batch_lint_reports_style_without_rejecting_or_rewriting(self):
        import subprocess
        import tempfile
        import sys
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder:
            paths = [Path(folder) / (str(i) + ".md") for i in range(3)]
            for path, draft in zip(paths, (self.article, *self.earlier)):
                path.write_text(draft, encoding="utf-8")
            lint = Path(__file__).resolve().parents[1] / "scripts/lint_article.py"
            result = subprocess.run([sys.executable, lint, paths[0], "--compare-with", paths[1],
                                     "--compare-with", paths[2]], text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("假设开场", result.stdout)
            self.assertEqual(paths[0].read_text(encoding="utf-8"), self.article)
