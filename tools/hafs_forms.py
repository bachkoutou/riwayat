"""Write the Hafs forms for Tilawati v2: each Warsh word that Hafs reads differently, with the sounds around it (the
word before, the word, the word after, in the same ayah) read the Warsh way and the Hafs way, then the word itself both
ways (shown to the reciter: heard «وَلَا» for «فَلَا»), and the rule that makes the difference (RULES: النقل, إبدال
الهمزة, صلة ميم الجمع, ياء الإضافة, فرش الحروف), so the app can judge and name each its own way. The app listens to that
stretch both ways and turns the word red when the Hafs way was clearly heard (فَلَا يَخَافُ read وَلَا, مَلِكِ read
مَالِكِ, يُومِنُونَ read يُؤْمِنُونَ).

Usage: python3 -I tools/hafs_forms.py WARSH_JSON HAFS_JSON INVENTORY_JSON OUT_JSON [--mushaf=qaloon] [--side=hafs --engine-ref=REF_V3_JSON]
(--side=hafs: the mirror list for the Hafs mushaf, warsh-forms.json: a Hafs word read the Warsh way, numbered as the
engine counts words when --engine-ref is given.)
(Qalun: its text QaloonData_v10.json for WARSH_JSON, and --mushaf=qaloon.)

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
from phonemizer.core import ayah_detail  # noqa: E402
from phonemizer.reference import ayah_entry  # noqa: E402
from phonemizer.text import load_kfgqpc  # noqa: E402


VOWELS = "aiuAIU"

# What makes a word read differently in Warsh, as the reciter will read it in the note (قراءة حفص · النقل).
RULES = {
    "naql": "النقل",
    "ibdal": "إبدال الهمزة",
    "hamza": "الهمز",
    "silat-mim": "صلة ميم الجمع",
    "ya-idafa": "ياء الإضافة",
    "farsh": "فرش الحروف",
    "other": "غير ذلك",
}


def _naql_join(prev_w: str, prev_h: str, next_w: str, next_h: str) -> bool:
    """Whether naql joins two words: the second's hamza said in Hafs and not in Warsh, and the first word ending in a
    vowel in Warsh (the hamza's, moved onto its last letter) where Hafs ends it on a consonant («قَدَ اَفْلَحَ», «قُلَ
    اَرَيْتُمْ», «قُلَ آنتُمُۥٓ», «فَقَدُ اُوتِيَ», «لِيُرَوَاعْمَٰلَهُمْ»)."""
    return (next_h[:1] == "ء" and next_w[:1] != "ء" and prev_w[-1:] in VOWELS and prev_w[-1:] != ""
            and prev_h[-1:] not in VOWELS)


def _neighbour(ws: str, hs: str, word_w: str, word_h: str, before: bool) -> str:
    """A neighbour in the judged word's Hafs stretch: Warsh's sounds, with only a naql joining it to the word undone
    (the vowel naql gave the word before taken off; the word after's Hafs start, its hamza and vowel, put back up to its
    first consonant the two readings share), so a naql is undone whole and nothing else. The neighbour's own changes (the
    hamza inside «لَلَاخِرَةَ» before «وَالُاولَىٰ», أرأيتم's ibdal and silat al-mim, a silat al-mim or a ya al-idafa
    at its edge) stay Warsh's: each is judged on its own word, and a reader who slips on one alone is caught (the user
    and the reviews, 2026-12-08)."""
    if before:
        return ws[:-1] if _naql_join(ws, hs, word_w, word_h) else ws
    if not _naql_join(word_w, word_h, ws, hs):
        return ws
    for j in range(1, len(hs)):
        if hs[j] not in VOWELS and hs[j] != "ء" and hs[j] in ws[:2]:
            return hs[:j] + ws[ws.index(hs[j]):]
    return hs


def _skeleton(x: str) -> str:
    return "".join(c for c in x if c not in VOWELS)


def rule_of(ws: str, hs: str, rules: list, next_pair=None) -> str:
    """Which rule makes the Warsh word `ws` differ from the Hafs word `hs` (both sounds). `next_pair`: the next word's
    (Warsh, Hafs) sounds when it differs too (the hamza moved onto this word, النقل)."""
    sw, sh = _skeleton(ws), _skeleton(hs)
    if "silat-mim" in rules and ws.endswith("U") and not hs.endswith("U"):
        return "silat-mim"
    if (ws.endswith("يa") and hs.endswith("I")) or (hs.endswith("يa") and ws.endswith("I")):
        return "ya-idafa"
    # The next word's hamza dropped and its vowel said on this word's last sound (قَدَ افْلَحَ, عَذَابٌ اَلِيمٌ), or the
    # whole of this word carried into the next (اَنْ said with the next word).
    if next_pair and "ء" in _skeleton(next_pair[1]) and "ء" not in _skeleton(next_pair[0])[:1] and (not ws or (ws.startswith(hs) and ws[len(hs):] and all(c in VOWELS for c in ws[len(hs):]))):
        return "naql"
    if "ء" in sh and sw.replace("ء", "") == sh.replace("ء", ""):
        k = hs.index("ء") if "ء" not in sw else next((i for i, c in enumerate(hs) if c == "ء" and hs[:i + 1].count("ء") > ws[:i + 1].count("ء")), hs.index("ء"))
        before, after = hs[k - 1:k], hs[k + 1:k + 2]
        # A hamza with no vowel after a vowel (يُؤْمِنُونَ): said as a long vowel in Warsh.
        if before in "aiu" and before and (not after or after not in VOWELS):
            return "ibdal"
        return "naql"
    # A hamza said as a و or ي (يُوَاخِذُكُمْ).
    if "ء" in sh and any(sh.replace("ء", c, 1) == sw for c in "وي"):
        return "ibdal"
    if "ء" in sh or "ء" in sw:
        return "hamza"
    return "farsh"


def _engine_numbering(hafs_path, engine_ref) -> dict:
    """{(s, a): {KFGQPC word: engine word}} for the ayahs the two count otherwise: each KFGQPC word goes to the engine
    word its last letter falls in (letters as differences.key reads them)."""
    with open(engine_ref, encoding="utf-8") as f:
        ref = {(x["s"], x["a"]): x["w"] for x in json.load(f)["ayahs"]}
    out = {}
    for k, ay in load_kfgqpc(hafs_path).items():
        eng = ref.get(k)
        if not eng or len(eng) == len(ay.words):
            continue
        ends, n = [], 0
        for wd in eng:
            n += len(key(wd)); ends.append(n)
        m, n = {}, 0
        for i, wd in enumerate(ay.words):
            n += len(key(wd))
            m[i + 1] = next(j + 1 for j, e in enumerate(ends) if e >= n)
        out[k] = m
    return out


def surah_words(ayahs, s, mushaf, table):
    """[{ref, text, sounds, first, last}] for each word of the surah, in order."""
    out = []
    for (ss, a), ay in sorted(ayahs.items()):
        if ss != s:
            continue
        sounds = ayah_entry(s, a, ay.words, mushaf=mushaf)["p"].translate(table).split("|")
        rules = [d["rules"] for d in ayah_detail(ay.words, mushaf=mushaf)]
        n = len(ay.words)
        for i, (text, p) in enumerate(zip(ay.words, sounds)):
            out.append({"ref": (s, a, i + 1), "text": text, "sounds": p, "rules": rules[i], "first": i == 0, "last": i == n - 1})
    return out


def build(warsh_path, hafs_path, inventory_path, *, surahs=None, mushaf="warsh", side="warsh", engine_ref=None) -> dict:
    """side="hafs": the mirror list, for the Hafs mushaf: keyed by Hafs's numbering, each entry's two stretches and two
    words swapped (Hafs, what is right there, first; Warsh second), so the app flags a Hafs word read the Warsh way.
    engine_ref (Tilawa's ref-v3.json): its words are the engine's; where it counts an ayah's words otherwise than the
    KFGQPC text (15:7 لَّوْمَا, one word there, two in the engine), the key is the engine's word."""
    renumber = _engine_numbering(hafs_path, engine_ref) if engine_ref else {}
    with open(inventory_path, encoding="utf-8") as f:
        inv = json.load(f)
    old = inv["extends"]["size"]
    table = str.maketrans({v["char"]: v["nearest"] for v in inv["vocab"][old:]})
    warsh, hafs = load_kfgqpc(warsh_path), load_kfgqpc(hafs_path)
    words = {}
    for s in surahs or range(1, 115):
        w = surah_words(warsh, s, mushaf, table)
        h = surah_words(hafs, s, "hafs", table)
        alt, href = {}, {}
        # Every word read otherwise in Hafs, for the stretch around a listed word, even where the two number the ayahs
        # differently: «لِيُرَوْا أَعْمَالَهُمْ» begins Warsh's 99:7 and goes on in Hafs's 99:6, and the Hafs stretch
        # must read لِيُرَوْا without the fatha naql gives it in Warsh (the user's take, 2026-12-08).
        ctx = {}
        sm = difflib.SequenceMatcher(a=[key(x["text"]) for x in w], b=[key(x["text"]) for x in h], autojunk=False)
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op != "equal" and not (op == "replace" and i2 - i1 == j2 - j1):
                continue
            for i, j in zip(range(i1, i2), range(j1, j2)):
                a, b = w[i], h[j]
                if a["sounds"] != b["sounds"] and not (a["last"] and a["sounds"].rstrip(VOWELS) == b["sounds"].rstrip(VOWELS)):
                    ctx[i] = b["sounds"]
                if a["sounds"] == b["sounds"] or a["first"] != b["first"] or a["last"] != b["last"]:
                    continue
                # An ayah's last word: a vowel said only going on into the next ayah (Warsh's ya in لَتُرْدِينِ,
                # وَعِيدِ) is not said at a stop, where the reciter mostly is.
                if a["last"] and a["sounds"].rstrip(VOWELS) == b["sounds"].rstrip(VOWELS):
                    continue
                alt[i] = b["sounds"]
                href[i] = b["ref"]
        for i in alt:
            span = [k for k in (i - 1, i, i + 1) if 0 <= k < len(w) and w[k]["ref"][1] == w[i]["ref"][1]]
            ws = "".join(w[k]["sounds"] for k in span)
            hs = "".join(alt[i] if k == i else _neighbour(w[k]["sounds"], alt.get(k, ctx.get(k, w[k]["sounds"])),
                                                          w[i]["sounds"], alt[i], k < i) for k in span)
            if ws == hs:
                continue
            _, a, n = w[i]["ref"]
            nxt = (w[i + 1]["sounds"], alt[i + 1]) if i + 1 in alt and w[i + 1]["ref"][1] == w[i]["ref"][1] else None
            rule = rule_of(w[i]["sounds"], alt[i], w[i]["rules"], nxt)
            if mushaf == "qaloon" and rule == "naql":  # Qalun has no naql (but آلْآن): a hamza read otherwise
                rule = "hamza"
            if side == "hafs":
                _, ha, hn = href[i]
                hn = renumber.get((s, ha), {}).get(hn, hn)
                words[f"{s}:{ha}:{hn}"] = [hs, ws, alt[i], w[i]["sounds"], rule]
            else:
                words[f"{s}:{a + 1 if s == 1 else a}:{n}"] = [ws, hs, w[i]["sounds"], alt[i], rule]
    return {
        "version": "hafs-forms-v2",
        "source": f"KFGQPC {'Qaloon' if mushaf == 'qaloon' else 'Warsh'} and Hafs texts through the riwayat phonemizer: draft (tools/hafs_forms.py)",
        "rules": RULES,
        "words": words,
    }


def main(warsh_path, hafs_path, inventory_path, out_path, mushaf="warsh", side="warsh", engine_ref=None):
    out = build(warsh_path, hafs_path, inventory_path, mushaf=mushaf, side=side, engine_ref=engine_ref)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print(f"{len(out['words'])} words read differently in Hafs -> {out_path}")


if __name__ == "__main__":
    opts = dict(a[2:].split("=", 1) for a in sys.argv[5:] if a.startswith("--") and "=" in a)
    main(*sys.argv[1:5], **{k.replace("-", "_"): v for k, v in opts.items() if k in ("mushaf", "side", "engine-ref")})
