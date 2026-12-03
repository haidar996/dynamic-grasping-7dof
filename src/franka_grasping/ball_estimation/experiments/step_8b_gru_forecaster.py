#!/usr/bin/env python3
"""Step 8b: GRU direct multi-horizon forecaster (learned, one model for all 5 core sensor conditions).

Per 60 Hz frame 9 features (measured x,y (0 if invalid), valid flag, time since last valid, finite-diff vx,vy of last two valid
measurements, wall distance L-max(|x|,|y|) of last valid position, signed arm-box distances in x and y).  StaleGuard semantics
(bit-identical repeat = invalid) are applied in the features, so training matches the wrapped estimator.
GRU(2 x 64) -> linear -> (dx,dy) for H = 0.1,0.2,0.3,0.5,0.75,1.0 s ahead of the CURRENT frame time, relative to the last valid
measured position.  Target = true_xy (raw npz, position at frame times) at t+h; masked past launch end, where true speed < 0.05 m/s,
and before 2 valid frames.  Train: random condition + fresh sensor seed per launch per epoch; mirror-x/mirror-y/xy-swap augmentation
applied to the SENSED xy and the true xy jointly (sensing from the camera cannot be done after a transform); random start drop 0-0.3 s.
GRU_BOX=orig (default, as specified: original box on transformed coords) | xform (box transformed with the trajectory).
Usage: [PHYSICS=mismatch] python3 experiments/step_8b_gru_forecaster.py [--seed S] [--max_epochs N] [--eval] [--n N] [--workers W]
Outputs: outputs/gru_{phys}_s{seed}.pt (best-val weights + norm), gru_{phys}_s{seed}_log.json, gru_{phys}_s{seed}_dev.json (--eval)."""
import os
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(v, "1")
import sys, json, time, math, argparse
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import torch
import torch.nn as nn

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root)); sys.path.insert(0, str(root / "experiments"))
_ap = argparse.ArgumentParser()
_ap.add_argument("--seed", type=int, default=0); _ap.add_argument("--max_epochs", type=int, default=150)
_ap.add_argument("--eval", action="store_true"); _ap.add_argument("--n", type=int, default=None)
_ap.add_argument("--workers", type=int, default=3)
ARGS = _ap.parse_args()
sys.argv = sys.argv[:1]                     # step_1e may read argv at import
import step_1e_eval_ekf_mu as S
import physics_cfg as phys
from estimators.filters import StaleGuard
from estimators.metrics import evaluate
from dataset import CONDITIONS, apply_condition
from scipy.stats import wilcoxon

torch.set_num_threads(1)
CORE = ["ideal", "noise", "all_real", "all_plane", "dropout_silent_noisy"]
HZ = [0.1, 0.2, 0.3, 0.5, 0.75, 1.0]
FPS = 60.0
NH = [int(round(h * FPS)) for h in HZ]
V_MIN = 0.05
L_ARENA = float(S.GEO["L"]); BOX = tuple(float(b) for b in S.GEO["obs"])
BOX_MODE = os.environ.get("GRU_BOX", "orig")
LR, BATCH, PATIENCE = 1e-3, 32, 10
PH = phys.PHYSICS
RESID = os.environ.get('GRU_RESID', '1') == '1'   # learn a correction on a constant-velocity rollout
NS = 6
EXTRA = int(os.environ.get('GRU_EXTRA', 0))
TAG = f"gru{'r' if RESID else ''}_{PH}{f'_x{EXTRA}' if EXTRA else ''}_s{ARGS.seed}"


def box_feats(P, box):
    cx, cy, hx, hy = box
    return np.abs(P[..., 0] - cx) - hx, np.abs(P[..., 1] - cy) - hy


def build(xy, valid, true_xy, true_v, box=BOX, t=None):
    """xy (T,2) sensed (NaN allowed where invalid), valid (T,), -> X (T,9), Y (T,12), M (T,6) all float32."""
    T = len(xy)
    xy = np.nan_to_num(np.asarray(xy, float), nan=0.0)
    v = np.asarray(valid, bool).copy()
    vi = np.nonzero(v)[0]
    if len(vi) > 1:                                       # StaleGuard: bit-identical repeat -> invalid
        same = np.all(xy[vi[1:]] == xy[vi[:-1]], axis=1)
        v[vi[1:][same]] = False
    vi = np.nonzero(v)[0]
    k = np.arange(T)
    idx = np.full(T, -1); idx[vi] = vi
    a = np.maximum.accumulate(idx)
    prev = np.full(T, -1); prev[vi[1:]] = vi[:-1]
    has = a >= 0; ac = np.maximum(a, 0)
    P = np.where(has[:, None], xy[ac], 0.0)
    tt = k / FPS if t is None else np.asarray(t, float)          # real capture times (match the online wrapper)
    tsl = np.where(has, tt - tt[ac], 0.0)
    pa = prev[ac]; ok = has & (pa >= 0)
    dtv = np.where(ok, tt[ac] - tt[np.maximum(pa, 0)], 1.0)
    dtv = np.where(ok, np.maximum(dtv, 1e-9), 1.0)
    vel = np.where(ok[:, None], (xy[ac] - xy[np.maximum(pa, 0)]) / dtv[:, None], 0.0)
    # smoothed velocity for the residual base: (last valid - valid NS-1 steps earlier) / dt
    pos_in_v = np.full(T, -1); pos_in_v[vi] = np.arange(len(vi))
    j = pos_in_v[ac]; j0 = np.maximum(j - (NS - 1), 0); i0 = vi[j0] if len(vi) else ac
    dts = tt[ac] - tt[i0]; oks = has & (j >= 1) & (dts > 0)
    vs = np.where(oks[:, None], (xy[ac] - xy[i0]) / np.where(oks, dts, 1.0)[:, None], 0.0) if RESID else np.zeros((T, 2))
    wall = L_ARENA - np.max(np.abs(P), axis=1)
    bx, by = box_feats(P, box)
    meas = np.where(v[:, None], xy, 0.0)
    X = np.column_stack([meas, v.astype(float), tsl, vel, wall, bx, by])
    ready = np.cumsum(v) >= 2
    Y = np.zeros((T, 2 * len(NH))); M = np.zeros((T, len(NH)))
    sp = np.hypot(true_v[:, 0], true_v[:, 1])
    base = ready & (sp >= V_MIN)
    for j, n in enumerate(NH):
        m = np.zeros(T, bool); m[:T - n] = True
        Y[:T - n, 2 * j:2 * j + 2] = true_xy[n:] - P[:T - n] - vs[:T - n] * HZ[j]
        M[:, j] = base & m
    return X.astype(np.float32), Y.astype(np.float32), M.astype(np.float32)


def transform(xy, true_xy, box, sx, sy, sw):
    def tr(p):
        p = p[..., ::-1] if sw else p
        return p * np.array([sx, sy])
    cx, cy, hx, hy = box
    if BOX_MODE == "xform":
        c = tr(np.array([cx, cy])); h = (hy, hx) if sw else (hx, hy)
        box = (float(c[0]), float(c[1]), h[0], h[1])
    return tr(xy), tr(true_xy), box


class Net(nn.Module):
    def __init__(self):
        super().__init__()
        self.gru = nn.GRU(9, 64, 2, batch_first=True)
        self.head = nn.Linear(64, 2 * len(NH))

    def forward(self, x, h=None):
        o, h = self.gru(x, h)
        return self.head(o), h


def load_raw(ids):
    out = []
    for i in ids:
        r = np.load(phys.RAW / f"launch_{i:04d}.npz")
        out.append({k: r[k] for k in r.files})
    return out


def make_seq(raw, cond, sseed, rng=None, start=0, aug=False):
    rec = apply_condition(S.cam, raw, CONDITIONS[cond], sseed)
    xy, val, txy, tv = rec["xy"][start:], rec["valid"][start:], rec["true_xy"][start:], rec["true_v"][start:]
    box = BOX
    if aug:
        xy, txy, box = transform(xy, txy, BOX, rng.choice([-1, 1]), rng.choice([-1, 1]), rng.random() < 0.5)
        # NaN-safe: invalid rows are NaN in xy; transform keeps NaN and build() zeroes them
    return build(xy, val, txy, tv, box, rec["t_capture"][start:])


def trim(X, Y, M):
    nz = np.nonzero(M.any(1))[0]
    n = (nz[-1] + 1) if len(nz) else 1
    return X[:n], Y[:n], M[:n]


def collate(seqs, mu, sd):
    B = len(seqs); T = max(len(s[0]) for s in seqs)
    X = np.zeros((B, T, 9), np.float32); Y = np.zeros((B, T, 12), np.float32); M = np.zeros((B, T, 6), np.float32)
    for b, (x, y, m) in enumerate(seqs):
        n = len(x); X[b, :n] = (x - mu) / sd; Y[b, :n] = y; M[b, :n] = m
    return torch.from_numpy(X), torch.from_numpy(Y), torch.from_numpy(M)


def loss_fn(net, X, Y, M):
    P, _ = net(X)
    e = ((P - Y) ** 2).view(*Y.shape[:2], 6, 2).mean(-1)          # (B,T,6) per-horizon MSE over x,y
    n = M.sum().clamp(min=1.0)
    l = (e * M).sum() / n
    j = HZ.index(0.5)
    rms05 = torch.sqrt(((P - Y) ** 2).view(*Y.shape[:2], 6, 2).sum(-1)[..., j].mul(M[..., j]).sum() / M[..., j].sum().clamp(min=1.0))
    return l, float(rms05)


def train():
    torch.manual_seed(ARGS.seed); rng = np.random.default_rng(ARGS.seed)
    tr_ids, va_ids = S.SPLIT["train"], S.SPLIT["val"]
    t0 = time.time()
    tr_raw, va_raw = load_raw(tr_ids), load_raw(va_ids)
    if EXTRA:                                             # Phase 1.2B: extra training launches (step_8c, seed 20261201)
        xd = root / "outputs" / ("extra_train_mismatch" if phys.MISMATCH else "extra_train")
        for i in range(EXTRA):
            r = np.load(xd / f"launch_{i:04d}.npz"); tr_raw.append({k: r[k] for k in r.files})
        print(f"train launches: {len(tr_raw)} (350 + {EXTRA} extra)", flush=True)
    # normalisation constants from the train set (one pass, random conditions, no augmentation, fixed seed)
    r0 = np.random.default_rng(12345); Xs = []
    for j, raw in enumerate(tr_raw):
        x, y, m = make_seq(raw, CORE[r0.integers(5)], 7000 + j)
        Xs.append(x[m.any(1)[:len(x)] | True][np.cumsum(x[:, 2]) >= 2])
    Xa = np.concatenate(Xs)
    mu, sd = Xa.mean(0).astype(np.float32), np.maximum(Xa.std(0), 1e-6).astype(np.float32)
    va_seqs = [trim(*make_seq(raw, CORE[j % 5], 5000 + j)) for j, raw in enumerate(va_raw)]
    Xv, Yv, Mv = collate(va_seqs, mu, sd)
    print(f"[gru {PH} seed {ARGS.seed} box={BOX_MODE}] {len(tr_ids)} train / {len(va_ids)} val, setup {time.time()-t0:.0f}s", flush=True)
    net = Net(); opt = torch.optim.Adam(net.parameters(), lr=LR)
    best = dict(val=1e9, epoch=0, state=None); bad = 0; log = []
    for ep in range(1, ARGS.max_epochs + 1):
        te = time.time(); perm = rng.permutation(len(tr_raw)); tl = []
        for i in range(0, len(perm), BATCH):
            seqs = []
            for j in perm[i:i + BATCH]:
                cond = CORE[rng.integers(5)]
                seqs.append(trim(*make_seq(tr_raw[j], cond, int(rng.integers(1, 2**31)), rng, int(rng.integers(0, 19)), True)))
            X, Y, M = collate(seqs, mu, sd)
            l, _ = loss_fn(net, X, Y, M)
            opt.zero_grad(); l.backward(); nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); tl.append(float(l))
        with torch.no_grad():
            vl, vr = loss_fn(net, Xv, Yv, Mv)
        vl = float(vl); trl = float(np.mean(tl)); imp = vl < best["val"] - 1e-9
        if imp:
            best = dict(val=vl, epoch=ep, state={k: v.clone() for k, v in net.state_dict().items()}); bad = 0
        else:
            bad += 1
        log.append(dict(epoch=ep, train_loss=trl, val_loss=vl, val_h05_rms_mm=1000 * vr, sec=time.time() - te))
        print(f"  epoch {ep:3d}: train {trl:.5f}  val {vl:.5f}  val h0.5 rms {1000*vr:.0f} mm  ({time.time()-te:.0f} s){' *' if imp else ''}", flush=True)
        (root / "outputs" / f"{TAG}_log.json").write_text(json.dumps(dict(physics=PH, seed=ARGS.seed, box_mode=BOX_MODE, best_epoch=best["epoch"],
                                                                         best_val=best["val"], log=log), indent=1))
        if bad >= PATIENCE:
            print("  early stop", flush=True); break
    torch.save(dict(state=best["state"], mu=mu, sd=sd, epoch=best["epoch"]), root / "outputs" / f"{TAG}.pt")
    print(f"== best epoch {best['epoch']} val {best['val']:.5f}, {(time.time()-t0)/60:.1f} min, saved {TAG}.pt", flush=True)


class GRUForecaster:
    """Online wrapper: update/ready/t/reset/forecast.  Output curve is relative to the current frame time self.t."""
    def __init__(self, ckpt=None, box=BOX, L=L_ARENA):
        ck = ckpt or torch.load(root / "outputs" / f"{TAG}.pt", weights_only=False)
        self.net = Net(); self.net.load_state_dict(ck["state"]); self.net.eval()
        self.mu, self.sd = ck["mu"], ck["sd"]; self.box, self.L = box, L
        self.reset()

    def reset(self):
        self.t, self.ready, self.h = None, False, None
        self.last = None; self.prev = None; self.tlast = self.tprev = None; self.nv = 0
        self.curve = np.zeros(12); self.P = np.zeros(2); self.hist = []; self.vs = np.zeros(2)

    def update(self, t, xy, valid):
        self.t = t
        v = bool(valid)
        z = np.nan_to_num(np.asarray(xy, float), nan=0.0)
        if v and self.last is not None and np.array_equal(z, self.last):
            v = False
        if valid:
            self.last_raw = z
        if v:
            self.prev, self.tprev = self.last_valid_xy if self.nv else None, self.tlast
            self.last_valid_xy, self.tlast = z, t; self.nv += 1
            self.hist = (self.hist + [(t, z)])[-NS:]
            if RESID and len(self.hist) >= 2 and self.hist[-1][0] > self.hist[0][0]:
                self.vs = (self.hist[-1][1] - self.hist[0][1]) / (self.hist[-1][0] - self.hist[0][0])
        if self.last is None or valid:
            self.last = z if valid else self.last
        if self.nv == 0:
            return
        P = self.last_valid_xy
        vel = np.zeros(2)
        if self.prev is not None:
            vel = (P - self.prev) / max(self.tlast - self.tprev, 1e-9)
        bx, by = box_feats(P, self.box)
        f = np.array([*(z if v else (0.0, 0.0)), float(v), t - self.tlast, *vel, self.L - np.max(np.abs(P)), bx, by], np.float32)
        x = torch.from_numpy((f - self.mu) / self.sd).view(1, 1, 9)
        with torch.no_grad():
            o, self.h = self.net(x, self.h)
        self.curve = o[0, 0].numpy().astype(float); self.P = P
        self.ready = self.nv >= 2

    def _pos(self, dt):
        c = self.curve.reshape(6, 2) + np.outer(HZ, self.vs)
        hs = np.array([0.0] + HZ); pts = np.vstack([np.zeros(2), c])
        dt = max(dt, 0.0)
        if dt <= hs[-1]:
            off = np.array([np.interp(dt, hs, pts[:, 0]), np.interp(dt, hs, pts[:, 1])])
        else:
            slope = (pts[-1] - pts[-2]) / (hs[-1] - hs[-2])
            off = pts[-1] + slope * (dt - hs[-1])
        return self.P + off

    def forecast(self, dt):
        p = self._pos(dt); e = 0.01
        q = (self._pos(dt + e) - p) / e if dt >= 0 else np.zeros(2)
        return float(p[0]), float(p[1]), float(q[0]), float(q[1])


_WK = {}


def rms(x):
    x = np.asarray(x)
    return float(np.sqrt(np.mean(x ** 2))) if x.size else np.nan


def task(args):
    i, cond = args
    if "ck" not in _WK:
        _WK["ck"] = torch.load(root / "outputs" / f"{TAG}.pt", weights_only=False)
    raw = np.load(phys.RAW / f"launch_{i:04d}.npz")
    rec = apply_condition(S.cam, raw, CONDITIONS[cond], 1000 + i)
    name, kw = S.estimators(cond)["ekf19b_fit"]
    t0 = time.perf_counter()
    e_g = evaluate(StaleGuard(GRUForecaster(_WK["ck"])), rec)
    tg = time.perf_counter() - t0
    e_ekf = evaluate(S.make(name, rec, **kw, **S.GEO), rec)
    return i, rms(e_g["h0.5"]), rms(e_ekf["h0.5"]), tg


def run_eval():
    ids = sorted(S.SPLIT["test"])
    if ARGS.n:
        ids = ids[:ARGS.n]
    out = {}
    with Pool(ARGS.workers) as pool:
        for cond in CORE:
            t0 = time.time()
            r = pool.map(task, [(i, cond) for i in ids], chunksize=1)
            a = np.array([x[1] for x in r]); b = np.array([x[2] for x in r]); tl = np.array([x[3] for x in r])
            ok = ~(np.isnan(a) | np.isnan(b)); d = a[ok] - b[ok]
            try:
                p = float(wilcoxon(d).pvalue)
            except ValueError:
                p = float("nan")
            out[cond] = dict(n=int(ok.sum()), gru_h05_mm=float(a[ok].mean() * 1e3), ekf19b_fit_h05_mm=float(b[ok].mean() * 1e3),
                             mean_diff_mm=float(d.mean() * 1e3), wilcoxon_p=p, gru_sec_per_launch=float(tl.mean()),
                             per_launch={int(x[0]): [x[1], x[2]] for x in r})
            print(f"{cond:22s} n={out[cond]['n']} gru {out[cond]['gru_h05_mm']:.1f} mm  ekf19b_fit {out[cond]['ekf19b_fit_h05_mm']:.1f} mm  "
                  f"diff {out[cond]['mean_diff_mm']:+.1f} mm  p={p:.3g}  gru {tl.mean():.1f} s/launch  wall {time.time()-t0:.0f}s", flush=True)
    sfx = f"_n{ARGS.n}" if ARGS.n else ""
    (root / "outputs" / f"{TAG}_dev{sfx}.json").write_text(json.dumps(dict(split="dev", physics=PH, seed=ARGS.seed, results=out), indent=1))


if __name__ == "__main__":
    run_eval() if ARGS.eval else train()
