import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "train"))
import tempfile  # noqa: E402
from build_dataset import CUT, cut_clips, hafs_clips, ref_paths, split_of, target, TEST_RECITERS  # noqa: E402

# Two words: «اِ۬لْحَمْدُ لِلهِ» as our reference writes them (sounds, word offsets, pausal forms).
AYAH = {"s": 1, "a": 2, "w": ["اِ۬لْحَمْدُ", "لِلهِ", "رَبِّ"], "p": "ءaلحaمدu|لiلAهi|رaب", "o": [0, 9, 16],
        "waqf": [["ءaلحaمد"], ["لiلAه"], ["رaب"]]}


class References(unittest.TestCase):
    def test_the_taqlil_dataset_reads_the_taqlil_references_hafs_s_unchanged(self):
        today, taqlil = ref_paths(False), ref_paths(True)
        self.assertTrue(today["warsh"].endswith("out/tilawati-warsh/reference-warsh.json"))
        self.assertTrue(taqlil["warsh"].endswith("out/taqlil-warsh/reference-warsh.json"))
        self.assertTrue(taqlil["qalun"].endswith("out/taqlil-qalun/reference-qalun.json"))
        self.assertEqual(today["hafs"], taqlil["hafs"])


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


class HafsRecitations(unittest.TestCase):
    def test_every_ayah_file_of_a_hafs_reciter_is_a_clip_of_his_reciter_named_hafs(self):
        # Verse-by-verse Hafs (EveryAyah): SSSAAA.mp3, labeled with Tilawa's Hafs reference, what was recited.
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "Husary_128kbps"))
            for name in ["002003.mp3", "002004.mp3", "readme.txt"]:
                open(os.path.join(d, "Husary_128kbps", name), "w").close()
            got = list(hafs_clips(d, {"hafs_husary": "Husary_128kbps", "hafs_absent": "Nobody_64kbps"}))
        self.assertEqual([(r, a, os.path.basename(p)) for r, a, p in got],
                         [("hafs_husary", "2:3", "002003.mp3"), ("hafs_husary", "2:4", "002004.mp3")])

    def test_one_hafs_voice_is_held_out_to_measure_the_hafs_readings_caught(self):
        self.assertIn("hafs_minshawy", TEST_RECITERS)
        self.assertEqual(split_of("hafs_minshawy", "2:3"), "test")


class QalunRecitations(unittest.TestCase):
    def test_the_three_qalun_recitations_are_cut_clips_labeled_qalun(self):
        # Al-Husary, Rajab and Al-Maghribi, one file per surah, cut into ayahs with Qalun's text.
        for r in ("qalun_husary", "qalun_rajab", "qalun_maghribi"):
            pattern, riwayah = CUT[r]
            self.assertEqual(riwayah, "qalun")
            self.assertIn(f"data/work/{r.replace('_', '-')}/s*/manifest.tsv", pattern)
        self.assertEqual(CUT["sayed"][1], "warsh")

    def test_one_qalun_voice_is_held_out(self):
        self.assertEqual(split_of("qalun_maghribi", "2:3"), "test")


class Splits(unittest.TestCase):
    def test_a_held_out_reciter_is_all_test_and_the_rest_mostly_train(self):
        self.assertEqual(split_of("aljazaery", "2:255", test={"aljazaery"}), "test")
        splits = [split_of("anoun", f"2:{a}", test={"aljazaery"}) for a in range(1, 287)]
        self.assertTrue(0 < splits.count("dev") < 20)
        self.assertEqual(splits, [split_of("anoun", f"2:{a}", test={"aljazaery"}) for a in range(1, 287)])  # stable


if __name__ == "__main__":
    unittest.main()
