#!/usr/bin/env python3
"""B8-prep: T1 figure — EKF-mu friction estimate mu_hat(t) convergence, matched vs mismatch physics.

Frozen EKF-mu h0.5 params (outputs/ekf_mu_learned_h05[_mismatch].json[cond]) on the 500 final-test launches.
Top: mu_hat(t) for 3 PRE-REGISTERED launches (25/50/75 % baseline-difficulty ranks, same rule as step_6b)
with true mu dashed.  Bottom: relative error |mu_hat-mu|/mu, median + 10-90 % band over all 500 launches.
Outputs: outputs/mu_convergence.{json,npz}, figures/mu_convergence.{pdf,png}
"""
import os
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(v, "1")
import sys, json, time, argparse
from multiprocessing import Pool
from pathlib import Path
import numpy as np
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root)); sys.path.insert(0, str(root / "experiments"))
from estimators.ekf_mu import EKFMu
from dataset import CONDITIONS, apply_condition
import step_6b_imm_mode_diagnostic as B

OUT, FIG = root / "outputs", root / "figures"
COND = "ideal"
_CTX = {}

def _ctx(phys):
    if phys not in _CTX:
        import mujoco
        from arena_sim import Arena
        from sensing.camera import Pinhole
        sfx = "" if phys == "matched" else "_mismatch"
        _CTX[phys] = dict(cam=Pinhole(3.0, 49.0, 480, 480),
            geo=Arena(mujoco.MjModel.from_xml_path(str(root / "scenes" / "arena.xml"))).estimator_geometry(),
            params=json.loads((OUT / f"ekf_mu_learned_h05{sfx}.json").read_text())[COND]["params"],
            raw=OUT / B.VARIANTS[phys]["raw"])
    return _CTX[phys]

def _task(a):
    phys, i, cond = a
    global COND; COND = cond
    c = _ctx(phys)
    d = np.load(c["raw"] / f"launch_{i:04d}.npz")
    rec = apply_condition(c["cam"], d, CONDITIONS[COND], 1000 + i)
    est = EKFMu(**c["params"], **c["geo"])
    ts, mu = [], []
    for k in range(len(rec["t_capture"])):
        est.update(rec["t_capture"][k], rec["xy"][k], rec["valid"][k])
        if est.ready:
            ts.append(est.t); mu.append(float(est.mu))
    ts = np.asarray(ts)
    return phys, i, ts - ts[0], np.asarray(mu), float(d["mu"])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--condition", default="ideal"); ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--tmax", type=float, default=3.0); ap.add_argument("--dt", type=float, default=0.02)
    a = ap.parse_args()
    global COND; COND = a.condition; B.COND = a.condition
    FIG.mkdir(exist_ok=True)
    tg = np.arange(0, a.tmax + 1e-9, a.dt)
    ids = sorted(int(f.stem.split("_")[1]) for f in (OUT / "final_test").glob("launch_????.npz"))
    assert len(ids) == 500
    sel = {p: B.select_representatives(B.baseline_difficulty(p)) for p in B.VARIANTS}
    t0 = time.time()
    with Pool(a.workers) as pool:
        res = pool.map(_task, [(p, i, COND) for p in B.VARIANTS for i in ids], chunksize=4)
    print(f"ran {len(res)} filters in {time.time()-t0:.1f} s")
    cur = {p: {} for p in B.VARIANTS}
    for p, i, t, mu, mt in res: cur[p][i] = (t, mu, mt)

    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 2, figsize=(9, 5.5), sharex=True)
    stats, npz = {}, {"t_grid": tg}
    for j, p in enumerate(B.VARIANTS):
        col = B.COLORS[p]
        for q, i, ls in zip(("q25", "q50", "q75"), sel[p], ("-", "--", ":")):
            t, mu, mt = cur[p][i]
            l, = ax[0, j].plot(t, mu, ls, color=col, lw=1.2, label=f"launch {i}")
            if np.isfinite(mt): ax[0, j].axhline(mt, color=l.get_color(), lw=0.7, alpha=0.5, ls=ls)
            npz[f"{p}_{q}_t"], npz[f"{p}_{q}_mu"], npz[f"{p}_{q}_true"] = t, mu, mt
        ax[0, j].set_title(B.LABELS[p]); ax[0, j].legend(fontsize=7)
        gt = np.isfinite(next(iter(cur[p].values()))[2])   # mismatch physics has no single true mu
        R = np.stack([np.interp(tg, t, np.abs(mu - mt) / mt if gt else mu) for t, mu, mt in cur[p].values()])
        med, lo, hi = np.median(R, 0), np.percentile(R, 10, 0), np.percentile(R, 90, 0)
        ax[1, j].fill_between(tg, lo, hi, color=col, alpha=0.2, label="10–90 %")
        ax[1, j].plot(tg, med, color=col, lw=1.5, label="median (n=500)")
        if gt: ax[1, j].axhline(0.1, color="k", lw=0.6, ls=":")
        else: ax[1, j].set_ylabel(r"$\hat\mu(t)$ (no single true $\mu$)")
        ax[1, j].set_xlabel("time since filter ready (s)")
        ax[1, j].legend(fontsize=7); ax[1, j].set_ylim(0, None)
        npz[f"{p}_median"], npz[f"{p}_p10"], npz[f"{p}_p90"] = med, lo, hi
        below = med <= 0.1
        tc = [float(t[np.nonzero(np.abs(mu-mt)/mt <= 0.1)[0][0]]) if np.any(np.abs(mu-mt)/mt <= 0.1) else np.nan
              for t, mu, mt in cur[p].values()]
        stats[p] = dict(quantity="rel_err" if gt else "mu_hat", at={str(T): dict(median=float(np.interp(T, tg, med)), p10=float(np.interp(T, tg, lo)),
                        p90=float(np.interp(T, tg, hi))) for T in (0.1, 0.25, 0.5, 1.0, 2.0)},
                        t_first_within_10pct_median_s=float(np.nanmedian(tc)), frac_reaching_10pct=float(np.mean(~np.isnan(tc))),
                        selected=sel[p])
        print(p, json.dumps(stats[p]))
    ax[0, 0].set_ylabel(r"$\hat\mu(t)$  (true: thin line)"); ax[1, 0].set_ylabel(r"$|\hat\mu-\mu|/\mu$")
    fig.tight_layout()
    for e in ("pdf", "png"): fig.savefig(FIG / f"mu_convergence.{e}", dpi=200)
    np.savez(OUT / "mu_convergence.npz", **npz)
    (OUT / "mu_convergence.json").write_text(json.dumps(dict(condition=COND, n=500, stats=stats), indent=1))

if __name__ == "__main__":
    main()
