#!/usr/bin/env python3
"""B8-prep: R3 system-setup diagram + W4 launch/trajectory statistics over the 500 final-test launches."""
import sys, json
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
root = Path(__file__).resolve().parents[1]; OUT, FIG = root / "outputs", root / "figures"
st = {}
for phys, d in (("matched", "final_test"), ("mismatch", "final_test_mismatch")):
    sp, mu, e, nb, dur, path, vmax = [], [], [], [], [], [], []
    for f in sorted((OUT / d).glob("launch_????.npz")):
        z = np.load(f); v = np.linalg.norm(z["true_v"], axis=1); moving = v > 0.01
        sp.append(np.linalg.norm(z["v0"])); mu.append(float(z["mu"])); e.append(float(z["e"]))
        nb.append(len(z["bounces"])); vmax.append(v.max())
        dur.append(float(z["frame_t"][moving][-1] - z["frame_t"][0]) if moving.any() else 0.0)
        path.append(float(np.sum(np.linalg.norm(np.diff(z["true_xy"][moving], axis=0), axis=1))))
    q = lambda a: dict(min=float(np.min(a)), p10=float(np.percentile(a, 10)), median=float(np.median(a)),
                       p90=float(np.percentile(a, 90)), max=float(np.max(a)), mean=float(np.mean(a)))
    st[phys] = dict(n=len(sp), speed0_mps=q(sp), max_speed_mps=q(vmax), moving_duration_s=q(dur),
                    path_length_m=q(path), n_bounces=q(nb), frac_with_bounce=float(np.mean(np.array(nb) > 0)),
                    **({"mu": q(mu), "e": q(e)} if phys == "matched" else {}))
(OUT / "launch_stats.json").write_text(json.dumps(st, indent=1))
print(json.dumps({p: {k: (v if not isinstance(v, dict) else {kk: round(vv, 3) for kk, vv in v.items() if kk in ("p10", "median", "p90", "max")}) for k, v in s.items()} for p, s in st.items()}))

z = np.load(OUT / "final_test" / "launch_0081.npz")  # median-difficulty launch (pre-registered pick, step_6b)
fig, ax = plt.subplots(figsize=(5, 5))
ax.add_patch(Rectangle((-1.22, -1.22), 2.44, 2.44, fill=False, lw=2, color="k"))
ax.add_patch(Rectangle((-0.041 - 0.143, -0.125), 0.286, 0.25, color="#555", alpha=0.6, label="arm base (obstacle)"))
h = 3.0 * np.tan(np.radians(49 / 2))
ax.add_patch(Rectangle((-h, -h), 2 * h, 2 * h, fill=False, ls="--", color="#1565C0", label="camera FOV (3 m, 49°, 480²)"))
xy = z["true_xy"]; ax.plot(xy[:, 0], xy[:, 1], color="#C62828", lw=1.3, label="ball trajectory (launch 81)")
ax.add_patch(Circle(z["p0"], 0.03, color="#C62828"))
ax.annotate("", xy=z["p0"] + 0.4 * z["v0"] / np.linalg.norm(z["v0"]), xytext=z["p0"], arrowprops=dict(arrowstyle="->", color="#C62828"))
for b in z["bounces"]: ax.plot(b[1], b[2], "kx")
ax.plot(0, 0, "+", color="#1565C0", ms=10)
ax.set_aspect("equal"); ax.set_xlim(-1.4, 1.4); ax.set_ylim(-1.4, 1.4)
ax.set_xlabel("x (m)"); ax.set_ylabel("y (m)"); ax.legend(fontsize=7, loc="upper right"); fig.tight_layout()
for ext in ("pdf", "png"): fig.savefig(FIG / f"system_setup.{ext}", dpi=200)
