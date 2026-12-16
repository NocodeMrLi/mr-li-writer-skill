import unittest
from unittest.mock import Mock
from scripts.writer import compose
from scripts.final_read import proofread, reading_flags


class FinalReadTests(unittest.TestCase):
    source = "西厂收了三百箱苹果。"
    article = "# 到货\n\n先说水果。苹果到了。\n\n再说天气。下雨了。\n\n最后说车。货车走了。"

    def test_end_to_end_editor_catches_parade_of_labels(self):
        reply = Mock(side_effect=[self.article, '[]', 'OK',
                                  '[{"old":"先说水果。","new":""}]'])
        result = compose("写个短文", self.source, reply, pre_read=False)
        self.assertEqual(result, self.article.replace("先说水果。", ""))
        self.assertEqual(reply.call_args.args[0], 'proof')
        self.assertIn("再说天气", reply.call_args.args[1])

    def test_ordered_instructions_are_not_deleted(self):
        self.assertTrue(list(reading_flags(self.source, self.article)))
        self.assertEqual(proofread("讲操作顺序", self.source, self.article, lambda *_: '[]'), self.article)

    def test_protect_editorial_copy(self):
        bad = '[{"old":"苹果到了。","new":"苹果到了30个。"}]'
        retry = Mock(side_effect=[bad, '[]'])
        self.assertEqual(proofread("介绍", self.source, self.article, retry), self.article)
        self.assertEqual(retry.call_args.args[0], 'proof-retry')
        with self.assertRaises(ValueError):
            proofread("介绍", self.source, self.article, lambda *_: bad)

    def test_no_new_details_in_story(self):
        story = "我去了。再说下雨。雨停了。最后说车。我坐车回家了。"
        reply = Mock(return_value='{"title":"我坐车回家了","breaks":[1,3]}')
        compose("帮我把口述整理一下", story, reply)
        self.assertEqual(reply.call_count, 1)

    def test_removing_attribution_cannot_create_exclusive_claim(self):
        source = '大厅没有公布开放时间。'
        article = '# 参观\n\n资料里只有大厅没有公布开放时间这一条。'
        bad = '[{"old":"资料里只有大厅没有公布开放时间这一条。","new":"只有大厅没有公布开放时间。"}]'
        better = '[{"old":"资料里只有大厅没有公布开放时间这一条。","new":"大厅没有公布开放时间。"}]'
        reply = Mock(side_effect=[bad, better])
        self.assertEqual(proofread("写给游客", source, article, reply), '# 参观\n\n'+source)

    def test_exact_restoration_requires_a_complete_sentence(self):
        correction = '[{"old":"300元","new":"30元"}]'
        article = '# 费用\n\n运费是300元。'
        self.assertEqual(proofread("核对", "运费是30元。", article, lambda *_: correction),
                         '# 费用\n\n运费是30元。')
        for source in ['餐费是30元。','如果使用会员券，运费是30元。']:
            with self.assertRaises(ValueError):
                proofread("核对", source, article, lambda *_: correction)
        with self.assertRaises(ValueError):
            proofread("核对", "运费是30元。", article, lambda *_: correction, keep=['300元'])

    def test_explicit_maximum_routes_to_revision(self):
        article = '# 到货\n\n'+('苹果已经到了。'*10)
        short = '# 到货\n\n苹果已经到了。'
        def respond(stage, prompt):
            if stage == 'revise':
                self.assertIn('最多允许30字', prompt)
                return short
            return {'draft': article, 'edit':'[]', 'check':'OK', 'proof':'[]'}[stage]
        self.assertEqual(compose("写30字以内", self.source, respond, pre_read=False), short)

    def test_relative_reference_is_not_an_extra_count(self):
        article = '# 费用\n\n收款没变。'
        edited = '[{"old":"收款没变。","new":"收款和前一次一样。"}]'
        self.assertIn('前一次', proofread('比较', '两天收款一样。', article, lambda *_: edited))
        with self.assertRaises(ValueError):
            proofread('比较', '收款没变。', article, lambda *_: edited.replace('和前一次一样','多了一次'))

    def test_editor_sees_both_empty_intro_and_false_grouping(self):
        article = "# 开放日\n\n先聊大家最关心的：要不要预约。还有三个数字要记住。"
        notes = list(reading_flags("", article))
        self.assertTrue(any("先聊大家最关心的" in n for n in notes))
        self.assertTrue(any("三个数字" in n for n in notes))
        self.assertFalse(any("三个数字" in n for n in reading_flags("她说：“还有三个数字要记住。”", "她说：“还有三个数字要记住。”")))

    def test_partial_deletion_must_not_erase_a_qualification(self):
        for word in ("可能", "不一定", "暂时", "不", "未必"):
            article = "# 借书\n\n周日" + word + "开放。"
            bad = '[{"old":"' + word + '","new":""}]'
            retry = Mock(side_effect=[bad, "[]"])
            self.assertEqual(proofread("说明", "开放时间尚未确定。", article, retry), article)
            self.assertEqual(retry.call_args.args[0], "proof-retry")

    def test_correcting_a_qualification_or_deleting_a_complete_guess(self):
        article = "# 借书\n\n周日可能开放。周六开门。"
        for old in ["可能", "周日可能开放。"]:
            edit = '[{"old":"' + old + '","new":""}]'
            self.assertEqual(proofread("说明", "周日开放。周六开门。", article, lambda *_: edit),
                             article.replace(old, ""))

    def test_scope_protection_applies_to_whole_sentences_too(self):
        article = '# 开放日\n\n周日不开放。'
        correction = '[{"old":"周日不开放。","new":"周日开放。"}]'
        retry = Mock(side_effect=[correction, '[]'])
        self.assertEqual(proofread("简介", "周日不开放。", article, retry, audit="核对"), article)
        self.assertEqual(retry.call_args.args[0], 'news-retry')
        self.assertEqual(proofread("简介", "周日开放。", article, lambda *_: correction),
                         '# 开放日\n\n周日开放。')
