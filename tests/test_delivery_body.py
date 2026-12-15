"""Regression tests for checking that compose actually delivers article copy."""

import unittest

from scripts.newsroom import compose, has_heading_and_body, missing_article


BRIEF = "写一篇小随笔。首行 # 标题，只交成稿。"


class DeliveryBody(unittest.TestCase):
    def test_structure_and_placeholders_do_not_count_as_body(self):
        for body in (
            "<!-- 作者的\n内部注释 -->",
            "---\n* * *\n———\n…\n>\n| --- | --- |",
            "<p>&nbsp;</p>\n<div></div>\n<br />",
            "## 小标题\n**正文**：\n```text\n```",
            "**正文如下：**\n【正文待补】\n（略）\n[待补充]",
            "**校对说明：**\n已核对原文并完成修改。",
            "## 核稿意见\n已修正无依据的推测。",
            "已完成校对，已按要求修改正文。",
            "**正文：**\n不能完全推出。\n可改为：家长可以打电话。",
            "好的，我会按原委托重新撰写完整正文。",
        ):
            with self.subTest(body=body):
                article = f"# 周日的书摊\n\n{body}"
                self.assertFalse(has_heading_and_body(article))
                self.assertTrue(missing_article(BRIEF, article))

    def test_reader_copy_can_be_short_or_use_markdown(self):
        for body in (
            "雨。",
            "好。",
            "“已完成校对。”",
            "> 校对说明：应收回。",
            "— 嗯。",
            "***回家吧。***",
            "## 在哪儿\n- [书摊](https://example.com)",
            "| 窗口 | 开门 |\n| --- | --- |\n| 东门 | 九点 |",
            "<p>到了。</p>",
            "<!-- 内部注释 -->\n**正文**：\n> 门开了。",
            "<!-- 内部\n 注释 -->门开了。",
            "```python\nprint('好')\n```",
            "```html\n<!-- HTML 例子 -->\n```",
        ):
            with self.subTest(body=body):
                article = f"# 周日的书摊\n\n{body}"
                self.assertTrue(has_heading_and_body(article))
                self.assertFalse(missing_article(BRIEF, article))

    def test_optional_heading_and_real_conversation(self):
        self.assertFalse(missing_article("给我一个标题。", "# 周日的书摊"))
        self.assertFalse(missing_article("写一篇小随笔。", "雨。"))
        self.assertFalse(missing_article("只抄这句。", "“校对说明：应收回。”"))
        self.assertTrue(missing_article("写文章。", "校对意见：原说法需改。"))
        self.assertTrue(missing_article("首行为 `# 标题`。", "门开了。"))

    def test_incomplete_final_is_retried_once(self):
        bad = "# 周日的书摊\n\n<!-- 正文还没写 -->\n---\n【正文待补】"
        good = "# 周日的书摊\n\n下雨了。"
        calls = []

        def respond(stage, prompt):
            calls.append(stage)
            return good if stage == "complete" else bad

        self.assertEqual(compose(BRIEF, respond), good)
        self.assertEqual(calls.count("complete"), 1)

        calls.clear()

        def incomplete(stage, prompt):
            calls.append(stage)
            return bad

        with self.assertRaisesRegex(ValueError, "未收到完整成稿"):
            compose(BRIEF, incomplete)
        self.assertEqual(calls.count("complete"), 1)

    def test_free_form_article_still_needs_visible_copy(self):
        brief = "写一篇小随笔。"
        good = "雨。门开了。"
        for bad in (
            "【标题】周日的书摊",
            "标题：周日的书摊\n\n（正文待补）",
            "# 周日的书摊",
            "<!-- 未交稿 -->",
            "已完成校对，已按要求修改正文。",
            "已完成校对。已按要求修改正文。",
        ):
            with self.subTest(copy=bad):
                calls = []

                def respond(stage, prompt):
                    calls.append(stage)
                    return good if stage == "complete" else bad

                self.assertEqual(compose(brief, respond), good)
                self.assertEqual(calls.count("complete"), 1)
        for copy in ("雨。", good, "周日的书摊\n\n门开了。", "“已完成校对。”她说。"):
            self.assertEqual(compose(brief, lambda *_: copy), copy)

    def test_publishable_article_can_keep_a_quote_and_lose_editorial_asides(self):
        bad = "# 周日的书摊\n\n这条新闻很小。书摊周日开放。摊主说：“只改了营业时间。”"
        clean = bad.replace("这条新闻很小。", "")
        for detail in (
            "保留原话", "保留摊主原话", "引语一字不改", "逐字引用摊主原话",
            "全文原样引用摊主的原话", "保留原话“只改了营业时间”",
        ):
            with self.subTest(detail=detail):
                calls = []

                def respond(stage, prompt):
                    calls.append(stage)
                    return clean if stage == "connect" else bad

                self.assertEqual(compose(f"写篇文章，{detail}。", respond), clean)
                self.assertIn("connect", calls)

    def test_editorial_pass_does_not_change_protected_quotes(self):
        article = "# 周日的书摊\n\n这条新闻很小。先报数字：两点开放。摊主说：“我在这儿等你。”"
        changed = "# 周日的书摊\n\n摊主说：“我在那里等你。”"
        partial = article.replace("这条新闻很小。", "")
        calls = []

        def respond(stage, prompt):
            calls.append(stage)
            return changed if stage in ("connect", "trim") else article

        self.assertEqual(compose("写篇文章，引语一字不改。", respond), article)
        self.assertIn("connect", calls)
        self.assertIn("trim", calls)

        replies = {"connect": partial, "trim": changed}
        self.assertEqual(compose("写篇文章，保留原话。", lambda stage, _: replies.get(stage, article)), partial)

    def test_full_copy_and_local_requests_do_not_authorize_full_article_rewrite(self):
        article = "# 周日的书摊\n\n这条新闻很小。书摊周日开放。"
        for brief in (
            "全文一字不改。", "标题和文字逐字照录。", "原样保留。", "逐字保留。",
            "只改标题，正文原样保留。", "只校对错字。",
        ):
            with self.subTest(brief=brief):
                calls = []

                def respond(stage, prompt):
                    calls.append(stage)
                    return article

                self.assertEqual(compose(brief, respond), article)
                self.assertNotIn("connect", calls)
                self.assertNotIn("trim", calls)
