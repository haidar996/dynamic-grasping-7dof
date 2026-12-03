#!/usr/bin/env python3
"""Phase 1.3 + 1.4 (2026-12-03): dev-test eval of floor baselines and KalmanNet seeds, paired vs ekf19b_fit.

1.4 floor baselines: fd (finite difference, constant velocity), cvkf (constant-velocity KF, val-tuned in
    outputs/ekf_tuning_val.json; on mismatch the matched cvkf tuning is reused: cvkf has no physics constants).
1.3 KalmanNet seeds: knet_<cond>[_mismatch][_s<seed>].pt, whichever exist (s0 = the file without a suffix).
Usage: [PHYSICS=mismatch ARM=retrain] python3 experiments/step_8d_floor_knet_eval.py [workers=3]
Output: outputs/floor_knet_dev[_mismatch].json
"""
import os
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(v, "1")
import sys, json
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from scipy.stats import wilcoxon

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root)); sys.path.insert(0, str(root / "experiments"))
import step_1e_eval_ekf_mu as S
import physics_cfg as phys
from estimators.metrics import evaluate
from dataset import CONDITIONS, apply_condition

CORE = ["ideal", "noise", "all_real", "all_plane", "dropout_silent_noisy"]
PS = "_mismatch" if phys.MISMATCH else ""
CV = json.loads((root / "outputs" / "ekf_tuning_val.json").read_text())["best"]["cvkf"]


def ests(cond):
    out = {"ekf19b_fit": S.estimators(cond)["ekf19b_fit"], "fd": ("fd+stale", {}),
           "cvkf": ("cvkf+stale", {k: CV[cond][k] for k in ("sigma", "q")})}
    t = S.TUNED["ekf_fit"][cond]
    for s in (0, 1, 2):
        w = root / "outputs" / f"knet_{cond}{PS}{'' if s == 0 else f'_s{s}'}.pt"
        if w.exists():
            out[f"knet_s{s}"] = ("knet", dict(weights=str(w), c=t["c"], E=t["E"]))
    return out


def task(a):
    i, cond = a
    rec = apply_condition(S.cam, np.load(phys.RAW / f"launch_{i:04d}.npz"), CONDITIONS[cond], 1000 + i)
    return i, {lab: evaluate(S.make(n, rec, **kw, **S.GEO), rec)["h0.5"] for lab, (n, kw) in ests(cond).items()}


def rms(x):
    x = np.asarray(x)
    return float(np.sqrt(np.mean(x ** 2))) if x.size else np.nan


def main():
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    ids = sorted(S.SPLIT["test"])
    res = {}
    with Pool(workers) as pool:
        for cond in CORE:
            out = dict(pool.map(task, [(i, cond) for i in ids], chunksize=1))
            labs = list(ests(cond)); R = {}
            base = np.array([rms(out[i]["ekf19b_fit"]) for i in ids])
            for lab in labs:
                v = np.array([rms(out[i][lab]) for i in ids]); ok = np.isfinite(v) & np.isfinite(base)
                d = v[ok] - base[ok]
                R[lab] = dict(n=int(ok.sum()), h05_mm=float(np.mean(v[ok]) * 1e3), diff_mm=float(d.mean() * 1e3),
                              p=float(wilcoxon(d).pvalue) if lab != "ekf19b_fit" and np.any(d) else None)
                print(f"{cond:22s} {lab:11s} n={R[lab]['n']} h0.5 {R[lab]['h05_mm']:7.1f} mm  diff {R[lab]['diff_mm']:+7.1f}"
                      f"  p={R[lab]['p']}", flush=True)
            res[cond] = R
    (root / "outputs" / f"floor_knet_dev{PS}.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
