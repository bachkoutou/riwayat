import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from taqlil_recording import items  # noqa: E402

WARSH = os.path.join(ROOT, "data", "raw", "kfgqpc", "warshData_v10.json")


@unittest.skipUnless(os.path.exists(WARSH), "KFGQPC texts not downloaded (data/raw/)")
class TaqlilItems(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = items(WARSH, n=40, max_words=12)

    def test_forty_short_ayahs_each_with_a_taqlil_word(self):
        self.assertEqual(len(self.items), 40)
        for it in self.items:
            self.assertLessEqual(len(it["words"]), 12)
            self.assertTrue(any(w["taqlil"] for w in it["words"]), it["id"])

    def test_no_ayah_twice_and_in_mushaf_order(self):
        ids = [tuple(map(int, it["id"].split(":"))) for it in self.items]
        self.assertEqual(len(set(ids)), len(ids))
        self.assertEqual(ids, sorted(ids))

    def test_the_commonest_taqlil_words_are_covered(self):
        said = {w["sounds"] for it in self.items for w in it["words"] if w["taqlil"]}
        for common in ("دuنيE", "مUسE", "نEرi"):  # الدنيا، موسى، النار
            self.assertTrue(any(common in s for s in said), common)

    def test_an_item_names_its_surah_and_ayah_and_keeps_the_mushaf_words(self):
        it = self.items[0]
        self.assertRegex(it["title"], r"^\S.* [٠-٩]+$")
        w = it["words"][0]
        self.assertEqual(set(w), {"id", "text", "sounds", "taqlil"})
        self.assertTrue(w["id"].startswith(it["id"] + ":"))


if __name__ == "__main__":
    unittest.main()
