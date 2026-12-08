"""Fine-tune Tilawa v2 (full) on Warsh: CTC on the clips' target sounds (train/build_dataset.py), from the float weights
rebuilt from Tilawa's phone model (train/rebuild_float.py). Runs on Kaggle's GPU, or tiny on the Mac (--max-steps).

- Streaming as the app runs it: chunks of 16 frames, 128 frames of left context.
- Loss: the main CTC head, plus 0.3 × the early CTC head (Tilawa's own weights), plus a pull toward the original
  model's helper heads (timing, gem, boundary, confidence: the engine uses them, and we have no targets for them), so
  they do not drift while the sounds are learnt.
- Several GPUs: started by torchrun (train/kaggle/run.py does, on Kaggle's two T4s), one process each; their gradients
  are averaged every step, process 0 alone checks dev, logs and saves. Tried on the Mac with two CPU processes.
- Saves `last.pt` every --save-minutes and at each epoch's end, and `best.pt` (lowest dev PER); resumes from `last.pt`
  (a Kaggle session stops after 12 h).
- Each dev check prints the PER (share of sounds read wrong, greedy CTC) on the dev clips; the first is the start
  model's.

Usage: python train/finetune.py --data DATASET_DIR --init REBUILT_PT --out OUT_DIR [--epochs 5] [--max-steps N]
"""
import argparse
import json
import math
import os
import random
import sys
import time

import numpy as np
import soundfile as sf
import torch
import torch.nn.functional as F

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "vendor", "tilawa")]
from v2_student_model import VOCAB_SPECS, StudentConfig, TilawaV2Student  # noqa: E402
from v2_teacher_model import BLANK_ID, CHAR_TO_ID, ctc_greedy_decode, edit_distance  # noqa: E402

FBANK_PAD = -23.0259
AUX = ("timing_log_probs", "gem", "boundary", "conf")


# The taqlil model (--taqlil; docs/plans/2026-12-08-taqlil.md): Tilawa's 38 sounds, ids unchanged, then Warsh's taqlil
# (E, id 38), the inventory riwayat-taqlil-v1 (tools/build_reference.py).
TAQLIL_ID = 38
VOCAB_SPECS["riwayat_taqlil_v1"] = {**VOCAB_SPECS["ref_v3"], "name": "riwayat_taqlil_v1", "inventory": "riwayat-taqlil-v1",
                                    "size": 39, "tokens": VOCAB_SPECS["ref_v3"]["tokens"] + "E",
                                    "symbols": [*VOCAB_SPECS["ref_v3"]["symbols"], "ee"]}
HEADS = ("ctc_output.1", "inter1_head", "timing_head")  # the layers with one row per sound
TAQLIL_START = -3.0  # E starts as A's row less this: the untrained model reads as the start one, and never says E


def char_ids(taqlil):
    return {**CHAR_TO_ID, "E": TAQLIL_ID} if taqlil else dict(CHAR_TO_ID)


def build_model(taqlil=False):
    cfg = StudentConfig(profile="full", vocab="riwayat_taqlil_v1" if taqlil else "ref_v3", use_inter1=True,
                        use_aux_20ms=True, enable_articulatory_heads=False)
    return TilawaV2Student(cfg)


def grow(state):
    """Start weights for the taqlil model: each head gets a row for E, a copy of A's (the nearest sound), its bias lowered
    by TAQLIL_START. A copy of `state`; weights already grown come back as they are."""
    out = dict(state)
    a = CHAR_TO_ID["A"]
    for k in HEADS:
        w, b = state[k + ".weight"], state[k + ".bias"]
        if w.shape[0] == TAQLIL_ID:
            out[k + ".weight"] = torch.cat([w, w[a:a + 1]])
            out[k + ".bias"] = torch.cat([b, b[a:a + 1] + TAQLIL_START])
    return out


def fbank(wave):
    import torchaudio

    w = torch.from_numpy(np.ascontiguousarray(wave, dtype=np.float32)).unsqueeze(0)
    return torchaudio.compliance.kaldi.fbank(w, num_mel_bins=80, sample_frequency=16000, dither=0.0, energy_floor=1e-10, high_freq=-400)


def spec_augment(f, rng):
    """Light masking (Tilawa's own, smaller): 2 frequency bands of up to 15 bins, time masks of up to 5% in all."""
    f = f.clone()
    T, D = f.shape
    for _ in range(2):
        w = rng.randint(0, 15)
        s = rng.randint(0, D - w)
        f[:, s:s + w] = f.mean()
    for _ in range(4):
        w = rng.randint(0, max(1, int(T * 0.0125)))
        s = rng.randint(0, max(0, T - w))
        f[s:s + w, :] = f.mean()
    return f


class Clips:
    def __init__(self, root, rows, ids=None):
        self.root, self.rows, self.ids = root, rows, ids or CHAR_TO_ID

    def item(self, i, rng=None):
        r = self.rows[i]
        wave, rate = sf.read(os.path.join(self.root, r["audio"]), dtype="float32")
        assert rate == 16000, r["audio"]
        f = fbank(wave)
        if rng is not None:
            f = spec_augment(f, rng)
        return f, [self.ids[c] for c in r["target"]]


def batches(rows, max_seconds, rng):
    """Clips of like length together, up to max_seconds of audio a batch; batches in random order."""
    order = sorted(range(len(rows)), key=lambda i: rows[i]["seconds"] + rng.random())
    out, cur, total = [], [], 0.0
    for i in order:
        s = rows[i]["seconds"]
        if cur and (total + s > max_seconds or len(cur) * max(s, rows[cur[-1]]["seconds"]) > max_seconds):
            out.append(cur)
            cur, total = [], 0.0
        cur.append(i)
        total += s
    if cur:
        out.append(cur)
    rng.shuffle(out)
    return out


class Batches(torch.utils.data.Dataset):
    """The epoch's planned batches, read and turned into features by background workers."""

    def __init__(self, data, plan, seed):
        self.data, self.plan, self.seed = data, plan, seed

    def __len__(self):
        return len(self.plan)

    def __getitem__(self, k):
        rng = random.Random(self.seed + k)
        return collate([self.data.item(i, rng) for i in self.plan[k]])


def collate(items):
    feats = [f for f, _ in items]
    lens = torch.tensor([len(f) for f in feats])
    x = torch.full((len(feats), int(lens.max()), 80), FBANK_PAD)
    for k, f in enumerate(feats):
        x[k, : len(f)] = f
    targets = [t for _, t in items]
    return x, lens, torch.tensor([i for t in targets for i in t]), torch.tensor([len(t) for t in targets]), targets


def ctc(log_probs, lens, flat, tlens):
    return F.ctc_loss(log_probs.float().transpose(0, 1), flat, lens, tlens, blank=BLANK_ID, reduction="sum", zero_infinity=True) / lens.sum().clamp_min(1)


def aux_pull(out, ref, lens20):
    """How far the helper heads moved from the original model's, on the valid 20 ms frames."""
    T = out["timing_log_probs"].shape[1]
    mask = (torch.arange(T, device=lens20.device)[None] < lens20[:, None]).float()
    n = mask.sum().clamp_min(1)
    mine, V = out["timing_log_probs"], ref["timing_log_probs"].shape[-1]
    if mine.shape[-1] > V:  # the taqlil model against the 38-sound teacher: its 38 sounds, renormalised
        mine = mine[..., :V] - torch.logsumexp(mine[..., :V], -1, keepdim=True)
    kl = (ref["timing_log_probs"].exp() * (ref["timing_log_probs"] - mine)).sum(-1)
    loss = (kl * mask).sum() / n
    for k in ("gem", "boundary", "conf"):
        d = (out[k] - ref[k]) ** 2
        d = d.mean(-1) if d.dim() == 3 else d
        loss = loss + (d * mask).sum() / n
    return loss


@torch.no_grad()
def dev_per(model, data, idx, device, args, limit=None):
    model.eval()
    errs = refs = 0
    for i in idx[:limit]:
        f, t = data.item(i)
        out = model(f[None].to(device), torch.tensor([len(f)], device=device), chunk_size=args.chunk, left_context_frames=args.left)
        n = int(out["lengths_40ms"][0])
        hyp = ctc_greedy_decode(out["log_probs"][0, :n].argmax(-1).cpu())
        errs += edit_distance(hyp, t)
        refs += len(t)
    model.train()
    return errs / max(1, refs)
def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", required=True)
    p.add_argument("--init", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--epochs", type=float, default=5)
    p.add_argument("--max-steps", type=int, default=0)
    p.add_argument("--lr", type=float, default=1e-4)
    p.add_argument("--warmup", type=int, default=500)
    p.add_argument("--batch-seconds", type=float, default=240)
    p.add_argument("--max-clip-seconds", type=float, default=40)
    p.add_argument("--aux-weight", type=float, default=0.5)
    p.add_argument("--inter1-weight", type=float, default=0.3)
    p.add_argument("--chunk", type=int, default=16)
    p.add_argument("--left", type=int, default=128)
    p.add_argument("--dev-every", type=int, default=1000)
    p.add_argument("--dev-clips", type=int, default=400)
    p.add_argument("--save-minutes", type=float, default=20)
    p.add_argument("--hours-limit", type=float, default=11.0, help="stop cleanly before Kaggle's 12 h")
    p.add_argument("--reciters", default="", help="only these, comma-separated (default: all train reciters)")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--taqlil", action="store_true", help="learn taqlil too (E, id 38): targets from build_dataset.py --taqlil")
    args = p.parse_args()
    started = time.time()
    os.makedirs(args.out, exist_ok=True)

    # Several GPUs (started by torchrun): one process each, every step each reads its own batch, and their gradients
    # are averaged. Process 0 alone checks dev, writes the log and saves.
    world = int(os.environ.get("WORLD_SIZE", "1"))
    rank = int(os.environ.get("RANK", "0"))
    if world > 1:
        import torch.distributed as dist

        local = int(os.environ["LOCAL_RANK"])
        if torch.cuda.is_available():
            torch.cuda.set_device(local)
        dist.init_process_group("nccl" if torch.cuda.is_available() else "gloo")
    device = f"cuda:{torch.cuda.current_device()}" if torch.cuda.is_available() else "cpu"
    cuda = device.startswith("cuda")
    lead = rank == 0
    torch.manual_seed(args.seed)
    log = open(os.path.join(args.out, "log.jsonl"), "a") if lead else None

    def note(**kv):
        if not lead:
            return
        kv["t"] = round(time.time() - started)
        print(json.dumps(kv), flush=True)
        log.write(json.dumps(kv) + "\n")
        log.flush()

    def agree(flag):
        """True if any process says so (all stop together, or none)."""
        if world == 1:
            return flag
        t = torch.tensor([1.0 if flag else 0.0], device=device)
        dist.all_reduce(t, op=dist.ReduceOp.MAX)
        return bool(t.item())

    rows = [json.loads(l) for l in open(os.path.join(args.data, "manifest.jsonl"), encoding="utf-8")]
    keep = set(args.reciters.split(",")) if args.reciters else None
    rows = [r for r in rows if r["seconds"] <= args.max_clip_seconds and (keep is None or r["reciter"] in keep or r["split"] == "test")]
    data = Clips(args.data, rows, char_ids(args.taqlil))
    train = [i for i, r in enumerate(rows) if r["split"] == "train"]
    dev = [i for i, r in enumerate(rows) if r["split"] == "dev"]
    random.Random(1).shuffle(dev)
    note(event="data", train=len(train), train_hours=round(sum(rows[i]["seconds"] for i in train) / 3600, 2), dev=len(dev),
         device=device, gpus=world)

    # The teacher (the helper heads' pull) is the start model as it was: Tilawa's 38 sounds.
    model, teacher = build_model(args.taqlil).to(device), build_model(False).to(device)
    init = torch.load(args.init, map_location="cpu")["model"]
    model.load_state_dict(grow(init) if args.taqlil else init)
    teacher.load_state_dict(init)
    teacher.eval().requires_grad_(False)
    model.set_batch_count(1e9)  # icefall's schedules (dropout, balancers) at their final, quiet values
    teacher.set_batch_count(1e9)
    for prm in model.encoder_embed.parameters():
        prm.requires_grad_(False)  # the sound front end stays as Tilawa trained it
    params = [q for q in model.parameters() if q.requires_grad]
    opt = torch.optim.AdamW(params, lr=args.lr, weight_decay=1e-4)
    sub = [rows[i] for i in train]
    steps_per_epoch = len(batches(sub, args.batch_seconds, random.Random(0))) // world
    total = args.max_steps or int(steps_per_epoch * args.epochs)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / args.warmup) * max(0.05, 0.5 * (1 + math.cos(math.pi * min(1.0, s / max(1, total))))))
    scaler = torch.cuda.amp.GradScaler(enabled=cuda)
    state = {"step": 0, "epoch": 0, "best": None, "batch_in_epoch": 0}
    last = os.path.join(args.out, "last.pt")
    if os.path.exists(last):
        ck = torch.load(last, map_location="cpu")
        model.load_state_dict(ck["model"])
        opt.load_state_dict(ck["opt"])
        sched.load_state_dict(ck["sched"])
        state = ck["state"]
        note(event="resumed", **state)
    elif lead:
        state["best"] = dev_per(model, data, dev, device, args, args.dev_clips)
        note(event="dev", step=0, per=state["best"], note="the start model")
    net = model
    if world > 1:
        # bypass_scale is unused in the forward pass: tell DDP not to wait for its gradient.
        net = torch.nn.parallel.DistributedDataParallel(model, device_ids=[local] if cuda else None, find_unused_parameters=True)
        dist.barrier()

    def save(path):
        if lead:
            torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "sched": sched.state_dict(), "state": state, "args": vars(args)}, path + ".tmp")
            os.replace(path + ".tmp", path)

    model.train()
    saved_at = time.time()
    while state["step"] < total:
        plan = batches(sub, args.batch_seconds, random.Random(args.seed * 1000 + state["epoch"]))
        plan = plan[: len(plan) // world * world][state["batch_in_epoch"]:]  # batch_in_epoch counts every process's
        plan = [[train[i] for i in b] for b in plan[rank::world]]
        loader = torch.utils.data.DataLoader(Batches(data, plan, args.seed * 100000 + state["step"] * world + rank), batch_size=None,
                                             num_workers=args.workers, persistent_workers=False, prefetch_factor=4 if args.workers else None)
        batches_iter = iter(loader)
        stop = False
        for x, lens, flat, tlens, _ in batches_iter:
            x, lens = x.to(device), lens.to(device)
            with torch.autocast(device_type="cuda", dtype=torch.float16, enabled=cuda):
                out = net(x, lens, chunk_size=args.chunk, left_context_frames=args.left)
                with torch.no_grad():
                    ref = teacher(x, lens, chunk_size=args.chunk, left_context_frames=args.left)
            l40 = out["lengths_40ms"].long()
            loss_ctc = ctc(out["log_probs"], l40, flat.to(device), tlens.to(device))
            loss_inter = ctc(out["inter1_log_probs"], l40, flat.to(device), tlens.to(device))
            loss_aux = aux_pull({k: out[k].float() for k in AUX}, {k: ref[k].float() for k in AUX}, out["lengths_20ms"].long())
            loss = loss_ctc + args.inter1_weight * loss_inter + args.aux_weight * loss_aux
            opt.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()
            scaler.unscale_(opt)
            torch.nn.utils.clip_grad_norm_(params, 5.0)
            scaler.step(opt)
            scaler.update()
            sched.step()
            state["step"] += 1
            state["batch_in_epoch"] += world
            if state["step"] % 50 == 0 or args.max_steps:
                note(event="train", step=state["step"], of=total, epoch=state["epoch"], ctc=round(loss_ctc.item(), 4),
                     inter1=round(loss_inter.item(), 4), aux=round(loss_aux.item(), 5), lr=sched.get_last_lr()[0])
            if state["step"] % args.dev_every == 0 or state["step"] == total:
                if lead:
                    per = dev_per(model, data, dev, device, args, args.dev_clips)
                    note(event="dev", step=state["step"], per=per)
                    if per < state["best"]:
                        state["best"] = per
                        save(os.path.join(args.out, "best.pt"))
                if world > 1:
                    dist.barrier()
            if agree(time.time() - saved_at > args.save_minutes * 60):
                save(last)
                saved_at = time.time()
            stop = agree(state["step"] >= total or time.time() - started > args.hours_limit * 3600)
            if stop:
                break
        if not stop:
            state["epoch"] += 1
            state["batch_in_epoch"] = 0
        if hasattr(batches_iter, "_shutdown_workers"):
            batches_iter._shutdown_workers()  # stopping mid-epoch: let the workers go, or the run never exits
        del batches_iter, loader
        save(last)
        if agree(time.time() - started > args.hours_limit * 3600):
            note(event="paused", reason="hours limit; run again to resume", **state)
            break
    else:
        note(event="done", **state)
    if world > 1:
        dist.barrier()
        dist.destroy_process_group()
    if log:
        log.close()


if __name__ == "__main__":
    main()
    # Everything is saved and closed. Data-loader workers stopped mid-epoch can keep the interpreter from exiting
    # (seen on macOS): leave now.
    sys.stdout.flush()
    os._exit(0)
