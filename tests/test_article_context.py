import unittest

from scripts.reader_text import plain_language_notes


class ContextTests(unittest.TestCase):
    def notes(self, text):
        return "\n".join(plain_language_notes(text))

    def test_estimate_becomes_promised_capacity(self):
        self.assertIn("限定", self.notes("预估算下来可接待850人。\n\n每月固定接待850人。"))
        self.assertNotIn("限定", self.notes("预计能接待850人。\n\n每月最多约为850人。"))
        self.assertNotIn("限定", self.notes("预计能接待850人。\n\n每月固定接待1850人。"))

    def test_invented_reaction_then_reversal(self):
        self.assertIn("反驳", self.notes("读到这你可能会想，现在搬家？\n其实不用。"))
        self.assertFalse(self.notes("她说：“读到这你可能会想，现在搬家？”其实不用。"))
        self.assertFalse(self.notes("我看完就想回趟家。其实外婆也在等我。"))

    def test_multiple_maps_not_a_single_ordered_procedure(self):
        self.assertIn("分类", self.notes("## 三组原则\n## 四道准备\n## 六件任务"))
        self.assertFalse(self.notes("## 搭帐篷三步\n第一步铺地垫\n第二步撑杆\n第三步收紧风绳"))

    def test_cross_section_list_keeps_its_own_purpose(self):
        start = "到站后领取号码，再核实姓名，最后签字确认。\n\n"
        check = "- 领取号码\n- 核实姓名\n- 签字确认"
        self.assertIn("清单", self.notes(start + check))
        self.assertFalse(self.notes(check))
        self.assertFalse(self.notes(start + check.replace("签字确认", "带好原件")))
        self.assertFalse(self.notes("> " + start + check))
        self.assertFalse(self.notes("~~~\n" + start + check + "\n~~~"))

    def test_cross_topic_structure_without_shared_phrases(self):
        from scripts.lint_article import recurring_outline

        a = "来不及搬家？\n## 第一步 拆箱\n## 第二步 贴标签\n## 第三步 叫车\n- 箱子\n- 胶带\n- 车"
        b = "出门别急。\n雨季一、挑鞋\n雨季二、检查雨伞\n雨季三、查看天气\n- 鞋\n- 伞\n- 帽"
        self.assertTrue(recurring_outline(a))
        self.assertTrue(recurring_outline(b))
        self.assertFalse(recurring_outline(b.replace("出门别急", "下雨了")))
        self.assertFalse(recurring_outline(a.replace("第三步", "第一步")))
        self.assertFalse(recurring_outline("~~~\n" + a + "\n~~~"))


class EditingTests(unittest.TestCase):
    task = "写一篇文章。预计能接待850人。她说，慢点儿。"
    article = "# 出门\n\n预计能接待850人。每月固定接待850人。\n\n她说，慢点儿。"

    def test_audit_sees_source_and_prose(self):
        from scripts.original import review_draft
        seen = []
        def reply(stage, prompt):
            self.assertIn(self.task, prompt)
            self.assertIn(self.article, prompt)
            seen.append(stage)
            if stage == "audit":
                self.assertIn("带有限定", prompt)
                return "没有每月的依据"
            return self.article.replace("每月固定接待850人。", "")
        edited = review_draft(self.task, self.article, reply, keep=["慢点儿"])
        self.assertNotIn("固定", edited)
        self.assertEqual(seen, ["audit", "edit"])

    def test_review_without_flags_and_failure(self):
        from scripts.original import review_draft
        text = "# 出门\n\n她说，慢点儿。"
        self.assertEqual(review_draft(self.task, text, lambda *_: "保留"), text)
        for value in ["", None, "# 空标题", "少了标题。", "# 出门\n\n只留这个。"]:
            with self.assertRaises(ValueError):
                review_draft(self.task, text, lambda stage, _: "再看" if stage == "audit" else value,
                             keep=["慢点儿"])

    def test_pure_cut_keeps_paragraphs(self):
        from scripts.original import select_copy
        result = select_copy(self.task, self.article, lambda *_: "[3]", keep=["慢点儿"])
        self.assertEqual(result, self.article.replace("每月固定接待850人。", ""))
        self.assertEqual(select_copy(self.task, self.article, lambda *_: "[]"), self.article)

    def test_bad_cut_never_returns_broken_copy(self):
        from scripts.original import select_copy
        for value in ["[true]", "[0]", "[1]", "[4]", "[99]", "null", "加上一句", "[2,3,4]"]:
            with self.assertRaises(ValueError):
                select_copy(self.task, self.article, lambda *_: value, keep=["慢点儿"])
        with self.assertRaises(ValueError):
            select_copy(self.task, self.article + "\n- 项目", lambda *_: "[]")

    def test_read_against_source(self):
        from scripts.reader_text import source_notes
        source = "试点时送到了家。回来以后我每晚都看配送时间。"
        notes = list(source_notes(source, "# 只需要等\n小陈说：“送到楼门口就行。”\n以后都会送到家。"))
        self.assertEqual(len(notes), 4)
        self.assertEqual(list(source_notes(source, "# 试点\n" + source)), [])

    def test_oral_layout_preserves_the_whole_account(self):
        from scripts.original import layout_spoken
        oral = "出发时我没带伞。回来以后，每次都带了。"
        task = "写一篇文章。\n" + oral
        title = "# 带伞\n\n"
        separate = title + oral.replace("。回", "。\n\n回")
        self.assertEqual(layout_spoken(task, oral, separate), separate)
        for body in ("出发时我没带伞。", oral + "后来我又忘了。", oral.replace("没", ""),
                     oral.replace("。", "？"), oral[::-1]):
            self.assertEqual(layout_spoken(task, oral, title + body), title + oral)
        with self.assertRaises(ValueError):
            layout_spoken(task, "另一段话。", separate)

    def test_reused_reporting_not_block_quotes(self):
        from scripts.reader_text import source_notes
        story = "山脚下的邮局还留着当年用的邮戳。" * 6
        self.assertIn("长段", "".join(source_notes(story, "# 山下\n" + story)))
        self.assertFalse(list(source_notes(story, "# 山下\n> " + story)))
        self.assertFalse(list(source_notes(story, "# 山下\n“" + story + "”")))

    def test_headline_and_language_against_source(self):
        from scripts.reader_text import source_notes
        source = "活动暂定于 6 月 8 日。"
        notes = list(source_notes(source, "# 活动定了6月8日\n大家 almost 到齐了。"))
        self.assertEqual(len(notes), 2)
        self.assertFalse(list(source_notes(source, "# 活动暂定6月8日\n大家到齐了。")))
        self.assertFalse(list(source_notes("请解释 token。", "# 说明\n这些 token 怎样算？")))
