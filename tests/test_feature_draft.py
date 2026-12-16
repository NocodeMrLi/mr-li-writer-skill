"""Open feature commissions must not be reduced to a news digest."""

import unittest

from scripts.story_research import short_request
from scripts.writer import _news_request, _story, draft_request, reading_request


class FeatureDraftTests(unittest.TestCase):
    source = "https://news.test/a\n旧馆周六关闭。\n新馆需预约。\nhttps://news.test/b\n预约只对团体开放。"

    def test_open_and_explicit_features_use_editorial_pitch(self):
        for brief in (
            "我要的是完整的公众号原创文章，不是把新闻改写成一百字的短讯",
            "https://news.test/a",
            "根据链接写一篇",
            "根据链接内容写一篇公众号文章",
            "根据这条快讯写一篇公众号深度评论",
            "写一篇完整公众号长文，不要写成短讯",
            "按新闻写1200字原创文章，标题20字以内",
            "根据这篇报道写一篇深度解读",
            "从链接选题写长篇评论，至少一千字",
            "请写1200字的公众号长文，附100字摘要",
            "根据链接写一篇文章，另附一段摘要100字以内",
            "附一段两百字的简报，正文写公众号长文",
            "根据报道写文章，不需要简讯",
            "根据链接写完整文章，无需改写成100字的快讯",
            "根据新闻写公众号文章，不要只写一条简讯",
        ):
            with self.subTest(brief=brief):
                self.assertTrue(_story(brief, self.source))
                self.assertFalse(_news_request(brief, self.source))
                self.assertIn("lines", reading_request(brief, self.source))
                prompt = draft_request(brief, self.source,
                                       '{"point":"未核实的猜测","lines":[2,3,5]}')
                self.assertIn(brief, prompt)
                self.assertIn("完整原创文章", prompt)
                self.assertIn("预约只对团体开放", prompt)
                self.assertNotIn("未核实的猜测", prompt)
                self.assertNotIn("百来字", prompt)

    def test_short_copy_only_when_requested(self):
        for form in ("短讯", "简讯", "快讯", "短文", "正文不超过200字", "两百字左右",
                     "只写一份摘要", "正文不超过200字，另附摘要"):
            with self.subTest(form=form):
                brief = "根据链接写公众号文章，" + form
                self.assertTrue(short_request(brief))
                self.assertFalse(_story(brief, self.source))
                self.assertNotIn("完整原创文章", draft_request(brief, self.source))

    def test_title_or_source_length_is_not_body_length(self):
        for brief in ("标题控制在18字以内", "原稿只有100字，写成公众号文章", "全文800至1200字"):
            self.assertFalse(short_request(brief), brief)


class ContextTests(unittest.TestCase):
    def test_length_of_additional_summary_does_not_limit_article(self):
        from scripts.length_review import length_issue
        article = "# 开馆\n\n" + "明日开馆。" * 100
        self.assertFalse(length_issue("写公众号长文，附100字以内摘要", article))
        self.assertTrue(length_issue("写公众号文章，正文300字以内，附摘要", article))

    def test_unrelated_page_or_year_cannot_supply_publication_date(self):
        from scripts.story_check import _publication_only
        source = "https://a.test\n2026-05-01\n该馆即将开放。\nhttps://b.test\n5月1日放假。"
        self.assertTrue(_publication_only(source, "该馆5月1日宣布开放。"))
        self.assertTrue(_publication_only("2026-05-01\n2025年5月1日闭馆。", "该馆5月1日宣布开放。"))
        self.assertFalse(_publication_only("2026-05-01\n2026年5月1日宣布开放。", "该馆5月1日宣布开放。"))


class RequestScopeTests(unittest.TestCase):
    def test_requested_length_after_a_source_reference_controls_output(self):
        from scripts.length_review import length_issue
        for brief in (
            "把原稿压到200字以内", "将原稿压缩至200字以内", "按原文改写为不超过200字的短文",
            "根据原文写篇200字以内的公众号文章", "根据材料写不超过200字的公众号短评",
            "用素材写一则最多200字的新闻", "把这份材料整理为一篇不超过200字的稿件",
            "根据这份材料写一篇公众号文章不超过200字",
            "写一篇公众号文章，不要摘要，最多200字",
        ):
            with self.subTest(brief=brief):
                self.assertIn("200", length_issue(brief, "文" * 201))
                self.assertEqual(length_issue(brief, "文" * 200), "")
                self.assertTrue(short_request(brief))
                self.assertFalse(_story(brief, "https://news.test/a\n旧馆周六关闭。"))

    def test_local_constraints_do_not_shorten_a_full_article(self):
        from scripts.length_review import length_issue
        for brief in (
            "原稿全文不超过200字，写一篇公众号文章",
            "把标题压到20字以内，写公众号文章", "每段写不超过100字，写成长文",
            "写一篇公众号文章，标题，最多20字", "写一篇公众号文章，摘要控制在两百字以内",
            "写一篇公众号文章，摘要改成100字以内", "写篇文章，摘要两百字以内",
            "写公众号文章，摘要为100字以内", "写一篇公众号文章，附摘要，最多100字",
        ):
            with self.subTest(brief=brief):
                self.assertFalse(short_request(brief))
                self.assertEqual(length_issue(brief, "文" * 500), "")
        self.assertTrue(short_request("根据这篇文章，写一份摘要，控制在两百字以内"))
        self.assertTrue(short_request("根据这篇文章，摘要控制在200字以内"))

    def test_whole_body_bounds_and_spacing_control_news_routing(self):
        for brief in ("写一篇 ２００ 字的公众号文章", "写一篇两百 字 左右的公众号文章",
                      "写一篇正文至少200字、最多300字的文章", "写篇文章，正文≤300字"):
            with self.subTest(brief=brief):
                self.assertTrue(short_request(brief))
        for brief in ("不要只给我摘要，根据链接写成完整文章", "写篇文章，另附一则简讯",
                      "写一篇公众号文章，起一个不超过18字的标题", "写一〇〇〇字的公众号文章",
                      "写一篇正文约 1,200 字的文章", "标题不超20字，按原文写成深度评论"):
            with self.subTest(brief=brief):
                self.assertFalse(short_request(brief))

    def test_limit_feedback_and_routing_agree(self):
        from scripts.length_review import length_issue
        for brief in ("正文≤300字", "正文<=300字", "正文不超过三〇〇字"):
            with self.subTest(brief=brief):
                self.assertIn("300", length_issue(brief, "文" * 301))
                self.assertEqual(length_issue(brief, "文" * 300), "")
        for brief in ("正文≥300字", "正文>=300字", "正文至少三〇〇字", "正文不能少于300字", "正文不要低于300字"):
            with self.subTest(brief=brief):
                self.assertIn("300", length_issue(brief, "文" * 100))
        self.assertEqual(length_issue("写一篇有20字以内标题的文章", "文" * 500), "")

    def test_short_news_and_preserved_excerpts_need_real_source_text(self):
        from scripts.writer import compose
        for brief, keep in (("根据链接写快讯", ()), ("根据新闻写200字的文章", ()),
                            ("根据链接写一篇公众号文章", ["免费开放。"])):
            with self.subTest(brief=brief), self.assertRaisesRegex(ValueError, "缺少报道正文"):
                compose(brief, "https://example.test/a\n搜索摘要（未经原页确认）\n免费开放。",
                        lambda *_: self.fail("不可用搜索摘要写稿"), keep=keep)

    def test_unverified_lead_not_used_by_short_news_or_generic_edit(self):
        from scripts.writer import compose
        def respond(stage, prompt):
            self.assertNotIn("免费开放", prompt)
            return {"read": "[]", "draft": "# 周末安排\n\n周六上午开馆。", "reader": "OK",
                    "edit": "[]", "check": "OK"}[stage]
        for brief in ("根据链接写一则快讯", "根据新闻写200字的文章"):
            with self.subTest(brief=brief):
                source = "https://example.test/a\n周六上午开馆。\n搜索摘要（未经原页确认）\n免费开放。"
                self.assertIn("周六上午开馆", compose(brief, source, respond))
