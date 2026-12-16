"""Offline tests for the link-to-draft boundary and exact-source handoff."""
import hashlib
import subprocess
import sys
import unittest
from pathlib import Path

from scripts.read_article import extract, select_paragraphs
from scripts.validate_task_intake import detect_prompt_platform_choice, link_text_request

ROOT = Path(__file__).resolve().parents[1]
URL = "https://example.org/2026/story"
BODY = "正文里面的话，不是页面外的提示。" * 8


class ArticleInput(unittest.TestCase):
    def test_inline_text_dates_and_original_numbering(self):
        raw = (f'<title>前页</title><meta name="publishdate" content="2026-12-09">'
               f'<meta property="og:title" content="正文标题"><article>外层不选'
               f'<div id="detailContent"><p>记者说，<em>两套</em>合计3件。</p>'
               f'<p>{BODY}</p><nav>推荐</nav><script>不能执行</script>'
               f'<div hidden>广告</div><p>甲&amp;乙</p></div></article>').encode()
        data = extract(raw, URL)
        self.assertEqual(data["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(data["title"], "正文标题")
        self.assertEqual(data["date"], "2026-12-09")
        self.assertEqual(data["paragraphs"], ["记者说，两套合计3件。", BODY, "甲&乙"])
        self.assertEqual(select_paragraphs(data["paragraphs"], "3，1"), ["甲&乙", "记者说，两套合计3件。"])

    def test_wechat_and_semantic_body(self):
        for start in ['<article>', '<div id="js_content">', '<div itemprop="articleBody">']:
            result = extract(f'{start}<section>{BODY}<br>尾句</section>'.encode(), URL)
            self.assertEqual(result["paragraphs"], [BODY, "尾句"])

    def test_missing_ambiguous_or_blocked_body(self):
        for page in [f"<title>{BODY}</title>", "<article>只有摘要</article>",
                     f"<article>{BODY}登录后阅读</article>", f"<article>{BODY}</article>" * 2,
                     f"<nav><article>{BODY}</article></nav>"]:
            with self.assertRaises(ValueError):
                extract(page.encode(), URL)
        for url in ["file:///page", "https:///page", "not a url"]:
            with self.assertRaises(ValueError):
                extract(f"<article>{BODY}</article>".encode(), url)

    def test_invalid_marks_cannot_inject_explanations(self):
        for marks in ["", "0", "-1", "2 3", "1 2 1 2", "1. 推测", "0 1", "1\n补充", "7"*8000]:
            self.assertEqual(select_paragraphs(["A", "B"], marks), [])
        self.assertEqual(select_paragraphs(["a", "b"], "2 2"), ["b"])

    def test_review_and_file_requests_stay_in_regular_intake(self):
        for x in ["写一篇公众号文章，排版并上传", "只看公众号文章", "写成公众号文章，先给方案",
                  "别写公众号文章", "帮我写一篇公众号文章，先问我", "写公众号文章还是小红书？",
                  "写一篇公众号文章，另做HTML", "这是公众号文章，写篇博客", "帮我写公众号文章并保存"]:
            self.assertFalse(link_text_request(URL + " " + x), x)
        self.assertFalse(link_text_request("https://example.org/写公众号文章"))
        self.assertFalse(link_text_request("帮我写一篇公众号文章"))

    def test_link_to_original_and_long_commentary_uses_chat_only(self):
        for task in ("写一篇公众号长篇原创深度评论", "写篇公众号原创文章",
                     "创作一篇微信公众号深度评论", "写篇公众号长篇文章"):
            brief = URL + " 根据链接" + task
            with self.subTest(task=task):
                self.assertTrue(link_text_request(brief))
                self.assertEqual(detect_prompt_platform_choice(brief), ("公众号", task))
                for modifier in ("，排版", "，先给我看提纲", "，发到公众号", "，发到微信公众号", "，另写篇知乎回答"):
                    self.assertFalse(link_text_request(brief + modifier))
                self.assertFalse(link_text_request(URL + " 不要" + task))

    def test_comment_section_or_feature_is_not_an_article_request(self):
        for phrase in ("写公众号评论区的留言", "写篇公众号深度评论区观察", "写篇公众号原创功能介绍"):
            self.assertFalse(link_text_request(URL + " " + phrase))
            self.assertEqual(detect_prompt_platform_choice(phrase), ("", ""))

    def test_single_article_link_and_actual_writing_intent(self):
        request = " 帮我写一篇公众号文章"
        for link in ["https://?x/", "https://[abc/story", "https://example.org:bad/story",
                     "https://example.org/", URL + " " + URL]:
            self.assertFalse(link_text_request(link + request), link)
        self.assertFalse(link_text_request(URL + " 先不帮我写一篇公众号文章"))
        self.assertTrue(link_text_request(URL + "，根据新闻写篇公众号文章"))

    def test_deferred_or_external_requests_do_not_use_chat_shortcut(self):
        for text in ("我没有让你写公众号文章", "只看看，别现在写篇公众号文章",
                     "暂时不需要写篇公众号文章", "不用给我写公众号文章",
                     "写篇公众号文章，发到公众号", "写公众号文章并发给客户",
                     "写篇公众号文章并推送", "写篇公众号文章后群发"):
            self.assertFalse(link_text_request(URL + " " + text), text)
        self.assertTrue(link_text_request(URL + " 请写篇公众号文章，别用术语。"))

    def test_url_does_not_hide_instructions(self):
        prompt = "写一篇公众号文章 " + URL
        for suffix in [",先给提纲", "）等我确认", "》做成文件", "】发到我们的公众号",
                       ";先给方案", ",发出去", "," + URL, URL]:
            self.assertFalse(link_text_request(prompt + suffix), suffix)
        self.assertTrue(link_text_request("根据《" + URL + "》写篇公众号文章"))

    def test_page_markers_and_invalid_origins(self):
        raw = f"<article><p>{BODY}</p>pagebreak<p>第二页</p></article>".encode()
        self.assertEqual(extract(raw, URL)["paragraphs"], [BODY, "第二页"])
        for url in ("https://example.org:bad/doc", "https://abc def/doc", "https://example.org:0/x"):
            with self.assertRaises(ValueError):
                extract(raw, url)
            self.assertFalse(link_text_request(url + " 请写篇公众号文章"))

    def test_negative_ad_preference_is_not_a_marketing_request(self):
        self.assertTrue(link_text_request(URL + " 写篇公众号文章，不要广告。"))
        self.assertFalse(link_text_request(URL + " 写篇公众号文章，不要广告，上传草稿箱"))
        self.assertFalse(link_text_request(URL + " 写篇公众号文章，做个广告。"))

    def test_chat_entry_does_not_authorize_publishing(self):
        prompt = f"请根据这个链接写一篇公众号文章 {URL}"
        for phase, expected in [("link-text", 0), ("task-list", 1), ("delivery", 1)]:
            r = subprocess.run([sys.executable, str(ROOT / "scripts/validate_task_intake.py"),
                                "--phase", phase, "--from-prompt", prompt],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, expected, r.stdout + r.stderr)


class Newsroom(unittest.TestCase):
    def test_stages_do_not_share_private_feedback(self):
        from scripts.newsroom import request, STAGES
        self.assertEqual(STAGES, ("draft", "read", "revise", "check", "finish", "proof", "final"))
        for stage in STAGES:
            article = "【本稿】" if stage in ("read", "revise", "check", "finish", "proof", "final") else ""
            note = "【本次意见】" if stage in ("revise", "finish") else ""
            message = request(stage, "【原始报道】", article, note)
            self.assertEqual(message.count("【原始报道】"), 1)
            self.assertEqual("【本稿】" in message, bool(article))
            self.assertEqual("【本次意见】" in message, bool(note))
            self.assertNotIn("### 简短答复", message)
            self.assertNotIn("### 短答删句", message)
            if stage == "draft":
                self.assertNotIn("模拟的读者消息", message)
                self.assertIn("先写后审", message)

    def test_missing_or_surplus_files(self):
        from scripts.newsroom import request
        for args in [("draft", ""), ("draft", "事件", "旧稿"), ("finish", "事件", "稿"),
                     ("revise", "事件", "稿"), ("check", "事件", "稿", "意见")]:
            with self.assertRaises(ValueError):
                request(*args)

    def test_claims_prompt_review_only_on_final_copy(self):
        from scripts.newsroom import request
        facts = "一场原因不明的事故。"
        copy = "# 没有原因\n费用没公布，可以退款。"
        message = request("proof", facts, copy)
        self.assertIn("原文「原因不明」", message)
        self.assertIn("「没公布」", message)
        self.assertIn("「退款」", message)
        self.assertIn(copy, message)
        self.assertNotIn("另外核实", request("read", facts, copy))
        self.assertNotIn("另外核实", request("proof", copy, copy))

    def test_headings_come_from_copy_not_original_news(self):
        from scripts.newsroom import request
        q = request("proof", "# 报道标题", "# 投稿标题\n## 正文小标题\n普通句子。")
        self.assertEqual(q.count("# 投稿标题"), 2)
        self.assertEqual(q.count("## 正文小标题"), 2)
        self.assertEqual(q.count("# 报道标题"), 1)

    def test_population_and_date_review_preserves_copy(self):
        from scripts.newsroom import request
        row = "你每天都会用到。"
        for stage, note in [("proof", "")]:
            message = request(stage, "机构配备率很高。", row, note)
            self.assertIn("比例的分母", message)
            self.assertIn("时段和频率", message)
            self.assertIn(row, message)
        self.assertNotIn("比例的分母", request("read", "机构配备率很高。", row))

    def test_only_explicit_editor_postscript_is_removed(self):
        from scripts.newsroom import reader_copy
        text = "# 标题\n\n原话。\n---\n出处"
        self.assertEqual(reader_copy(text + "\n---\n疑点核对说明（不入文）：\n1. ..."), text)
        for suffix in ("", "\n---\n编辑说明：已核实", "\n核对说明（不入文）：这是引语"):
            self.assertEqual(reader_copy(text + suffix), text + suffix)

    def test_final_flags_only_material_gaps(self):
        from scripts.newsroom import request
        task = "图为活动现场。配备率90%，共200个。"
        copy = "据说1930年有200个，配备率90%。"
        result = request("final", task, copy)
        self.assertIn("占比不能当个人概率", result)
        self.assertIn("没提供画面", result)
        self.assertIn(copy, result)
        self.assertEqual(result.count("1930"), 2)
        self.assertEqual(result.count("200"), 2)
        self.assertNotIn("校对提醒", request("final", "定于明天举行", "活动明天举行"))

    def test_flag_unsupported_inference_only_as_a_question(self):
        from scripts.newsroom import request
        row = "当地人已经不坐公交车了。"
        prompt = request("final", "地铁开通。", "地铁开通。" + row)
        self.assertIn("原句：" + row, prompt)
        self.assertEqual(prompt.count(row), 2)
        self.assertNotIn("原句：" + row, request("final", row, row))

    def test_repeated_caption_is_not_a_full_source(self):
        from scripts.newsroom import request
        data = "记者 张某 摄\n孩子们在树下听歌。\n" * 3
        output = request("final", "请写文章。\n" + data, "有人坐着，有人打拍子。")
        self.assertEqual(output.count("孩子们在树下听歌。"), 1)
        self.assertEqual(output.count("记者 张某 摄"), 1)
        self.assertIn("请写文章。", output)
        self.assertNotIn("打拍子", output)
        self.assertIn("打拍子", request("final", "只有一行文字", "打拍子"))


class ReviewSource(unittest.TestCase):
    def test_keep_commission_separate_from_captions(self):
        from scripts.newsroom import request
        prefix = "请写一篇。\n我再想想。\n我再想想。\n以下网页只作资料"
        rows = "\n记者 张某 摄\n孩子们在树下听歌。" * 3
        final = request("final", prefix + rows, "一位家长拍手。")
        self.assertIn(prefix, final)
        self.assertEqual(final.count("孩子们在树下听歌。"), 1)
        self.assertNotIn("家长拍手", final)
        original = request("final", "逐字保留。" + prefix + rows, "原句")
        self.assertIn(rows, original)
        self.assertIn("原句", original)

    def test_multiple_unverified_claims_do_not_become_evidence(self):
        from scripts.newsroom import request
        source = "仅据这篇写。以下网页只作资料。小剧场开演。"
        risky = "观众已经不去了。主办方没解释。票价大概率上涨。"
        from scripts.newsroom import second_read
        fresh = second_read(source, risky)
        self.assertIn(source, fresh)
        self.assertIn("比例", fresh)
        self.assertIsNone(second_read(source + risky, risky))
        self.assertIn(risky, request("final", source, risky))


class FollowUpRead(unittest.TestCase):
    task = "写一篇短文。以下网页只作资料。学校利用空教室等资源安排自习。"

    def test_scope_revision_is_local(self):
        from scripts.newsroom import compose
        steps = []

        def respond(stage, prompt):
            steps.append(stage)
            if stage == "final":
                self.assertIn("这是试读意见", prompt)
                return "# 自习\n\n所有人都要提前报名。\n\n开放到九点。"
            if stage.startswith("scope-"):
                return "可以提前报名。"
            return "这是试读意见" if stage == "review" else "备稿"

        self.assertEqual(compose(self.task, respond), "# 自习\n\n可以提前报名。\n\n开放到九点。")
        self.assertEqual(steps[-3:], ["review", "final", "scope-2"])

    def test_unusable_review_or_scope_never_replaces_the_article(self):
        from scripts.newsroom import compose
        for target, result in (("review", ""), ("scope-0", "# 新标题"), ("scope-0", "段一\n\n段二")):
            with self.subTest(target=target), self.assertRaises(ValueError):
                compose(self.task, lambda key, _: result if key in (target, target+"-retry") else "所有人都要报名。")

    def test_quoted_or_protected_text(self):
        from scripts.newsroom import scope_checks
        statement = "每一位新生都有校卡。"
        self.assertFalse(list(scope_checks(self.task + statement, statement)))
        self.assertFalse(list(scope_checks("原样保留。" + self.task, statement)))


class CompleteNews(unittest.TestCase):
    def test_caption_has_a_direct_path_and_respects_the_commission(self):
        from scripts.newsroom import compose, request, caption_request
        text = "请写一篇文章。以下网页只作资料。\n" + "记者 许某 摄\n散步。\n" * 3
        calls = []

        def respond(stage, message):
            calls.append(stage)
            self.assertEqual(message, request("final", text))
            return "# 小路\n\n一篇短文。"

        self.assertEqual(compose(text, respond), "# 小路\n\n一篇短文。")
        self.assertEqual(calls, ["final"])
        for custom in ("写给学生。", "我是志愿者。", "保留原句。", "请发短讯。"):
            self.assertIsNone(caption_request(custom + text))
        with self.assertRaises(ValueError):
            compose(text, lambda *_: "")

    def test_complete_article_without_editor_messages(self):
        from scripts.newsroom import compose, STAGES
        seen = {}

        def respond(stage, message):
            self.assertIn("【本次任务】", message)
            seen[stage] = message
            if stage == "final":
                return "# 当日新闻\n\n完整正文。\n---\n校对说明（不入文）：已核实"
            return f"【{stage}回复】"

        self.assertEqual(compose("【本次任务】", respond), "# 当日新闻\n\n完整正文。")
        self.assertEqual(tuple(seen), STAGES)
        self.assertIn("【read回复】", seen["revise"])
        self.assertIn("【check回复】", seen["finish"])
        self.assertNotIn("【read回复】", seen["check"])
        self.assertNotIn("【check回复】", seen["final"])
        self.assertIn("【proof回复】", seen["final"])

    def test_no_fallback_to_an_unfinished_draft(self):
        from scripts.newsroom import compose, STAGES
        for failed in STAGES:
            seen = []

            def respond(stage, message):
                seen.append(stage)
                return "   " if stage == failed else "# 未完成稿\n中间内容"

            with self.assertRaisesRegex(ValueError, failed):
                compose("任务和材料", respond)
            self.assertEqual(seen[-1], failed)

    def test_empty_task_does_not_invoke_model(self):
        from scripts.newsroom import compose
        with self.assertRaises(ValueError):
            compose("", lambda *_: self.fail("不应发出请求"))


class ArticleOwnership(unittest.TestCase):
    def test_title_pattern_alone_never_invents_a_family(self):
        from scripts.newsroom import request
        output = request("final", "写给会计。以下网页只作资料。", "# 账期：从今天到明天")
        self.assertNotIn("孩子", output)

    def test_review_does_not_assign_venue_or_store_to_unrelated_sources(self):
        from scripts.newsroom import after_reading
        output = after_reading("村里的宽带覆盖率提升。", "古代这里有驿站。", "意见")
        self.assertNotIn("店供应", output)
        self.assertNotIn("真想看", output)

    def test_repeated_caption_keeps_a_special_request(self):
        from scripts.newsroom import caption_request
        task = "面向值班人员，不要写随笔。以下网页只作资料。" + "\n记者 李某 摄\n放学。"*3
        self.assertIsNone(caption_request(task))

    def test_questionable_copy_returns_to_source_without_reader_instructions(self):
        from scripts.newsroom import compose
        task = "写一篇。以下网页只作资料。自习室等设施延长开放。"
        replies = {
            "review": "试读者编的费用",
            "final": "# 自习\n\n所有人都要报名。" + "普通正文。" * 42,
            "rewrite": "# 新稿\n\n每一位都要报名。\n\n这一句留下。",
            "scope-2": "学校延长了开放时间。",
        }
        messages = {}

        def respond(stage, text):
            messages[stage] = text
            return replies.get(stage, "备稿")

        result = compose(task, respond)
        self.assertEqual(result, "# 新稿\n\n学校延长了开放时间。\n\n这一句留下。")
        for stage in ("rewrite", "scope-2"):
            self.assertIn(task, messages[stage])
            self.assertNotIn(replies["review"], messages[stage])
        self.assertNotIn(replies["final"], messages["rewrite"])
        self.assertNotIn("这一句留下", messages["scope-2"])
        with self.assertRaisesRegex(ValueError, "rewrite"):
            compose(task, lambda k, q: "" if k == "rewrite" else respond(k, q))

    def test_event_sequence_doubt_never_swaps_text_itself(self):
        from scripts.newsroom import sequence_doubt
        source = "按原文写。以下网页只作资料。工作人员清点完货物，到12点交班。"
        self.assertTrue(sequence_doubt(source, "到12点交班，工作人员清点完货物。"))
        self.assertFalse(sequence_doubt(source, "工作人员清点完货物，到12点交班。"))
        self.assertFalse(sequence_doubt(source, "到12点交班。工作人员清点完货物。"))
        self.assertFalse(sequence_doubt(source+"12点还有别的事。", "到12点交班，工作人员清点完货物。"))

    def test_only_invalid_form_gets_one_automatic_retry(self):
        from scripts.newsroom import compose
        seen = []
        task = "写一篇。以下网页只作资料。教室等场地开放。"

        def respond(stage, message):
            seen.append(stage)
            if stage == "final":
                return "# 标题\n\n所有人都报名了。\n\n其余正文。"
            if stage == "scope-2":
                return "# 不应覆盖整篇\n\n错位正文"
            if stage == "scope-2-retry":
                self.assertNotIn("错位正文", message)
                self.assertNotIn("写一篇", message)
                self.assertIn("教室等场地开放", message)
                return "教室等场地开放。"
            return "备稿"

        self.assertEqual(compose(task, respond), "# 标题\n\n教室等场地开放。\n\n其余正文。")
        self.assertEqual(seen[-2:], ["scope-2", "scope-2-retry"])

    def test_author_supplied_experience_survives_reconsideration(self):
        from scripts.newsroom import rethink
        task = "我去过现场，写我的口述。以下网页只作资料。新闻。"
        message = rethink(task)
        self.assertIn(task, message)
        self.assertNotIn("你没去过现场", message)

    def test_figurative_language_gets_read_in_context(self):
        from scripts.newsroom import scope_checks
        line = "这一趟就像听着一辆旧车在乡间不停地打嗝。"
        checks = list(scope_checks("委托。以下网页只作资料。新闻。", line))
        self.assertEqual(len(checks), 1)
        self.assertIn(line, checks[0][1])
        self.assertIn("比方", checks[0][1])
        self.assertFalse(list(scope_checks("逐字保留。以下网页只作资料。新闻。", line)))

    def test_edit_is_conditional_on_an_extended_comparison(self):
        from scripts.newsroom import compose
        task = "请写文章。以下网页只作资料。教室等场地开放。"
        draft = "# 短文\n\n所有人都能进去。" + "原稿文字。" * 41
        fresh = "# 标题\n\n就像一列沿途不停靠的火车。"
        seen = []

        def respond(key, message):
            seen.append(key)
            if key == "edit":
                self.assertIn(fresh, message)
                self.assertNotIn(draft, message)
                return "# 标题\n\n这里可以自习。"
            return {"final": draft, "rewrite": fresh}.get(key, "备稿")

        self.assertEqual(compose(task, respond), "# 标题\n\n这里可以自习。")
        self.assertEqual(seen[-2:], ["rewrite", "edit"])

    def test_telling_a_story_does_not_require_personal_experience(self):
        from scripts.newsroom import scope_checks
        task = "写篇短文。以下网页只作资料。球赛已经结束。"
        checks = list(scope_checks(task, "看完整场，我有点意外。"))
        self.assertEqual(len(checks), 1)
        self.assertIn("亲历", checks[0][1])
        self.assertIn("后面", checks[0][1])
        self.assertFalse(list(scope_checks(task, "这场球的比分让我意外。")))


class ProseConnections(unittest.TestCase):
    def test_pause_is_not_always_an_editorial_aside(self):
        from scripts.reader_text import transition_signals
        for line in ("她在路口停了一下，等我过马路。", "这个跑分值得怀疑，两次用的设备不同。",
                     "他问：“这条新闻很小，为什么上了头版？”", "> 没有爆点，几句话就讲完了。",
                     "我在门口停了一会儿。", "先报数字媒体专业。"):
            self.assertFalse(transition_signals(line), line)
        for line in ("这条新闻很小。", "没有爆点，几句话就讲完了。",
                     "数字都值得停一下，但我最想先说的是一个人。",
                     "这个“十分之一”值得细品。", "我却在“春天”这几个字上停了一会儿。",
                     "这个跑分值得停一停。", "这笔钱我先按下不表。"):
            self.assertTrue(transition_signals(line), line)

    def test_both_short_and_long_copy_get_contextual_review(self):
        from scripts.newsroom import compose
        for source in ("学校放假。", "利用教室等资源。", "记者 王某 摄\n树下有音乐。\n" * 3):
            seen = []
            def reply(stage, prompt):
                seen.append(stage)
                if stage == "connect":
                    self.assertIn("前一句。", prompt)
                    self.assertIn("下一句。", prompt)
                    return "# 标题\n\n前一句。下一句。"
                return "# 标题\n\n前一句。数字值得停一下。下一句。"

            self.assertEqual(compose("写篇文章。以下网页只作资料。\n"+source, reply),
                             "# 标题\n\n前一句。下一句。")
            self.assertEqual(seen.count("connect"), 1)
            self.assertEqual(seen[-1], "connect")

    def test_protected_words_and_empty_review(self):
        from scripts.newsroom import compose
        text = "这条新闻很小。"
        def reply(stage, prompt):
            return "" if stage == "connect" else text
        self.assertEqual(compose("逐字保留。以下网页只作资料。"+text, reply), text)
        with self.assertRaisesRegex(ValueError, "connect"):
            compose("写一篇。以下网页只作资料。今日开幕。", reply)

    def test_reread_catches_a_synonym_without_looping(self):
        from scripts.newsroom import compose
        seen = []
        def reply(stage, prompt):
            seen.append(stage)
            if stage == "connect":
                return "# 现场\n\n这几个字值得多看一眼。观众停下了脚步。"
            if stage == "trim":
                self.assertIn("观众停下了脚步", prompt)
                return "# 现场\n\n观众停下了脚步。"
            return "# 现场\n\n这条新闻很小。观众停下了脚步。"
        self.assertEqual(compose("写一篇。以下网页只作资料。音乐会。", reply),
                         "# 现场\n\n观众停下了脚步。")
        self.assertEqual(seen[-2:], ["connect", "trim"])
        with self.assertRaisesRegex(ValueError, "connect"):
            compose("写一篇。", lambda k, q: "# 只剩标题" if k == "connect" else reply(k, q))

    def test_reread_preserves_correct_scope_for_remaining_claims(self):
        from scripts.newsroom import compose
        for case, check in [("收官日的成绩。", "累计成绩"), ("数据怎么用？", "传送")]:
            messages = {}
            def reply(stage, prompt):
                messages[stage] = prompt
                if stage == "final":
                    return "# 标题\n\n先报数字：三次。"
                return "# 标题\n\n" + case

            compose("写篇文章。以下网页只作资料。公报。", reply)
            self.assertIn(check, messages["trim"])
            self.assertIn("公报", messages["trim"])

    def test_daily_headline_and_cumulative_total_rechecked_from_source(self):
        from scripts.newsroom import compose
        messages = {}
        def reply(stage, prompt):
            messages[stage] = prompt
            if stage == "final":
                return "# 原题\n先报数字：累计30人。"
            if stage == "connect":
                return "# 首日到场30人\n累计30人。"
            return "# 展期共30人\n首日5人。"

        task = "写篇文章。以下网页只作资料。首日5人，展期累计30人。"
        compose(task, reply)
        self.assertIn(task, messages["trim"])
        self.assertNotIn("首日到场30人", messages["trim"])


class ShortBulletin(unittest.TestCase):
    def test_verified_page_structure_for_short_news(self):
        meta = '<title>场馆开放</title><meta name="source" content="日报"><meta name="publishdate" content="2026-11-01">'
        text = "市文化馆从下周开始向公众免费开放，周一闭馆维护。去看展览的市民可以提前通过网站预约。"
        start = '<div id="detailContent"><p>'
        end = '</p></div>'
        self.assertEqual(extract((meta + start + text + end).encode(), URL)["paragraphs"], [text])
        for html in (start + text + end, meta + start + text, meta + start + "资料图：" + text + end,
                     meta + start + text + "付费阅读全文" + end, meta + start + text[:-1] + end):
            with self.assertRaises(ValueError):
                extract(html.encode(), URL)
