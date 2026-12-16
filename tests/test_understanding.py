import json
import unittest
from scripts.story_research import reconsider, evidence_packet
from scripts.writer import draft_request


class UnderstandingTests(unittest.TestCase):
    source = "https://example.org/t\n夜班车只在周末开行。\n周一到周五照旧。"
    brief = "根据新闻写一篇公众号文章"
    answer = "平时加班晚的人还是得想别的办法回家。"

    def run_pitch(self, view):
        def respond(stage, prompt):
            if stage == "refocus":
                self.assertNotIn("谁能赶上", prompt)
                return "{}"
            self.assertEqual(stage, "reconsider")
            self.assertIn("understanding", prompt)
            return json.dumps(dict(lines=[2], anchors=[dict(line=2,text="只在周末开行")],
                                   intent="谁能赶上夜班车？", understanding=view))
        pointers, idea = reconsider(self.brief, self.source, '{"intent":"旧想法"}', respond)
        evidence = evidence_packet(self.source, pointers)
        self.assertNotIn(self.answer, evidence)
        return draft_request(self.brief, self.source, pointers, intent=idea)

    def test_interpretation_reaches_author_separately_from_evidence(self):
        prompt = self.run_pitch(dict(answer=self.answer, basis=["只在周末开行"]))
        self.assertIn(self.answer, prompt)
        self.assertNotIn("旧想法", prompt)
        self.assertNotIn("谁能赶上", prompt)

    def test_no_unselected_or_made_up_basis(self):
        for basis in ([], ["周一到周五照旧"], ["周末照常停运"], ["只在周末开行", None]):
            prompt = self.run_pitch(dict(answer=self.answer, basis=basis))
            self.assertNotIn(self.answer, prompt)
            self.assertNotIn("谁能赶上", prompt)

    def test_numbered_basis_is_resolved_from_selected_material(self):
        self.assertIn(self.answer, self.run_pitch(dict(answer=self.answer, basis=[2])))
        for forged in ([3], [True], [2, 999], ["2"]):
            self.assertNotIn(self.answer, self.run_pitch(dict(answer=self.answer, basis=forged)))

    def test_punctuation_cannot_change_the_original_or_break_a_valid_pointer(self):
        from scripts.story_research import evidence_packet
        text = "https://example.org/t\n这次增加了“慢车”选项。"
        reading = json.dumps({"lines":[2], "anchors":[{"line":2, "text":'增加了"慢车"选项'}]}, ensure_ascii=False)
        self.assertEqual(evidence_packet(text, reading), "这次增加了“慢车”选项。")
        self.assertFalse(evidence_packet(text, reading.replace("慢车", "快车")))

    def test_reverse_read_is_a_preview_only(self):
        from scripts.story_check import _reading_feedback
        text = "去时下雨。天有不测风云。回家刚好放晴。"
        review = json.dumps({"passages":[{"span":s, "meaning":"天气变了", "effect":"无损"}
                                        for s in ("天有不测风云。", "原文没有这句", "。")]})
        result = json.loads(_reading_feedback(text, review))
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["跳过后连读"], "去时下雨。回家刚好放晴。")

    def test_author_instructions_are_not_a_closing_sentence(self):
        from scripts.writer import _without_instruction_echo
        phrase = "不要在文末另加说明"
        prompt = "资料\n\n" + phrase + "。"
        body = "# 记事\n\n那天刚好下雨。"
        draft = body + phrase + "。"
        self.assertEqual(_without_instruction_echo(draft, prompt, "", ""), body)
        for source, brief in [(phrase, ""), ("", phrase)]:
            self.assertEqual(_without_instruction_echo(draft, prompt, source, brief), draft)

    def test_intervening_selected_context_survives_a_misquoted_anchor(self):
        source = "https://example.org\n第一天放晴。\n船上只有两个人。\n当天返回。"
        anchors = [{"line":2,"text":"放晴"},{"line":3,"text":"根本没发生"},{"line":4,"text":"返回"}]
        packet = evidence_packet(source, json.dumps({"lines":[2,3,4],"anchors":anchors}))
        self.assertIn("船上只有两个人。", packet)
        self.assertNotIn("根本没发生", packet)

    def test_caption_keeps_subject_and_filing_city_is_distinguished(self):
        source = "https://example.org\n新华社甲市五月8日电乙市举办展览。\n周一，学生来到展馆。墙上挂着一幅画。记者 李某 摄"
        selection = json.dumps({"lines":[2,3],"anchors":[{"line":2,"text":"乙市举办"},{"line":3,"text":"墙上挂着"}]})
        prompt = draft_request(self.brief, source, selection)
        self.assertIn("学生来到展馆。墙上挂着", prompt)
        self.assertIn("发稿信息", prompt)
        self.assertIn("乙市举办展览", prompt)

    def test_refocus_keeps_original_example_and_the_sequence_it_explains(self):
        src = "https://example.org\n工厂重开。\n机床到厂。师傅教徒弟。终于出货。\n第一批交付。"
        data = dict(lines=[2,3,4], anchors=[dict(line=n,text=t) for n,t in
                    [(2,"工厂重开"), (3,"终于出货"), (4,"第一批交付")]],
                    intent="凭什么这么快？", understanding=dict(answer=self.answer,basis=[99]))
        retry = dict(intent="开工后做了什么？",lines=[2,4])
        replies = iter([data,retry])
        pointers, idea = reconsider(self.brief, src, '{"intent":"开工"}',
                                   lambda *_: json.dumps(next(replies)))
        self.assertIn("机床到厂。师傅教徒弟。终于出货。", evidence_packet(src, pointers))
        self.assertNotIn("这么快", str(idea))

    def test_reviewed_focus_replaces_old_highlights_even_for_partial_quotes(self):
        reading = json.dumps(dict(lines=[2, 3], anchors=[
            dict(line=2, text="周末开行", key=True),
            dict(line=3, text="周一到周五")]))
        view = dict(answer=self.answer, basis=["周一到周五"])
        prompt = draft_request(self.brief, self.source, reading, intent=view)
        self.assertIn("◆ 周一到周五照旧。", prompt)
        self.assertNotIn("◆ 夜班车", prompt)
        self.assertIn("夜班车只在周末开行。", prompt)

    def test_untraceable_take_is_not_handed_to_author_as_a_lead(self):
        view = dict(answer="客流太少所以平时不开车。", basis=["空座太多"])
        prompt = draft_request(self.brief, self.source, intent=view)
        self.assertNotIn(view["answer"], prompt)
        self.assertIn("夜班车只在周末开行", prompt)

    def test_counterexample_is_visible_as_source_and_not_invented(self):
        src = "https://example.org/n\n新馆晚上也能借书。\n周三晚上只还不借。"
        data = dict(lines=[2, 3], anchors=[dict(line=2,text="新馆晚上"), dict(line=3,text="只还不借")])
        for exception in (3, 2, 9, "周三全馆闭馆", False):
            data["understanding"] = dict(answer="下班后也能借书，得看哪一天。", basis=[2], qualify=exception)
            pointers, view = reconsider(self.brief, src, '{"intent":"夜间借书"}',
                                       lambda *_: json.dumps(data))
            prompt = draft_request(self.brief, src, pointers, intent=view)
            self.assertIn("◆ 新馆晚上也能借书。", prompt)
            self.assertEqual("◇ 周三晚上只还不借。" in prompt, exception == 3)
            self.assertNotIn("周三全馆闭馆", prompt)
            self.assertEqual(prompt.count("周三晚上只还不借。"), 1)

    def test_malformed_review_cannot_narrow_away_primary_conditions(self):
        src = "https://example.org/n\n仅东院对外开放。\n旧办法需要排队。\n手机可以预约。"
        data = dict(lines=[2, 3, 4], anchors=[dict(line=n, text=t) for n,t in
                    [(2,"仅东院对外"),(3,"旧办法需"),(4,"手机可以")]],
                    understanding="都可以预约", basis=[4], qualify=[2])
        retry = dict(intent="怎么预约？", lines=[4])
        replies = iter([data, retry])
        pointers, idea = reconsider(self.brief, src, '{"intent":"猜测"}',
                                   lambda *_: json.dumps(next(replies)))
        self.assertIn("仅东院对外开放。", evidence_packet(src, pointers))
        self.assertNotIn("都可以预约", str(idea))
