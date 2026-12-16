import unittest

from scripts.strategy_lab import compare, propose


class StrategyLab(unittest.TestCase):
    def test_reflection_is_separate_from_held_out_generation(self):
        calls = []

        def respond(stage, prompt):
            calls.append((stage, prompt))
            return "先确认这次变化会影响谁。" if stage == "reflect" else "  原稿。\n"

        candidate = propose([("原始失败文章", "建议核实称呼")], respond)
        prompts = ["留出甲", "留出乙"]
        blind, key = compare(prompts, [candidate], respond, seed=44)
        self.assertIn("原始失败文章", calls[0][1])
        self.assertIn("建议核实称呼", calls[0][1])
        self.assertNotIn("留出", calls[0][1])
        self.assertEqual(blind, [{"A": "  原稿。\n", "B": "  原稿。\n"}] * 2)
        self.assertEqual(len(calls), 5)
        for n, mapping in enumerate(key, 1):
            self.assertEqual(sorted(mapping.values()), [0, 1])
            for letter, variant in mapping.items():
                actual = dict(calls)[f"draft-{n}-{letter}"]
                expected = prompts[n-1] + ("\n\n" + candidate if variant else "")
                self.assertEqual(actual, expected)

    def test_replay_multiple_candidates(self):
        def run():
            return compare(["一", "二", "三"], ["甲", "乙"], lambda s, p: p, seed=20)
        blind, keys = run()
        self.assertEqual((blind, keys), run())
        for i, mapping in enumerate(keys):
            self.assertEqual(set(mapping.values()), {0, 1, 2})
            self.assertEqual(set(mapping), {"A", "B", "C"})
            self.assertEqual(blind[i], {k: "一二三"[i] + ["", "\n\n甲", "\n\n乙"][v]
                                        for k, v in mapping.items()})

    def test_fail_closed_on_bad_proposals(self):
        leaked = "整个训练样本被逐字复制到下一轮"
        for response in ("", leaked, "甲\n乙", "https://example.com", "甲"*121, None):
            with self.assertRaises(ValueError):
                propose([(leaked, "改进")], lambda s, p: response)
        with self.assertRaises(ValueError):
            propose([], None)

    def test_no_missing_drafts_or_duplicate_experiments(self):
        for prompts, candidates in [([], ["甲"]), (["一"], []), (["一", "一"], ["甲"]),
                                    (["一"], ["甲", " 甲"]), (["一"], ["甲", ""])]:
            with self.assertRaises(ValueError):
                compare(prompts, candidates, None)
        with self.assertRaises(ValueError):
            compare(["一"], ["甲"], lambda s, p: "  ")

    def test_one_prompt_is_not_a_sequence_of_character_sized_experiments(self):
        def unexpected(*_):
            self.fail("输入无效时不应提交样本")
        for prompts, candidates in [("一篇文章", ["甲"]), (["文章"], "口语"), (["文章", " 文章 "], ["甲"])]:
            with self.subTest(prompts=prompts), self.assertRaises(ValueError):
                compare(prompts, candidates, unexpected)
        for items in (["甲乙"], [{"稿件": "旧稿", "意见": "复核"}], [None]):
            with self.subTest(items=items), self.assertRaises(ValueError):
                propose(items, unexpected)

    def test_proposal_limit_is_enforced_before_comparison(self):
        self.assertEqual(propose([("旧文", "改稿")], lambda *_: "读" * 60), "读" * 60)
        with self.assertRaises(ValueError):
            propose([("旧文", "改稿")], lambda *_: "读" * 61)


class BlindReadingTests(unittest.TestCase):
    def test_reverse_order_hides_version_and_collapses_unchanged_prose(self):
        from scripts.strategy_lab import blind_reading, pairwise
        entries = {"raw": "还没呢。", "old": "没有。", "new": "还没呢。\n"}
        rounds = blind_reading(entries, seed=42)
        self.assertEqual(rounds, blind_reading(entries, seed=42))
        first, second = rounds
        self.assertEqual(list(first[0].values()), list(second[0].values())[::-1])
        for copy, key in rounds:
            self.assertEqual(set(copy), {"A", "B"})
            preferred = next(k for k, v in copy.items() if v == "还没呢。")
            ranking = preferred + ">" + ("B" if preferred == "A" else "A")
            self.assertEqual(pairwise(key, ranking, "new", "old"), 1)
            self.assertEqual(pairwise(key, ranking, "new", "raw"), 0)
            self.assertEqual(pairwise(key, "A=B", "new", "old"), 0)

    def test_no_forced_winner_or_silently_discarded_version(self):
        from scripts.strategy_lab import blind_reading, pairwise
        for copy, key in blind_reading({"raw":"行。", "new":"行。"}):
            self.assertEqual(copy, {"A":"行。"})
            self.assertEqual(pairwise(key, "A", "raw", "new"), 0)
        key = {"A":["a"],"B":["b"],"C":["c"]}
        self.assertEqual(pairwise(key, "C>A=B", "a", "c"), -1)
        for broken in ("A>B", "A=A>B>C", "A=B>C>D", "AB>C", "A=>B>C", "A>B>C>", None):
            with self.assertRaises(ValueError):
                pairwise(key, broken, "a", "c")
        with self.assertRaises(ValueError):
            pairwise(key, "A>B>C", "a", "missing")
        with self.assertRaises(ValueError):
            blind_reading({"a":"一篇", "b":"  "})
