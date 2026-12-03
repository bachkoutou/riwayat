"""Reference entries in the shape of Tilawa's ref-v3, so the Tilawa engine can read a Warsh reference.

Per ayah: `p` the sounds (words joined by `|`, the last word in its stopping form), `o` where each word starts,
`aux` one digit per sound of `p`, `waqf` each word's stopping forms, `wm` the madd class when stopping on the word,
`iso` each word said alone, `we` the last word read on (not stopped).

`aux`: the engine reads `gem` and `madd` (to measure durations, a report, not a mistake check); it needs the other
three rows to exist, so they are zeros for now (not computed: see the step 1 report).
"""
from .core import IMALA_LONG, TASHEEL, ayah_detail

LONG_VOWELS = set("AIU" + IMALA_LONG)
VOWELS = set("aiu") | LONG_VOWELS | {"e"}
HAMZA_SOUNDS = {"ء", TASHEEL}
BADAL = 8  # Warsh only (draft): a long vowel after a hamza, «ءَامَنَ»; read 2, 4 or 6 counts

MADD_CLASSES = {"0": "none", "1": "tabii", "2": "munfasil", "3": "muttasil", "4": "lazim", "5": "aarid",
                "6": "leen", "7": "muttasil_waqf", "8": "badal"}


def _no_badal(p: str, k: int, end: int) -> bool:
    """Warsh's exceptions to the badal (draft, for the reciters): the long vowel at k, after a hamza, is a natural
    madd (2 counts) when the hamza follows a consonant with sukun in the word («اَ۬لْقُرْءَانَ», «مَسْـُٔولًا»; not a
    leen letter: «سَوْءَٰتِهِمَا» keeps its badal), in
    «إِسْرَٰٓءِيلَ», and on the alif of a tanwin stopped on («شَيْـًٔا» at the end of an ayah)."""
    before = p[k - 2] if k >= 2 else "|"
    if before not in VOWELS and before not in "|وي" and before not in HAMZA_SOUNDS:  # «سَوْءَٰت»: a leen letter
        return True
    if p[max(0, k - 4):k + 1] == "سرAءI":
        return True
    return k == end - 1 and p[k] == "A"


def madd_row(p: str, opening: set[int], badal: bool, gem: str = "", lazim: set[int] = frozenset()) -> list[int]:
    """The madd class of each sound of `p` (the ayah's sounds). `opening`: positions inside a word of opening letters;
    `lazim`: there, the long vowels of three-letter names («لام»). `badal`: give Warsh's madd al-badal its own class.
    `gem`: "1" where a letter is doubled."""
    row = [0] * len(p)
    starts = {0} | {i + 1 for i, c in enumerate(p) if c == "|"}
    end = len(p)
    for k, ch in enumerate(p):
        after = p[k + 1:]
        to_stop = after and all(c not in VOWELS and c != "|" for c in after)  # only consonants until the stop
        if ch in LONG_VOWELS:
            nxt = after[:1]
            calling = k - 1 in starts or (k - 3 in starts and p[k - 2] == "a")  # alone or after «وَ», «أَ», «فَ»
            if nxt in HAMZA_SOUNDS and calling and p[k - 1] in "يه" and ch == "A":
                row[k] = 2  # «يَٰٓأَيُّهَا», «هَٰٓؤُلَآءِ»: the «يا» of calling and the «ها» of attention are words of their own
            elif nxt == TASHEEL and k and p[k - 1] == "ء" and ch == "A":
                row[k] = 1  # Qalun «ءَٰا۬نذَرْتَهُمْ»: the alif put between two hamzas (idkhal) is a natural madd
            elif nxt in HAMZA_SOUNDS:
                row[k] = 7 if k + 2 == end else 3
            elif nxt == "|" and after[1:2] in HAMZA_SOUNDS:
                row[k] = 2
            elif k in lazim or (nxt and nxt not in VOWELS and nxt != "|" and gem[k + 1:k + 2] == "1"):
                row[k] = 4  # «الٓمٓ», «ٱلضَّآلِّينَ»
            elif k in opening:
                row[k] = 1  # «طه»: a two-letter name
            elif nxt and nxt not in VOWELS and nxt != "|" and after[1:2] and after[1:2] not in VOWELS | {"|"}:
                row[k] = 4 if not to_stop else 5  # a sukun after the madd (to_stop: only the stop made it)
            elif to_stop:
                row[k] = 5
            else:
                row[k] = 1
            if badal and row[k] == 1 and k > 0 and p[k - 1] in HAMZA_SOUNDS and not _no_badal(p, k, end):
                row[k] = BADAL
        elif ch in "وي" and k > 0 and p[k - 1] == "a" and (to_stop or k == end - 1 or k in opening) \
                and after[:1] not in VOWELS:
            row[k] = 6  # leen, at the stop («خَوْفٍۭ», «أَوْ») or in opening letters («عين»)
        elif (badal and ch in "وي" and k > 0 and p[k - 1] == "a" and after[:1] in HAMZA_SOUNDS
              and p[max(0, k - 2):k + 4] not in ("مaوءiل", "مaوءUد")):
            row[k] = 6  # Warsh: leen before a hamza in the word («شَيْءٍ»: 4 or 6), except «مَوْئِلًا», «الْمَوْءُۥدَةُ»
    return row


def stop_madd(d: dict) -> int:
    """The madd class of a word stopped on (`wm` in ref-v3): the madd the stop makes (aarid, leen, muttasil), else a
    lazim anywhere in the word, else the madd at its end. `d`: the word's entry from ayah_detail."""
    stopped = d["waqf"]
    if not stopped:
        return 0
    gem = "".join("1" if i in d["gem"] else "0" for i in range(len(stopped)))
    opening = set(range(len(stopped))) if d["opening"] else set()
    row = madd_row(stopped, opening, badal=False, gem=gem, lazim=set(d["lazim"]))
    end = 0
    if not (stopped[-1] in "وي" and d["wasl"][len(stopped):len(stopped) + 1] in VOWELS):  # 2:16 «ٱشۡتَرَوُاْ»: not leen
        for k in range(len(stopped) - 1, -1, -1):
            if stopped[k] in VOWELS and stopped[k] not in LONG_VOWELS:
                break
            if row[k]:
                end = row[k]
                break
    if end in (5, 6, 7):
        return end  # 1:7 «ٱلضَّآلِّينَ»: the madd at the stop, even with a lazim before it
    return 4 if 4 in row else end


def ayah_entry(s: int, a: int, words: list[str], *, mushaf: str) -> dict:
    detail = ayah_detail(words, mushaf=mushaf)
    sounds = [d["sounds"] for d in detail]
    p = "|".join(sounds)
    offsets, gem, opening, lazim = [], ["0"] * len(p), set(), set()
    at = 0
    for i, d in enumerate(detail):
        offsets.append(at)
        for g in d["gem"]:
            gem[at + g] = "1"
        if i and detail[i - 1]["merges_next"]:
            first = next((j for j, c in enumerate(d["sounds"]) if c not in VOWELS), None)
            if first is not None:
                gem[at + first] = "1"  # idgham: the merged letter is doubled
        if d["opening"]:
            opening |= set(range(at, at + len(d["sounds"])))
            lazim |= {at + k for k in d["lazim"]}
        at += len(d["sounds"]) + 1
    if p and gem[0] == "1":
        gem[0] = "0"  # 2:105 «مَّا»: the shadda only counts when joining the previous ayah
    madd = madd_row(p, opening, badal=mushaf == "warsh", gem="".join(gem), lazim=lazim)
    iso = []
    for w in words:
        alone = ayah_detail([w], mushaf=mushaf)[0]
        iso.append([alone["sounds"]])
    zeros = "0" * len(p)
    return {
        "s": s, "a": a, "w": list(words), "p": p, "o": offsets,
        "aux": {"gem": "".join(gem), "madd": "".join(map(str, madd)), "tafkheem": zeros, "ghunna": zeros,
                "qalqalah": zeros},
        "waqf": [[d["waqf"]] for d in detail],
        "wm": [stop_madd(d) for d in detail],
        "iso": iso,
        "we": detail[-1]["wasl"],
    }
