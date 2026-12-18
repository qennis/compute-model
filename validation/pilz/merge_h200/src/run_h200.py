"""PILZ-MERGE item 8 (h200): the US-licensed H200 stock held in Hong Kong, its admitted part landing in 2027 (model.licensed_hk_stock
land, D-PILZ-MERGE-H200-02) against the rule before (off), on the FY27 NDAA package (ndaa_fy27_final: static China, no retaliation;
US on its no-new-controls path), paired per draw.

Usage (worktree root):
  PYTHONPATH=$PWD OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 python -W ignore validation/pilz/merge_h200/src/run_h200.py \
      --out DIR [--seeds 1 2 3 4 5] [--n 2000] [--inject name=lo,mid,hi ...]

Same code path as validation/pilz/smuggling/src/run_smuggling.py (gb.setup, gb.batch_P, bseries._china for the no-new-controls
baseline and the package, 3 x bseries.lag on the installed level by calendar quarter; step 8 = end-2028, 16 = end-2030); China's
installed stock in M H100e from pipeline.levels.china.china_levels (0 end-2026, 4 end-2027, 8 end-2028, 16 end-2030). Writes
DIR/DRAWS.csv (per draw) and DIR/meta.json; summarise.py writes the committed CSVs.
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
MODES = ("off", "land")
STEPS = {"2028": 8, "2030": 16}
STOCK_STEPS = {"2026": 0, "2027": 4, "2028": 8, "2030": 16}
QK = (16, 28)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--inject", nargs="*", default=[], help="dev only: name=lo,mid,hi rows added to the table")
    a = ap.parse_args(argv)
    from grid import build as gb
    from model import bseries
    from model.phase2 import lag_basis
    from pipeline.levels import china as lv
    from pipeline.restructure import policy_run as pr

    t0 = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True).stdout.strip())
    cfg0, table, grid, lib = gb.setup()
    for spec in a.inject:
        name, vals = spec.split("=")
        lo, mid, hi = vals.split(",")
        table.loc[name] = table.iloc[0]
        table.loc[name, ["value_low", "value_central", "value_high", "block"]] = [lo, mid, hi, "inject"]
    pr.set_cut_high(table)
    qs = grid.quarter_steps
    rows_lv = lv.load_rows()
    mi = gb._mi(lib, PKG)
    D = []
    for seed in a.seeds:
        P = gb.batch_P(table, cfg0, seed, a.n)
        ids = np.column_stack([np.full(a.n, seed), np.arange(a.n)])
        cols = {"seed": np.full(a.n, seed), "draw": np.arange(a.n)}
        cut = bseries.cut_steps(P, grid)
        cols["cut_step"] = cut
        for k in ("h200.hk_stock_m", "h200.hk_admit_2027", "nonfab.licensed.cap", "nonfab.licensed.u", "nonfab.licensed.fill_prob"):
            cols[k] = np.ravel(P[k]) if np.ndim(P[k]) else np.full(a.n, P[k])
        for mode in MODES:
            extra = {"licensed_hk_stock": "land"} if mode == "land" else {}  # off: the reference config exactly (no key)
            cfg = dict(cfg0, model=dict(cfg0["model"], **mi.cfg_model, **extra))
            Pd = bseries.derived(P, cfg)
            base = bseries._china(Pd, cfg, grid, None, None)
            run = bseries._china(Pd, cfg, grid, dict(mi.c_A), base)
            zs, z0 = bseries._level(run, "installed")[:, qs], bseries._level(base, "installed")[:, qs]
            Dm = 3 * bseries.lag(zs, z0, lag_basis(cfg))[0]
            for y, s in STEPS.items():
                cols[f"delay_ndaa_{y}_{mode}"] = Dm[:, s]
            for k in QK:
                cols[f"delay_q{k}_{mode}"] = Dm[np.arange(a.n), cut + k]
            L = lv.china_levels(Pd, cfg, grid, base, run, draw_ids=ids, rows=rows_lv)
            for lev in ("baseline", "shocked"):
                I = L[lev]["installed"]
                for y, s in STOCK_STEPS.items():
                    cols[f"stock_{lev}_{y}_{mode}"] = I["total"][:, s]
                    if "licensed" in I:
                        cols[f"stock_licensed_{lev}_{y}_{mode}"] = I["licensed"][:, s]
            del base, run, L
        D.append(pd.DataFrame(cols))
        print(f"seed {seed} ({time.time() - t0:.0f} s)", flush=True)
    DD = pd.concat(D, ignore_index=True)
    DD.to_csv(out / "DRAWS.csv", index=False)
    meta = dict(git_head=head, tree_dirty=dirty, seeds=a.seeds, n=a.n, inject=a.inject, entry=PKG, seconds=round(time.time() - t0))
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    print(f"done {meta['seconds']} s", flush=True)


if __name__ == "__main__":
    main()
