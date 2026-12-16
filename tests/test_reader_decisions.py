import unittest
from scripts.reader_decisions import decision_notes


class ReaderDecisionTests(unittest.TestCase):
    def test_reaction_needs_basis(self):
        self.assertTrue(list(decision_notes('发给业主', '不少业主问：几点开门？')))
        for text in ('如果有人来问，我就告诉他。', '读者问的是入口。'):
            self.assertFalse(list(decision_notes('发给业主', text)))

    def test_changed_arrangements(self):
        self.assertTrue(list(decision_notes('预约截止时间提前。','按原来的时间去就行。')))
        self.assertFalse(list(decision_notes('他提前走了。', '坐在楼下喝茶。')))

    def test_hidden_costs(self):
        self.assertTrue(list(decision_notes('有手续费。','到账就是净赚。')))

    def test_join(self):
        self.assertTrue(list(decision_notes('','他把门把门关了。')))
        self.assertFalse(list(decision_notes('他把门把门关了。','他把门把门关了。')))

    def test_metacommentary_and_real_transition(self):
        for t in ['## 把这个比例看仔细','这条消息不算复杂。', '这句话值得细品。']:
            self.assertTrue(list(decision_notes('',t)))
        self.assertFalse(list(decision_notes('', '我们来看三组数据。下午的班次值得等吗？')))

    def test_same_mean_need_not_hold_for_each_person(self):
        t = "平均分没变。所以每个孩子都没进步。"
        self.assertTrue(any('平均水平' in n for n in decision_notes("两次均分一样。", t)))
        self.assertFalse(list(decision_notes("", "平均分没变。")))
