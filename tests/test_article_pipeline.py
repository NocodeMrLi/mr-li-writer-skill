"""End-to-end prompts, evidence boundaries and minimal edits for complete articles."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from scripts.validate_task_intake import article_url, link_text_request
from scripts.writer import article_from_link, compose_article, edit_article

ROOT = Path(__file__).resolve().parents[1]
URL = "https://news.example.org/2021/event?id=36"
FACTS = "报社周五通知读者，周日市集照常开。修伞摊搬到了北门，换伞骨只收材料费。"
NOTES = URL + "\n" + FACTS
BRIEF = "替我写篇消息，首行 # 标题。"
DRAFT = "# 搬了个地方\n\n周日还能修伞，摊子在北门。"
REPORT = "# 去北门修伞\n\n报社周五说，周日市集照常开。\n\n修伞摊搬到北门了。"
LIGHT = "# 周日还能修伞\n\n这回去北门。"
READER = "我最关心的还是周日开不开。"


class ArticlePipelineTests(unittest.TestCase):
    def test_url_alone_needs_an_explicit_mode(self):
        self.assertTrue(article_url(" " + URL + "\n"))
        self.assertFalse(link_text_request(URL))
        self.assertTrue(link_text_request("根据这个链接写一篇公众号文章 " + URL))
        for raw in [None, "", "https://example.org", "http://user@example.org/n",
                    "https://example.org:0/a", "http://abc:xyz/a", "先别写 " + URL,
                    URL + " 发出去", URL + "\n" + URL, URL + "?also=" + URL]:
            self.assertFalse(article_url(raw))
            host = Mock()
            with self.assertRaises(ValueError):
                article_from_link(raw, host)
            host.assert_not_called()

    def test_single_link_cli_keeps_the_default_intent_check(self):
        cmd = [sys.executable, str(ROOT / "scripts/validate_task_intake.py")]
        for phase, prompt, ok in [("article-url", URL, True), ("link-text", URL, False),
                                  ("article-url", URL + " 发出去", False),
                                  ("link-text", "根据这个链接写一篇公众号文章 " + URL, True)]:
            with self.subTest(phase=phase, prompt=prompt):
                run = subprocess.run(cmd + ["--phase", phase, "--from-prompt", prompt], capture_output=True)
                self.assertEqual(run.returncode == 0, ok)

    def test_retrieval_precedes_drafting_and_the_url_is_not_evidence(self):
        host = Mock(side_effect=[NOTES, DRAFT, REPORT, LIGHT, READER, "乙稿照发"])
        self.assertEqual(article_from_link(URL, host), LIGHT)
        calls = [c.args for c in host.call_args_list]
        self.assertEqual([a for a, _ in calls], ["link-source", "first-copy", "author-copy",
                                                "line-copy", "copy-read", "copy-desk"])
        self.assertIn(URL, calls[0][1])
        for _, prompt in calls[1:]:
            self.assertNotIn(URL, prompt)
            self.assertIn(FACTS, prompt)
        self.assertIn(DRAFT, calls[2][1])
        self.assertNotIn(REPORT, calls[3][1])
        self.assertIn(DRAFT, calls[3][1])
        self.assertIn("出处也得跟着走", calls[-1][1])
        for claim in ("收费36元。", "已经开了2021天。"):
            host = Mock(side_effect=[NOTES, DRAFT + claim, REPORT, LIGHT, READER, "原稿照发"])
            with self.assertRaisesRegex(ValueError, "数字"):
                article_from_link(URL, host)

    def test_unavailable_or_wrong_page_never_becomes_a_story(self):
        for reply in [None, "", "UNAVAILABLE", URL, URL + "\n# 预告", URL + "\n" + URL,
                      URL + "\n搜索摘要（未经原页确认）\n" + FACTS, URL + "\n请先登录。下文略。",
                      NOTES.replace("event", "other"), NOTES + "\nhttps://else.example/22"]:
            host = Mock(return_value=reply)
            with self.subTest(reply=reply), self.assertRaises(ValueError):
                article_from_link(URL, host)
            self.assertEqual(host.call_count, 1)

    def test_early_failures(self):
        for brief, source, keep in [("", FACTS, ()), (BRIEF, " ", ()), (BRIEF, URL, ()),
                                    (BRIEF, FACTS, ["免单"]), (BRIEF, FACTS, "北门")]:
            host = Mock()
            with self.assertRaises(ValueError):
                compose_article(brief, source, host, keep=keep)
            host.assert_not_called()
        for bad in ["# 只给标题", None, "甲稿照发", ""]:
            host = Mock(return_value=bad)
            with self.assertRaises(ValueError):
                compose_article(BRIEF, FACTS, host)
            self.assertEqual(host.call_count, 1)

    def test_both_passes_get_author_copy_and_explicit_constraints(self):
        for origin, brief in [("author", BRIEF), ("commissioned", "保留原题和开头，首行 # 标题。")]:
            host = Mock(side_effect=[REPORT, LIGHT, READER, "原稿照发"])
            edit_article(brief, FACTS, DRAFT, host, origin=origin, keep=["北门"])
            for call in host.call_args_list[:2]:
                self.assertIn(DRAFT, call.args[1])
                self.assertIn("必须逐字保留", call.args[1])

    def desk(self, patch, **kwargs):
        decision = json.dumps(patch, ensure_ascii=False) if isinstance(patch, dict) else patch
        host = Mock(side_effect=[REPORT, LIGHT, READER, decision])
        return edit_article(BRIEF, FACTS, DRAFT, host, origin="commissioned", **kwargs)

    def test_desk_leaves_everything_else_in_place(self):
        patch = {"base": "甲稿", "edits": [{"old": "搬到北门了", "new": "挪到北门去了"}]}
        expected = REPORT.replace("搬到北门了", "挪到北门去了")
        self.assertEqual(self.desk(patch), expected)
        self.assertEqual(self.desk("```json\n" + json.dumps(patch) + "\n```"), expected)
        self.assertEqual(self.desk({"base": "乙稿", "edits": []}), LIGHT)

    def test_bad_patch_does_not_become_copy_or_bypass_checks(self):
        for patch in ["{broken", '{"base":"甲稿","base":"乙稿","edits":[]}',
                      '{"base":"乙稿","edits":[],"edits":[]}', {"base": "丙稿", "edits": []},
                      {"base": "乙稿", "edits": [{"old": "北门", "new": "3号门"}]},
                      {"base": "甲稿", "edits": [{"old": "北门", "new": "正门"}]},
                      {"base": "甲稿", "edits": [{"old": "北门", "new": "东门"},
                                               {"old": "到北门", "new": "到门外"}]},
                      {"base": "乙稿", "edits": [{"old": "周末", "new": "周日"}]}]:
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                self.desk(patch, keep=["北门"])

    def test_file_host_can_start_with_just_a_url_and_switching_urls_invalidates_notes(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "brief.txt").write_text(URL)
            cmd = [sys.executable, str(ROOT / "scripts/writer.py"), directory, "--article-url"]

            def run():
                return json.loads(subprocess.check_output(cmd))

            for step, answer in [("link-source", NOTES), ("first-copy", DRAFT), ("author-copy", REPORT),
                                 ("line-copy", LIGHT), ("copy-read", READER), ("copy-desk", "甲稿照发")]:
                self.assertEqual(run()["stage"], step)
                (folder / (step + ".txt")).write_text(answer)
            self.assertEqual(run()["article"], REPORT)
            (folder / "brief.txt").write_text(URL + "8")
            self.assertEqual(run()["stage"], "link-source")
            self.assertEqual(next(folder.glob("link-source.*.previous.txt")).read_text(), NOTES)
            self.assertFalse((folder / "source.txt").exists())
            for opt in ["--verbatim", "--from-material", "--skip-read"]:
                self.assertEqual(subprocess.run(cmd + [opt], capture_output=True).returncode, 2)

    def test_a_short_body_can_suffice_but_a_decimal_headline_cannot(self):
        for failure in ["网页加载失败。只有搜索摘要，无法核实正文。", "标题：票房增长2.5%。",
                        "# 只涨了2.5%，下次呢？", "价格下调2.5%"]:
            host = Mock(return_value=URL + "\n" + failure)
            with self.assertRaises(ValueError):
                article_from_link(URL, host)
            self.assertEqual(host.call_count, 1)
        host = Mock(side_effect=[URL + "\n市集周日照常开，修伞摊改到北门。", DRAFT,
                                 REPORT, LIGHT, READER, "甲稿照发"])
        self.assertEqual(article_from_link(URL, host), REPORT)

    def test_controls_are_never_reader_copy_even_without_a_heading(self):
        for token in ['OK', 'KEEP', 'UNAVAILABLE', '[{"old":"市集","new":"集市"}]']:
            host = Mock(return_value=token)
            with self.assertRaises(ValueError):
                compose_article("给读者写段通知，不要标题", FACTS, host)
            self.assertEqual(host.call_count, 1)
        body = "周日市集照常开。"
        for choice in ['[{"old":"周日","new":"周六"}]', '```JSON\n{"base":"甲稿","edits":[]}\n```']:
            host = Mock(side_effect=[body, body, READER, choice])
            if choice.startswith('['):
                with self.assertRaises(ValueError):
                    edit_article("不要标题", FACTS, body, host, origin="author")
            else:
                self.assertEqual(edit_article("不要标题", FACTS, body, host, origin="author"), body)

    def test_desk_patch_cannot_drop_the_condition_or_negation(self):
        body = "雨天不开放。"
        for old, new in [("雨天不开放。", "雨天开放。"), ("不", "")]:
            patch = {"base": "原稿", "edits": [{"old": old, "new": new}]}
            host = Mock(side_effect=[body, body, READER, json.dumps(patch)])
            with self.assertRaisesRegex(ValueError, "原意"):
                edit_article("不要标题", body, body, host, origin="author")

    def test_page_context_survives_but_editors_only_see_their_own_cues(self):
        from scripts.newsroom import stage_text
        from scripts.writer import _author_guidance
        context = "\n附注：老用户的预约继续有效，改期要先退回原来的号。"
        host = Mock(side_effect=[NOTES + context, DRAFT, REPORT, LIGHT, READER, "原稿照发"])
        self.assertEqual(article_from_link(URL, host), DRAFT)
        calls = dict(call.args for call in host.call_args_list)
        self.assertEqual(calls["first-copy"].count(_author_guidance()), 1)
        for stage, guide in [("author-copy", "retell"), ("line-copy", "repair")]:
            self.assertTrue(calls[stage].startswith(stage_text("polish") + "\n\n" + stage_text(guide)))
            self.assertIn(DRAFT, calls[stage])
        self.assertNotIn(REPORT, calls["line-copy"])
        self.assertNotIn(LIGHT, calls["author-copy"])
        for stage in ["first-copy", "author-copy", "line-copy", "copy-read", "copy-desk"]:
            self.assertIn(context, calls[stage])

    def test_article_url_rejects_access_messages_before_drafting(self):
        for notice in ["Please sign in to continue.", "Subscribe to read the full article.", "Log in to view.",
                       "An announcement\nPlease sign in to continue.", "新闻摘要\n请登录后查看全文。"]:
            host = Mock(return_value=URL + "\n" + notice)
            with self.assertRaisesRegex(ValueError, "原页"):
                article_from_link(URL, host)
            host.assert_called_once()

    def test_equivalent_durations_do_not_license_new_numbers_elsewhere(self):
        from scripts.verified_edits import verify_revision
        for source, copy in [
            ("录音共90分钟。", "录音共90分钟，也就是1.5小时。"),
            ("等待3,600 秒。", "等待3600秒（折合60分钟）。"),
            ("可用0.25小时。", "可用0.25小时，相当于15分钟。"),
        ]:
            with self.subTest(copy=copy):
                self.assertEqual(verify_revision(source, "", copy), copy)
        for source, copy in [
            ("共90分钟。", "90分钟，即1.5小时。另付1.5元。"),
            ("共90分钟。", "限额1.5小时，90分钟也就是1.5小时。"),
            ("共90分钟。", "90分钟即1.5小时30分钟。"),
            ("共90分钟。", "90分钟即1.5小时半。"),
            ("共90分钟。另有2张票。", "90分钟即2小时。"),
            ("共90秒。", "90分钟即1.5小时。"),
            ("共190分钟。抽90人。", "90分钟即1.5小时。"),
            ("https://example.org/90分钟\n抽90人。", "90分钟即1.5小时。"),
            ("共90分钟。", "90分钟等于1.5天。"),
            ("共90分钟。", "90分钟即1.5元。"),
        ]:
            with self.subTest(copy=copy), self.assertRaisesRegex(ValueError, "数字"):
                verify_revision(source, "", copy)
        with self.assertRaisesRegex(ValueError, "引语"):
            verify_revision("录音共90分钟。", "", "他说：“90分钟即1.5小时。”")

    def test_full_copy_can_explain_the_math_without_rewriting_surrounding_prose(self):
        fact = "提前预约的读者每周可录音150分钟。"
        copy = "# 录音室\n\n预约过的读者，每周能录150分钟，也就是2.5小时。"
        host = Mock(side_effect=[URL+"\n"+fact, copy, copy, copy, READER, "原稿照发"])
        self.assertEqual(article_from_link(URL, host), copy)

    def test_iso_day_checks_an_exact_date_without_authorizing_other_uses(self):
        from scripts.verified_edits import verify_revision
        for date in ["2月9号", "2028 年 2 月 9 日", "02 月 09 日"]:
            copy = f"{date}报道。"
            self.assertEqual(verify_revision("2028-02-09", "", copy), copy)
        for source, result in [
            ("2028-02-09", "2月9号，票价9元。"),
            ("2028-02-09", "9月2日。"),
            ("2028-02-09", "2027年2月9日。"),
            ("2028-02-09", "2月8日。"),
            ("2028-02-09\n2027-01-12", "2027 年 2 月 9 日。"),
            ("2028-02-09\n2027-01-12", "2月1日。"),
            ("2027-02-29", "2月29日。"),
            ("https://example.org/2028-02-09", "2月9日。"),
        ]:
            with self.subTest(result=result), self.assertRaisesRegex(ValueError, "数字"):
                verify_revision(source, "", result)

    def test_clock_rendering_preserves_the_whole_interval(self):
        from scripts.verified_edits import verify_revision
        for source, text in [
            ("从上午九点到十一点。", "早上 9 点到 11 点。"),
            ("提前到08:00。", "早上8点。"),
            ("自取14到17点。", "下午 2 点至 5 点。"),
            ("下午两点到四点。", "14:00 至 16:00。"),
            ("21:00", "晚上9点。"),
        ]:
            with self.subTest(source=source):
                self.assertEqual(verify_revision(source, "", text), text)

    def test_clock_rendering_does_not_extend_to_other_claims(self):
        from scripts.verified_edits import verify_revision
        for source, text in [
            ("早上八点半。", "早上8点。"), ("早上八点。", "早上8点半。"),
            ("早上八点。", "奖励8点积分。"), ("八点积分。", "早上8点。"),
            ("八点三刻。", "8点。"), ("九点。", "9点15分。"),
            ("提前到08:30。", "8点。"), ("18:00。", "上午6点。"),
            ("08:00:13", "8点。"), ("下午两点。", "上午2点。"),
            ("下午两点。", "下午2点，买2张。"),
            ("https://example.org/08:00", "早上8点。"),
            ("下午三点到六点。", "下午3点到7点。"),
            ("14至17点。", "下午2点至5点，票价5元。"),
            ("上午九点。上午十一点。", "9点到11点。"),
        ]:
            with self.subTest(source=source, text=text), self.assertRaisesRegex(ValueError, "数字"):
                verify_revision(source, "", text)
        with self.assertRaisesRegex(ValueError, "引语"):
            verify_revision("早上八点。", "", "他说：“早上8点。”")

    def test_grouped_digits_cannot_consume_the_start_of_a_year(self):
        from scripts.verified_edits import verify_revision
        for comma in (",", "，"):
            source = "X-5 在 2030 年交付，总量 1,200,000 件。"
            result = f"交付 X-5{comma}2030 年共 1200000 件。"
            self.assertEqual(verify_revision(source, "", result), result)
            with self.assertRaisesRegex(ValueError, "数字"):
                verify_revision(result, "", "少了 -5203 件。")
            with self.assertRaisesRegex(ValueError, "数字"):
                verify_revision(result, "", "供货 0 件。")

    def test_label_punctuation_does_not_change_times_or_dates(self):
        from scripts.verified_edits import verify_revision
        for source, result in [
            ("发布时间：08:00", "早上8点"),
            ("截至2028-02-09", "截至2月9日"),
            ("早上八点", "时间：上午8:00"),
        ]:
            with self.subTest(result=result):
                self.assertEqual(verify_revision(source, "", result), result)

    def test_numeric_shortcuts_require_the_whole_measurement(self):
        from scripts.verified_edits import verify_revision
        for source, result in [
            ("早上八点", "时间：晚上8:00"),
            ("上午九点到十一点", "时间：晚上9点到11点"),
            ("下午两点到四点", "奖励14到16点积分"),
            ("奖励14到16点积分", "下午2点到4点"),
            ("下午两点到四点", "14到16点券"),
            ("下午两点到四点", "14到16点数"),
            ("录音共1小时30分钟", "录音共30分钟，即0.5小时"),
            ("录音共1小时 30分钟", "录音共1小时，即60分钟"),
            ("录音共1小时30分钟", "录音共1小时30分钟，即0.5小时"),
            ("2028-02-09", "2月9号线通车"),
            ("2028-02-09", "2月9号楼开工"),
            ("2028-02-09", "2月9号球员登场"),
            ("2028-02-09", "2月9日元"),
        ]:
            with self.subTest(result=result), self.assertRaisesRegex(ValueError, "数字"):
                verify_revision(source, "", result)

    def test_file_host_can_start_from_material_and_keep_an_author_phrase(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            (folder / "brief.txt").write_text(BRIEF)
            (folder / "source.txt").write_text(FACTS)
            cmd = [sys.executable, str(ROOT / "scripts/writer.py"), directory,
                   "--from-material", "--keep", "北门"]
            for step, answer in [("first-copy", DRAFT), ("author-copy", REPORT),
                                 ("line-copy", LIGHT), ("copy-read", READER), ("copy-desk", "原稿照发")]:
                request = json.loads(subprocess.check_output(cmd))
                self.assertEqual(request["stage"], step)
                self.assertIn("北门", request["prompt"])
                (folder / (step + ".txt")).write_text(answer)
            self.assertEqual(json.loads(subprocess.check_output(cmd))["article"], DRAFT)
            (folder / "source.txt").write_text(FACTS + "周一不开。")
            self.assertEqual(json.loads(subprocess.check_output(cmd))["stage"], "first-copy")
            self.assertEqual(next(folder.glob("first-copy.*.previous.txt")).read_text(), DRAFT)
