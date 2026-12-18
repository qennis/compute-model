"""PILZ-1234 lane 4 (chipgain): China's delay and stock on the reference combo ndaa_fy27_final, old flags vs new, paired per draw.

The code path is artfig2's a2_a4_a7.py (validation/restructure/artfig2/src), which reproduces the article's delay_ndaa_2028 / 2030
keys (grid-20261209-bb59b233, China only, R0 = no retaliation, frontier-usable installed): grid.build.setup + batch_P on the shared
draw index, bseries._china for the no-new-controls baseline and the package, 3 x bseries.lag at calendar steps 8 / 16. Each variant
differs from the reference only in the model flags it names; the draws (seed, i) are the same, so every difference is per draw.

Variants: old (the released flags), series (chip_growth_basis: series), pkg (pkg_penalty: four_die), both.

Usage (worktree root): PYTHONPATH=$PWD OMP_NUM_THREADS=1 python -W ignore validation/pilz/chipgain/src/run_paired.py --out DIR
       [--seeds 1 2 3 4 5] [--n 2000] [--variants old series pkg both]
Writes DIR/draws_s<seed>.parquet (one row per draw: every variant's delays and stocks; stocks in M H100e, China installed total N_Z
converted as the grid export does) and DIR/meta.json.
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
DELAY_STEPS = {"2028": 8, "2030": 16}  # end-2028Q4, end-2030Q4 (a2_a4_a7.STEPS)
STOCK_STEPS = {"2026": 0, "2027": 4, "2028": 8, "2030": 16}  # China levels are start-of-step: step k = end of the quarter before
VARIANTS = {
    "old": {},
    "series": {"chip_growth_basis": "series"},
    "pkg": {"pkg_penalty": "four_die"},
    "both": {"chip_growth_basis": "series", "pkg_penalty": "four_die"},
}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--variants", nargs="+", default=list(VARIANTS))
    a = ap.parse_args(argv)
    from grid import build as gb
    from model import bseries
    from model.phase2 import lag_basis
    from pipeline.levels.china import _to_mh
    from pipeline.restructure import policy_run as pr

    t0 = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True).stdout.strip())
    cfg0, table, grid, lib = gb.setup()
    pr.set_cut_high(table)
    qs = grid.quarter_steps
    mi = gb._mi(lib, PKG)
    for seed in a.seeds:
        P = gb.batch_P(table, cfg0, seed, a.n)
        cols = {"seed": np.full(a.n, seed), "draw": np.arange(a.n)}
        for v in a.variants:
            cfg = dict(cfg0, model=dict(cfg0["model"], **mi.cfg_model, **VARIANTS[v]))
            Pd = bseries.derived(P, cfg)
            base = bseries._china(Pd, cfg, grid, None, None)
            run = bseries._china(Pd, cfg, grid, dict(mi.c_A), base)
            zs, z0 = bseries._level(run, "installed")[:, qs], bseries._level(base, "installed")[:, qs]
            d = 3 * bseries.lag(zs, z0, lag_basis(cfg))[0]
            for y, s in DELAY_STEPS.items():
                cols[f"{v}_delay_{y}"] = d[:, s]
            # stocks in M H100e: China's installed total (N_Z) as the grid export's china_installed_total converts it
            # (pipeline.levels.china._to_mh: / rate0 x conv.output_mh100e_q); the delay above reads the model-unit level C
            mh_s = _to_mh(np.asarray(run["N_Z"]), run, base, Pd, a.n)[:, qs]
            mh_0 = _to_mh(np.asarray(base["N_Z"]), base, base, Pd, a.n)[:, qs]
            for y, s in STOCK_STEPS.items():
                cols[f"{v}_stock_base_{y}"] = mh_0[:, s]
                cols[f"{v}_stock_ndaa_{y}"] = mh_s[:, s]
            del base, run
        pd.DataFrame(cols).to_parquet(out / f"draws_s{seed}.parquet", index=False)
        print(f"seed {seed} ({time.time() - t0:.0f} s)", flush=True)
    meta = {"git_head": head, "dirty_tracked": dirty, "seeds": a.seeds, "n": a.n, "variants": {v: VARIANTS[v] for v in a.variants},
            "entry": PKG, "cfg_model_entry": {k: str(x) for k, x in mi.cfg_model.items()}, "seconds": round(time.time() - t0)}
    (out / "meta.json").write_text(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
