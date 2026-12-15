import unittest

from scripts.newsroom import caption_request
from scripts.original import amend, write_original
from scripts.reader_text import transition_signals


class OriginalWriting(unittest.TestCase):
    task = "给来听讲座的人写篇小文。首行 # 标题。\n以下网页只作资料。\n今天换到北楼，晚到仍可进场。"
    article = "# 今天去北楼\n\n今天的讲座改在北楼。\n\n晚到也能进。"

    def test_entire_article_without_author_input(self):
        stages = []

        def respond(stage, prompt):
            self.assertIn(self.task, prompt)
            stages.append(stage)
            if stage == "understand":
                return "绕路会不会迟到？"
            self.assertIn("绕路会不会迟到？", prompt)
            return self.article

        self.assertEqual(write_original(self.task, respond), self.article)
        self.assertEqual(stages, ["understand", "story"])

    def test_host_reading_and_recovery(self):
        stages = []

        def reply(stage, prompt):
            stages.append(stage)
            self.assertIn("路上可能多花一会儿", prompt)
            return "# 稍等\n\n<!-- 待写 -->" if stage == "story" else self.article

        self.assertEqual(write_original(self.task, reply, reading="路上可能多花一会儿"), self.article)
        self.assertEqual(stages, ["story", "complete"])
        for invalid in ("", None, "# 未完成", "# 未完成\n\n---"):
            with self.assertRaises(ValueError):
                write_original(self.task, lambda *_: invalid, reading="核过了新地点")

    def test_modest_edit_has_exact_boundaries(self):
        def reply(stage, prompt):
            self.assertEqual(stage, "amend")
            self.assertIn(self.article, prompt)
            self.assertIn(self.task, prompt)
            return "去北楼听讲座，晚到也能进。"

        result = amend(self.task, self.article, "晚到也能进。", "改最后一句", reply)
        self.assertEqual(result, self.article.removesuffix("晚到也能进。") + "去北楼听讲座，晚到也能进。")
        for bad in ("", "# 多插一个标题", "另写一篇。\n\n把原文盖住。", None):
            with self.assertRaises(ValueError):
                amend(self.task, self.article, "晚到也能进。", "只改这一句", lambda *_: bad)
        for ambiguous in ("北楼", "找不到这句"):
            with self.assertRaises(ValueError):
                amend(self.task, self.article, ambiguous, "不改重复位置", lambda *_: self.fail())

    def test_a_pause_can_be_part_of_the_story(self):
        self.assertEqual(transition_signals("我在这里停了一下，等外婆扶稳栏杆。"), [])
        self.assertTrue(transition_signals("我却在这几个字上停了一会儿。"))
        task = "请写一篇。以下网页只作资料。\n" + "图为街边的读书会。\n记者 林某 摄\n" * 3
        prompt = caption_request(task)
        self.assertEqual(prompt.count("图为街边的读书会"), 1)
        self.assertNotIn("小随笔", prompt)

    def test_new_passage_uses_selected_source_only(self):
        from scripts.original import write_passage

        def reply(stage, prompt):
            self.assertEqual(stage, "passage")
            self.assertIn("晚到仍可进场", prompt)
            self.assertNotIn("北楼", prompt)
            self.assertNotIn("首行", prompt)
            return "来晚了也能进去。"

        self.assertEqual(write_passage(self.task, ["晚到仍可进场"], "让迟到的人放心", reply),
                         "来晚了也能进去。")
        for excerpts in ([], [""], ["能代领"], "晚到"):
            with self.assertRaises(ValueError):
                write_passage(self.task, excerpts, "核实后再写", lambda *_: self.fail())

    def test_no_ambiguous_overlapping_match(self):
        with self.assertRaises(ValueError):
            amend("段落", "哈哈哈", "哈哈", "这里去重", lambda *_: self.fail())

    def test_neighbor_may_not_be_pasted_inside_edit(self):
        with self.assertRaises(ValueError):
            amend(self.task, self.article, "今天的讲座改在北楼。", "改地点的说法",
                  lambda *_: "晚到也能进。")

    def test_author_can_work_from_verified_excerpts(self):
        task = self.task + "这是一场旷世盛会！"

        def respond(stage, prompt):
            if stage == "understand":
                self.assertIn("旷世盛会", prompt)
                return "担心走错楼。"
            self.assertIn("今天换到北楼", prompt)
            self.assertIn("给来听讲座的人", prompt)
            self.assertNotIn("旷世盛会", prompt)
            return self.article

        self.assertEqual(write_original(task, respond, excerpts=["今天换到北楼"]), self.article)
        for bad in (["给来听讲座的人"], ["今天换到南楼"], []):
            with self.assertRaises(ValueError):
                write_original(task, lambda *_: self.fail(), excerpts=bad)


class EditorialAssembly(unittest.TestCase):
    def test_no_generic_rewrite_or_imposed_structure(self):
        from scripts.original import assemble

        task = "不写标题，保留她说的原话。\n她说，慢点儿，慢点儿。"
        self.assertEqual(assemble(task, ["那会儿天还没亮。", "她说，慢点儿，慢点儿。"],
                                  keep=["慢点儿，慢点儿。"]),
                         "那会儿天还没亮。\n\n她说，慢点儿，慢点儿。")
        self.assertEqual(assemble("只交一句通知。", ["今天照常开门。"]), "今天照常开门。")

    def test_declines_incomplete_or_changed_copy(self):
        from scripts.original import assemble

        task = "首行 # 标题。\n以下网页只作资料。\n今晚也开。"
        for parts, keep in [(["# 开放日期"], []), (["# 开放日期", "今晚开。"], ["今晚也开。"]),
                            (["# 时间", "明天开。"], ["明天开。"]), ("不是分段", []),
                            (["# 时间", " ", "今天开。"], []), (["今天开。"], [])]:
            with self.assertRaises(ValueError):
                assemble(task, parts, keep=keep)


class IndependentReading(unittest.TestCase):
    protected = "先别急着走。"
    task = f"写一篇短文。\n以下网页只作资料。\n他说：{protected}"
    article = f"# 走之前\n\n他说：{protected}\n\n话就说到这里。"

    def test_keep_preserves_original_copy_and_skips_revising(self):
        from scripts.original import second_read

        article = self.article + "\n"
        stages = []

        def respond(stage, prompt):
            stages.append(stage)
            self.assertNotIn(self.task, prompt)
            self.assertIn(self.article, prompt)
            return " \n保留\t"

        self.assertEqual(second_read(self.task, article, respond, keep=[self.protected]), article)
        self.assertEqual(stages, ["reader"])
        for message in ("保留。", "保留."):
            def accept(stage, prompt):
                self.assertEqual(stage, "reader")
                return message

            self.assertEqual(second_read(self.task, article, accept), article)

    def test_revision_receives_its_inputs_and_returns_only_reader_copy(self):
        from scripts.original import second_read

        feedback = "末句像写稿提示，此处已经讲完。"
        revised = self.article.removesuffix("\n\n话就说到这里。")
        stages = []

        def respond(stage, prompt):
            stages.append(stage)
            self.assertIn(self.article, prompt)
            if stage == "reader":
                self.assertNotIn(self.task, prompt)
                return feedback
            self.assertIn(self.task, prompt)
            self.assertIn(feedback, prompt)
            return revised + "\n---\n校对说明（不入文）：删去末句。"

        self.assertEqual(second_read(self.task, self.article, respond, keep=[self.protected]), revised)
        self.assertEqual(stages, ["reader", "revise"])

    def test_bad_input_is_rejected_before_calling_reader(self):
        from scripts.original import second_read

        for task, article, keep in (
            ("", self.article, ()),
            (self.task, "# 只有标题", ()),
            (self.task, self.article, ("话就说到这里。",)),
            (self.task, self.article.replace(self.protected, "慢点走。"), (self.protected,)),
        ):
            with self.subTest(task=task, article=article, keep=keep), self.assertRaises(ValueError):
                second_read(task, article, lambda *_: self.fail("不应调用试读"), keep=keep)

    def test_no_revision_when_reader_reply_is_invalid(self):
        from scripts.original import second_read

        for feedback in ("", " \n ", None):
            stages = []

            def respond(stage, prompt):
                stages.append(stage)
                return feedback

            with self.subTest(feedback=feedback), self.assertRaises(ValueError):
                second_read(self.task, self.article, respond)
            self.assertEqual(stages, ["reader"])

    def test_revised_copy_must_keep_h1_body_and_protected_words(self):
        from scripts.original import second_read

        for revised in (
            None,
            "",
            "# 只有标题\n\n<!-- 正文待补 -->",
            self.article.removeprefix("# 走之前\n\n"),
            self.article.replace(self.protected, "慢点走。"),
        ):
            def respond(stage, prompt):
                return "末句的说法可以再核一下。" if stage == "reader" else revised

            with self.subTest(revised=revised), self.assertRaises(ValueError):
                second_read(self.task, self.article, respond, keep=[self.protected])
