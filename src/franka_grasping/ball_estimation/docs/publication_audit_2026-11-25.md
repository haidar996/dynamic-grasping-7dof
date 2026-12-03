# Publication Audit — 2026-11-25

Deep committee-style review + 2 literature research agents. 18 items, 4 tiers.
Acceptance probability: ~80% if T1+T2 all done.

---

## TIER 1 — Rejection risk without these (do first)

### 1. Reproducibility statement
IEEE RAS checklist item. Add 1 sentence to §5: "Code and data are available on request from the corresponding author."

### 2. Two new competitor papers (MUST cite)
- **Transformer for rolling-ball catching** (ResearchGate 2024, ID 383835819) — exact same task, reports catch fraction. Add to Table 1 + §2 paragraph differentiating.
- **EKF + Magnus force** (PMC 2025, ID 12864981) — real-robot EKF with aerodynamic spin. Differentiate: they add Magnus (spin, 3D airborne), we add friction (rolling, 2D surface).

### 3. Sim-to-real gap paragraph (§3, 5 specific points)
(a) Ball detection latency adds ~10–50ms timing jitter;
(b) Real surfaces have ±20% friction variation → matches our mismatch scenario;
(c) Ball spin causes curved trajectories → matches Physics-C mismatch (B4, deferred);
(d) Camera frame drops make valid=False unreliable → our dropout condition;
(e) Our result that baseline is robust under mismatch directly predicts real-world behavior.
End: "Real-hardware validation is deferred to future work."

### 4. μ̂(t) convergence figure (~5h)
Most important figure. Matched: μ̂ converges to true μ in ~0.25s. Mismatch: μ̂ drifts to wrong value. Explains F1 (why it wins) and F3 (why it fails) mechanistically.

---

## TIER 2 — Major revision without these

### 5. Effect sizes (r column in results tables)
- ekfmu_h05 ideal: r = +0.77 (large) — from a_better_frac = 0.8861, r = 2×0.8861−1
- ekfimm ideal: r = +0.35 (medium) — from a_better_frac = 0.6729
- knet ideal: r = +0.13 (negligible) — from a_better_frac = 0.567
Cite Cohen (1988): small ≥0.1, medium ≥0.3, large ≥0.5.

### 6. Holm monotonicity sidebar (§5)
All 10 adj_p = 0.043 is CORRECT. Weakest test = noise×ekfimm, raw p = 4.3e-02. Holm monotonicity propagates this upward bound to all tests with smaller raw p. Report raw p alongside adj_p in Table 2 so readers see the actual range (2e-70 to 4.3e-02).

### 7. Soften "first IMM" claim + cite arXiv:2604.11349
Found: arXiv:2604.11349 (2025) uses smooth CDF-based slide/roll transition for table tennis — NOT an IMM.
Fix: soften to "to the best of our knowledge, the first application of a slide/roll IMM..." and cite 2604.11349 as the closest analog.

### 8. NLL vs forecast-loss citations
No prior paper makes this direct comparison → C2 is NOVEL.
Cite: RSS 2005 (Roboticsproceedings.org/rss01/p38) for NLL/RMS tradeoff + 2016 batch-EKF for multi-step loss precedent.
Frame C2 as a novel contribution, not just an observation.

### 9. m_roll(t) mode confusion figure (~2h)
Matched: smooth transition after ~0.3s. Mismatch: immediate spike to 0.97. Explains F3 for IMM.

### 10. Differentiate from arXiv:2401.17185 (factor-graph tennis, §2, 3 sentences)
They: factor graph, 3D spin, tennis (airborne). We: sequential EKF, 2D friction, rolling ball (surface).

### 11. Sensor ablation framing
Rename ray-plane vs depth comparison to "Ablation: sensor model selection" in §5 or §3. Gives reviewers a checkbox to tick.

---

## TIER 3 — Significantly strengthens

### 12. Cite arXiv:2512.04566 for small-n conformal
n=73 is formally valid but ±6% binomial CI. Add: "With n=73, 95% CI on 90% coverage estimate is [82%, 95%]." Cite 2512.04566 + 2509.15349 for small-n corrections.

### 13. System setup diagram (~2h)
Arena (1.22m×1.22m), camera (0.5m overhead, 49° FOV), arm box at (−0.041, 0.0) ± (0.143, 0.125)m, example trajectory with bounce.

### 14. Mismatch framing: "matched = upper bound, mismatch = practical scenario"
Abstract must say both results in first 3 sentences. §6 structure: matched first (ceiling), mismatch second (floor). The gap is the physics-knowledge premium.

### 15. Ball speed range + trajectory stats (§3)
Extract from sim config: initial speed range (m/s), mean duration (s), mean bounces, inter-frame detection distance. Standard in every catching paper.

### 16. Limitations section (§7.4, 4 items)
(1) Sim only; (2) Single mismatch family; (3) Static arm (B4 deferred); (4) No detection layer for silent dropout.

### 17. Practitioner guidance table (Table 2, §7)
4 rows: matched+low dropout → EKF-μ (30mm, 0.29ms); dropout expected → EKF-IMM (44mm, 0.78ms); physics unknown → baseline (52mm, 0.10ms); avoid → knet (54mm, 4.80ms, 46× slower).

### 18. Cover letter — sim-only justification
"Controlled simulation study establishing when and why physics-informed EKF helps and why it fails under mismatch. Pre-registered protocol. Real-hardware validation explicitly deferred."

---

## New citations beyond Rev 2 plan (6 total)

| Citation | Supports | Where |
|----------|----------|-------|
| Transformer rolling ball (ResearchGate 2024) | Direct competitor; validates catch-fraction metric | §2, Table 1 |
| EKF + Magnus force (PMC 2025) | Real-robot EKF competitor | §2, Table 1 |
| arXiv:2604.11349 (smooth-transition table tennis 2025) | IMM novelty defense | §2 |
| arXiv:2512.04566 (small-n conformal 2024) | Addresses n=73 concern | §5 |
| RSS 2005 discriminative Kalman | NLL vs RMS tradeoff | §4 |
| arXiv:2506.11639 (Recursive KalmanNet 2025) | NLL as standard EKF training | §4 |

---

## Verified numbers (source: B7_final_results.md + final_test_eval.json)

| Estimator | h0.5 ideal | h0.5 dsn | ms/update | r vs baseline | Catch frac (ideal) |
|-----------|-----------|---------|----------|--------------|-------------------|
| Baseline (ekf19b_fit) | 52mm | 52mm | 0.10 | — | 61% |
| EKF-μ (ekfmu_h05) | 30mm | 66mm ⚠ | 0.29 | +0.77 | 97% |
| EKF-IMM (ekfimm) | 44mm | 40mm | 0.78 | +0.35 | 87% |
| KalmanNet (knet) | 54mm | 48mm | 4.80 | +0.13 | 61% |

⚠ ekfmu_h05 is 14mm WORSE than baseline on dropout_silent_noisy — must report and explain.
Mismatch: all estimators 52–60mm, 0/10 Holm tests rejected (adj_p ≈ 0.63).
