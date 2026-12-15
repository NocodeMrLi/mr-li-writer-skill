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

    def test_duplicate_heading_after_local_edit(self):
        result = self.lint("## 如何付款\n\n## 如何付款\n\n正文", "--platform", "公众号")
        self.assertIn("连续出现了两次", result.stdout)
        self.assertEqual(result.returncode, 0)

    def test_distinct_sections_and_examples_are_not_duplicate_headings(self):
        result = self.lint("## 价格\n10元\n## 价格\n20元\n~~~\n## 示例\n## 示例\n~~~\n> ## 引用\n> ## 引用", "--platform", "公众号")
        self.assertNotIn("连续出现了两次", result.stdout)

    def test_advice_can_use_only_known_numbers_and_still_need_review(self):
        with tempfile.TemporaryDirectory() as td:
            source = Path(td) / "source.txt"
            source.write_text("约300至500字。每份12元。要买八份。预算40元。涨了5%。", encoding="utf-8")
            result = self.lint("每份12元，用40元就够了。我很认可这句话。", "--compare-source", str(source))
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertIn("请核对这些量", result.stdout)
            self.assertIn("[对读] 我很认可这句话。", result.stdout)
            self.assertIn("5%", result.stdout)
            self.assertNotIn("300", result.stdout)

    def test_source_readback_notices_new_habits_and_editor_asides(self):
        with tempfile.TemporaryDirectory() as td:
            source = Path(td) / "source.txt"
            source.write_text("每月录四期。", encoding="utf-8")
            r = self.lint("每月录四期。我这种每周跑几趟的人倒不怕。材料没提供。", "--compare-source", str(source))
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertIn("[对读] 我这种每周跑几趟的人倒不怕。", r.stdout)
            self.assertIn("[对读] 材料没提供。", r.stdout)
            self.assertNotIn("[对读] 每月录四期。", r.stdout)

    def test_source_readback_flags_new_claims_without_blocking(self):
        with tempfile.TemporaryDirectory() as td:
            source = Path(td) / "source.md"
            source.write_text("我试过。原价 30 元，现在 20 元。", encoding="utf-8")
            r = self.lint("我试过。原价30元。省了10元。明天保证到账。\n> 没公布 999 元。", "--compare-source", str(source))
            self.assertEqual(r.returncode, 0, r.stdout)
            audit = [line for line in r.stdout.splitlines() if line.startswith("[对读]")]
            self.assertTrue(any("10元" in line for line in audit))
            self.assertTrue(any("保证到账" in line for line in audit))
            self.assertFalse(any(t in line for line in audit for t in ("我试过", "30元", "999")))

    def test_source_readback_opposite_actions(self):
        with tempfile.TemporaryDirectory() as td:
            source = Path(td) / "source.txt"
            source.write_text("取消同步会关闭此功能。想恢复，可以重新打开。", encoding="utf-8")
            r = self.lint("若想继续同步，去设置里关掉就行。\n> 想继续用，就关闭它。", "--compare-source", str(source))
            self.assertEqual(r.returncode, 0, r.stderr)
            audit = [line for line in r.stdout.splitlines() if line.startswith("[对读]")]
            self.assertEqual(len(audit), 1)
            self.assertIn("操作方向", audit[0])
            self.assertIn("去设置里关掉", audit[0])
            self.assertNotIn("关闭它", audit[0])
            r = self.lint("想恢复，可以重新打开。", "--compare-source", str(source))
            self.assertNotIn("[对读]", r.stdout)

    def test_count_units_stay_with_the_number(self):
        with tempfile.TemporaryDirectory() as td:
            source = Path(td) / "facts.txt"
            source.write_text("共 2 套、3 件，另有 11 场展览。", encoding="utf-8")
            r = self.lint("## 两件文物回来了\n\n两套合计三件。\n> 两件文物。\n\n十一次。", "--compare-source", str(source))
            self.assertEqual(r.returncode, 0, r.stderr)
            hints = [line for line in r.stdout.splitlines() if line.startswith("[对读]")]
            self.assertEqual(len(hints), 1, hints)
            self.assertIn("两件文物回来了", hints[0])
            self.assertIn("3件", hints[0])
            self.assertIn("两件", hints[0])

    def test_enumerating_parts_does_not_change_the_total(self):
        with tempfile.TemporaryDirectory() as td:
            source = Path(td) / "facts.txt"
            source.write_text("共2套3件。", encoding="utf-8")
            r = self.lint("两套文物，一套是甲，另一套是乙。", "--compare-source", str(source))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertNotIn("连同单位", r.stdout)

    def test_reused_number_can_have_a_different_condition(self):
        with tempfile.TemporaryDirectory() as td:
            source = Path(td) / "facts.txt"
            source.write_text("行程结束之日起180日内申请。专业版额度变为原来的三倍。", encoding="utf-8")
            result = self.lint("# 购票后180天内申请\n\n换到专业版就能用到现在的三倍。"
                               "\n> 一定要在买票后180日内完成。", "--compare-source", str(source))
            self.assertEqual(result.returncode, 0)
            self.assertIn("从哪天算", result.stdout)
            self.assertIn("谁和谁比", result.stdout)
            self.assertNotIn("买票后180日", result.stdout)

    def test_no_invented_payment_or_quota_guarantee(self):
        with tempfile.TemporaryDirectory() as td:
            source = Path(td) / "facts.txt"
            source.write_text("仅会员可以用。价格尚未公布。", encoding="utf-8")
            result = self.lint("你还得另外按月开通。这个月的用量肯定够。"
                               "只要是会员就不用多掏钱。", "--compare-source", str(source))
            self.assertEqual(result.returncode, 0)
            self.assertIn("另外按月开通", result.stdout)
            self.assertIn("不用多掏钱", result.stdout)
            self.assertIn("肯定够", result.stdout)

    def test_excerpt_is_not_the_full_report(self):
        with tempfile.TemporaryDirectory() as td:
            source = Path(td) / "facts.txt"
            source.write_text("题面未给录像。赛事共六枚奖牌。", encoding="utf-8")
            r = self.lint("这条电讯没细说。报道里没有说票价。可惜这站没有录像可看。\n"
                          "赛事共六枚奖牌。\n> 报道没提主办方。", "--compare-source", str(source))
            hints = [line for line in r.stdout.splitlines() if line.startswith("[对读]")]
            self.assertEqual(len(hints), 3, hints)
            self.assertTrue(all("原文" in line for line in hints))
            self.assertNotIn("主办方", str(hints))
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_check_claims_about_prior_writing_only_when_unsourced(self):
        with tempfile.TemporaryDirectory() as td:
            source = Path(td) / "notes.txt"
            source.write_text("上一篇我写过秋天。", encoding="utf-8")
            r = self.lint("上回我说，春天来了。我不替他编。上一篇我写过秋天。\n> 上次我说过冬天。",
                          "--compare-source", str(source))
            hints = [line for line in r.stdout.splitlines() if line.startswith("[对读]")]
            self.assertEqual(len(hints), 2, hints)
            self.assertIn("春天", str(hints))
            self.assertIn("不替他编", str(hints))
            self.assertNotIn("秋天", str(hints))
            self.assertNotIn("冬天", str(hints))
            self.assertEqual(r.returncode, 0)

    def test_source_readback_can_find_omitted_values(self):
        with tempfile.TemporaryDirectory() as td:
            source = Path(td) / "source.txt"
            source.write_text("原价 50 元，现价 38 元，另有 15.5% 服务费。\nhttps://example.org/987", encoding="utf-8")
            r = self.lint("50元降到38元。", "--compare-source", str(source))
            self.assertIn("[核数] 素材中的 15.5%", r.stdout)
            self.assertNotIn("987", r.stdout)
            self.assertEqual(r.returncode, 0)

    def test_source_readback_needs_readable_material(self):
        with tempfile.TemporaryDirectory() as td:
            source = Path(td) / "source.md"
            for data in (None, b"  ", b"\xff"):
                if data is not None:
                    source.write_bytes(data)
                r = self.lint("平常的一天。", "--compare-source", str(source))
                self.assertEqual(r.returncode, 2)
                self.assertIn("对读材料", r.stderr)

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

    def test_explainer_headings_and_advice_are_read_together(self):
        body = ("## **新花样：这次真不一样**\n\n"
                "### 优惠和那个“九折”\n\n还有一笔账值得算一算：两份一起买便宜。\n\n"
                "## 订之前，几个容易踩的坑\n\n"
                "如果平时不用，折扣对你只是一个数字。\n\n一句话收尾：懂的人都懂。")
        result = self.lint(body, "--genre", "product-tool")
        self.assertEqual(result.returncode, 0, result.stdout)
        for hint in ("新花样", "优惠和那个", "几个容易踩", "小标题", "过渡", "建议", "收尾"):
            self.assertIn(hint, result.stdout)

    def test_wechat_hints_without_genre_leave_stories_alone(self):
        body = "## 重头戏：见面了\n\n还有一点值得记下：那天没下雨。"
        for genre in ("", "relationship-life", "story-profile"):
            result = self.lint(body, "--platform", "公众号", "--genre", genre)
            self.assertEqual(result.returncode, 0, result.stdout)
            for hint in ("小标题", "过渡"):
                self.assertEqual(hint in result.stdout, not genre, result.stdout)

    def test_flow_pass_reads_across_headings_and_keeps_emotional_repeats(self):
        text = ("我知道，真的，我知道。\n\n## 回程\n\n你都快到家了。你又折回来了。\n"
                "\n下次别接我了。\n\n## 参考资料\n出处不摘。")
        self.assertNotIn("[连读]", self.lint(text).stdout)
        result = self.lint(text, "--flow-pass")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("我知道，真的，我知道。 → 你都快到家了。", result.stdout)
        self.assertIn("你又折回来了。 → 下次别接我了。", result.stdout)
        for snippet in ["回程", "出处不摘", "[警告]"]:
            self.assertNotIn(snippet, result.stdout)

    def test_flow_pass_keeps_quotes_and_skips_non_prose(self):
        text = ('阿姨说：“都拿走吧！”\n\n只剩两本。\n\n> 引文\n\n'
                '~~~\n示例\n~~~\n\n还有[一本](https://example.org)。')
        result = self.lint(text, "--flow-pass")
        self.assertIn("阿姨说：“都拿走吧！” → 只剩两本。", result.stdout)
        for snippet in ["引文", "示例", "https://", "只剩两本。 → 还有"]:
            self.assertNotIn(snippet, result.stdout)

    def test_flow_pass_handles_one_paragraph_and_wrapped_prose(self):
        for text in ["", "只有一句。", "没有写完的\n半句话。", "甲。\n乙。"]:
            self.assertNotIn(" → ", self.lint(text, "--flow-pass").stdout)

    def test_reading_pass_is_opt_in_and_separate_from_warnings(self):
        body = ("## 费用\n\n昨天还有货。现价是去年的三分之一。今天免邮。\n"
                "如果买两份，配送费也只收一次。\n> 买三份打 5 折。\n"
                "```\n价格 333\n```\n## 参考资料\n[2022](https://example.org/a)")
        self.assertNotIn("摘读", self.lint(body).stdout)
        result = self.lint(body, "--reading-pass", "--platform", "公众号")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("摘读", result.stdout)
        self.assertIn("## 费用", result.stdout)
        self.assertIn("现价是去年的三分之一。", result.stdout)
        self.assertIn("如果买两份", result.stdout)
        for part in ("昨天还有货", "今天免邮", "买三份", "333", "2022", "[警告]"):
            self.assertNotIn(part, result.stdout)

    def test_plain_prose_keeps_real_contrasts_and_connectors(self):
        text = ("## 套餐价格\n\n值得注意的是，免费版可以导出。\n"
                "费用看似没变，其实多了运费。\n"
                "## 这三个细节需要注意\n"
                + "".join("因为地址变了，所以要改第%d号订单。\n" % i for i in range(45)))
        output = self.lint(text, "--genre", "product-tool").stdout
        for hint in ("翻案", "值得注意的是", "连词密度", "小标题", "过渡", "建议"):
            self.assertNotIn(hint, output)

    def test_style_checks_ignore_code_quotes_and_bibliography(self):
        text = ('> ## 新花样：段子\n\n```md\n## 新东西：演示\n```\n'
                '## 价格与用量\n\n“还有一点值得记下：把窗户关上。”\n'
                '他写道："一句话收尾：别调价。"\n\n'
                '## 参考资料\n### 新东西：示例\n[说明](https://example.org/a)')
        result = self.lint(text, "--genre", "product-tool")
        self.assertNotIn("[警告]", result.stdout)

    def test_headings_after_references_and_repeated_signposts(self):
        text = ('## 参考资料\n[出处](https://example.org/a)\n## 新变化：降价\n'
                '值得注意的是，价格没变。\n值得注意的是，邮费变了。')
        result = self.lint(text, "--genre", "product-tool")
        self.assertIn("路标", result.stdout)
        self.assertNotIn("小标题", result.stdout)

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
