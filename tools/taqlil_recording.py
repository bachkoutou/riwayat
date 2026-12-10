"""The taqlil recordings job of the correction app (docs/specs/2026-12-10-taqlil-recordings.md): short Warsh ayahs that
hold the commonest taqlil words, each to be recorded twice by a reciter, with taqlil and with a plain fath. The same
voice saying both forms of the same word is what the model lacked (two trainings did not learn taqlil from whole
recitations alone, 2026-12-09).

Usage: python3 -I tools/taqlil_recording.py WARSH_JSON OUT_DIR   (writes OUT_DIR/warsh/taqlil.json)
"""
from __future__ import annotations

import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app_content import _ar, content_version  # noqa: E402
from phonemizer.core import ayah_detail  # noqa: E402
from phonemizer.text import load_kfgqpc  # noqa: E402


def _surah_names(path):
    with open(path, encoding="utf-8") as f:
        return {r["sura_no"]: r["sura_name_ar"].strip() for r in json.load(f)}


def items(warsh_path, n=40, max_words=12):
    """Up to n ayahs of at most max_words words, chosen greedily: each next ayah adds the most taqlil words (by how
    often each is found in the whole Quran) not yet covered, a short ayah preferred. In mushaf order."""
    text, names = load_kfgqpc(warsh_path), _surah_names(warsh_path)
    ayahs, freq = {}, Counter()
    for key, ayah in text.items():
        detail = ayah_detail(ayah.words, mushaf="warsh")
        marked = [d["sounds"].replace("|", "") for d in detail if "imala" in d["rules"]]
        freq.update(marked)
        if marked and len(detail) <= max_words:
            ayahs[key] = (detail, set(marked))
    covered, chosen = set(), []
    while len(chosen) < n and ayahs:
        def gain(k):
            detail, marked = ayahs[k]
            return sum(freq[m] for m in marked - covered) / (len(detail) + 4)
        best = max(sorted(ayahs), key=gain)
        covered |= ayahs[best][1]
        chosen.append(best)
        del ayahs[best]
    out = []
    for s, a in sorted(chosen):
        detail = ayah_detail(text[(s, a)].words, mushaf="warsh")
        out.append({"id": f"{s}:{a}", "title": f"{names[s]} {_ar(a)}",
                    "words": [{"id": f"{s}:{a}:{i}", "text": d["word"], "sounds": d["sounds"],
                               "taqlil": "imala" in d["rules"]} for i, d in enumerate(detail, start=1)]})
    return out


def main(warsh_path, out_dir):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    doc = {"version": content_version(root), "items": items(warsh_path)}
    os.makedirs(os.path.join(out_dir, "warsh"), exist_ok=True)
    with open(os.path.join(out_dir, "warsh", "taqlil.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    words = sum(w["taqlil"] for it in doc["items"] for w in it["words"])
    print(f"taqlil {doc['version']}: {len(doc['items'])} ayahs, {words} taqlil words -> {out_dir}/warsh/taqlil.json")


if __name__ == "__main__":
    main(*sys.argv[1:3])
