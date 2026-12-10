#!/usr/bin/env python3
"""Phase 3.3: main-table view of the three physics arms side by side, h0.5 launch-mean [95% CI] in mm.

  matched  = matched params on matched physics        (<prefix>.json)
  transfer = matched params on mismatch physics       (<prefix>_mismatch_transfer.json)   <- "how badly does it break"
  retrain  = mismatch-tuned params on mismatch physics (<prefix>_mismatch_retrain.json)   <- "how much does retuning buy"
Hindsight (step_3d) appears in both mismatch arms when present. Missing files/cells print "-". Reads results only.

Usage: python3 experiments/step_3e_arms_table.py [prefix=final_test_eval] [key=h0.5]
Output: stdout + outputs/arms_table_<prefix>_<key>.md
"""
import sys, json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "outputs"
CORE = ["ideal", "noise", "all_real", "all_plane", "dropout_silent_noisy"]
ESTS = ["ekf19b_fit", "ekfmu_grid", "ekfmu_h05", "ekfimm", "knet", "hindsight"]
ARMS = {"matched": "", "transfer": "_mismatch_transfer", "retrain": "_mismatch_retrain"}


def cell(d, cond, est, key):
    try:
        s = d[cond]["test"][est][key]
        return f"{s['mean'] * 1000:.0f} [{s['mean_ci'][0] * 1000:.0f},{s['mean_ci'][1] * 1000:.0f}]"
    except (KeyError, TypeError):
        return "-"


def main():
    prefix = sys.argv[1] if len(sys.argv) > 1 else "final_test_eval"
    key = sys.argv[2] if len(sys.argv) > 2 else "h0.5"
    data = {a: (json.loads((OUT / f"{prefix}{s}.json").read_text()) if (OUT / f"{prefix}{s}.json").exists() else {})
            for a, s in ARMS.items()}
    lines = [f"# {prefix}: {key} launch-mean [95% CI] (mm), arms side by side", "",
             "Arms present: " + ", ".join(a for a in ARMS if data[a]) + "; missing: " +
             (", ".join(a for a in ARMS if not data[a]) or "none"), ""]
    for cond in CORE:
        lines += [f"## {cond}", "", "| estimator | " + " | ".join(ARMS) + " |", "|---|" + "---|" * len(ARMS)]
        for est in ESTS:
            row = [cell(data[a], cond, est, key) for a in ARMS]
            if any(c != "-" for c in row):
                lines.append(f"| {est} | " + " | ".join(row) + " |")
        lines.append("")
    txt = "\n".join(lines)
    print(txt)
    (OUT / f"arms_table_{prefix}_{key}.md").write_text(txt)


if __name__ == "__main__":
    main()
