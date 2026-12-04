import random
import unittest

from holuwer.categories.base import Fact
from holuwer.generate import choose_pairs, is_fair_pair


def make_fact(category, label, value, from_obscure_wiki=False):
    return Fact(category=category, label=label, value=value, source_url="", from_obscure_wiki=from_obscure_wiki)


class IsFairPairTest(unittest.TestCase):
    def test_rejects_equal_values(self):
        self.assertFalse(is_fair_pair(make_fact("a", "A", 10), make_fact("b", "B", 10)))

    def test_rejects_lopsided_values(self):
        self.assertFalse(is_fair_pair(make_fact("a", "A", 10), make_fact("b", "B", 1000)))

    def test_accepts_zero_with_small_value(self):
        self.assertTrue(is_fair_pair(make_fact("a", "A", 0), make_fact("b", "B", 3)))

    def test_rejects_two_obscure_wikis(self):
        self.assertFalse(is_fair_pair(make_fact("a", "A", 10, True), make_fact("b", "B", 12, True)))

    def test_accepts_one_obscure_wiki(self):
        self.assertTrue(is_fair_pair(make_fact("a", "A", 10, True), make_fact("b", "B", 12)))

    def test_rejects_zero_with_large_value(self):
        self.assertFalse(is_fair_pair(make_fact("a", "A", 0), make_fact("b", "B", 50)))


class ChoosePairsTest(unittest.TestCase):
    def test_respects_category_limits_and_uses_each_fact_once(self):
        facts = [make_fact(category, f"{category}{index}", 10 + index)
                 for category in "abcd" for index in range(5)]
        limits = {"a": 2, "b": 2, "c": 2, "d": 2}
        pairs = choose_pairs(facts, limits, 4, random.Random(1))
        self.assertEqual(len(pairs), 4)
        used_facts = [fact for pair in pairs for fact in pair]
        self.assertEqual(len(used_facts), len(set(used_facts)))
        for category in "abcd":
            self.assertLessEqual(sum(fact.category == category for fact in used_facts), 2)

    def test_prefers_pairs_across_categories(self):
        facts = [make_fact("a", "A1", 10), make_fact("a", "A2", 12),
                 make_fact("b", "B1", 11), make_fact("b", "B2", 13)]
        pairs = choose_pairs(facts, {"a": 2, "b": 2}, 2, random.Random(1))
        for first_fact, second_fact in pairs:
            self.assertNotEqual(first_fact.category, second_fact.category)


if __name__ == "__main__":
    unittest.main()
