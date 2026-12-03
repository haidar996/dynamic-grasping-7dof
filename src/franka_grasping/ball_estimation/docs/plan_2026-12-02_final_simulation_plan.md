# Final simulation plan before writing — 2026-12-02 (Rev 3)

Scope: **ball_estimation only** (paper 1). The arm/grasping stack goes into paper 2 with the teammate later.
Input: `docs/committee_review_2026-12-02.md` (findings A1–A5, B1–B9).
Machine rules (memory): runs ≤ ~2 h each, ask before every launch, ≤ 3 workers, explain each step and get a decision.

## New paper framing (what all the work below serves)
**Working title:** *"When does physics-informed adaptivity help ball-trajectory forecasting? A controlled benchmark under
matched and mismatched physics"*

Contributions after this plan:
- **C1 Benchmark.** A matched/mismatched/third-physics benchmark for planar ball forecasting with a hindsight bound, eight
  estimator families, a fresh frozen test, and public code/data.
- **C2 Training-criterion study.** NLL vs one-step MSE (Greenberg-style) vs multi-step forecast loss, plus a horizon sweep.
  The claim: the criteria agree under exact physics and diverge under model error.
- **C3 Diagnosis.** Which mismatch factor breaks adaptive-friction filters (factor ablation + dose–response), the transfer
  failure, and the unused hindsight headroom.
- **C4 Method.** A slide→roll-aware EKF (two-phase, 5/7 rule, re-slide after bounce) that recovers part of the hindsight gap
  under realistic physics. This is the positive result the paper currently lacks.
- **C5 Task-level evaluation without an arm.** Intercept-point error at a reach boundary, with a tolerance taken from the
  Franka hand's geometry, plus coverage of per-forecast conformal regions under a physics shift.

Tiers: **[M]** must-have (a reviewer would reject without it), **[S]** should-have (avoids a revision round),
**[N]** nice-to-have (polish and extra checkboxes).

---

## Phase 0 — Corrections and hygiene (no simulation; ~5 h) [M]
| # | Task | Answers |
|---|---|---|
| 0.1 | Fix the Holm function in `step_5b`. Recompute only `_primary_endpoint_holm` in both JSONs (no reruns). Report one-tailed (pre-registered) and two-tailed results, signed, with real matched-pairs rank-biserial r. Rewrite B7 and plan F3. Unit test against statsmodels. | A3 |
| 0.2 | Check whether ekf19b_fit was re-tuned in ARM=retrain (`_mismatch` files). Fix B7 F-X4 if so. | B5 |
| 0.3 | List the excluded launches (17 matched / 10 mismatch) and why. Note launch 422 chatter (arm contact after 6.95 s; ball pushed into the base by tilt). Add a guard in the sim for future renders: stop when |v| < v_stop while in contact. | minor |
| 0.4 | Trace the 0.18 % camera scale bias (≈ 3 mm at 1.8 m), or bound it in text. | B7 / minor |
| 0.5 | Deviation log: two-sided vs one-sided test, the mismatch eval re-run after the hindsight crash, the Holm fix, and the frozen-protocol date. Goes into a "Protocol deviations" paragraph. | B9 |
| 0.6 | Rename μ → α (deceleration, m/s²) in code-facing docs and figures. | minor |

## Phase 1 — Fair and complete baselines (dev split only; ~20 h, runs ≤ 2 h each)
| # | Task | Tier | Runs | Answers |
|---|---|---|---|---|
| 1.1 | **Per-launch least-squares (α, E) fit.** Fit the physics model to the observed prefix (sliding window), then roll out. No filter, no learning. This is the obvious adaptive comparator. | M | eval only, ~30 min | B2 |
| 1.2 | **Black-box sequence forecaster.** Small GRU that outputs multi-horizon positions, with wall/arm geometry as input features. 3 seeds, trained on 350 train launches with augmentation. It answers Lee 2024 (transformer) in kind. | M | ~1.5 h per seed on CPU (3 separate runs) | B4, A4 |
| 1.3 | **KalmanNet: 3 seeds on every core condition** (seeds 1 and 2 exist for ideal and noise only). | S | ~1 h each | B4 |
| 1.4 | **CV-KF and constant-α physics rollout ("no filter").** Floor baselines, already in the code (fd, cvkf); just include them in the tables. | S | eval only | standard |
| 1.5 | **Condition-agnostic tuning.** Tune each estimator once on a mixture of the 5 core conditions; report it beside the per-condition tuning. | S | ~1.5 h | B6 |

## Phase 2 — Training-criterion study (C2) (dev; ~14 h) [M]
| # | Task | Runs |
|---|---|---|
| 2.1 | Add a **one-step state-MSE (OKF, Greenberg 2023)** criterion to the EKF-μ learner, beside NLL and h05. Same optimiser, same starts. | ~1.5 h per condition, core 5 → 3–4 runs |
| 2.2 | **Horizon sweep:** train with forecast losses h = 0.2, 0.5, 1.0 s and a multi-horizon average; evaluate all horizons → 4×4 train-h × eval-h matrix. Answers "overfit to 0.5 s". | ~1.5 h per h (ideal + all_real only) |
| 2.3 | Run each criterion on matched **and** mismatch (retrain), and record NIS/NEES. Hypothesis to freeze *before* running: the criteria agree within 2 mm under matched physics and diverge by more than 5 mm under mismatch. | as above |
| 2.4 | **Learning-curve:** train EKF-μ(h05), GRU and KalmanNet on 25 / 50 / 100 / 200 / 350 launches. Gray-box data efficiency is a classic reviewer request and a likely strength for us. | ~2 h total, split |

## Phase 3 — Diagnosis of mismatch (C3) (new renders; ~16 h) [M]
The mismatch physics is modular (`arena_sim.py`: slip0, a₀(1+kv), e(v), μ_w, tilt), so each factor can be switched alone.
| # | Task | Runs |
|---|---|---|
| 3.1 | **Factor ablation:** 5 datasets, each = matched physics + ONE mismatch factor (slide→roll slip, speed-dependent rolling resistance, speed-dependent restitution, wall Coulomb friction, floor tilt). 100 launches each (dev seeds), ideal + noise conditions. Result: which factor kills EKF-μ / IMM. | render 5×100 ≈ 90 min (1 run) + eval ~1 h |
| 3.2 | **Dose–response:** interpolate λ ∈ {0, 0.25, 0.5, 0.75, 1} from matched to full mismatch (scale every factor by λ). 100 launches per level. Figure: h0.5 vs λ for every estimator plus the hindsight bound. This is the key figure of the paper. | render ≈ 90 min + eval ~1 h |
| 3.3 | **Transfer arm** in the main tables (matched-tuned → mismatch), not only retrain. | eval only |
| 3.4 | **Hindsight bound on every dataset** (fix the dev-index KeyError: compute hindsight for the final-test launches). | ~1 h per physics |

## Phase 4 — The positive method: slide→roll-aware EKF (C4) (dev; ~16 h) [M]
| # | Task |
|---|---|
| 4.1 | **EKF-2ph:** state (x, y, vx, vy, s), where s = slip speed or phase. Deterministic two-phase law: sliding decel μ_s g with slip decay (7/2)μ_s g, then rolling a₀(1 + k v). **A bounce resets to sliding** (wall Coulomb impulse). Learned or tuned parameters: μ_s, a₀, k, e₀, β, noise. Criterion = the winner of Phase 2. |
| 4.2 | **Physical IMM:** modes = slide / roll *with* the bounce-triggered roll→slide switch. This replaces the current two-level-friction "IMM", which is kept as an ablation under its honest name. |
| 4.3 | Freeze the hypothesis before running: EKF-2ph closes ≥ 30 % of the hindsight gap on mismatch dev and is ≤ 2 mm worse than EKF-μ on matched. |
| 4.4 | Pre-declare the outcome: if it fails, it is reported as a negative result. The ablation of 3.1 then still explains why. |

## Phase 5 — Third physics: MuJoCo native contact (eval-only) [S] (~8 h + 1 render)
| # | Task |
|---|---|
| 5.1 | Build a scene variant where the ball is a free body. MuJoCo contact handles rolling, sliding and bounces with condim 6, floor friction, torsional/rolling friction and solref-based restitution. The physics is written by MuJoCo, not by us, which answers "you designed your own mismatch". |
| 5.2 | Check: 11 realism checks (as step_0c): planar motion, no bouncing off the floor, stopping distance in range. |
| 5.3 | Render 500 launches with a NEW seed, used as a test only (never tuned on). Estimators are evaluated with their *mismatch-retrain* parameters, i.e. transfer from our mismatch family to MuJoCo physics. |

## Phase 6 — Task-level metrics without an arm (C5) [M] (~8 h, eval only)
| # | Task |
|---|---|
| 6.1 | **Intercept-point error:** define the reach boundary as a circle R = 0.80 m around the arm base (Franka reach 0.855 m minus margin). For every launch that enters it, at decision lead times L = 0.2 / 0.4 / 0.6 s before entry: the error in the predicted entry point (mm) and entry time (ms). |
| 6.2 | **Tolerance from hardware, fixed before looking:** Franka hand opening 80 mm, ball Ø 60 mm → lateral tolerance ±10 mm; a timing tolerance from the ball speed. "Graspable forecast" = both within tolerance. This replaces "catch fraction", and the old metric is dropped. |
| 6.3 | **Threshold curves:** fraction of launches with h-error < τ for τ = 5…100 mm (no single cherry-picked τ). |
| 6.4 | **Stratified results:** by speed tercile, by number of bounces (0 / 1–2 / ≥ 3), and by "arm-box bounce yes/no". Add failure-case figures (3 worst launches per estimator). |
| 6.5 | Horizon curves 0.1–1.5 s for all estimators (one figure). |

## Phase 7 — Uncertainty that a planner can use [S] (~8 h, eval only)
| # | Task |
|---|---|
| 7.1 | **Per-forecast conformal radii** per horizon (score = forecast error of each prediction, not per-launch RMS), calibrated on val and tested on the frozen test. Report Beta-distribution coverage bands (n_cal stated). |
| 7.2 | **Shift experiment:** calibrate on matched, test on mismatch → coverage drops; ACI (Gibbs & Candès) recovers. This is a strong, simple figure. |
| 7.3 | NIS/NEES table for all filters. State plainly that h05-trained covariances are not calibrated (NIS ≪ 2), which is why conformal is needed. |
| 7.4 | Compare with Rahmanian et al. 2023 (conformal too conservative for ping-pong): report the interval width and the coverage. |

## Phase 8 — Sensor and timing realism [N] (~6 h, mostly offline)
| # | Task |
|---|---|
| 8.1 | Camera **extrinsic calibration error** (tilt 0.5°, height ±1 cm) as a new offline condition. |
| 8.2 | **Frame rate**: 30 Hz by subsampling the 60 Hz data (free); report the effect. |
| 8.3 | **Latency mismatch**: delay 40 ms that the estimator does not know vs one that it compensates. |
| 8.4 | Timing table: Python single-core ms/update, stated as such; one line on expected C++ speedup (no claim). |

## Phase 9 — Fresh frozen final test v2 [M] (~4 h + 3 renders)
| # | Task |
|---|---|
| 9.1 | **Protocol v2** (git-committed before any render): every estimator from Phases 1–5, primary endpoints (pre-declared, one-tailed with direction, Holm), secondary metrics, the deviation rules. |
| 9.2 | **Fresh seed**, 500 launches × {matched, mismatch} (≈ 90 min each, two separate runs). MuJoCo-native is 5.3. |
| 9.3 | Evaluate ONCE. Test-1 (seed 20261101) results are also reported, labelled "development-frozen test 1". Two independent tests agreeing is a strong reproducibility argument. |

## Phase 10 — Reproducibility and the package journals like [M] (~6 h)
| # | Task |
|---|---|
| 10.1 | Public repo (GitHub + Zenodo DOI): code, frozen params, protocol v1/v2, scripts that regenerate every table and figure. MDPI requires a Data Availability Statement. |
| 10.2 | Dataset release: the raw 60 Hz launches (24 MB per 500) on Zenodo. |
| 10.3 | `make_all_figures.py` and `make_all_tables.py`, plus one README "reproduce in 3 commands". |
| 10.4 | Related-work rebuild: read in full with pdftotext Liu 2021, Abbeel 2005, Greenberg 2023, Achterhold 2023, Kloss 2021, Lee 2024, Cigliano 2015, Jankowski 2024, the RoboCup LuGre paper, Rahmanian 2023, Xiao 2024, Sánchez-Domínguez 2025. Build Table 1 (setting / model / learning / mismatch tested / real or sim). |

---

## Order, time, and run count
| Week | Dates | Work | Compute runs (each ≤ 2 h, asked first) |
|---|---|---|---|
| 1 | Dec 2–8 | Phase 0; 1.1, 1.4; start 1.2 (GRU); 3.3, 3.4; 10.4 reading | ~4 |
| 2 | Dec 9–15 | 1.2, 1.3, 1.5; Phase 2 (2.1–2.3) | ~8 |
| 3 | Dec 16–22 | Phase 3 renders + evals; Phase 4 build + dev eval; 2.4 | ~6 |
| 4 | Dec 23–29 | Phase 5 (MuJoCo native); Phase 6; Phase 7 | ~4 |
| 5 | Dec 30–Jan 5 | Phase 8 (optional); protocol v2; Phase 9 renders + single eval | ~3 |
| 6–8 | Jan 6–26 | Phase 10 + writing (sections in order §3→§6→§4→§2→§1/abstract) | 0 |
| — | ~Jan 30 2027 | Submit (Robotics MDPI; backups: Sensors, JIRS) | |

Total ≈ 110–125 h of work, ~25 compute runs. **Minimum viable set** if time runs short: Phase 0, 1.1, 1.2, 2.1–2.3, 3.1–3.4, 4,
6.1–6.3, 7.1–7.2, 9, 10.1, 10.4 (≈ 80 h). It drops 1.3, 1.5, 2.4, 5, 6.4–6.5, 7.3–7.4, 8.

## Decision points for the user (each before its phase starts)
1. Phase 0.1: OK to change `step_5b` and recompute only the Holm block (no reruns)?
2. GRU size and input features (1.2).
3. Which Phase 2 criterion becomes the default for EKF-2ph (decided by data, but confirm the rule).
4. Reach radius R and tolerances (6.1–6.2), fixed before any result is computed.
5. Whether to do Phase 5 (MuJoCo native) or spend the time on paper writing.
6. Primary endpoints of protocol v2.
