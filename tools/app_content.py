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
from phonemizer.text import load_kfgqpc  # noqa: E402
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
            words = [{"id": f"{s}:{a}:{w}", "text": d["word"], "said": readable(d["sounds"]), "code": d["sounds"],
                      "rules": list(d["rules"])} for w, d in enumerate(detail, start=1)]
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
                       "from": [k for k, _ in srcs], "rules": sorted({r for _, v in srcs for r in v[3]})}
                      for sound, srcs in distinct_forms(forms).items()]})
    keep = ("name_ar", "what_ar", "status", "options", "examples")
    return {
        "ayahs": {"version": version, "sections": sections},
        "rules": {"version": version, "rules": {k: {f: r[f] for f in keep if f in r} for k, r in rules.items()}},
        "differences": {"version": version, "riwayat": ["hafs", "warsh", "qaloon"], "items": items},
        "questions": {"version": version, "items": QUESTIONS},
    }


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
    docs = build(texts, rules, content_version(root))
    os.makedirs(out_dir, exist_ok=True)
    for name, doc in docs.items():
        with open(os.path.join(out_dir, f"{name}.json"), "w", encoding="utf-8") as f:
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
    print(f"content {docs['ayahs']['version']} -> {out_dir} ({copied} audio files copied)")


if __name__ == "__main__":
    main(*sys.argv[1:7])
