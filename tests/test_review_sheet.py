import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
from review_sheet import readable  # noqa: E402


class Readable(unittest.TestCase):
    def test_vowels_long_vowels_and_sukun(self):
        self.assertEqual(readable("ءaلحaمدu"), "ءَلْحَمْدُ")
        self.assertEqual(readable("مUسE"), "مُوسَ۪ا")

    def test_nasal_and_softened_hamza_kept(self):
        self.assertEqual(readable("تuںذiرهuم"), "تُںْذِرْهُمْ")
        self.assertEqual(readable("ٴiں"), "ٴِںْ")


if __name__ == "__main__":
    unittest.main()
