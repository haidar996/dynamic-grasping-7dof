#!/usr/bin/env python3
"""Step 8a: least-squares-fit baseline ("lsfit") for planar ball forecasting, paired against ekf19b_fit.

Estimator: keep the last W s of valid (t, x, y); fit x0, y0, vx0, vy0, alpha by scipy least_squares with
  p(tau) = p0 + vhat * (s*tau - 0.5*alpha*tau^2), tau clamped at s/alpha (ball stops), alpha in [0.05, 3] m/s^2.
Warm start from the previous solution (shifted to the new window start). Forecast: state at window end from the fit,
then estimators/model.propagate (substep 5 ms) with c=alpha_fit and E, L, obs as ekf19b_fit uses (E = TUNED["ekf_fit"][cond],
L/obs = S.GEO).
Bounce handling (simple, documented): consecutive finite-difference velocities over a 5-frame gap
  v_new = (p[-1]-p[-6])/dt, v_old = (p[-6]-p[-7])/dt; if both speeds > 0.5 m/s and the angle between them > 60 deg,
  the window restarts keeping the last 3 points (those after the bounce). Applies for numeric W and for W=bounce
  ("bounce" = window unbounded, i.e. everything since the last detected bounce).
Fewer than 4 points in the window: fall back to finite-difference velocity with the last alpha (default 0.8).

Usage: python3 experiments/step_8a_lsfit_baseline.py SPLIT [conds] [W] [workers=3] [--n N]
  SPLIT dev|final|final_mismatch; W seconds or "bounce".  Output outputs/lsfit_{split}_W{W}.json
"""
import os
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(v, "1")
import sys
_args = [a for a in sys.argv[1:] if not a.startswith("--")]
SPLIT_NAME = _args[0] if _args else "dev"
if SPLIT_NAME == "final_mismatch":
    os.environ["PHYSICS"] = "mismatch"; os.environ["ARM"] = "retrain"
import json, time, math
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from scipy.stats import wilcoxon

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root)); sys.path.insert(0, str(root / "experiments"))
import step_1e_eval_ekf_mu as S
import physics_cfg as phys
from estimators.filters import StaleGuard
from estimators.metrics import evaluate
from estimators.model import propagate
from dataset import CONDITIONS, apply_condition

CORE = ["ideal", "noise", "all_real", "all_plane", "dropout_silent_noisy"]
A_LO, A_HI, A0 = 0.05, 3.0, 0.8
BOUNCE_DEG, V_MIN_BOUNCE, GAP = 60.0, 0.5, 5
H = 0.005
N_MIN = int(__import__('os').environ.get('LS_NMIN', 10))
ANGLE_RESET = __import__("os").environ.get("LS_ANGLE", "0") == "1"
GEOM_RESET = __import__('os').environ.get('LS_GEOM', '1') == '1'
MODEL_RESET = __import__('os').environ.get('LS_MODEL', '0') == '1'
HOLD = float(__import__('os').environ.get('LS_HOLD', 0.0))
SIG_A = float(__import__('os').environ.get('LS_SIGA', 0.3))   # m/s^2, prior sd of alpha (0 = no prior)
MARGIN = float(__import__('os').environ.get('LS_MARGIN', 0.10))   # m: within this of a wall/arm box a bounce may occur


def _model(par, tau):
    x0, y0, vx, vy, a = par
    s = math.hypot(vx, vy)
    if s < 1e-9:
        return np.full_like(tau, x0), np.full_like(tau, y0)
    tc = np.minimum(tau, s / a)
    d = s * tc - 0.5 * a * tc * tc
    return x0 + vx / s * d, y0 + vy / s * d


def _state(par, tau):
    """position and velocity of the fitted model at time tau (scalar) after window start."""
    x, y = (float(u[0]) for u in _model(par, np.array([tau])))
    x0, y0, vx, vy, a = par
    s = math.hypot(vx, vy)
    sp = max(s - a * tau, 0.0) if s > 1e-9 else 0.0
    return x, y, (vx / s * sp if s > 1e-9 else 0.0), (vy / s * sp if s > 1e-9 else 0.0)


class LSFit:
    def __init__(self, W="bounce", E=0.7, L=1.22, obs=None, a_prior=A0, sigma=0.002, **_):
        self.a_prior, self.sigma = a_prior, sigma
        self.W = None if W == "bounce" else float(W)
        self.E, self.L, self.obs = E, L, obs
        self.reset()

    def reset(self):
        self.ready, self.t = False, None
        self.pts, self.par, self.t0, self.alpha, self.n_bounce = [], None, None, A0, 0
        self.dirty = False; self.in_zone = False; self.t_zone = -1e9
        self.end = None   # state (x, y, vx, vy) at window end

    def _near_boundary(self, xy):
        x, y = float(xy[0]), float(xy[1])
        if abs(x) > self.L - MARGIN or abs(y) > self.L - MARGIN:
            return True
        if self.obs is not None:
            cx, cy, hx, hy = self.obs
            return abs(x - cx) < hx + MARGIN and abs(y - cy) < hy + MARGIN
        return False

    def _bounced(self):
        if len(self.pts) < 2 * GAP + 1:
            return False
        P = np.array(self.pts)
        dt1, dt2 = P[-1, 0] - P[-1 - GAP, 0], P[-1 - GAP, 0] - P[-1 - 2 * GAP, 0]
        v1 = (P[-1, 1:] - P[-1 - GAP, 1:]) / dt1
        v0 = (P[-1 - GAP, 1:] - P[-1 - 2 * GAP, 1:]) / dt2
        n1, n0 = np.linalg.norm(v1), np.linalg.norm(v0)
        if n1 < V_MIN_BOUNCE or n0 < V_MIN_BOUNCE:
            return False
        return math.degrees(math.acos(np.clip(v1 @ v0 / (n1 * n0), -1, 1))) > BOUNCE_DEG

    def update(self, t, xy, valid):
        if not valid:
            return
        self.pts.append((t, float(xy[0]), float(xy[1])))
        self.t = t
        nb = self._near_boundary(xy)
        if GEOM_RESET and nb and (not self.in_zone or t - self.t_zone > HOLD):   # entering contact zone (hysteresis)
            self.pts = self.pts[-1:]; self.par = None; self.n_bounce += 1; self.t_zone = t
        self.in_zone = nb
        if not nb and ANGLE_RESET and self._bounced():
            self.pts = self.pts[-GAP:]; self.par = None; self.n_bounce += 1
        if self.W is not None:
            while len(self.pts) > 1 and t - self.pts[0][0] > self.W:
                self.pts.pop(0)
        self.ready = len(self.pts) >= 2
        self.dirty = True                                 # lazy: fit only when a forecast is requested

    def _fit(self, _refit=False):
        self.dirty = False
        P = np.array(self.pts)
        if len(P) < N_MIN:                                # too few points: finite difference over the window
            v = (P[-1, 1:] - P[0, 1:]) / max(P[-1, 0] - P[0, 0], 1e-6)
            self.end = (P[-1, 1], P[-1, 2], v[0], v[1]); return
        t0 = P[0, 0]; tau = P[:, 0] - t0
        if self.par is None:                              # cold start: FD over the window, default alpha
            v = (P[-1, 1:] - P[0, 1:]) / max(tau[-1], 1e-6)
            p0 = np.array([P[0, 1], P[0, 2], v[0], v[1], self.a_prior])
        else:                                             # warm start: previous solution shifted to the new window start
            x, y, vx, vy = _state(self.par, t0 - self.t0)
            p0 = np.array([x, y, vx, vy, self.par[4]])
        p0[4] = np.clip(p0[4], A_LO, A_HI)

        def res(par):
            mx, my = _model(par, tau)
            r = np.concatenate([mx - P[:, 1], my - P[:, 2]]) / self.sigma
            return np.append(r, (par[4] - self.a_prior) / SIG_A) if SIG_A > 0 else r   # MAP prior on alpha
        lb = [-np.inf] * 4 + [A_LO]; ub = [np.inf] * 4 + [A_HI]
        sol = least_squares(res, p0, bounds=(lb, ub), method="trf", x_scale=[0.01, 0.01, 0.3, 0.3, 0.5], max_nfev=10, ftol=1e-5, xtol=1e-5)
        self.par, self.t0, self.alpha = sol.x, t0, float(sol.x[4])
        self.end = _state(self.par, tau[-1])
        if MODEL_RESET and not _refit:                    # fitted straight path leaves the free region -> bounce inside window
            mx, my = _model(sol.x, tau)
            out = (np.abs(mx) > self.L) | (np.abs(my) > self.L)
            if self.obs is not None:
                cx, cy, hx, hy = self.obs
                out |= (np.abs(mx - cx) < hx) & (np.abs(my - cy) < hy)
            if out.any():
                k = int(np.nonzero(out)[0].max()) if out[-1] else int(np.nonzero(out)[0].max())
                # keep points after the crossing: last 'out' index on a path that ends inside, else after first crossing
                k = int(np.nonzero(out)[0][0]) if out[-1] else k
                keep = self.pts[k + 1:] if not out[-1] else self.pts[k:]
                if len(keep) >= 2 and len(keep) < len(self.pts):
                    self.pts = list(keep); self.par = None; self.n_bounce += 1
                    self._fit(_refit=True)

    def forecast(self, dt):
        if self.dirty:
            self._fit()
        x, y, vx, vy = self.end
        n = int(math.ceil(max(dt, 0.0) / H))
        if n == 0:
            return x, y, vx, vy
        h = dt / n
        for _ in range(n):
            x, y, vx, vy = propagate(x, y, vx, vy, h, self.alpha, self.E, self.L, self.obs)
        return x, y, vx, vy


def rms(x):
    x = np.asarray(x)
    return float(np.sqrt(np.mean(x ** 2))) if x.size else np.nan


def cfg():
    argv = _args
    split = SPLIT_NAME
    conds = argv[1].split(",") if len(argv) > 1 else CORE
    W = argv[2] if len(argv) > 2 else "bounce"
    workers = int(argv[3]) if len(argv) > 3 else 3
    n = int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else None
    return split, conds, W, workers, n


SPLIT, CONDS, WSTR, WORKERS, NMAX = cfg()
RAW_USE = {"dev": phys.RAW, "val": phys.RAW, "final": root / "outputs" / "final_test",
           "final_mismatch": root / "outputs" / "final_test_mismatch"}[SPLIT]


def task(args):
    i, cond = args
    raw = np.load(RAW_USE / f"launch_{i:04d}.npz")
    rec = apply_condition(S.cam, raw, CONDITIONS[cond], 1000 + i)
    name, kw = S.estimators(cond)["ekf19b_fit"]
    t0 = time.perf_counter()
    e_ls = evaluate(StaleGuard(LSFit(W=WSTR, E=kw["E"], a_prior=kw["c"], sigma=kw["sigma"], **S.GEO)), rec)
    t_ls = time.perf_counter() - t0
    e_ekf = evaluate(S.make(name, rec, **kw, **S.GEO), rec)
    return i, rms(e_ls["h0.5"]), rms(e_ekf["h0.5"]), t_ls


def main():
    if SPLIT in ("dev", "val"):
        ids = sorted(S.SPLIT["test" if SPLIT == "dev" else "val"])
    else:
        ids = sorted(int(f.stem.split("_")[1]) for f in RAW_USE.glob("launch_????.npz"))
    if NMAX:
        ids = ids[:NMAX]
    out = {}
    with Pool(WORKERS) as pool:
        for cond in CONDS:
            t0 = time.time()
            r = pool.map(task, [(i, cond) for i in ids], chunksize=1)
            a = np.array([x[1] for x in r]); b = np.array([x[2] for x in r]); tl = np.array([x[3] for x in r])
            ok = ~(np.isnan(a) | np.isnan(b)); d = a[ok] - b[ok]
            try:
                p = float(wilcoxon(d).pvalue)
            except ValueError:
                p = float("nan")
            out[cond] = dict(n=int(ok.sum()), lsfit_h05_mm=float(a[ok].mean() * 1e3), ekf19b_fit_h05_mm=float(b[ok].mean() * 1e3),
                             mean_diff_mm=float(d.mean() * 1e3), wilcoxon_p=p, lsfit_sec_per_launch=float(tl.mean()),
                             per_launch={int(x[0]): [x[1], x[2]] for x in r})
            print(f"{cond:22s} n={out[cond]['n']} lsfit {out[cond]['lsfit_h05_mm']:.1f} mm  ekf19b_fit {out[cond]['ekf19b_fit_h05_mm']:.1f} mm  "
                  f"diff {out[cond]['mean_diff_mm']:+.1f} mm  p={p:.3g}  lsfit {tl.mean():.1f} s/launch  wall {time.time()-t0:.0f}s", flush=True)
    (root / "outputs" / f"lsfit_{SPLIT}_W{WSTR}.json").write_text(json.dumps(
        dict(split=SPLIT, W=WSTR, physics=phys.PHYSICS, results=out), indent=1))


if __name__ == "__main__":
    main()
