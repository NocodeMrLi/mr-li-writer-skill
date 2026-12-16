import unittest

from scripts.verified_edits import apply_edits


class VerifiedEditsTest(unittest.TestCase):
    article = '# 出门\n\n先聊聊。下雪了。\n\n## 等车\n我等了15分钟。她说：“慢慢来。”'

    def test_replacement_cannot_cut_off_either_end_of_a_quote(self):
        from scripts.verified_edits import AddedClaim
        article = "# 入场\n\n门卫说：“还不能进。”他摇了摇头。"
        for old, new in [("“还不能", "现在能"), ("进。”", "进。"), ("：“", "，")]:
            with self.subTest(old=old), self.assertRaisesRegex(ValueError, "截断引语"):
                apply_edits(article, [{"old": old, "new": new}])
        with self.assertRaises(AddedClaim):
            apply_edits(article, [{"old": "还不能", "new": "现在能"}])
        self.assertEqual(apply_edits(article, [
            {"old": "门卫说：“还", "new": "门卫回答：“还"},
            {"old": "进。”他摇了摇头。", "new": "进。”他摇头。"},
        ]), "# 入场\n\n门卫回答：“还不能进。”他摇头。")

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


class SourceEvidenceTests(unittest.TestCase):
    def test_leading_number_in_an_enumeration_is_a_fact(self):
        from scripts.verified_edits import verify_revision
        for source, result in [("6号门开放。", "5、6号门开放。"),
                               ("2026年开门。", "2025、2026年开门。")]:
            with self.subTest(result=result), self.assertRaisesRegex(ValueError, "数字"):
                verify_revision(source, "", result)
        listed = "1、请排队。\n2、凭票入场。"
        self.assertEqual(verify_revision("请排队。凭票入场。", "", listed), listed)
        self.assertEqual(verify_revision("5、6号门开放。", "", "5号门开放。"), "5号门开放。")

    def test_direct_speech_across_line_breaks_still_needs_evidence(self):
        from scripts.verified_edits import unsupported_attributed_quote
        source = "门卫说：“还不能进。”"
        for text in ("门卫说：\n“允许进入。”", "门卫：“允许进入。”", "“允许进入。”\n门卫说。",
                     "门卫说：“允许\n进入。”", "门卫说：\n\n> “允许进入。”"):
            with self.subTest(text=text):
                self.assertEqual(unsupported_attributed_quote(source, text), "允许进入")
        for text in ("门卫说：\n“还不能进。”", "门卫说：“还不\n能进。”", "书名：“夜读”",
                     "门口贴着告示。\n“夜读”是个好名字。", "比如：“允许进入。”", "书名：“谁在敲门？”"):
            with self.subTest(text=text):
                self.assertFalse(unsupported_attributed_quote(source, text))

    def test_url_identifiers_are_not_measurements(self):
        from scripts.verified_edits import verify_revision

        source = "https://news.test/story/9876?id=125\n现场有12人。"
        for count in ("9876", "125"):
            with self.subTest(count=count), self.assertRaisesRegex(ValueError, "数字"):
                verify_revision(source, "", f"现场有{count}人。")
        article = "现场有12人。[报道](https://news.test/story/9876?id=125)"
        self.assertEqual(verify_revision(source, "", article), article)

    def test_speaker_after_quote_in_running_prose(self):
        from scripts.verified_edits import verify_revision

        for quote in ("他看了一眼钟。“现在可以进了。”门卫说。", "到了门口，‘请进。’她回答。"):
            with self.subTest(quote=quote), self.assertRaisesRegex(ValueError, "引语"):
                verify_revision("门卫到了。", "", quote)

    def test_first_draft_checks_attributed_words_and_allows_terms(self):
        from scripts.verified_edits import unsupported_attributed_quote

        source = '门卫：“还不能进。”\n志愿者：先填表。'
        for article in ("门卫说：“还不能进。”", "“先填表。”志愿者说。", "“夜读”是个好名字。",
                        "她买到了“早鸟票”，于是发消息告诉我。", "“早点来”不代表来了就能进。"):
            with self.subTest(article=article):
                self.assertFalse(unsupported_attributed_quote(source, article))
        for article in ('门卫说：“能进。”', '到了门口。“能进。”门卫说。'):
            with self.subTest(article=article):
                self.assertEqual(unsupported_attributed_quote(source, article), "能进")

    def test_error_location_survives_traditional_number_units(self):
        with self.assertRaisesRegex(ValueError, "拼接后数字"):
            apply_edits("到场2位。", [{"old": "位", "new": "個"}])
