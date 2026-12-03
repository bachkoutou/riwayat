"""Write the correction app's content (spec: docs/specs/2026-12-03-correction-app.md §4) from what step 1 built.

Usage: python3 -I tools/app_content.py HAFS_JSON WARSH_JSON QALOON_JSON RULES_TOML AUDIO_DIR OUT_DIR

The app holds no rules of its own: every word's sounds, readable form and rules come from the phonemizer, so a
change in the rules is a new content version (the git commit), and each answer records the version it answered.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tomllib
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from differences import align, collect, distinct_forms  # noqa: E402
from phonemizer.core import ayah_detail  # noqa: E402
from phonemizer.reference import ayah_entry  # noqa: E402
from phonemizer.text import letters, load_kfgqpc  # noqa: E402
from review_sheet import SAMPLE, readable  # noqa: E402

# The public recordings shown with each ayah (EveryAyah, download D4; licence unknown: behind the login only).
RECITERS = [
    ("abdulbasit", "عبد الباسط عبد الصمد", "warsh_Abdul_Basit_128kbps", "madani"),
    ("aldosary", "إبراهيم الدوسري", "warsh_ibrahim_aldosary_128kbps", "hafs"),
    ("aljazaery", "ياسين الجزائري", "warsh_yassin_al_jazaery_64kbps", "hafs"),
]

# The open questions (step 1 report §5), for the reciters and experts.
QUESTIONS = [
    {"id": "imala-degrees", "kind": "choice", "multi": False,
     "text": "الإمالة والتقليل: البرنامج يجعل لهما صوتًا واحدًا الآن. هل يلزم أن يفرّق التطبيق بينهما (مثل هاء «طه» و«موسى»)؟",
     "choices": ["نعم، يجب التفريق", "لا، صوت واحد يكفي", "لا أدري"]},
    {"id": "badal-lengths", "kind": "choice", "multi": True,
     "text": "مدّ البدل («ءَامَنَ»): ما المقادير التي يقبلها التطبيق؟",
     "choices": ["حركتان", "أربع حركات", "ست حركات"]},
    {"id": "two-hamzas", "kind": "text",
     "text": "الهمزتان من كلمتين («هَٰٓؤُلَآءِ إِن»): البرنامج لا يعرف إلا تسهيل الثانية. ما الأوجه الأخرى المقبولة، ولكل حالة؟"},
    {"id": "word-19-18", "kind": "choice", "multi": False,
     "text": "مريم ١٨ «لِاَهَبَ»: هل يقرأ ورش «لِيَهَبَ» (بالياء)؟", "choices": ["نعم", "لا", "الوجهان"]},
    {"id": "word-20-11", "kind": "choice", "multi": False,
     "text": "طه ١١ «أَنَا رَبُّكَ»: هل تُحذف ألف «أنا» في الوصل؟", "choices": ["نعم، تُحذف", "لا، تُنطق"]},
    {"id": "word-43-58", "kind": "choice", "multi": False,
     "text": "الزخرف ٥٨ «جَدَلًا بَلْ»: هل فيه إقلاب (التنوين ميمًا قبل الباء)؟", "choices": ["نعم", "لا"]},
    {"id": "basmala", "kind": "choice", "multi": False,
     "text": "هل تبدؤون كل سورة بالبسملة (عدا براءة)؟", "choices": ["نعم دائمًا", "أحيانًا", "لا"]},
    {"id": "display", "kind": "choice", "multi": False,
     "text": "هل تظهر علامات نص ورش (ومنها النقطة تحت الحرف ۪ والصفر المستدير ۟) ظهورًا صحيحًا على هاتفكم؟",
     "choices": ["نعم", "بعضها لا يظهر", "لا"]},
]

# Qalun (docs/specs/2026-12-03-qalun-in-the-app.md): the choices the KFGQPC Qalun text makes, and the other wajh, for
# the Qalun reciter. Drafts.
QUESTIONS_QALOON = [
    {"id": "qaloon-munfasil", "kind": "choice", "multi": True,
     "text": "المدّ المنفصل («بِمَا أُنزِلَ»): مصحف قالون يكتبه مقصورًا. ما المقادير التي يقبلها التطبيق؟",
     "choices": ["حركتان (القصر)", "أربع حركات", "خمس حركات"]},
    {"id": "qaloon-mim", "kind": "choice", "multi": True,
     "text": "ميم الجمع قبل متحرك («عَلَيْهِمْ غَيْرِ»): مصحف قالون يكتبها ساكنة. ما الأوجه التي يقبلها التطبيق؟",
     "choices": ["الإسكان", "الصلة (عَلَيْهِمُو)"]},
    {"id": "qaloon-muttasil", "kind": "choice", "multi": True,
     "text": "المدّ المتصل («السَّمَآءِ»): ما المقادير التي يقبلها التطبيق؟",
     "choices": ["أربع حركات", "خمس حركات", "ست حركات"]},
    {"id": "qaloon-two-hamzas-word", "kind": "text",
     "text": "الهمزتان في كلمة («ءَأَنذَرْتَهُمْ»، «أَئِنَّكُمْ»): البرنامج يقرؤها بتسهيل الثانية مع إدخال ألف بينهما. هل هذا صحيح في كل المواضع؟ وما الأوجه الأخرى؟"},
    {"id": "qaloon-two-hamzas-words", "kind": "text",
     "text": "الهمزتان من كلمتين («جَآءَ أَحَدٌ»، «النِّسَآءِ إِلَّا»، «السُّوٓءِ إِلَّا»): ما يُفعل بالأولى في كل حالة (إسقاط، تسهيل، إبدال)؟"},
    {"id": "qaloon-basmala", "kind": "choice", "multi": False,
     "text": "هل تقرؤون البسملة بين كل سورتين (عدا براءة)؟", "choices": ["نعم دائمًا", "أحيانًا", "لا"]},
    {"id": "qaloon-display", "kind": "choice", "multi": False,
     "text": "هل تظهر علامات نص قالون على هاتفكم ظهورًا صحيحًا؟", "choices": ["نعم", "بعضها لا يظهر", "لا"]},
]

# The madd classes of the reference (phonemizer/reference.py) the reciters see, with the draft lengths of
# tools/build_reference.py's PROFILE (al-Azraq; the reciters decide). A natural madd (two counts) isn't listed.
MADD_SHOWN = {
    2: ("منفصل", "٦ حركات"), 3: ("متصل", "٦ حركات"), 4: ("لازم", "٦ حركات"), 5: ("عارض للسكون", "٢ أو ٤ أو ٦ حركات"),
    6: ("لين", "٤ أو ٦ حركات قبل الهمز، و٢ أو ٤ أو ٦ عند الوقف"), 7: ("متصل عند الوقف", "٦ حركات"),
    8: ("بدل", "٢ أو ٤ أو ٦ حركات"),
}


MISMATCH = []  # words left without a madd line (for the report)


def word_madd(s, a, words):
    """For each word of the ayah: [(position in its sounds, madd class)] for the classes in MADD_SHOWN, from the
    reference entry (sounds of the whole ayah, last word stopped on)."""
    e = ayah_entry(s, a, words, mushaf="warsh")
    row = [int(x) for x in e["aux"]["madd"]]
    starts = e["o"] + [len(e["p"]) + 1]
    out = []
    for i in range(len(e["o"])):
        seg = range(starts[i], starts[i + 1] - 1)
        out.append([(j - starts[i], row[j]) for j in seg if row[j] in MADD_SHOWN])
    return out, e["p"].split("|")


# Passages for the test recitations (job 3): Warsh numbering, 5–10 ayahs each, inside the sample.
PASSAGES = [(1, 1, 7), (2, 1, 5), (2, 6, 10), (20, 1, 8), (23, 1, 6), (53, 1, 10), (76, 1, 5)]
AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def _ar(n):
    return str(n).translate(AR_DIGITS)


def scripts(sections, diff_items):
    """Test recitation scripts (spec §5): for each passage, read correctly; then with some words in Hafs's form and
    one word swapped. Each planned change is at a surah:ayah:word, so a test can be scored. Skipped ayahs, repeats
    and early stops are cut from public recordings instead (step 4)."""
    ayah_of = {a["id"]: a for sec in sections for a in sec["ayahs"]}
    name_of = {sec["surah"]: sec["name"] for sec in sections}
    out = []
    for s, a0, a1 in PASSAGES:
        ayahs = [ayah_of[f"{s}:{a}"] for a in range(a0, a1 + 1)]
        passage = {"id": f"{s}:{a0}-{a1}", "title": f"{name_of[s]} {_ar(a0)}–{_ar(a1)}",
                   "ayahs": [{"id": a["id"], "words": [{"id": w["id"], "text": w["text"]} for w in a["words"]]}
                             for a in ayahs]}
        cands = []
        for d in diff_items:
            ds, da, dw = map(int, d["warsh"].split(":"))
            if ds != s or not a0 <= da <= a1:
                continue
            warsh = next((f for f in d["forms"] if "warsh" in f["from"]), None)
            h = next((f for f in d["forms"] if "hafs" in f["from"]), None)
            if warsh and h and h["code"] != warsh["code"] and not _side_effect(warsh, h):
                cands.append(((da, dw), tuple(warsh["rules"]), {
                    "type": "hafs_form", "at": d["warsh"],
                    "read_as": {"text": h["texts"]["hafs"], "said": h["said"], "code": h["code"]},
                    "instruction": f"اقرأ «{warsh['texts']['warsh']}» كما في مصحف حفص: «{h['texts']['hafs']}»"}))
        hafs = _pick(cands, 5)
        taken = {tuple(map(int, m["at"].split(":")[1:])) for m in hafs}
        swap = next(w for a in ayahs for w in a["words"][1:-1]
                    if not any(ta == int(w["id"].split(":")[1]) and abs(tw - int(w["id"].split(":")[2])) <= 1
                               for ta, tw in taken))
        changes = sorted(hafs + [{"type": "swap_word", "at": swap["id"],
                                  "instruction": f"ضع مكان «{swap['text']}» كلمة أخرى قريبة منها في المعنى أو اللفظ"}],
                         key=lambda m: tuple(map(int, m["at"].split(":"))))
        for kind, mistakes, what in (
                ("correct", [], "اقرأ المقطع كما تقرؤه برواية ورش، بلا أخطاء"),
                ("riwayah", changes, "اقرأ المقطع برواية ورش، إلا هذه الكلمات: اقرأها كما هو مطلوب")):
            out.append({"id": f"{passage['id']}/{kind}", "kind": kind, "passage": passage, "what": what,
                        "mistakes": mistakes})
    return out


def _side_effect(warsh, hafs):
    """True when a Warsh/Hafs difference isn't one to read on purpose: the same word in both texts (the difference
    comes from its neighbour, or from Qalun), or the same letters with only a start or stop effect (al-Fatiha's
    numbering puts «الحمد» at an ayah start in Warsh, not in Hafs)."""
    w, h = warsh["texts"]["warsh"], hafs["texts"]["hafs"]
    if w == h:
        return True
    same_letters = letters(w).replace("ٱ", "ا") == letters(h).replace("ٱ", "ا")
    return same_letters and bool({"wasl-start", "waqf"} & set(warsh["rules"]))


def _pick(cands, n):
    """Up to n candidates, in text order: first one per kind of rule, then the rest; never the same word twice, nor
    two neighbouring words (one change across two words, as naql, counts once)."""
    chosen, seen = [], set()
    for pass_new_rules in (True, False):
        for pos, rules, m in cands:
            if len(chosen) >= n or m["read_as"]["text"] in [c[2]["read_as"]["text"] for c in chosen]:
                continue
            if pass_new_rules and rules in seen:
                continue
            if any(p[0] == pos[0] and abs(p[1] - pos[1]) <= 1 for p, _, _ in chosen):
                continue
            chosen.append((pos, rules, m))
            seen.add(rules)
    return [m for _, _, m in sorted(chosen, key=lambda c: c[0])]


def _surah_words(ayahs, s):
    return [(a, w) for (ss, a), ay in sorted(ayahs.items()) if ss == s for w in ay.words]


def audio_map(hafs, warsh, sample):
    """For each Warsh ayah of the sample, the per-ayah audio files that cover it, in both numberings.

    {"madani": {(s, a): {"files": [...], "covers": [(s, a), ...]}}, "hafs": {...}}. Files numbered like Warsh
    (madani) map one to one. Files numbered like Hafs are lined up by their words: a Warsh ayah may need two files,
    and a file may cover more than the ayah ("covers" lists every Warsh ayah the files hold). A Hafs file whose words
    belong to no Warsh ayah (al-Fatiha's basmala) is never used.
    """
    out = {"madani": {}, "hafs": {}}
    for s, a0, a1 in sample:
        h, w = _surah_words(hafs, s), _surah_words(warsh, s)
        warsh_of = defaultdict(set)  # Hafs ayah -> the Warsh ayahs its words belong to
        for i, j in align(h, w):
            if i is not None and j is not None:
                warsh_of[h[i][0]].add(w[j][0])
        for a in range(a0, a1 + 1):
            out["madani"][(s, a)] = {"files": [f"{s:03d}{a:03d}.mp3"], "covers": [(s, a)]}
            files = sorted(ha for ha, was in warsh_of.items() if a in was)
            covers = sorted({x for ha in files for x in warsh_of[ha]})
            out["hafs"][(s, a)] = {"files": [f"{s:03d}{ha:03d}.mp3" for ha in files],
                                   "covers": [(s, x) for x in covers]}
    return out


def build(texts, rules, version):
    """The app's documents: ayahs, rules, differences, questions; each with the content version."""
    amap = audio_map(texts["hafs"], texts["warsh"], [(s, a0, a1) for s, a0, a1, _ in SAMPLE])
    sections = []
    for s, a0, a1, name in SAMPLE:
        ayahs = []
        for a in range(a0, a1 + 1):
            detail = ayah_detail(texts["warsh"][(s, a)].words, mushaf="warsh")
            madds, ref_words = word_madd(s, a, texts["warsh"][(s, a)].words)
            words = []
            for w, (d, md, rw) in enumerate(zip(detail, madds, ref_words), start=1):
                if rw != d["sounds"]:  # the reference reads this word differently: show no madd rather than a wrong one
                    md = []
                    MISMATCH.append(f"{s}:{a}:{w}")
                words.append({"id": f"{s}:{a}:{w}", "text": d["word"], "code": d["sounds"], "rules": list(d["rules"]),
                              "said": readable(d["sounds"], d["gem"], [j for j, _ in md]),
                              "madd": [{"at": readable(d["sounds"][max(0, j - 1):j + 1]), "kind": MADD_SHOWN[c][0],
                                        "counts": MADD_SHOWN[c][1]} for j, c in md]})
            audio = []
            for rid, rname, folder, numbering in RECITERS:
                m = amap[numbering][(s, a)]
                audio.append({"reciter": rid, "name": rname, "files": [f"audio/{rid}/{f}" for f in m["files"]],
                              "covers": [f"{x}:{y}" for x, y in m["covers"]]})
            ayahs.append({"id": f"{s}:{a}", "surah": s, "ayah": a, "words": words, "audio": audio})
        sections.append({"surah": s, "name": name, "from": a0, "to": a1, "ayahs": ayahs})
    items = []
    for n, forms in enumerate(collect(texts), start=1):
        items.append({
            "id": n, "warsh": forms["warsh"][0], "hafs": forms["hafs"][0] if forms["hafs"] else None,
            "forms": [{"text": " / ".join(sorted({v[1] for _, v in srcs})), "said": readable(sound), "code": sound,
                       "from": [k for k, _ in srcs], "texts": {k: v[1] for k, v in srcs}, "rules": sorted({r for _, v in srcs for r in v[3]})}
                      for sound, srcs in distinct_forms(forms).items()]})
    keep = ("name_ar", "what_ar", "status", "options", "examples")
    return {
        "ayahs": {"version": version, "sections": sections},
        "rules": {"version": version, "rules": {k: {f: r[f] for f in keep if f in r} for k, r in rules.items()}},
        "differences": {"version": version, "riwayat": ["hafs", "warsh", "qaloon"], "items": items},
        "questions": {"version": version, "items": QUESTIONS},
        "scripts": {"version": version, "items": scripts(sections, items)},
    }


def build_qaloon(warsh_docs, version):
    """Qalun's documents. For now the differences table (shared) and Qalun's questions; its words, rules and passages
    come once Qalun's rules are drafted in the phonemizer."""
    return {"differences": {**warsh_docs["differences"], "version": version},
            "questions": {"version": version, "items": QUESTIONS_QALOON}}


def content_version(root):
    """The git commit the content was made from, with "+changes" if the working tree differs from it."""
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "phonemizer", "rules", "tools"], cwd=root,
                           capture_output=True, text=True).stdout.strip()
    return head + ("+changes" if dirty else "")


def main(hafs_path, warsh_path, qaloon_path, rules_path, audio_dir, out_dir):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    texts = {"hafs": load_kfgqpc(hafs_path), "warsh": load_kfgqpc(warsh_path), "qaloon": load_kfgqpc(qaloon_path)}
    with open(rules_path, "rb") as f:
        rules = tomllib.load(f)["rules"]
    version = content_version(root)
    docs = build(texts, rules, version)
    root_dir, out_dir = out_dir, os.path.join(out_dir, "warsh")
    for riwayah, ds in (("warsh", docs), ("qaloon", build_qaloon(docs, version))):
        os.makedirs(os.path.join(root_dir, riwayah), exist_ok=True)
        for name, doc in ds.items():
            with open(os.path.join(root_dir, riwayah, f"{name}.json"), "w", encoding="utf-8") as f:
                json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    copied = 0
    for sec in docs["ayahs"]["sections"]:
        for ayah in sec["ayahs"]:
            for a in ayah["audio"]:
                folder = next(r[2] for r in RECITERS if r[0] == a["reciter"])
                for path in a["files"]:
                    dest = os.path.join(out_dir, path)
                    if not os.path.exists(dest):
                        os.makedirs(os.path.dirname(dest), exist_ok=True)
                        shutil.copyfile(os.path.join(audio_dir, folder, os.path.basename(path)), dest)
                        copied += 1
    print(f"content {version} -> {root_dir}/warsh, {root_dir}/qaloon ({copied} audio files copied)")


if __name__ == "__main__":
    main(*sys.argv[1:7])
