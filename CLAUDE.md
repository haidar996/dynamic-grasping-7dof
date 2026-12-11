# CLAUDE.md — Dynamic Grasping Project

This project has two modules developed by two teammates. Read this before touching any code.

---

## Project structure

```
src/franka_grasping/
├── ball_estimation/     ← DONE (Haidar) — estimates where the ball is and predicts its future position
├── dynamic_grasping/    ← IN PROGRESS (teammate) — plans and executes the arm motion to catch the ball
├── trajectory_tracking/ ← supporting
└── shared/              ← shared utilities
```

---

## Ball estimation module — what it provides to planning

**Status: complete.** Do not modify anything under `ball_estimation/` without asking.

### The interface (all planning needs to know)

Every camera frame (60 Hz), call:
```python
est.update(t, xy, valid)   # t: float seconds, xy: (x,y) meters or None, valid: bool
```

When ready to plan an intercept at time `t_catch`:
```python
if est.ready:
    x, y, vx, vy = est.forecast(t_catch - est.t)   # predicted position + velocity
```

`forecast` returns the ball's predicted `(x, y, vx, vy)` in meters/m/s at any future time.

### Which estimator to instantiate

```python
from ball_estimation.estimators.ekf_mu import EKFMu      # best default
from ball_estimation.estimators.ekf_imm import EKFIMM     # use if silent dropout expected
from ball_estimation.estimators.filters import EKF19b     # fallback if physics unknown

import json
params = json.load(open("ball_estimation/outputs/ekf_mu_learned_h05.json"))["ideal"]
est = EKFMu(**params, E=0.80, L=1.22, obs=(-0.041, 0.0, 0.143, 0.125))
```

Use `"ideal"` as the condition key for normal use. Other keys: `"noise"`, `"all_real"`, `"all_plane"`, `"dropout_silent_noisy"`.

### Accuracy numbers (use these for planning margins)

| Estimator | Error at 0.2 s | Error at 0.5 s | Error at 1.0 s | ms/update |
|-----------|---------------|---------------|---------------|-----------|
| EKFMu (default) | 10 mm | **31 mm** | 74 mm | 0.29 ms |
| EKF19b (fallback) | 14 mm | 53 mm | 140 mm | 0.10 ms |
| EKFIMM (dropout) | 13 mm | 44 mm | 116 mm | 0.78 ms |

Mean error over the 500-launch final test, matched physics, **ideal camera** (condition `"ideal"`).
With realistic camera noise and blur (condition `"all_real"`) errors are larger — use these for real-looking video:

| Estimator (`all_real`) | Error at 0.2 s | Error at 0.5 s | Error at 1.0 s |
|-----------|---------------|---------------|---------------|
| EKFMu | 21 mm | **51 mm** | 110 mm |
| EKF19b | 29 mm | 75 mm | 170 mm |
| EKFIMM | 27 mm | 67 mm | 148 mm |

**If the real ball physics differs from the simulator** (tested on a different "mismatch" physics):
- Parameters re-tuned for that physics: all three are about equal, ~52 mm (ideal) / ~70 mm (all_real) at 0.5 s.
- Parameters NOT re-tuned: EKFMu breaks badly (115–126 mm at 0.5 s); EKF19b degrades least (64–88 mm).
  → if the physics is uncertain, use **EKF19b** (fallback).

Numbers corrected 2026-12-11 from `ball_estimation/outputs/final_test_eval*.json` (details: `ball_estimation/docs/B7_final_results.md`).

### Coordinate system

- 2D arena: `(x, y)` in meters, centered at arena center
- Arena walls: `x ∈ [−1.22, +1.22]`, `y ∈ [−1.22, +1.22]`
- Arm base box: center `(−0.041, 0.0)`, half-widths `(0.143, 0.125)` m — already avoided in the physics model
- Surface height: z = 0 (ball moves on flat surface) — planning must add z when calling arm IK
- Camera: 480×480 px, 49° FOV, overhead

### What ball_estimation does NOT handle (planning must do)

- Ball detection from raw camera → estimator receives already-detected `(t, xy, valid)`
- Lifting 2D `(x, y)` to 3D `(x, y, z)` for arm IK — add `z = table_height`
- Choosing WHEN and WHERE to intercept — estimator gives position at any time you ask
- 7-DOF collision avoidance — only the arm base box is in the physics model
- Silent dropout detection — if ball disappears without `valid=False`, EKFMu degrades; monitor frame count

---

## Planning module — what it must do

`dynamic_grasping/` contains the arm planners. The job is:

1. Read `est.forecast(dt)` to get predicted ball position
2. Choose an intercept point `(x_i, y_i, z_surface)` and time `t_i` within the arm's reachable workspace
3. Plan a 7-DOF trajectory to that point arriving at `t_i`
4. Execute, then re-plan each frame as the prediction updates

Existing planners in `dynamic_grasping/`:
- `intercept_planner_quintic.py` — quintic polynomial trajectory to intercept
- `intercept_planner_toppra.py` — time-optimal trajectory (TOPPRA)
- `intercept_planner_croft.py` — Croft-style interception

---

## How to work on this project

- **If touching planning only:** you do not need to read `ball_estimation/` code. Use the interface above.
- **If debugging estimation quality:** read `ball_estimation/docs/B7_final_results.md` for the full result tables.
- **If the ball prediction looks wrong:** check `est.ready` (needs ~0.1 s warmup) and that `valid` is set correctly.
- **Do not retrain estimators** — all models are frozen. Weights are in `ball_estimation/outputs/`.
- **Do not modify `ball_estimation/estimators/`** — the module is complete and results are pre-registered.
