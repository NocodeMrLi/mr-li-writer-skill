import unittest

from scripts.story_check import _line_edit


class IndependentProseTests(unittest.TestCase):
    text = '# 阅览室\n\n这句话值得多说两句。\n\n馆长说“别跑”。\n\n' + '下午关门。' * 100

    def test_an_aside_does_not_let_the_editor_erase_the_observation_next_to_it(self):
        aside = "这件事值得琢磨。"
        voice = "车开过来那几秒，两个人得把意思对上。"
        draft = self.text.replace("这句话值得多说两句。", aside + voice)
        for proposal in ("删除此段", "乘客要和司机沟通。", aside):
            with self.subTest(proposal=proposal):
                self.assertEqual(_line_edit(draft, "", lambda *_: "〔2〕" + proposal), draft)
        self.assertEqual(_line_edit(draft, "", lambda *_: "〔2〕" + voice),
                         draft.replace(aside, ""))

    def test_focus_can_cross_sentences_but_cannot_drop_a_repeated_reply(self):
        import json
        voice = "带了带了。"
        aside = "这点应该明白。显然，道理很简单。"
        draft = self.text.replace("这句话值得多说两句。", voice + aside + voice)
        review = json.dumps([{"稿中原句": "应该明白。显然"}])
        def revise(text):
            return _line_edit(draft, "", lambda *_: "〔2〕" + text, review=review)
        self.assertEqual(revise(voice), draft)
        self.assertEqual(revise(voice * 2), draft.replace(aside, ""))

    def test_valid_edit_survives_unrelated_unsafe_claim(self):
        for reply in ('〔2〕删除此段\n〔3〕共有五百人。',
                      '[{"line":2,"new":""},{"line":3,"new":"共有五百人。"}]'):
            result = _line_edit(self.text, '', lambda *_: reply)
            self.assertNotIn('值得', result)
            self.assertIn('馆长说“别跑”。', result)
            self.assertNotIn('五百人', result)

    def test_quotes_and_duplicate_ids(self):
        reply = '〔2〕不要。\n〔2〕换掉。\n〔3〕馆长说了"别跑"。'
        self.assertEqual(_line_edit(self.text, '', lambda *_: reply),
                         self.text.replace('馆长说', '馆长说了'))

    def test_partial_and_ambiguous_lines_do_not_delete(self):
        for reply in ('〔2〕', '〔2〕〔3〕删除此段', '〔3〕馆长说“请进”。', 'KEEP'):
            self.assertEqual(_line_edit(self.text, '', lambda *_: reply), self.text)

    def test_control_messages_never_become_copy(self):
        for marker in ("〔2〕保留", '[{"line":2,"action":"keep","new":"别改"}]',
                       '[{"line":2,"action":"delete","new":"删除理由"}]',
                       '[{"line":2,"action":"replace","new":""}]'):
            self.assertEqual(_line_edit(self.text, "", lambda *_: marker), self.text)
        reply = '[{"line":2,"action":"delete"},{"line":1,"action":"replace","new":"# 看书"}]'
        self.assertEqual(_line_edit(self.text, "", lambda *_: reply),
                         self.text.replace("这句话值得多说两句。\n\n", "").replace("阅览室", "看书"))

    def test_reader_feedback_follows_surviving_text_only(self):
        import json
        article = self.text.replace("这句话值得多说两句。", "雨停了。")
        review = json.dumps([{"稿中原句": "雨停了。", "少了它的影响": "交代天气"},
                             {"稿中原句": "先前的话", "读者理解": "过期反馈"}])
        prompts = []
        def respond(stage, prompt):
            prompts.append(prompt)
            return '[{"line":3,"action":"delete"}]'
        self.assertEqual(_line_edit(article, "", respond, review=review), article)
        self.assertIn("交代天气", prompts[0])
        self.assertNotIn("过期反馈", prompts[0])

    def test_borrowed_voice_is_a_question_not_a_deletion(self):
        from scripts.story_check import _borrowed_voice
        source = "山间的路一直通向远方\n愿我们每一个人都能抵达心中的港湾"
        text = source.replace("\n", "，") + "。"
        self.assertTrue(list(_borrowed_voice(source, text)))
        self.assertFalse(list(_borrowed_voice(source, "他写道：“" + text + "”")))
        self.assertFalse(list(_borrowed_voice(source, "> " + text)))
        self.assertFalse(list(_borrowed_voice(source, "山间一条小路通向港口。")))

    def test_earlier_meaning_must_come_from_before_the_real_passage(self):
        import json
        from scripts.story_check import _reading_feedback
        title = "# 这次出门不用再绕路"
        span = "巷子终于通了。"
        text = title + "\n\n" + "下午关门。" * 100 + "\n\n" + span + "\n\n周末见。"
        for earlier in (title, "周末见。", "下午关门。", "别人说的", None):
            report = json.dumps({"passages":[{"span":span,"meaning":"道路通行",
                              "effect":"看上文有没有交代", "earlier":earlier}]})
            review = _reading_feedback(text, report)
            self.assertEqual("前文原句" in json.loads(review)[0], earlier == title)
            prompts = []
            for draft in (text, text.replace(title, "# 周日出门")):
                _line_edit(draft, "", lambda _, p: prompts.append(p) or "[]", review=review)
            self.assertEqual("前文原句" in prompts[0], earlier == title)
            self.assertNotIn("前文原句", prompts[1])
