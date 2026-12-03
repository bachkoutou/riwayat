import os
import re
import tomllib
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class RulesFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROOT, "rules", "warsh.toml"), "rb") as f:
            cls.rules = tomllib.load(f)["rules"]
        cls.code = open(os.path.join(ROOT, "phonemizer", "core.py"), encoding="utf-8").read()
        with open(os.path.join(ROOT, "rules", "qaloon.toml"), "rb") as f:
            cls.qaloon = tomllib.load(f)["rules"]
        # Qalun's rules: the shared ones from warsh.toml, then Qalun's own (rules/qaloon.toml says why).
        cls.qaloon_all = {**{k: r for k, r in cls.rules.items() if r["riwayah"] == "shared"}, **cls.qaloon}

    def test_every_rule_the_code_notes_is_described(self):
        used = set(re.findall(r'_note\(notes, "([a-z-]+)"', self.code))
        used |= set(re.findall(r'"([a-z-]+)" if not first else "([a-z-]+)"', self.code)[0])
        used |= {"opening-letters", "waqf"}
        self.assertEqual(used - set(self.rules) - set(self.qaloon), set())

    def test_every_rule_the_qalun_reading_uses_is_described_for_qalun(self):
        path = os.path.join(ROOT, "data/raw/kfgqpc/QaloonData_v10.json")
        if not os.path.exists(path):
            self.skipTest("KFGQPC Qalun text not downloaded (data/raw/)")
        from phonemizer.core import ayah_detail
        from phonemizer.text import load_kfgqpc
        used = {r for ay in load_kfgqpc(path).values() for d in ayah_detail(ay.words, mushaf="qaloon") for r in d["rules"]}
        self.assertEqual(used - set(self.qaloon_all), set())
        for rid, r in self.qaloon.items():
            self.assertEqual(r["riwayah"], "qaloon", rid)

    def test_every_rule_is_explained_in_arabic_for_the_reciters(self):
        for rid, r in [*self.rules.items(), *self.qaloon.items()]:
            self.assertRegex(r.get("what_ar", ""), "[\u0621-\u064a]", rid)

    def test_every_rule_has_a_status(self):
        for rid, r in [*self.rules.items(), *self.qaloon.items()]:
            self.assertIn(r["status"], ("draft", "confirmed"), rid)
            if r["status"] == "confirmed":
                self.assertTrue(r.get("confirmed_by") and r.get("confirmed_on"), rid)
            for key in ("riwayah", "name_ar", "name_en", "what", "found_by"):
                self.assertIn(key, r, rid)


if __name__ == "__main__":
    unittest.main()
