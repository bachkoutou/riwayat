"""A fine-tuned checkpoint to the app's format: streaming ONNX (chunk 16, left 128), every weight matrix int8 as
Tilawa's own (`onnx-int8-full`), and a manifest copied from Tilawa's with its id, file, size, hash and training sources
changed. Runs on the Mac.

Usage: .venv-train/bin/python -I train/export_model.py TILAWA_SRC CHECKPOINT_PT ORIGINAL_MANIFEST OUT_DIR MODEL_ID
(TILAWA_SRC: for Tilawa's exporter, as train/rebuild_float.py; writes OUT_DIR/model.onnx and OUT_DIR/manifest.json)
"""
import hashlib
import json
import os
import sys
import tempfile

import torch

WARSH_SOURCES = [
    {"id": "riwayat/anoun-warsh (YouTube, Abdelali Anoun)", "license": "unstated (the project owner's decision, docs/sources.md)"},
    {"id": "everyayah/warsh (Abdul Basit, Ibrahim Al-Dosary)", "license": "versebyversequran.com/site/license"},
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    src, ckpt, original, out, model_id = sys.argv[1:6]
    sys.path[:0] = [f"{src}/tools", f"{src}/modal", os.path.dirname(os.path.abspath(__file__))]
    from rebuild_float import build_model
    from v2_student_export import export_v2_onnx
    from onnxruntime.quantization import QuantType, quantize_dynamic

    model = build_model(src)
    model.load_state_dict(torch.load(ckpt, map_location="cpu")["model"])
    os.makedirs(out, exist_ok=True)
    dst = os.path.join(out, "model.onnx")
    with tempfile.TemporaryDirectory() as tmp:
        fp32 = os.path.join(tmp, "fp32.onnx")
        export_v2_onnx(model.eval(), fp32, chunk=16, left=128)
        quantize_dynamic(fp32, dst, op_types_to_quantize=["MatMul"], weight_type=QuantType.QInt8)
        fp32_sha = sha256(fp32)
    m = json.load(open(original, encoding="utf-8"))
    m.update(id=model_id, file="model.onnx", bytes=os.path.getsize(dst), sha256=sha256(dst), quantizedFrom=fp32_sha,
             trainStep=None, finetunedFrom=m["id"], trainingSources=[*m["trainingSources"], *WARSH_SOURCES])
    with open(os.path.join(out, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=1)
    print(f"{dst}: {m['bytes'] / 1e6:.1f} MB, sha256 {m['sha256'][:16]}…")


if __name__ == "__main__":
    main()
