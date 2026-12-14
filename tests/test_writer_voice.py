"""Reader-facing regression cases for editing, rendering and delivery."""
import contextlib
import html
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_quality_gates import ROOT, build_gzh, build_html, confirmed_state, load_module


def visible(markup):
    return re.sub(r"\s+", "", html.unescape(re.sub("<[^>]+>", "", markup)))


class VoiceChecks(unittest.TestCase):
    def lint(self, body, *options):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "article.md"
            path.write_text("# 小记\n\n" + body, encoding="utf-8")
            return subprocess.run(
                [sys.executable, str(ROOT / "scripts/lint_article.py"), str(path),
                 "--mode", "platform-native", "--strict-delivery", *options],
                capture_output=True, text=True, check=False,
            )

    def test_technical_subject_is_not_the_writers_workflow(self):
        body = "使用 AI 辅助校对时，先打开检索结果。原始数据由传感器采集。"
        result = self.lint(body)
        self.assertEqual(result.returncode, 0, result.stdout)
        for builder in (build_gzh, build_html):
            with contextlib.redirect_stderr(io.StringIO()) as output:
                builder.warn_process_leaks(body)
            self.assertEqual(output.getvalue(), "")

    def test_explicit_task_residue_stays_blocking(self):
        for text in ("根据用户提供的素材，下面是文章正文。", "本文由 AI 生成。",
                     "本次检索结果显示，更新已上线。", "本文为二创整理。"):
            with self.subTest(text=text):
                self.assertEqual(self.lint(text).returncode, 1)
                for builder in (build_html, build_gzh):
                    with contextlib.redirect_stderr(io.StringIO()) as output:
                        builder.warn_process_leaks(text)
                    self.assertTrue(output.getvalue())

    def test_author_voice_warnings_are_local_and_nonblocking(self):
        for text, signal in (
            ("视频里有一句话挺有意思。", "素材"),
            ("截图里可以看到，菜单变了。", "素材"),
            ("真正值得关注的是速度。\n\n更值得琢磨的是成本。", "路标"),
            ("我实测了三次。", "亲测"),
            ("周五恢复了按钮。\n\n时间会给出答案。", "结尾"),
        ):
            with self.subTest(text=text):
                result = self.lint(text)
                self.assertEqual(result.returncode, 0, result.stdout)
                self.assertIn(signal, result.stdout)

    def test_no_voice_warnings_for_attribution_quotes_code_or_source_titles(self):
        text = ("小林在直播中说：“时间会给出答案。”\n\n"
                "小周只测了一次。我不确定他有没有开缓存。\n\n"
                "> 视频里有一句话挺有意思。\n\n"
                "```text\n我实测了三次。\n```\n\n"
                "## 参考资料\n\n[截图里可以看到](https://example.org/read)")
        result = self.lint(text, "--require-sources")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("[警告]", result.stdout)

    def test_unrelated_link_does_not_fill_empty_references(self):
        text = "参见 [工具](https://example.org/)。\n\n## 参考资料\n\n## 附录\nhttps://example.org/"
        self.assertEqual(self.lint(text, "--require-sources").returncode, 1)

    def test_percentage_next_to_chinese_requires_source(self):
        for body in ("只有50%通过。", "只有５０％通过。"):
            with self.subTest(body=body):
                self.assertEqual(self.lint(body).returncode, 1)

    def test_examples_of_editorial_language_are_not_author_claims(self):
        for text in ('她说：“我亲自试过了。”', '别把“本文由 AI 生成”写成“全部手写”。',
                     '示例代码见下。\n\n```text\n我采访过十位读者。\n```'):
            with self.subTest(text=text):
                result = self.lint(text)
                self.assertEqual(result.returncode, 0, result.stdout)

    def test_separate_paragraphs_cannot_form_a_reversal(self):
        self.assertNotIn("翻案", self.lint("这不是我的稿子。\n\n而是另一个故事。").stdout)

    def test_tone_notes_prompt_review_without_imposing_a_style(self):
        for body in ("【本段语气：从惊讶转入理性】\n消息已经确认。",
                     "（此处切换为冷幽默口吻）\n好消息只剩一行。"):
            result = self.lint(body)
            self.assertEqual(result.returncode, 0)
            self.assertIn("语气批注", result.stdout)
        for body in ("他说：“【本段语气：平静】是给演员看的。”",
                     "语气：克制。这里讨论的是戏剧教学。",
                     "“说正经的。”她笑了笑。",
                     "今天闭馆。\n\n明早九点开门。",
                     "> 【本段语气：平静】\n\n```\n（此处切换为冷幽默口吻）\n```"):
            self.assertNotIn("语气批注", self.lint(body).stdout)

    def test_byline_is_local_to_the_current_request(self):
        body = "文｜晴子\n\n她给的样稿里写着“文｜小路”。"
        self.assertEqual(self.lint(body, "--byline", "晴子").returncode, 0)
        for expected in ("小路", ""):
            result = self.lint(body, "--byline", expected)
            self.assertEqual(result.returncode, 1)
            self.assertIn("署名", result.stdout)
        self.assertEqual(self.lint("> 文｜晴子", "--byline", "").returncode, 0)
        self.assertEqual(self.lint("**文｜「读城」编辑部**", "--byline", "「读城」编辑部").returncode, 0)
        self.assertEqual(self.lint("记录。\n\n```\n文｜旧名\n```", "--byline", "").returncode, 0)
        self.assertEqual(self.lint("没有写名字。", "--byline", "晴子").returncode, 1)
        self.assertEqual(self.lint("文｜晴子\n\n文｜小路", "--byline", "晴子").returncode, 1)
        self.assertEqual(self.lint("文｜小路").returncode, 0)

    def test_comparison_flags_reused_turns_without_rejecting_or_matching_references(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "first.md"
            end = "早点说还得等这么久，我就能赶上那班公交车了。"
            tail = "\n\n> 这句长长的引文出现在两篇不同的文章里。\n\n## 参考资料\n\nhttps://example.com/long/path"
            path.write_text("# 第一篇\n\n坐车。\n\n" + end + tail, encoding="utf-8")
            result = self.lint("换个开头。\n\n" + end + tail, "--compare-with", str(path))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("收尾", result.stdout)
            other = Path(tmp) / "another" / path.name
            other.parent.mkdir()
            other.write_bytes(path.read_bytes())
            both = self.lint(end, "--compare-with", str(path), "--compare-with", str(other))
            self.assertIn(str(path), both.stdout)
            self.assertIn(str(other), both.stdout)
            self.assertNotIn("相似", self.lint("这回骑车了。" + tail, "--compare-with", str(path)).stdout)
            self.assertEqual(self.lint("骑车。", "--compare-with", str(path) + ".missing").returncode, 2)


class ReaderCopy(unittest.TestCase):
    def test_note_preview_keeps_only_this_drafts_byline(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            state = confirmed_state("小红书", "手机卡片预览", "写小红书随笔，只基于我给的资料写，不再外查")
            for key, value in (("content_goal", "普通传播"), ("writing_direction", "生活随笔")):
                state[key].update(value=value, user_quote=value)
            (path / "state.json").write_text(json.dumps(state), encoding="utf-8")
            for credit in ("文｜阿黎", "", "文｜小青 & 大林"):
                with self.subTest(credit=credit):
                    source = "# 一次停更\n\n" + credit + "\n\n周五恢复更新。"
                    (path / "note.md").write_text(source, encoding="utf-8")
                    result = subprocess.run(
                        [sys.executable, str(ROOT / "scripts/build_html.py"), "note.md",
                         "--platform", "小红书", "--task-state", "state.json", "--emit-pair"],
                        cwd=path, capture_output=True, text=True,
                    )
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    for filename in ("note.html", "note-preview.html"):
                        page = (path / filename).read_text(encoding="utf-8")
                        card = visible(page.split("<article", 1)[1].split("</article>", 1)[0])
                        self.assertNotIn("Mr.LiWriter", card)
                        self.assertEqual(card.count("文｜"), int(bool(credit)))
                        self.assertIn(visible(credit) + "周五恢复更新。", card)
                    copied = re.search(r'<textarea[^>]*id="plainText"[^>]*>(.*?)</textarea>', page, re.S)
                    self.assertEqual(html.unescape(copied.group(1)), build_html.markdown_to_plain_text(source))

    def test_themes_preserve_title_credit_quote_and_actual_last_line_once(self):
        lines = ["门又开了", "文｜小李", "周一锁上了门。", "钥匙呢？", "钥匙还插在门上。"]
        md = "# %s\n\n%s\n\n%s\n\n> %s\n\n%s" % tuple(lines)
        for theme in build_gzh.THEMES:
            with self.subTest(theme=theme):
                plain = visible(build_gzh.build_component_section(md, "", theme))
                self.assertNotIn("mr.liwriter", plain.lower())
                self.assertTrue(plain.endswith(lines[-1]), plain)
                for line in lines:
                    self.assertEqual(plain.count(line), 1, plain)
                self.assertEqual(sorted(lines, key=plain.index), lines)

    def test_no_credit_no_fabricated_intro_or_outro(self):
        for theme in build_gzh.THEMES:
            for md in ("# 只说一件事\n\n周四停更。\n\n周五恢复。", "# 只说一件事\n\n- 周四停更。\n- 周五恢复。"):
                with self.subTest(theme=theme, md=md):
                    plain = visible(build_gzh.build_component_section(md, "", theme))
                    self.assertEqual(plain.count("周四停更。"), 1, plain)
                    self.assertEqual(plain.count("周五恢复。"), 1, plain)
                    self.assertNotRegex(plain.lower(), r"mr\.li|把一个想法|值得说的话|转发|点赞")

    def test_a_story_is_not_a_how_to_or_breaking_news(self):
        for theme in ("olive-journal", "moyu-ticket", "moyu-green"):
            md = "# 雨还没停\n\n这事怎么说呢。\n\n他刚刚回家。"
            plain = visible(build_gzh.build_component_section(md, "", theme))
            self.assertNotRegex(plain, r"最新消息|实用指南|行动清单|方法参考|雨还没停·")

    def test_emphasis_does_not_split_a_model_name_or_release_number(self):
        for theme in ("red-white", "graphite-minimal"):
            md = "# 发布记录\n\nAudioCraftDemo-2.3 今天开放。\n\n只支持转写。"
            output = build_gzh.build_component_section(md, "", theme)
            self.assertIn("AudioCraftDemo-2.3", output)

    def test_technical_intro_is_not_an_internal_badge(self):
        validator = load_module("voice_gzh_validation", "scripts/validate_gzh_html.py")
        md = "# 试了两种写法\n\n提示词可以短一点。\n\n两次结果一样。"
        for theme in build_gzh.THEMES:
            with self.subTest(theme=theme):
                output = build_gzh.build_component_section(md, "", theme)
                errors, _, _ = validator.validate(output)
                self.assertFalse(errors, errors)

    def test_ticket_does_not_assign_a_rating_to_an_unrated_story(self):
        plain = visible(build_gzh.build_component_section("# 小记\n\n再等两天。", "", "moyu-ticket"))
        self.assertNotRegex(plain, "★★★★★|GRADE|精选")

    def test_ticket_short_quote_is_not_lost(self):
        plain = visible(build_gzh.component_quote("moyu-ticket", build_gzh.load_theme_components("moyu-ticket"), "钥匙呢？"))
        self.assertEqual(plain, "钥匙呢？")

    def test_publisher_uses_source_title_without_cli_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            state = confirmed_state(original_prompt="写一篇公众号随笔，只基于我给的资料写，不再外查")
            for key, value in (("content_goal", "普通传播"), ("writing_direction", "生活随笔")):
                state[key].update(value=value, user_quote=value)
            (path / "state.json").write_text(json.dumps(state), encoding="utf-8")
            (path / "article-source.md").write_text("# 一把钥匙\n\n周四停更。", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts/build_html.py"), "article-source.md",
                 "--platform", "公众号", "--task-state", "state.json", "-o", "output.html",
                 "-t", "moyu-green", "--theme-confirmed"], cwd=path, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for page in path.glob("*.html"):
                self.assertIn("一把钥匙", visible(page.read_text(encoding="utf-8")))
                self.assertNotIn("article-source", page.read_text(encoding="utf-8"))
            self.assertEqual(len(list(path.glob("*.html"))), 2)
