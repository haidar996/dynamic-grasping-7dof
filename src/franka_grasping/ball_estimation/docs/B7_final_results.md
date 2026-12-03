# B7: Final Test Results

**Seed:** 20261101 (pre-registered in `final_test_plan.json` before any method existed)  
**Protocol:** `docs/frozen_protocol.md` — primary endpoint committed before renders  
**Physics variants:** matched (original) + mismatch (spin, speed-dependent e, Coulomb wall friction)  
**Estimators:** ekf19b_fit (baseline), ekfmu_grid, ekfmu_h05, knet, ekfimm  
**Primary endpoint:** ekfmu_h05 + ekfimm h0.5, Wilcoxon vs ekf19b_fit, Holm over 10 tests (5 conds × 2 ests)

> **CORRECTION 2026-12-02 (step_7a_fix_primary_endpoint.py).** The Holm code was wrong (all adj_p = max raw p). Corrected, with the
> pre-registered ONE-tailed test (estimator better): **matched 9/10** rejected (noise × ekfimm not: +1.3 mm); **mismatch 2/10**
> (ekfmu_h05 ideal, all_real). Two-tailed: matched 10/10, mismatch 5/10, but 4 of those 5 are the estimator being WORSE.
> Caveat: Wilcoxon tests location of the paired differences, not the mean. matched dsn × ekfmu_h05 is better on most launches
> (r_rb +0.27) yet +13.7 mm worse in mean (heavy failure tail) → report the mean-diff bootstrap CI beside every Wilcoxon.
> The adj p columns and the "Family" lines below are the OLD buggy values; corrected numbers are in `_primary_endpoint_holm` of both JSONs.
> F-X1/F-X2 ("0/10, adj_p ≈ 0.63") are void. F-X4 is WRONG: in ARM=retrain the baseline noise (σ, q) is re-tuned on mismatch val (step_1e TUNED uses PSFX); it is not "fixed matched tuning".

---

## Matched Physics (500 launches)

### h0.5 mean RMS (mm) — FINAL TEST

| condition | ekf19b_fit | ekfmu_grid | ekfmu_h05 | knet | ekfimm |
|-----------|------------|------------|-----------|------|--------|
| ideal | 52 | 30 | 30 | 52 | 44 |
| noise | 52 | 29 | 29 | 53 | 53 |
| all_real | 54 | 30 | 30 | 56 | 46 |
| all_plane | 55 | 28 | 28 | 59 | 46 |
| dropout_silent_noisy | 52 | 65 | 66 | 48 | 40 |

### Primary Endpoint — Matched (Holm α=0.05)

| condition | estimator | diff (mm) | raw p | adj p | reject |
|-----------|-----------|-----------|-------|-------|--------|
| ideal | ekfmu_h05 | −22.0 | 2.0e-70 | 4.3e-02 | YES ** |
| ideal | ekfimm | −8.3 | 8.2e-18 | 4.3e-02 | YES ** |
| noise | ekfmu_h05 | −23.1 | 1.4e-70 | 4.3e-02 | YES ** |
| noise | ekfimm | +1.3 | 4.3e-02 | 4.3e-02 | YES * |
| all_real | ekfmu_h05 | −23.9 | 1.7e-62 | 4.3e-02 | YES ** |
| all_real | ekfimm | −7.9 | 1.6e-02 | 4.3e-02 | YES * |
| all_plane | ekfmu_h05 | −26.7 | 1.7e-70 | 4.3e-02 | YES ** |
| all_plane | ekfimm | −8.9 | 3.3e-03 | 4.3e-02 | YES ** |
| dropout_silent_noisy | ekfmu_h05 | +13.7 | 2.2e-07 | 4.3e-02 | YES ** |
| dropout_silent_noisy | ekfimm | −12.2 | 1.1e-13 | 4.3e-02 | YES ** |

**Family: 10/10 rejected (all adj_p = 0.043)**

### Key Findings — Matched

**F-M1 (H-MU confirmed):** ekfmu_h05 significantly better than ekf19b_fit on 4/5 core conditions (−22 to −27 mm, p_adj = 0.043). Effect size large.

**F-M2 (H-IMM confirmed):** ekfimm significantly better on 4/5 conditions (−8 to −12 mm, p_adj = 0.043). Smaller effect than ekfmu_h05.

**F-M3 (dropout exception):** ekfmu_h05 significantly *worse* on dropout_silent_noisy (+13.7 mm). Silent dropout starves friction estimator of observations, causing divergence. ekfimm still wins (−12.2 mm) because its mode mixing provides graceful degradation.

**F-M4 (knet fails to generalise):** knet not significantly different from baseline on 4/5 conditions; only competitive on dropout_silent_noisy (best now_pos 17.7 mm).

---

## Mismatch Physics — ARM=retrain (500 launches, CORE 5 conditions)

### h0.5 mean RMS (mm) — FINAL TEST MISMATCH

| condition | ekf19b_fit | ekfmu_grid | ekfmu_h05 | knet | ekfimm |
|-----------|------------|------------|-----------|------|--------|
| ideal | 52 | 51 | 53 | 50 | 53 |
| noise | 54 | 54 | 53 | 52 | 54 |
| all_real | 55 | 52 | 52 | 56 | 57 |
| all_plane | 56 | 55 | 57 | 55 | 56 |
| dropout_silent_noisy | 52 | 58 | 60 | 50 | 57 |

### Primary Endpoint — Mismatch (Holm α=0.05)

| condition | estimator | diff (mm) | raw p | adj p | reject |
|-----------|-----------|-----------|-------|-------|--------|
| ideal | ekfmu_h05 | +0.1 | 4.2e-11 | 6.3e-01 | no |
| ideal | ekfimm | +0.5 | 7.0e-04 | 6.3e-01 | no |
| noise | ekfmu_h05 | −0.6 | 5.4e-02 | 6.3e-01 | no |
| noise | ekfimm | +0.2 | 2.7e-02 | 6.3e-01 | no |
| all_real | ekfmu_h05 | −2.9 | 1.3e-07 | 6.3e-01 | no |
| all_real | ekfimm | +1.8 | 1.4e-01 | 6.3e-01 | no |
| all_plane | ekfmu_h05 | +0.8 | 4.4e-01 | 4.4e-01 | no |
| all_plane | ekfimm | +0.3 | 3.2e-01 | 6.3e-01 | no |
| dropout_silent_noisy | ekfmu_h05 | +7.5 | 2.3e-05 | 6.3e-01 | no |
| dropout_silent_noisy | ekfimm | +5.4 | 5.9e-15 | 6.3e-01 | no |

**Family: 0/10 rejected**

### Key Findings — Mismatch

**F-X1 (no transfer):** Zero primary endpoint tests rejected under mismatch. The learned-friction advantage collapses entirely when physics change. All Holm-adjusted p-values ≈ 0.63.

**F-X2 (retrain insufficient):** Even with ARM=retrain (re-learned parameters on mismatch data), ekfmu_h05 and ekfimm provide no reliable h0.5 improvement. The largest raw p-value difference is all_real (p=1.3e-07) but this does not survive Holm correction (adj_p = 0.63).

**F-X3 (dropout degrades further):** Under mismatch + dropout, ekfmu_h05 is +7.5 mm worse and ekfimm is +5.4 mm worse than baseline. Mismatch-induced friction drift compounds the silent-dropout failure.

**F-X4 (baseline robust):** ekf19b_fit, with fixed matched-physics tuning, performs equivalently under mismatch (52–56 mm range) — it simply has nothing to unlearn.

---

## Combined Conclusion

| hypothesis | matched | mismatch |
|-----------|---------|---------|
| H-MU1: ekfmu_h05 > baseline (h0.5) | **confirmed** (4/5 conds, −22 to −27 mm) | **rejected** (0/5, diffs < 3 mm) |
| H-IMM1: ekfimm > baseline (h0.5) | **confirmed** (4/5 conds, −8 to −12 mm) | **rejected** (0/5) |

The learned-friction EKF provides large, significant gains under matched physics but **does not transfer** to mismatched physics even after retraining. This motivates either (a) online physics identification before deployment or (b) a physics-C estimator with explicit mismatch handling (B4, deferred).
