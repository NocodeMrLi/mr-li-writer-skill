import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.validate_delivery_bundle import attachment_order, find_bundle_roles
from test_quality_gates import ROOT, confirmed_state


class ExperienceEvidenceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.article = self.directory / "article.md"
        self.evidence = self.directory / "author.txt"

    def run_script(self, name, *options):
        return subprocess.run(
            [sys.executable, str(ROOT / "scripts" / name), *map(str, options)],
            capture_output=True, text=True, check=False,
        )

    def lint(self, body, *options, strict=True):
        self.article.write_text("# 测试文章\n\n" + body, encoding="utf-8")
        return self.run_script(
            "lint_article.py", self.article,
            *(["--strict-delivery"] if strict else []), *options,
        )

    def test_without_evidence_strict_lint_blocks_and_draft_lint_warns(self):
        body = "我采访过十位读者。"
        strict = self.lint(body)
        self.assertEqual(strict.returncode, 1, strict.stdout + strict.stderr)
        self.assertIn("第一人称经历", strict.stdout)
        draft = self.lint(body, strict=False)
        self.assertEqual(draft.returncode, 0, draft.stdout + draft.stderr)
        self.assertIn("第一人称经历", draft.stdout)

    def test_full_original_sentences_support_each_assertion(self):
        first = "我亲自去过老茶厂。"
        second = "我采访过两位夜班工人。"
        private = "这位作者的私下联系方式。"
        self.evidence.write_text(f"{first}\n{second}\n{private}\n", encoding="utf-8")
        result = self.lint(
            f"{first}**{second}**", "--experience-evidence", self.evidence,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for original in (first, second, private):
            self.assertNotIn(original, result.stdout + result.stderr)

    def test_fragments_rewording_and_added_claims_remain_blocked(self):
        original = "我亲自核对过账单。"
        self.evidence.write_text(f"{original}\n我采访过\n", encoding="utf-8")
        for body in (
            f"{original}我采访过三位顾客。",
            "我亲自核对过账单，发现被多收了二十元。",
            "我亲自核对过邻居的账单。",
            "我亲自核对过账单上的“隐藏费用”。",
            "我亲自核对过账单\n，发现被多收了二十元。",
        ):
            with self.subTest(body=body):
                result = self.lint(body, "--experience-evidence", self.evidence)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn("第一人称经历", result.stdout)
                self.assertNotIn(original, result.stdout + result.stderr)

    def test_clear_denials_and_future_plans_do_not_establish_experiences(self):
        for body in (
            "那天我亲自没去。",
            "我亲身不曾经历过那场事故。",
            "明天我亲自去递材料。",
            "下周，我亲自去了解收费标准。",
            "我没有亲自去过现场。",
        ):
            with self.subTest(body=body):
                result = self.lint(body)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertNotIn("第一人称经历", result.stdout)

    def test_future_or_denial_in_another_clause_does_not_clear_experience(self):
        for body in (
            "明天我亲自去递材料，上周我采访过两位读者。",
            "我亲自没去，我亲自试过其他办法。",
            "明天我再解释，我亲自去过老茶厂。",
            "那天我亲自没去错地方。",
            "我实地采访了十位读者。",
            "我翻了两份维修记录。",
        ):
            with self.subTest(body=body):
                result = self.lint(body)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn("第一人称经历", result.stdout)

    def test_invalid_evidence_fails_without_echoing_contents(self):
        cases = (None, b"  \n", b"\xffPRIVATE", b"\x00PRIVATE")
        for contents in cases:
            with self.subTest(contents=contents):
                if contents is not None:
                    self.evidence.write_bytes(contents)
                result = self.lint("我采访过十位读者。", "--experience-evidence", self.evidence)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn("作者原话凭据", result.stderr)
                self.assertNotIn("PRIVATE", result.stdout + result.stderr)

    def test_article_itself_cannot_be_used_as_evidence(self):
        result = self.lint("我采访过十位读者。", "--experience-evidence", self.article)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("作者原话凭据", result.stderr)

    def test_platforms_prefer_their_documented_source_file(self):
        formal = {
            "个人博客": "article-source.md",
            "知乎": "zhihu-source.md",
            "知乎专栏": "zhihu-source.md",
            "小红书": "note-source.txt",
            "官网": "web-source.md",
        }
        for name in {*formal.values(), "00-input-source.txt", "title-strategy.md", "00-title-strategy-notes.md"}:
            (self.directory / name).write_text("测试内容。", encoding="utf-8")

        for platform, name in formal.items():
            with self.subTest(platform=platform):
                roles, _ = find_bundle_roles(self.directory, platform)
                self.assertEqual(roles["平台原生正文"], self.directory / name)
                self.assertEqual(roles["标题策略 Markdown"], self.directory / "title-strategy.md")

    def test_author_evidence_is_not_a_source_when_the_option_is_omitted(self):
        for name in ("00-author-source.txt", "作者原话凭据.txt", "作者原文.md", "experience-evidence-source.md"):
            (self.directory / name).write_text("作者未公开的原话。", encoding="utf-8")
        roles, _ = find_bundle_roles(self.directory, "个人博客")
        self.assertIsNone(roles["平台原生正文"])
        self.assertFalse(attachment_order(roles))

        custom = self.directory / "发布正文-茶厂随记.md"
        custom.write_text("周六开门。", encoding="utf-8")
        roles, _ = find_bundle_roles(self.directory, "个人博客")
        self.assertEqual(roles["平台原生正文"], custom)

    def test_bundle_checks_evidence_without_attaching_it(self):
        sentence = "我采访过两位夜班工人。"
        privacy_marker = "这位作者的私下联系方式。"
        self.article.write_text(f"# 个人笔记\n\n{sentence}\n", encoding="utf-8")
        (self.directory / "title-strategy.md").write_text(
            "# 标题策略\n\n## 推荐标题\n个人笔记\n\n## 备选标题\n老茶厂随记\n", encoding="utf-8",
        )
        state_path = self.directory / "task-state.json"
        state = confirmed_state("个人博客", "Markdown", "写一篇个人博客随笔")
        state["content_goal"] = {
            "value": "普通传播", "confirmed": True, "source": "user", "user_quote": "普通传播",
        }
        state["research_scope"] = {
            "external_search_done": True,
            "official_sources_checked": True,
            "freshness_checked": True,
            "independent_crosscheck_checked": True,
            "source_mix": "工厂公告与地方档案交叉核对",
            "source_entities": [{
                "name": "地方档案馆",
                "role": "official",
                "claim_scope": "厂史资料",
                "reader_visibility": "named",
                "authority_matched": True,
            }],
        }
        state_path.write_text(json.dumps(state), encoding="utf-8")
        options = [self.directory, "--platform", "个人博客", "--task-state", state_path]
        blocked = self.run_script("validate_delivery_bundle.py", *options)
        self.assertEqual(blocked.returncode, 1, blocked.stdout + blocked.stderr)
        self.assertIn("第一人称经历", blocked.stdout)

        # Identity exclusion takes precedence even over a formal filename.
        source = self.directory / "article-source.md"
        source.write_text(f"{sentence}\n{privacy_marker}\n", encoding="utf-8")
        result = self.run_script("validate_delivery_bundle.py", *options, "--experience-evidence", source)
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertIn("DELIVERY_PENDING", result.stdout)
        self.assertIn(str(self.article.resolve()), result.stdout)
        self.assertNotIn(source.name, result.stdout + result.stderr)
        self.assertNotIn(privacy_marker, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
