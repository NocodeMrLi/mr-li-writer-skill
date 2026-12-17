"""Editing a complete manuscript uses both the supplied and the working copy."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from scripts.writer import edit_article

ROOT = Path(__file__).resolve().parents[1]


class EditArticleTests(unittest.TestCase):
    brief = "替我改一篇给街坊看的稿，首行 # 标题。"
    source = "我爸在柜台前等了半天。工作人员周四才来。"
    original = "# 窗口\n\n等啊，等啊。我爸在柜台前等了半天。"
    edited = "# 周四再来\n\n我爸在柜台前等了半天。工作人员周四才来。"

    alternate = "# 那天我爸又等了半天\n\n工作人员周四才来。"

    def run_edit(self, *replies, origin="author", alternate=None, reaction="等啊，等啊，能听出他等急了。", **kwargs):
        self.host = Mock(side_effect=[*replies[:1], alternate or self.alternate, reaction, *replies[1:]])
        return edit_article(self.brief, self.source, self.original, self.host, origin=origin, **kwargs)

    def test_second_editor_gets_both_versions_and_can_restore_the_voice(self):
        result = self.original + "工作人员周四才来。"
        self.assertEqual(self.run_edit(self.edited, result), result)
        first, other, reader, second = [c.args for c in self.host.call_args_list]
        self.assertEqual([first[0], other[0], reader[0], second[0]],
                         ["author-copy", "line-copy", "copy-read", "copy-desk"])
        self.assertNotIn(self.edited, other[1])
        self.assertNotIn(self.alternate, first[1])
        self.assertIn(self.alternate, reader[1])
        self.assertIn(self.alternate, second[1])
        for fragment in [self.brief, self.source, self.original, self.edited]:
            self.assertIn(fragment, reader[1])
        self.assertNotIn("定稿选择", reader[1])
        self.assertIn("能听出他等急了", second[1])
        self.assertNotIn("能听出他等急了", result)
        self.assertIn("放到一旁", first[1])
        self.assertIn("亲笔", first[1])
        self.assertNotIn("定稿选择", first[1])
        for fragment in [self.brief, self.source, self.original, self.edited, "定稿选择"]:
            self.assertIn(fragment, second[1])
        self.assertNotIn("作者批注", result)

    def test_no_change_is_a_first_class_result(self):
        for token, expected in [("原稿照发", self.original), ("甲稿照发", self.edited), ("乙稿照发", self.alternate)]:
            self.assertEqual(self.run_edit(self.edited, token), expected)
        self.assertEqual(self.run_edit(self.original, "原稿照发"), self.original)
        self.assertEqual(self.host.call_count, 4)

    def test_reader_response_is_required_but_cannot_supply_evidence(self):
        for reply in (None, "   "):
            with self.assertRaisesRegex(ValueError, "试读"):
                self.run_edit(self.edited, "甲稿照发", reaction=reply)
            self.assertEqual(self.host.call_count, 3)
        with self.assertRaisesRegex(ValueError, "数字"):
            self.run_edit(self.edited, self.edited + "他等了52分钟。", reaction="他等了52分钟。")

    def test_commissioned_draft_and_new_copy_cannot_confirm_their_own_numbers(self):
        self.original += "等了39分钟。"
        for reply in ["原稿照发", "甲稿照发"]:
            with self.assertRaisesRegex(ValueError, "数字"):
                self.run_edit(self.edited + "他等了39分钟。", reply, origin="commissioned")
        self.assertEqual(self.run_edit(self.edited, "原稿照发"), self.original)
        self.assertEqual(self.run_edit(self.edited, "甲稿照发", origin="commissioned"), self.edited)
        for call in self.host.call_args_list:
            self.assertIn("代写", call.args[1])

    def test_neither_editor_can_create_evidence_for_the_other(self):
        claim = self.edited + "一直坐到第95分钟。"
        for choice in ("甲稿照发", "乙稿照发", claim):
            with self.assertRaisesRegex(ValueError, "数字"):
                self.run_edit(claim, choice, alternate=claim)

    def test_never_approves_unattested_dialogue_or_new_figures(self):
        for line in ["他喊道：“上次不是这么说的。”", "他花了3700元。"]:
            with self.assertRaises(ValueError):
                self.run_edit(self.edited + line, "甲稿照发")

    def test_keep_and_title_checked_even_if_editor_selects_a_version(self):
        with self.assertRaisesRegex(ValueError, "原话"):
            self.run_edit(self.edited, "甲稿照发", keep=["等啊，等啊。"])
        self.brief = "标题用《来早了》，正文帮我顺一下。"
        with self.assertRaisesRegex(ValueError, "标题"):
            self.run_edit(self.edited, "原稿照发")

    def test_no_editor_reply_or_missing_body_becomes_reader_copy(self):
        for bad in ("", None, "# 空标题", "OK", "原稿照发\n修改说明"):
            with self.assertRaises(ValueError):
                self.run_edit(self.edited, bad)
        for bad in (None, "# 空标题", "OK"):
            with self.assertRaises(ValueError):
                self.run_edit(bad, "甲稿照发")

    def test_interior_and_trailing_control_lines_are_not_part_of_the_copy(self):
        for note in ["编辑说明（不入文）：这句话只给作者看。", "作者批注：别写进报道。",
                     "核对备注（不入文）：不要对外。", "数字（不入文）：再查。",
                     "甲稿照发", "【稿中】别忘了给这句加上出处。", "**校对意见**：查一下。"]:
            whole = self.edited + "\n\n" + note
            with self.subTest(note=note):
                with self.assertRaises(ValueError):
                    self.run_edit(whole, "甲稿照发")
                with self.assertRaises(ValueError):
                    self.run_edit(self.edited, whole)
        normal = self.edited + "我在纸上写下了“甲稿照发”四个字。"
        self.assertEqual(self.run_edit(normal, "甲稿照发"), normal)
        private = self.edited + "\n---\n核稿备注（不入文）：这段不用转给读者。"
        self.assertEqual(self.run_edit(private, "甲稿照发"), self.edited)

    def test_invalid_or_ambiguous_commission_stops_before_generating(self):
        for field in ["source", "brief", "original"]:
            setattr(self, field, " ")
            with self.assertRaises(ValueError):
                self.run_edit()
            self.host.assert_not_called()
            delattr(self, field)
        with self.assertRaises(ValueError):
            self.run_edit(origin="unspecified")
        self.host.assert_not_called()

    def test_explicit_body_only_overrides_inherited_heading(self):
        self.brief = "改成给熟人的短信，不要标题。"
        body = "我爸在柜台前等了半天。"
        self.assertEqual(self.run_edit(body, "甲稿照发", alternate=body), body)
        with self.assertRaises(ValueError):
            self.run_edit(body, "原稿照发", alternate=body)
        self.brief = "不要标题党。"
        with self.assertRaises(ValueError):
            self.run_edit(body, "甲稿照发", alternate=body)

    def test_news_review_tracks_the_source_across_reordering(self):
        self.brief = "给订阅读者写一篇新闻短评。"
        self.run_edit(self.edited, "甲稿照发", origin="commissioned")
        for stage, prompt in (c.args for c in self.host.call_args_list):
            self.assertEqual("出处也得跟着走" in prompt, stage in {"copy-read", "copy-desk"})
        self.run_edit(self.edited, "甲稿照发", origin="author")
        self.assertTrue(all("出处也得跟着走" not in c.args[1] for c in self.host.call_args_list))

    def test_overlong_desk_choice_gets_one_bounded_length_pass(self):
        self.brief += "正文最多12字。"
        fits = "# 周四再来\n\n工作人员周四才来。"
        self.assertEqual(self.run_edit(self.edited, "甲稿照发", fits, keep=["周四才来"]), fits)
        stage, prompt = self.host.call_args.args
        self.assertEqual(stage, "copy-fit")
        from scripts.newsroom import stage_text
        self.assertEqual(prompt.count(stage_text("fit")), 1)
        for call in self.host.call_args_list[:-1]:
            self.assertNotIn(stage_text("fit"), call.args[1])
        self.assertIn("最多允许12字", prompt)
        self.assertIn(self.edited, prompt)
        for bad in [self.edited, fits.replace("周四再来", "下周再来"), fits + "57元。", "甲稿照发"]:
            with self.assertRaises(ValueError):
                self.run_edit(self.edited, "甲稿照发", bad)
            self.assertEqual(self.host.call_count, 5)
        with self.assertRaisesRegex(ValueError, "原话"):
            self.run_edit(self.edited, "甲稿照发", fits, keep=["我爸在柜台前等了半天。"])

    def test_a_lower_bound_does_not_trigger_compression(self):
        self.brief += "正文至少150字。"
        self.assertEqual(self.run_edit(self.edited, "甲稿照发"), self.edited)
        self.assertEqual(self.host.call_count, 4)

    def test_folder_mode_binds_each_response_to_its_inputs(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            for name, text in [("brief", self.brief), ("source", self.source), ("manuscript", self.original)]:
                (folder / (name + ".txt")).write_text(text, encoding="utf-8")
            def step(*args, success=True):
                result = subprocess.run([sys.executable, str(ROOT / "scripts/writer.py"), temp,
                                         "--edit-draft", "author", *args], capture_output=True, text=True)
                if success:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    return json.loads(result.stdout)
                self.assertNotEqual(result.returncode, 0)
            step("--verbatim", success=False)
            self.assertFalse((folder / ".author-copy.sha256").exists())
            for stage, reply in [("author-copy", self.edited), ("line-copy", self.alternate),
                                 ("copy-read", "保留。"), ("copy-desk", "甲稿照发")]:
                self.assertEqual(step()["stage"], stage)
                (folder / (stage + ".txt")).write_text(reply, encoding="utf-8")
            self.assertEqual(step()["article"], self.edited)
            (folder / "copy-read.txt").write_text("改稿最后一句得留。", encoding="utf-8")
            self.assertEqual(step()["stage"], "copy-desk")
            self.assertEqual(len(list(folder.glob("copy-desk.*.previous.txt"))), 1)
            (folder / "manuscript.txt").write_text(self.original + "多等了一会。", encoding="utf-8")
            self.assertEqual(step()["stage"], "author-copy")
            self.assertEqual(len(list(folder.glob("author-copy.*.previous.txt"))), 1)
