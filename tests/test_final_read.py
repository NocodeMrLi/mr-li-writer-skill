import json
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

    def test_disputed_claim_is_not_a_finding(self):
        from scripts.final_read import _check_news_outcomes
        source = "画家称作品遭擅自复制，已立案。另案法院认定商家侵权。"
        draft = "# 画家作品疑遭擅自复制"
        with self.assertRaisesRegex(ValueError, "定论"):
            _check_news_outcomes(source, draft, "# 画家作品被擅自复制")
        _check_news_outcomes(source, draft, "# 画家称作品遭擅自复制")
        _check_news_outcomes(source, draft, "# 画家提起诉讼")

    def test_keep_named_subject_when_reader_suggests_ambiguous_pronoun(self):
        from scripts.final_read import _line_edits
        copy = "# 张晓得奖了\n\n李明排名第五。这是张晓今年第二次得奖。\n\n他笑了。"
        rows = [{"line": 3, "new": "李明排名第五。这是他今年第二次得奖。"},
                {"line": 5, "new": "张晓笑了。"}]
        self.assertEqual(_line_edits(rows, copy), [{"old": "他笑了。", "new": "张晓笑了。"}])
        rows[0]["new"] = "李明排名第五。张晓今年第二次得奖。"
        self.assertEqual(len(_line_edits(rows, copy)), 2)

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

    def test_news_retry_removes_claim_instead_of_replacing_it(self):
        source = "陈老师在社区教了超过12年书法。她会现场写一遍，带大家领略书法的魅力。"
        title = "# 陈老师在社区教了12年书法"
        action = "她会现场写一遍"
        sentence = action + "，让学员练熟笔画。"
        article = f"{title}\n\n陈老师在社区教书法。\n\n{sentence}"

        def proposed(tail):
            return json.dumps([
                {"old": title, "new": title.replace("12年", "超过12年")},
                {"old": sentence, "new": action + tail},
            ])

        reply = Mock(side_effect=[
            proposed("，带大家领略书法的魅力。"),
            proposed("，让学员学会笔画。"),
            json.dumps([{"line": 1, "new": title.replace("12年", "超过12年")},
                        {"line": 5, "new": action + "。"}]),
        ])
        expected = article.replace("12年", "超过12年").replace(sentence, action + "。")
        self.assertEqual(proofread("写短文", source, article, reply, audit="核对年数和成效"), expected)
        self.assertEqual([call.args[0] for call in reply.call_args_list],
                         ["news-edit", "news-retry", "news-lines"])
        for call in reply.call_args_list:
            self.assertIn("保留动作，删掉多出来的部分", call.args[1])

    def test_one_bad_line_is_repaired_before_atomic_validation(self):
        article = "# 开门啦\n\n周末开门，大家都开心。\n\n门票20元。"
        rows = json.dumps([{"line": 1, "new": "# 周末开放"},
                           {"line": 3, "new": "周末开门，门票20元。"}])
        def response(line):
            return Mock(side_effect=["{}", "{}", rows, line])
        source = "周末开门。门票20元。"
        calls = response("周末开门。")
        self.assertEqual(proofread("短讯", source, article, calls, audit="核实"),
                         "# 周末开放\n\n周末开门。\n\n门票20元。")
        self.assertEqual(calls.call_args.args[0], "news-line-fix")
        for reply in ("周末开门，门票20元。", "[]", "周六\n开门", ""):
            with self.assertRaises(ValueError):
                proofread("短讯", source, article, response(reply), audit="核实")

    def test_last_resort_preserves_original_quote_marks(self):
        article = '# 展览\n\n画展“回家”明天开幕。'
        def respond(new):
            return Mock(side_effect=['{}', '{}', json.dumps([{"line":3, "new":new}])])
        self.assertEqual(proofread("新闻", "画展“回家”开幕。", article,
                                   respond('画展"回家"开幕。'), audit="核实日期"),
                         article.replace("明天", ""))
        with self.assertRaises(ValueError):
            proofread("新闻", "画展“回家”开幕。", article,
                      respond('画展"到家"开幕。'), audit="核实日期")

    def test_script_conversion_does_not_invent_an_effect(self):
        from scripts.final_read import _check_news_outcomes
        _check_news_outcomes("課程讓學員掌握了流程。", "培训结束。",
                             "课程让学员掌握了流程。")
        with self.assertRaises(ValueError):
            _check_news_outcomes("计划开展培训，让学员掌握流程。", "培训结束。",
                                 "培训让学员掌握流程。")

    def test_news_correction_can_add_an_observed_outcome(self):
        article = "# 安全演练\n\n演练结束后，学员回答了问题。"
        new = "演练让学员记住撤离顺序。"
        reply = json.dumps([{"old": "演练结束后，学员回答了问题。", "new": new}])
        source = "测验确认，演练让学员记住撤离顺序。"
        self.assertEqual(proofread("报道", source, article, lambda *_: reply, audit="更正测验结果"),
                         "# 安全演练\n\n" + new)
        with self.assertRaises(ValueError):
            invalid = Mock(side_effect=[reply, reply, json.dumps([{"line": 3, "new": new}])])
            proofread("报道", "组织者希望演练让学员记住撤离顺序。", article, invalid, audit="核对效果")
