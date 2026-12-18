"""PILZ-MERGE item 9 (remote access, D-PILZ-MERGE-REMOTE-01..): the US-site migration share m of rule-removed rented compute, paired
per draw on the FY27 NDAA package (ndaa_fy27_final, R0: static China, no retaliation).

Arms (model overrides only, so the result does not depend on configs/toy.yaml's default; everything else is the checkout's config):
  none   model.rented_us_migration none: no migration (m = 0, the default before D-PILZ-MERGE-REMOTE-01)
  drawn  share, rented_us_migr_m drawn: nonfab.rented.us_migr.m_drawn drawn per draw (D-PILZ-MERGE-REMOTE-01)
  cts    share, rented_us_migr_m cts: 0.64, CTS's one-fifth net cut read at our rule_reach central 0.55 (D-RS-USS-02 item 1)
each with the stated clock (the config's rented_us_migr_clock), per stock definition (--stockdefs: fu, the config's default, and/or
all, model.stock_def all).

Code path: validation/pilz/smuggling/src/run_smuggling.py (A2's): grid.build.setup / batch_P (seeds x n), bseries._china for the
no-new-controls baseline and the package, 3 x bseries.lag on the installed level by calendar quarter (step 8 = end-2028Q4, 16 =
end-2030Q4); q16 / q28 = cut + 16 / cut + 28; China's installed stock (M H100e) from pipeline.levels.china.china_levels (step s = end
of label s - 1: 0 end-2026, 4 end-2027, 8 end-2028, 16 end-2030), total and its rented_abroad source.

Usage (worktree root):
  PYTHONPATH=$PWD OMP_NUM_THREADS=1 python -W ignore validation/pilz/merge_remote/src/run_remote.py --out DIR [--seeds 1 2 3 4 5]
      [--n 2000] [--stockdefs fu all] [--arms none drawn cts]
Writes DIR/DRAWS.csv (per draw, every arm and stock definition) and DIR/meta.json; summarise.py writes the committed CSVs.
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
STEPS = {"2028": 8, "2030": 16}
STOCK_STEPS = {"2026": 0, "2027": 4, "2028": 8, "2030": 16}
QK = (16, 28)
ARMS = {
    "none": {"rented_us_migration": "none"},
    "drawn": {"rented_us_migration": "share", "rented_us_migr_m": "drawn"},
    "cts": {"rented_us_migration": "share", "rented_us_migr_m": "cts"},
}
STOCKDEFS = {"fu": {}, "all": {"stock_def": "all"}}
M_ROW = "nonfab.rented.us_migr.m_drawn"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--stockdefs", nargs="+", default=["fu", "all"])
    ap.add_argument("--arms", nargs="+", default=list(ARMS))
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
    pr.set_cut_high(table)
    qs = grid.quarter_steps
    rows_lv = lv.load_rows()
    mi = gb._mi(lib, PKG)
    D = []
    for seed in a.seeds:
        P = gb.batch_P(table, cfg0, seed, a.n)
        ids = np.column_stack([np.full(a.n, seed), np.arange(a.n)])
        cut = bseries.cut_steps(P, grid)
        cols = {"seed": np.full(a.n, seed), "draw": np.arange(a.n), "cut_step": cut}
        cols["m_drawn"] = np.broadcast_to(np.asarray(P[M_ROW], dtype=float), (a.n,)) if M_ROW in P else np.full(a.n, np.nan)
        cols["rule_reach"] = np.broadcast_to(np.asarray(P["nonfab.rented.rule_reach"], dtype=float), (a.n,))
        for sd in a.stockdefs:
            for arm in a.arms:
                k = f"{arm}_{sd}"
                cfg = dict(cfg0, model=dict(cfg0["model"], **mi.cfg_model, **STOCKDEFS[sd], **ARMS[arm]))
                Pd = bseries.derived(P, cfg)
                base = bseries._china(Pd, cfg, grid, None, None)
                run = bseries._china(Pd, cfg, grid, dict(mi.c_A), base)
                zs, z0 = bseries._level(run, "installed")[:, qs], bseries._level(base, "installed")[:, qs]
                Dm = 3 * bseries.lag(zs, z0, lag_basis(cfg))[0]
                for y, s in STEPS.items():
                    cols[f"delay_ndaa_{y}_{k}"] = Dm[:, s]
                for q in QK:
                    cols[f"delay_q{q}_{k}"] = Dm[np.arange(a.n), cut + q]
                L = lv.china_levels(Pd, cfg, grid, base, run, draw_ids=ids, rows=rows_lv)
                for lev in ("baseline", "shocked"):
                    I = L[lev]["installed"]
                    for y, s in STOCK_STEPS.items():
                        cols[f"stock_{lev}_{y}_{k}"] = I["total"][:, s]
                        cols[f"stock_rented_{lev}_{y}_{k}"] = I["rented_abroad"][:, s]
                del base, run, L
                print(f"seed {seed} {k} ({time.time() - t0:.0f} s)", flush=True)
        D.append(pd.DataFrame(cols))
    DD = pd.concat(D, ignore_index=True)
    DD.to_csv(out / "DRAWS.csv", index=False)
    meta = dict(git_head=head, tree_dirty=dirty, seeds=a.seeds, n=a.n, stockdefs=a.stockdefs, arms=a.arms, entry=PKG, seconds=round(time.time() - t0))
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    print(f"done {meta['seconds']} s", flush=True)


if __name__ == "__main__":
    main()
