import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from app_content import audio_map, build, build_qaloon  # noqa: E402

WARSH = os.path.join(ROOT, "data", "raw", "kfgqpc", "warshData_v10.json")
HAFS = os.path.join(ROOT, "data", "raw", "kfgqpc", "hafsData_v18.json")
QALOON = os.path.join(ROOT, "data", "raw", "kfgqpc", "QaloonData_v10.json")
RULES = os.path.join(ROOT, "rules", "warsh.toml")


@unittest.skipUnless(os.path.exists(WARSH) and os.path.exists(HAFS), "KFGQPC texts not downloaded (data/raw/)")
class AudioMap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from phonemizer.text import load_kfgqpc
        cls.hafs, cls.warsh = load_kfgqpc(HAFS), load_kfgqpc(WARSH)
        cls.map = audio_map(cls.hafs, cls.warsh, [(1, 1, 7), (2, 1, 32), (20, 1, 24)])

    def test_files_in_warsh_numbering_are_taken_as_they_are(self):
        self.assertEqual(self.map["madani"][(2, 1)], {"files": ["002001.mp3"], "covers": [(2, 1)]})

    def test_hafs_numbering_joins_two_files_for_one_warsh_ayah(self):
        # Warsh 2:1 «الم ذلك الكتاب …» is Hafs 2:1 and 2:2
        self.assertEqual(self.map["hafs"][(2, 1)], {"files": ["002001.mp3", "002002.mp3"], "covers": [(2, 1)]})

    def test_one_hafs_file_covering_two_warsh_ayahs_says_so(self):
        # Hafs 1:7 «صراط الذين أنعمت عليهم غير …» is all of Warsh 1:6 and 1:7
        self.assertEqual(self.map["hafs"][(1, 7)], {"files": ["001007.mp3"], "covers": [(1, 6), (1, 7)]})
        self.assertEqual(self.map["hafs"][(1, 6)], {"files": ["001007.mp3"], "covers": [(1, 6), (1, 7)]})
        self.assertEqual(self.map["hafs"][(1, 5)], {"files": ["001006.mp3"], "covers": [(1, 5)]})

    def test_the_basmala_file_belongs_to_no_warsh_ayah_of_al_fatiha(self):
        self.assertEqual(self.map["hafs"][(1, 1)], {"files": ["001002.mp3"], "covers": [(1, 1)]})

    def test_every_warsh_ayah_of_the_sample_has_audio(self):
        for numbering in ("madani", "hafs"):
            self.assertEqual(len(self.map[numbering]), 7 + 32 + 24)


@unittest.skipUnless(os.path.exists(WARSH) and os.path.exists(HAFS) and os.path.exists(QALOON),
                     "KFGQPC texts not downloaded (data/raw/)")
class Content(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import tomllib
        from phonemizer.text import load_kfgqpc
        texts = {"hafs": load_kfgqpc(HAFS), "warsh": load_kfgqpc(WARSH), "qaloon": load_kfgqpc(QALOON)}
        with open(RULES, "rb") as f:
            rules = tomllib.load(f)["rules"]
        cls.docs = build(texts, rules, "test-version")
        with open(os.path.join(os.path.dirname(RULES), "qaloon.toml"), "rb") as f:
            own = tomllib.load(f)["rules"]
        cls.texts, cls.rules_all = texts, {"warsh": rules, "qaloon": own}

    def ayah(self, ref):
        return next(a for sec in self.docs["ayahs"]["sections"] for a in sec["ayahs"] if a["id"] == ref)

    def test_every_document_carries_the_content_version(self):
        for name, doc in self.docs.items():
            self.assertEqual(doc["version"], "test-version", name)

    def test_a_word_shows_the_text_how_it_is_said_and_its_rules(self):
        w = self.ayah("1:1")["words"][0]
        self.assertEqual(w["id"], "1:1:1")
        self.assertEqual(w["said"], "ءَلْحَمْدُ")
        self.assertIn("wasl-start", w["rules"])

    def test_long_vowels_beyond_two_counts_are_marked_with_their_madd(self):
        w = self.ayah("2:1")["words"][0]  # «أَلَٓمِّٓ»: lam and mim, madd lazim
        self.assertEqual([(m["kind"], m["counts"]) for m in w["madd"]], [("لازم", "٦ حركات"), ("لازم", "٦ حركات")])
        self.assertEqual(w["said"].count(chr(0x0653)), 2)
        plain = self.ayah("1:3")["words"][0]  # «مَلِكِ»: no long vowel
        self.assertEqual(plain["madd"], [])

    def test_a_natural_madd_is_not_listed(self):
        w = self.ayah("1:2")["words"][0]  # «الرحمن»: «ما» is tabii only
        self.assertEqual(w["madd"], [])

    def test_each_ayah_has_the_three_reciters_with_what_their_files_cover(self):
        audio = self.ayah("1:6")["audio"]
        self.assertEqual([a["reciter"] for a in audio], ["abdulbasit", "aldosary", "aljazaery"])
        self.assertEqual(audio[0]["files"], ["audio/abdulbasit/001006.mp3"])
        self.assertEqual(audio[1]["files"], ["audio/aldosary/001007.mp3"])
        self.assertEqual(audio[1]["covers"], ["1:6", "1:7"])

    def test_the_sample_has_102_ayahs_and_910_words(self):
        ayahs = [a for sec in self.docs["ayahs"]["sections"] for a in sec["ayahs"]]
        self.assertEqual(len(ayahs), 102)
        self.assertEqual(sum(len(a["words"]) for a in ayahs), 910)

    def test_rules_are_in_arabic_with_their_status(self):
        r = self.docs["rules"]["rules"]["naql"]
        self.assertTrue(r["name_ar"] and r["what_ar"])
        self.assertEqual(r["status"], "draft")

    def test_differences_list_each_form_with_its_texts(self):
        items = self.docs["differences"]["items"]
        self.assertEqual(len(items), 148)
        for item in items:
            self.assertTrue(item["forms"])
            for form in item["forms"]:
                self.assertTrue(set(form["from"]) <= {"hafs", "warsh", "qaloon"})

    def test_two_scripts_per_passage_correct_and_changed(self):
        # Skipped ayahs, repeats and early stops are cut from public recordings (step 4): only what needs a live
        # voice is recorded (asked by the user, 2026-12-03).
        scripts = self.docs["scripts"]["items"]
        kinds = {}
        for sc in scripts:
            kinds.setdefault(sc["passage"]["id"], []).append(sc["kind"])
        self.assertGreaterEqual(len(kinds), 6)
        for p, k in kinds.items():
            self.assertEqual(sorted(k), ["correct", "riwayah"], p)

    def test_changed_script_has_hafs_forms_and_one_word_swap_apart(self):
        diffs = {d["warsh"]: d for d in self.docs["differences"]["items"]}
        for sc in (x for x in self.docs["scripts"]["items"] if x["kind"] == "riwayah"):
            hafs = [m for m in sc["mistakes"] if m["type"] == "hafs_form"]
            swap = [m for m in sc["mistakes"] if m["type"] == "swap_word"]
            self.assertTrue(1 <= len(hafs) <= 5, sc["id"])
            self.assertEqual(len(swap), 1, sc["id"])
            self.assertEqual(len(sc["mistakes"]), len(hafs) + 1)
            ayahs = {a["id"] for a in sc["passage"]["ayahs"]}
            s_, a_, w_ = map(int, swap[0]["at"].split(":"))
            self.assertIn(f"{s_}:{a_}", ayahs)
            for m in hafs:
                ms, ma, mw = map(int, m["at"].split(":"))
                self.assertFalse(ma == a_ and abs(mw - w_) <= 1, (sc["id"], m["at"], swap[0]["at"]))
                forms = diffs[m["at"]]["forms"]
                warsh = next(f for f in forms if "warsh" in f["from"])
                self.assertNotEqual(m["read_as"]["code"], warsh["code"])
                self.assertNotEqual(m["read_as"]["text"], warsh["texts"]["warsh"])
                self.assertNotIn("/", m["read_as"]["text"])

    def test_al_hamdu_is_not_a_hafs_form_to_read(self):
        sc = next(x for x in self.docs["scripts"]["items"] if x["id"] == "1:1-7/riwayah")
        self.assertEqual([m["at"] for m in sc["mistakes"] if m["type"] == "hafs_form"], ["1:3:1"])

    @classmethod
    def qaloon(cls):
        if not hasattr(cls, "_q"):
            cls._q = build_qaloon(cls.texts, cls.rules_all, "test-version", cls.docs)
        return cls._q

    def test_the_word_to_swap_is_never_a_name_of_allah(self):  # الله، رب، الرحمن، الرحيم
        from phonemizer.text import letters
        for docs in (self.docs, self.qaloon()):
            for x in docs["scripts"]["items"]:
                for m in x["mistakes"]:
                    if m["type"] == "swap_word":
                        w = next(w for a in x["passage"]["ayahs"] for w in a["words"] if w["id"] == m["at"])
                        t = letters(w["text"]).replace("ٱ", "ا")
                        self.assertNotIn("لله", t, (x["id"], w["text"]))
                        self.assertFalse(t.lstrip("وفبل").startswith("رب"), (x["id"], w["text"]))
                        self.assertNotIn("رحم", t, (x["id"], w["text"]))

    def test_qalun_has_its_own_questions_and_the_same_differences(self):
        q = self.qaloon()
        self.assertEqual(sorted(q), ["ayahs", "differences", "questions", "rules", "scripts"])
        self.assertEqual(q["differences"]["items"], self.docs["differences"]["items"])
        ids = [x["id"] for x in q["questions"]["items"]]
        self.assertEqual(len(set(ids)), len(ids))
        self.assertTrue(all(i.startswith("qaloon-") for i in ids), ids)
        self.assertGreaterEqual(len(ids), 5)
        for x in q["questions"]["items"]:
            self.assertIn(x["kind"], ("choice", "text"))
            self.assertNotIn("ورش", x["text"])

    def test_qalun_words_come_from_the_qalun_text_read_in_qalun(self):
        words = {w["id"]: w for sec in self.qaloon()["ayahs"]["sections"] for a in sec["ayahs"] for w in a["words"]}
        self.assertEqual(words["2:2:2"]["code"], "يuءمiنUنa")  # «يُؤْمِنُونَ»
        self.assertEqual(words["1:6:4"]["code"], "عaلaيهiم")  # «عَلَيْهِمْ»: no silah
        self.assertEqual([(m["kind"], m["counts"]) for m in words["2:3:3"]["madd"]], [("منفصل", "حركتان (أو ٤)")])
        self.assertTrue(all(not a["audio"] for sec in self.qaloon()["ayahs"]["sections"] for a in sec["ayahs"]))
        self.assertEqual(words["2:5:6"]["madd"], [])  # «ءَٰا۬نذَرْتَهُمْ»: the alif between two hamzas is natural (2)

    def test_qalun_rules_are_the_shared_ones_and_qaluns_own(self):
        rules = self.qaloon()["rules"]["rules"]
        self.assertIn("wasl-start", rules)  # shared
        self.assertIn("ikhtilas", rules)  # Qalun's
        self.assertIn("المصحف", rules["silat-mim"]["what_ar"])  # Qalun's text, not Warsh's
        self.assertNotIn("naql", rules)

    def test_qalun_passages_ask_for_hafs_forms_that_differ_from_qaluns(self):
        diffs = {d["warsh"]: d for d in self.docs["differences"]["items"]}
        scripts = self.qaloon()["scripts"]["items"]
        self.assertEqual(len(scripts), 2 * len({x["passage"]["id"] for x in scripts}))
        changed = [x for x in scripts if x["kind"] == "riwayah"]
        self.assertTrue(any(m["type"] == "hafs_form" for x in changed for m in x["mistakes"]))
        for x in changed:
            for m in x["mistakes"]:
                if m["type"] == "hafs_form":
                    mine = next(f for f in diffs[m["at"]]["forms"] if "qaloon" in f["from"])
                    self.assertNotEqual(m["read_as"]["code"], mine["code"])
                    self.assertIn(mine["texts"]["qaloon"], m["instruction"])

    def test_questions_are_numbered_and_in_arabic(self):
        qs = self.docs["questions"]["items"]
        self.assertEqual(len({q["id"] for q in qs}), len(qs))
        self.assertGreaterEqual(len(qs), 6)


class Fonts(unittest.TestCase):
    """The KFGQPC font of each riwayah goes next to its content, as quran.woff2 (behind the app's login, not in git)."""
    def test_each_riwayah_gets_its_own_font(self):
        import tempfile
        from tools.app_content import copy_fonts
        with tempfile.TemporaryDirectory() as src, tempfile.TemporaryDirectory() as out:
            for name, data in (("warsh.10.woff2", b"W"), ("qaloon.10.woff2", b"Q")):
                with open(os.path.join(src, name), "wb") as f:
                    f.write(data)
            self.assertEqual(copy_fonts(src, out), ["warsh", "qaloon"])
            with open(os.path.join(out, "warsh", "quran.woff2"), "rb") as f:
                self.assertEqual(f.read(), b"W")
            with open(os.path.join(out, "qaloon", "quran.woff2"), "rb") as f:
                self.assertEqual(f.read(), b"Q")

    def test_no_font_downloaded_nothing_copied(self):
        import tempfile
        from tools.app_content import copy_fonts
        with tempfile.TemporaryDirectory() as src, tempfile.TemporaryDirectory() as out:
            self.assertEqual(copy_fonts(os.path.join(src, "none"), out), [])


if __name__ == "__main__":
    unittest.main()
