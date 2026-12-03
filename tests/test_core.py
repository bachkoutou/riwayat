"""Word-to-sounds tests. Expected sounds for Hafs are copied from Tilawa's ref-v3 (quran-transcript), in its notation:
consonants as Arabic letters, short vowels a i u, long vowels A I U, the ikhfa nasal ں, a doubled letter written once."""
import unittest

from phonemizer.core import ayah_sounds


def hafs(*words):
    return ayah_sounds(list(words), mushaf="hafs")


class HafsBasics(unittest.TestCase):
    def test_fatiha_2(self):  # ayah start: hamzat al-wasl said; last word in its stopping form
        self.assertEqual(hafs("ٱلۡحَمۡدُ", "لِلَّهِ", "رَبِّ", "ٱلۡعَٰلَمِينَ"), ["ءaلحaمدu", "لiلAهi", "رaبi", "لعAلaمIن"])

    def test_sun_lam_and_silent_alif(self):  # 2:6 (part)
        self.assertEqual(hafs("إِنَّ", "ٱلَّذِينَ", "كَفَرُواْ", "سَوَآءٌ"), ["ءiنa", "لaذIنa", "كaفaرU", "سaوAء"])

    def test_tanwin_izhar_mid_ayah(self):
        self.assertEqual(hafs("سَوَآءٌ", "عَلَيۡهِمۡ"), ["سaوAءuن", "عaلaيهiم"])

    def test_ikhfa(self):
        self.assertEqual(hafs("ءَأَنذَرۡتَهُمۡ", "أَمۡ"), ["ءaءaںذaرتaهuم", "ءaم"])

    def test_mim_merging_into_mim(self):  # 2:10 (part): قُلُوبِهِم مَّرَضٞ
        self.assertEqual(hafs("فِي", "قُلُوبِهِم", "مَّرَضٞ", "فَزَادَهُمُ"), ["فI", "قuلUبiهi", "مaرaضuں", "فaزAدaهuم"])

    def test_madd_shortened_before_wasl(self):
        self.assertEqual(hafs("فِي", "ٱلۡأَرۡضِ"), ["فi", "لءaرض"])

    def test_tanwin_fath_at_stop(self):  # 20:10 ends ... هُدٗى
        self.assertEqual(hafs("عَلَى", "ٱلنَّارِ", "هُدٗى"), ["عaلa", "نAرi", "هuدA"])


    def test_pronoun_small_waw_and_ya(self):
        self.assertEqual(hafs("حَوۡلَهُۥ", "بِهِۦ", "شَيۡـًٔا"), ["حaولaهU", "بiهI", "شaيءA"])

    def test_wasl_inside_a_word(self):
        self.assertEqual(hafs("وَٱلَّذِينَ", "يُؤۡمِنُونَ"), ["وaلaذIنa", "يuءمiنUن"])

    def test_noon_merging_into_ya_unmarked(self):  # 2:8
        self.assertEqual(hafs("مَن", "يَقُولُ"), ["مa", "يaقUل"])

    def test_iqlab_small_mim_on_a_vowel(self):
        self.assertEqual(hafs("عَذَابٌ", "أَلِيمُۢ", "بِمَا"), ["عaذAبuن", "ءaلIمuم", "بiمA"])
        self.assertEqual(hafs("سَمِيعَۢا", "بَصِيرًا"), ["سaمIعaم", "بaصIرA"])

    def test_waw_with_small_alif_is_aa(self):
        self.assertEqual(hafs("ٱلصَّلَوٰةَ", "وَمِمَّا"), ["ءaصaلAتa", "وaمiمA"])

    def test_hamza_with_madda(self):
        self.assertEqual(hafs("وَبِٱلۡأٓخِرَةِ", "هُمۡ"), ["وaبiلءAخiرaتi", "هuم"])

    def test_opening_letters(self):
        self.assertEqual(hafs("الٓمٓ"), ["ءaلiفلAمIم"])
        self.assertEqual(hafs("طه"), ["طAهA"])


    def test_tanwin_before_wasl_takes_kasra(self):  # 2:61
        self.assertEqual(hafs("خَيۡرٌۚ", "ٱهۡبِطُواْ"), ["خaيرuنi", "هبiطU"])

    def test_tatweel_carrying_the_vowel(self):  # 19:79
        self.assertEqual(hafs("كـَلَّاۚ", "سَنَكۡتُبُ"), ["كaلA", "سaنaكتuب"])

    def test_stop_on_pronoun_ha(self):  # 74:55
        self.assertEqual(hafs("ذَكَرَهُۥ"), ["ذaكaرaه"])

    def test_stop_after_iqlab(self):
        self.assertEqual(hafs("سَبِيلَۢا"), ["سaبIلA"])
        self.assertEqual(hafs("عَلِيمُۢ"), ["عaلIم"])

    def test_small_high_ya_is_long_ii(self):  # 2:124
        self.assertEqual(hafs("إِبۡرَٰهِـۧمَ", "رَبُّهُۥ"), ["ءiبرAهIمa", "رaبuه"])  # stopping drops the pronoun's long vowel


if __name__ == "__main__":
    unittest.main()
