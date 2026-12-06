"""Which Warsh ayah each Hafs-numbered ayah is. Some recordings of Warsh (EveryAyah's Al-Dosary and Al-Jazaery) are
split and numbered by Hafs's count (6236 ayahs; Warsh's Madani count has 6214, plus our basmala of al-Fatiha). Both
texts are the same words but for a few spellings, so the two are lined up word by word within each surah (by their
letters, without vowels or hamza seats). A Hafs ayah whose first and last words are the first and last of one Warsh
ayah is that ayah; one that is part of an ayah, or spans two (Hafs's «الم» alone), maps to nothing.

Usage: python3 -I tools/hafs_to_warsh.py HAFS_REF_JSON WARSH_REF_JSON OUT_JSON   (Tilawa's ref-v3.json, our reference)
"""
import difflib
import json
import re
import sys

MARKS = re.compile(r"[ً-ٰٟۖ-ۭـء]")
SEATS = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ؤ": "و", "ئ": "ي", "ى": "ي", "ة": "ه"})


def skeleton(word):
    return MARKS.sub("", word.translate(SEATS))


def ayah_map(hafs, warsh):
    out = {}
    for surah in sorted({x["s"] for x in hafs}):
        h = [x for x in hafs if x["s"] == surah]
        w = [x for x in warsh if x["s"] == surah]
        hw = [(x, i) for x in h for i in range(len(x["w"]))]
        ww = [(x, i) for x in w for i in range(len(x["w"]))]
        sm = difflib.SequenceMatcher(None, [skeleton(x["w"][i]) for x, i in hw], [skeleton(x["w"][i]) for x, i in ww], autojunk=False)
        to = {}
        for a, b, n in sm.get_matching_blocks():
            for k in range(n):
                to[a + k] = b + k
        pos = 0
        for x in h:
            first, last = pos, pos + len(x["w"]) - 1
            pos += len(x["w"])
            key = f"{x['s']}:{x['a']}"
            out[key] = None
            if first in to and last in to:
                (y, i), (z, j) = ww[to[first]], ww[to[last]]
                if y is z and i == 0 and j == len(y["w"]) - 1:
                    out[key] = f"{y['s']}:{y['a']}"
    return out


def main():
    hafs, warsh, dest = sys.argv[1:4]
    m = ayah_map(json.load(open(hafs, encoding="utf-8"))["ayahs"], json.load(open(warsh, encoding="utf-8"))["ayahs"])
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=0)
    print(f"{sum(v is not None for v in m.values())} of {len(m)} Hafs ayahs are one whole Warsh ayah; {dest}")


if __name__ == "__main__":
    main()
