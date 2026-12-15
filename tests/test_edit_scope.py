import unittest

from scripts.edit_copy import edit_notes, polish_excerpt


class EditingScope(unittest.TestCase):
    def test_omit_cannot_remove_a_condition_from_a_sentence(self):
        body = "## 维修前\n\n维修员说电池可能起火。"

        def reply(stage, _):
            return body.replace("可能", "") if stage == "omit" else body

        self.assertEqual(polish_excerpt("这节顺一下。", body, reply), body)

    def test_omit_cannot_drop_an_original_event_sentence(self):
        body = "## 等车\n\n他去车站等了半个钟头，后来走回家。车没来。"

        def reply(stage, _):
            return body.replace("车没来。", "") if stage == "omit" else body

        self.assertEqual(polish_excerpt("这节顺一下。", body, reply), body)

    def test_omit_can_drop_an_aside_added_during_editing(self):
        body = "## 等车\n\n他在车站等了半个钟头，后来走回家。"
        draft = body + "先说到这里。"

        def reply(stage, _):
            return draft if stage == "short" else body

        self.assertEqual(polish_excerpt("这节顺一下。", body, reply), body)

    def test_readback_preserves_quoted_speech_and_uncertainty(self):
        source = "她说：『你可真行啊。』这趟车可能不开。拿到票才能上车。"
        for rewritten in (
            source.replace("可真", "真"),
            source.replace("可能", ""),
            source.replace("不开", "开"),
            source.replace("才能", "能"),
        ):
            with self.subTest(rewritten=rewritten):
                result = polish_excerpt(
                    "这段顺一下。", source,
                    lambda stage, _: rewritten if stage == "readback" else source,
                )
                self.assertEqual(result, source)

    def test_only_editing_body_preserves_the_heading_and_its_level(self):
        source = "### 晚饭后\n\n我把那盏灯给关了。"
        draft = "## 夜里\n\n我关了那盏灯。"
        for brief in ("标题保持不变，正文顺一下。", "只改正文。", "正文改顺，原标题别动。"):
            with self.subTest(brief=brief):
                self.assertEqual(
                    polish_excerpt(brief, source, lambda *_: draft),
                    "### 晚饭后\n\n我关了那盏灯。",
                )

    def test_only_editing_heading_preserves_the_body(self):
        source = "### 晚饭后\n\n我把那盏灯给关了。"
        draft = "## 关灯\n\n我关闭了照明设备。"
        self.assertEqual(
            polish_excerpt("正文保持原样，只改小标题。", source, lambda *_: draft),
            "### 关灯\n\n我把那盏灯给关了。",
        )

    def test_only_editing_the_heading_and_body_allows_both_to_change(self):
        source = "## 晚饭后\n\n我把那盏灯给关了。"
        draft = "## 关灯\n\n我关了那盏灯。"
        self.assertEqual(polish_excerpt("只改标题和正文。", source, lambda *_: draft), draft)

    def test_edit_does_not_add_headings_or_deliver_structure_as_body(self):
        for source, draft in (
            ("还没吃饭。", "# 晚饭\n\n还没吃饭。"),
            ("还没吃饭。", "晚饭\n===\n\n还没吃饭。"),
            ("还没吃饭。", "<h2>晚饭</h2>\n\n还没吃饭。"),
            ("## 晚饭\n\n还没吃饭。", "## 晚饭\n\n还没吃饭。\n\n## 修改说明\n\n另写了一段。"),
            ("## 晚饭\n\n还没吃饭。", "## 晚饭\n\n<!-- 正文待补 -->"),
        ):
            with self.subTest(draft=draft):
                self.assertEqual(polish_excerpt("帮我改顺这段。", source, lambda *_: draft), source)

    def test_story_follows_the_requested_reader_and_keeps_useful_details(self):
        def reply(stage, prompt):
            self.assertEqual(stage, "story")
            self.assertIn("写给刚调来的通知接收人", prompt)
            self.assertIn("周四18点前报数", prompt)
            for assumption in ("分享给朋友", "不喜欢用数字", "很熟悉这件事的同行", "别再加任何"):
                self.assertNotIn(assumption, prompt)
            return "周四18点前报数。"

        self.assertEqual(
            edit_notes("写给刚调来的通知接收人。", "周四18点前报数。", reply),
            "周四18点前报数。",
        )
