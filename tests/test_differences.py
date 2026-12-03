"""The list of differences: words line up by their letters, whatever the spelling of hamza and alif."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
from differences import align, distinct_forms, key  # noqa: E402


def w(text):
    return ("ref", text, "", [])


class Differences(unittest.TestCase):
    def test_key_ignores_hamza_and_alif_spelling(self):
        self.assertEqual(key("يُؤْمِنُونَ"), key("يُومِنُونَ"))
        self.assertEqual(key("ٱلۡأَرۡضِ"), key("اِ۬لَارْضِ"))
        self.assertEqual(key("مَٰلِكِ"), key("مَلِكِ"))

    def test_align_pairs_a_changed_word_and_leaves_an_extra_one_alone(self):
        hafs = [w("قَدۡ"), w("أَفۡلَحَ"), w("ٱلۡمُؤۡمِنُونَ")]
        warsh = [w("قَدَ"), w("اَفْلَحَ"), w("اَ۬لْمُومِنُونَ")]
        self.assertEqual(align(hafs, warsh), [(0, 0), (1, 1), (2, 2)])
        self.assertEqual(align([w("هُوَ")], [w("هُوَ"), w("زِيَادَةٌ")]), [(0, 0), (None, 1)])

    def test_same_sounds_are_one_form_with_all_their_riwayat(self):
        forms = {"حفص": ("1:4:1", "مَٰلِكِ", "مAلiكi"), "ورش": ("1:3:1", "مَلِكِ", "مaلiكi"),
                 "قالون": ("1:3:1", "مَلِكِ", "مaلiكi")}
        out = distinct_forms(forms)
        self.assertEqual(sorted(out), ["مAلiكi", "مaلiكi"])
        self.assertEqual([n for n, _ in out["مaلiكi"]], ["ورش", "قالون"])


if __name__ == "__main__":
    unittest.main()
