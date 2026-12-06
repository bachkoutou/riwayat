import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from hafs_to_warsh import ayah_map  # noqa: E402


def ayahs(surah, *texts):
    return [{"s": surah, "a": i + 1, "w": t.split()} for i, t in enumerate(texts)]


class HafsToWarsh(unittest.TestCase):
    def test_a_hafs_ayah_is_the_warsh_ayah_with_the_same_words(self):
        hafs = ayahs(2, "الٓمٓ", "ذَٰلِكَ ٱلْكِتَٰبُ لَا رَيْبَ", "ٱلَّذِينَ يُؤْمِنُونَ")
        warsh = ayahs(2, "الٓمٓ ذَٰلِكَ اَ۬لْكِتَٰبُ لَا رَيْبَ", "اَ۬لَّذِينَ يُومِنُونَ")
        self.assertEqual(ayah_map(hafs, warsh), {"2:1": None, "2:2": None, "2:3": "2:2"})

    def test_a_word_spelled_as_two_in_one_reading_does_not_shift_the_rest(self):
        hafs = ayahs(15, "رُّبَمَا يَوَدُّ", "ذَرْهُمْ يَأْكُلُوا۟")
        warsh = ayahs(15, "رُّبَمَا يَوَدُّ", "ذَرْهُمْ يَاكُلُواْ")
        self.assertEqual(ayah_map(hafs, warsh), {"15:1": "15:1", "15:2": "15:2"})
        hafs = ayahs(37, "سَلَٰمٌ عَلَىٰٓ إِلْ يَاسِينَ", "إِنَّا كَذَٰلِكَ")
        warsh = ayahs(37, "سَلَٰمٌ عَلَىٰٓ ءَالِ يَاسِينَ", "إِنَّا كَذَٰلِكَ")
        self.assertEqual(ayah_map(hafs, warsh)["37:2"], "37:2")


if __name__ == "__main__":
    unittest.main()
