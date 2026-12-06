"""Write the Hafs forms for Tilawati v2: each Warsh word that Hafs reads differently, with the sounds around it (the
word before, the word, the word after, in the same ayah) read the Warsh way and the Hafs way, then the word itself both
ways (shown to the reciter: heard «وَلَا» for «فَلَا»). The app listens to that
stretch both ways and turns the word red when the Hafs way was clearly heard (فَلَا يَخَافُ read وَلَا, مَلِكِ read
مَالِكِ, يُومِنُونَ read يُؤْمِنُونَ).

Usage: python3 -I tools/hafs_forms.py WARSH_JSON HAFS_JSON INVENTORY_JSON OUT_JSON

How: each surah is read ayah by ayah in both texts (the same phonemizer, each text with its own rules); the words are
lined up across the texts by their letters, as in tools/differences.py. Left out: words where an ayah starts or ends in
one text and not the other (the stop and start forms differ, not the reading), and differences today's model can't hear
(its sounds: each new sound of ours read as its nearest old one, as in the reference), and at an ayah's end a vowel
said only going on (Warsh's ya in لَتُرْدِينِ). Keys are the engine's numbering
(al-Fatiha's ayahs move by one for the basmala, as in tools/build_reference.py --engine-basmala).
"""
import difflib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from differences import key  # noqa: E402
from phonemizer.reference import ayah_entry  # noqa: E402
from phonemizer.text import load_kfgqpc  # noqa: E402


VOWELS = "aiuAIU"


def surah_words(ayahs, s, mushaf, table):
    """[{ref, text, sounds, first, last}] for each word of the surah, in order."""
    out = []
    for (ss, a), ay in sorted(ayahs.items()):
        if ss != s:
            continue
        sounds = ayah_entry(s, a, ay.words, mushaf=mushaf)["p"].translate(table).split("|")
        n = len(ay.words)
        for i, (text, p) in enumerate(zip(ay.words, sounds)):
            out.append({"ref": (s, a, i + 1), "text": text, "sounds": p, "first": i == 0, "last": i == n - 1})
    return out


def build(warsh_path, hafs_path, inventory_path, *, surahs=None) -> dict:
    with open(inventory_path, encoding="utf-8") as f:
        inv = json.load(f)
    old = inv["extends"]["size"]
    table = str.maketrans({v["char"]: v["nearest"] for v in inv["vocab"][old:]})
    warsh, hafs = load_kfgqpc(warsh_path), load_kfgqpc(hafs_path)
    words = {}
    for s in surahs or range(1, 115):
        w = surah_words(warsh, s, "warsh", table)
        h = surah_words(hafs, s, "hafs", table)
        alt = {}
        sm = difflib.SequenceMatcher(a=[key(x["text"]) for x in w], b=[key(x["text"]) for x in h], autojunk=False)
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op != "equal" and not (op == "replace" and i2 - i1 == j2 - j1):
                continue
            for i, j in zip(range(i1, i2), range(j1, j2)):
                a, b = w[i], h[j]
                if a["sounds"] == b["sounds"] or a["first"] != b["first"] or a["last"] != b["last"]:
                    continue
                # An ayah's last word: a vowel said only going on into the next ayah (Warsh's ya in لَتُرْدِينِ,
                # وَعِيدِ) is not said at a stop, where the reciter mostly is.
                if a["last"] and a["sounds"].rstrip(VOWELS) == b["sounds"].rstrip(VOWELS):
                    continue
                alt[i] = b["sounds"]
        for i in alt:
            span = [k for k in (i - 1, i, i + 1) if 0 <= k < len(w) and w[k]["ref"][1] == w[i]["ref"][1]]
            ws = "".join(w[k]["sounds"] for k in span)
            hs = "".join(alt.get(k, w[k]["sounds"]) for k in span)
            if ws == hs:
                continue
            _, a, n = w[i]["ref"]
            words[f"{s}:{a + 1 if s == 1 else a}:{n}"] = [ws, hs, w[i]["sounds"], alt[i]]
    return {
        "version": "hafs-forms-v1",
        "source": "KFGQPC Warsh and Hafs texts through the riwayat phonemizer: draft (tools/hafs_forms.py)",
        "words": words,
    }


def main(warsh_path, hafs_path, inventory_path, out_path):
    out = build(warsh_path, hafs_path, inventory_path)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"{len(out['words'])} words read differently in Hafs -> {out_path}")


if __name__ == "__main__":
    main(*sys.argv[1:5])
