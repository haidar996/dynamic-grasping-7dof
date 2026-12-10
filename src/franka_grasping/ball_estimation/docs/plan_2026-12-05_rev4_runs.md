# Plan Rev 4: run list, 2026-12-05 (extends Rev 3, docs/plan_2026-12-02_final_simulation_plan.md)
User rule: no "limitation" gaps from missing runs. Compute time is available. Every comparison is complete (3 seeds, both physics, all 5 core conditions).
Timing basis (measured): render 10.8 s/launch at 3 workers (500 = ~1.5 h); KalmanNet train ~2.5 h/cond; GRU 350 ~20 min, 1850 ~55 min; step_8d eval 52 + 30 min.
Each run gets checkpoints (resume after shutdown); the user OKs each batch.

| # | Run | Runs | Compute (wall, 3 parallel) |
|---|---|---|---|
| 1.3a | Add checkpoint/resume to the KalmanNet trainer + test | code | 0.5 h |
| 1.3b | KnNet matched s1,s2 x all_real/all_plane/dsn | 6 | 5 h |
| 1.3c | KnNet mismatch s1,s2 x 5 conds | 10 | 10 h |
| 1.3d | Re-eval step_8d matched + mismatch (all seeds) | 2 | 1.5 h |
| 1.2b | Render 1500 extra mismatch launches + GRU mismatch x1500 s0-2 | 1+3 | 4.5 + 1 h |
| 1.5 | Condition-agnostic tuning, both physics | 2 | 3 h |
| 2.1/2.3 | OKF state-MSE criterion, 5 conds x 2 physics | 10 | 5 h |
| 2.2 | Horizon sweep h 0.2/0.5/1.0/multi x ideal,all_real x 2 physics | 16 | 8 h |
| 2.4 | Learning curve 25..350 x EKF-mu, GRU, KnNet x 3 seeds | ~45 small | 8 h |
| 3.1 | Factor ablation: 5 single-factor datasets x 100 launches + eval | 5 | 2.5 h |
| 3.2 | Dose-response lambda 0.25/0.5/0.75 x 100 launches + eval | 3 | 2 h |
| 3.3/3.4 | Transfer arm + hindsight bound everywhere | eval | 3 h |
| 4 | EKF-2ph + physical IMM: build, tune 5 conds x 2 physics, dev eval | ~10 | 6 h |
| 5 | MuJoCo-native physics: build + 500 render + eval | 2 | 3 h |
| 6-8 | Intercept metric, conformal/ACI, sensor/timing (eval only) | evals | 6 h |
| 9 | Protocol v2 commit, fresh test 500 x 2 physics render + ONE eval | 3 | 6 h |
| 10 | Repo, Zenodo, figure/table scripts | none | (my work) |

Total compute ~ 75 h (+ ~40 h of code/writing). Calendar (about 6-8 h compute/day):
- Dec 5-9: 1.3 + 1.2b + 1.5 (Phase 1 complete)
- Dec 10-15: Phase 2
- Dec 16-21: Phase 3 + Phase 4
- Dec 22-27: Phases 5-8
- Dec 28-Jan 3: Phase 9 (final test, evaluated once)
- Jan 4-26: Phase 10 + writing; submit ~Jan 30 2027 (unchanged)
