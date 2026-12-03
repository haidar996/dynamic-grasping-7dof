#!/usr/bin/env python3
"""Phase 0.1 (2026-12-02): recompute the primary-endpoint statistics of the frozen final test.

No estimator is re-run: reads the saved per-launch errors (*_errors.pkl.gz).
- Holm fixed (the old step_5b loop propagated the max backwards).
- Pre-registered one-tailed Wilcoxon (alternative: estimator better) AND two-tailed (as originally computed).
- Signed mean difference, matched-pairs rank-biserial r (Kerby 2014; + = estimator better).
- Checked against statsmodels.multipletests.
Old block kept as `_primary_endpoint_holm_v1_buggy`; corrected block written to `_primary_endpoint_holm`.
"""
import sys, json, gzip, pickle
from pathlib import Path
import numpy as np
from scipy.stats import wilcoxon, rankdata
from statsmodels.stats.multitest import multipletests

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root)); sys.path.insert(0, str(root / "experiments"))
from step_5b_eval_final_test import holm_correction

CORE = ["ideal", "noise", "all_real", "all_plane", "dropout_silent_noisy"]
ESTS = ["ekfmu_h05", "ekfimm"]
BASE = "ekf19b_fit"


def rms(x):
    x = np.asarray(x)
    return float(np.sqrt(np.mean(x ** 2))) if x.size else np.nan


def rank_biserial(d):
    d = d[d != 0]
    r = rankdata(np.abs(d))
    tp, tm = r[d < 0].sum(), r[d > 0].sum()      # d<0: estimator better
    return float((tp - tm) / (tp + tm))


def run(tag):
    js = root / "outputs" / f"final_test_eval{tag}.json"
    pk = root / "outputs" / f"final_test_eval_errors{tag}.pkl.gz"
    J = json.loads(js.read_text())
    E = pickle.load(gzip.open(pk))["errors"]
    rows = {}
    for c in CORE:
        for e in ESTS:
            d = np.array([rms(L[e]["h0.5"]) - rms(L[BASE]["h0.5"]) for L in E[c].values()
                          if e in L and BASE in L and len(L[e]["h0.5"]) and len(L[BASE]["h0.5"])])
            p2 = float(wilcoxon(d).pvalue)
            p1 = float(wilcoxon(d, alternative="less").pvalue)
            stored = J[c]["test"][e]["paired_vs_ekf19b_fit_h05"]["wilcoxon_p"]
            assert np.isclose(p2, stored, rtol=1e-6), (c, e, p2, stored)
            rows[(c, e)] = dict(n=int(len(d)), mean_diff_mm=float(d.mean() * 1e3), r_rb=rank_biserial(d),
                                p_two=p2, p_one=p1)
    keys = list(rows)
    for side in ("two", "one"):
        p = np.array([rows[k][f"p_{side}"] for k in keys])
        adj, rej = holm_correction(p)
        rej_sm, adj_sm, _, _ = multipletests(p, alpha=0.05, method="holm")
        assert np.allclose(adj, adj_sm) and (rej == rej_sm).all()
        for k, a, r in zip(keys, adj, rej):
            rows[k][f"adj_{side}"] = float(a); rows[k][f"reject_{side}"] = bool(r)
    if "_primary_endpoint_holm_v1_buggy" not in J:
        J["_primary_endpoint_holm_v1_buggy"] = J["_primary_endpoint_holm"]
    J["_primary_endpoint_holm"] = {str(k): v for k, v in rows.items()}
    J["_primary_endpoint_note"] = ("2026-12-02 recomputed by step_7a: Holm fixed; p_one = pre-registered one-tailed "
                                   "(estimator better); p_two = original two-tailed; r_rb matched-pairs rank-biserial, + = better")
    js.write_text(json.dumps(J, indent=1))
    print(f"\n== {js.name}")
    print(f"{'cond':22s} {'est':10s} {'diff':>7s} {'r_rb':>6s} {'p_one':>9s} {'adj1':>9s} R1  {'p_two':>9s} {'adj2':>9s} R2")
    for (c, e), v in rows.items():
        print(f"{c:22s} {e:10s} {v['mean_diff_mm']:+7.1f} {v['r_rb']:+6.2f} {v['p_one']:9.1e} {v['adj_one']:9.1e} "
              f"{'Y' if v['reject_one'] else '-'}   {v['p_two']:9.1e} {v['adj_two']:9.1e} {'Y' if v['reject_two'] else '-'}")
    print("one-tailed rejected:", sum(v["reject_one"] for v in rows.values()), "/ 10;",
          "two-tailed rejected:", sum(v["reject_two"] for v in rows.values()), "/ 10")


if __name__ == "__main__":
    for tag in ("", "_mismatch_retrain"):
        run(tag)
