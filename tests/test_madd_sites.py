import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from madd_sites import sites  # noqa: E402


class Sites(unittest.TestCase):
    def test_leen_before_a_hamza_and_munfasil_at_a_word_end_before_a_hamza(self):
        # «شَيْءٍ»: its ya is leen (6) before a hamza; «بِمَآ أُنزِلَ»: the alif of «بما» is munfasil (2).
        ayah = {"s": 2, "a": 4, "p": "بiمA|ءunزiلa|شaيءin", "aux": {"madd": "0002000000000006000"}}
        self.assertEqual(sites(ayah), [[3, "m"], [15, "l"]])

    def test_a_leen_mark_not_before_a_hamza_is_left_out(self):
        # A leen at a stop («خَوْفٌ» at an ayah's end) is not the Warsh lengthening before a hamza.
        ayah = {"s": 106, "a": 4, "p": "خaوف", "aux": {"madd": "0060"}}
        self.assertEqual(sites(ayah), [])

    def test_the_whole_reference_gives_the_two_exceptions_no_leen(self):
        out = os.path.join(tempfile.mkdtemp(), "madd-sites.json")
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools/madd_sites.py"),
                        os.path.join(ROOT, "out/tilawati-warsh/reference-warsh.json"), out], check=True, capture_output=True)
        d = json.load(open(out, encoding="utf-8"))
        self.assertEqual(d["version"], "madd-sites-v1")
        p, s = d["ayahs"]["2:19"]  # «مِّن كُلِّ شَيْءٍ»… : a leen in Al-Baqara 19
        self.assertIn("l", [k for _, k in s])
        self.assertNotIn("l", [k for _, k in d["ayahs"].get("18:57", ["", []])[1]])  # «مَوْئِلًا»: not lengthened
        self.assertEqual(p[s[0][0]] in "AIUويی", True)


if __name__ == "__main__":
    unittest.main()
