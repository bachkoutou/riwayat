import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "train"))
import tempfile  # noqa: E402
from build_dataset import cut_clips, split_of, target  # noqa: E402

# Two words: «اِ۬لْحَمْدُ لِلهِ» as our reference writes them (sounds, word offsets, pausal forms).
AYAH = {"s": 1, "a": 2, "w": ["اِ۬لْحَمْدُ", "لِلهِ", "رَبِّ"], "p": "ءaلحaمدu|لiلAهi|رaب", "o": [0, 9, 16],
        "waqf": [["ءaلحaمد"], ["لiلAه"], ["رaب"]]}


class Targets(unittest.TestCase):
    def test_a_whole_ayah_is_its_reference_sounds(self):
        self.assertEqual(target(AYAH, ""), "ءaلحaمدu|لiلAهi|رaب")

    def test_when_he_goes_back_the_words_heard_in_order_with_a_pause_where_he_stopped(self):
        # «1-2,1-3»: he read two words, stopped, went back to the first, and read to the end.
        self.assertEqual(target(AYAH, "1-2,1-3"), "ءaلحaمدu|لiلAه|ءaلحaمدu|لiلAهi|رaب")


class CutRecitations(unittest.TestCase):
    def test_a_recitation_cut_into_ayahs_gives_its_passed_clips_once_each_the_clean_one_first(self):
        # Mohamed Sayed: one folder per surah, its manifest and SSSAAA.wav.
        with tempfile.TemporaryDirectory() as d:
            for folder, rows in [("s001", ["1:1\t0\t2\t2.0\tok\t\t\t\t\t", "1:2\t2\t3\t1.0\tcheck\ttoo short\t\t\t\t"]),
                                 ("s002", ["2:1\t0\t4\t4.0\trepeat\t\t\t\t\t1-1,1-1"])]:
                os.makedirs(os.path.join(d, folder))
                with open(os.path.join(d, folder, "manifest.tsv"), "w") as f:
                    f.write("ayah\tstart\tend\tseconds\tstatus\treason\tfirst\tgap\ttail\theard\n" + "\n".join(rows) + "\n")
            got = list(cut_clips("sayed", os.path.join(d, "s*/manifest.tsv")))
        self.assertEqual([(r, a, os.path.basename(p), s, h) for r, a, p, s, h in got],
                         [("sayed", "1:1", "001001.wav", 2.0, ""), ("sayed", "2:1", "002001.wav", 4.0, "1-1,1-1")])


class Splits(unittest.TestCase):
    def test_a_held_out_reciter_is_all_test_and_the_rest_mostly_train(self):
        self.assertEqual(split_of("aljazaery", "2:255", test={"aljazaery"}), "test")
        splits = [split_of("anoun", f"2:{a}", test={"aljazaery"}) for a in range(1, 287)]
        self.assertTrue(0 < splits.count("dev") < 20)
        self.assertEqual(splits, [split_of("anoun", f"2:{a}", test={"aljazaery"}) for a in range(1, 287)])  # stable


if __name__ == "__main__":
    unittest.main()
