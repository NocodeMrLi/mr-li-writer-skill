"""Reader-facing language in the full writer and in the optional local checks."""

import unittest

from scripts.newsroom import after_reading, compose, request, stage_text
from scripts.reader_text import plain_language_notes
from scripts.lint_article import reading_pass


class ReaderLanguage(unittest.TestCase):
    def test_visible_labels_without_numerals_are_also_read(self):
        sample = (
            "**窗口几点关门**\n\n| 业务 | 能办理的人 |\n| --- | --- |\n| 补卡 | 本人 |\n"
            "\n> **不要摘这句**\n## 参考资料\n**不要摘这句**"
        )
        self.assertEqual(
            list(reading_pass(sample)), ["**窗口几点关门**", "| 业务 | 能办理的人 |"]
        )

    def test_contextual_review_of_the_whole_article(self):
        original = "# 书店\n\n## 一楼卖书，二楼借书\n\n一楼卖书，二楼借书。"
        revised = "# 书店\n\n## 去哪儿借书\n\n一楼卖书，二楼借书。"
        seen = []

        def reply(stage, prompt):
            seen.append(stage)
            if stage == "connect":
                self.assertIn(original, prompt)
                return revised
            return original

        self.assertEqual(compose("写篇文章。", reply), revised)
        self.assertEqual(seen[-1], "connect")
        seen.clear()
        self.assertEqual(compose("标题和文字逐字照录。", reply), original)
        self.assertNotIn("connect", seen)

    def test_draft_and_last_request_are_for_readers(self):
        self.assertIn("说人话", request("draft", "请写文章。"))
        q = request("final", "请写文章。", "# 题目\n没人知道。")
        self.assertTrue(q.endswith("不附修改说明。"))

    def test_editor_reply_is_not_an_article(self):
        note = "不能完全推出，需改。\n可改为：家长可以打电话。"
        good = "# 借书\n\n家长可以打电话。"
        for task, bad in [
            ("写文章。", note),
            ("首行 # 标题。", "只给一条意见。"),
            ("首行 # 标题。", "# 缺正文"),
            ("首行 # 标题。", "# 题目\n## 小标题"),
        ]:
            calls = []

            def respond(stage, prompt):
                calls.append(stage)
                if stage == "complete":
                    self.assertIn(task, prompt)
                    self.assertNotIn(bad, prompt)
                    return good
                return bad

            self.assertEqual(compose(task, respond), good)
            self.assertEqual(calls.count("complete"), 1)
            with self.assertRaisesRegex(ValueError, "成稿"):
                compose(task, lambda *_: bad)

    def test_restating_headings_and_tables_across_topics(self):
        examples = [
            "## 截止时间没有变化\n\n今年截止时间没有变化，地点换了。",
            "稿件共84篇，散文56篇，诗歌28篇。\n\n类别 | 篇数\n---|---\n诗歌 | 28\n散文 | 56\n总计 | 84",
        ]
        for text in examples:
            self.assertTrue(list(plain_language_notes(text)), text)
        for text in (
            "## 截止时间有变化吗？\n\n截止时间有变化吗？答复还没来。",
            "## 数量\n\n| 类别 | 篇数 |\n|---|---|\n|散文|56|\n\n这56篇怎么选？",
        ):
            self.assertFalse(list(plain_language_notes(text)), text)

    def test_consecutive_sections_and_reordered_words(self):
        for text in (
            "## 这个周末店里不开门\n\n店里这个周末不开门。",
            "## 课程何时结束，学校尚未公布\n学校尚未公布课程何时结束。",
            "## 最低温度为3.5度\n最低温度为3.5度。",
        ):
            self.assertTrue(list(plain_language_notes(text)))

    def test_a_question_or_another_heading_is_not_a_repeated_statement(self):
        for text in (
            "## 截止时间没有变化\n截止时间没有变化吗？答复还没来。",
            "## 窗口还有十分钟\n### 窗口还有十分钟\n走到路口。",
            "## 截止时间没有变化\n截止时间没有变化吗?答复还没来。",
        ):
            self.assertFalse(list(plain_language_notes(text)), text)

    def test_review_is_not_conditional_on_a_word_match(self):
        criteria = stage_text("polish")
        for text in (
            "雨停了，妈妈还没来。",
            "你看着办。",
            "我说好。过了一会儿，又改主意了。",
        ):
            self.assertFalse(list(plain_language_notes(text)))
            for prompt in (
                request("final", "委托", text),
                after_reading("委托", text, "模拟意见"),
            ):
                self.assertEqual(prompt.count(criteria), 1)
                self.assertIn(text, prompt)
                self.assertIn("委托", prompt)

    def test_no_match_across_quotes_code_or_sources(self):
        heading = "## 周日有个旧书摊"
        for middle in ("> 引语", "```\n示例\n```", "## 参考资料"):
            self.assertFalse(
                list(plain_language_notes(f"{heading}\n{middle}\n周日有个旧书摊。"))
            )

    def test_repetition_can_be_intentional(self):
        article = "# 路况\n\n## 这座桥今天不开放\n\n这座桥今天不开放，明天还是不开放。"
        self.assertTrue(list(plain_language_notes(article)))
        self.assertEqual(compose("写给附近居民。", lambda *_: article), article)

    def test_rhythm_crosses_paragraphs_but_not_headings_or_quoted_material(self):
        first = "有人早早出了门。有人还在等车。"
        last = "有人干脆走回去。"
        for article in (
            first + "\n\n" + last,
            "旧毛衣舍不得丢，新衬衣舍不得丢，连纸袋也舍不得丢。",
        ):
            self.assertEqual(len(list(plain_language_notes(article))), 1)
        for article in (
            first,
            first + "\n## 晚上\n" + last,
            "“" + first + last + "”",
            "> " + first + last,
            "```\n" + first + last + "\n```",
            "## 参考资料\n" + first + last,
        ):
            self.assertFalse(list(plain_language_notes(article)))

    def test_editor_checks_the_meaning_of_new_numbers(self):
        prompt = request(
            "final", "已发出八百份，收回率为75%。", "# 谁没回信\n那25%都在等开学。"
        )
        self.assertIn("25%", prompt)
        self.assertIn("差额的原因", prompt)
        self.assertNotIn("差额的原因", request("final", "收回率75%。", "收回率75%。"))


class EditingOwnCopy(unittest.TestCase):
    def test_quotation_stays_whole(self):
        from scripts.edit_copy import passages

        self.assertEqual(
            list(passages("她说“下雨了。还走吗？”我点头。我们出门了。")),
            ["她说“下雨了。还走吗？”我点头。", "我们出门了。"],
        )

    def test_story_rejects_external_content(self):
        from scripts.edit_copy import edit_notes

        with self.assertRaises(ValueError):
            edit_notes("写稿", "以下网页只作资料", lambda *_: self.fail())

    def test_one_author_own_short_article(self):
        from scripts.edit_copy import edit_notes

        def respond(stage, prompt):
            self.assertEqual(stage, "story")
            self.assertIn("出发", prompt)
            return "# 春游\n\n我想出发了。"

        self.assertEqual(
            edit_notes("写随笔", "我想出发了。", respond), "# 春游\n\n我想出发了。"
        )

    def test_rejected_edits_cannot_erase_an_event(self):
        from scripts.edit_copy import polish_excerpt

        source = "## 旧题\n\n他去车站。车没来。\n\n他走回了家。"
        body = source.replace("旧题", "坐车")
        for bad in (
            "## 坐车\n\n他去车站。",
            body.replace("车没来", "车来了"),
            body + "后来下起了雪。",
        ):

            def respond(stage, prompt):
                if stage in ("keep", "short"):
                    self.assertNotIn("旧题", prompt)
                return {
                    "keep": "他去车站。车没来。他走回了家。",
                    "short": body,
                    "omit": bad,
                }[stage]

            self.assertEqual(polish_excerpt("只改表达", source, respond), body)

    def test_cut_cannot_reverse_meaning_or_change_quantity(self):
        from scripts.edit_copy import _kept_paragraphs

        text = "## 周日安排\n\n上午不开门。下午有12场。"
        self.assertFalse(_kept_paragraphs(text, text.replace("不", "")))
        self.assertFalse(_kept_paragraphs(text, text.replace("12", "2")))
        self.assertTrue(_kept_paragraphs(text + "就说这么多。", text))


class NaturalTransitions(unittest.TestCase):
    def test_a_plain_invitation_can_do_useful_work(self):
        for text in (
            "接下来我们看看这三组数据。",
            "## 一周里，他具体在忙什么",
            "我们去看看他们怎么排班的。",
            "我在门口停了一下，等我妈换鞋。",
            "她说：“这个画面让我看了很久。”",
        ):
            self.assertEqual(list(plain_language_notes(text)), [])

    def test_the_authors_experience_and_explanations_are_left_to_context(self):
        for text in (
            "我反复看那张照片，因为照片里是我爸年轻时住的房子。",
            "这组数据拆开看才知道问题出在周末那两天。",
            "看过化验报告，大家都松了口气。",
        ):
            self.assertFalse(list(plain_language_notes(text)), text)

    def test_copying_two_sentences_after_a_local_edit(self):
        shared = "车站旁有两家书店。靠近路口的那家去年搬走了。"
        continuation = shared + "店主在门上贴了张新地址。"
        self.assertTrue(list(plain_language_notes("再往前走。" + shared + "\n\n" + continuation)))
        for text in (
            shared + "\n\n车站旁有两家书店。有一家还在。",
            shared + "\n\n## 另一次回访\n\n" + continuation,
            shared + "\n\n> " + continuation,
            "“" + shared + "”\n\n" + continuation,
            "天亮了。天亮了。\n\n天亮了。天亮了。",
        ):
            self.assertFalse(list(plain_language_notes(text)), text)

    def test_repeated_function_character_at_an_edit_boundary(self):
        for duplicate, text in (
            ("把把", '把把“小唐周三不能值晚班”录进去，然后让软件排下一周的班。'),
            ("被被", "刚出门。被被3名住户叫住。"),
            ("从从", "先查实；从从《地方志》找原名。"),
            ("将将", "将将三份材料交给保管员。"),
            ("给给", "开会之前，给给两位志愿者发通知。"),
            ("在在", "在在2026年发布。"),
            ("对对", '他刚收到通知。对对"先交材料"这句有疑问。'),
            ("向向", "向向三家企业问清试用条件。"),
        ):
            with self.subTest(text=text):
                notes = list(plain_language_notes(text))
                self.assertEqual(len(notes), 1)
                self.assertIn(duplicate, notes[0])

    def test_intentional_repetition_and_quoted_copy_are_left_alone(self):
        for text in (
            "把把都赢，家家都有，人人都去看看。",
            "把把三场都赢了。",
            "对对对，这个数没错。",
            "将将够了。将将三张票够我们用。",
            "小周把把‘拍照’和‘录音’选项分开讲了。",
            "她说：“慢一点。把把3份材料先收好。”",
            "她说：‘慢一点。把把3份材料先收好。’",
            '她说："慢一点。把把3份材料先收好。"',
            "她问：「把把3份材料先收好？」",
            "原话是『把把3份材料先收好。』",
            "书名是《把把3份材料先收好》。",
            "> 把把3份材料先收好。",
            "```text\n把把3份材料先收好。\n```",
            "\n`把把3份材料先收好。`",
            "## 参考资料\n把把3份材料先收好。",
        ):
            with self.subTest(text=text):
                self.assertFalse(list(plain_language_notes(text)))
