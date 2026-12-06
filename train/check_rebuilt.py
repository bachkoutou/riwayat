"""Does the rebuilt float model hear like Tilawa's int8 phone model? Exports it to ONNX with Tilawa's exporter, streams
the same clips through both (chunk 16, as the app does), and compares: frames whose best sound agrees, and the sound
sequences each reads (greedy CTC), as the share of sounds that differ (PER) between the two.

Usage: .venv-train/bin/python -I train/check_rebuilt.py TILAWA_SRC REBUILT_PT INT8_ONNX CLIP.wav...
"""
import sys
import tempfile

import numpy as np
import soundfile as sf
import torch


def main():
    src, pt, int8_path, *clips = sys.argv[1:]
    sys.path[:0] = [f"{src}/tools", f"{src}/modal"]
    from rebuild_float import build_model  # noqa: E402
    from v2_student_export import export_v2_onnx, stream_v2_onnx
    from v2_student_train import compute_kaldi_fbank
    from v2_teacher_model import ctc_greedy_decode, edit_distance

    model = build_model(src)
    model.load_state_dict(torch.load(pt)["model"])
    agree = total = errs = refs = 0
    with tempfile.TemporaryDirectory() as tmp:
        exp = export_v2_onnx(model.eval(), f"{tmp}/rebuilt.onnx", chunk=16, left=128)
        for clip in clips:
            wave, rate = sf.read(clip, dtype="float32")
            assert rate == 16000, clip
            feats = compute_kaldi_fbank(wave)
            a = stream_v2_onnx(int8_path, feats, exp["states"], exp["head_names"])["log_probs"]
            b = stream_v2_onnx(f"{tmp}/rebuilt.onnx", feats, exp["states"], exp["head_names"])["log_probs"]
            n = min(len(a), len(b))
            same = int((a[:n].argmax(-1) == b[:n].argmax(-1)).sum())
            ha, hb = ctc_greedy_decode(a[:n].argmax(-1)), ctc_greedy_decode(b[:n].argmax(-1))
            e = edit_distance(hb, ha)
            print(f"{clip.split('/')[-1]}: frames agreeing {same}/{n}, sounds {len(ha)} vs {len(hb)}, differ {e}")
            agree, total, errs, refs = agree + same, total + n, errs + e, refs + len(ha)
    print(f"all: frames agreeing {agree / total:.4f}; sounds differing {errs / max(1, refs):.4f}")


if __name__ == "__main__":
    sys.path.insert(0, __file__.rsplit("/", 1)[0])
    main()
