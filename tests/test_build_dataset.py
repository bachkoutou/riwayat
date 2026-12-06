import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "train"))
from build_dataset import split_of, target  # noqa: E402

# Two words: «اِ۬لْحَمْدُ لِلهِ» as our reference writes them (sounds, word offsets, pausal forms).
AYAH = {"s": 1, "a": 2, "w": ["اِ۬لْحَمْدُ", "لِلهِ", "رَبِّ"], "p": "ءaلحaمدu|لiلAهi|رaب", "o": [0, 9, 16],
        "waqf": [["ءaلحaمد"], ["لiلAه"], ["رaب"]]}


class Targets(unittest.TestCase):
    def test_a_whole_ayah_is_its_reference_sounds(self):
        self.assertEqual(target(AYAH, ""), "ءaلحaمدu|لiلAهi|رaب")

    def test_when_he_goes_back_the_words_heard_in_order_with_a_pause_where_he_stopped(self):
        # «1-2,1-3»: he read two words, stopped, went back to the first, and read to the end.
        self.assertEqual(target(AYAH, "1-2,1-3"), "ءaلحaمدu|لiلAه|ءaلحaمدu|لiلAهi|رaب")


class Splits(unittest.TestCase):
    def test_a_held_out_reciter_is_all_test_and_the_rest_mostly_train(self):
        self.assertEqual(split_of("aljazaery", "2:255", test={"aljazaery"}), "test")
        splits = [split_of("anoun", f"2:{a}", test={"aljazaery"}) for a in range(1, 287)]
        self.assertTrue(0 < splits.count("dev") < 20)
        self.assertEqual(splits, [split_of("anoun", f"2:{a}", test={"aljazaery"}) for a in range(1, 287)])  # stable


if __name__ == "__main__":
    unittest.main()
