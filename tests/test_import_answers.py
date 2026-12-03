import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
from import_answers import report  # noqa: E402

CONTENT = {
    "ayahs": {"version": "v2", "sections": [{"surah": 1, "name": "الفاتحة", "ayahs": [{"id": "1:1", "words": [
        {"id": "1:1:1", "text": "اِ۬لْحَمْدُ", "said": "ءَلْحَمْدُ", "rules": ["wasl-start"]},
        {"id": "1:1:2", "text": "لِلهِ", "said": "لِلَاهِ", "rules": ["allah-lam"]}]}]}]},
    "rules": {"rules": {"wasl-start": {"name_ar": "البدء بهمزة الوصل", "status": "draft"},
                        "allah-lam": {"name_ar": "لام اسم الجلالة", "status": "draft"}}},
    "differences": {"items": [{"id": 1, "warsh": "1:3:1", "forms": [{"text": "مَلِكِ", "said": "مَلِكِ", "code": "مaلiكi"}]}]},
    "questions": {"items": [{"id": "basmala", "text": "هل تبدؤون بالبسملة؟"}]},
}
EXPORT = {
    "people": [{"id": 1, "name": "أحمد", "email": "a@x"}, {"id": 2, "name": "", "email": "b@x"}],
    "answers": [
        {"person_id": 1, "job": "check", "item": "1:1:1", "value": "ok", "note": "", "content_version": "v1", "id": 1},
        {"person_id": 1, "job": "check", "item": "1:1:1", "value": "wrong", "note": "بالكسر", "content_version": "v2", "id": 2},
        {"person_id": 2, "job": "check", "item": "1:1:1", "value": "ok", "note": "", "content_version": "v2", "id": 3},
        {"person_id": 2, "job": "check", "item": "1:1:2", "value": "also", "note": "وجه", "content_version": "v1", "id": 4},
        {"person_id": 1, "job": "riwayat", "item": "1", "value": {"forms": [{"code": "مaلiكi", "riwayat": ["warsh", "qaloon"], "other": ""}]},
         "note": "", "content_version": "v2", "id": 5},
        {"person_id": 2, "job": "question", "item": "basmala", "value": "نعم دائمًا", "note": "", "content_version": "v2", "id": 6},
    ],
    "recordings": [{"person_id": 1, "kind": "test", "item": "1:1-7/correct"}],
}


class Report(unittest.TestCase):
    def setUp(self):
        self.md = report(EXPORT, CONTENT)

    def test_latest_answer_per_person_counts_and_names_never_emails(self):
        self.assertIn("خطأ: أحمد: بالكسر", self.md)
        self.assertNotIn("a@x", self.md)
        self.assertIn("مشارك 2", self.md)  # no name given: a number

    def test_grouped_by_rule_with_counts(self):
        self.assertIn("## البدء بهمزة الوصل (wasl-start)", self.md)
        self.assertIn("صحيح 1 · خطأ 1 · وجه آخر 0", self.md)

    def test_an_answer_to_older_content_is_flagged(self):
        self.assertIn("وجه آخر: مشارك 2: وجه (أُجيب على نسخة v1)", self.md)

    def test_riwayat_questions_and_recordings(self):
        self.assertIn("ورش، قالون", self.md)
        self.assertIn("نعم دائمًا", self.md)
        self.assertIn("1:1-7/correct: 1", self.md)

    def test_qalun_answers_stay_out_of_the_warsh_report_and_get_their_own(self):
        export = {**EXPORT, "answers": EXPORT["answers"] + [
            {"person_id": 2, "job": "check", "item": "qaloon/1:1:1", "value": "wrong", "note": "قالون", "content_version": "v2", "id": 7}],
            "recordings": EXPORT["recordings"] + [{"person_id": 2, "kind": "test", "item": "qaloon/1:1-7/correct"}]}
        warsh = report(export, CONTENT)
        self.assertIn("صحيح 1 · خطأ 1 · وجه آخر 0", warsh)
        self.assertNotIn("قالون", warsh.split("# نسبة الأوجه")[0])
        self.assertNotIn("qaloon/", warsh)
        qaloon = report(export, CONTENT, riwayah="qaloon")
        self.assertIn("خطأ: مشارك 2: قالون", qaloon)
        self.assertIn("1:1-7/correct: 1", qaloon)


if __name__ == "__main__":
    unittest.main()
