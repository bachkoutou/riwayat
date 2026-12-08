"""The taqlil model (docs/plans/2026-12-08-taqlil.md): Tilawa's 38 sounds and taqlil (E, id 38).

Run with the training env: .venv-train/bin/python -I tests/test_finetune_taqlil.py"""
import os
import sys
import unittest

import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "train"))
from finetune import TAQLIL_ID, aux_pull, build_model, char_ids, grow  # noqa: E402

REBUILT = os.path.join(ROOT, "data", "work", "train", "tilawa-v2-full-rebuilt.pt")


class Ids(unittest.TestCase):
    def test_taqlil_is_id_38_and_the_rest_keep_tilawa_s_ids(self):
        old, new = char_ids(False), char_ids(True)
        self.assertEqual(TAQLIL_ID, 38)
        self.assertEqual(new["E"], 38)
        self.assertNotIn("E", old)
        self.assertEqual({k: v for k, v in new.items() if k != "E"}, old)


@unittest.skipUnless(os.path.exists(REBUILT), "the rebuilt weights are on the external disk")
class Grow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.init = torch.load(REBUILT, map_location="cpu")["model"]
        cls.old = build_model(False).eval()
        cls.old.load_state_dict(cls.init)
        cls.old.set_batch_count(1e9)
        cls.new = build_model(True).eval()
        cls.new.load_state_dict(grow(cls.init))
        cls.new.set_batch_count(1e9)
        torch.manual_seed(0)
        cls.x = torch.randn(1, 200, 80)
        with torch.no_grad():
            cls.a = cls.old(cls.x, torch.tensor([200]), chunk_size=16, left_context_frames=128)
            cls.b = cls.new(cls.x, torch.tensor([200]), chunk_size=16, left_context_frames=128)

    def test_three_heads_grow_by_one_row(self):
        g = grow(self.init)
        for k in ("ctc_output.1", "inter1_head", "timing_head"):
            self.assertEqual(g[k + ".weight"].shape[0], 39)
            self.assertEqual(g[k + ".bias"].shape[0], 39)
        self.assertEqual(self.init["ctc_output.1.weight"].shape[0], 38)  # the start weights untouched

    def test_untrained_it_reads_as_the_start_model_and_never_says_taqlil(self):
        for k in ("log_probs", "inter1_log_probs"):
            self.assertTrue(torch.equal(self.a[k].argmax(-1), self.b[k].argmax(-1)), k)
            self.assertTrue(torch.equal(self.b[k][..., :38].argmax(-1), self.a[k].argmax(-1)), k)

    def test_the_helper_heads_pull_compares_the_38_sounds_the_teacher_has(self):
        lens = self.a["lengths_20ms"].long()
        loss = aux_pull({k: self.b[k] for k in ("timing_log_probs", "gem", "boundary", "conf")},
                        {k: self.a[k] for k in ("timing_log_probs", "gem", "boundary", "conf")}, lens)
        self.assertLess(float(loss), 1e-3)


class Manifest(unittest.TestCase):
    def test_the_taqlil_model_s_manifest_lists_39_sounds_taqlil_last(self):
        from export_model import taqlil_manifest

        m = {"vocab": "tilawa-atomic-v3", "inventory": "tilawa-atomic-v3", "vocabSize": 38, "tokens": "|ءaA~",
             "symbols": ["blank", "|", "ء", "a", "aa", "foreign"],
             "heads": {"log_probs": {"shape": [1, 8, 38]}, "inter1_log_probs": {"shape": [1, 8, 38]},
                       "timing_log_probs": {"shape": [1, 16, 38]}, "gem": {"shape": [1, 16, 2]}}}
        t = taqlil_manifest(m)
        self.assertEqual((t["vocab"], t["inventory"], t["vocabSize"]), ("riwayat-taqlil-v1", "riwayat-taqlil-v1", 39))
        self.assertEqual((t["tokens"], t["symbols"][-1]), ("|ءaA~E", "ee"))
        self.assertEqual([t["heads"][k]["shape"][-1] for k in ("log_probs", "inter1_log_probs", "timing_log_probs", "gem")],
                         [39, 39, 39, 2])
        self.assertEqual(m["vocabSize"], 38)  # the original untouched


if __name__ == "__main__":
    unittest.main()
