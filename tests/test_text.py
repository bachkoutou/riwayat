import os
import unittest

from phonemizer.text import clean_words, letters, load_kfgqpc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WARSH = os.path.join(ROOT, "data", "raw", "kfgqpc", "warshData_v10.json")
HAFS = os.path.join(ROOT, "data", "raw", "kfgqpc", "hafsData_v18.json")


class CleanWords(unittest.TestCase):
    def test_drops_ayah_number_and_spaces(self):
        self.assertEqual(
            clean_words("اِ۬لْحَمْدُ لِلهِ رَبِّ اِ۬لْعَٰلَمِينَ\xa0١"),
            ["اِ۬لْحَمْدُ", "لِلهِ", "رَبِّ", "اِ۬لْعَٰلَمِينَ"],
        )

    def test_drops_hizb_sajdah_and_rtl_marks(self):
        self.assertEqual(clean_words("۞ يَسْجُدُونَۖ۩ يَٰٓأَيُّهَا‏ ١٢"), ["يَسْجُدُونَۖ", "يَٰٓأَيُّهَا"])

    def test_keeps_every_other_mark(self):
        self.assertEqual(clean_words("مُوس۪ىٰٓ عَلَيْهِمُۥٓ ٥"), ["مُوس۪ىٰٓ", "عَلَيْهِمُۥٓ"])


class Letters(unittest.TestCase):
    def test_drops_marks_in_any_order(self):
        self.assertEqual(letters("لِّلْمُتَّقِينَ"), "للمتقين")
        self.assertEqual(letters("\u0644\u0650\u0651"), letters("\u0644\u0651\u0650"))

    def test_drops_tatweel_and_keeps_yeh_barree(self):
        # As KFGQPC writes it: alif + madda mark (U+0627 U+0653), not the single letter آ (U+0622).
        self.assertEqual(letters("بِـَٔايَٰتِنَ\u0627\u0653"), "بايتنا")
        self.assertEqual(letters("فِے"), "فے")


@unittest.skipUnless(os.path.exists(WARSH), "KFGQPC Warsh text not downloaded")
class LoadWarsh(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ayahs = load_kfgqpc(WARSH)

    def test_madani_count(self):
        self.assertEqual(len(self.ayahs), 6214)

    def test_fatiha_starts_without_basmala(self):
        a = self.ayahs[(1, 1)]
        self.assertEqual(a.words[0], "اِ۬لْحَمْدُ")
        self.assertEqual(len(a.words), 4)

    def test_baqara_1_joins_hafs_1_and_2(self):
        # KFGQPC's mark order (shadda before kasra) is kept as is: the text is never normalized.
        alif_lam_mim = "\u0623\u064e\u0644\u064e\u0653\u0645\u0651\u0653\u0650\u06d6"
        self.assertEqual(self.ayahs[(2, 1)].words[:2], [alif_lam_mim, "ذَٰلِكَ"])
        self.assertEqual(letters(self.ayahs[(2, 1)].words[-1]), "للمتقين")

    def test_page_is_kept(self):
        self.assertEqual(self.ayahs[(1, 1)].page, 1)
        self.assertEqual(self.ayahs[(1, 1)].last_page, 0)

    def test_ayah_across_two_pages(self):
        across = [a for a in self.ayahs.values() if a.last_page]
        self.assertTrue(across)
        self.assertTrue(all(a.last_page == a.page + 1 for a in across))


@unittest.skipUnless(os.path.exists(HAFS), "KFGQPC Hafs text not downloaded")
class LoadHafs(unittest.TestCase):
    def test_kufan_count_and_basmala(self):
        ayahs = load_kfgqpc(HAFS)  # this file names the surah field "sora"
        self.assertEqual(len(ayahs), 6236)
        self.assertEqual(letters(ayahs[(1, 1)].words[0]), "بسم")


if __name__ == "__main__":
    unittest.main()
