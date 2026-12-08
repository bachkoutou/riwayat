"""The Warsh reference file: ref-v3 shape, our inventory, or Tilawa's with each new sound mapped to the nearest."""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from build_reference import build, to_tilawa  # noqa: E402

WARSH = os.path.join(ROOT, "data", "raw", "kfgqpc", "warshData_v10.json")
INVENTORY = os.path.join(ROOT, "inventory", "riwayat-warsh-v0.json")
TILAWA_REF = os.path.join(ROOT, "spike", "node_modules", "@tilawa", "core", "assets", "ref-v3.json")


class Mapping(unittest.TestCase):
    def test_new_sounds_become_the_nearest_old_ones_everywhere(self):
        entry = {"p": "مUسE|رeءE", "waqf": [["مUسE"], ["رeءE"]], "iso": [["مUسE"], ["رeءE"]], "we": "ٴa", "aux": {}}
        out = to_tilawa(entry, {"e": "a", "E": "A", "ٴ": "ء"})
        self.assertEqual(out["p"], "مUسA|رaءA")
        self.assertEqual(out["waqf"], [["مUسA"], ["رaءA"]])
        self.assertEqual(out["iso"], [["مUسA"], ["رaءA"]])
        self.assertEqual(out["we"], "ءa")


@unittest.skipUnless(all(map(os.path.exists, (WARSH, TILAWA_REF))), "texts or Tilawa not installed")
class Build(unittest.TestCase):
    def check(self, ref):
        tokens = set(ref["inventory"]["compact_tokens"])
        for a in ref["ayahs"]:
            self.assertLessEqual(set(a["p"]) - {"|"}, tokens, (a["s"], a["a"]))
            for row in a["aux"].values():
                self.assertEqual(len(row), len(a["p"]))
            self.assertEqual(len(a["o"]), len(a["w"]))

    def test_sample_with_our_inventory(self):
        ref = build(WARSH, INVENTORY, TILAWA_REF, sample=True, tilawa_inventory=False)
        self.assertEqual(ref["inventory"]["id"], "riwayat-warsh-v0")
        self.assertEqual(ref["aux_schema"]["madd"]["8"], "badal")
        self.assertEqual(len(ref["ayahs"]), 7 + 32 + 24 + 11 + 18 + 10)
        self.check(ref)

    def test_sample_for_today_s_model(self):
        ref = build(WARSH, INVENTORY, TILAWA_REF, sample=True, tilawa_inventory=True)
        self.assertEqual(ref["inventory"]["id"], "tilawa-atomic-v3")
        self.check(ref)

    def test_sample_for_the_taqlil_model(self):
        # Tilawa's 38 sounds and taqlil (E, id 38): E kept, the short e and tasheel folded as before (2026-12-08).
        ref = build(WARSH, INVENTORY, TILAWA_REF, sample=True, tilawa_inventory=True, taqlil=True)
        inv = ref["inventory"]
        self.assertEqual(inv["id"], "riwayat-taqlil-v1")
        self.assertEqual((inv["size"], inv["vocab"][38]["char"], inv["compact_tokens"][-1]), (39, "E", "E"))
        p = "".join(a["p"] for a in ref["ayahs"])
        self.assertIn("E", p)
        self.assertNotIn("e", p)
        self.assertNotIn("ٴ", p)
        self.check(ref)
        today = build(WARSH, INVENTORY, TILAWA_REF, sample=True, tilawa_inventory=True)
        self.assertEqual([a["p"].replace("E", "A") for a in ref["ayahs"]], [a["p"] for a in today["ayahs"]])

    def test_basmala_as_1_1_for_today_s_engine(self):  # the engine takes the basmala from 1:1 (tracker.js)
        ref = build(WARSH, INVENTORY, TILAWA_REF, sample=True, tilawa_inventory=True, engine_basmala=True)
        fatiha = [a for a in ref["ayahs"] if a["s"] == 1]
        self.assertEqual([a["a"] for a in fatiha], list(range(1, 9)))
        self.assertEqual(fatiha[0]["p"], "بiسمi|لAهi|رaحمAنi|رaحIم")
        self.assertEqual(fatiha[1]["w"][0], "اِ۬لْحَمْدُ")
        self.check(ref)


if __name__ == "__main__":
    unittest.main()
