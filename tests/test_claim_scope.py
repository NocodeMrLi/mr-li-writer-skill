import unittest

from scripts.story_check import _inspect, _reader_risks, _line_edit


class ClaimScopeTests(unittest.TestCase):
    def test_reader_can_act_on_an_invented_benefit(self):
        source = "多地巡演持续一个月。"
        article = "# 戏班来了\n演员会在这里待上一个月。大家不必提前订座。"
        prompt = _inspect("写文章", source, article)
        self.assertIn("单个地点", prompt)
        self.assertIn("哪条原文支持", prompt)
        self.assertFalse(list(_reader_risks(article, article)))

    def test_editors_see_the_actual_transition_without_forced_replacement(self):
        article = "# 考试\n" + "不难。\n" * 120 + "这道题背后藏着什么？\n我试着重算了一遍。"
        prompts = []
        def respond(stage, prompt):
            prompts.append(prompt)
            return "KEEP"
        self.assertEqual(article, _line_edit(article, "", respond))
        self.assertIn("这道题背后藏着什么？", prompts[0])
        self.assertIn("〔123〕我试着重算了一遍。", prompts[0])
        self.assertNotIn("〔2〕", prompts[0])

    def test_two_distinct_details_trigger_review_without_editing_a_callback(self):
        from scripts.story_check import _scene_echoes
        source = "志愿者向候车大厅的旅客发放手绘地图。"
        draft = "# 回家\n志愿者笑着递上手绘地图。\n路远。\n手绘地图背面有志愿者的电话。"
        echoes = list(_scene_echoes(source, draft))
        self.assertEqual(len(echoes), 1)
        self.assertIn("第2与第4", echoes[0])
        self.assertIn("有意呼应就保留", echoes[0])
        self.assertFalse(list(_scene_echoes(source, draft.replace("志愿者", "人"))))
        self.assertFalse(list(_scene_echoes(source, draft.replace("路远。\n", ""))))

    def test_context_and_hidden_lines_cannot_be_rewritten_by_local_editor(self):
        text = "# 开放日，这件事值得琢磨\n\n仅限周六。\n\n" + "带好证件。" * 100
        def respond(stage, prompt):
            return "〔1〕# 开放日\n〔2〕每天开放。\n〔3〕删除此段"
        self.assertEqual(_line_edit(text, "", respond), text.replace("，这件事值得琢磨", ""))

    def test_local_and_total_durations_can_differ(self):
        from scripts.story_check import _scope_conflict, _apply
        import json
        source = "巡回演出持续2个月，本站停留三天。"
        text = "# 演出\n剧团要在这里待上两个月。"
        self.assertTrue(_scope_conflict(source, text))
        with self.assertRaisesRegex(ValueError, "停留时间"):
            _apply(json.dumps({"checks": ["可", "可"], "edits": []}), source, text)
        for line in ("剧团在这里停留三天。", "能在这里待两个月？", "在这里未必能看两个月。",
                     "如果在这里待两个月，费用怎么算？", "为期两个月的巡演在这里开始。"):
            self.assertFalse(_scope_conflict(source, line), line)
        self.assertFalse(_scope_conflict("2026年3月开始巡展。", "本站在2026年3月开幕。"))

    def test_editor_sees_announced_emotion_and_explanation_in_context(self):
        examples = ["这组成绩我琢磨了半天。", "写到这里，我想把前面的话翻译成大白话。"]
        for sentence in examples:
            self.assertTrue(list(_reader_risks("", sentence)))
            self.assertFalse(list(_reader_risks(sentence, sentence)))

    def test_restating_a_tour_in_different_units_does_not_create_a_local_schedule(self):
        from scripts.story_check import _scope_conflict
        self.assertTrue(_scope_conflict("巡演为期三个月。", "乐队在这里一待就是一季度。"))
        self.assertTrue(_scope_conflict("巡回活动持续两个星期。", "每站停留十四天。"))
        self.assertFalse(_scope_conflict("巡回活动持续两个星期。", "每站停留两天。"))

    def test_status_marker_is_never_published_as_a_paragraph(self):
        text = "# 稿件\n\n原话。\n\n" + "还有一件事。" * 100
        for marker in ("KEEP", "Keep.", "不改", "无需修改。", "NO_CHANGE"):
            respond = lambda *_: "〔1〕# 修改后的稿件\n〔2〕" + marker
            self.assertEqual(_line_edit(text, "", respond), text.replace("# 稿件", "# 修改后的稿件"))

    def test_scope_hint_does_not_shadow_style_review(self):
        risks = list(_reader_risks("累计增长。", "写到这里，我想把这个差距翻译成一句平常话。"))
        self.assertTrue(any(q.startswith("跳过") for q, _ in risks))

    def test_local_repair_preserves_original_duration_spelling(self):
        from scripts.story_check import _keep_duration_spelling
        change = {"old": "活动预计三个多月。", "new": "巡展持续3个多月。"}
        self.assertEqual(_keep_duration_spelling(change)["new"], "巡展持续三个多月。")
        for replacement in ("3个月。", "4个多月。", "3个多星期。", "3个多月至5个月。", "“3个多月”", "1.3个多月"):
            edit = dict(change, new=replacement)
            self.assertEqual(_keep_duration_spelling(edit), edit)

    def test_withdrawn_premise_reopens_dependent_advice_not_the_old_claim(self):
        from scripts.story_check import _dependent_claims
        before = "每天都能当场领票，今天没赶上，明天可以去。\n交通可以自选。"
        after = "今天没赶上，明天可以去。\n交通可以自选。"
        self.assertEqual(list(_dependent_claims(before, after)), ["明天可以去"])
        self.assertFalse(list(_dependent_claims(before, before)))

    def test_same_count_different_action_reaches_editor_with_local_context(self):
        source = "本周末共有37位志愿者报名。最终到场的是其中一部分。"
        title = "# 37位志愿者到场帮忙"
        prompt = _inspect("写文章", source, title + "\n一早就来了。")
        self.assertIn("同一个数", prompt)
        self.assertIn("本周末共有37位志愿者报名。", prompt.split("优先逐一查证")[-1])
        self.assertFalse(list(_reader_risks(source, "# 本周末共有37位志愿者报名")))

    def test_do_not_match_unrelated_numbers_or_choose_between_conflicting_units(self):
        for src in ("第137位志愿者报名。", "37位报名。37位到场。", "https://example.org/37"):
            self.assertFalse(list(_reader_risks(src, "# 37位志愿者到场帮忙")))

    def test_follow_up_probes_changed_statement_without_showing_the_discarded_version(self):
        from scripts.story_check import _changed_claims
        before = "# 活动\n参加的人一定喜欢。\n旧广告。\n周末照常。"
        after = "# 活动\n参加的人应该也喜欢。\n周末照常。"
        self.assertEqual(_changed_claims(before, after), ["参加的人应该也喜欢。"])
        self.assertEqual(_changed_claims(after, after), [])
        self.assertEqual(_changed_claims("旧版。\n周末照常。", "周末照常。"), [])

    def test_no_clean_audit_on_registration_rewritten_as_outcome(self):
        from scripts.story_check import _apply
        source = "报名120人，37人获批。通过审核的共37人。经核验后通过37人。"
        clean = '{"checks":["核对过了","意思一样"],"edits":[]}'
        for text in ("37人完成比赛。", "120人报名、37人到场。", "37人飞成了。", "37个人完成了比赛。", "120人报名、37人跑成——这就是结果。"):
            with self.assertRaisesRegex(ValueError, "进展"):
                _apply(clean, source, "# 37人获批\n"+text)
        for text in ("要是37人到场呢？", "通过审核的37人未必都参加。", "37人获批。", "37人组成了一个群。", "37人完成报名。","37个人完成了申请。"):
            _apply(clean, source, "# 试点\n"+text)
        _apply(clean, source+"37人实际到场。", "# 结果\n37人到场。")
