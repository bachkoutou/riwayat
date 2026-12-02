# Riwayat

Teach a Quran recitation model to follow the riwayat of Warsh and Qalun (from Nafi'), so apps like Tilawati
(`/Users/aberejeb/tilawati`) can check a recitation in those readings, not only in Hafs. Warsh first (more public
audio), then Qalun. The user has reciters for both, with time to give: accuracy matters more than speed.

Start with `docs/handoff.md`: what was decided, why, and the first steps.

## Hard rules

- Never create, modify, or delete anything outside this folder. `/Users/aberejeb/tilawati` and
  `/Users/aberejeb/zaytouna` are read-only references: never write there.
- Never install global tools, runtimes, or system software without the user's explicit approval. Project-local
  environments (a Python venv inside this folder, `node_modules`) are fine.
- Spending money needs the user's yes each time: renting a GPU, paid storage, any paid service. Stop GPU machines as
  soon as a run ends. The user enters payment details themselves.
- Downloads: say the source, the file and its size, and get a yes before downloading. Check each audio or text
  source's licence before using it, and record it in `docs/sources.md`.
- Reciters' recordings and corrections: only with their explicit consent, stored only where the design says, never
  sent anywhere else. No analytics.
- Credit what we build on: Tilawa (code MIT, model weights CC BY 4.0, plus the attribution of its training data),
  quran-transcript (MIT), and every text or audio source.
- Nothing is published (GitHub repository, Hugging Face, a deployed app) without the user's yes to that publication.
- The user's name and email are private: never put them in requests to outside services.

## How to work

- Design first: `docs/specs/`, then plans in `docs/plans/`. Small, testable steps; failing test first for code.
- The reciters are the authority on Warsh and Qalun. Claude's knowledge of their rules is a draft to be checked,
  never a source: every rule and exception carries its status (draft / confirmed by a reciter).
- Explain in plain language: the user decides, and is not a speech-ML specialist.
