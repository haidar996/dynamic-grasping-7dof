#!/usr/bin/env python3
"""Phase 3.4: hindsight bound (per-launch best constant mu, E) for ANY mismatch data folder.

Identical computation to Step A stage 1 (step_0m_mismatch_baselines.grid_task / choose): same mu x E grid, same filters,
condition ideal, criterion per-launch h0.5 RMS. Only the data folder changes. The output carries the folder name,
so an eval can check that the hindsight pairs belong to its own launches (dev and final-test indices overlap: 0..499).

Usage:
  python3 experiments/step_3d_hindsight_any.py outputs/final_test_mismatch [workers=3] [--quick N | --ids 2,4]
Output: outputs/hindsight_<folder>[_quick].json   (resumable: launches already in the file are skipped)
"""
import os
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(v, "1")
import sys, json, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root)); sys.path.insert(0, str(root / "experiments"))
import step_0m_mismatch_baselines as A


def out_path(raw, quick):
    return root / "outputs" / f"hindsight_{raw.name}{'_quick' if quick else ''}.json"


def main():
    argv = sys.argv[1:]
    quick, ids = 0, None
    if "--ids" in argv:                                    # test only: e.g. --ids 2,4 (output gets _quick)
        k = argv.index("--ids"); ids = [int(x) for x in argv[k + 1].split(",")]; del argv[k:k + 2]; quick = len(ids)
    if "--quick" in argv:
        k = argv.index("--quick"); quick = int(argv[k + 1]); del argv[k:k + 2]
    raw = (root / argv[0]).resolve() if not Path(argv[0]).is_absolute() else Path(argv[0])
    workers = int(argv[1]) if len(argv) > 1 else 3
    A.RAW = raw                                            # A.load / A.grid_task read this global (inherited by fork)
    idx = sorted(int(f.stem.split("_")[1]) for f in raw.glob("launch_????.npz"))
    if ids:
        idx = [i for i in idx if i in ids]
    elif quick:
        idx = idx[:quick]
    r0 = np.load(raw / f"launch_{idx[0]:04d}.npz")
    assert "phys_a0" in r0.files and np.isnan(r0["mu"]), f"{raw.name} is not a mismatch data set"

    path = out_path(raw, quick)
    res = json.loads(path.read_text()) if path.exists() else dict(
        data=raw.name, mu_grid=A.MU_GRID.tolist(), E_grid=A.E_GRID.tolist(), nominal=A.NOM, launches={})
    assert res["data"] == raw.name
    todo = [i for i in idx if str(i) not in res["launches"]]
    print(f"hindsight on {raw.name}: {len(idx)} launches, {len(todo)} to do, grid {len(A.MU_GRID)}x{len(A.E_GRID)},"
          f" workers {workers}", flush=True)
    t0 = time.time()
    with Pool(workers) as pool:
        for n, (i, G) in enumerate(pool.imap_unordered(A.grid_task, todo, chunksize=1), 1):
            h = A.choose(G)
            r = np.load(raw / f"launch_{i:04d}.npz")
            h["phys"] = {k[5:]: np.asarray(r[k]).tolist() for k in r.files if k.startswith("phys_")}
            res["launches"][str(i)] = h
            if n % 10 == 0 or n == len(todo):              # periodic atomic save -> resumable
                tmp = path.with_suffix(".tmp"); tmp.write_text(json.dumps(res)); os.replace(tmp, path)
                print(f"  {n}/{len(todo)}  {time.time() - t0:.0f} s", flush=True)
    P = [res["launches"][str(i)]["ekf_pair"] for i in idx if not res["launches"][str(i)]["ekf_pair"]["no_frames"]]
    print(f"done: ekf_pair n {len(P)}, mu median {np.median([p['mu'] for p in P]):.2f}, "
          f"E median {np.median([p['E'] for p in P]):.3f}, on edge {sum(p['edge'] for p in P)} -> {path.name}")


if __name__ == "__main__":
    main()
