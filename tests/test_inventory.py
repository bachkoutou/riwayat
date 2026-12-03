"""The sound inventory riwayat-warsh-v0: Tilawa's 38 tokens with their ids unchanged, then the new Warsh sounds."""
import json
import os
import unittest

from phonemizer.core import ayah_sounds
from phonemizer.text import load_kfgqpc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INVENTORY = os.path.join(ROOT, "inventory", "riwayat-warsh-v0.json")
TILAWA_REF = os.path.join(ROOT, "spike", "node_modules", "@tilawa", "core", "assets", "ref-v3.json")
WARSH = os.path.join(ROOT, "data", "raw", "kfgqpc", "warshData_v10.json")


def load():
    with open(INVENTORY, encoding="utf-8") as f:
        return json.load(f)


class Inventory(unittest.TestCase):
    def test_new_sounds_come_after_tilawa_s_with_a_test_word_a_nearest_old_sound_and_a_status(self):
        inv = load()
        ids = [v["id"] for v in inv["vocab"]]
        self.assertEqual(ids, list(range(len(ids))))
        self.assertEqual(inv["size"], len(ids))
        tilawa_size = inv["extends"]["size"]
        old = {v["char"] for v in inv["vocab"][:tilawa_size]}
        for v in inv["vocab"][tilawa_size:]:
            self.assertTrue(v["examples"], v["symbol"])
            self.assertIn(v["nearest"], old, v["symbol"])
            self.assertEqual(v["status"], "draft", v["symbol"])

    @unittest.skipUnless(os.path.exists(TILAWA_REF), "Tilawa's reference not installed (spike/)")
    def test_tilawa_tokens_keep_their_ids(self):
        with open(TILAWA_REF, encoding="utf-8") as f:
            tilawa = json.load(f)["inventory"]["vocab"]
        ours = load()["vocab"]
        for t in tilawa:
            self.assertEqual((ours[t["id"]]["symbol"], ours[t["id"]]["char"]), (t["symbol"], t["char"]))

    @unittest.skipUnless(os.path.exists(WARSH), "Warsh text not downloaded (data/raw/)")
    def test_every_sound_the_phonemizer_writes_for_the_whole_warsh_text_is_in_the_inventory(self):
        chars = {v["char"] for v in load()["vocab"] if v["char"]}
        seen = set()
        for (s, a), ay in load_kfgqpc(WARSH).items():
            for w in ayah_sounds(ay.words, mushaf="warsh"):
                seen |= set(w)
        self.assertEqual(seen - chars, set())


if __name__ == "__main__":
    unittest.main()
