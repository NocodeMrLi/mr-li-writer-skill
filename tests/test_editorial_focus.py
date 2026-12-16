import unittest
from scripts.editorial_focus import focus
from scripts.writer import draft_request


class EditorialFocusTests(unittest.TestCase):
    def test_no_forced_question(self):
        self.assertEqual(focus("小诗", "院子里开了一树花。"), "")

    def test_personal_experience_takes_precedence_over_incidental_price(self):
        clue = focus("整理我的口述", "我爸说今年每公斤的单价没变。")
        self.assertIn("讲述人", clue)
        self.assertNotIn("价目表", clue)

    def test_question_can_follow_evidence_across_topics(self):
        for item in ["毛线每公斤单价没变。", "按量计算本月寄件费。"]:
            self.assertIn("实际用了多少", draft_request("写给同事", item))
        self.assertIn("混在一起", focus("帮我改稿", "共用场地，租金如何分摊？"))

    def test_billing_does_not_borrow_the_example_scenario(self):
        prompt = draft_request("写一篇价格分析", "会员额度增加，单价不变。")
        self.assertNotIn("洗一件大衣", prompt)
        self.assertIn("实际用了多少", prompt)

    def test_only_verbatim_instruction_echo_is_removed(self):
        from scripts.editorial_focus import strip_echo
        hint = focus("办事提醒", "活动通知")
        article = "# 下周见\n\n周五不收书。" + hint
        self.assertEqual(strip_echo(article, hint, "周五不收书。"), "# 下周见\n\n周五不收书。")
        self.assertEqual(strip_echo(article, hint, article), article)
        self.assertEqual(strip_echo(article, hint, "", [hint]), article)

    def test_time_cost_and_benchmark_contexts(self):
        self.assertIn('赶上', focus('写提醒', '寄件截止改到下午四点。'))
        self.assertIn('利润', focus('经营分析', '本月卖了八箱货，银行每笔收手续费。'))
        self.assertIn('哪个环节', focus('使用建议', '新版测试了加载耗时，旧版插件暂不兼容。'))

    def test_coincidental_keywords_do_not_invent_a_reader_errand(self):
        for material in ("月球地下仍然可以发生类似的液态水活动。", "截至九月，设备管理功能升级，响应时间缩短。", "一周内了解球队的管理制度。", "工作室宣布正式发布新产品，时间暂定。"):
            with self.subTest(material=material):
                self.assertEqual(focus("写一篇新闻", material), "")
        self.assertIn("白跑", focus("写给家长", "周末参加活动，需现场报名。"))
        self.assertIn("当事人", focus("职场文章", "一周的工作时间有半天花在审核上。"))
