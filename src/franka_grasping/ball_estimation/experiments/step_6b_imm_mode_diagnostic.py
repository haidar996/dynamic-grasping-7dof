#!/usr/bin/env python3
"""B8-prep: T2 figure — IMM mode confusion, m_roll(t), matched vs mismatch physics.

Plots the IMM rolling-mode probability P(roll) = mode_prob[1] per camera frame for the frozen
final-test IMM parameters (outputs/ekf_imm_<cond>.json on matched, outputs/ekf_imm_<cond>_mismatch.json
on mismatch-retrain).  Two panels, same axes: matched physics (gradual slide -> roll) vs mismatch
physics (immediate saturation near 1 = mode confusion).

Launch selection is PRE-REGISTERED and independent of the IMM: within each physics, launches are
ranked by the BASELINE (ekf19b_fit) per-launch mean h0.5 error taken from the already-frozen final
test evaluation, and the 25th / 50th / 75th percentile ranks are drawn as thin lines.  The shaded
band (10-90 %) and the median are computed over ALL 500 final-test launches, so the population
statement does not depend on the selection.

Outputs:
  outputs/imm_mode_diagnostic.json   metadata, selected ids + their baseline errors, summary stats
  outputs/imm_mode_diagnostic.npz    time grid, median/band curves, per-launch curves of the selected
  figures/imm_mode_confusion.pdf/.png

Usage:
  python3 experiments/step_6b_imm_mode_diagnostic.py [--condition ideal] [--workers 4]
                                                     [--selected-only] [--tmax 3.0]
"""
import os
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(v, "1")
import sys, json, gzip, pickle, time, argparse
from multiprocessing import Pool
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))

from estimators.ekf_imm import EKFIMM
from dataset import CONDITIONS, apply_condition

OUT = root / "outputs"
FIG = root / "figures"
COND = "ideal"

# ---------------------------------------------------------------- per-physics configuration
VARIANTS = {
    # physics     raw dir                      param file suffix      eval errors pkl
    "matched":  dict(raw="final_test",          psfx="",           err="final_test_eval_errors.pkl.gz"),
    "mismatch": dict(raw="final_test_mismatch", psfx="_mismatch",  err="final_test_eval_errors_mismatch_retrain.pkl.gz"),
}
LABELS = {"matched": "Matched physics", "mismatch": "Mismatch physics (retrained)"}
COLORS = {"matched": "#1565C0", "mismatch": "#C62828"}

_CTX = {}


def _ctx(physics):
    """Lazily build camera + geometry + frozen IMM params once per worker process."""
    if physics not in _CTX:
        import mujoco
        from arena_sim import Arena
        from sensing.camera import Pinhole
        cfg = VARIANTS[physics]
        _CTX[physics] = dict(
            cam=Pinhole(3.0, 49.0, 480, 480),
            geo=Arena(mujoco.MjModel.from_xml_path(str(root / "scenes" / "arena.xml"))).estimator_geometry(),
            params=json.loads((OUT / f"ekf_imm_{COND}{cfg['psfx']}.json").read_text())["params"],
            raw=OUT / cfg["raw"],
        )
    return _CTX[physics]


def run_launch(physics, i):
    """Run the frozen IMM on one final-test launch; return m_roll(t), mu_eff(t) and the time base."""
    c = _ctx(physics)
    rec = apply_condition(c["cam"], np.load(c["raw"] / f"launch_{i:04d}.npz"), CONDITIONS[COND], 1000 + i)
    est = EKFIMM(**c["params"], **c["geo"])
    ts, mr, mue = [], [], []
    for k in range(len(rec["t_capture"])):
        est.update(rec["t_capture"][k], rec["xy"][k], rec["valid"][k])
        if est.ready:
            ts.append(est.t)
            mr.append(float(est.mode_prob[1]))
            mue.append(float(est.mu))
    ts = np.asarray(ts)
    return ts - ts[0], np.asarray(mr), np.asarray(mue)


def _task(args):
    physics, i = args
    t, mr, mue = run_launch(physics, i)
    return physics, i, t, mr, mue


# ---------------------------------------------------------------- pre-registered selection
def baseline_difficulty(physics):
    """Per-launch mean h0.5 error (m) of the BASELINE estimator on the frozen final test."""
    p = OUT / VARIANTS[physics]["err"]
    with gzip.open(p, "rb") as f:
        errors = pickle.load(f)["errors"]
    d = {}
    for lid, ldata in errors[COND].items():
        h = ldata["ekf19b_fit"]["h0.5"]
        if len(h):
            d[int(lid)] = float(np.mean(h))
    return d


def select_representatives(difficulty, quantiles=(0.25, 0.50, 0.75)):
    """Pick the launch at each difficulty quantile (rank-based, ties broken by id). Deterministic."""
    ids = sorted(difficulty, key=lambda k: (difficulty[k], k))
    n = len(ids)
    picks = []
    for q in quantiles:
        j = int(round(q * (n - 1)))
        while j in picks and j + 1 < n:
            j += 1
        picks.append(ids[j])
    return picks


# ---------------------------------------------------------------- statistics
def curve_stats(t_grid, curves, mr_at=(0.1, 0.25, 0.5, 1.0, 2.0)):
    """Median / 10-90 % band over launches and descriptive mode-switch statistics."""
    Y = np.stack([np.interp(t_grid, t, mr) for t, mr in curves])       # launches x grid
    med, lo, hi = np.median(Y, 0), np.percentile(Y, 10, 0), np.percentile(Y, 90, 0)

    def first_cross(level):
        out = []
        for t, mr in curves:
            idx = np.nonzero(mr >= level)[0]
            out.append(float(t[idx[0]]) if len(idx) else np.nan)
        return np.asarray(out)

    def at(time_s):
        v = np.asarray([np.interp(time_s, t, mr) for t, mr in curves])
        return float(np.median(v)), float(np.percentile(v, 10)), float(np.percentile(v, 90))

    t50, t90 = first_cross(0.5), first_cross(0.9)
    return dict(
        median=med, lo=lo, hi=hi,
        m_roll_at={str(T): dict(zip(("median", "p10", "p90"), at(T))) for T in mr_at},
        t_cross_0p5_median_s=float(np.nanmedian(t50)),
        t_cross_0p9_median_s=float(np.nanmedian(t90)),
        frac_reaching_0p9=float(np.mean(~np.isnan(t90))),
        frac_above_0p9_at_0p5s=float(np.mean([np.interp(0.5, t, mr) >= 0.9 for t, mr in curves])),
        frac_above_0p5_at_0p5s=float(np.mean([np.interp(0.5, t, mr) >= 0.5 for t, mr in curves])),
    )


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--condition", default="ideal")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--tmax", type=float, default=3.0, help="right end of the plotted time axis (s)")
    ap.add_argument("--dt", type=float, default=0.02, help="time grid step (s)")
    ap.add_argument("--selected-only", action="store_true", help="skip the 500-launch population band")
    args = ap.parse_args()

    global COND
    COND = args.condition
    FIG.mkdir(exist_ok=True)

    t_grid = np.arange(0.0, args.tmax + 1e-9, args.dt)
    all_ids = sorted(int(f.stem.split("_")[1]) for f in (OUT / "final_test").glob("launch_????.npz"))
    assert len(all_ids) == 500, f"expected 500 final-test launches, found {len(all_ids)}"

    sel, diff = {}, {}
    for phys in VARIANTS:
        diff[phys] = baseline_difficulty(phys)
        sel[phys] = select_representatives(diff[phys])

    todo = [(phys, i) for phys in VARIANTS for i in (sel[phys] if args.selected_only else all_ids)]
    print(f"condition={COND}  launches={len(todo)}  workers={args.workers}")
    t0 = time.time()
    with Pool(args.workers) as pool:
        res = pool.map(_task, todo, chunksize=4)
    print(f"ran {len(res)} launch-filters in {time.time() - t0:.1f} s")

    curves = {p: {} for p in VARIANTS}
    for phys, i, t, mr, mue in res:
        curves[phys][i] = (t, mr, mue)

    stats, npz = {}, {"t_grid": t_grid}
    for phys in VARIANTS:
        cs = [curves[phys][i][:2] for i in sorted(curves[phys])]
        s = curve_stats(t_grid, cs)
        stats[phys] = {k: v for k, v in s.items() if k not in ("median", "lo", "hi")}
        npz[f"{phys}_median"], npz[f"{phys}_p10"], npz[f"{phys}_p90"] = s["median"], s["lo"], s["hi"]
        for q, i in zip(("q25", "q50", "q75"), sel[phys]):
            npz[f"{phys}_{q}_mroll"] = curves[phys][i][1]
            npz[f"{phys}_{q}_mu_eff"] = curves[phys][i][2]
            npz[f"{phys}_{q}_t"] = curves[phys][i][0]
        print(f"\n{LABELS[phys]}  (params: ekf_imm_{COND}{VARIANTS[phys]['psfx']}.json)")
        print(f"  median m_roll: " + "  ".join(f"{T}s={v['median']:.2f}" for T, v in s["m_roll_at"].items()))
        print(f"  median time to m_roll>=0.5: {s['t_cross_0p5_median_s']:.2f} s   >=0.9: {s['t_cross_0p9_median_s']:.2f} s"
              f"   (reaches 0.9: {100 * s['frac_reaching_0p9']:.0f}%)")
        print(f"  launches with m_roll>=0.9 at 0.5 s: {100 * s['frac_above_0p9_at_0p5s']:.0f}%"
              f"   >=0.5 at 0.5 s: {100 * s['frac_above_0p5_at_0p5s']:.0f}%")
        print(f"  selected ids (baseline h0.5 mm): " +
              ", ".join(f"{i} ({1000 * diff[phys][i]:.1f})" for i in sel[phys]))

    # ---------------------------------------------------------------- save data
    meta = dict(condition=COND, n_launches=len(all_ids), tmax=args.tmax,
                selected={p: dict(ids=sel[p], baseline_h05_mm={str(i): 1000 * diff[p][i] for i in sel[p]})
                          for p in VARIANTS},
                params={p: json.loads((OUT / f"ekf_imm_{COND}{VARIANTS[p]['psfx']}.json").read_text())["params"]
                        for p in VARIANTS},
                stats=stats,
                selection_rule="rank launches by baseline (ekf19b_fit) per-launch mean h0.5 on the frozen final "
                               "test; take the 25th/50th/75th percentile ranks. IMM mode probabilities are not used.")
    (OUT / "imm_mode_diagnostic.json").write_text(json.dumps(meta, indent=1, default=float))
    np.savez_compressed(OUT / "imm_mode_diagnostic.npz", **npz)
    print(f"\nSaved: {OUT / 'imm_mode_diagnostic.json'}  {OUT / 'imm_mode_diagnostic.npz'}")

    # ---------------------------------------------------------------- plot
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    plt.rcParams.update({"font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9.5,
                         "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 7.5,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "savefig.dpi": 300, "pdf.fonttype": 42})

    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.1), sharey=True, sharex=True)
    for ax, phys in zip(axes, ("matched", "mismatch")):
        col = COLORS[phys]
        med = npz[f"{phys}_median"]
        ax.fill_between(t_grid, npz[f"{phys}_p10"], npz[f"{phys}_p90"], color=col, alpha=0.16, lw=0,
                        label="10–90 % of launches")
        for q in ("q25", "q50", "q75"):
            tt = npz[f"{phys}_{q}_t"]
            ax.plot(tt, npz[f"{phys}_{q}_mroll"], color=col, lw=0.7, alpha=0.75)
        ax.plot(t_grid, med, color=col, lw=1.9, label="median (500 launches)")
        ax.axhline(0.9, color="0.55", lw=0.6, ls=(0, (1, 2)), zorder=0)
        ax.set_xlim(0, args.tmax)
        ax.set_ylim(-0.02, 1.02)
        ax.set_xlabel("time since first detection (s)")
        ax.set_title(LABELS[phys], color=col, fontweight="bold", loc="left")
        s = stats[phys]
        ax.text(0.97, 0.06,
                f"$P$(roll) at 0.5 s: {s['m_roll_at']['0.5']['median']:.2f}\n"
                f"reaches 0.9 in {s['t_cross_0p9_median_s']:.2f} s (median)",
                transform=ax.transAxes, ha="right", va="bottom", fontsize=7.5,
                bbox=dict(boxstyle="round,pad=0.28", fc="white", ec="0.75", lw=0.5, alpha=0.9))
    axes[0].set_ylabel("$P$(rolling mode)")

    handles = [Line2D([], [], color="0.35", lw=0.7, label="single launch (25th/50th/75th pct. difficulty)"),
               Line2D([], [], color="0.35", lw=1.9, label="median (500 launches)"),
               Patch(color="0.35", alpha=0.16, label="10–90 % of launches"),
               Line2D([], [], color="0.55", lw=0.6, ls=(0, (1, 2)), label="mode-confusion level (0.9)")]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False,
               bbox_to_anchor=(0.5, -0.005))
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"imm_mode_confusion.{ext}", bbox_inches="tight")
    print(f"Saved: {FIG / 'imm_mode_confusion.pdf'}  {FIG / 'imm_mode_confusion.png'}")


if __name__ == "__main__":
    main()
