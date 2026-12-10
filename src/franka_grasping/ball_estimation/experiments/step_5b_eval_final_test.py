#!/usr/bin/env python3
"""B7: FINAL evaluation on the held-out final test set (seed 20261101).

Run ONCE per physics variant.  Report every number; never re-run to select a better result.
Frozen protocol: docs/frozen_protocol.md

Estimators: ekf19b_fit, ekfmu_grid, ekfmu_h05, knet, ekfimm (all frozen params)
Conditions: all 11; core 5 reported with Holm-corrected primary endpoint
Primary endpoint: ekfmu_h05 + ekfimm h0.5, Wilcoxon vs ekf19b_fit, Holm over 10 tests (5 conds x 2 ests)
Output: outputs/final_test_eval[_mismatch_retrain].json  +  *_errors.pkl.gz

Usage:
  python3 experiments/step_5b_eval_final_test.py [conds|all_conds] [workers=3]
  PHYSICS=mismatch ARM=retrain python3 experiments/step_5b_eval_final_test.py [conds] [workers=3]
"""
import os
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(v, "1")
import sys, json, gzip, pickle, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root)); sys.path.insert(0, str(root / "experiments"))
import step_1e_eval_ekf_mu as S
import physics_cfg as phys
from estimators.filters import StaleGuard
from estimators.ekf_imm import EKFIMM
from estimators.metrics import evaluate
from dataset import CONDITIONS, apply_condition

# --- final test data paths (never the dev data) ---
SUFFIX_FT = "_mismatch" if phys.MISMATCH else ""
RAW_FT    = root / "outputs" / f"final_test{SUFFIX_FT}"
CORE      = ["ideal", "noise", "all_real", "all_plane", "dropout_silent_noisy"]
OUT, GEO  = S.OUT, S.GEO
# Phase 3.4: hindsight only from a file computed on THIS data (step_3d); never S.HS (dev indices overlap 0..499).
_HSF      = OUT / f"hindsight_{RAW_FT.name}.json"
HS_FT     = {}
if phys.MISMATCH and _HSF.exists():
    _h = json.loads(_HSF.read_text())
    assert _h["data"] == RAW_FT.name, f"{_HSF.name} was computed on {_h['data']}, not {RAW_FT.name}"
    HS_FT = {int(k): v["ekf_pair"] for k, v in _h["launches"].items()}
KEEP_S1E  = ("ekf19b_fit", "ekfmu_grid", "ekfmu_h05", "knet") + (("hindsight",) if HS_FT else ())


def imm_params(cond):
    psfx = "_mismatch" if phys.MISMATCH and S.ARM == "retrain" else ""
    f = OUT / f"ekf_imm_{cond}{psfx}.json"
    return json.loads(f.read_text())["params"] if f.exists() else None


def estimators(cond):
    base = {k: v for k, v in S.estimators(cond).items() if k in KEEP_S1E}
    p = imm_params(cond)
    if p is not None:
        base["ekfimm"] = (EKFIMM, p)
    return base


def build(name, kw, rec):
    if isinstance(name, str):
        return S.make(name, rec, **kw, **GEO)
    return StaleGuard(name(**kw, **GEO))


def task(args):
    i, cond = args
    raw = np.load(RAW_FT / f"launch_{i:04d}.npz")
    rec = apply_condition(S.cam, raw, CONDITIONS[cond], 1000 + i)
    out = {}
    for lab, (name, kw) in estimators(cond).items():
        if lab == "hindsight":
            kw = dict(kw, c=HS_FT[i]["mu"], E=HS_FT[i]["E"])   # KeyError here = hindsight file incomplete
        out[lab] = evaluate(build(name, kw, rec), rec)
        out[lab]["diag"] = S.diagnostics(build(name, kw, rec), rec)
    return i, out, float(raw["phys_a0"] if phys.MISMATCH else rec["mu"])


def holm_correction(pvals):
    """Holm-Bonferroni: returns adjusted p-values and reject flags at alpha=0.05."""
    n = len(pvals)
    order = np.argsort(pvals)
    adj = np.zeros(n)
    running = 0.0
    for rank, idx in enumerate(order):          # step-down: cumulative max in ascending-p order
        running = max(running, min(1.0, pvals[idx] * (n - rank)))
        adj[idx] = running
    # (fixed 2026-12-02: the old loop ran the max backwards and gave every test the largest raw p)
    return adj, adj < 0.05


def primary_endpoint_report(results, test_ids, labs):
    """Compute and print Holm-corrected primary endpoint table."""
    primary_ests = ["ekfmu_h05", "ekfimm"]
    pvals = {}
    for cond in CORE:
        for est in primary_ests:
            if cond not in results or est not in results[cond]:
                continue
            r = results[cond].get("test", {}).get(est, {}).get("paired_vs_ekf19b_fit_h05", {})
            p = r.get("wilcoxon_p", float("nan"))
            pvals[(cond, est)] = p

    keys = list(pvals.keys())
    raw_p = [pvals[k] for k in keys]
    adj_p, reject = holm_correction(np.array(raw_p))

    print("\n" + "=" * 80)
    print("PRIMARY ENDPOINT: ekfmu_h05 + ekfimm h0.5, Wilcoxon vs ekf19b_fit, Holm α=0.05")
    print("=" * 80)
    print(f"{'condition':<26} {'estimator':<13} {'diff (mm)':>10} {'raw p':>10} {'adj p':>10} {'reject':>8}")
    print("-" * 80)
    for (cond, est), rp, ap, rej in zip(keys, raw_p, adj_p, reject):
        r = results[cond].get("test", {}).get(est, {}).get("paired_vs_ekf19b_fit_h05", {})
        diff = r.get("mean_diff", float("nan")) * 1000
        flag = "YES **" if rej and rp < 0.01 else ("YES *" if rej else "no")
        print(f"{cond:<26} {est:<13} {diff:>+10.1f} {rp:>10.2e} {ap:>10.2e} {flag:>8}")
    print(f"\nFamily: {len(keys)} tests; rejected: {int(reject.sum())}")

    return {str(k): dict(raw_p=float(rp), adj_p=float(ap), reject=bool(rej))
            for k, rp, ap, rej in zip(keys, raw_p, adj_p, reject)}


def main():
    quick   = "--quick" in sys.argv
    argv    = [a for a in sys.argv[1:] if not a.startswith("--")]
    conds   = argv[0].split(",") if argv and argv[0] != "all_conds" else list(CONDITIONS)
    workers = int(argv[1]) if len(argv) > 1 else 3

    # all final test launches as test (no val needed — eval only)
    all_ids = sorted(int(f.stem.split("_")[1]) for f in RAW_FT.glob("launch_????.npz"))
    if not quick:
        assert len(all_ids) == 500, f"Expected 500 final test launches, found {len(all_ids)} — render not complete yet"
    test_ids = all_ids[::3] if quick else all_ids    # quick: every 3rd

    sfx   = (f"_mismatch_{S.ARM}" if phys.MISMATCH else "") + ("_quick" if quick else "")
    jpath = OUT / f"final_test_eval{sfx}.json"
    ppath = OUT / f"final_test_eval_errors{sfx}.pkl.gz"

    summ   = json.loads(jpath.read_text()) if jpath.exists() else {}
    errors = pickle.load(gzip.open(ppath, "rb"))["errors"] if ppath.exists() else {}

    # on mismatch, only CORE conditions have retrain tuning
    if phys.MISMATCH:
        conds = [c for c in conds if c in CORE]

    with Pool(workers) as pool:
        for cond in conds:
            t0  = time.time()
            out = pool.map(task, [(i, cond) for i in test_ids], chunksize=1)
            res = {i: o for i, o, _ in out}
            mu_true = {i: m for i, _, m in out}
            labs = list(estimators(cond))
            print(f"\n{'=' * 100}\nCondition {cond} [{phys.PHYSICS}{', ARM=' + S.ARM if S.ARM else ''}]"
                  f" ({time.time() - t0:.0f} s)  estimators: {', '.join(labs)}\n{'=' * 100}")
            tab = dict(test=S.report(res, test_ids, mu_true, labs, "FINAL TEST"),
                       evaluated=time.strftime("%Y-%m-%d %H:%M"), n_launches=len(test_ids))
            # IMM m_roll diagnostic
            if "ekfimm" in labs:
                p  = estimators(cond)["ekfimm"][1]
                dn = p["mu_s"] - p["mu_r"]
                if abs(dn) > 1e-9:
                    mr = {str(T): float(np.mean([(p["mu_s"] - res[i]["ekfimm"]["diag"]["mu_hat"][T]) / dn
                                                  for i in test_ids if T in res[i]["ekfimm"]["diag"]["mu_hat"]]
                                                 or [np.nan]))
                          for T in S.MU_TIMES}
                    tab["mean_m_roll"] = mr
                else:
                    tab["mean_m_roll"] = {str(T): float("nan") for T in S.MU_TIMES}
            summ[cond]   = tab
            errors[cond] = {i: {lab: {k: res[i][lab][k] for k in S.KEYS} for lab in labs} for i in test_ids}
            jpath.write_text(json.dumps(summ, indent=1, default=float))
            with gzip.open(ppath, "wb") as f:
                pickle.dump(dict(test=test_ids, errors=errors), f)
            print(f"saved {cond} -> {jpath.name}", flush=True)

    # Primary endpoint (Holm) after all core conditions are present
    # Phase 3.3: the transfer arm is SECONDARY (not in the pre-registered Holm family) -> no primary endpoint there.
    if S.ARM == "transfer":
        summ["_note"] = "transfer arm (matched-tuned params on mismatch physics): secondary, no Holm primary endpoint"
        jpath.write_text(json.dumps(summ, indent=1, default=float))
    elif all(c in summ for c in CORE):
        ep = primary_endpoint_report(summ, test_ids, list(estimators(CORE[0])))
        summ["_primary_endpoint_holm"] = ep
        jpath.write_text(json.dumps(summ, indent=1, default=float))
        print("\nPrimary endpoint saved.")


if __name__ == "__main__":
    main()
