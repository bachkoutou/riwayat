"""Rebuild Tilawa v2 (full)'s trainable float weights from its published int8 phone model.

Tilawa publishes only the int8 ONNX file (weights CC BY 4.0); training needs float weights. The int8 file keeps most
weight names, but its ~300 quantized matrices are unnamed (`onnx::MatMul_…`). Their node names (`/in_proj_94/...`)
follow the order the exporter met them, so: build the same model in PyTorch (Tilawa's own code), export it with
Tilawa's own exporter, and read which parameter each node uses there. Then each int8 matrix is dequantized
((q − zero point) × scale) into that parameter.

Usage: .venv-train/bin/python -I train/rebuild_float.py TILAWA_SRC INT8_ONNX OUT_PT
(TILAWA_SRC: a checkout of github.com/yazinsai/tilawa's tools/ and modal/; see train/README.md.)
"""
import hashlib
import sys
import tempfile

import numpy as np
import onnx
import torch
from onnx import numpy_helper


def build_model(src):
    sys.path[:0] = [f"{src}/tools", f"{src}/modal"]
    from v2_student_model import StudentConfig, TilawaV2Student

    cfg = StudentConfig(profile="full", vocab="ref_v3", use_inter1=True, use_aux_20ms=True, enable_articulatory_heads=False)
    return TilawaV2Student(cfg).eval()


def export(model, path):
    from v2_student_export import export_v2_onnx

    return export_v2_onnx(model, path, chunk=16, left=128)


def fingerprint(a):
    a = np.ascontiguousarray(a, dtype=np.float32)
    return a.shape, hashlib.sha1(a.tobytes()).hexdigest()


def int8_weights(model_proto):
    """Every initializer of the int8 graph as float: quantized ones dequantized, under their base name."""
    inits = {t.name: numpy_helper.to_array(t) for t in model_proto.graph.initializer}
    out = {}
    for name, a in inits.items():
        if name.endswith("_quantized"):
            base = name[: -len("_quantized")]
            scale, zp = inits[base + "_scale"], inits[base + "_zero_point"]
            out[base] = ((a.astype(np.int32) - zp.astype(np.int32)) * scale).astype(np.float32)
        elif not any(name == base + sfx and base + "_quantized" in inits for sfx in ("_scale", "_zero_point")
                     for base in [name.rsplit("_", 2 if sfx == "_zero_point" else 1)[0]]):
            out[name] = a  # a weight of its own, even when its name ends in _scale (bypass_scale)
    return out


def node_inputs(model_proto, inits):
    """(node name without the quantizer's suffix, input slot) → initializer base name, for inputs that are weights."""
    out = {}
    for n in model_proto.graph.node:
        name = n.name.removesuffix("_quant")
        for i, x in enumerate(n.input):
            base = x.removesuffix("_quantized")
            if base in inits:
                out[(name, i)] = base
    return out


def chunk_scale(edges, n):
    """icefall's ChunkCausalDepthwiseConv1d._get_chunk_scale for a chunk of n frames (n ≤ kernel)."""
    return 1.0 + edges[0][:, :n] + edges[1][:, -n:]


def derived(params, our_value, their_value):
    """Constants the exporter computed from a parameter. Returns (parameter, value that gives their constant)."""
    for k, p in params.items():
        if k.endswith("downsample.bias") or k.endswith("downsample_output.bias"):
            w = np.exp(p - p.max())
            if w.shape == our_value.reshape(-1).shape and np.allclose(w / w.sum(), our_value.reshape(-1), atol=1e-6):
                return k, np.log(their_value.reshape(-1)).astype(np.float32)  # softmax(log w) = w
        if k.endswith("chunkwise_conv_scale") and our_value.ndim == 2 and p.shape[1] == our_value.shape[0]:
            n = our_value.shape[1]
            if np.allclose(chunk_scale(p, n), our_value, atol=1e-6):
                # Only the sum of the two edges at this chunk size survives: split it evenly. Exact at the chunk
                # size the app runs (16 frames); the rest of the edges start at icefall's initial zero.
                e = np.zeros_like(p)
                e[0][:, :n] += (their_value - 1.0) / 2
                e[1][:, -n:] += (their_value - 1.0) / 2
                return k, e
    return None, None


def match(model, ours_proto, theirs_proto):
    """Each model parameter → its float value from the int8 graph; and what could not be placed."""
    params = {k: v.detach().numpy() for k, v in model.state_dict().items()}
    by_print = {}
    for k, v in params.items():
        for t, a in (("", v), ("T", v.T if v.ndim == 2 else None)):
            if a is not None:
                by_print.setdefault(fingerprint(a), []).append((k, t))
    ours = {t.name: numpy_helper.to_array(t) for t in ours_proto.graph.initializer}
    theirs = int8_weights(theirs_proto)
    our_slots, their_slots = node_inputs(ours_proto, ours), node_inputs(theirs_proto, theirs)
    found, missing = {}, []
    # Named weights: the same name in both graphs.
    for name, a in theirs.items():
        if name in params:
            found[name] = a
    # Unnamed ones: the same node and slot in both graphs, and our value says which parameter it is.
    for slot, their_name in their_slots.items():
        if their_name in params:
            continue
        our_name = our_slots.get(slot)
        if our_name is None:
            missing.append((slot, their_name, "no such node in our export"))
            continue
        hits = by_print.get(fingerprint(ours[our_name]), [])
        if not hits:
            k, value = derived(params, ours[our_name], theirs[their_name])
            if k:
                found[k] = value
                continue
        if len(hits) != 1:
            missing.append((slot, their_name, f"{len(hits)} parameters match"))
            continue
        k, t = hits[0]
        found[k] = theirs[their_name].T if t else theirs[their_name]
    return params, found, missing


def main():
    src, int8_path, out = sys.argv[1:4]
    torch.manual_seed(0)
    model = build_model(src)
    # Its layers are made as copies of one another: give every weight its own values, so each is told apart.
    with torch.no_grad():
        for p in model.parameters():
            p.copy_(torch.randn_like(p) * 0.05)
    with tempfile.TemporaryDirectory() as tmp:
        export(model, f"{tmp}/ours.onnx")
        ours = onnx.load(f"{tmp}/ours.onnx")
    theirs = onnx.load(int8_path)
    params, found, missing = match(model, ours, theirs)
    print(f"parameters: {len(params)}, placed: {len(found)}, unplaced slots: {len(missing)}")
    for m in missing[:20]:
        print("  unplaced:", m)
    left = sorted(set(params) - set(found))
    print(f"parameters left at their initial value: {len(left)}")
    for k in left[:40]:
        print("  ", k, tuple(params[k].shape))
    state = model.state_dict()
    for k in left:  # not in the graph: icefall's initial values (unused in the forward pass)
        assert k.endswith(".bypass_scale"), k
        state[k] = torch.full_like(state[k], 0.5)
    for k, a in found.items():
        assert tuple(state[k].shape) == a.shape, (k, state[k].shape, a.shape)
        state[k] = torch.from_numpy(np.ascontiguousarray(a))
    model.load_state_dict(state)
    torch.save({"model": model.state_dict(), "placed": sorted(found), "left": left}, out)
    print("saved", out)


if __name__ == "__main__":
    main()
