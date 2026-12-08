"""The Warsh files for Tilawati v2 (docs/specs/2026-12-03-tilawati-warsh-experimental.md): quran.json,
quran-text.txt, mushaf.json and the engine's reference, in the shapes Tilawati reads, built from one source so the
words shown and the words the engine follows always agree."""
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from tilawati_files import build, clean  # noqa: E402

WARSH = os.path.join(ROOT, "data", "raw", "kfgqpc", "warshData_v10.json")
INVENTORY = os.path.join(ROOT, "inventory", "riwayat-warsh-v0.json")
TILAWA_REF = os.path.join(ROOT, "spike", "node_modules", "@tilawa", "core", "assets", "ref-v3.json")

# Tilawati's splitDisplayWords (src/tilawa-demo/lib/quran-words.ts), as it will read our quran.json.
ATTACHED = re.compile(r"^[ۖ-ۜ۩]{1,2}$")


def split_display_words(text, surah, ayah):
    out = []
    for token in text.replace("﻿", "").split():
        if not token or token == "۞":
            continue
        if ATTACHED.match(token) and out:
            out[-1] += " " + token
        else:
            out.append(token)
    if ayah == 1 and surah not in (1, 9) and len(out) > 4:
        return out[4:]
    return out


class Clean(unittest.TestCase):
    def test_the_clean_text_has_no_marks(self):
        self.assertEqual(clean("اَ۬لْحَمْدُ لِلهِ رَبِّ اِ۬لْعَٰلَمِينَ"), "الحمد لله رب العلمين")


@unittest.skipUnless(all(map(os.path.exists, (WARSH, TILAWA_REF))), "texts or Tilawa not installed")
class Files(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = build(WARSH, INVENTORY, TILAWA_REF)
        cls.quran = cls.files["quran.json"]
        cls.ref = cls.files["reference-warsh.json"]
        cls.at = {(v["surah"], v["ayah"]): v for v in cls.quran}

    def test_the_text_follows_the_reference_ayah_by_ayah_and_word_by_word(self):
        self.assertEqual([(v["surah"], v["ayah"]) for v in self.quran], [(a["s"], a["a"]) for a in self.ref["ayahs"]])
        self.assertEqual(len(self.quran), 6214 + 1)  # the Madani count, with the basmala as 1:1 for the engine
        for v, a in zip(self.quran, self.ref["ayahs"]):
            self.assertEqual(split_display_words(v["text_uthmani"], v["surah"], v["ayah"]), a["w"], (v["surah"], v["ayah"]))

    def test_the_basmala(self):
        basmala = self.at[(1, 1)]["text_uthmani"]
        self.assertEqual(len(basmala.split()), 4)
        self.assertTrue(self.at[(1, 2)]["text_uthmani"].startswith("اِ۬لْحَمْدُ"))  # Warsh 1:1, moved by one
        self.assertTrue(self.at[(2, 1)]["text_uthmani"].startswith(basmala + " "))  # as Tilawati's quran.json
        self.assertFalse(self.at[(9, 1)]["text_uthmani"].startswith(basmala))
        self.assertEqual(clean(self.at[(2, 1)]["text_uthmani"]).split()[-1], "للمتقين")  # 2:1 is «الٓمٓ ذلك الكتاب… للمتقين»

    def test_names(self):
        self.assertEqual(self.at[(2, 5)]["surah_name"], "سُورَةُ البَقَرَة")
        self.assertEqual(self.at[(2, 5)]["surah_name_en"], "Al-Baqarah")
        self.assertNotRegex(self.at[(2, 5)]["text_clean"], "[ً-ٰٟۖ-ۭ]")

    def test_quran_text_is_the_text_one_ayah_a_line(self):
        lines = self.files["quran-text.txt"].split("\n")
        self.assertEqual(lines, [v["text_uthmani"] for v in self.quran])

    def test_the_mushaf_pages_and_juz(self):
        m = self.files["mushaf.json"]
        index = {(v["surah"], v["ayah"]): i for i, v in enumerate(self.quran)}
        self.assertEqual(len(m["pages"]), 604)
        self.assertEqual(m["pages"][:2], [0, index[(2, 1)]])  # al-Fatiha alone on page 1
        self.assertEqual(m["pages"], sorted(set(m["pages"])))
        self.assertEqual(len(m["juz"]), 30)
        self.assertEqual(m["juz"][:2], [0, m["juz"][1]])
        self.assertNotIn("lines", m)  # no line data: Tilawati breaks the lines itself
        self.assertEqual(m["verses"]["2:1"], self.at[(2, 1)]["text_uthmani"])
        self.assertIn("114:6", m["verses"])
        self.assertNotIn("50:1", m["verses"])

    def test_the_athman_where_the_mushaf_marks_them(self):
        # Each ۞ of the KFGQPC text starts an eighth of a hizb (Warsh is read by athman), and so does each juz': the
        # first ayah of each, in order. Some eighths start at a surah's beginning, unmarked: not listed.
        m = self.files["mushaf.json"]
        index = {(v["surah"], v["ayah"]): i for i, v in enumerate(self.quran)}
        self.assertEqual(m["athman"], sorted(set(m["athman"])))
        self.assertTrue(set(m["juz"]) <= set(m["athman"]))
        self.assertIn(index[(2, 25)], m["athman"])
        self.assertNotIn(index[(2, 24)], m["athman"])
        self.assertTrue(440 <= len(m["athman"]) <= 480, len(m["athman"]))

    def test_the_field_surahs_ayahs_and_words(self):
        f = self.files["field.json"]
        self.assertEqual(len(f["names"]), 114)
        self.assertEqual(f["namesAr"][1], "البَقَرَة")
        self.assertEqual(f["names"][1], "Al-Baqarah")
        self.assertEqual(f["ayahs"][:3], [8, 285, 200])  # al-Fatiha with the basmala; al-Baqara 285 (Madani)
        self.assertEqual(sum(f["ayahs"]), len(self.quran))
        self.assertEqual(f["words"], [len(a["w"]) for a in self.ref["ayahs"]])

    def test_the_reference_is_complete_and_in_tilawas_inventory(self):
        tokens = set(self.ref["inventory"]["compact_tokens"])
        for a in self.ref["ayahs"]:
            self.assertLessEqual(set(a["p"]) - {"|"}, tokens, (a["s"], a["a"]))
        json.dumps(self.ref)



QALOON = os.path.join(ROOT, "data", "raw", "kfgqpc", "QaloonData_v10.json")


@unittest.skipUnless(all(map(os.path.exists, (QALOON, TILAWA_REF))), "texts or Tilawa not installed")
class QalunFiles(unittest.TestCase):
    """The same files for Qalun (Abu Nashit, from al-Shatibiyya): Tilawati's third mushaf, every rule a draft."""

    @classmethod
    def setUpClass(cls):
        cls.files = build(QALOON, INVENTORY, TILAWA_REF, mushaf="qaloon")
        cls.quran = cls.files["quran.json"]
        cls.ref = cls.files["reference-qalun.json"]
        cls.at = {(v["surah"], v["ayah"]): v for v in cls.quran}

    def test_the_files_named_for_qalun(self):
        self.assertEqual(sorted(self.files), ["field.json", "mushaf.json", "quran-text.txt", "quran.json", "reference-qalun.json"])

    def test_the_qalun_text_and_reference_agree_word_by_word(self):
        self.assertEqual(len(self.quran), 6214 + 1)
        for v, a in zip(self.quran, self.ref["ayahs"]):
            self.assertEqual(split_display_words(v["text_uthmani"], v["surah"], v["ayah"]), a["w"], (v["surah"], v["ayah"]))

    def test_it_is_qaluns_text_not_warshs(self):
        self.assertIn("يُؤْمِنُونَ", self.at[(2, 2)]["text_uthmani"])  # the hamza kept (Warsh: «يُومِنُونَ»)
        self.assertTrue(self.at[(1, 2)]["text_uthmani"].startswith("اِ۬لْحَمْدُ"))
        self.assertEqual(self.ref["profile"]["rewaya"], "qaloon")
        self.assertIn("Abu Nashit", self.ref["profile"]["tariq"])
        self.assertIn("Qaloon", self.ref["source"])
        self.assertIn("Qaloon", self.files["mushaf.json"]["source"])

    def test_the_reference_is_in_tilawas_inventory(self):
        tokens = set(self.ref["inventory"]["compact_tokens"])
        for a in self.ref["ayahs"]:
            self.assertLessEqual(set(a["p"]) - {"|"}, tokens, (a["s"], a["a"]))



@unittest.skipUnless(all(map(os.path.exists, (WARSH, TILAWA_REF))), "texts or Tilawa not installed")
class TaqlilFiles(unittest.TestCase):
    def test_the_taqlil_reference_keeps_taqlil_and_the_rest_as_today(self):
        # For training the taqlil model (docs/plans/2026-12-08-taqlil.md): the same files, the reference with E.
        today = build(WARSH, INVENTORY, TILAWA_REF)["reference-warsh.json"]
        ref = build(WARSH, INVENTORY, TILAWA_REF, taqlil=True)["reference-warsh.json"]
        self.assertEqual(ref["inventory"]["id"], "riwayat-taqlil-v1")
        self.assertEqual(sum(a["p"].count("E") for a in ref["ayahs"]), 1855)
        self.assertEqual([a["p"].replace("E", "A") for a in ref["ayahs"]], [a["p"] for a in today["ayahs"]])

if __name__ == "__main__":
    unittest.main()
