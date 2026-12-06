import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from anoun_report import read_manifests, review_page, summary  # noqa: E402

HEAD = "ayah\tstart\tend\tseconds\tstatus\treason\n"


class Report(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        for juz, rows in {1: ["1:1\t0.00\t14.90\t15.05\tcheck\tnot followed: cut from the pauses", "1:2\t15.9\t21.3\t5.65\tok\t"],
                          2: ["2:141\t0\t20\t20.25\tok\t"]}.items():
            os.makedirs(os.path.join(self.dir, f"juz{juz:02d}"))
            with open(os.path.join(self.dir, f"juz{juz:02d}", "manifest.tsv"), "w", encoding="utf-8") as f:
                f.write(HEAD + "\n".join(rows) + "\n")

    def test_reads_every_juz_cut_so_far(self):
        rows = read_manifests(self.dir)
        self.assertEqual([(r["juz"], r["ayah"], r["status"]) for r in rows], [(1, "1:1", "check"), (1, "1:2", "ok"), (2, "2:141", "ok")])

    def test_sums_up_per_juz_and_the_hours_ready_for_training(self):
        text = summary(read_manifests(self.dir))
        self.assertIn("juz 01: 1 ok of 2", text)
        self.assertIn("juz 02: 1 ok of 1", text)
        self.assertIn("ok: 2 of 3 ayahs, 0.01 h", text)

    def test_the_review_page_lists_only_the_ayahs_to_check_with_their_audio_text_and_reason(self):
        page = review_page(read_manifests(self.dir), {"1:1": "بِسْمِ اِ۬للَّهِ"})
        self.assertIn('src="juz01/001001.wav"', page)
        self.assertIn("بِسْمِ اِ۬للَّهِ", page)
        self.assertIn("not followed: cut from the pauses", page)
        self.assertNotIn("001002.wav", page)


if __name__ == "__main__":
    unittest.main()
