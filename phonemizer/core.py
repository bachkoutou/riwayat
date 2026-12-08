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
LOW_STOP = chr(0x06EA)  # Warsh: imala mark; on an initial alif, wasl or naql
SUKUN_SIGN = chr(0x0652)
ROUND_ZERO = chr(0x06DF)
SMALL_HIGH_YA = "\u06E7"  # a long ii after a tatweel or a ya
IQLAB = {"\u06E2", "\u06ED"}
TANWIN_IZHAR = {"\u064B": "a", "\u064C": "u", "\u064D": "i"}
TANWIN_MERGED = {"\u0657": "a", "\u065E": "u", "\u0656": "i"}
HAMZA_ABOVE, HAMZA_BELOW = "\u0654", "\u0655"
PAUSE_SIGNS = set("\u06D6\u06D7\u06D8\u06D9\u06DA\u06DB\u06DC")
VOWEL = {FATHA: "a", DAMMA: "u", KASRA: "i"}

# The opening letters (al-huruf al-muqatta'a), as their names are said. Draft: the madd lengths are in aux, later.
OPENING_WORDS = {"الم", "المص", "الر", "المر", "كهيعص", "طه", "طسم", "طس", "يس", "ص", "حم", "عسق", "ق", "ن"}
LETTER_NAMES = {
    "ا": "ءaلiف", "ل": "لAم", "م": "مIم", "ص": "صAد", "ر": "رA", "ك": "كAف", "ه": "هA", "ي": "يA", "ع": "عaين",
    "ط": "طA", "س": "سIن", "ح": "حA", "ق": "قAف", "ن": "نUن",
}
WASL_NOUNS = {"سم", "بن", "مرأ", "مرؤ", "مرئ", "ثن", "ثنت", "بنت", "مرأت"}  # after the hamzat al-wasl
# New sounds for Warsh (inventory riwayat-warsh-v0; drafts for the reciters):
IMALA_SHORT, IMALA_LONG = "e", "E"  # a vowel with imala or taqlil (between a and i)
TASHEEL = "ٴ"  # a softened hamza (between hamza and the vowel)
LONG = {"a": "A", "i": "I", "u": "U", IMALA_SHORT: IMALA_LONG}
SHORT = {v: k for k, v in LONG.items()}
NAFI = ("warsh", "qaloon")  # the two riwayat from Nafi': their KFGQPC texts mark things the same way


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
    carrier: str | None = None  # the letter a hamza was written on, when it was a ya
    naql: bool = False  # Warsh: a word-initial bare alif with a vowel: the hamza whose vowel moved back (naql)
    second_hamza: bool = False  # the second of two hamzas in one word («أَئِنَّكُمْ»): softened (tasheel)
    ikhtilas: bool = False  # Qalun: «نِعِمَّا», the kasra said briefly
    marks: set = field(default_factory=set)

    @property
    def is_hamza(self) -> bool:
        return self.base in HAMZAS


def parse_word(word: str, mushaf: str) -> list[Unit]:
    """Read a word into units, translating the mushaf's marks. `mushaf` is "hafs", "warsh" or "qaloon" (KFGQPC
    texts; Warsh and Qalun use the same marks)."""
    units: list[Unit] = []
    word = word.replace("\u0622", "\u0627\u0653")  # آ as one character = alif + madda
    for ch in word:
        if ch in PAUSE_SIGNS:
            continue
        if _is_mark(ch):
            if units and ch in VOWEL and units[-1].marks & {SMALL_YA, SMALL_WAW} and units[-1].marks & set(VOWEL):
                # 27:37 «ءَاتَيٰنِۦَ»: a vowel after the small ya is that ya's: a ya letter with its vowel (آتانِيَ).
                small = SMALL_YA if SMALL_YA in units[-1].marks else SMALL_WAW
                units[-1].marks.discard(small)
                units.append(Unit(base="ي" if small == SMALL_YA else "و", marks={ch}))
                continue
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
            u.carrier, u.base = u.base, "ء"
        if u.base == "ٱ":  # alif wasla (Hafs)
            u.base, u.wasl = "ا", True
        _apply_marks(u)
        _mushaf_marks(u, i, mushaf, out)
        out.append(u)
    if mushaf in NAFI:
        _warsh_spelling(out, mushaf)
    return out


def _two_hamzas_in_word(units: list[Unit]) -> None:
    """Two hamzas at the start of a word («أَئِنَّكُمْ», «ءَأَنذَرْتَهُمْ» are written otherwise): the second is softened.
    The texts write it in three ways: as a hamza letter («أَئِنَّكُمْ»); not at all, a round zero on the first
    («أَ۟ذَا»: إذا, «أَٰ۟نزِلَ»: أُنزل); or as a letter with the low mark («أَي۪مَّةَ», «أَٰوْ۟نَبِّئُكُم»). An unwritten
    second hamza has a damma before an unvowelled letter (a passive verb: أُنزل، أُشهدوا، أُلقي), else a kasra. The
    small alif the Qalun text writes on the first is the alif Qalun puts between the two (idkhal). Drafts."""
    h = 1 if len(units) > 1 and units[0].base in "وف" and units[0].vowel and not units[0].shadda else 0
    if len(units) < h + 2 or units[h].base != "أ" or units[h].vowel != "a":
        return
    first, v = units[h], units[h + 1]
    if v.base == "و" and ROUND_ZERO in v.marks:  # «أَٰوْ۟نَبِّئُكُم»: the second hamza's damma, as a waw
        first.silent = False
        v.base, v.vowel, v.silent, v.sukun, v.second_hamza = "ء", "u", False, False, True
    elif ROUND_ZERO in first.marks:
        first.silent = False
        units.insert(h + 1, Unit(base="ء", vowel="i" if v.vowel and not v.sukun else "u", second_hamza=True))
    elif v.base in "ئأؤء" and v.vowel:
        v.second_hamza = True
    elif v.base == "ي" and LOW_STOP in v.marks:
        v.base, v.vowel, v.imala, v.second_hamza = "ء", "i", False, True


def _warsh_spelling(units: list[Unit], mushaf: str = "warsh") -> None:
    """Conventions of the KFGQPC Warsh and Qalun texts that need a letter's neighbours (drafts, for the reciters)."""
    _two_hamzas_in_word(units)
    # 2:13: the low mark on an initial alif followed by a vowel is naql (the hamza of the word), not wasl; but on
    # a vowelled alif before a doubled letter it is hamzat al-wasl («اِ۪تَّبِعْ», «اِتَّخَذُوا»; «ا۪نَّ», with no
    # vowel written, is إِنَّ). Qalun has no naql.
    if (mushaf == "qaloon" and len(units) > 1 and units[0].wasl and LOW_STOP in units[0].marks and not units[0].vowel
            and units[1].vowel and not units[1].sukun):
        units[0].vowel = "i"  # 5:15 «ا۪لَىٰ»: the mark below stands for the hamza's kasra (after another hamza)
    if (mushaf == "warsh" and len(units) > 1 and units[0].wasl and LOW_STOP in units[0].marks and units[1].vowel
            and not units[1].sukun and not (units[1].shadda and units[0].vowel)):
        units[0].wasl, units[0].naql = False, True
        units[0].vowel = units[0].vowel or "i"  # 21:45 «ا۪ذَا»: the mark below stands for the hamza's kasra (draft)
    # 76:1: a ya with a sukun and a hamza mark, before an alif carrying the tanwin: ya sakin, then the hamza.
    for i, u in enumerate(list(units)):
        follow = units[i + 1] if i + 1 < len(units) else None
        if ((u.carrier or u.base == "ئ") and SUKUN_SIGN in u.marks and follow is not None and follow.base == "ا"
                and (follow.tanwin or follow.vowel)):
            u.base, u.carrier, u.sukun = "ي", None, True
            units.insert(i + 1, Unit(base="ء"))
            break
    for i, u in enumerate(units):
        prev = units[i - 1] if i else None
        follow = units[i + 1] if i + 1 < len(units) else None
        bare_vowel = u.base == "ا" and prev is not None and u.vowel == "a" and u.marks == {FATHA}
        if bare_vowel and follow is None and not prev.vowel and i > 1:
            u.iqlab = True  # 43:58 «جَدَلاَۖ بَلْ»: written elsewhere «اَۢ»; here the small mim is missing
        elif bare_vowel and prev.vowel and follow is not None:
            if prev.vowel == "i":
                u.base = "ي"  # 19:18 «لِاَهَبَ»: read «لِيَهَبَ» (draft)
            else:
                u.naql = True  # 7:97 «أَوَاَمِنَ»: naql inside the word; the waw already carries the fatha
                continue
        # Tanwin (or a tanwin turned into m) written on the alif or ya after the letter: it is that letter's.
        if prev and u.base in ("ا", "ى", DOTLESS_YA) and (u.tanwin or u.iqlab):
            prev.tanwin = prev.tanwin or u.tanwin
            prev.tanwin_merged = prev.tanwin_merged or u.tanwin_merged
            prev.iqlab = prev.iqlab or u.iqlab
            if u.iqlab and not prev.vowel:
                prev.vowel = u.vowel  # 76:2: the fatha is written on the alif too
            u.tanwin, u.tanwin_merged, u.iqlab, u.vowel = None, False, False, None
        # An unmarked alif after prefix letters (wa-, fa-, bi-, ka-, li-) and before the lam of al-: hamzat al-wasl.
        # Also before a doubled or sukun letter («فَاتَّقُوا», «فَاسْتَوَىٰ»): a long aa can't come before them; nor
        # before a letter the text leaves unmarked (2:59 «فَانفَجَرَتْ», the noon hidden: ikhfa).
        if (u.base == "ا" and 0 < i <= 2 and not u.marks and follow is not None
                and (follow.base == "ل" or follow.shadda or follow.sukun or _unmarked(follow, units[i + 2] if i + 2 < len(units) else None))
                and (all(x.base in "وفبكل" and x.vowel for x in units[:i])
                     or (i == 1 and units[0].base == "ت" and "".join(x.base for x in units[2:4]) == "لل"))):  # «تَاللَّهِ»
            u.wasl = True
        # Qalun, «نِعِمَّا» (2:270, 4:58): the low mark before the doubled mim is the kasra said briefly (ikhtilas).
        if mushaf == "qaloon" and u.imala and u.base == "ع" and follow is not None and follow.shadda:
            u.imala, u.ikhtilas, u.vowel = False, True, "i"
        # The imala mark stands where the fatha would be.
        if u.imala and not u.vowel:
            u.vowel = "a"


def _unmarked(u: Unit, after: Unit | None) -> bool:
    """A letter the text leaves with no vowel at all (2:59 «فَانفَجَرَتْ», the noon hidden), its tanwin not written on the
    alif after it either (7:26 «لِبَاساٗ», a long aa)."""
    if u.vowel or u.long_after or u.tanwin or u.sukun or u.shadda:
        return False
    return not (after is not None and after.base in ("ا", "ى", DOTLESS_YA) and (after.tanwin or after.iqlab or after.marks))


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
    if initial_alif and ROUND_ZERO in m and not u.vowel:
        u.naql, u.vowel = True, "u"  # 20:21 «ا۟خْر۪ىٰ»: the 119 words so written all start with a hamza with damma
        return
    if initial_alif and u.long_after and not u.vowel and not m & {chr(0x06EC), LOW_STOP}:
        u.naql, u.vowel = True, "a"  # 53:18 «اٰيَٰتِ»: naql of a hamza followed by a long aa
        return
    if initial_alif and m & {"\u06EC", "\u06EA", "\u06DF"}:
        u.wasl = True
        return
    if initial_alif and u.vowel and not u.shadda:
        u.naql = True  # «قَدَ اَفْلَحَ»: the hamza is dropped and its vowel moved to the letter before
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
        if u.wasl or u.silent or u.naql:
            continue
        if u.base == "ل" and not u.vowel and not u.sukun and not u.shadda:
            continue  # the lam of «ال» before a sun letter
        return _consonant(u.base)
    return None


def _starts_with_wasl(units: list[Unit]) -> bool:
    return bool(units) and units[0].wasl


def _wasl_start_vowel(units: list[Unit], mushaf: str) -> str:
    """The vowel hamzat al-wasl takes when an ayah starts with it."""
    # The vowel the Warsh text writes on hamzat al-wasl is the previous word's last vowel (where to connect),
    # not the vowel to start with: the usual rule applies to both texts.
    if len(units) > 1 and units[1].base == "ل":
        return "a"  # «ال»
    if "".join(u.base for u in units[1:4]) in WASL_NOUNS or "".join(u.base for u in units[1:3]) in WASL_NOUNS:
        return "i"  # «ٱسۡمُهُۥ», «ٱمۡرُؤٌا»: nouns start with kasra, whatever the third letter's vowel
    if len(units) > 1 and units[1].shadda:  # the doubled second letter is also the third: «ٱتُّبِعُواْ», «ٱتَّقُواْ»
        return "u" if units[1].vowel == "u" else "i"
    if len(units) > 2 and units[2].vowel == "u":
        return "u"
    return "i"


def word_sounds(units: list[Unit], *, first: bool, nxt: list[Unit] | None, mushaf: str,
                prev: list[Unit] | None = None, notes: list[str] | None = None, gem: list[int] | None = None) -> str:
    """The sounds of one word read in wasl (connected to `nxt`, the next word's units, if any). The positions of
    doubled letters (written once) are added to `gem`; -1 there means the word merges into the next word's first
    letter (idgham), which is doubled even where the text writes no shadda."""
    out: list[str] = []
    gem = [] if gem is None else gem
    after_tanwin = False
    letters = "".join(u.base for u in units)
    for idx, u in enumerate(units):
        follow = units[idx + 1] if idx + 1 < len(units) else None
        if idx == 0 and mushaf in NAFI and _two_hamzas(units, prev):
            _note(notes, "two-hamzas-across-words")
            v = u.vowel or prev[-1].vowel or "a"  # the text often leaves the vowel out: the previous hamza's (draft)
            out += [TASHEEL, LONG[v] if u.long_after else v]  # 2:30 «هَٰٓؤُلَآءِ ان» (draft: one wajh)
            continue
        if u.wasl:
            if first and idx == 0:
                _note(notes, "wasl-start")
                out += ["ء", _wasl_start_vowel(units, mushaf)]
            continue
        if u.silent:
            continue
        if u.second_hamza:
            _note(notes, "two-hamzas-in-word")
            out += [TASHEEL, LONG[u.vowel] if u.long_after else u.vowel]
            continue
        if u.naql:
            _note(notes, "naql" if not first else "naql-at-ayah-start")
            if first and idx == 0:
                out += ["ء", LONG[u.vowel] if u.long_after else u.vowel]  # at the start of an ayah the hamza is said
            continue
        base = u.base
        if u.soft and base == "ا":
            _note(notes, "tasheel")
            out += [TASHEEL, LONG["e" if u.imala else "a"] if u.long_after else (u.vowel or "a")]
            continue  # «ءَاٰ۬مَنتُم»: a softened hamza (draft)
        if base in ("و", "ي", "ى", DOTLESS_YA) and u.long_after and not u.vowel and not u.shadda:
            if out and out[-1] in ("a", IMALA_SHORT):
                out[-1] = LONG[out[-1]]  # «الصلوٰة»: the waw isn't said; the small alif makes the fatha long
            continue
        # Long vowels written with a letter: alif / alif maqsura after fatha, waw after damma, ya after kasra.
        if not u.vowel and not u.shadda and not u.sukun and not u.tanwin:
            if base in ("ا", "ى") or (base == DOTLESS_YA and out and out[-1] in ("a", IMALA_SHORT)):
                if after_tanwin:
                    continue
                if (mushaf in NAFI and base == "ا" and follow is not None and follow.sukun
                        and (mushaf == "warsh" or (follow.base == "ل" and idx + 2 < len(units)))):
                    _note(notes, "naql-al-short")
                    continue  # «اَ۬لَاسْمَآءَ»: an alif before a sukun isn't a long vowel (the hamza dropped by naql)
                if (mushaf in NAFI and base == "ا" and follow is None and not u.madda and nxt is not None
                        and letters.lstrip("وف") == "أنا" and not units[-2].shadda
                        and not (mushaf == "qaloon" and _first_unit_hamza(nxt))):
                    _note(notes, "ana-alif")
                    continue  # 20:11 «أَنَا رَبُّكَ»: the alif is said only at a stop or (written with madda) before hamza
                if out and out[-1] in ("a", IMALA_SHORT):
                    out[-1] = LONG[out[-1]]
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
                _note(notes, "iqlab")
                out.append("م")
                continue
            if merged:
                _note(notes, "idgham")
                continue
            if base == "ن" and follow is None and nxt_letter in IDGHAM_GHUNNA | IDGHAM_PLAIN:
                _note(notes, "idgham")
                gem.append(-1)
                continue  # idgham across words: the text doesn't always double the next letter
            if base == "ن" and nxt_letter in IKHFA:
                _note(notes, "ikhfa")
                out.append("ں")
                continue
            if base == "ل" and idx > 0 and units[idx - 1].wasl and nxt_unit is not None and nxt_unit.shadda:
                _note(notes, "sun-lam")
                continue
            if base == "ل" and follow is not None and follow.base == "ه" and "لله" in letters:
                _note(notes, "allah-lam")
                gem.append(len(out))
                out += ["ل", "A"]  # 1:1 (Warsh): the doubled lam of the name of Allah, written without shadda
                continue
            # The unmarked lam after hamzat al-wasl, or after the prefix لِ (2:78 «لِّلذِينَ»), before a letter that isn't
            # doubled: the doubled lam of «الَّذِي», «الَّتِي», «الَّيْل» (2:163 «اِ۬ليْلِ», its ya with sukun).
            if (base == "ل" and idx > 0 and follow is not None and not follow.shadda and not u.sukun and not u.vowel
                    and (units[idx - 1].wasl or (idx == 1 and units[0].base == "ل" and units[0].vowel == "i"))):
                _note(notes, "alladhina-lam")
                gem.append(len(out))
                out += ["ل", "a"]  # «اَ۬لذِينَ», «الَّتِي»: the doubled lam the Warsh text leaves unmarked
                continue
        if u.sukun and follow is None and nxt and _first_unit_doubled(nxt):
            _note(notes, "idgham")
            continue  # 2:7 (Warsh): «مَنْ يَّقُولُ», the text keeps the sukun but doubles the next letter: idgham
        after_tanwin = False
        if base in HAMZAS and u.madda and not u.vowel:
            out += ["ء", "A"]  # «ٱلۡأٓخِرَة»: hamza + long aa
            continue
        if u.shadda:
            gem.append(len(out))
        out.append(_consonant(base))
        v = u.vowel
        if u.ikhtilas:
            _note(notes, "ikhtilas")
        if v == "a" and u.imala:
            _note(notes, "imala")
            v = IMALA_SHORT  # «ر۪ء۪ا», «مُوس۪ىٰ»: imala / taqlil (draft: one sound for both degrees)
        if v:
            if u.long_after or _allah_lam(letters, idx, u):
                _note(notes, "silat-mim") if base == "م" and v == "u" else None
                out.append(LONG[v])
            else:
                out.append(v)
        elif u.long_after and base not in HAMZAS:
            _note(notes, "imala") if u.imala else None
            out.append(IMALA_LONG if u.imala else "A")
        if u.iqlab and not u.tanwin:  # (an unvowelled noon with iqlab was handled above)
            _note(notes, "iqlab")
            out.append("م" if nxt is not None else "ن")  # tanwin turned into m before b: a vowel and a small mim
            after_tanwin = True
            continue
        if u.tanwin:
            out.append(u.tanwin)
            after_tanwin = True
            if u.iqlab:
                out.append("م" if nxt is not None else "ن")  # nothing follows: the tanwin's noon is plain
            elif nxt is not None and nxt[0].naql and not (mushaf in NAFI and _two_hamzas(nxt, units)):
                _note(notes, "naql-onto-tanwin")
                v = nxt[0].vowel
                out += ["ن", LONG[v] if nxt[0].long_after else v]  # «بِقَبَسٍ اَوَ», «سُوٓءٍ اٰيَةً»: naql onto the noon
            elif nxt is not None and _starts_with_wasl(nxt):
                _note(notes, "tanwin-before-wasl")
                # 2:61: the noon takes a kasra before hamzat al-wasl; the Warsh text writes that vowel on the alif.
                out += ["ن", (nxt[0].vowel if mushaf in NAFI else None) or "i"]
            elif u.tanwin_merged and nxt is not None:
                nl = _first_sound_letter(nxt)
                if nl in IKHFA:
                    _note(notes, "ikhfa")
                    out.append("ں")
                elif nl in IDGHAM_GHUNNA | IDGHAM_PLAIN:
                    _note(notes, "idgham")
                    gem.append(-1)  # idgham: nothing said; the next letter is doubled
            else:
                out.append("ن")
    # Qalun, two hamzas across words with the same vowel (4:22 «النِّسَآ۟ إِلَّا»): the text drops the first hamza
    # and marks its place with a round zero. With kasra or damma it is softened (with fatha it is dropped: «جَا أَحَدٞ»).
    last = units[-1] if units else None
    if (mushaf == "qaloon" and nxt is not None and last is not None and last.base == "ا" and last.madda
            and ROUND_ZERO in last.marks and _first_unit_hamza(nxt) and nxt[0].vowel in ("i", "u") and out):
        _note(notes, "two-hamzas-across-words")
        if out[-1] in SHORT.values() or out[-1] in ("a",):
            out[-1] = LONG.get(out[-1], out[-1])
        out += [TASHEEL, nxt[0].vowel]
    # 53:18 «مِنَ اٰيَٰتِ»: the naql of a hamza followed by a long aa lengthens the vowel the text wrote before it.
    if nxt is not None and nxt[0].naql and nxt[0].long_after and out and out[-1] in ("a", IMALA_SHORT) and not after_tanwin:
        _note(notes, "naql")
        out[-1] = LONG[out[-1]]
    # A long vowel at the end of a word shortens before hamzat al-wasl (two sukuns meet).
    if nxt is not None and _starts_with_wasl(nxt) and out and out[-1] in SHORT:
        _note(notes, "madd-shortened-before-wasl")
        out[-1] = SHORT[out[-1]]
    return "".join(out)


def _note(notes: list[str] | None, rule: str) -> None:
    """Record that a rule (an id in rules/warsh.toml) shaped this word, for the review sheet."""
    if notes is not None and rule not in notes:
        notes.append(rule)


def _two_hamzas(units: list[Unit], prev: list[Unit] | None) -> bool:
    """Warsh text: does this word start with the second of two hamzas meeting across words? It follows a word ending
    in a hamza and starts with an alif that is bare, naql, or marked like wasl but followed by a vowel, except
    «ال» with naql («مِّلْءُ اُ۬لَارْضِ»). Found by reading every such pair in the text (step 1 report)."""
    if not prev or not units or units[0].base != "ا" or not _ends_with_hamza(prev):
        return False
    first = units[0]
    if first.naql or not first.marks:
        return True
    if first.wasl and len(units) > 1 and units[1].vowel and not units[1].sukun:
        al_naql = (units[1].base == "ل" and len(units) > 3 and units[2].base == "ا" and not units[2].madda)
        return not al_naql
    return False


def _first_unit_hamza(units: list[Unit]) -> bool:
    return bool(units) and units[0].base in HAMZAS


def _ends_with_hamza(units: list[Unit]) -> bool:
    said = [u for u in units if not u.silent]
    return bool(said) and said[-1].base in HAMZAS and bool(said[-1].vowel)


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
    if last.iqlab and not last.tanwin and last.vowel and (s.endswith(last.vowel + "م") or s.endswith(last.vowel + "ن")):
        s = s[:-2]  # 4:137, 4:176: stopping drops a tanwin written as iqlab (vowel + small mim)
        if last.base == "ة" and s.endswith("ت"):
            return s[:-1] + "ه"  # 2:249 «غُرۡفَةَۢ»
        return s + "A" if last.vowel == "a" else s
    if units[-1].base == "ا" and units[-1].silent and s.endswith("a"):
        return s[:-1] + "A"  # 2:258 «أَنَا۠»: the alif not said in wasl is said at the stop
    if last.tanwin:
        if s.endswith("ن") or s.endswith("ں") or s.endswith("م"):  # noqa: the tanwin's noon, however it was said
            s = s[:-1]
        if last.tanwin == "a" and last.base != "ة":
            return s[:-1] + "A"
        s = s[:-1]
    elif s and s[-1] in "aiu":
        s = s[:-1]
    if last.base == "ة" and s.endswith("ت"):
        s = s[:-1] + "ه"
    if s.endswith("iي") and not last.shadda:
        s = s[:-2] + "I"  # 20:13: «لِذِكْرِيَ» stopped on: a long ii
    elif s.endswith("uو") and not last.shadda:
        s = s[:-2] + "U"
    return s


def opening_letters(units: list[Unit], gem: list[int] | None = None, lazim: list[int] | None = None) -> str | None:
    """The sounds of a word of opening letters («الٓمٓ», «طه»), or None if the word isn't one: no short vowel, no
    sukun, no tanwin, and only letters that have names. A consonant ending one name merges into the same consonant
    starting the next («لام ميم»: one m, doubled). The long vowel of a three-letter name («لام») is added to
    `lazim`."""
    if not units or any(u.sukun or u.tanwin for u in units):
        return None
    if not all(u.base in LETTER_NAMES or u.base in HAMZAS for u in units):
        return None
    word = "".join("ا" if u.base in HAMZAS else u.base for u in units)
    vowelled = any(u.vowel for u in units)
    if vowelled and not (word in OPENING_WORDS and (any(u.madda or u.imala for u in units))):
        return None  # a vowelled word is read as opening letters only when the Warsh text marks it so (2:1, 20:1)
    out = ""
    for u in units:
        name = LETTER_NAMES["ا" if u.base in HAMZAS else u.base]
        if u.imala and name.endswith("A"):
            name = name[:-1] + IMALA_LONG  # 20:1 (Warsh): the ha of «طه» with imala (draft)
        if out and out[-1] == name[0]:
            name = name[1:]
            if gem is not None:
                gem.append(len(out) - 1)  # «لام ميم»: the merged m is doubled
        full = LETTER_NAMES["ا" if u.base in HAMZAS else u.base]
        if lazim is not None and len(full) == 3 and full[1] in "AIU" + IMALA_LONG:
            lazim.append(len(out) + full.index(full[1]) - (len(full) - len(name)))
        out += name
    return out


def ayah_sounds(words: list[str], *, mushaf: str) -> list[str]:
    """The sounds of each word of an ayah read continuously, the last word in its stopping form."""
    return [d["sounds"] for d in ayah_detail(words, mushaf=mushaf)]


def ayah_detail(words: list[str], *, mushaf: str) -> list[dict]:
    """For each word: its text, its sounds, and the ids of the rules that shaped them (see rules/warsh.toml).
    Features the text spells or marks itself (silent letters, written long vowels) aren't listed as rules."""
    parsed = [parse_word(w, mushaf) for w in words]
    out = []
    for i, units in enumerate(parsed):
        nxt = parsed[i + 1] if i + 1 < len(parsed) else None
        notes: list[str] = []
        gem: list[int] = []
        lazim: list[int] = []
        named = opening_letters(units, gem, lazim) if i == 0 else None
        if named is not None:
            out.append({"word": words[i], "sounds": named, "rules": ["opening-letters"], "gem": gem, "lazim": lazim,
                        "merges_next": False, "wasl": named, "waqf": named, "opening": True})
            continue
        prev = parsed[i - 1] if i else None
        s = word_sounds(units, first=i == 0, nxt=nxt, mushaf=mushaf, prev=prev, notes=notes, gem=gem)
        # Read on with nothing after it, and stopped on: as if the reader paused after this word.
        wasl = s if nxt is None else word_sounds(units, first=i == 0, nxt=None, mushaf=mushaf, prev=prev)
        stopped = waqf_form(wasl, units)
        if nxt is None:
            if stopped != s:
                notes.append("waqf")
            s = stopped
        out.append({"word": words[i], "sounds": s, "rules": notes, "gem": [g for g in gem if 0 <= g < len(s)], "lazim": [],
                    "merges_next": -1 in gem, "wasl": wasl, "waqf": stopped, "opening": False})
    # Idgham across words (2:18 «وَبَرْقٞ يَجْعَلُونَ»): the next word's first letter is doubled, even where the text
    # writes no shadda; shown on that word too (the reference adds it to the ayah's gem row the same way).
    for prev, d in zip(out, out[1:]):
        if prev["merges_next"]:
            first = next((j for j, c in enumerate(d["sounds"]) if c not in "aiuAIUeE"), None)
            if first is not None and first not in d["gem"]:
                d["gem"] = sorted(d["gem"] + [first])
    return out
