"""Turn the words of an ayah (KFGQPC text) into the sounds a reciter says, in Tilawa's notation.

Notation (tilawa-atomic-v3): consonants as Arabic letters; short vowels a i u; long vowels A I U; the ikhfa nasal ں;
a doubled (shadda) letter is written once. The whole ayah is read continuously (wasl), and its last word in its
stopping (waqf) form, as in Tilawa's reference.

Two steps:
1. `parse_word` reads a word into units (a letter and its features), translating each mushaf's own marks
   (KFGQPC Hafs and KFGQPC Warsh mark the same things differently) into the same features.
2. `ayah_sounds` applies the reading rules shared by both, word by word in context.

Riwayah-specific rules (Warsh's imala, tasheel, ...) are features the text marks; their sounds come later
(see rules/). Every rule here is a draft until a reciter confirms it.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# Letters
HAMZAS = set("ءأإؤئ")
SUN = set("تثدذرزسشصضطظلن")
IKHFA = set("تثجدذزسشصضطظفقك")
IDGHAM_GHUNNA = set("ينمو")
IDGHAM_PLAIN = set("لر")
DOTLESS_YA = "ے"  # ے, Warsh's final ya
TATWEEL = "\u0640"

# Marks shared by both texts
FATHA, DAMMA, KASRA = "\u064E", "\u064F", "\u0650"
SHADDA = "\u0651"
MADDA = {"\u0653", "\u06E4"}
DAGGER_ALIF = "\u0670"
SMALL_WAW, SMALL_YA = "\u06E5", "\u06E6"
SMALL_HIGH_YA = "\u06E7"  # a long ii after a tatweel or a ya
IQLAB = {"\u06E2", "\u06ED"}
TANWIN_IZHAR = {"\u064B": "a", "\u064C": "u", "\u064D": "i"}
TANWIN_MERGED = {"\u0657": "a", "\u065E": "u", "\u0656": "i"}
HAMZA_ABOVE, HAMZA_BELOW = "\u0654", "\u0655"
PAUSE_SIGNS = set("\u06D6\u06D7\u06D8\u06D9\u06DA\u06DB\u06DC")
VOWEL = {FATHA: "a", DAMMA: "u", KASRA: "i"}

# The opening letters (al-huruf al-muqatta'a), as their names are said. Draft: the madd lengths are in aux, later.
LETTER_NAMES = {
    "ا": "ءaلiف", "ل": "لAم", "م": "مIم", "ص": "صAد", "ر": "رA", "ك": "كAف", "ه": "هA", "ي": "يA", "ع": "عaين",
    "ط": "طA", "س": "سIن", "ح": "حA", "ق": "قAف", "ن": "نUن",
}
LONG = {"a": "A", "i": "I", "u": "U"}
SHORT = {v: k for k, v in LONG.items()}


@dataclass
class Unit:
    base: str
    vowel: str | None = None
    sukun: bool = False
    shadda: bool = False
    silent: bool = False
    tanwin: str | None = None
    tanwin_merged: bool = False
    madda: bool = False
    long_after: bool = False  # small alif / waw / ya after the vowel: the vowel is long
    iqlab: bool = False
    wasl: bool = False  # hamzat al-wasl at the word's start
    imala: bool = False  # Warsh: imala / taqlil mark (draft)
    soft: bool = False  # Warsh: changed or softened hamza mark (draft)
    marks: set = field(default_factory=set)

    @property
    def is_hamza(self) -> bool:
        return self.base in HAMZAS


def parse_word(word: str, mushaf: str) -> list[Unit]:
    """Read a word into units, translating the mushaf's marks. `mushaf` is "hafs" or "warsh" (KFGQPC texts)."""
    units: list[Unit] = []
    word = word.replace("\u0622", "\u0627\u0653")  # آ as one character = alif + madda
    for ch in word:
        if ch in PAUSE_SIGNS:
            continue
        if _is_mark(ch):
            if units:
                units[-1].marks.add(ch)
            continue
        units.append(Unit(base=ch))
    out: list[Unit] = []
    for i, u in enumerate(units):
        m = u.marks
        if u.base == TATWEEL:
            if HAMZA_ABOVE in m or HAMZA_BELOW in m:
                u.base = "ء"  # a hamza written on a tatweel
            elif out and m & {DAGGER_ALIF, SMALL_HIGH_YA}:
                out[-1].long_after = True  # a small alif or ya on a tatweel: the previous letter's vowel is long
                continue
            else:
                if out and m:  # a tatweel only stretches a letter (e.g. 19:79): its marks are that letter's
                    out[-1].marks |= m
                    _apply_marks(out[-1])
                    _mushaf_marks(out[-1], len(out) - 1, mushaf, out[:-1])
                continue
        if u.base in ("ي", DOTLESS_YA) and (HAMZA_ABOVE in m or HAMZA_BELOW in m):
            u.base = "ء"
        if u.base == "ٱ":  # alif wasla (Hafs)
            u.base, u.wasl = "ا", True
        _apply_marks(u)
        _mushaf_marks(u, i, mushaf, out)
        out.append(u)
    return out


def _apply_marks(u: Unit) -> None:
    """The features both mushafs mark the same way."""
    for mk in u.marks:
        if mk in VOWEL:
            u.vowel = VOWEL[mk]
        elif mk == SHADDA:
            u.shadda = True
        elif mk in MADDA:
            u.madda = True
        elif mk in (DAGGER_ALIF, SMALL_WAW, SMALL_YA, SMALL_HIGH_YA):
            u.long_after = True
        elif mk in IQLAB:
            u.iqlab = True
        elif mk in TANWIN_IZHAR:
            u.tanwin = TANWIN_IZHAR[mk]
        elif mk in TANWIN_MERGED:
            u.tanwin, u.tanwin_merged = TANWIN_MERGED[mk], True


def _mushaf_marks(u: Unit, i: int, mushaf: str, before: list[Unit]) -> None:
    m = u.marks
    prev_vowel = before[-1].vowel if before else None
    if mushaf == "hafs":
        if "\u06E1" in m:
            u.sukun = True
        if "\u0652" in m or "\u06E0" in m:
            u.silent = True
        if "\u06EA" in m:
            u.imala = True
        if "\u06EC" in m:
            u.soft = True
        return
    # warsh
    initial_alif = i == 0 and u.base == "ا"
    if initial_alif and m & {"\u06EC", "\u06EA", "\u06DF"}:
        u.wasl = True
        return
    if "\u06EA" in m:
        u.imala = True
    if "\u06EC" in m:
        u.soft = True
    if "\u06DF" in m:
        u.silent = True
    if "\u0652" in m:
        # On alif, or on a waw / ya after its own vowel, the sign marks a silent letter; elsewhere it is a sukun.
        if u.base == "ا" or (u.base == "و" and prev_vowel == "u") or (u.base in "يے" and prev_vowel == "i"):
            u.silent = True
        else:
            u.sukun = True


def _is_mark(ch: str) -> bool:
    import unicodedata

    return unicodedata.category(ch).startswith("M") or ch in ("\u0670", SMALL_WAW, SMALL_YA)


def _consonant(base: str) -> str:
    if base in HAMZAS:
        return "ء"
    if base == "ة":
        return "ت"
    if base == DOTLESS_YA or base == "ى":
        return "ي"
    return base


def _first_sound_letter(units: list[Unit]) -> str | None:
    """The first letter actually said in a word read in wasl (skipping hamzat al-wasl and an assimilated lam)."""
    for u in units:
        if u.wasl or u.silent:
            continue
        if u.base == "ل" and not u.vowel and not u.sukun and not u.shadda:
            continue  # the lam of «ال» before a sun letter
        return _consonant(u.base)
    return None


def _starts_with_wasl(units: list[Unit]) -> bool:
    return bool(units) and units[0].wasl


def _wasl_start_vowel(units: list[Unit], mushaf: str) -> str:
    """The vowel hamzat al-wasl takes when an ayah starts with it."""
    first = units[0]
    if first.vowel:  # Warsh writes it
        return first.vowel
    if len(units) > 1 and units[1].base == "ل":
        return "a"  # «ال»
    if len(units) > 2 and units[2].vowel == "u":
        return "u"
    return "i"


def word_sounds(units: list[Unit], *, first: bool, nxt: list[Unit] | None, mushaf: str) -> str:
    """The sounds of one word read in wasl (connected to `nxt`, the next word's units, if any)."""
    out: list[str] = []
    after_tanwin = False
    letters = "".join(u.base for u in units)
    for idx, u in enumerate(units):
        follow = units[idx + 1] if idx + 1 < len(units) else None
        if u.wasl:
            if first and idx == 0:
                out += ["ء", _wasl_start_vowel(units, mushaf)]
            continue
        if u.silent:
            continue
        base = u.base
        if base in ("و", "ي", "ى", DOTLESS_YA) and u.long_after and not u.vowel and not u.shadda:
            if out and out[-1] == "a":
                out[-1] = "A"  # «الصلوٰة»: the waw isn't said; the small alif makes the fatha long
            continue
        # Long vowels written with a letter: alif / alif maqsura after fatha, waw after damma, ya after kasra.
        if not u.vowel and not u.shadda and not u.sukun and not u.tanwin:
            if base in ("ا", "ى") or (base == DOTLESS_YA and out and out[-1] == "a"):
                if after_tanwin:
                    continue
                if out and out[-1] == "a":
                    out[-1] = "A"
                continue
            if base == "و" and out and out[-1] == "u":
                out[-1] = "U"
                continue
            if base in ("ي", DOTLESS_YA) and out and out[-1] == "i":
                out[-1] = "I"
                continue
            # An unmarked consonant: merged into the next (shadda) letter, or noon hidden (ikhfa) / turned (iqlab).
            nxt_unit = follow or (nxt[0] if nxt else None)
            nxt_letter = None
            if follow:
                nxt_letter = _consonant(follow.base)
            elif nxt:
                nxt_letter = _first_sound_letter(nxt)
            merged = (follow is not None and follow.shadda) or (
                follow is None and nxt and _first_unit_doubled(nxt))
            if base == "ن" and u.iqlab:
                out.append("م")
                continue
            if merged:
                continue
            if base == "ن" and follow is None and nxt_letter in IDGHAM_GHUNNA | IDGHAM_PLAIN:
                continue  # idgham across words: the text doesn't always double the next letter
            if base == "ن" and nxt_letter in IKHFA:
                out.append("ں")
                continue
            if base == "ل" and idx > 0 and units[idx - 1].wasl and nxt_unit is not None and nxt_unit.shadda:
                continue
        after_tanwin = False
        if base in HAMZAS and u.madda and not u.vowel:
            out += ["ء", "A"]  # «ٱلۡأٓخِرَة»: hamza + long aa
            continue
        out.append(_consonant(base))
        v = u.vowel
        if v:
            if u.long_after or _allah_lam(letters, idx, u):
                out.append(LONG[v])
            else:
                out.append(v)
        elif u.long_after and base not in HAMZAS:
            out.append("A")
        if u.iqlab and not u.tanwin and base != "ن":
            out.append("م")  # tanwin turned into m before b, written as a vowel and a small mim
            after_tanwin = True
            continue
        if u.tanwin:
            out.append(u.tanwin)
            after_tanwin = True
            if u.iqlab:
                out.append("م")
            elif nxt is not None and _starts_with_wasl(nxt):
                out += ["ن", "i"]  # 2:61: the tanwin's noon takes a kasra before hamzat al-wasl
            elif u.tanwin_merged and nxt is not None:
                nl = _first_sound_letter(nxt)
                if nl in IKHFA:
                    out.append("ں")
                # idgham: nothing; the next letter is doubled
            else:
                out.append("ن")
    # A long vowel at the end of a word shortens before hamzat al-wasl (two sukuns meet).
    if nxt is not None and _starts_with_wasl(nxt) and out and out[-1] in SHORT:
        out[-1] = SHORT[out[-1]]
    return "".join(out)


def _first_unit_doubled(units: list[Unit]) -> bool:
    for u in units:
        if u.wasl or u.silent:
            continue
        if u.base == "ل" and not u.vowel and not u.sukun and not u.shadda:
            continue
        return u.shadda
    return False


def _allah_lam(letters: str, idx: int, u: Unit) -> bool:
    """The doubled lam of the name of Allah is followed by a long aa the text doesn't write."""
    return u.base == "ل" and u.shadda and u.vowel == "a" and letters[idx + 1:idx + 2] == "ه" and (
        letters.endswith("لله") or letters.rstrip("\u0650").endswith("لله") or "الله" in letters or "لله" in letters)


def waqf_form(wasl: str, units: list[Unit]) -> str:
    """The stopping form of a word, from its wasl form: drop the last short vowel and tanwin; tanwin fath gives aa;
    ta marbuta becomes h."""
    last = next((u for u in reversed(units) if not u.silent and u.base not in ("ا", "ى") or u.tanwin), units[-1])
    s = wasl
    if last.base == "ه" and last.long_after and s and s[-1] in "UI":
        return s[:-1]  # 74:55: the pronoun's long vowel isn't said when stopping
    if last.iqlab and not last.tanwin and last.vowel and s.endswith(last.vowel + "م"):
        s = s[:-2]  # 4:137, 4:176: stopping drops a tanwin written as iqlab (vowel + small mim)
        return s + "A" if last.vowel == "a" else s
    if last.tanwin:
        if s.endswith("ن") or s.endswith("ں") or s.endswith("م"):
            s = s[:-1]
        if last.tanwin == "a" and last.base != "ة":
            return s[:-1] + "A"
        s = s[:-1]
    elif s and s[-1] in "aiu":
        s = s[:-1]
    if last.base == "ة" and s.endswith("ت"):
        s = s[:-1] + "ه"
    return s


def opening_letters(units: list[Unit]) -> str | None:
    """The sounds of a word of opening letters («الٓمٓ», «طه»), or None if the word isn't one: no short vowel, no
    sukun, no tanwin, and only letters that have names. A consonant ending one name merges into the same consonant
    starting the next («لام ميم»: one m, doubled)."""
    if not units or any(u.vowel or u.sukun or u.tanwin for u in units):
        return None
    if not all(u.base in LETTER_NAMES for u in units):
        return None
    out = ""
    for u in units:
        name = LETTER_NAMES[u.base]
        if out and out[-1] == name[0]:
            name = name[1:]
        out += name
    return out


def ayah_sounds(words: list[str], *, mushaf: str) -> list[str]:
    """The sounds of each word of an ayah read continuously, the last word in its stopping form."""
    parsed = [parse_word(w, mushaf) for w in words]
    out = []
    for i, units in enumerate(parsed):
        nxt = parsed[i + 1] if i + 1 < len(parsed) else None
        named = opening_letters(units)
        if named is not None:
            out.append(named)
            continue
        s = word_sounds(units, first=i == 0, nxt=nxt, mushaf=mushaf)
        if nxt is None:
            s = waqf_form(s, units)
        out.append(s)
    return out
