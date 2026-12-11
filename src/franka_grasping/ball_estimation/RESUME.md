# RESUME — ball estimation project

## Status: B7 COMPLETE (2026-11-25 ~02:00)

All simulation compute is DONE. Only paper writing (B8) remains.

---

## What is done

| Step | Description | Output | Status |
|------|-------------|--------|--------|
| B0 | Dataset split, camera lock | split_500.json, camera params | done |
| B1 | ekf_mu matched + mismatch evals | ekf_mu_eval_errors.pkl.gz | done |
| B2 | knet training | models/knet_*.pt | done |
| B3 | EKF-IMM matched + mismatch evals | ekf_imm_eval_errors.pkl.gz | done |
| B5 | Conformal coverage analysis | outputs/conformal_coverage.json | done |
| B6 | Freeze protocol + final test renders | docs/frozen_protocol.md, outputs/final_test/, outputs/final_test_mismatch/ | done |
| B7 | Final eval matched + mismatch | outputs/final_test_eval.json, outputs/final_test_eval_mismatch_retrain.json | done |

B4 (Physics C simulator) deferred — requires ~20 h to build new MuJoCo contacts physics.

---

## Key results (read docs/ for full tables)

### Matched physics — primary endpoint: 10/10 Holm-rejected (adj_p = 0.043)
- ekfmu_h05: −22 to −27 mm vs baseline on 4/5 core (p~2e-70); WORSE on dropout (+13.7 mm)
- ekfimm: −8 to −12 mm on 4/5 core; BEST on dropout (−12.2 mm)
- knet: not significant on 4/5; best now_pos on dropout (17.7 mm)

### Mismatch physics — primary endpoint: 0/10 Holm-rejected
- Learned-friction advantage collapses entirely under physics mismatch
- Retraining insufficient; baseline (ekf19b_fit) is equally robust

---

## Files
- `docs/B3_imm_results.md` — IMM matched + mismatch results
- `docs/B5_conformal_results.md` — conformal coverage analysis
- `docs/B7_final_results.md` — FINAL results (matched + mismatch tables, Holm)
- `docs/frozen_protocol.md` — B6 freeze (pre-registered protocol)
- `outputs/final_test_eval.json` — matched final test (all 11 conds + Holm)
- `outputs/final_test_eval_mismatch_retrain.json` — mismatch final test (5 CORE conds + Holm)
- `outputs/conformal_coverage.json` — B5 conformal results

---

## Compute complete (2026-11-25)

All simulation compute done. knet seeds 1+2 for ideal and noise complete.

Intercept metric done: `outputs/intercept_metric.json`, figure: `figures/intercept_metric.pdf`
- Matched: EKF-μ 87–97% catch fraction; baseline 37–61%
- Mismatch: all estimators 44–81%, no clear winner

## Next session: B8 paper writing

**Read first (in order):**
1. `docs/plan_2026-11-25_publication_plan.md` — Rev 2 plan (8 reviewer concerns, 4 findings, timeline)
2. `docs/publication_audit_2026-11-25.md` — FULL publication audit (18 items, 4 tiers) — read this before writing anything

---

## Publication audit (2026-11-25) — 18 items in 4 tiers

Deep committee-style review + 2 literature research agents found these gaps beyond Rev 2 plan:

### NEW gaps not in Rev 2 plan (do first):
1. **Reproducibility statement** — 1 sentence "code/data available on request" — IEEE RAS checklist item
2. **Transformer for rolling-ball catching** (ResearchGate 2024, ID 383835819) — MUST cite + differentiate
3. **EKF + Magnus force** (PMC 2025, ID 12864981) — real-robot EKF competitor — cite in Table 1
4. **arXiv:2604.11349** — smooth-transition table-tennis (2025) — cite to defend IMM novelty
5. **arXiv:2512.04566** — small-n conformal corrections — cite to address n=73 reviewer concern
6. **RSS 2005 + 2016 batch-EKF** — NLL vs forecast-loss citations (C2 is NOVEL — no prior comparison found)
7. **Ball speed range + trajectory stats** — standard in every catching paper; extract from sim config
8. **Sensor ablation framing** — rename ray-plane vs depth comparison as "Ablation: sensor model"

### Still needed from Rev 2 plan:
- T1: μ̂(t) convergence figure (~5h) — FIRST
- T2: m_roll(t) mode confusion figure (~2h)
- T2: System setup diagram (~2h)
- T2: Effect sizes r column in results table (r=+0.77/+0.35/+0.13 — verified from JSON)
- T2: Holm sidebar (all adj_p=0.043 — weakest test: noise×ekfimm, raw p=4.3e-02)
- T2: Sim-to-real gap paragraph (5 specific points)
- T2: Soften IMM claim to "to our knowledge"
- T2: Differentiate from arXiv:2401.17185 (factor-graph tennis)

### Verified numbers (use these in paper, source: B7_final_results.md):
| Estimator    | h0.5 ideal | h0.5 dsn | ms/update | r vs baseline | Catch frac |
|-------------|-----------|---------|----------|--------------|-----------|
| Baseline     | 52mm      | 52mm    | 0.10     | —            | 61%        |
| EKF-μ        | 30mm      | 66mm ⚠  | 0.29     | +0.77        | 97%        |
| EKF-IMM      | 44mm      | 40mm    | 0.78     | +0.35        | 87%        |
| KalmanNet    | 54mm      | 48mm    | 4.80     | +0.13        | 61%        |

⚠ ekfmu_h05 is 14mm WORSE than baseline on dropout_silent_noisy — must report.

Acceptance probability: ~80% if T1+T2 all done. Main residual risk: real hardware (~15%).

---

## Figures priority order:
1. μ̂(t) convergence — matched vs mismatch, 3–4 launches, show convergence time + mismatch drift
2. m_roll(t) mode confusion — matched (smooth transition) vs mismatch (immediate spike to 0.97)
3. System setup diagram — arena, camera, arm box, one trajectory

Start by reading docs/B7_final_results.md, docs/B3_imm_results.md, docs/B5_conformal_results.md.

- 2026-12-01: R2 (m_roll mode-confusion fig) found ALREADY DONE 2026-11-28: figures/imm_mode_confusion.{pdf,png}, outputs/imm_mode_diagnostic.{json,npz}. Remaining: R1 mu-hat fig, R3 setup diagram, W1-W4 writing.
- 2026-12-01: R1 DONE: experiments/step_6c_mu_convergence.py (67 s, 4 workers) -> figures/mu_convergence.{pdf,png}, outputs/mu_convergence.{json,npz}. Matched: median |mu_hat-mu|/mu 37%@0.1s, 7.8%@0.25s, 4.5%@0.5s, 1.4%@2s; median t to <=10% = 0.20 s; 95.6% reach. Mismatch: no true mu (different friction model) -> plot mu_hat spread: median 0.47->0.53, p10-90 widens 0.45-0.49 @0.1s to 0.44-0.71 @1s (drift). Remaining: R3, W1-W4.
- 2026-12-01: R3+W1-W4 drafted -> docs/paper_sections_R3_W1-W4.md, figures/system_setup.{pdf,png}, outputs/launch_stats.json (step_6d). Open: [VERIFY] items (Holm adj_p, 6 bib entries, 2401.17185 diff, mismatch 1244-bounce chatter). No runs remain.
- 2026-12-02: FINAL COMMITTEE REVIEW done -> docs/committee_review_2026-12-02.md (read it before writing). Key: (1) Holm bug in step_5b:74 -> mismatch is 5/10 rejected, not 0/10; protocol was one-tailed, code two-sided; "worse" results were counted as rejections. (2) "catch fraction" = h0.5<50 mm threshold, not a catch. (3) Novelty mostly pre-empted (Liu 2021 air hockey, RoboCup, Abbeel 2005, Greenberg 2023, Achterhold 2023, Lee 2024, Cigliano 2015). (4) h05 vs grid only 1-2 mm; IMM refuted H-IMM1/2; knet beats baseline 5/5 on mismatch. (5) 3 cited IDs mis-described. No files changed except docs. WAITING: user decisions on fix Holm + reframe + which of actions C3-C7.
- 2026-12-02: User: paper 1 = ball_estimation ONLY (grasping stack = paper 2 later with teammate); "open to any simulation that gets it published". Wrote docs/plan_2026-12-02_final_simulation_plan.md (Rev 3): Phases 0-10, ~110-125 h, ~25 runs, submit ~Jan 30 2027. New framing = benchmark + criterion study + mismatch diagnosis + slide->roll EKF-2ph + arm-free intercept metric. NEXT: Phase 0.1 (Holm fix) awaiting user OK.
- 2026-12-02 Phase 0.1 DONE: Holm fixed in step_5b; experiments/step_7a_fix_primary_endpoint.py recomputed both JSONs (old block kept as _primary_endpoint_holm_v1_buggy; backups in session scratchpad). One-tailed (pre-registered): matched 9/10, mismatch 2/10. Two-tailed: 10/10, 5/10 (4 of 5 = worse). Wilcoxon != mean: matched dsn ekfmu r_rb +0.27 but mean +13.7 mm -> report mean-diff CI too. B7 + old plan annotated. Phase 0.2 DONE: retrain arm re-tunes baseline -> B7 F-X4 wrong (noted). NEXT: Phase 0.3-0.6 then Phase 1.1 (per-launch LS fit baseline).
- 2026-12-02 Phase 0.3-0.6 DONE -> docs/protocol_deviations_and_hygiene.md (exclusions = slow launches v0<=0.3 stopping <0.5 s; chatter 1 launch; scale bias <=2.2 mm; deviations 1-6; mu->alpha). NEXT: Phase 1.1 LS-fit baseline design -> user OK -> run.
- 2026-12-03: Phase 1.1 approved. Sonnet agent writing experiments/step_8a_lsfit_baseline.py (5-launch test only). NEXT: review test -> ask user before full run.
- 2026-12-03: step_8a written + smoke-tested (n=3 eval: ideal lsfit 1.5 vs ekf19b 18 mm; all_real 42 vs 27). Too slow (~9 s/launch noisy). Proposed: lazy fit on forecast() only (~6x faster), then val W-selection. Awaiting user OK.
- 2026-12-03: perf mode: lsfit 2.6 s/launch all_real (was ~9). Full 5 conds x 500 ~30-40 min/split on 3 workers.
- 2026-12-03 Phase 1.1 debugging (val split only, env knobs in step_8a): lazy fit 26x faster, same result. Fixes: geometry wall/box reset (LS_GEOM=1, LS_MARGIN), angle reset off (false triggers under noise), N_MIN=10, MAP prior on alpha (LS_SIGA). Val h0.5 (W=0.5, margin 0.10): lsfit beats ekf19b on ideal/noise (-14..-20 mm), loses on noise_real/all_real (+23..+36 mm). The model-crossing reset made things worse and was abandoned. Open: n drops 73->71 with larger margin (check NaN forecasts). NEXT: user decides whether to keep tuning or freeze + run.
- 2026-12-03 Phase 1.1 DONE (option A, frozen): docs/P1.1_lsfit_results.md. lsfit ~ EKF-mu on matched, no gain on mismatch, fails on all_real. NEXT: Phase 1.2 GRU design -> user decision.
- 2026-12-03 Phase 1.2 approved: GRU 2x64, 9 feats, 6 horizons, ONE model on mixed core-5 conds, matched+mismatch x 3 seeds = 6 runs. Sonnet writing experiments/step_8b_gru_forecaster.py (smoke test only). NEXT: review smoke -> ask before each run.
- 2026-12-03 step_8b smoke OK: 6 s/epoch -> 150 ep ~15 min/run; loss falling (unconverged, h0.5 343 mm at ep10). Box aug fix: use GRU_BOX=xform. TODO before runs: check online vs offline features match. Awaiting user OK for 6 runs (~1.5 h total).
- 2026-12-03: GRU feature bug fixed (offline used frame/FPS, online real t_capture -> now identical). LAUNCHED matched seeds 0,1,2 in parallel (GRU_BOX=xform), train+dev eval, logs/gru_matched_s*.log. NEXT: review -> ask for mismatch batch.
- 2026-12-03 GRU matched 3 seeds DONE (dev): ideal ~121, noise ~125, all_real ~162, all_plane ~139, dsn ~153 mm vs ekf19b 54/59/76/65/97. Seeds consistent. Weak -> straw-man risk. Proposed fix: residual target over finite-difference const-velocity rollout. Awaiting user.
- 2026-12-03: residual GRU (GRU_RESID=1, target = truth - (P + v_smooth*h), v_smooth over last 6 valid pts; tag grur_) seed 0 matched training, logs/grur_matched_s0.log. NEXT: if good -> seeds 1,2 + mismatch (ask).
- 2026-12-03 residual GRU s0 dev: same as plain (~123 ideal). Diagnosis: no code bug (features+targets+velocity verified). 52% of h0.5 windows contain a bounce; CV(FD v) on no-bounce windows already 134 mm. GRU can't learn bounce physics from 350 launches. Options to user: accept + learning curve / render more train data. Awaiting decision.
- 2026-12-03 user chose B (render more train data) + launch seeds. Running: grur matched s1,s2 (logs/grur_matched_s{1,2}.log). Sonnet writing experiments/step_8c_render_extra_train.py (seed 20261201, outputs/extra_train[_mismatch], chunked --start/--end). NEXT: timing -> ask user to launch render chunks; then GRU on 350+1500.
- 2026-12-03 step_8c ready: sampler = dev generator (dev seeds 42/43); 1500 launches ~3.8 h/physics at 3 workers -> 2 chunks (0-800, 800-1500) per physics. Awaiting user OK after GRU seeds finish.
- 2026-12-03: approved + queued: after grur s1,s2 finish -> render matched extra 0-800 (logs/render_extra_matched_0_800.log). Resumable (skips existing). NEXT: chunk 800-1500 (ask).
- 2026-12-03 grur matched s0-2 dev ideal 123/126/130, noise 127/130/134, all_real 170/171/177, all_plane 142/144/151, dsn 162/165/171 mm (~5 mm worse than plain GRU). Render matched 0-800 STARTED (wait-loop bug fixed).
- 2026-12-03 04:49 render matched extra 0-800 DONE (800 files, 144 min, 10.8 s/launch). NEXT: chunk 800-1500 (~2.1 h) -> ask user.
- 2026-12-03 render matched 800-1500 LAUNCHED (logs/render_extra_matched_800_1500.log).
- 2026-12-03 render matched extra 800-1500 DONE: 1500 extra matched launches. NEXT (ask): GRU on 350+1500 matched (~1 h) and/or mismatch renders (2x2.1 h).
- 2026-12-03 LAUNCHED plain GRU seed0 on 350+1500 matched (GRU_EXTRA=1500 GRU_RESID=0, tag gru_matched_x1500_s0, logs/gru_matched_x1500_s0.log).
- 2026-12-03 GRU x1500 s0 dev: ideal 109, noise 111, all_real 130, all_plane 118, dsn 125 mm (vs 350-launch ~120/125/160/139/153; ekf19b 54/59/76/65/97). More data helps 11-35 mm but still ~2x baseline. Awaiting user: next options.
- 2026-12-03 LAUNCHED GRU mismatch (plain, 350, ARM=retrain baseline) seeds 0-2 parallel, logs/gru_mismatch_s*.log.
- 2026-12-03 GRU mismatch 350 s0-2 dev: ideal 89/93/94, noise 91/95/96, all_real 110/118/119, all_plane 100/104/106, dsn 105/110/111 vs ekf19b(retrain) 54/56/70/62/77. Gap +29..+49 (matched gap +55..+100). NEXT (ask): x1500 matched seeds 1,2 (~1.2 h).
- 2026-12-03 LAUNCHED chain logs/chain_p13_p14.sh (user: run seeds1,2 + 1.3 + 1.4 without asking, then STOP). 1.3 = matched knet s1,s2 for all_real/all_plane/dsn only (mismatch knet seeds not run). Eval script experiments/step_8d_floor_knet_eval.py (fd, cvkf, knet seeds; dev test).
- 2026-12-03 user changed: only GRU seeds 1,2 (+ ~1 h of 1.3), NOT 1.4 eval. Chain killed; GRU s1,s2 training continue (PIDs 51995/51996); their evals re-queued. KNet takes ~2.5 h/cond and saves only at the end -> 1 h slice useless; asked user.
- 2026-12-03 user: run ONLY GRU x1500 seeds 1,2 now (running + eval queued, task b7fvypiar). 1.3/1.4 on hold.
- 2026-12-03 GRU x1500 seeds DONE. dev h0.5 s0/s1/s2: ideal 109/112/107, noise 111/114/108, all_real 130/137/129, all_plane 118/126/118, dsn 125/136/126 mm. Phase 1.2 COMPLETE (matched 350 x3, residual x3, matched 1850 x3, mismatch 350 x3). 1.3/1.4 on hold, eval script step_8d ready.
- 2026-12-03 SESSION END. State: Phase 0 done; 1.1 lsfit done (docs/P1.1_lsfit_results.md); 1.2 GRU COMPLETE (results above; logs/gru*_*.log, outputs/gru*.pt); extra train renders: outputs/extra_train (1500 matched), mismatch extra NOT rendered (decided to skip). Nothing running.
  RESUME HERE: (1) write docs/P1.2_gru_results.md from the logs above; (2) 1.4 = run experiments/step_8d_floor_knet_eval.py (matched, then PHYSICS=mismatch ARM=retrain), minutes; (3) 1.3 KalmanNet seeds 1,2 for all_real/all_plane/dsn (~2.5 h each, saves only at end; consider adding checkpoints) -> ask user; then Phase 2 per plan_2026-12-02.
- 2026-12-05: docs/P1.2_gru_results.md WRITTEN. NEXT: 1.4 step_8d eval (matched, then mismatch ARM=retrain).
- 2026-12-05: Phase 1.4 DONE (82 min, not ~15 as estimated) -> docs/P1.4_floor_knet_results.md. NEXT: user picks 1.3 option (A checkpoint+2 batches / B as-is / C skip), then 1.5.
- 2026-12-05: User: NO limitations-by-omission; will give compute time. Plan Rev 4 -> docs/plan_2026-12-05_rev4_runs.md (~75 h compute). NEXT: 1.3a checkpointing, then batch 1 (1.3b) after user OK.
- 2026-12-05: Supervisor progress report -> reports/progress_report_2026-12-05.{tex,pdf} (10 pp, Oct->Dec 5). NEXT unchanged: 1.3a checkpointing (await user go).
- 2026-12-05: user wanted report from start until EKF-mu only, authors Haidar and Alaa, no dates -> reports/report_part1_foundations.{tex,pdf} (9 pp). Earlier progress_report_2026-12-05 kept.
- 2026-12-06 SESSION END. Done this session: docs/P1.2_gru_results.md, Phase 1.4 (docs/P1.4_floor_knet_results.md), Plan Rev 4 (docs/plan_2026-12-05_rev4_runs.md, ~75 h compute, NO "limitation" omissions), reports/progress_report_2026-12-05.pdf (full) + reports/report_part1_foundations.pdf (start->before EKF-mu, Haidar & Alaa, no dates; fill 5 bib titles). Nothing running.
  RESUME HERE: Phase 1.3a = add checkpoint/resume to KalmanNet training, test it, then ask user to launch batch 1 (knet matched s1,s2 for all_real/all_plane/dsn, 3 parallel, ~2.5 h).
- 2026-12-09: Phase 1.3a DONE. experiments/step_2a_train_knet.py: per-epoch checkpoint outputs/knet_<cond><sfx>.ckpt (net+Adam+best+hist+patience+RNG, atomic write), auto-resume on rerun with same args, deleted after final .pt; knet_train*.json merge now flock'd + re-read (parallel-safe). Tested: quick ideal seed 77 killed after ep1 + resumed == uninterrupted run (70.9 mm both, identical history). Test artifacts removed.
  RESUME HERE: Phase 1.3b batch 1 awaiting user OK: knet matched s1,s2 for all_real/all_plane/dsn (3 parallel, ~2.5 h/run, ~5 h total). If killed, just rerun the same command -> resumes.
- 2026-12-09: 1.3b half 1 LAUNCHED: knet matched seed 1 x all_real/all_plane/dropout_silent_noisy (cond name; "dsn" = KeyError) (3 parallel, logs/knet_matched_<c>_s1.log, ~2.5 h). Seed 2 NOT launched (ask). If killed: rerun same command -> resumes.
- 2026-12-09 17:45: 3 parallel knet s1 runs were ~7x slow (4 cores x 4 threads each). Killed; restarted SEQUENTIALLY via logs/chain_knet_s1_seq.sh (all_real -> all_plane -> dropout_silent_noisy, resume from ckpts, ~7.5 h). Seed 2 NOT launched (ask). If killed: rerun the chain script.
- 2026-12-09 ~18:15: USER STOPPED all runs. Ckpts kept: outputs/knet_{all_real,all_plane,dropout_silent_noisy}_s1.ckpt (all_real @ ep11, all_plane @ ep1, dsn @ ep3). To resume: logs/chain_knet_s1_seq.sh (sequential, ~7 h). Seed 2 not launched.
- 2026-12-10: Session resumed. State verified: nothing running; 3 s1 ckpts present. RESUME HERE unchanged: awaiting user OK to run logs/chain_knet_s1_seq.sh (~7 h sequential).
- 2026-12-10: USER OK -> chain_knet_s1_seq.sh RELAUNCHED (PID 2691, ~7 h, resumes ckpts). Seed 2 not launched.
- 2026-12-10: Phase 3.4 code DONE (not run): experiments/step_3d_hindsight_any.py <mismatch dir> computes Step-A hindsight on any data -> outputs/hindsight_<dir>.json (resumable, records data name); step_5b now adds 'hindsight' row only from hindsight_final_test_mismatch.json (asserts data name; never dev S.HS, indices overlap 0..499). Test: dev launches 2,4 reproduce mismatch_hindsight.json exactly (all 5 fields). ~20 s/launch -> 500 final-test launches ~1 h at 3 workers. NEXT: run it after knet chain (ask user); then 3.3 transfer arm.
- 2026-12-10: Phase 3.3 code DONE (not run). Dry check: ARM=transfer loads all matched params (knet_<c>.pt, matched IMM/noise), retrain all _mismatch. step_5b: transfer arm = secondary, skips Holm primary family (writes _note). New experiments/step_3e_arms_table.py [prefix] [key] -> matched|transfer|retrain side by side (outputs/arms_table_*.md). RUN ORDER after knet chain (ask user): (1) step_3d_hindsight_any.py outputs/final_test_mismatch 3 (~1 h); (2) PHYSICS=mismatch ARM=transfer step_5b all_conds 3; (3) decide: rerun retrain step_5b (deterministic, adds hindsight row) ; (4) step_3e table.
- 2026-12-10: Amendment 1 written in docs/frozen_protocol.md §7 (user OK): hindsight on final test + retrain rerun (backup *_v1, verify identical) + transfer arm secondary. Runs wait for knet chain.
- 2026-12-10: User OK: Amendment 1 QUEUED (logs/amendment1_queue.sh 2691, waits for knet chain PID 2691; out logs/amendment1_queue.out). After it: verify retrain rerun == *_v1 (all existing cells), then report arms table.
- 2026-12-10 23:31 check: all running OK. all_real s1 @ ep43/60 (val 73.0 best, 2.5 min/ep); all_plane @ ep1, dsn @ ep3 pending. ETA chain ~05:10 Dec 11, Amendment 1 after (~3 h) -> ~08:00. Battery 100% full. Pending user answer: start Phase 2.1 OKF criterion code?
- 2026-12-11 00:39: knet all_real s1 DONE (ep60, val 72.4 mm, 164 min, knet_all_real_s1.pt). all_plane s1 @ ep12 (66.0). Amendment ETA corrected: ~4.8 h after chain (evals ~22 min/cond) -> ~10:00.
- 2026-12-11 03:14: knet all_plane s1 DONE (early stop, best ep41, val 62.4 mm, 152 min). dsn s1 @ ep23 (94.8). ETA chain ~04:40, all ~09:30.
- 2026-12-11 10:05: 1.3b seed 1 ALL DONE (dsn s1 best ep59 val 75.1 mm vs s0 76.3; chain ended ~04:50, ckpts auto-deleted). Amendment 1 step 1 hindsight 450/500 at 18965 s (~38 s/launch at 3 workers, NOT 7: dev test ids 2,4 were slow short launches -> bad estimate). ETA hindsight ~10:40, retrain+transfer evals ~3.8 h -> all ~14:30.
- 2026-12-11 12:25: hindsight final test DONE (22025 s; ekf_pair n 490, 9 on edge). Retrain rerun 4/5 conds; VERIFIED vs *_v1: all 12500 error arrays/cond identical; summary diffs only ms_per_update (timing) + mu_recovery replaced by mu_hat_vs_a0/gap_closed (step_1e designed branch when hindsight present on mismatch; v1 mu_recovery = |mu_hat - a0|, not meaningful; kept in *_v1). h0.5 fit->hindsight: ideal 52->36, noise 56->43, all_real 72->54, all_plane 61->45 mm. ETA all ~14:45.
- 2026-12-11: USER RULE: after Amendment 1 finishes, run ONLY ONE 2.5 h run, then NOTHING until user says. Queued logs/knet_s2_all_real_once.sh 3312 (knet matched all_real seed 2; PID 49056). Do not queue anything else.
- 2026-12-11: Review + lit search + Q2 odds -> docs/review_odds_2026-12-11.md (new refs not yet pdftotext-verified).
- 2026-12-11: Phase 2/4 plan vs literature -> docs/plan_2026-12-11_phase2_phase4_vs_literature.md (8 papers pdftotext'd in papers/new_2026-12-11). KEY: EKF-2ph = our mismatch physics -> inverse crime; Phase 5 MuJoCo-native render must be frozen BEFORE Phase 4 tuning. Phase 1 remaining runs await user OK (one-run rule).
- 2026-12-11 15:57: AMENDMENT 1 DONE. Retrain rerun 62500/62500 arrays identical to v1; step_5b had written EMPTY _primary_endpoint_holm -> restored step_7a blocks from v1 (+ _amendment1_note). Transfer arm done: EKF-mu 105-136 mm (2-4x worse than retrain) on 4/5 conds. FOUND: docs/B7_final_results.md matched/mismatch tables do NOT match the JSON (e.g. matched all_real h05 B7 30 vs JSON mean 51; diffs in Holm table are right). Ask user before correcting B7. knet s2 all_real running ep21 (only run allowed).
- 2026-12-11: B7 tables REGENERATED from JSON (matched + retrain + new transfer section, CIs, correction banner); CLAUDE.md accuracy section corrected (ideal 10/31/74, all_real 21/51/110 for EKFMu; mismatch transfer/retrain guidance). Not committed.
