"""Read the KFGQPC Unicode text of a riwayah into ayahs and words.

Only what isn't part of a word is dropped: ayah numbers, the hizb sign (۞), the sajdah sign (۩) and stray
direction marks. Every letter and mark of the words themselves is kept, because the marks carry the riwayah's
rules (imala, tasheel, the plural mim's vowel, ...).
"""
from __future__ import annotations

import json
import unicodedata
from dataclasses import dataclass

DROP = {
    "۞",  # ۞ start of rub el hizb
    "۩",  # ۩ place of sajdah
    "‏",  # right-to-left mark
    "‎",  # left-to-right mark
}
ARABIC_DIGITS = set("٠١٢٣٤٥٦٧٨٩")


@dataclass(frozen=True)
class Ayah:
    surah: int
    ayah: int
    page: int  # the page the ayah starts on
    words: list[str]
    last_page: int = 0  # the page it ends on, when it runs across two pages (else 0)


def clean_words(aya_text: str) -> list[str]:
    """Split an ayah's text into words, dropping the ayah number and the signs that aren't part of a word."""
    words = []
    for token in aya_text.split():
        token = "".join(ch for ch in token if ch not in DROP)
        if token and not set(token) <= ARABIC_DIGITS:
            words.append(token)
    return words


def load_kfgqpc(path: str) -> dict[tuple[int, int], Ayah]:
    """Load a KFGQPC JSON file (one record per ayah) into {(surah, ayah): Ayah}, in the file's own numbering."""
    with open(path, encoding="utf-8") as f:
        records = json.load(f)
    ayahs = {}
    for r in records:
        surah = r["sura_no"] if "sura_no" in r else r["sora"]  # the Hafs file says "sora"
        key = (int(surah), int(r["aya_no"]))
        first, _, last = str(r["page"]).partition("-")
        ayahs[key] = Ayah(key[0], key[1], int(first), clean_words(r["aya_text"]), int(last) if last else 0)
    return ayahs


def letters(word: str) -> str:
    """The word's letters without any mark (vowels, shadda, small letters, signs): for lining words up, not reading."""
    return "".join(ch for ch in word if not unicodedata.category(ch).startswith("M") and ch != "\u0640")
