"""Reference entries in the shape of Tilawa's ref-v3: sounds, word offsets, aux (gem, madd), stopping forms."""
import os
import unittest

from phonemizer.reference import ayah_entry
from phonemizer.text import load_kfgqpc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HAFS = os.path.join(ROOT, "data", "raw", "kfgqpc", "hafsData_v18.json")


@unittest.skipUnless(os.path.exists(HAFS), "Hafs text not downloaded (data/raw/)")
class HafsLikeTilawa(unittest.TestCase):
    """Expected values copied from Tilawa's ref-v3 (@tilawa/core 2.0.1)."""

    @classmethod
    def setUpClass(cls):
        cls.hafs = load_kfgqpc(HAFS)

    def entry(self, s, a):
        return ayah_entry(s, a, self.hafs[(s, a)].words, mushaf="hafs")

    def test_1_4(self):
        e = self.entry(1, 4)
        self.assertEqual(e["p"], "مAلiكi|يaومi|دIن")
        self.assertEqual(e["o"], [0, 7, 13])
        self.assertEqual(e["aux"]["gem"], "0000000000000100")
        self.assertEqual(e["aux"]["madd"], "0100000000000050")
        self.assertEqual(e["waqf"], [["مAلiك"], ["يaوم"], ["دIن"]])
        self.assertEqual(e["wm"], [0, 6, 5])
        self.assertEqual(e["iso"], [["مAلiك"], ["يaوم"], ["ءaدIن"]])
        self.assertEqual(e["we"], "دIنi")

    def test_2_6(self):
        e = self.entry(2, 6)
        self.assertEqual(e["aux"]["gem"], "0010010000000000000000000000000000000000000000000000000000000000000000000000000")
        self.assertEqual(e["aux"]["madd"], "0000000010000000010000300000000000000000000000000000000000000000000001000000050")
        self.assertEqual(e["wm"], [0, 5, 1, 7, 0, 0, 0, 0, 0, 1, 5])
        self.assertEqual(e["we"], "يuءمiنUنa")

    def test_other_aux_rows_are_zeros_of_the_same_length(self):
        e = self.entry(1, 4)
        for k in ("tafkheem", "ghunna", "qalqalah"):
            self.assertEqual(e["aux"][k], "0" * len(e["p"]))


class Warsh(unittest.TestCase):
    def test_madd_al_badal_has_its_own_class(self):  # 2:12 «ءَامَنَ»: a long vowel after a hamza (Warsh: 2, 4 or 6)
        e = ayah_entry(2, 12, ["كَمَآ", "ءَامَنَ", "اَ۬لنَّاسُ"], mushaf="warsh")
        self.assertEqual(e["p"], "كaمA|ءAمaنa|نAس")
        self.assertEqual(e["aux"]["madd"][:7], "0002008")

    def test_naql_word_said_alone_gets_its_hamza(self):
        e = ayah_entry(23, 1, ["قَدَ", "اَفْلَحَ", "اَ۬لْمُومِنُونَ"], mushaf="warsh")
        self.assertEqual(e["iso"][1], ["ءaفلaح"])


if __name__ == "__main__":
    unittest.main()
