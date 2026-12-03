# Committee-style pre-submission review — 2026-12-02

Final review before writing. Sources: frozen_protocol, B7, B3, B5, A1 results, publication plan + audit, paper_sections draft,
final-test JSON + per-launch error pickles (re-analysed today, read-only), 3 literature agents (application papers, method
papers, citation verification). **Nothing on disk was changed except this file and RESUME.md.**

**Verdict as the paper is currently planned (plan_2026-11-25): reject or major revision.** The data are good and honest;
the *framing, three statistics errors, and the novelty claims* are what would sink it. Most problems are fixable by
re-analysis and re-framing, plus one or two targeted experiments.

---

## A. FATAL as currently framed (must fix before writing)

### A1. All positive results are inverse-crime results
- Matched physics = the estimators' own equations (named in research_audit A1). EKF-μ's −22…−27 mm lives only there.
- On the independent (mismatch) physics, retrained: EKF-μ vs baseline is 0…3 mm; IMM is worse; nothing closes the
  hindsight gap (dev: hindsight constant-(μ,E) ≈ 35 mm vs baseline 52–54 mm → 15–20 mm of headroom unused).
- Reviewer: "The method works when the simulator *is* the model. That is not a contribution."
- Fix: make the *matched vs mismatch contrast* the paper (diagnostic/benchmark paper), not "EKF-μ is better".

### A2. "Catch fraction 97 % vs 61 %" is not a catch metric
- `step_6a_intercept_metric.py`: catch = launch-mean h0.5 error < 50 mm. No arm, no reach, no timing, no gripper.
- 50 mm sits right at the baseline's mean (52 mm) → the threshold maximises the contrast. A reviewer will find it.
- Lee et al., IEEE Access 2024 (real rolling-ball catching, transformer) report a *real* 73.3 % catch rate → our
  "97 %" invites a direct, unfavourable comparison.
- Fix: rename to "fraction of launches with h0.5 < τ" and show the curve over τ (10–100 mm), OR (better) run closed-loop
  intercept in sim with the teammate's planners (see C).

### A3. Three statistics errors in the primary endpoint
1. **Holm bug** (`step_5b_eval_final_test.py:74–83`): monotonicity loop runs backwards → every adj_p = max raw p.
   Correct values (statsmodels): matched still 10/10 rejected (adj_p 1e-69 … 0.043); **mismatch 5/10 rejected, not 0/10**.
   B7 F-X1/F-X2 and plan F3 ("0/10, adj_p ≈ 0.63") are wrong. Plan R4 "sidebar: all 0.043 is correct" must be deleted.
2. **Sidedness**: protocol §4 pre-registers *one-tailed*; code uses scipy's default two-sided Wilcoxon. Must be reported
   as a deviation, and both shown.
3. **Direction ignored**: "reject" was counted as support even when the estimator is *worse*:
   matched noise × IMM (+1.3 mm), matched dsn × EKF-μ (+13.7), mismatch ideal (+0.1, +0.5), mismatch dsn (+7.5, +5.4).
   With the pre-registered one-tailed test these are *not* rejections. Correct matched count: 8/10 in the expected direction.
- Also: r = 2·a_better_frac − 1 is a sign statistic, not the matched-pairs rank-biserial correlation. Recompute or rename.

### A4. Novelty claims do not survive the literature
| Our claim | Prior work that already has it |
|---|---|
| friction + wall-bounce EKF for planar ball | Liu et al. IROS 2021 (air-hockey puck EKF — *our own baseline*; not a rolling ball), RoboCup SSL ball models |
| friction coefficient in the EKF state | classic joint state-parameter EKF (vehicle tyre–road friction); Kandukuri 2023 (arXiv 2309.15703) |
| learn EKF noise by backprop / task loss instead of likelihood | Abbeel et al. RSS 2005; Haarnoja Backprop-KF 2016; Kloss et al. 2021; **Greenberg et al. NeurIPS 2023** ("optimise, don't estimate, the KF noise"); Achterhold et al. L4DC 2023 (gray-box EKF for table tennis) |
| slide/roll two-mode filter | RoboCup SSL (TIGERs two-phase ball model; B-Human multi-hypothesis KF); AiRLIHockey mode-switched KF (arXiv 2401.14964) |
| robot catching a rolling ball | Cigliano et al. IEEE TCST 2015; Lee et al. IEEE Access 2024 |
| misspecified friction model hurts prediction | RoboCup 2019 LuGre-friction ball-prediction paper (Springer 978-3-030-27544-0_32) |
| conformal intervals on ball forecasts | Rahmanian et al. arXiv 2312.03024 (ping-pong; found conformal over-conservative) |
- Still plausibly novel (say "to our knowledge"): (i) multi-step *forecast* loss vs NLL for tuning a filter, compared head-to-head
  on a forecasting task — **only after reading Abbeel 2005, Greenberg 2023 and Achterhold 2023 in full (pdftotext)**;
  (ii) a controlled matched-vs-mismatch benchmark of four estimator families with a hindsight bound; (iii) the transfer
  failure + criterion divergence mechanism (NLL q→0, NEES 662) under model error.

### A5. Citation list contains mis-described items (from earlier AI notes)
- arXiv:2604.11349 = Gossard, racket-rubber bounce learning (not "smooth-transition slide/roll") → drop.
- PMC12864981 = Wang, table-tennis robot, YOLOv3 + EKF + Magnus, Sci. Rep. 2026 (not 2025, not rolling) → cite only as 3-D flight.
- arXiv:2512.04566 = Sánchez-Domínguez et al., small-dataset conformal guarantees → usable.
- arXiv:2401.17185 = Xiao, Zaidi, Gombolay ICRA 2024, multi-camera tennis factor graph; no friction, no mismatch study.
  The local PDF `15_xiao_*` is actually arXiv:2409.16467 (different paper).
- "RSS 2016 batch-EKF" not found → drop; use Haarnoja 2016 / Jonschkowski RSS 2018 if needed.
- Liu 2021 is an **air-hockey puck** EKF (IROS 2021, arXiv 2107.06140), not rolling-ball interception. Describe it correctly.
- Rule: no citation enters the paper unless its PDF was opened with pdftotext.

---

## B. MAJOR (reviewers will ask; each can cost a revision round)

**B1. The "learned" part adds ~1–2 mm.** Final test, EKF-μ forecast-loss (h05) vs grid-tuned (same model):
matched −1.7 (n.s.), −2.1, −0.9, −1.1 mm, and **+10.4 mm worse on dsn**; mismatch +1.5, +0.5, −1.8, +2.4*, +4.1.
The gain comes from *friction augmentation*, not from gradient learning. The NLL-trained variant was **not** in the frozen
final test — the "forecast loss > NLL" finding rests only on the dev split (inspected many times).

**B2. Unfair main baseline.** ekf19b_fit uses one global friction constant while μ is drawn per launch over a 7.5× range
(0.2–1.5 m/s²). It is built to lose on matched data. The honest comparator for "learning" is ekfmu_grid; for
"adaptivity" add a per-launch least-squares (μ, E) fit on the observed prefix (cheap, no filter).

**B3. The IMM is mislabelled and its own predictions failed.**
- Matched physics has *no* slide→roll transition; the two "modes" are a two-level friction mixture (a coarse μ estimator).
- Under noise the tuner set μ_s = μ_r → IMM = single filter.
- Final test: IMM is 12–22 mm *worse* than ekfmu_grid on 4/5 matched conditions (pre-registered H-IMM2 refuted),
  and worse than ekfmu_grid on 5/5 mismatch conditions, which *do* have slide→roll (H-IMM1 refuted).
- Only real IMM win: silent dropout (−15 mm vs grid). Report the refutations; call it a "two-level friction IMM".

**B4. KalmanNet narrative contradicts the data.** On mismatch, KalmanNet is significantly *better* than the baseline in
5/5 conditions (−0.7…−6.9 mm, wins 67–78 % of launches) and is the best estimator on mismatch ideal (50.2 mm). On matched
dsn it beats the baseline by 17 mm. The plan's "avoid KalmanNet" is not supported. Also missing: a black-box sequence
forecaster (GRU/transformer) — expected after Lee 2024 — and multi-seed variance for KalmanNet on the final test.

**B5. Mismatch evaluation is incomplete for the claims made.**
- Final test has only the *retrain* arm. The practically important *transfer* arm (dev: EKF-μ 30–58 mm worse than baseline,
  "catastrophic") was never run on the frozen test.
- B7 F-X4 says the baseline kept "fixed matched-physics tuning"; in ARM=retrain the tuned files get the `_mismatch` suffix —
  **verify**; if the baseline was re-tuned, F-X4 is wrong.
- One hand-written mismatch family only (designed by us). Reviewer: "a third physics (MuJoCo native contact) or a
  mismatch dose–response would show generality."
- No hindsight bound on the final test (removed after a crash), so "headroom" exists only on dev.

**B6. Condition-specific tuning.** Every estimator (incl. IMM, 160 evals/condition) is tuned separately per sensor
condition → it "knows" the noise/dropout regime at deployment. State it, or add one condition-agnostic tuning.

**B7. Uncertainty claims are weak.** EKF-μ (h05) NIS 0.03–0.13, NEES ≪ 1 → its covariance is meaningless. Conformal
results (B5) are on the *dev* split (n_cal = 73, n_test = 73), not the frozen final test; the score is per-launch RMS
(one interval per launch, not per forecast), so it is not a usable per-step safety region. Report Beta-distribution coverage
bands (n = 73 → ±7 %) and do not claim guarantees.

**B8. Simulation only, static arm, 2-D.** For a robotics journal this is the most common rejection reason. The project is
called *dynamic grasping* and the teammate has three intercept planners, but no closed-loop catch is evaluated. (See C1.)

**B9. "Pre-registered" overclaims.** The protocol was written 2026-11-24 after weeks of dev experiments; no external registry;
the mismatch evaluation crashed (hindsight KeyError) and was re-run with an estimator removed. Call it a "frozen protocol
(git commit <hash>) written before the final-test renders", and list every deviation (sidedness, rerun, Holm fix).

---

## C. What would turn this into an accepted paper (ranked by value / hour)

| # | Action | Fixes | Cost |
|---|---|---|---|
| 1 | Fix Holm, one-tailed + two-tailed tables, signed results, real rank-biserial; rewrite B7 + plan F3 | A3 | ~2 h, no runs |
| 2 | Re-frame: "When does physics-informed adaptivity help ball forecasting? A matched vs mismatched benchmark". Contributions = benchmark + diagnosis (inverse crime, transfer failure, criterion divergence, hindsight gap), not a new method | A1, A4, B1 | writing |
| 3 | Replace "catch fraction" with an h0.5 < τ curve; **or** closed-loop intercept in sim with the teammate's planners for 4 estimators × matched/mismatch (static base, moving arm) | A2, B8 | 2 h / ~15–25 h |
| 4 | Run the transfer arm + hindsight bound on the frozen final test (eval only; report as a post-protocol addition) | B5 | ~3 h compute |
| 5 | Per-launch least-squares (μ, E) baseline + GRU forecaster baseline | B2, B4 | ~3 h / ~10 h |
| 6 | Read Abbeel 2005, Greenberg 2023, Achterhold 2023, Lee 2024, Cigliano 2015, Liu 2021 in full (pdftotext); rebuild related work + bib | A4, A5 | ~6 h |
| 7 | Optional but high impact: a slide→roll-aware EKF (two-phase deceleration, 5/7 rule) on mismatch — the hindsight gap says 15–20 mm is available; a positive result here gives the paper a method contribution | A1 | ~14 h |

Minor: 17/500 (matched) and 10/500 (mismatch) launches excluded from h0.5 — state why. Mismatch launch 422 has 1237
arm-contact chatter events after t = 6.95 s (ball pushed into the arm base by floor tilt) — physics artefact in 1 launch;
report bounce p90, not max. Camera scale bias 0.18 % (untraced). μ is a deceleration (m/s²), not a coefficient — rename α.
Timing is Python, single-core — say so.
