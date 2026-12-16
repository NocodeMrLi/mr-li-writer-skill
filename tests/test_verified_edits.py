import unittest

from scripts.verified_edits import apply_edits


class VerifiedEditsTest(unittest.TestCase):
    article = '# 出门\n\n先聊聊。下雪了。\n\n## 等车\n我等了15分钟。她说：“慢慢来。”'

    def test_do_not_join_a_stranded_modifier_to_the_next_sentence(self):
        article = "# 手工展\n\n这是同学们的作品。今年换了地方。"
        with self.assertRaisesRegex(ValueError, "半句话"):
            apply_edits(article, [{"old": "作品。", "new": ""}])
        self.assertEqual(apply_edits(article, [{"old": "这是同学们的作品。", "new": ""}]),
                         "# 手工展\n\n今年换了地方。")

    def test_cut_title_tail_only_at_the_edited_boundary(self):
        for mark in ["，", "：", "——"]:
            article = "# 新书到了" + mark + "你一定想知道\n\n我翻了两页。"
            self.assertEqual(apply_edits(article, [{"old": "你一定想知道", "new": ""}]),
                             "# 新书到了\n\n我翻了两页。")

    def test_editor_copied_a_terminal_line_break(self):
        article = "# 公园\n\n大家都到了。\n\n真热闹。"
        self.assertEqual(apply_edits(article, [{"old": "真热闹。\n", "new": ""}]).strip(),
                         "# 公园\n\n大家都到了。")
        with self.assertRaises(ValueError):
            apply_edits(article, [{"old": "到了。\r\n", "new": ""}])

    def test_deleting_an_aside_preserves_a_complete_sentence(self):
        article = "# 回家\n\n我回来了——真叫人感慨。\n\n他喊道：“等等——”"
        change = [{"old": "真叫人感慨。", "new": ""}]
        self.assertEqual(apply_edits(article, change), article.replace("——真叫人感慨。", "。"))
        for mark in "，；":
            self.assertEqual(apply_edits(article.replace("——真", mark + "真"), change),
                             article.replace("——真叫人感慨。", "。"))
        with self.assertRaises(ValueError):
            apply_edits(article, change, keep=["我回来了——"])

    def test_cut_a_whole_paragraph_without_multiplying_blank_lines(self):
        for nl in ("\n", "\r\n"):
            article = (nl * 2).join(["# 周末", "出发了。", "要说的就是这个。", "到家了。"])
            expected = (nl * 2).join(["# 周末", "出发了。", "到家了。"])
            self.assertEqual(apply_edits(article, [{"old": "要说的就是这个。", "new": ""}]), expected)

    def test_batch_offsets_belong_to_original_and_deletions_are_allowed(self):
        edits = [{"old": "下雪了。", "new": "先聊聊。"}, {"old": "先聊聊。", "new": ""}]
        expected = self.article.replace("下雪了。", "")
        self.assertEqual(apply_edits(self.article, edits, keep=["慢慢来。"]), expected)
        self.assertEqual(apply_edits(self.article, edits[::-1]), expected)
        self.assertEqual(apply_edits(self.article, []), self.article)

    def test_only_real_unique_original_spans(self):
        for old in ["", " ", "不存在", "。"]:
            with self.assertRaises(ValueError):
                apply_edits(self.article, [{"old": old, "new": ""}])
        with self.assertRaises(ValueError):
            apply_edits("哈哈哈。", [{"old": "哈哈", "new": ""}])
        change = {"old": "下雪了。", "new": "刮风了。"}
        for old in ["刮风了。", "雪了", "下雪了。"]:
            with self.assertRaises(ValueError):
                apply_edits(self.article, [change, {"old": old, "new": "晴天。"}])

    def test_facts_and_quotations_including_changes_across_boundaries(self):
        for old, new in [
            ("15", "150"), ("分钟", "小时"), ("我等", "还有三十个人等"),
            ("下雪了。", "车票15元。"), ("慢慢", "快点"),
            ("下雪了。", '她说"下雪了。"'), ("下雪了。", "“慢慢来。”"),
            ("下雪了。", "\n> 走吧。\n"), ("了15", "了-15"),
        ]:
            with self.subTest(old=old, new=new), self.assertRaises(ValueError):
                apply_edits(self.article, [{"old": old, "new": new}])
        self.assertEqual(apply_edits("我等了15分钟。", [{"old": "我等了", "new": "等了"}]), "等了15分钟。")

    def test_structure_and_keep(self):
        for old, new in [("出门", ""), ("## 等车", "# 等车"), ("出门", "出门\n## 开头")]:
            with self.assertRaises(ValueError):
                apply_edits(self.article, [{"old": old, "new": new}])
        with self.assertRaises(ValueError):
            apply_edits("# 标题\n正文放在这里。", [{"old": "正文放在这里。", "new": ""}])
        with self.assertRaises(ValueError):
            apply_edits(self.article, [{"old": "雪", "new": "雨"}], keep=["下雪了。"])
        self.assertIn("# 下雪天", apply_edits(self.article, [{"old": "# 出门", "new": "# 下雪天"}]))

    def test_bad_requests(self):
        for edits in [None, {}, [None], [{}], [{"old": "雪"}], [{"old": "雪", "new": None}]]:
            with self.assertRaises(ValueError):
                apply_edits(self.article, edits)
        for keep in [None, "下雪了。", [""], ["原文没有"]]:
            with self.assertRaises(ValueError):
                apply_edits(self.article, [], keep=keep)

    def test_retry_identifies_the_rejected_edit_even_if_amount_exists_elsewhere(self):
        for original, replacement, conflict in [
            ("周四早上送去。", "第二天送去。", "二天"),
            ("额度翻倍。", "额度变成三倍。", "三倍"),
            ("他答应了。", "他说“同意”。", "“同意”"),
        ]:
            article = f"# 消息\n\n第二天。三倍。他说“同意”。\n\n{original}"
            edits = [{"old": "消息", "new": "变动"}, {"old": original, "new": replacement}]
            with self.subTest(original=original), self.assertRaises(ValueError) as error:
                apply_edits(article, edits)
            for part in ["第2处", "原稿第5行", original, replacement, conflict]:
                self.assertIn(part, str(error.exception))

    def test_retry_distinguishes_missing_repeated_and_overlapping_spans(self):
        with self.assertRaisesRegex(ValueError, "第1处.*找不到.*暴风雪"):
            apply_edits(self.article, [{"old": "暴风雪", "new": ""}])
        with self.assertRaisesRegex(ValueError, "第1处.*多次.*。"):
            apply_edits(self.article, [{"old": "。", "new": ""}])
        with self.assertRaisesRegex(ValueError, "第1处.*第2处.*重叠.*雪了"):
            apply_edits(self.article, [{"old": "雪了", "new": ""}, {"old": "下雪了。", "new": ""}])

    def test_retry_identifies_conflicts_spanning_replacement_boundaries(self):
        with self.assertRaisesRegex(ValueError, "第6行.*15小时"):
            apply_edits(self.article, [{"old": "分钟", "new": "小时"}])
        with self.assertRaisesRegex(ValueError, "第3行.*下雪了"):
            apply_edits(self.article, [{"old": "雪", "new": "雨"}], keep=["下雪了。"])

    def test_cut_cannot_join_predicates_or_discard_conditions(self):
        for text, tail in [
            ("周一原计划开门。周二闭馆。", "开门。"),
            ("展厅开放，需提前预约。", "需提前预约。"),
            ("周六营业，限会员入场。", "限会员入场。"),
        ]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                apply_edits("# 提醒\n\n" + text, [{"old": tail, "new": ""}])

    def test_quantity_classifiers_survive_partial_and_full_edits(self):
        for text, old, new in [
            ("买五张。", "五张", "六张"),
            ("每天300辆。", "辆", "箱"),
            ("共98人。", "共98人。", "共98人，另有七辆车。"),
            ("送九百张。", "九百张", "九百单"),
        ]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                apply_edits("# 消息\n\n" + text, [{"old": old, "new": new}])
        self.assertEqual(apply_edits("听同一首歌。",
                                    [{"old": "同一首歌", "new": "同一张唱片"}]), "听同一张唱片。")
