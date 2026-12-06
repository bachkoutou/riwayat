import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from anoun_report import best, read_manifests, review_page, summary  # noqa: E402

HEAD = "ayah\tstart\tend\tseconds\tstatus\treason\n"


class Report(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        for juz, rows in {1: ["1:1\t0.00\t14.90\t15.05\tcheck\tnot followed: cut from the pauses", "1:2\t15.9\t21.3\t5.65\tok\t"],
                          2: ["2:141\t0\t20\t20.25\tok\t", "2:142\t21\t30\t9.25\trepeat\tgoes back from word 4 to 2"],
                          3: ["2:142\t0\t9\t9.25\tcheck\tstarts late: its first word at 6.0 s"]}.items():
            os.makedirs(os.path.join(self.dir, f"juz{juz:02d}"))
            with open(os.path.join(self.dir, f"juz{juz:02d}", "manifest.tsv"), "w", encoding="utf-8") as f:
                f.write(HEAD + "\n".join(rows) + "\n")

    def test_reads_every_juz_cut_so_far(self):
        rows = read_manifests(self.dir)
        self.assertEqual([(r["juz"], r["ayah"], r["status"]) for r in rows], [(1, "1:1", "check"), (1, "1:2", "ok"), (2, "2:141", "ok"), (2, "2:142", "repeat"), (3, "2:142", "check")])

    def test_an_ayah_cut_from_two_recordings_counts_once_at_its_best(self):
        rows = best(read_manifests(self.dir))
        self.assertEqual([(r["juz"], r["ayah"], r["status"]) for r in rows], [(1, "1:1", "check"), (1, "1:2", "ok"), (2, "2:141", "ok"), (2, "2:142", "repeat")])

    def test_sums_up_per_juz_and_the_hours_ready_for_training(self):
        text = summary(best(read_manifests(self.dir)))
        self.assertIn("juz 01: 1 ok of 2", text)
        self.assertIn("juz 02: 1 ok, 1 repeat of 2", text)
        self.assertIn("ok: 2 of 4 ayahs, 0.01 h", text)
        self.assertIn("repeat (he goes back over words): 1 ayahs, 0.00 h", text)

    def test_groups_the_reasons_whatever_their_numbers(self):
        rows = [{"juz": 1, "ayah": f"1:{i}", "seconds": 5.0, "status": "check", "reason": r} for i, r in
                enumerate(["9.2 s without its words", "10.0 s without its words; stops at word 3 of 4", "stops at word 13 of 29"])]
        text = summary(rows)
        self.assertIn("2 × N s without its words", text)
        self.assertIn("2 × stops at word N of N", text)

    def test_the_review_page_lists_only_the_ayahs_to_check_with_their_audio_text_and_reason(self):
        page = review_page(best(read_manifests(self.dir)), {"1:1": "بِسْمِ اِ۬للَّهِ"})
        self.assertIn('src="juz01/001001.wav"', page)
        self.assertIn("بِسْمِ اِ۬للَّهِ", page)
        self.assertIn("not followed: cut from the pauses", page)
        self.assertNotIn("001002.wav", page)
        self.assertNotIn("starts late", page)  # 2:142 has a better cut elsewhere


if __name__ == "__main__":
    unittest.main()
