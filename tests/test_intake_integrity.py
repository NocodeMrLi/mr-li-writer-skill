"""Offline checks for task scope, evidence records and material extraction."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import extract_seed, read_article
from scripts import validate_research_scope as research
from scripts import validate_task_intake as intake


class RequestScopeTests(unittest.TestCase):
    def test_partial_permission_does_not_confirm_other_choices(self):
        for prompt in (
            "所有标题都自动匹配，内容先问我。",
            "标题和封面都你看着办。",
            "本次交付样式直接处理，其余先确认。",
            "标题，自动匹配。",
            "全流程的标题不用问，内容先确认。",
            "标题不用问，平台先问我。",
            "写公众号文章，只有配图自动匹配。",
            "字数自动匹配。",
            "作者署名你看着办。",
            "开头、结尾都你看着办。",
            "请自动匹配插图。",
            "配图，自动匹配。",
            "只让你自动匹配创作方向。",
            "请不要帮我自动匹配。",
            "请分析这句原话：“本次全部你看着办”。",
            "参考 https://example.org/自动匹配 写一篇。",
        ):
            with self.subTest(prompt=prompt):
                state = intake.state_from_prompt(prompt)
                errors, _, _ = intake.validate(state, phase="task-list")
                self.assertIn("内容目标", {label for label, _ in errors})

    def test_questions_and_pending_confirmation_do_not_delegate_the_task(self):
        for prompt in ("先问我再自动匹配", "先问我，再自动匹配。", "等我确认后直接处理。",
                       "你能自动匹配吗？", "可以自动匹配吗", "是否自动匹配", "直接处理？"):
            with self.subTest(prompt=prompt):
                state = intake.state_from_prompt(prompt)
                self.assertTrue(intake.validate(state, phase="task-list")[0])
                stale = intake.state_from_prompt("不用问，直接处理。")
                stale["content_goal"]["user_quote"] = prompt
                self.assertTrue(intake.validate(stale, phase="task-list")[0])

    def test_whole_task_permission_is_still_recognized(self):
        for prompt in (
            "写篇公众号文章，本次全部你看着办。",
            "标题我自己写，其余选项自动匹配。",
            "平台、内容目标、创作方向、交付样式都自动匹配。",
            "发布平台、内容目标、创作方向、平台交付样式都自动匹配。",
            "不用问，直接处理。",
            "平台选公众号，其他自动匹配。",
            "不用问，平台选公众号。",
            "帮我写一篇公众号文章，剩下的都你看着办。",
            "请自动匹配。",
            "请你直接处理这篇文章。",
            "请直接处理这篇公众号文章。",
            "请把这篇文章直接处理。",
            "本次全部都由你看着办。",
            "写篇公众号文章并自动匹配。",
        ):
            with self.subTest(prompt=prompt):
                state = intake.state_from_prompt(prompt)
                self.assertFalse(intake.validate(state, phase="task-list")[0])

    def test_alternatives_or_conflicts_are_not_confirmed(self):
        for text in ("平台：公众号还是知乎？", "平台选择公众号或知乎", "发布平台：公众号，发到知乎",
                     "原文说“写一篇公众号文章”，请分析语气。", "参考 https://example.org/发到知乎"):
            with self.subTest(text=text):
                self.assertFalse(intake.state_from_prompt(text)["platform"]["confirmed"])
        self.assertEqual(intake.detect_prompt_platform("不要发知乎，发到公众号。"), "公众号")

    def test_only_a_complete_article_can_use_the_chat_shortcut(self):
        link = "https://example.org/news "
        for brief in ("怎么写公众号文章？", "我没说写公众号文章", "写公众号文章的标题",
                      "写篇公众号文章，先拟一个大纲", "写公众号文章，先出标题",
                      "写一篇公众号文章，发公众号。", "写篇公众号文章，只给我标题。",
                      "请写篇公众号文章，暂时只想看看开头。", "请写篇公众号文章，别动笔。",
                      "请写篇公众号文章，先让我看第一段。", "请写篇公众号文章，暂时不要开始。",
                      "写篇公众号文章，发到公司公众号", "原文说“写篇公众号文章”，分析这句话",
                      "写篇公众号文章，另存为“HTML”"):
            with self.subTest(brief=brief):
                self.assertFalse(intake.link_text_request(link + brief))
        self.assertTrue(intake.link_text_request(link + "请写篇公众号文章，标题短一点。"))
        self.assertTrue(intake.link_text_request(link + "请写篇公众号文章，只给我标题和正文。"))
        self.assertTrue(intake.link_text_request(link + "请写篇公众号文章，开头和结尾都简短一点。"))

    def test_null_is_not_a_confirmed_value_or_task_context(self):
        state = intake.state_from_prompt("写公众号文章，本次全部你看着办。")
        state["brief"] = {"value": None}
        state["original_prompt"] = None
        state["content_goal"]["value"] = None
        state["platform"]["value"] = 7
        errors, _, _ = intake.validate(state, phase="draft")
        self.assertEqual({label for label, _ in errors}, {"发布平台", "内容目标", "资料搜集"})

    def test_state_directories_fail_cleanly_at_both_cli_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            for script in (research.__file__, intake.__file__):
                with self.subTest(script=script):
                    result = subprocess.run([sys.executable, script, tmp], capture_output=True, text=True)
                    self.assertEqual(result.returncode, 2)
                    self.assertIn("[阻断]", result.stdout)
                    self.assertNotIn("Traceback", result.stderr)


class ResearchRecordTests(unittest.TestCase):
    def setUp(self):
        self.scope = {
            "external_search_done": True,
            "official_sources_checked": True,
            "source_entities": [{
                "name": "图书馆",
                "role": "official",
                "claim_scope": "馆内服务",
                "reader_visibility": "named",
                "authority_matched": True,
            }],
            "source_mix": "图书馆网站与读者提供的报道",
        }

    def test_brief_and_topic_have_the_same_checks_as_original_request(self):
        for key in ("original_prompt", "topic", "brief", "title", "source_summary"):
            state = intake.state_from_prompt("写公众号文章，本次全部你看着办。")
            state[key] = "报名时间及资格"
            with self.subTest(key=key):
                self.assertFalse(intake.validate(state, phase="task-list")[0])
                for phase in ("draft", "layout", "delivery"):
                    errors, _, _ = intake.validate(state, phase=phase)
                    self.assertTrue(any("最新核验" in reason for _, reason in errors))
                    self.assertTrue(any("官方/权威" in reason for _, reason in errors))

    def test_a_supplied_source_requires_research_without_forcing_high_risk_checks(self):
        for state in (
            {"original_prompt": "依据 https://example.org/story 写随笔"},
            {"brief": "请根据故事.pdf写随笔"},
            {"research_scope": {"user_seed_sources": ["故事.docx"]}},
        ):
            with self.subTest(state=state):
                self.assertTrue(research.validate_research_scope(state))
                state.setdefault("research_scope", {}).update(self.scope)
                self.assertFalse(research.validate_research_scope(state))

    def test_seed_only_permission_respects_the_users_scope(self):
        for prompt in ("只用这些材料。", "只基于我给的资料写。", "只根据原文写", "不要搜索", "只看原文写",
                       "不要联网", "仅用给定资料", "仅限于我给的资料", "无需补查", "只用这篇文章",
                       "只用我上面发的", "不要再补充外部信息", "不需要联网", "不允许额外搜索",
                       "只用这条新闻。", "只用 https://example.org/notice", "请按“不要联网”执行。"):
            state = {"original_prompt": "图书馆报名时间。" + prompt,
                     "research_scope": {"source_entities": self.scope["source_entities"]}}
            with self.subTest(prompt=prompt):
                self.assertFalse(research.validate_research_scope(state))

    def test_examples_and_unconfirmed_boundaries_cannot_cancel_research(self):
        for state in (
            {"original_prompt": "考试报名，原文说“不联网”，请核查。"},
            {"original_prompt": "考试报名 https://example.org/不要联网"},
            {"original_prompt": "考试报名，不要只根据原文写，记得外查。"},
            {"original_prompt": "考试报名，用大白话写，不限于原文。"},
            {"original_prompt": "考试报名，只用大白话写。"},
            {"original_prompt": "考试报名", "source_boundary": {"value": "不再外查", "confirmed": False}},
        ):
            with self.subTest(state=state):
                state["research_scope"] = {"source_entities": self.scope["source_entities"]}
                self.assertTrue(research.validate_research_scope(state))

    def test_output_filenames_are_not_mistaken_for_sources_and_freshness_is_independent(self):
        self.assertFalse(research.validate_research_scope({"original_prompt": "写一篇随笔，保存为 story.md"}))
        self.assertTrue(research.validate_research_scope({"original_prompt": "核对最新动态"}))

    def test_nonempty_negative_flags_and_null_evidence_do_not_confirm_research(self):
        scope = self.scope
        scope.update(independent_crosscheck_checked=True, freshness_checked=True)
        state = {"original_prompt": "最新报名时间", "research_scope": scope}
        self.assertFalse(research.validate_research_scope(state))
        for key, value in (("official_sources_checked", "false"), ("freshness_checked", {"checked": "no"}),
                           ("independent_crosscheck_checked", 1), ("source_mix", None)):
            with self.subTest(key=key):
                state["research_scope"] = dict(scope, **{key: value}, seed_only_confirmed="false")
                self.assertTrue(research.validate_research_scope(state))
        for key in ("name", "claim_scope"):
            entity = dict(scope["source_entities"][0], **{key: None})
            state["research_scope"] = dict(scope, source_entities=[entity])
            self.assertTrue(research.validate_research_scope(state))

    def test_high_risk_is_not_inferred_from_a_single_character_in_personal_prose(self):
        state = {"original_prompt": "写一篇随笔，讲讲我今天为什么这么高兴。"}
        self.assertFalse(research.risk_requires_external_research(state, {}))
        self.assertTrue(research.risk_requires_external_research(state, {"risk": "高"}))


class MaterialExtractionTests(unittest.TestCase):
    def test_table_rows_do_not_merge_adjacent_numbers_or_lose_empty_cells(self):
        body = "这是开票当天的记录。" * 12
        raw = (f"<article><p>{body}</p><table><tr><th>票价</th><th>余票</th></tr>"
               "<tr><td><p>52</p></td><td>56</td></tr><tr><td></td><td>0</td></tr>"
               "</table><p>余票以<em>现场</em>为准。</p></article>").encode()
        result = read_article.extract(raw, "https://example.org/story")
        rows = result["paragraphs"]
        self.assertEqual(rows[0], body)
        self.assertEqual(rows[-1], "余票以现场为准。")
        self.assertEqual([[cell.strip() for cell in row.split("|")[1:-1]] for row in rows[1:-1]],
                         [["票价", "余票"], ["52", "56"], ["", "0"]])

    def test_hidden_versions_do_not_change_visible_numbers(self):
        raw = ("<article><p>" + "正文。" * 36 + "</p><p>余票"
               '<span style="color:red; display: none !important">32</span>'
               '<span aria-hidden="TRUE">21</span>90张。</p></article>').encode()
        result = read_article.extract(raw, "https://example.org/story")
        self.assertEqual(result["paragraphs"][-1], "余票90张。")

    def test_docx_table_survives_the_markdown_to_html_round_trip(self):
        try:
            import docx
        except ImportError as exc:
            self.skipTest(str(exc))
        from scripts.build_html import md_to_html
        with tempfile.TemporaryDirectory() as tmp:
            document = docx.Document()
            document.add_paragraph("开售前。")
            table = document.add_table(rows=2, cols=2)
            for cell, text in zip([c for row in table.rows for c in row.cells],
                                  ["说明", "余票", "甲|乙", "12"]):
                cell.text = text
            document.add_paragraph("售完为止。")
            path = Path(tmp) / "列表.docx"
            document.save(path)
            html = md_to_html(extract_seed.extract_docx(path))
        self.assertIn("<table", html)
        self.assertIn("甲|乙", html)
        self.assertLess(html.index("开售前"), html.index("12"))
        self.assertLess(html.index("12"), html.index("售完为止"))

    def test_ocr_failure_keeps_docx_body_and_other_images(self):
        try:
            import docx
            from PIL import Image
        except ImportError as exc:
            self.skipTest(str(exc))
        with tempfile.TemporaryDirectory() as tmp:
            document = docx.Document()
            document.add_paragraph("需要保留的正文。")
            for color in ("red", "blue"):
                image = str(Path(tmp) / (color + ".png"))
                Image.new("RGB", (8, 8), color).save(image)
                document.add_picture(image)
            path = Path(tmp) / "材料.docx"
            document.save(path)
            with mock.patch.object(extract_seed, "ocr_image", side_effect=[ValueError("损坏的图片"), "第二图"]):
                text = extract_seed.extract_docx(path)
        self.assertIn("需要保留的正文。", text)
        self.assertIn("失败", text)
        self.assertIn("第二图", text)

    def test_missing_optional_dependency_does_not_skip_later_files_or_leak_redacted_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "小明.png"
            second = Path(tmp) / "后续小明.txt"
            first.touch()
            second.touch()
            result = subprocess.run(
                [sys.executable, "-S", extract_seed.__file__, str(first), str(second), "--redact-term", "小明"],
                capture_output=True, text=True,
            )
        self.assertEqual(result.returncode, 2)
        self.assertIn("后续", result.stderr)
        self.assertNotIn("小明", result.stdout + result.stderr)

    def test_a_short_redaction_does_not_expose_the_end_of_a_longer_term(self):
        for terms in (["小林", "小林老师"], ["小林老师", "小林"]):
            self.assertEqual(extract_seed.apply_redactions("小林与小林老师", terms), "[已按要求脱敏]与[已按要求脱敏]")
