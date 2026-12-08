"""Write a Warsh (or Qalun) reference in the shape of Tilawa's ref-v3 (a draft: every rule awaits the reciters).

Usage: python3 -I tools/build_reference.py TEXT_JSON INVENTORY_JSON TILAWA_REF_JSON OUT_JSON [--all] [--tilawa]
           [--mushaf=qaloon]

  --all      the whole text (default: the step 1 sample)
  --engine-basmala  for today's engine only: it takes the basmala from 1:1, so al-Fatiha gets the basmala (from
             27:30) as 1:1 and its ayahs move by one, as in Hafs. Not for training (Madani count: no basmala ayah).
  --tilawa   use Tilawa's inventory, each new sound replaced by its nearest old one, so today's model can be run
             with it (task 1.11); without it, the inventory riwayat-warsh-v0 (for training)
  --taqlil   with --tilawa: Tilawa's sounds and taqlil (E), for the taqlil model (riwayat-taqlil-v1)

  --mushaf   warsh (default) or qaloon: the riwayah's rules and text

The KFGQPC text has no licence we could find; the user decided (2026-12-03) it may be published with credit to KFGQPC
(docs/sources.md).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from phonemizer.reference import MADD_CLASSES, ayah_entry  # noqa: E402
from phonemizer.text import load_kfgqpc  # noqa: E402
from review_sheet import SAMPLE  # noqa: E402

PROFILES = {
    "warsh": {"rewaya": "warsh", "tariq": "al-Azraq, from al-Shatibiyya", "status": "draft",
              "madd_monfasel_len": 6, "madd_mottasel_len": 6, "madd_mottasel_waqf": 6, "madd_aared_len": [2, 4, 6],
              "madd_badal_len": [2, 4, 6]},
    # Drafts for the Qalun reciter: munfasil short as the Madinah mushaf (4 is the other wajh), muttasil 4.
    "qaloon": {"rewaya": "qaloon", "tariq": "Abu Nashit, from al-Shatibiyya", "status": "draft",
               "madd_monfasel_len": 2, "madd_mottasel_len": 4, "madd_mottasel_waqf": 4, "madd_aared_len": [2, 4, 6],
               "madd_badal_len": 2},
}
PROFILE = PROFILES["warsh"]
TEXT_NAME = {"warsh": "Warsh", "qaloon": "Qaloon"}


def to_tilawa(entry: dict, mapping: dict) -> dict:
    """The entry with each new sound replaced by its nearest old one (one character for one: aux rows still fit)."""
    table = str.maketrans(mapping)
    out = dict(entry)
    out["p"] = entry["p"].translate(table)
    out["waqf"] = [[f.translate(table) for f in forms] for forms in entry["waqf"]]
    out["iso"] = [[f.translate(table) for f in forms] for forms in entry["iso"]]
    out["we"] = entry["we"].translate(table)
    return out


TAQLIL = "E"  # the one new sound the taqlil model learns (docs/plans/2026-12-08-taqlil.md)


def taqlil_inventory(tilawa_inv: dict, ours: dict) -> dict:
    """Tilawa's 38 sounds, ids unchanged, then taqlil (E, id 38): the taqlil model's inventory."""
    new = next(v for v in ours["vocab"] if v["char"] == TAQLIL)
    vocab = [dict(v) for v in tilawa_inv["vocab"]] + [{**new, "id": len(tilawa_inv["vocab"])}]
    return {"id": "riwayat-taqlil-v1", "size": len(vocab),
            "extends": {"id": tilawa_inv["id"], "size": tilawa_inv["size"],
                        "credit": "Tilawa (@tilawa/core, MIT); its reference is built with quran-transcript (MIT)"},
            "vocab": vocab, "compact_tokens": tilawa_inv["compact_tokens"] + TAQLIL}


def build(warsh_path, inventory_path, tilawa_ref_path, *, sample=True, tilawa_inventory=False,
          engine_basmala=False, mushaf="warsh", taqlil=False) -> dict:
    with open(inventory_path, encoding="utf-8") as f:
        ours = json.load(f)
    with open(tilawa_ref_path, encoding="utf-8") as f:
        tilawa = json.load(f)
    ayahs = load_kfgqpc(warsh_path)
    keys = sorted(ayahs) if not sample else [(s, a) for s, a0, a1, _ in SAMPLE for a in range(a0, a1 + 1)]
    entries = [ayah_entry(s, a, ayahs[(s, a)].words, mushaf=mushaf) for s, a in keys]
    if engine_basmala:
        for e in entries:
            if e["s"] == 1:
                e["a"] += 1
        basmala = ayah_entry(1, 1, ayahs[(27, 30)].words[-4:], mushaf=mushaf)
        entries.insert(next(i for i, e in enumerate(entries) if e["s"] == 1), basmala)
    if tilawa_inventory:
        old = ours["extends"]["size"]
        mapping = {v["char"]: v["nearest"] for v in ours["vocab"][old:] if not (taqlil and v["char"] == TAQLIL)}
        entries = [to_tilawa(e, mapping) for e in entries]
    inventory = (taqlil_inventory(tilawa["inventory"], ours) if taqlil else tilawa["inventory"]) if tilawa_inventory else ours
    schema = json.loads(json.dumps(tilawa["aux_schema"]))
    schema["madd"] = dict(MADD_CLASSES)
    return {
        "version": tilawa["version"],
        "license": "none found; published with credit to KFGQPC (the user's decision, 2026-12-03)",
        "source": f"KFGQPC {TEXT_NAME[mushaf]} text (quran-data-kfgqpc @281dbbe) through the riwayat phonemizer: draft",
        "profile": PROFILES[mushaf],
        "inventory": inventory,
        "aux_schema": schema,
        "ayahs": entries,
    }


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    mushaf = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--mushaf=")), "warsh")
    ref = build(*args[:3], sample="--all" not in sys.argv, tilawa_inventory="--tilawa" in sys.argv,
                taqlil="--taqlil" in sys.argv,
                engine_basmala="--engine-basmala" in sys.argv, mushaf=mushaf)
    with open(args[3], "w", encoding="utf-8") as f:
        json.dump(ref, f, ensure_ascii=False, separators=(",", ":"))
    print(len(ref["ayahs"]), "ayahs ->", args[3])


if __name__ == "__main__":
    main()
