import unittest
from unittest.mock import Mock

from scripts.writer import write


class VerbatimTitleTests(unittest.TestCase):
    def layout(self, source, title, brief="把口述原话分段，拟题"):
        answer = "# " + title + "\n\n" + source.replace("。", "。\n\n").strip()
        respond = Mock(return_value=answer)
        result = write(brief, source, respond, verbatim=True)
        respond.assert_called_once()
        self.assertEqual(respond.call_args.args[0], "layout")
        self.assertIn("连续", respond.call_args.args[1])
        self.assertEqual(result.partition("\n")[2], answer.partition("\n")[2])
        return result.splitlines()[0]

    def test_invented_emotion_reverts_to_complete_spoken_sentence(self):
        source = "我爸退休以后，迷上了做风筝。我给他拍了七八张。"
        self.assertEqual(self.layout(source, "爸爸的风筝，和那只缺席的我"), "# 我爸退休以后，迷上了做风筝")

    def test_skips_fragment_without_cutting_long_sentence(self):
        source = "嗯。" + "我还记得那时候" * 8 + "。后来姐姐开了家花店。"
        self.assertEqual(self.layout(source, "花店背后那些破碎的梦想"), "# 后来姐姐开了家花店")

    def test_preserve_source_question_and_requested_title(self):
        source = "下雨了。你带伞了吗？"
        self.assertEqual(self.layout(source, "你带伞了吗？"), "# 你带伞了吗？")
        self.assertEqual(self.layout(source, "写给女儿的信", "标题用《写给女儿的信》"), "# 写给女儿的信")

    def test_no_forced_crop_when_no_compact_sentence(self):
        source = "天还没亮，" + "路上都是雪，" * 8 + "公交车已经来了。"
        self.assertEqual(self.layout(source, "第一班车"), "# 第一班车")


class CommissionedTitleTests(unittest.TestCase):
    source = "https://paper.test/notice\n图书馆周六开门。"
    brief = "根据链接写一篇公众号文章，标题用《周末去图书馆》"
    article = "# 周末去图书馆\n\n图书馆周六开门。"

    def test_fixed_title_is_seen_by_editor_not_pasted_in_afterwards(self):
        from scripts.writer import compose

        for brief in (self.brief, "写一篇通知，标题用《周末去图书馆》"):
            with self.subTest(brief=brief):
                seen = {}
                def respond(stage, prompt):
                    seen[stage] = prompt
                    return {"draft": "# 另拟的标题\n\n图书馆周六开门。", "edit": "[]", "check": "OK",
                            "audit": '{"checks":["题目","正文"],"edits":[]}'}[stage]
                self.assertEqual(compose(brief, self.source, respond, pre_read=False), self.article)
                self.assertIn(self.article, seen.get("audit") or seen["check"])

    def test_review_cannot_silently_replace_an_assigned_title(self):
        from scripts.writer import compose, revise_story

        revised = self.article.replace("周末去图书馆", "出发吧")
        with self.assertRaisesRegex(ValueError, "指定标题"):
            revise_story(self.brief, self.source, self.article, "正文更简短一些", lambda *_: revised)
        with self.assertRaisesRegex(ValueError, "指定标题"):
            compose(self.brief, self.source, Mock(side_effect=[
                self.article, '{"checks":["改题","正文"],"edits":[{"old":"周末去图书馆","new":"出发吧"}]}',
                '{"checks":["题目","正文"],"edits":[]}'
            ]), pre_read=False)

    def test_only_the_commission_can_set_a_headline(self):
        from scripts.spoken_copy import requested_title

        for brief in ("小标题用《开门》", "原标题是《开门》", "标题不要用《开门》",
                      "原文的标题是《开门》", "副标题为“开门”", "不要把标题定为《开门》"):
            with self.subTest(brief=brief):
                self.assertEqual(requested_title(brief), "")
        self.assertEqual(requested_title("原标题是《关门》，新标题用《开门》"), "开门")
