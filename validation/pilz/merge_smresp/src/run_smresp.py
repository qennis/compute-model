"""PILZ-MERGE lane smresp (D-PILZ-MERGE-SMUGGLING-03): model.smuggled_response replace (the demand response's smuggled channel at
most one chip per domestic chip the cut took) against the rule before (share), both under the default smuggled_anchor world, on the
FY27 NDAA package (ndaa_fy27_final, R0), paired per draw. Also the response off (demand_response off), to size the channel.

Usage (worktree root):
  PYTHONPATH=$PWD OMP_NUM_THREADS=1 python -W ignore validation/pilz/merge_smresp/src/run_smresp.py --out DIR [--seeds 1 2 3 4 5] [--n 2000] [--anchor fab]

Same code path as validation/pilz/smuggling/src/run_smuggling.py (gb.setup, gb.batch_P, bseries._china, 3 x bseries.lag on the
installed level by calendar quarter: step 8 = end-2028Q4, step 16 = end-2030Q4; q16 / q28 = cut + 16 / cut + 28). Writes DIR/DRAWS.csv
and DIR/meta.json; summarise.py writes RESULTS.csv.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from pathlib import Path

os.environ.setdefault("NUMBA_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

PKG = "ndaa_fy27_final"
VARIANTS = {"share": {"smuggled_response": "share"}, "replace": {"smuggled_response": "replace"}, "off": {"demand_response": "off"}}
STEPS = {"2028": 8, "2030": 16}
QK = (16, 28)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--anchor", default="world", help="smuggled_anchor for every variant (world: the default; fab: the check)")
    a = ap.parse_args(argv)
    from grid import build as gb
    from model import bseries
    from model.phase2 import lag_basis
    from pipeline.restructure import policy_run as pr

    t0 = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True).stdout.strip())
    cfg0, table, grid, lib = gb.setup()
    assert cfg0["model"].get("smuggled_anchor") == "world"
    cfg0 = dict(cfg0, model=dict(cfg0["model"], smuggled_anchor=a.anchor))
    pr.set_cut_high(table)
    qs = grid.quarter_steps
    mi = gb._mi(lib, PKG)
    D = []
    for seed in a.seeds:
        P = gb.batch_P(table, cfg0, seed, a.n)
        cols = {"seed": np.full(a.n, seed), "draw": np.arange(a.n)}
        cut = bseries.cut_steps(P, grid)
        cols["cut_step"] = cut
        for v, extra in VARIANTS.items():
            cfg = dict(cfg0, model=dict(cfg0["model"], **mi.cfg_model, **extra))
            Pd = bseries.derived(P, cfg)
            base = bseries._china(Pd, cfg, grid, None, None)
            run = bseries._china(Pd, cfg, grid, dict(mi.c_A), base)
            zs, z0 = bseries._level(run, "installed")[:, qs], bseries._level(base, "installed")[:, qs]
            Dm = 3 * bseries.lag(zs, z0, lag_basis(cfg))[0]
            for y, s in STEPS.items():
                cols[f"delay_ndaa_{y}_{v}"] = Dm[:, s]
            for k in QK:
                cols[f"delay_q{k}_{v}"] = Dm[np.arange(a.n), cut + k]
            del base, run
        D.append(pd.DataFrame(cols))
        print(f"seed {seed} ({time.time() - t0:.0f} s)", flush=True)
    pd.concat(D, ignore_index=True).to_csv(out / "DRAWS.csv", index=False)
    meta = dict(git_head=head, tree_dirty=dirty, seeds=a.seeds, n=a.n, anchor=a.anchor, entry=PKG, seconds=round(time.time() - t0))
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    print(f"done {meta['seconds']} s", flush=True)


if __name__ == "__main__":
    main()
