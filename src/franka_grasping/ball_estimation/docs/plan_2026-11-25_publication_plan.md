> **SUPERSEDED 2026-12-02** by docs/plan_2026-12-02_final_simulation_plan.md. R4 "Holm sidebar" was WRONG (code bug, fixed in step_7a); F1/F3 counts are wrong (matched 9/10, mismatch 2/10 one-tailed).

# Publication Plan — 2026-11-25 (Rev 2, deep review)

Target: Q2 JCR journal · ~7 weeks to submission · ~60–65 h total work

---

## Target journal

**Primary: Robotics (MDPI)** — Q2 JCR, Q1 CiteScore 7.7, CHF 1,800 APC, 2–3 week first decision  
Backup 1: Sensors (MDPI) — Q2, CHF 2,600, 18-day first decision  
Backup 2: Journal of Intelligent & Robotic Systems (Springer) — Q2, free hybrid, 4–8 weeks  

**Journal status (confirmed 2026-06):** JCR Q2, CiteScore 7.7 (ranked 13/160 Control & Optimization = Q1 Scopus). Trending upward. Simulation-only studies are not excluded; justify in cover letter.

---

## Reorganized contributions: 4 findings (not 7)

Reviewers reject papers that claim too many equal-weight contributions. Reorganize to 4 clear findings with supporting evidence:

| # | Finding | Evidence | Effect |
|---|---------|----------|--------|
| **F1** | Friction augmentation in EKF state gives large, statistically robust improvements under matched physics | 10/10 Holm-rejected (adj_p=0.043); ekfmu_h05: −22 to −27 mm on 4/5 conds; catch fraction 87–97% vs 37–61% baseline | r=+0.77 (large) |
| **F2** | Slide↔roll IMM helps on dropout (−12 mm); forecast loss > NLL under undetected dropout | B3: ideal** + dsn*; NLL collapse (NEES 7→662 on dsn); timing ~0.78 ms/update | r=+0.35 (medium) |
| **F3** | Learned advantage collapses completely under mismatch — mechanism is mode confusion (m_roll→0.97); baseline is equally robust | 0/10 Holm-rejected (adj_p≈0.63); IMM: all flat tunings, m_roll stuck at 0.97 | null result, clearly explained |
| **F4** | Conformal coverage valid at h0.5/h1.0; dropout_silent_noisy requires detection (q=641 mm); KalmanNet provides no h0.5 benefit despite 46× cost | B5 coverage tables; knet r≈+0.13 (negligible); knet 4.8 ms/update vs 0.10 ms baseline | null + diagnostic |

**Sensor ablation (C5 from old plan)** → becomes a subsection, not a main finding. Ray-plane beats depth by ~10 mm; this is a practical guidance result, not a novel contribution.

---

## Critical reviewer concerns — with fixes

### R1 (HIGH): "Simulation-only — no real-world validation"

**Risk**: Robotics reviewer rejects on grounds of ecological validity.

**Fix required (must write, not just note):**
- §3 add 1 paragraph: "sim-to-real gap" — which assumptions break first (ball detection latency, timing jitter, 3D spin not modeled)
- §7 add 1 paragraph: quantify 2D projection vs 3D physics — the 2D model is an established simplification (cite Reist & D'Andrea 2012, Acosta et al.)
- Limitations section: (1) sim-only, (2) single mismatch family, (3) static arm (B4 deferred), (4) no detection layer for dsn
- Cover letter: position as "controlled simulation study establishing when physics-informed EKF helps and why it fails under mismatch — real-hardware validation is explicitly deferred to future work"
- Cite: arXiv:2409.16467 (learned dynamics, spin, real robot) as an example of what real-hardware adds — position your work as the analytical foundation for such systems

### R2 (HIGH): "Matched-physics gains are on an idealized scenario"

**Risk**: Reviewer says "learned friction only works in a perfect simulator."

**Fix required:**
- Reframe F1 and F3 as a unified story: **matched = upper bound, mismatch = practical scenario**. The main message is NOT "friction augmentation is great" but "here is precisely when and why friction augmentation helps vs fails."
- Abstract must mention both results in the first 3 sentences
- §6 structure: matched results FIRST (establish the ceiling), mismatch results SECOND (show the floor), then §7 discussion explains the gap
- The mismatch analysis (F3) should be presented as the most practically useful finding

### R3 (MEDIUM): "Relationship to arXiv:2401.17185 is unclear"

**Risk**: This paper (factor-graph EKF with spin as hidden state for tennis ball) is the closest method paper. If a reviewer finds it and your paper doesn't address it, that's a rejection.

**Fix required:**
- Add a dedicated 3-sentence paragraph in §2 Related Work differentiating from arXiv:2401.17185:
  - They: factor graph, 3D spin estimation, tennis (airborne projectile)
  - You: 2D EKF, friction coefficient (not spin), rolling ball on surface, IMM for slide/roll transition
  - Different problem (rolling vs airborne), different state (μ vs spin), different method (sequential EKF vs factor graph)
- Also address arXiv:2409.16467 (learned dynamics for ball with spin): their method is learned + real hardware; yours is physics-model + analytical

### R4 (MEDIUM): "Holm monotonicity looks like a bug (all adj_p = 0.043)"

**Risk**: Any reviewer who understands statistics will flag this.

**Fix required:**
- Add sidebar box in §5 (Statistics): "Holm adjusted p-values: all 10 = 0.043 is correct. With 10 tests sorted ascending, the weakest raw p (noise × ekfimm, p=4.3e-02) gives adj_p = 1 × 4.3e-02 = 0.043. Holm's monotonicity requirement then propagates this upward bound to all tests with smaller raw p. The monotonicity bound reflects the weakest evidence in the family, not the evidence for each individual test."
- Add actual raw p-values alongside adj_p in the results table so the reader can see the range (from 2e-70 to 4.3e-02)

### R5 (MEDIUM): "Conformal sample size (n=73) is too small"

**Risk**: Reviewer notes that n=73 gives ±6% uncertainty on coverage estimates (binomial CI).

**Fix required:**
- Acknowledge in §5: "With n=73 calibration samples, the 95% binomial CI on a 90% coverage estimate is [82%, 95%]. Our reported coverages near the boundary should be interpreted with this uncertainty."
- For the paper table, add ± symbol to coverage estimates, or note the CI explicitly
- This is HONEST statistics, not a weakness — it strengthens the paper

### R6 (MEDIUM): "IMM 'first for rolling ball' — verify this claim"

**Risk**: Prior work may exist. If the claim is wrong, it destroys credibility.

**Fix required:**
- Soften to "to the best of our knowledge, this is the first application of a slide/roll IMM to predict rolling ball trajectories for robotic interception"
- Do a targeted literature search on "switching Kalman filter rolling ball" and "IMM ball trajectory" before submission
- If a prior paper is found, reframe as "we demonstrate IMM for a different ball dynamics context"

### R7 (LOW): "Effect sizes missing"

**Fix required (easy):**
- Add rank-biserial correlation r alongside each Wilcoxon test: r = 2 × (a_better_frac) − 1
- From existing data: ekfmu_h05 ideal: r = +0.77 (large), ekfimm ideal: r = +0.35 (medium), knet ideal: r = +0.13 (negligible)
- Include in results table as an extra column; standard for 2026 methodology papers

### R8 (LOW): "Comparison table vs prior methods missing"

**Fix required:**
- Add Table 1 (before results): Prior Method | Year | Setting | Metric | Error | Real/Sim
  - Constant-velocity (ours): 52 mm h0.5, sim
  - EKF-μ (ours): 30 mm h0.5, sim
  - Factor-graph EKF (arXiv:2401.17185): tennis, 3D, different metric
  - Transformer (Lee et al. 2024): rolling ball, real robot, different metric
  - IAE-AKF (arXiv:2512.01108): projectile, 3D, different metric
- Acknowledge metric heterogeneity; direct comparison is not possible but qualitative context is provided

---

## What to add before writing (updated)

### Required (paper incomplete without)
1. **μ̂(t) convergence figure** — ekfmu_h05 friction estimate over time for 3–4 launches, matched vs mismatch. Shows WHY F1 wins matched and WHY F3 fails mismatch in one figure. ~5h code+plot. **This is the most important figure.**
2. **m_roll(t) mode confusion figure** — IMM mode probability, matched vs mismatch. Shows m_roll→0.97 immediately on mismatch. ~2h. **Second most important figure.**
3. **System setup diagram** — arena, camera (480×480, 49° FOV), ball, arm geometry. ~2h.
4. **Effect sizes** — Add rank-biserial r column to results tables. ~1h (already computed above).
5. **Comparison table** — Table 1 with prior methods. ~2h (needs literature reading).
6. ~~Catch/intercept metric~~ — **DONE** (outputs/intercept_metric.json, figures/intercept_metric.pdf)

### Recommended (high ROI, do before writing §6)
7. **Mismatch sensitivity paragraph** — Write 1 paragraph characterizing the mismatch magnitude: how different is μ_actual vs μ_assumed in each mismatch condition? Addresses R2 without new experiments. ~1h.
8. **Timing table** — ms_per_update from existing data: baseline=0.10, ekfmu_h05=0.29, ekfimm=0.78, knet=4.80 ms. Add to results table. ~30 min.
9. **Conformal CI note** — Add binomial CI to coverage tables. ~1h.

### Not needed for Q2
- B4 MuJoCo contacts → future work
- Real robot validation → explicitly deferred, justified in cover letter
- Domain randomization baseline → not blocking
- Additional mismatch families → future work (note in §7)

---

## New papers to cite (updated, 7 total)

1. **arXiv:2401.17185** — Factor-graph EKF with spin as hidden state for tennis ball prediction (closest method paper; must differentiate explicitly)
2. **arXiv:2411.16930** — KalmanNet outperformed by IMM on radar (Mehrfard et al., validates F4)
3. **arXiv:2409.08249** — Local conformal calibration; marginal coverage limited in robotics (validates dropout finding)
4. **arXiv:2512.01108** — Think Fast: IAE-AKF for real-time projectile interception (competitor)
5. **Lee, Oh, Moon, IEEE Access 2024** — Transformer for rolling ball catching (black-box baseline)
6. **arXiv:2409.16467** *(NEW)* — Learned dynamics for ball with spin (real hardware; contrast: their learned approach vs our physics-model approach)
7. **Reist & D'Andrea 2012** *(need to verify)* — 2D ball dynamics model on table (justifies 2D simplification)

---

## Updated paper structure

| § | Title | Pages | Key content |
|---|-------|-------|-------------|
| 1 | Introduction | 1.5 | Hook: catch fraction 97% vs 61%; 4 findings; sim-to-real context |
| 2 | Related Work | 2.0 | Table 1 (prior methods); explicit differentiation from arXiv:2401.17185 |
| 3 | Problem Setup & Physics | 1.5 | Arena, 2D physics (justify sim), sensor model (ray-plane ablation here) |
| 4 | Estimator Family | 2.0 | ekf19b_fit, ekfmu_h05, ekfimm, knet; timing table |
| 5 | Protocol & Statistics | 1.0 | Pre-registration (seed 20261101); Holm sidebar; conformal CI note |
| 6 | Results | 5–6 | Fig 2: μ̂(t) matched vs mismatch; Fig 3: m_roll(t); Fig 4: h0.5 bar chart + effect sizes; Fig 5: catch fraction; Fig 6: conformal coverage |
| 7 | Discussion | 1.5 | When to use each estimator (Table 2); sim-to-real gap; mismatch sensitivity; limitations |
| 8 | Conclusion | 0.5 | 4 findings; practitioner guidance |

Target total: 16–19 pages + references.

**Key framing change from Rev 1:** Abstract leads with matched result (97% catch fraction) then immediately says "this advantage collapses entirely under physics mismatch (0/10 tests)." The dual result is the story.

---

## Week-by-week timeline (updated)

| Week | Dates | Work | Hours |
|------|-------|------|-------|
| 1 | Nov 25–Dec 1 | μ̂(t) figure + m_roll(t) figure + system diagram | 9h |
| 2 | Dec 2–8 | Comparison table (R8) + effect sizes (R7) + §1 + §2 | 8h |
| 3 | Dec 9–15 | §3 + §4 + §5 (with Holm sidebar + conformal CI note) | 8h |
| 4 | Dec 16–22 | §6 (all figures in place) + §7 + §8 | 10h |
| 5 | Dec 23–29 | Full revision pass; address all Rx items; MDPI LaTeX template | 8h |
| 6 | Dec 30–Jan 5 | Cover letter (justify sim-only); final checks; submit | 4h |

Expected first decision: late January 2027.

**Total remaining work: ~47h writing + 9h figures = ~56h**

---

## Writing notes (updated)

- Rename μ → α (m/s²) throughout; explain α = μ_k × g for sliding
- Lead abstract with catch-fraction numbers (97% vs 61%), not "we propose an EKF"
- Holm monotonicity: add sidebar explaining why all adj_p = 0.043 is correct
- Conformal dropout: 641 mm radius = detection problem, not filter failure — say this clearly
- Timing: knet is 46× slower than baseline (4.8 vs 0.10 ms/update) — add to limitations of knet discussion
- Effect sizes: r=+0.77 (ekfmu_h05, large), r=+0.35 (ekfimm, medium), r=+0.13 (knet, negligible)
- Mismatch framing: "matched physics establishes the upper bound on achievable performance; mismatch analysis reveals where and why this bound degrades"
- Practitioner Table 2: use ekfmu_h05 if matched+low dropout; ekfimm if silent dropout expected; fixed baseline if physics unknown or under mismatch

---

## Compute status (complete as of 2026-11-25)

All simulation compute is DONE:
- NLL retrains: ideal, all_real, all_plane, dropout_silent_noisy, noise ✓
- knet seeds 0,1,2 for ideal ✓ (best val h0.5: 52mm, 47.0mm, 46.6mm)
- knet seeds 0,1,2 for noise ✓ (best val h0.5: 52.2mm, 52.4mm, 52.4mm — very consistent)
- Intercept metric ✓ (outputs/intercept_metric.json)

No further compute runs needed.
