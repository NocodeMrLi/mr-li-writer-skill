"""Check the text a host loads before it has selected a delivery workflow."""
from pathlib import Path
import inspect
import re
import unittest

from scripts.writer import compose


class HostIntakeTests(unittest.TestCase):
    prompt = (Path(__file__).resolve().parents[1] / "agents/openai.yaml").read_text(encoding="utf-8").split("default_prompt: >-", 1)[1]

    def test_chat_path_is_self_contained(self):
        chat, separator, _ = self.prompt.partition("能执行脚本时")
        self.assertTrue(separator)
        self.assertIn("不输出命令", chat)
        self.assertIn("完整的公众号原创文章", chat)
        self.assertNotIn("scripts/", chat)
        self.assertNotIn("scripts.", chat)

    def test_host_references_real_resources_and_callable(self):
        root = Path(__file__).resolve().parents[1]
        names = set(re.findall(r"references/[\w-]+\.md", self.prompt))
        self.assertTrue({"references/newsroom.md", "references/reading-notes.md"} <= names)
        for name in names:
            self.assertTrue((root / name).is_file(), name)
        self.assertIn("--phase link-text", self.prompt)
        self.assertIn("独立参数", self.prompt)
        self.assertIn("scripts.writer.compose(brief, source, respond)", self.prompt)
        self.assertIn("lookup=lookup", self.prompt)
        inspect.signature(compose).bind("brief", "source", None, lookup=None)
