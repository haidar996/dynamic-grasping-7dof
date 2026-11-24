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

## Next session: B8 paper writing
Start by reading docs/B7_final_results.md, docs/B3_imm_results.md, docs/B5_conformal_results.md.
