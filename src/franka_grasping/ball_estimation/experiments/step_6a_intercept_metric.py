#!/usr/bin/env python3
"""B8-prep: Intercept (catch) metric from final test eval errors.

For each launch: compute per-launch mean h0.5 error.
Intercept = launch where mean h0.5 < threshold (default 50 mm).
Outputs: outputs/intercept_metric.json  +  figures/intercept_metric.pdf

Usage:
  python3 experiments/step_6a_intercept_metric.py [--threshold 50]
"""
import sys, json, gzip, pickle, argparse
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))

CORE = ["ideal", "noise", "all_real", "all_plane", "dropout_silent_noisy"]
ESTIMATORS = ["ekf19b_fit", "ekfmu_h05", "ekfimm", "knet"]
EST_LABELS = {
    "ekf19b_fit": "EKF-baseline",
    "ekfmu_h05": "EKF-μ (h0.5)",
    "ekfimm": "EKF-IMM",
    "knet": "KalmanNet",
}
COND_LABELS = {
    "ideal": "Ideal",
    "noise": "Noise",
    "all_real": "All-real",
    "all_plane": "All-plane",
    "dropout_silent_noisy": "Drop-silent+noisy",
}


def compute_catch_fractions(errors, threshold_m, physics="matched"):
    """Return dict[cond][est] = (catch_frac, n_launches, n_caught)."""
    out = {}
    for cond in CORE:
        if cond not in errors:
            continue
        out[cond] = {}
        launches = errors[cond]
        for est in ESTIMATORS:
            vals = []
            for lid, ldata in launches.items():
                if est not in ldata:
                    continue
                h = ldata[est].get("h0.5", np.array([]))
                if len(h) == 0:
                    continue
                vals.append(float(np.mean(h)))
            if not vals:
                out[cond][est] = None
                continue
            vals = np.array(vals)
            n_caught = int((vals < threshold_m).sum())
            out[cond][est] = {
                "n_launches": len(vals),
                "n_caught": n_caught,
                "catch_frac": float(n_caught / len(vals)),
                "mean_h05_mm": float(vals.mean() * 1000),
                "median_h05_mm": float(np.median(vals) * 1000),
                "threshold_mm": threshold_m * 1000,
            }
    return out


def print_table(result, physics):
    print(f"\n=== Intercept metric ({physics}, threshold={list(result.values())[0][ESTIMATORS[0]]['threshold_mm']:.0f} mm) ===")
    header = f"{'condition':<25}" + "".join(f"{EST_LABELS[e]:>18}" for e in ESTIMATORS)
    print(header)
    print("-" * len(header))
    for cond in CORE:
        if cond not in result:
            continue
        row = f"{COND_LABELS[cond]:<25}"
        for est in ESTIMATORS:
            v = result[cond].get(est)
            if v is None:
                row += f"{'N/A':>18}"
            else:
                row += f"{v['catch_frac']*100:>16.1f}%"
        print(row)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--threshold", type=float, default=50.0, help="catch threshold in mm")
    args = p.parse_args()
    threshold_m = args.threshold / 1000.0

    out_dir = root / "outputs"
    fig_dir = root / "figures"
    fig_dir.mkdir(exist_ok=True)

    # --- matched ---
    with gzip.open(out_dir / "final_test_eval_errors.pkl.gz", "rb") as f:
        d_matched = pickle.load(f)
    result_matched = compute_catch_fractions(d_matched["errors"], threshold_m, "matched")
    print_table(result_matched, "matched")

    # --- mismatch ---
    with gzip.open(out_dir / "final_test_eval_errors_mismatch_retrain.pkl.gz", "rb") as f:
        d_mismatch = pickle.load(f)
    result_mismatch = compute_catch_fractions(d_mismatch["errors"], threshold_m, "mismatch")
    print_table(result_mismatch, "mismatch")

    # --- save ---
    out = {
        "threshold_mm": args.threshold,
        "matched": result_matched,
        "mismatch": result_mismatch,
    }
    out_path = out_dir / "intercept_metric.json"
    with open(out_path, "w") as f:
        json.dump(out, f, indent=2)
    print(f"\nSaved: {out_path}")

    # --- plot ---
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, axes = plt.subplots(1, 2, figsize=(14, 5), sharey=True)
        x = np.arange(len(CORE))
        width = 0.18
        colors = ["#555555", "#2196F3", "#FF5722", "#9C27B0"]

        for ax, (result, title) in zip(axes, [
            (result_matched, f"Matched physics — catch fraction (threshold {args.threshold:.0f} mm)"),
            (result_mismatch, f"Mismatch physics — catch fraction (threshold {args.threshold:.0f} mm)"),
        ]):
            for i, (est, color) in enumerate(zip(ESTIMATORS, colors)):
                vals = []
                for cond in CORE:
                    v = result.get(cond, {}).get(est)
                    vals.append(v["catch_frac"] * 100 if v else 0)
                offset = (i - 1.5) * width
                bars = ax.bar(x + offset, vals, width, label=EST_LABELS[est], color=color, alpha=0.85)
                for bar, val in zip(bars, vals):
                    if val > 0:
                        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
                                f"{val:.0f}", ha="center", va="bottom", fontsize=7)

            ax.set_xticks(x)
            ax.set_xticklabels([COND_LABELS[c] for c in CORE], rotation=15, ha="right", fontsize=9)
            ax.set_ylabel("Catch fraction (%)")
            ax.set_ylim(0, 110)
            ax.set_title(title, fontsize=10)
            ax.legend(fontsize=8)
            ax.grid(axis="y", alpha=0.3)

        plt.tight_layout()
        fig_path = fig_dir / "intercept_metric.pdf"
        plt.savefig(fig_path, bbox_inches="tight")
        print(f"Figure: {fig_path}")
    except Exception as e:
        print(f"[warn] plot failed: {e}")


if __name__ == "__main__":
    main()
