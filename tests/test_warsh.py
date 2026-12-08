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

    def test_doubled_lam_before_a_sukun(self):  # 2:163 «اِ۬ليْلِ»: the lam the text leaves unmarked is doubled, with fatha
        self.assertEqual(warsh("وَاخْتِلَٰفِ", "اِ۬ليْلِ", "وَالنَّهَارِ"), ["وaختiلAفi", "لaيلi", "وaنaهAر"])
        self.assertEqual(warsh("وَاليْلِ", "إِذَا"), ["وaلaيلi", "ءiذA"])  # 92:1

    def test_doubled_lam_after_the_prefix_li(self):  # 2:78 «لِّلذِينَ»: no alif, the same unmarked lam
        self.assertEqual(warsh("فَوَيْلٞ", "لِّلذِينَ", "يَكْتُبُونَ"), ["فaوaيلu", "لiلaذIنa", "يaكتuبUن"])

    def test_unmarked_alif_after_a_prefix_before_an_unmarked_letter(self):  # 2:59 «فَانفَجَرَتْ»: hamzat al-wasl
        self.assertEqual(warsh("فَانفَجَرَتْ", "مِنْهُ"), ["فaںفaجaرaت", "مiنه"])
        self.assertEqual(warsh("فَانظُرْ", "إِلَيْهِ"), ["فaںظuر", "ءiلaيه"])

    def test_the_oath_ta_before_the_name_of_allah(self):  # 12:73 «تَاللَّهِ»: hamzat al-wasl; 4:104 «تَالَمُونَ» keeps aa
        self.assertEqual(warsh("قَالُواْ", "تَاللَّهِ", "لَقَدْ"), ["قAلU", "تaلAهi", "لaقaد"])
        self.assertEqual(warsh("فَإِنَّهُمْ", "يَالَمُونَ", "كَمَا", "تَالَمُونَ"), ["فaءiنaهuم", "يAلaمUنa", "كaمA", "تAلaمUن"])

    def test_tanwin_written_on_the_alif(self):  # 20:9, 76:2
        self.assertEqual(warsh("نَاراٗ", "فَقَالَ"), ["نAرaں", "فaقAل"])
        self.assertEqual(warsh("سَمِيعاَۢ", "بَصِيراًۖ"), ["سaمIعaم", "بaصIرA"])

    def test_plural_mim_vowel_and_ibdal(self):  # 2:5
        self.assertEqual(warsh("عَلَيْهِمُۥٓ", "ءَآنذَرْتَهُمُۥٓ", "أَمْ"), ["عaلaيهiمU", "ءAںذaرتaهuمU", "ءaم"])

    def test_two_hamzas_across_words(self):  # 2:30: the text writes «ان» bare
        self.assertEqual(warsh("هَٰٓؤُلَآءِ", "ان", "كُنتُمْ"), ["هAءuلAءi", "ٴiں", "كuںتuم"])



class FromTheSample(unittest.TestCase):
    """Cases found by reading the phonemizer's output on the whole sample."""

    def test_ayah_start_ignores_the_vowel_written_on_wasl(self):  # 1:1, 1:5: that vowel is the previous word's
        self.assertEqual(warsh("اِ۬لْحَمْدُ", "لِلهِ"), ["ءaلحaمدu", "لiلAه"])
        self.assertEqual(warsh("اُ۪هْدِنَا", "اَ۬لصِّرَٰطَ"), ["ءiهدiنa", "صiرAط"])

    def test_name_of_allah_without_shadda(self):  # 1:1
        self.assertEqual(warsh("رَبِّ", "لِلهِ", "رَبِّ"), ["رaبi", "لiلAهi", "رaب"])

    def test_opening_letters_vowelled(self):  # 2:1, 20:1
        self.assertEqual(warsh("أَلَٓمِّٓۖ", "ذَٰلِكَ"), ["ءaلiفلAمIم", "ذAلiك"])
        self.assertEqual(warsh("طَه۪ۖ", "مَآ"), ["طAهE", "مA"])

    def test_low_mark_with_a_vowel_after_is_naql(self):  # 2:13: خَلَوِ اِ۪لَيٰ
        self.assertEqual(warsh("خَلَوِاْ", "اِ۪لَيٰ", "شَيَٰطِينِهِمْ"), ["خaلaوi", "لA", "شaيAطIنiهiم"])

    def test_stop_on_ya_with_fatha(self):  # 20:13: لِذِكْرِيَ at the ayah's end
        self.assertEqual(warsh("لِذِكْرِيَ"), ["لiذiكرI"])

    def test_sukun_then_doubled_letter_merges(self):  # 2:7: مَنْ يَّقُولُ
        self.assertEqual(warsh("مَنْ", "يَّقُولُ", "ءَامَنَّا"), ["مa", "يaقUلu", "ءAمaنA"])

    def test_ya_with_sukun_then_hamza(self):  # 76:1: شَئْاٗ مَّذْكُوراً
        self.assertEqual(warsh("شَئْاٗ", "مَّذْكُوراً"), ["شaيءa", "مaذكUرA"])



class FromTheDifferences(unittest.TestCase):
    """Cases found by reading the list of differences (tools/differences.py)."""

    def test_tanwin_takes_the_vowel_written_on_the_next_alif(self):  # 20:21: ءَايَةً اُ۟خْر۪ىٰ
        self.assertEqual(warsh("ءَايَةً", "اُ۟خْر۪ىٰ"), ["ءAيaتaنu", "خرE"])

    def test_naql_of_a_long_aa(self):  # 20:21-22, 53:18: سُوٓءٍ اٰيَةً, مِنَ اٰيَٰتِ
        self.assertEqual(warsh("سُوٓءٍ", "اٰيَةً", "اُ۟خْر۪ىٰ"), ["سUءiنA", "يaتaنu", "خرE"])
        self.assertEqual(warsh("مِنَ", "اٰيَٰتِ", "رَبِّهِ"), ["مiنA", "يAتi", "رaبiه"])

    def test_alif_before_a_doubled_letter_is_wasl(self):  # 2:23, 20:15
        self.assertEqual(warsh("فَاتَّقُواْ", "اُ۬لنَّارَ"), ["فaتaقu", "نAر"])

    def test_ana_alif_only_before_hamza(self):  # 20:12 / 20:11 (Warsh)
        self.assertEqual(warsh("إِنِّيَ", "أَنَا", "رَبُّكَ"), ["ءiنiيa", "ءaنa", "رaبuك"])
        self.assertEqual(warsh("أَنَآ", "أُحْيِۦ", "وَأُمِيتُۖ"), ["ءaنA", "ءuحيI", "وaءuمIت"])  # 2:257: madda before hamza

    def test_two_hamzas_marked_on_the_second_word(self):  # 2:12: اُ۬لسُّفَهَآءُ اَ۬لَا
        self.assertEqual(warsh("ءَامَنَ", "اَ۬لسُّفَهَآءُۖ", "اَ۬لَآ", "إِنَّهُمْ"), ["ءAمaنa", "سuفaهAءu", "ٴaلA", "ءiنaهuم"])



class FromTheWholeText(unittest.TestCase):
    """The only words of the whole Warsh text whose spelling the rules above did not cover (inventory test)."""

    def test_naql_inside_a_word_after_a_prefix(self):  # 7:97
        self.assertEqual(warsh("أَوَاَمِنَ", "أَهْلُ", "اُ۬لْقُر۪ىٰٓ")[:2], ["ءaوaمiنa", "ءaهلu"])

    def test_hamza_after_kasra_changed_to_ya(self):  # 19:18 «لِيَهَبَ» (draft: ask the reciters)
        self.assertEqual(warsh("رَبِّكِ", "لِاَهَبَ", "لَكِ")[1], "لiيaهaبa")

    def test_tanwin_on_a_final_alif_without_its_small_mim(self):  # 43:58, the only «اَ» without «ۢ» before ب
        self.assertEqual(warsh("جَدَلاَۖ", "بَلْ", "هُمْ")[0], "جaدaلaم")


    def test_softened_hamza_keeps_its_own_kasra(self):  # 21:45 «اُ۬لدُّعَآءَ ا۪ذَا»: the mark below, no vowel written
        self.assertEqual(warsh("اُ۬لدُّعَآءَ", "ا۪ذَا", "مَا")[1], "ٴiذA")
        self.assertEqual(warsh("ا۪ذَا"), ["ءiذA"])  # said alone


if __name__ == "__main__":
    unittest.main()


class IdghamAcrossWords(unittest.TestCase):  # 2:18 «وَرَعْدٞ وَبَرْقٞ يَجْعَلُونَ»
    def test_the_tanwin_merges_and_the_next_letter_is_doubled(self):
        from phonemizer.core import ayah_detail
        d = ayah_detail(["وَرَعْدٞ", "وَبَرْقٞ", "يَجْعَلُونَ", "أَصَٰبِعَهُمْ"], mushaf="warsh")
        self.assertEqual([x["sounds"] for x in d[:3]], ["وaرaعدu", "وaبaرقu", "يaجعaلUنa"])
        self.assertIn("idgham", d[0]["rules"])  # into the waw
        self.assertIn("idgham", d[1]["rules"])  # into the ya
        self.assertIn(0, d[1]["gem"])  # «وَّبَرْقٌ»: the waw doubled
        self.assertIn(0, d[2]["gem"])  # «يَّجْعَلُونَ»: the ya doubled
