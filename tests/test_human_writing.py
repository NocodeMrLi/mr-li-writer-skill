"""Adapted MIT detector behavior in both the independent lint and edit paths."""
import unittest

from scripts.human_writing import anaphora_runs, metaphor_cluster
from scripts.reader_text import plain_language_notes
from scripts.writer import edit_request
from scripts.final_read import proof_request


class HumanWritingTests(unittest.TestCase):
    def test_loaded_in_both_editors(self):
        article = '# 档案\n\n这个放在楼上小房间的装着大家当年报名的照片的蓝色的旧箱子里的东西昨天终于被管理员找到了。'
        for request in [edit_request, proof_request]:
            self.assertIn('人和动作早点出现', request("帮我润色", "昨天找到了。", article))

    def test_do_not_treat_a_real_conjunction_as_an_error(self):
        self.assertFalse(list(plain_language_notes('值得注意的是，周一不上课。')))
        self.assertFalse(list(plain_language_notes('我们来看三组数据。')))

    def test_cluster_preserves_distance(self):
        self.assertIsNotNone(metaphor_cluster('蓝海的齿轮在赛道。'))
        self.assertIsNone(metaphor_cluster('蓝海'+'海'*805+'齿轮在赛道。'))
        self.assertTrue(any("比喻" in s for s in plain_language_notes('蓝海的齿轮在赛道。')))

    def test_quotes_and_code(self):
        for text in ['“赛道上的灯塔是引擎。”','> 赛道上的灯塔是引擎。','~~~\n赛道上的灯塔是引擎。\n~~~']:
            self.assertFalse(list(plain_language_notes(text)))

    def test_short_runs_and_paragraphs(self):
        self.assertTrue(anaphora_runs('为了你，为了我，为了他。'))
        self.assertTrue(any('加重语气' in s for s in plain_language_notes('为了你，为了我，为了他。')))
        text = '后来我回家了。\n\n后来他上班了。\n\n后来猫醒了。'
        self.assertTrue(any('3段' in s for s in plain_language_notes(text)))

    def test_nominalizations_in_context(self):
        self.assertTrue(any('术语' in s for s in plain_language_notes('他进行了分析。大家进行了讨论。')))
