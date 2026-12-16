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
