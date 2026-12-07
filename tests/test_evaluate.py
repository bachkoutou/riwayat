import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "train"))
from evaluate import sample  # noqa: E402


def row(i, split="test", repeat=False, seconds=5.0):
    return {"id": f"r/{i:06d}", "split": split, "repeat": repeat, "seconds": seconds}


class Sample(unittest.TestCase):
    def test_only_whole_test_ayahs_spread_over_the_quran(self):
        rows = [row(i) for i in range(100)] + [row(500, split="train"), row(501, repeat=True), row(502, seconds=60)]
        got = sample(rows, 10, max_seconds=40)
        self.assertEqual([r["id"] for r in got], [f"r/{i:06d}" for i in range(0, 100, 10)])

    def test_one_reading_at_a_time_warsh_by_default(self):
        rows = [row(1), {**row(2), "riwayah": "warsh"}, {**row(3), "riwayah": "hafs"}]
        self.assertEqual([r["id"] for r in sample(rows, 10, max_seconds=40)], ["r/000001", "r/000002"])
        self.assertEqual([r["id"] for r in sample(rows, 10, max_seconds=40, riwayah="hafs")], ["r/000003"])

    def test_all_when_fewer_than_asked(self):
        self.assertEqual(len(sample([row(1), row(2)], 10, max_seconds=40)), 2)


if __name__ == "__main__":
    unittest.main()
