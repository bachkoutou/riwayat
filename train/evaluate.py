"""How well each model reads a voice it never trained on: the share of sounds read wrong (PER, greedy CTC, streamed
by chunks of 16 as the app does) on the test reciters' whole ayahs (not those where he goes back), the same clips for
every model. Runs on the Mac.

Usage: .venv-train/bin/python -I train/evaluate.py TILAWA_SRC ORIGINAL_MANIFEST DATASET_DIR N MODEL.onnx...
(ORIGINAL_MANIFEST: the original model's manifest.json, for the streaming states; N clips, spread over the Quran)
"""
import json
import os
import sys


def sample(rows, n, max_seconds=40, riwayah="warsh"):
    """N whole test ayahs of one reading (Warsh, or with EVAL_RIWAYAH=hafs the held-out Hafs voice), spread out."""
    pool = sorted((r for r in rows if r["split"] == "test" and not r["repeat"] and r["seconds"] <= max_seconds
                   and r.get("riwayah", "warsh") == riwayah), key=lambda r: r["id"])
    step = max(1, len(pool) // n)
    return pool[::step][:n]


def main():
    src, manifest, data, n, *models = sys.argv[1:]
    sys.path[:0] = [f"{src}/tools", f"{src}/modal"]
    import soundfile as sf
    from v2_student_export import stream_v2_onnx
    from v2_student_train import compute_kaldi_fbank
    from v2_teacher_model import CHAR_TO_ID, ctc_greedy_decode, edit_distance

    m = json.load(open(manifest, encoding="utf-8"))
    rows = [json.loads(line) for line in open(os.path.join(data, "manifest.jsonl"), encoding="utf-8")]
    clips = sample(rows, int(n), riwayah=os.environ.get("EVAL_RIWAYAH", "warsh"))
    errs, refs = [0] * len(models), 0
    for k, r in enumerate(clips):
        wave, rate = sf.read(os.path.join(data, r["audio"]), dtype="float32")
        feats = compute_kaldi_fbank(wave)
        ref = [CHAR_TO_ID[c] for c in r["target"]]
        refs += len(ref)
        for j, path in enumerate(models):
            lp = stream_v2_onnx(path, feats, m["states"], list(m["heads"]))["log_probs"]
            errs[j] += edit_distance(ctc_greedy_decode(lp.argmax(-1)), ref)
        if (k + 1) % 50 == 0:
            print(f"{k + 1}/{len(clips)}: " + ", ".join(f"{e / refs:.4f}" for e in errs), flush=True)
    for path, e in zip(models, errs):
        print(f"{path}: PER {e / max(1, refs):.4f} on {len(clips)} clips ({refs} sounds)")


if __name__ == "__main__":
    main()
