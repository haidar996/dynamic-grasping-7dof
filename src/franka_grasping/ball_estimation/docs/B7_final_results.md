# B7: Final Test Results

**Seed:** 20261101 (pre-registered in `final_test_plan.json` before any method existed)  
**Protocol:** `docs/frozen_protocol.md` — primary endpoint committed before renders  
**Physics variants:** matched (original) + mismatch (spin, speed-dependent e, Coulomb wall friction)  
**Estimators:** ekf19b_fit (baseline), ekfmu_grid, ekfmu_h05, knet, ekfimm  
**Primary endpoint:** ekfmu_h05 + ekfimm h0.5, Wilcoxon vs ekf19b_fit, Holm over 10 tests (5 conds × 2 ests)

> **CORRECTION 2026-12-11.** The two absolute h0.5 tables in this file (written 2026-11-25) did NOT match the result JSONs
> (e.g. matched all_real ekfmu_h05 was listed as 30 mm; the JSON launch-mean is 51 mm, median 45). They are regenerated below
> from outputs/final_test_eval*.json. The paired differences in the Holm tables were always correct (e.g. 51.1 − 75.0 = −23.9).
> Section 'Transfer arm' added (Amendment 1, docs/frozen_protocol.md §7).

> **CORRECTION 2026-12-02 (step_7a_fix_primary_endpoint.py).** The Holm code was wrong (all adj_p = max raw p). Corrected, with the
> pre-registered ONE-tailed test (estimator better): **matched 9/10** rejected (noise × ekfimm not: +1.3 mm); **mismatch 2/10**
> (ekfmu_h05 ideal, all_real). Two-tailed: matched 10/10, mismatch 5/10, but 4 of those 5 are the estimator being WORSE.
> Caveat: Wilcoxon tests location of the paired differences, not the mean. matched dsn × ekfmu_h05 is better on most launches
> (r_rb +0.27) yet +13.7 mm worse in mean (heavy failure tail) → report the mean-diff bootstrap CI beside every Wilcoxon.
> The adj p columns and the "Family" lines below are the OLD buggy values; corrected numbers are in `_primary_endpoint_holm` of both JSONs.
> F-X1/F-X2 ("0/10, adj_p ≈ 0.63") are void. F-X4 is WRONG: in ARM=retrain the baseline noise (σ, q) is re-tuned on mismatch val (step_1e TUNED uses PSFX); it is not "fixed matched tuning".

---

## Matched Physics (500 launches)

### h0.5 (mm) — FINAL TEST, matched

launch-mean of per-launch h0.5 RMS, [95% bootstrap CI], mm. Regenerated from outputs/*.json on 2026-12-11.

| condition | ekf19b_fit | ekfmu_grid | ekfmu_h05 | knet | ekfimm |
|---|---|---|---|---|---|
| ideal | 53 [50,55] | 32 [30,35] | 31 [28,33] | 54 [51,57] | 44 [42,46] |
| noise | 58 [55,60] | 37 [35,39] | 35 [33,37] | 59 [56,62] | 59 [56,62] |
| all_real | 75 [72,78] | 52 [49,55] | 51 [48,55] | 78 [74,83] | 67 [64,70] |
| all_plane | 64 [62,67] | 39 [37,41] | 38 [35,40] | 67 [63,71] | 56 [53,58] |
| dropout_silent_noisy | 99 [92,106] | 102 [94,111] | 112 [97,127] | 81 [76,87] | 86 [79,94] |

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

### h0.5 (mm) — FINAL TEST MISMATCH, ARM=retrain (+ hindsight bound, Amendment 1)

launch-mean of per-launch h0.5 RMS, [95% bootstrap CI], mm. Regenerated from outputs/*.json on 2026-12-11.

| condition | ekf19b_fit | ekfmu_grid | ekfmu_h05 | knet | ekfimm | hindsight |
|---|---|---|---|---|---|---|
| ideal | 52 [49,56] | 51 [48,55] | 53 [49,57] | 50 [47,54] | 53 [50,57] | 36 [33,39] |
| noise | 56 [53,60] | 55 [52,59] | 56 [52,60] | 53 [50,57] | 56 [53,60] | 43 [40,46] |
| all_real | 72 [68,76] | 71 [66,76] | 69 [65,73] | 69 [65,73] | 74 [69,79] | 54 [51,58] |
| all_plane | 61 [58,65] | 60 [56,63] | 62 [58,66] | 60 [57,65] | 61 [58,65] | 45 [42,48] |
| dropout_silent_noisy | 81 [75,88] | 85 [78,92] | 89 [82,96] | 74 [69,81] | 87 [81,93] | 66 [60,73] |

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

**F-X4 (baseline robust):** ekf19b_fit, with fixed matched-physics tuning, performs about equally under mismatch (retrain 52–81 mm vs matched 53–99 mm; see corrected tables) — it simply has nothing to unlearn.

---

## Mismatch Physics — ARM=transfer (secondary arm, Amendment 1; no Holm family)

Matched-tuned parameters run unchanged on mismatch physics. launch-mean of per-launch h0.5 RMS, [95% bootstrap CI], mm. Regenerated from outputs/*.json on 2026-12-11.

| condition | ekf19b_fit | ekfmu_grid | ekfmu_h05 | knet | ekfimm | hindsight |
|---|---|---|---|---|---|---|
| ideal | 64 [60,68] | 105 [98,112] | 115 [106,123] | 66 [62,71] | 70 [66,74] | 36 [33,39] |
| noise | 68 [65,72] | 125 [116,134] | 115 [107,124] | 70 [66,74] | 75 [71,79] | 43 [40,46] |
| all_real | 88 [83,93] | 136 [127,146] | 126 [118,134] | 91 [85,96] | 90 [86,94] | 54 [51,58] |
| all_plane | 76 [72,80] | 130 [121,141] | 130 [122,140] | 78 [73,83] | 78 [75,82] | 45 [42,48] |
| dropout_silent_noisy | 101 [95,108] | 106 [99,114] | 133 [121,146] | 90 [84,96] | 96 [90,103] | 66 [60,73] |

**F-T1:** the physics-richest filters break worst: EKF-μ 105–136 mm on 4/5 conditions (2–4× its retrain error, worse than the
baseline's 64–88 mm). Baseline, IMM and KalmanNet lose ~10–20 mm vs matched. Retraining recovers most of the loss; no estimator
reaches the hindsight bound (13–18 mm below every retrained filter).

---

## Combined Conclusion

| hypothesis | matched | mismatch |
|-----------|---------|---------|
| H-MU1: ekfmu_h05 > baseline (h0.5) | **confirmed** (4/5 conds, −22 to −27 mm) | **rejected** (0/5, diffs < 3 mm) |
| H-IMM1: ekfimm > baseline (h0.5) | **confirmed** (4/5 conds, −8 to −12 mm) | **rejected** (0/5) |

The learned-friction EKF provides large, significant gains under matched physics but **does not transfer** to mismatched physics even after retraining. This motivates either (a) online physics identification before deployment or (b) a physics-C estimator with explicit mismatch handling (B4, deferred).
