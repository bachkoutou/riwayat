# Riwayat

Teaching a Quran recitation checker the riwayat of **Warsh** (via al-Azraq) and **Qalun** (via Abu Nashit), from
Nafi', both from al-Shatibiyya as in the Madinah mushafs, so apps like
[Tilawati](https://github.com/bachkoutou/tilawati) can follow a recitation in those readings, not only in Hafs.
Expert reciters are the authority: every rule the program writes is a draft until a reciter confirms it.

- `phonemizer/`, `rules/`: what a Warsh or Qalun reciter should say, word by word (rules marked draft or confirmed).
- `app/`: the reciters' review app (Cloudflare Worker, invitation only).
- `site/`: the project page for reciters (Arabic).
- `docs/`: the design, plans and reports.

Not in this repository: the Quran text files, audio, and the reciters' answers and recordings.

## Built on

- [Tilawa](https://github.com/yazinsai/tilawa): code MIT, model weights CC BY 4.0 (with the credits of its training
  data).
- [quran-transcript](https://github.com/obadx/quran-transcript) (MIT).
- The King Fahd Complex's Warsh and Qalun text, and EveryAyah's recordings (used locally and behind the app's login).
- Fonts: Amiri Quran and IBM Plex Sans Arabic (SIL Open Font License).

See `docs/sources.md` for every source and its licence.
