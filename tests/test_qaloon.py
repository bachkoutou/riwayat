"""Qalun: what the KFGQPC Qalun text spells or marks, turned into sounds (docs/specs/2026-12-03-qalun-in-the-app.md).

The Qalun text uses the same marks as the Warsh text, and writes Qalun's own readings into its spelling (the hamza
kept, no silah of the plural mim, no imala, a short madd munfasil). All expected sounds here are Claude's DRAFT
reading of the text, to be confirmed by the Qalun reciter. Words are taken from the text by their place (Madani
numbering, as the Warsh text).
"""
import os
import unittest

from phonemizer.core import ayah_detail
from phonemizer.text import load_kfgqpc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QALOON = os.path.join(ROOT, "data/raw/kfgqpc/QaloonData_v10.json")
WARSH = os.path.join(ROOT, "data/raw/kfgqpc/warshData_v10.json")


@unittest.skipUnless(os.path.exists(QALOON) and os.path.exists(WARSH), "KFGQPC texts not downloaded (data/raw/)")
class Qaloon(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.texts = {"qaloon": load_kfgqpc(QALOON), "warsh": load_kfgqpc(WARSH)}

    def word(self, ref, riwayah="qaloon"):
        s, a, w = map(int, ref.split(":"))
        return ayah_detail(self.texts[riwayah][(s, a)].words, mushaf=riwayah)[w - 1]

    def said(self, ref, riwayah="qaloon"):
        return self.word(ref, riwayah)["sounds"]

    # What the text already spells: read as written, by the code shared with Warsh.
    def test_the_hamza_is_kept_and_the_plural_mim_has_no_silah(self):
        self.assertEqual(self.said("2:2:2"), "يuءمiنUنa")  # «يُؤْمِنُونَ»; Warsh «يُومِنُونَ»
        self.assertEqual(self.said("2:5:5"), "عaلaيهiم")  # «عَلَيْهِمْ»; Warsh «عَلَيْهِمُۥٓ»
        self.assertEqual(self.said("2:28:16"), "وaهوa")  # «وَهْوَ»

    def test_two_hamzas_across_words_with_the_same_vowel(self):
        self.assertEqual(self.said("4:43:27"), "جA")  # «جَا أَحَدٞ»: with fatha, the first is dropped
        self.assertEqual(self.said("4:22:7"), "نiسAٴi")  # «النِّسَآ۟ إِلَّا»: with kasra, the first is softened
        self.assertEqual(self.said("4:22:8"), "ءiلA")
        self.assertIn("two-hamzas-across-words", self.word("4:22:7")["rules"])

    # «أَنَا»: the alif is said before a hamza (then it is a madd munfasil), not before another letter.
    def test_ana_before_a_hamza_and_before_another_letter(self):
        self.assertEqual(self.said("6:165:6"), "وaءaنA")  # «وَأَنَا أَوَّلُ»
        self.assertEqual(self.said("20:11:2"), "ءaنa")  # «أَنَا رَبُّكَ»
        self.assertEqual(self.said("4:65:2"), "ءaنA")  # «أَنَّا كَتَبْنَا»: not «أنا»
        self.assertTrue(self.said("2:285:19").endswith("نA"))  # «أَخْطَأْنَا»

    def test_an_alif_before_a_sukun_at_the_end_of_a_word_is_said(self):
        self.assertEqual(self.said("6:164:5"), "وaمaحيAي")  # «وَمَحْيَايْ»
        self.assertEqual(self.said("17:62:1"), "قAل")  # «قَالْ»

    def test_the_low_mark_in_qalun(self):
        self.assertEqual(self.said("9:110:17")[:2], "هE")  # «هَارٍ»: imala
        self.assertIn("ikhtilas", self.word("2:270:4")["rules"])  # «فَنِعِمَّا»: the kasra said briefly
        self.assertNotIn("imala", self.word("2:270:4")["rules"])

    # Two hamzas in one word: the second is softened; Qalun puts an alif between them (idkhal), Warsh doesn't.
    def test_two_hamzas_in_one_word(self):
        self.assertEqual(self.said("6:20:19"), "ءAٴiنaكuم")  # «أَٰئِنَّكُمْ»
        self.assertEqual(self.said("6:20:19", "warsh"), "ءaٴiنaكuم")  # «أَئِنَّكُمْ»
        self.assertEqual(self.said("13:5:5"), "ءAٴiذA")  # «أَٰ۟ذَا»: the second hamza isn't written
        self.assertEqual(self.said("13:5:5", "warsh"), "ءaٴiذA")
        self.assertEqual(self.said("38:7:1"), "ءAٴuںزiلa")  # «أَٰ۟نزِلَ»: a passive verb: damma
        self.assertEqual(self.said("3:15:2"), "ءAٴuنaبiءuكuم")  # «أَٰوْ۟نَبِّئُكُم»
        self.assertTrue(self.said("9:12:11").startswith("ءaٴiم"))  # «أَئِمَّةَ»: no alif between
        self.assertTrue(self.said("9:12:11", "warsh").startswith("ءaٴiم"))
        self.assertIn("two-hamzas-in-word", self.word("6:20:19")["rules"])

    def test_an_ayah_starting_on_hamzat_al_wasl_before_a_doubled_letter(self):
        self.assertTrue(self.said("6:107:1").startswith("ءiت"))  # «اِتَّبِعْ»
        self.assertTrue(self.said("6:107:1", "warsh").startswith("ءiت"))

    def test_a_small_ya_with_its_own_vowel_is_a_ya(self):  # 27:37 «ءَاتَيٰنِۦَ اَ۬للَّهُ»: آتانِيَ الله
        self.assertEqual(self.said("27:37:8"), "ءAتAنiيa")
        self.assertEqual(self.said("27:37:8", "warsh"), "ءAتEنiيa")


if __name__ == "__main__":
    unittest.main()
