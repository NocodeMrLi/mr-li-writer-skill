import unittest
from scripts.reader_text import source_notes
from scripts.quantity_context import quantity_notes


class QuantityReview(unittest.TestCase):
    def test_changed_object(self):
        hints = list(source_notes("卖了九百个面包。", "# 销量\n\n收到九百个订单。"))
        self.assertTrue(any("面包" in q and "订单" in q for q in hints))

    def test_changed_action(self):
        hints = list(quantity_notes("发车提前半小时。", "到厂能早半小时。"))
        self.assertTrue(any("发车" in q and "到厂" in q for q in hints))

    def test_formatting(self):
        for text in ["1,500 个包裹", "１５００个包裹", "**1500**个包裹"]:
            self.assertFalse(list(quantity_notes("1500个包裹", text)))
