import unittest

from scripts.story_research import research


class SyndicationTests(unittest.TestCase):
    def test_exact_reprints_do_not_outweigh_original_evidence(self):
        report = "https://a.test\n消息\n当天开放。"
        pages = [("https://b.test", "消息\n当天开放。"),
                 ("https://c.test", "公告\n周末预约。"),
                 ("https://d.test", " 公告\n周末预约。 "),
                 ("https://e.test", "更新\n周末无需预约。")]
        result = research("写一篇文章", report, lambda *_: '["开放 公告 周末预约"]', lambda _: pages)
        self.assertEqual(result, report + "\nhttps://c.test\n公告\n周末预约。\nhttps://e.test\n更新\n周末无需预约。")


class RefitEvidenceTests(unittest.TestCase):
    def test_change_of_question_keeps_primary_and_drops_unrelated_report(self):
        import json
        from scripts.story_research import evidence_packet, reconsider
        source = "https://a.test\n演出改到周末。\nhttps://b.test\n去年票房翻番。\nhttps://c.test\n赠票须另行登记。"
        raw = json.dumps({"intent": "三场吗？", "lines": [2, 4, 6],
                          "anchors": [{"line": n, "text": v, "key": True}
                                      for n, v in [(2, "周末"), (4, "票房"), (6, "登记")]]})
        def run(lines):
            def respond(stage, prompt):
                if stage == "reconsider":
                    return raw
                self.assertIn("〔6〕赠票须另行登记。", prompt)
                return json.dumps({"intent": "拿赠票还得办什么手续？", "lines": lines,
                                   "anchors": [{"line": 6, "text": "冒领"}]})
            return reconsider("写文章", source, raw, respond)
        pointers, question = run([2, 6])
        self.assertEqual(question, "拿赠票还得办什么手续？")
        self.assertEqual(evidence_packet(source, pointers), "演出改到周末。\n\n赠票须另行登记。")
        for bad in ([True], [6, 999], [1], ["2"], [], None):
            self.assertFalse(run(bad)[1])

    def test_unicode_number_properties_are_not_a_word_segmenter(self):
        from scripts.story_research import _question
        for q in ("观众能参与些什么？", "陆地上怎么训练？", "队伍为什么散了？", "陌生人怎么报名？"):
            self.assertEqual(_question(q), q)
        for q in ("伍佰元够吗？", "参拾户参加了吗？", "两个人可以一起进吗？", "陆人都来了吗？"):
            self.assertFalse(_question(q))

    def test_narrow_selection_keeps_qualifying_fact_on_same_page(self):
        from scripts.story_research import evidence_packet, reconsider
        import json
        source = "https://a.test\n巡展持续整个暑假。\n各站停留时间不同。\n另有电影节。"
        raw = json.dumps({"intent": "全程两个月吗？", "lines": [2, 3, 4],
                          "anchors": [{"line": n, "text": v, "key": n != 4}
                                      for n, v in [(2, "巡展"), (3, "各站"), (4, "电影节")]]})
        reply = json.dumps({"intent": "每站能看多久？", "lines": [3]})
        pointers, _ = reconsider("写文章", source, raw, lambda stage, _: raw if stage == "reconsider" else reply)
        self.assertEqual(evidence_packet(source, pointers), "巡展持续整个暑假。\n各站停留时间不同。")
