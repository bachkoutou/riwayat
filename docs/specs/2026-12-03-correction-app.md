# Design: the correction app, v1 (step 2)

Status: **draft** (2026-12-03). Details design §4.3 and step 2 of `docs/specs/2026-12-02-design.md`. The user said
yes to step 2 on 2026-12-03. Deploying the app (a publication) and turning on any Cloudflare service each need the
user's own yes, separately (§9).

## 1. What it is for

The review sheet and the list of differences from step 1 are files to send around. The user prefers one app that
the reciters and experts open on their phone. v1 has four jobs:

| # | Job | Who | What they do | What we get |
|---|---|---|---|---|
| 1 | **Check words** | reciters | For each ayah of the sample: listen to a public recording, then for each word see how the program says it and answer صحيح / خطأ / وجه آخر, with a note and, if they want, a short voice note saying it the right way | Rules move from draft to confirmed; the wrong ones get fixed; every accepted wajh is listed |
| 2 | **Name the riwayat** | experts | For each word where Hafs, Warsh and Qalun differ: for each form, tick the riwayat that read it | The list of differences (design §4.1), filled in |
| 3 | **Record test recitations** | reciters | Read a given passage: once correctly, once with given mistakes (a skipped ayah, a word swapped, a word read in Hafs's form) | The test set that measures the model (design §4.5) |
| 4 | **Questions** | reciters, experts | Answer the open questions (step 1 report §5: imala/taqlil, madd al-badal, two hamzas, three words, the basmala, display) | The decisions only the reciters can take |

Job "check doubtful spots" (design §4.3, 2) waits for the data pipeline (step 4): v2 of the app.

## 2. Who uses it

- **Reciters and experts**, invited by the user: a handful, Arabic-speaking, on a phone, in short sessions.
- **The user (admin)**: invites people, sees progress, exports the answers, deletes a person's data on request.

The interface is Arabic only, right to left. Plain and working, not a public product ("personal first").

## 3. How a session looks

1. The person opens the link; Cloudflare asks for their email and sends a one-time code (no password to remember).
2. **First visit only: the consent screen** (§6). Nothing is stored before they accept.
3. **Home:** the four jobs with how much is done ("٣٢ من ١٠٢ آية"), and «تابع من حيث توقفت».
4. **Check words** shows one ayah per screen: the ayah text; a player with the three public reciters (choose one);
   then one card per word: the mushaf word, how the program says it (vowelled Arabic letters, as on the review
   sheet), the rules applied (tap a rule for its explanation), three buttons and a note. A switch «الكلمات التي فيها
   قاعدة فقط» hides the plain words. «وجه آخر» or «خطأ» opens the note and a record button for a voice note.
5. **Name the riwayat:** a table, 12 differences a page: one row per form (the mushaf word and how it's said), one
   cell per riwayah (حفص / ورش / قالون), filled in from the mushafs the form appears in; tap a cell to add or
   remove it, then save the whole page. No free text (asked by the user, 2026-12-03: faster, nothing optional).
6. **Record:** the passage text with the words to change highlighted and what to do («اقرأ هذه الكلمة برواية حفص»,
   «تخطَّ هذه الآية»); record, listen back, send or redo; then «قرأت كما طُلب» or a note on what differed.
7. Each answer is saved when given. Without network, it waits on the phone and is sent when the network returns.

## 4. What is shown: content made from our files

A Python tool (`tools/app_content.py`) writes the app's content from what step 1 built, so the app never holds
rules of its own:

- `ayahs.json`: for each Warsh ayah of the sample, its words, each word's sounds, readable form, rules, and the audio
  that covers it (below).
- `rules.json`: each rule's Arabic name and explanation (`rules/warsh.toml`), with its status.
- `differences.json`: the 148 differences, each form with its text and source (as `tools/differences.py`).
- `scripts.json`: the test recitation scripts (§5).
- `questions.json`: the open questions.

Each item carries the **version** of the phonemizer and rules that made it (the git commit), and each answer records
the version it answered. When a rule changes, the app shows which answers were given to an older version.

**Audio for job 1:** the EveryAyah Warsh files already on disk (D4, sample only: 3 reciters × 106 files, 55 MB). Abdul
Basit's are numbered like Warsh; the other two like Hafs, so a Warsh ayah may need two files, or one file may cover
the end of one ayah and the start of the next. The tool lines the Hafs and Warsh words up (as `differences.py` does)
and gives each Warsh ayah the files that cover it, saying when a file covers more («هذا التسجيل يشمل الآيتين ٦ و٧»).
Their licence is unknown: they're shown only to the invited people, behind the login, never publicly.

**The text** is KFGQPC's (no licence found): the same, shown only behind the login.

## 5. Test recitation scripts (job 3)

Generated from the sample, each a passage of 3–7 ayahs, in two kinds (7 passages × 2 = 14 recordings a reciter):

| Kind | Instruction | Planned changes |
|---|---|---|
| `correct` | Read it as you were taught | none |
| `riwayah` | Read it, changing these words | 1–5 words in Hafs's form (from the list of differences), and one word swapped for a near one (the reciter types which) |

Only what needs a live voice is recorded (asked by the user, 2026-12-03). Skipped ayahs, repeated phrases and early
stops are made instead by cutting and joining the public ayah recordings (step 4): more of them, in more voices, at
no cost to the reciters.

The script stores where each planned mistake is (surah:ayah:word), so the test can be scored without listening. The
reciter confirms they read it as asked, or notes what differed; that note wins over the script. Each passage is
recorded by several reciters (held-out voices, design §4.4).

## 6. Consent and privacy

**Consent screen** (Arabic, versioned: `consent-v2`; v2 adds that what a model was already trained on keeps its trace, approved by the user 2026-12-03), before anything is stored. It says:

- what is stored: their email (to log in), their answers and notes, their recordings;
- where: on Cloudflare (D1 for answers, R2 for recordings), in an account belonging to the user; recordings are
  copied only to the training machine for a run, then deleted from it;
- what for: checking the rules, training and testing the model;
- two separate choices: (a) **use for training and testing** (needed to record); (b) **may be included if the model
  or a dataset is ever published** (no by default; the answers about rules can still be credited by name only if they
  say so);
- how to withdraw: a button on the home page deletes their recordings and answers (or only the recordings), at
  once; the user can also do it for them.

The text of the consent screen is shown to the user for approval before it goes live.

**Privacy:** no analytics, no third-party scripts or fonts, no cookies of our own (Cloudflare Access sets its
login cookie). The Worker logs nothing personal. Emails are seen only by the user (admin page). Exports go to the
user's computer and into `data/app/` (git-ignored), never into git.

## 7. How it's built

```
Phone browser ──► Cloudflare Access (invited emails, one-time code)
                     │
                     ▼
                Worker (riwayat-app)        static files: the app (HTML, JS, CSS) + content + public audio
                 ├─ /api/…                   (one Worker with static assets; no build step, no framework)
                 ├─ D1  riwayat               people, consents, answers, recordings (metadata)
                 └─ R2  riwayat-recordings    the reciters' recordings
```

- **Worker** (JavaScript): checks the Access token on every request (signature, audience, expiry) and finds the
  person by its email; admins are listed in a setting.
- **API:** `GET /api/me`; `POST /api/consent`; `POST /api/answers` (one or a batch); `GET /api/answers/mine`;
  `POST /api/recordings` (audio body + metadata) and `GET /api/recordings/:id` (own, or admin);
  `POST /api/withdraw`; admin: `GET /api/admin/progress`, `GET /api/admin/export`, `POST /api/admin/delete`.
- **Answers are kept, not overwritten:** a changed answer is a new row; the latest counts, the history stays.
- **Recordings:** one take per item: a new take of a passage, or a new voice note on a word, replaces the previous one
  (file and row). A ceiling of 500 MB per person (≈ 8 to 25 hours of recitation) refuses new recordings beyond it
  (asked by the user, 2026-12-03: no surprise storage bill). Kept as the phone gives them (Opus in WebM, or AAC in MP4 on iPhone), at most 10 minutes; converted
  to 16 kHz WAV only on the training machine.
- **Tables** (D1): `people` (email, name, role), `consents` (person, version, training yes/no, publish yes/no, when,
  withdrawn when), `answers` (person, job, item, verdict or chosen riwayat, note, voice note, content version, when),
  `recordings` (person, script or word, R2 key, type, size, duration, when, deleted when).
- **Back to the project:** `tools/import_answers.py` reads an export and writes, per rule and per word, what each
  reciter said: the user then marks rules confirmed in `rules/warsh.toml` (with the reciter and the date), and turns
  answers into tests.

**Tests:** the Worker's logic runs in Node's own test runner against an in-memory SQLite standing in for D1 and a map
standing in for R2; the content tool in Python's unittest; the whole app locally with `wrangler dev` (download D6)
before any deployment.

## 8. Cost

Cloudflare's free plans cover it: Workers (100,000 requests a day), D1 (5 GB), R2 (10 GB stored; turning R2 on asks
for a payment method even on the free tier), Access (free up to 50 people). Expected: **$0 a month**; R2 beyond 10 GB
is $0.015 per GB a month (≈ 1,000 hours of recordings fit in 10 GB). The address is a free `*.workers.dev` one.

## 9. What needs the user's yes, and when

| When | What |
|---|---|
| Before building locally | D6: install `wrangler` in `app/node_modules` (npm; ≈ 230 MB on disk, mostly Cloudflare's local runtime) |
| Before deploying | The consent text; turning on R2 (payment method, entered by the user); creating the Access login with the invited emails, **before** any content goes up; then the deployment itself |
| Each invitation | The user adds the person's email |

## 10. Not in v1

Doubtful spots from the pipeline (step 4); Qalun content (with its rules, step 7); a mushaf page view; the KFGQPC
Warsh font (its terms to check; system fonts first, and question 6 asks whether the marks show correctly).
