"""Warsh: what the KFGQPC Warsh text spells or marks, turned into sounds.

All expected sounds here are Claude's DRAFT reading of the text, to be confirmed by the reciters.
New sounds (inventory riwayat-warsh-v0): e / E = short / long vowel with imala or taqlil; ٴ = softened hamza (tasheel).
"""
import unittest

from phonemizer.core import ayah_sounds


def warsh(*words):
    return ayah_sounds(list(words), mushaf="warsh")


class Naql(unittest.TestCase):
    def test_after_a_consonant_the_text_writes_the_vowel(self):  # 23:1
        self.assertEqual(warsh("قَدَ", "اَفْلَحَ", "اَ۬لْمُومِنُونَۖ"), ["قaدa", "فلaحa", "لمUمiنUن"])

    def test_after_tanwin_the_noon_takes_the_vowel(self):  # 20:9 (part)
        self.assertEqual(warsh("بِقَبَسٍ", "اَوَ", "اَجِدُ"), ["بiقaبaسiنa", "وa", "جiد"])

    def test_at_the_start_of_an_ayah_the_hamza_is_said(self):  # 76:2
        self.assertEqual(warsh("اِنَّا", "خَلَقْنَا"), ["ءiنA", "خaلaقنA"])

    def test_long_or_short_after_lam(self):  # 2:3, 2:30
        self.assertEqual(warsh("وَبِالَاخِرَةِ", "هُمْ"), ["وaبiلAخiرaتi", "هuم"])
        self.assertEqual(warsh("اَ۬لَاسْمَآءَ", "كُلَّهَا"), ["ءaلaسمAءa", "كuلaهA"])


class Imala(unittest.TestCase):
    def test_taqlil_long(self):  # 20:8
        self.assertEqual(warsh("وَهَلَ", "اَت۪يٰكَ", "حَدِيثُ", "مُوس۪ىٰٓ"), ["وaهaلa", "تEكa", "حaدIثu", "مUسE"])

    def test_before_a_kasra_ra(self):  # 20:9 (part)
        self.assertEqual(warsh("عَلَى", "اَ۬لنّ۪ارِ", "هُدىٗۖ"), ["عaلa", "نEرi", "هuدA"])

    def test_short_then_long(self):  # 20:9: رأى
        self.assertEqual(warsh("إِذْ", "ر۪ء۪ا", "نَاراٗ"), ["ءiذ", "رeءE", "نAرA"])


class Spelling(unittest.TestCase):
    def test_doubled_lam_of_alladhina(self):  # 2:2
        self.assertEqual(warsh("اَ۬لذِينَ", "يُومِنُونَ"), ["ءaلaذIنa", "يUمiنUن"])

    def test_tanwin_written_on_the_alif(self):  # 20:9, 76:2
        self.assertEqual(warsh("نَاراٗ", "فَقَالَ"), ["نAرaں", "فaقAل"])
        self.assertEqual(warsh("سَمِيعاَۢ", "بَصِيراًۖ"), ["سaمIعaم", "بaصIرA"])

    def test_plural_mim_vowel_and_ibdal(self):  # 2:5
        self.assertEqual(warsh("عَلَيْهِمُۥٓ", "ءَآنذَرْتَهُمُۥٓ", "أَمْ"), ["عaلaيهiمU", "ءAںذaرتaهuمU", "ءaم"])

    def test_two_hamzas_across_words(self):  # 2:30: the text writes «ان» bare
        self.assertEqual(warsh("هَٰٓؤُلَآءِ", "ان", "كُنتُمْ"), ["هAءuلAءi", "ٴiں", "كuںتuم"])


if __name__ == "__main__":
    unittest.main()
