import os
import sys
import unicodedata
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
from review_sheet import readable  # noqa: E402


class Readable(unittest.TestCase):
    def test_vowels_long_vowels_and_sukun(self):
        self.assertEqual(readable("ءaلحaمدu"), "ءَلْحَمْدُ")
        self.assertEqual(readable("مUسE"), "مُوسَ۪ا")

    def test_doubled_letters_carry_a_shadda(self):
        nfc = lambda s: unicodedata.normalize("NFC", s)  # shadda and vowel: the same on screen in either order
        self.assertEqual(nfc(readable("رaحIم", gem=[0])), nfc("رَّحِيمْ"))
        self.assertEqual(nfc(readable("ءaرaحمAنi", gem=[2])), nfc("ءَرَّحْمَانِ"))
        self.assertEqual(nfc(readable("وaمiمA", gem=[4])), nfc("وَمِمَّا"))

    def test_a_long_madd_carries_a_madda_sign(self):
        self.assertEqual(readable("لAم", madd=[1]), "لَا" + chr(0x0653) + "مْ")

    def test_nasal_and_softened_hamza_kept(self):
        self.assertEqual(readable("تuںذiرهuم"), "تُںْذِرْهُمْ")
        self.assertEqual(readable("ٴiں"), "ٴِںْ")


if __name__ == "__main__":
    unittest.main()
