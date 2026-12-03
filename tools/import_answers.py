"""Turn an export of the correction app into a report: per rule and per word, what each person said.

Usage: python3 -I tools/import_answers.py EXPORT_JSON CONTENT_DIR OUT_MD [warsh|qaloon]
CONTENT_DIR is the riwayah's folder (app/public/content/warsh or .../qaloon).

The export comes from the app's admin page («تنزيل كل الإجابات»); keep it and the report in data/app/ (git-ignored):
they hold the reciters' answers. The report names people by the name they chose (never their email), or "مشارك N".
It changes nothing by itself: the user marks a rule confirmed in rules/warsh.toml (with the reciter and the date),
and turns answers into tests.
"""
import json
import os
import sys
from collections import Counter, defaultdict

VERDICT = {"ok": "صحيح", "wrong": "خطأ", "also": "وجه آخر"}
RIWAYAT = {"hafs": "حفص", "warsh": "ورش", "qaloon": "قالون"}


OTHER = ("qaloon/",)  # item prefixes of riwayat other than Warsh (docs/specs/2026-12-03-qalun-in-the-app.md)


def own(item, riwayah):
    """The item's id within this riwayah's content, or None if it belongs to another riwayah."""
    if riwayah == "warsh":
        return None if item.startswith(OTHER) else item
    prefix = f"{riwayah}/"
    return item[len(prefix):] if item.startswith(prefix) else None


def latest(answers, job, riwayah=None):
    """{(person, item): answer}, the last answer of each person to each item (of this riwayah, if given)."""
    out = {}
    for a in sorted(answers, key=lambda a: a["id"]):
        if a["job"] != job:
            continue
        item = a["item"] if riwayah is None else own(a["item"], riwayah)
        if item is not None:
            out[(a["person_id"], item)] = a
    return out


def report(export, content, riwayah="warsh"):
    names = {p["id"]: p["name"] or f"مشارك {p['id']}" for p in export["people"]}
    version = content["ayahs"]["version"]
    rules = content["rules"]["rules"]

    def said(a, text):
        old = f" (أُجيب على نسخة {a['content_version']})" if a["content_version"] != version else ""
        return f"{VERDICT.get(a['value'], a['value'])}: {names.get(a['person_id'], '?')}" + (f": {text}" if text else "") + old

    name = {"warsh": "ورش", "qaloon": "قالون"}[riwayah]
    lines = [f"# إجابات المراجعين، رواية {name} (المحتوى الحالي: {version})", ""]
    checks = latest(export["answers"], "check", riwayah)
    by_word = defaultdict(list)
    for (_, item), a in checks.items():
        by_word[item].append(a)
    words = {w["id"]: w for s in content["ayahs"]["sections"] for ay in s["ayahs"] for w in ay["words"]}
    by_rule = defaultdict(list)
    for wid in sorted(by_word, key=lambda x: tuple(map(int, x.split(":")))):
        for r in words.get(wid, {}).get("rules") or ["(بلا قاعدة)"]:
            by_rule[r].append(wid)
    for r in sorted(by_rule, key=lambda r: (r not in rules, r)):
        info = rules.get(r, {})
        c = Counter(a["value"] for wid in by_rule[r] for a in by_word[wid])
        lines += [f"## {info.get('name_ar', r)} ({r})", "",
                  f"الحالة: {info.get('status', '-')} · صحيح {c['ok']} · خطأ {c['wrong']} · وجه آخر {c['also']}", ""]
        for wid in by_rule[r]:
            w = words.get(wid, {})
            notes = [said(a, a["note"]) for a in by_word[wid] if a["value"] != "ok"]
            if notes:
                lines.append(f"- {wid} «{w.get('text', '')}» ← {w.get('said', '')}")
                lines += [f"  - {n}" + (" [تسجيل صوتي]" if a.get("voice_id") else "")
                          for n, a in zip(notes, [a for a in by_word[wid] if a["value"] != "ok"])]
        lines.append("")

    lines += ["# نسبة الأوجه إلى الروايات", ""]
    diffs = {str(d["id"]): d for d in content["differences"]["items"]}
    for (pid, item), a in sorted(latest(export["answers"], "riwayat").items(), key=lambda x: (int(x[0][1]), x[0][0])):
        d = diffs.get(item, {"warsh": "?", "forms": []})
        lines.append(f"- {item} ({d['warsh']}), {names.get(pid, '?')}:")
        for f in a["value"].get("forms", []):
            text = next((x.get("text", "") for x in d["forms"] if x["code"] == f["code"]), f["code"])
            chosen = "، ".join(RIWAYAT.get(r, r) for r in f["riwayat"]) or "-"
            lines.append(f"  - «{text}»: {chosen}" + (f"؛ {f['other']}" if f.get("other") else ""))
        if a["note"]:
            lines.append(f"  - ملاحظة: {a['note']}")
    lines.append("")

    lines += ["# الأسئلة", ""]
    qtext = {q["id"]: q["text"] for q in content["questions"]["items"]}
    for (pid, item), a in sorted(latest(export["answers"], "question").items(), key=lambda x: x[0][1]):
        if item not in qtext:
            continue  # the other riwayah's questions
        v = "، ".join(a["value"]) if isinstance(a["value"], list) else a["value"]
        lines.append(f"- {qtext.get(item, item)} — {names.get(pid, '?')}: {v}" + (f" ({a['note']})" if a["note"] else ""))
    lines.append("")

    lines += ["# تسجيلات الاختبار", ""]
    recs = Counter(i for r in export["recordings"] if r["kind"] == "test" and (i := own(r["item"], riwayah)) is not None)
    lines += [f"- {item}: {n}" for item, n in sorted(recs.items())]
    asked = latest(export["answers"], "record", riwayah)
    differed = [a for a in asked.values() if isinstance(a["value"], dict) and a["value"].get("as_asked") is False]
    lines += [f"- اختلف عن المطلوب: {a['item']}, {names.get(a['person_id'], '?')}: {a['note']}" for a in differed]
    return "\n".join(lines) + "\n"


def main(export_path, content_dir, out_path, riwayah="warsh"):
    with open(export_path, encoding="utf-8") as f:
        export = json.load(f)
    content = {}
    for name in ("ayahs", "rules", "differences", "questions"):
        path = os.path.join(content_dir, f"{name}.json")
        empty = {"ayahs": {"version": "-", "sections": []}, "rules": {"rules": {}}}.get(name)
        if not os.path.exists(path) and empty is not None:  # Qalun, before its words exist
            content[name] = empty
            continue
        with open(path, encoding="utf-8") as f:
            content[name] = json.load(f)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(report(export, content, riwayah))
    print("wrote", out_path)


if __name__ == "__main__":
    main(*sys.argv[1:5])
