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

    def test_every_rule_the_code_notes_is_described(self):
        used = set(re.findall(r'_note\(notes, "([a-z-]+)"', self.code))
        used |= set(re.findall(r'"([a-z-]+)" if not first else "([a-z-]+)"', self.code)[0])
        used |= {"opening-letters", "waqf"}
        self.assertEqual(used - set(self.rules), set())

    def test_every_rule_is_explained_in_arabic_for_the_reciters(self):
        for rid, r in self.rules.items():
            self.assertRegex(r.get("what_ar", ""), "[\u0621-\u064a]", rid)

    def test_every_rule_has_a_status(self):
        for rid, r in self.rules.items():
            self.assertIn(r["status"], ("draft", "confirmed"), rid)
            if r["status"] == "confirmed":
                self.assertTrue(r.get("confirmed_by") and r.get("confirmed_on"), rid)
            for key in ("riwayah", "name_ar", "name_en", "what", "found_by"):
                self.assertIn(key, r, rid)


if __name__ == "__main__":
    unittest.main()
