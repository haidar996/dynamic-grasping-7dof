#!/usr/bin/env python3
"""Phase 1.2B: render EXTRA TRAINING launches for the GRU data-scaling experiment.

TRAINING DATA ONLY. Seeds differ from the dev seeds (42 launches / 43 mismatch; dev data in
outputs/raw_60hz_h3_f49_sq480_with_arm[_mismatch]) and from the final-test seeds (20261101/2).
Launch seed 20261201; mismatch-parameter seed 20261202.

Same sampler (launches.sample_launches, 50 speeds x K), camera (3 m, 49 deg, 480x480), duration (10 s)
and physics classes (Arena / MismatchArena) as step_0c (dev data) and step_5a (final test).
Total pool = 50 speeds x 30 = 1500 launches (indices 0..1499; speed-major order like the dev data).
The full pool is always sampled, so launch i is identical regardless of --start/--end.
Matched and mismatch share the same p0, v0 (paired), as in the dev data.

Usage:
  python3 experiments/step_8c_render_extra_train.py --start 0 --end 400            # matched, one run
  python3 experiments/step_8c_render_extra_train.py --physics mismatch --start 0 --end 400
  python3 experiments/step_8c_render_extra_train.py --quick 4 --workers 2          # smoke test
Existing launch_{i:04d}.npz files are skipped (resumable). Outputs: outputs/extra_train[_mismatch]/
"""
import argparse, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))

ARENA_XML       = root / "scenes" / "arena.xml"
CAMERA_HEIGHT, CAMERA_FOV, IMG_W, IMG_R = 3.0, 49.0, 480, 480  # camera_settings_locked.yaml
DURATION        = 10.0
SEED_LAUNCHES   = 20261201
SEED_MISMATCH   = 20261202
K_PER_SPEED     = 30        # 50 speeds x 30 = 1500

_w = {}


def _init(physics="matched"):
    import mujoco
    from arena_sim import Arena, MismatchArena
    from sensing.camera import DepthCamera
    m = mujoco.MjModel.from_xml_path(str(ARENA_XML))
    arena = MismatchArena(m) if physics == "mismatch" else Arena(m)
    _w.update(model=m, arena=arena, cam=DepthCamera(m, CAMERA_HEIGHT, CAMERA_FOV, width=IMG_W, rows=IMG_R))


def _render(job):
    from dataset import record_raw
    i, launch, out_dir = job
    out, tmp = out_dir / f"launch_{i:04d}.npz", out_dir / f"launch_{i:04d}.tmp.npz"
    np.savez_compressed(tmp, **record_raw(_w["model"], _w["arena"], _w["cam"], launch, DURATION))
    tmp.rename(out)
    return i


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", type=int, default=0, help="render only N launches spread over the pool, to a quick dir")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--physics", choices=("matched", "mismatch"), default="matched")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--end", type=int, default=None, help="exclusive; default = end of pool")
    a = ap.parse_args()

    import mujoco
    from arena_sim import Arena
    from launches import sample_launches, with_mismatch
    arena = Arena(mujoco.MjModel.from_xml_path(str(ARENA_XML)))
    launches = sample_launches(np.random.default_rng(SEED_LAUNCHES), arena, k=K_PER_SPEED)
    suffix = ""
    if a.physics == "mismatch":
        launches = with_mismatch(launches, np.random.default_rng(SEED_MISMATCH))
        suffix = "_mismatch"

    if a.quick:
        out_dir = root / "outputs" / f"extra_train_quick{suffix}"
        idx = np.linspace(0, len(launches) - 1, a.quick).astype(int)
    else:
        out_dir = root / "outputs" / f"extra_train{suffix}"
        idx = np.arange(a.start, len(launches) if a.end is None else min(a.end, len(launches)))

    out_dir.mkdir(parents=True, exist_ok=True)
    for f in out_dir.glob("*.tmp.npz"):
        f.unlink()
    jobs = [(int(i), launches[i], out_dir) for i in idx if not (out_dir / f"launch_{i:04d}.npz").exists()]
    print(f"[extra train {a.physics}] {len(idx)} launches, {len(jobs)} to render -> {out_dir}  ({a.workers} workers)", flush=True)

    t0 = time.time()
    with Pool(a.workers, initializer=_init, initargs=(a.physics,)) as pool:
        for n, _ in enumerate(pool.imap_unordered(_render, jobs), 1):
            if n % 10 == 0 or n == len(jobs):
                el = time.time() - t0
                print(f"  {n}/{len(jobs)}  {el/60:.1f} min, ~{el/n*(len(jobs)-n)/60:.0f} min left", flush=True)
    print(f"done in {(time.time()-t0)/60:.1f} min  ({(time.time()-t0)/max(len(jobs),1):.1f} s/launch wall)", flush=True)


if __name__ == "__main__":
    main()
