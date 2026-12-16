import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock

from scripts.writer import compose
from scripts.section_titles import retitle


class ResumeTests(unittest.TestCase):
    def test_new_process_keeps_prior_revisions_and_cuts(self):
        with tempfile.TemporaryDirectory() as folder:
            d = Path(folder)
            def run(*args):
                cmd = [sys.executable, str(Path(__file__).resolve().parents[1] / "scripts/writer.py"),
                       folder, "--skip-read", *args]
                return json.loads(subprocess.check_output(cmd))
            def save(name, text):
                path = d / (name + ".txt")
                path.write_text(text, encoding="utf8")
                return str(path)
            save("brief", "通知")
            save("source", "周日开门。")
            self.assertEqual(run()["stage"], "draft")
            save("draft", "# 开门\n\n周一开门。提醒大家。")
            self.assertEqual(run()["stage"], "edit")
            save("edit", "[]")
            self.assertEqual(run()["stage"], "check")
            save("check", "OK")
            self.assertEqual(run("--feedback", save("note", "周日才对"))["stage"], "revise")
            save("revise", "# 开门\n\n周日开门。提醒大家。")
            expected = "# 开门\n\n周日开门。"
            self.assertEqual(run("--cuts", save("cuts", '["提醒大家。"]'))["article"], expected)
            self.assertEqual(run()["article"], expected)
            self.assertIn("周一", run("--reset-review")["article"])
            save("source", "周二开门。")
            self.assertEqual(run()["stage"], "draft")

    def test_title_only(self):
        article = "# 原题\n\n长句。\n\n## 别扭小题\n\n内容。"
        host = Mock(side_effect=["[]", '["新题","小题"]'])
        self.assertEqual(retitle(article, "改稿", host),
                         article.replace("原题","新题").replace("别扭小题","小题"))
        for call in host.call_args_list:
            self.assertNotIn("别扭小题", call.args[1])
        self.assertEqual(retitle(article, "保留标题", None), article)
        self.assertEqual(retitle(article, "改稿", Mock(return_value='["新题"]'), ["别扭小题"]),
                         article.replace("原题","新题"))

    def test_length_recovery(self):
        draft = "# 开门\n\n周日下午开门。"
        revised = draft + "到图书馆先还书。"
        host = Mock(side_effect=[draft, "[]", "OK", revised])
        self.assertEqual(compose("至少写12字", revised, host, pre_read=False), revised)
        self.assertIn("正文约",host.call_args.args[1])

    def test_retitle_keeps_uncertain_original(self):
        article = "# 公交车试行夜班\n\n仅周六。\n\n## 什么时候开出\n\n八点。"
        edited = retitle(article, "整理新闻", Mock(return_value='["公交车开通夜班","发车时间"]'))
        self.assertEqual(edited, article.replace("什么时候开出", "发车时间"))


class ReviewStateTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.script = Path(__file__).resolve().parents[1] / "scripts/writer.py"
        self.save("brief", "写通知。")
        self.save("source", "周六开门。周日不开门。")

    def save(self, name, text):
        path = self.folder / (name + ".txt")
        path.write_text(text, encoding="utf-8")
        return path

    def invoke(self, *args):
        return subprocess.run([sys.executable, "-B", self.script, self.folder,
                               "--skip-read", *args], capture_output=True, text=True)

    def resume(self, *args):
        reply = self.invoke(*args)
        self.assertEqual(reply.returncode, 0, reply.stderr)
        return json.loads(reply.stdout)

    def check_draft(self, draft):
        self.save("draft", draft)
        self.assertEqual(self.resume()["stage"], "edit")
        self.save("edit", "[]")
        self.assertEqual(self.resume()["stage"], "check")
        self.save("check", "OK")

    def prepare_cut(self):
        self.assertEqual(self.resume()["stage"], "draft")
        self.check_draft("# 开门安排\n\n只有周六开门。周日不开门。")
        reply = self.resume("--cuts", self.save("cut", '["周日不开门。"]'))
        self.assertEqual(reply["article"], "# 开门安排\n\n只有周六开门。")

    def test_old_cut_cannot_silently_remove_a_new_drafts_only_notice(self):
        self.prepare_cut()
        replacement = "# 周末安排\n\n周六开门。周日不开门。"
        self.check_draft(replacement)
        for _ in range(2):
            reply = self.resume()
            self.assertEqual(reply["stage"], "candidate")
            self.assertEqual(reply["article"], replacement)

    def test_review_feedback_expires_when_the_draft_changes(self):
        self.assertEqual(self.resume()["stage"], "draft")
        self.check_draft("# 开门安排\n\n只有周六开门。周日不开门。")
        note = self.save("note", "已经说了只有周六开门，末句重复了。")
        self.assertEqual(self.resume("--feedback", note)["stage"], "revise")
        self.save("revise", "# 开门安排\n\n只有周六开门。")
        self.assertEqual(self.resume()["stage"], "candidate")
        replacement = "# 周末安排\n\n周六开门。周日不开门。"
        self.check_draft(replacement)
        for _ in range(2):
            reply = self.resume()
            self.assertEqual(reply["stage"], "candidate")
            self.assertEqual(reply["article"], replacement)

    def test_invalid_cut_input_does_not_poison_an_existing_review(self):
        self.prepare_cut()
        bad = self.invoke("--cuts", self.save("invalid", "[null]"))
        self.assertEqual(bad.returncode, 2)
        self.assertEqual(self.resume()["article"], "# 开门安排\n\n只有周六开门。")

    def test_simultaneous_feedback_and_cut_must_not_silently_drop_the_cut(self):
        self.assertEqual(self.resume()["stage"], "draft")
        self.check_draft("# 开门安排\n\n只有周六开门。提醒一下。")
        reply = self.invoke("--feedback", self.save("note", "周日也交代一下。"),
                            "--cuts", self.save("cut", '["提醒一下。"]'))
        if reply.returncode:
            self.assertEqual(reply.returncode, 2, reply.stderr)
            self.assertIn("--cuts", reply.stderr.split("error:")[-1])
            return
        self.assertEqual(json.loads(reply.stdout)["stage"], "revise")
        self.save("revise", "# 开门安排\n\n周六开门。周日不开门。提醒一下。")
        self.assertEqual(self.resume()["article"], "# 开门安排\n\n周六开门。周日不开门。")

    def test_invalid_review_is_a_recoverable_input_error(self):
        for raw in ("[]", '{"scope":'):
            with self.subTest(raw=raw):
                (self.folder / ".review.json").write_text(raw, encoding="utf-8")
                reply = self.invoke()
                self.assertEqual(reply.returncode, 2, reply.stderr)
                self.assertNotIn("Traceback", reply.stderr)
                self.assertIn("--reset-review", reply.stderr.split("error:")[-1])
                self.assertEqual(self.resume("--reset-review")["stage"], "draft")

    def prepare_story(self):
        self.save("brief", "根据链接写一篇公众号文章。")
        self.save("source", "https://news.test/a\n周六上午开门。周日不开门。")
        self.assertEqual(self.resume()["stage"], "draft")
        self.save("draft", "# 周末安排\n\n周六开门。周日不开门。请留意。")
        self.assertEqual(self.resume()["stage"], "audit")
        checks = ["标题有依据", "周六只说了上午"]
        self.save("audit", json.dumps({"checks": checks, "edits": [
            {"old": "周六开门。", "new": "周六上午开门。"}]}))
        self.assertEqual(self.resume()["stage"], "audit-2")
        self.save("audit-2", json.dumps({"checks": checks, "edits": []}))
        article = "# 周末安排\n\n周六上午开门。周日不开门。请留意。"
        self.assertEqual(self.resume()["article"], article)
        return article

    def test_story_cut_uses_the_audited_copy_without_reopening_the_draft(self):
        article = self.prepare_story()
        reply = self.resume("--cuts", self.save("cut", '["请留意。"]'))
        self.assertEqual(reply.get("article"), article[:-4], reply.get("stage"))
        self.assertEqual(self.resume()["article"], article[:-4])
        self.assertEqual(self.resume("--reset-review")["article"], article)

    def test_feedback_tracks_audited_copy_across_processes(self):
        article = self.prepare_story()
        current = self.resume("--feedback", self.save("note", "提醒写多了。"))
        self.assertEqual(current["stage"], "revise")
        self.assertIn(article, current["prompt"])
        revised = article.replace("请留意。", "请别跑空。")
        self.save("revise", revised)
        self.assertEqual(self.resume()["article"], revised)
        self.assertEqual(self.resume("--cuts", self.save("cut", '["请别跑空。"]'))["article"], article[:-4])
        self.assertEqual(self.resume()["article"], article[:-4])
        self.save("audit", json.dumps({"checks": ["标题可用", "正文无误"], "edits": []}))
        self.assertEqual(self.resume()["article"], "# 周末安排\n\n周六开门。周日不开门。请留意。")

    def test_followup_cannot_bring_back_a_cut_in_the_next_revision(self):
        article = self.prepare_story()
        self.resume("--cuts", self.save("cut", '["请留意。"]'))
        reply = self.resume("--feedback", self.save("note", "改用星期日。"))
        self.assertNotIn("请留意。", reply["prompt"])
        self.save("revise", article.replace("周日", "星期日"))
        self.assertEqual(self.resume()["stage"], "revise-retry")
        clean = article[:-4].replace("周日", "星期日")
        self.save("revise-retry", clean)
        self.assertEqual(self.resume()["article"], clean)
        self.assertEqual(self.resume()["article"], clean)

    def test_noop_retitle_does_not_reopen_audited_story(self):
        article = self.prepare_story()
        self.assertEqual(self.resume("--retitle").get("article"), article)
        self.assertEqual(self.resume().get("article"), article)

    def test_story_retitle_sees_the_version_after_prior_cuts(self):
        self.save("brief", "根据链接写一篇公众号文章。")
        self.save("source", "https://news.test/a\n周六上午开门。周日不开门。")
        self.assertEqual(self.resume()["stage"], "draft")
        article = "# 安排\n\n周六上午开门。\n\n## 休息\n\n周日不开门。请留意。"
        self.save("draft", article)
        self.assertEqual(self.resume()["stage"], "audit")
        report = json.dumps({"checks": ["标题清楚", "时间正确", "小标题明确", "周日休息"], "edits": []})
        self.save("audit", report)
        clean = self.resume("--cuts", self.save("cut", '["请留意。"]'))["article"]
        request = self.resume("--retitle")
        self.assertEqual(request["stage"], "titles")
        self.assertNotIn("请留意。", request["prompt"])
        self.save("titles", '["开门安排","休息日"]')
        self.assertEqual(self.resume()["stage"], "retitle-audit")
        self.save("retitle-audit", report)
        expected = clean.replace("# 安排", "# 开门安排").replace("## 休息", "## 休息日")
        self.assertEqual(self.resume()["article"], expected)
        self.assertEqual(self.resume()["article"], expected)

    def test_damaged_review_switch_cannot_enable_retitle(self):
        self.prepare_cut()
        ledger = self.folder / ".review.json"
        state = json.loads(ledger.read_text(encoding="utf-8"))
        state["retitle"] = "false"
        ledger.write_text(json.dumps(state), encoding="utf-8")
        reply = self.invoke()
        self.assertEqual(reply.returncode, 2)
        self.assertIn("--reset-review", reply.stderr)
