# Design: Qalun in the correction app

Status: **draft** (2026-12-03). The user said yes on 2026-12-03 ("good with that, go"): Qalun moves forward from
step 7 so a Qalun reciter can work in parallel with the Warsh reciters. Extends `2026-12-03-correction-app.md`.

## 1. One app, a riwayah per person

- Each person chooses on their home page: **ورش**, **قالون**, or both. The choice is kept on the server (table
  `people`, column `riwayat`), so it follows them to another phone; the admin page shows it. With both, a switch at
  the top of the home page says which one they are working on.
- Everything a person sees follows the riwayah they're working on: the mushaf text, the green line, the signs, the
  public recordings, the passages to record, the questions. The table «نسبة الأوجه إلى الروايات» is the same for
  both (it already has a Qalun column).
- **Answers never mix.** Warsh items keep their ids (`2:3:4`, `1:1-7/correct`); Qalun items are prefixed
  (`qaloon/2:3:4`, `qaloon/1:1-7/correct`), and Qalun questions have ids of their own. Nothing already saved changes.
- Content per riwayah: `app/public/content/warsh/` and `app/public/content/qaloon/`, made by the same tool.

## 2. What Qalun needs, and in what order

| # | What | Status |
|---|---|---|
| 1 | The riwayah choice and the Qalun questions: the Qalun reciter can fill in the differences table and answer the questions | **done, deployed 2026-12-03** |
| 2 | **Qalun's rules** in the phonemizer (`mushaf="qaloon"`, `rules/qaloon.toml`): drafts, tested on the whole Qalun text as Warsh was | **done 2026-12-03** (`tests/test_qaloon.py`); fixes found on the way also changed 206 Warsh words (two hamzas in a word, «أنا», «اِتَّبِعْ»), each an improvement |
| 3 | Qalun content: words to check, signs, madd lengths, passages to record | **done 2026-12-03**: the same sample and passages as Warsh, no public recording yet |
| 4 | Public Qalun recordings cut per ayah, to listen to while checking: candidates MoneerProject's Qalun dataset and al-Huthaify's Qalun with QUL's ayah timings; **each a download for the user's yes** (source, size, licence first) | after 3; until then the check screen has no player for Qalun |

## 3. What the Qalun text already says

The KFGQPC Qalun text uses exactly the same marks as the Warsh text, and 85% of its words (65,878 of 77,430) are
written exactly as in the Warsh text. The other words carry Qalun's own readings in the writing itself (counts from
comparing the two texts word by word, 2026-12-03; all drafts for the reciter):

| Words | What the Qalun text writes | Reading (draft) |
|---|---|---|
| 2,757 | no madda on a long vowel before a hamza in the next word («بِمَا أُنزِلَ») | madd munfasil short (qasr, 2 counts): the Madinah mushaf's choice; 4 counts is the other wajh (question) |
| 790 | the plural mim with a sukun («عَلَيْهِمْ») | no silah: the mushaf's choice; silah is the other wajh (question) |
| 1,659 + 1,350 + 486 + … | the hamza kept («أَلِيمٌ», «الْأَرْضِ», «يُؤْمِنُونَ») | no naql, no change of a hamza with sukun (Warsh's naql and ibdal) |
| 1,480 + 217 + … | a fatha where Warsh has the imala mark | no imala or taqlil, except the words the text still marks |
| 273 + 185 | «وَهْوَ», «فَهْيَ», «لَهْوَ» | the ha with sukun after wa, fa, la |
| 24 + 14 + … | a small alif between two hamzas («أَٰئِنَّكُمْ», «ءَٰا۬سْلَمْتُمْ») | idkhal: an alif between the two, the second softened |
| 29 + 10 | the first of two hamzas across words dropped or marked («جَا أَحَدٞ», «النِّسَآ۟ إِلَّا») | Qalun's way with two hamzas across words |
| 35 | «بِيُوت» | kasra on the ba (farsh) |

Rules that come from Nafi' and are the same in Warsh's text (idgham, ikhfa, iqlab, hamzat al-wasl, the opening
letters, stopping) are shared code. Warsh-only rules (naql, badal, al-Azraq's lam and ra, taqlil) are turned off for
Qalun unless its text marks them.

**Madd lengths (draft, the Qalun reciter decides):** munfasil 2 (or 4), muttasil 4, lazim 6, arid 2/4/6, leen 2
(at a stop 2/4/6), no badal.

## 4. Qalun questions (drafts)

The munfasil (2 or 4); the plural mim (sukun or silah); the muttasil (4 or 5); the two hamzas in one word (softening
and the alif between); two hamzas across words (dropping or softening the first); the basmala between surahs; the
display of the Qalun text's marks.
