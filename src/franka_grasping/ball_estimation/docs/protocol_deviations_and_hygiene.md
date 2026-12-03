# Protocol deviations and hygiene notes (Phase 0.3–0.6, 2026-12-02)
These go into the paper's "Protocol deviations" paragraph and the Methods section.

## Deviations from docs/frozen_protocol.md (test 1, seed 20261101)
1. **Sidedness.** The protocol pre-registered one-tailed tests; step_5b computed two-tailed. Both are now reported (step_7a). The pre-registered one-tailed result is primary.
2. **Holm bug.** The step-down maximum ran backwards, so every adj_p equalled the largest raw p. Fixed 2026-12-02 and checked against statsmodels; the old values are kept in the JSON as `_primary_endpoint_holm_v1_buggy`.
3. **Metric vs test.** The primary metric is the launch-mean h0.5 RMS, but Wilcoxon tests the location of the paired differences, not the mean. They disagree in matched dsn × EKF-μ (r_rb +0.27, mean +13.7 mm). Every comparison now also reports the paired bootstrap CI of the mean difference.
4. **Mismatch eval re-run.** The first mismatch run crashed (hindsight KeyError, dev-indexed table) before producing results. The hindsight estimator was removed and the run repeated once. No results were seen before the re-run.
5. **Protocol date.** The protocol was written 2026-11-24, after development on split_500. The final-test seed was fixed 2026-11-01. In the paper call it a "frozen protocol (git commit) written before the final-test renders", not a pre-registration in a public registry.
6. **Post-protocol analyses** (Rev 3 plan: transfer arm, hindsight bound, new baselines on test 1) are labelled exploratory. Confirmatory claims for new methods come from test 2 (protocol v2).

## Hygiene
- **Excluded launches (0.3).** h0.5 needs the ball moving at forecast time + 0.5 s after the 0.1 s warm-up. Excluded: matched 17/500, mismatch 10/500. All are slow launches (v0 ≤ 0.30 m/s matched, ≤ 0.10 m/s mismatch) that stop within 0.24 s / 0.43 s. Paper sentence: "Launches that stop before a 0.5 s forecast can be scored (17 matched, 10 mismatch, all v0 ≤ 0.3 m/s) are excluded from h0.5 statistics."
- **Contact chatter (0.3).** Mismatch test launch 422 logs 1237 arm-contact events after t = 6.95 s: floor tilt holds the resting ball against the arm base. This affects only the bounce count, not the motion. Report bounce p90, not max. For new renders, add a guard that stops the ball when |v| < v_stop while in contact.
- **Camera scale bias (0.4).** +0.18 % (PLAN_2026-10-29 item 5, cause untraced) is ≤ 2.2 mm at the arena edge (1.22 m). That is below the matched effects (8–27 mm) but similar to the mismatch effects (≤ 3 mm). State it as a limitation beside the mismatch numbers, or trace it before test 2.
- **Naming (0.6).** In the paper, "μ" is a deceleration in m/s². Use α (rolling/sliding deceleration, m/s²) and keep μ_s only for the dimensionless Coulomb coefficient of the mismatch physics. Code names stay unchanged; there is a mapping table in the Methods section.
- **Timing.** ms/update is measured in single-core Python; state this. Make no C++ claim.
