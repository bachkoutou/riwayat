"""The madd sites the app times in a Warsh recitation (Tilawati's madd check), from our reference's madd marks.

Two kinds, the ones a Hafs habit shortens and timing can tell (measured 2026-12-07 on Al-Jazaery against Minshawy and
Husary): leen before a hamza («شَيْءٍ», Warsh 4 or 6, Hafs barely held: "l") and munfasil, a long vowel at a word's end
before a hamza («بِمَآ أُنزِلَ», Warsh 6, Hafs 4-5: "m"). The reference leaves the two exceptions unmarked («مَوْئِلًا»,
«الْمَوْءُودَةُ»). Each ayah: its sounds (`p`, words split by "|") and the sites, as [index in p, kind].

Usage: python3 -I tools/madd_sites.py REFERENCE_WARSH_JSON OUT_JSON
"""
import json
import sys

HAMZA = "ء"


def sites(ayah):
    p, madd = ayah["p"], ayah["aux"]["madd"]
    out = []
    for i, c in enumerate(p):
        nxt = p[i + 1] if i + 1 < len(p) else ""
        if madd[i] == "6" and nxt == HAMZA:
            out.append([i, "l"])
        elif madd[i] == "2" and c in "AIU" and nxt == "|" and p[i + 2:i + 3] == HAMZA:
            out.append([i, "m"])
    return out


def main():
    ref, out = sys.argv[1:3]
    ayahs = {}
    for a in json.load(open(ref, encoding="utf-8"))["ayahs"]:
        s = sites(a)
        if s:
            ayahs[f"{a['s']}:{a['a']}"] = [a["p"], s]
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"version": "madd-sites-v1", "source": "riwayat tools/madd_sites.py", "ayahs": ayahs}, f, ensure_ascii=False, separators=(",", ":"))
    n = sum(len(v[1]) for v in ayahs.values())
    print(f"{n} sites in {len(ayahs)} ayahs -> {out}")


if __name__ == "__main__":
    main()
