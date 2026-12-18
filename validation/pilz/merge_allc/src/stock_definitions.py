"""PILZ-MERGE item 10 (D-PILZ-MERGE-ALLCOMPUTE-01): China's installed AI-chip stock under each stock definition, on the same draws.

The headline definition is the config's own default (model.stock_def); every other definition is a model override (a named
toy.yaml variant) run on the same draws. Code path as validation/pilz/allcompute/src/allcompute.py (the article's: grid.build.setup /
batch_P, bseries._china, pipeline.levels.china.china_levels; the export's china_installed_total), no-new-controls baseline and the
ndaa_fy27_final package arm (static China), end-2026 / end-2027 / end-2028 / end-2030 (steps 0 / 4 / 8 / 16).

Usage (worktree root): PYTHONPATH=$PWD python validation/pilz/merge_allc/src/stock_definitions.py --out DIR [--n 2000] [--seeds 1,2,3,4,5]
Writes DIR/draws.csv.gz (per draw) and DIR/STOCK_LEVELS_raw.csv (p05 / p50 / p95 per definition, arm and year, and the paired
per-draw ratio to the headline).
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

STEP = {"2026": 0, "2027": 4, "2028": 8, "2030": 16}
ENTRY = "ndaa_fy27_final"
# name: (toy.yaml variant or None for the default, model overrides applied on top of the default)
DEFS = {
    "headline": (None, {}),
    "stock_all": ("stock_all", {}),
    "stock_fu_t2k": ("stock_fu_t2k", {}),
    "fu_1k": ("fu_1k", {}),
    "fu_10k": ("fu_10k", {}),
    "stock_pen_s1": ("stock_pen_s1", {}),
    "stock_pen_s2": ("stock_pen_s2", {}),
    "stock_pen_s3": ("stock_pen_s3", {}),
    "pen_lane_retired": (None, {"stock_def": "fu_pen", "fu_threshold": "T2k", "small_cluster_d": "row"}),  # the lane's 4.7 (retired)
    "stock_in_china": ("stock_in_china", {}),
}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seeds", default="1,2,3,4,5")
    ap.add_argument("--defs", default=",".join(DEFS))
    a = ap.parse_args(argv)
    from grid import build as gb
    from model import bseries
    from model.scenarios import variant_cfg
    from pipeline.levels import china as lv
    from pipeline.restructure import policy_run as pr

    t0 = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    seeds = [int(s) for s in a.seeds.split(",")]
    names = a.defs.split(",")
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no", "--", "model", "pipeline", "params", "configs", "grid",
                            "library", "validation/pilz/merge_allc/src"], capture_output=True, text=True).stdout.strip()
    head += "+dirty" if dirty else ""
    cfg0, table, grid, lib = gb.setup()
    pr.set_cut_high(table)
    rows_lv = lv.load_rows()
    mi = gb._mi(lib, ENTRY)
    frames, defs_used = [], {}
    for seed in seeds:
        P = gb.batch_P(table, cfg0, seed, a.n)
        ids = np.column_stack([np.full(a.n, seed), np.arange(a.n)])
        cols = {"seed": ids[:, 0], "draw": ids[:, 1]}
        for nm in names:
            var, extra = DEFS[nm]
            c = variant_cfg(cfg0, var) if var else cfg0
            cfg = dict(c, model=dict(c["model"], **mi.cfg_model, **extra))
            defs_used[nm] = {k: cfg["model"].get(k) for k in ("stock_def", "fu_threshold", "stock_scope", "small_cluster_d")}
            Pd = bseries.derived(P, cfg)
            base = bseries._china(Pd, cfg, grid, None, None)
            run = bseries._china(Pd, cfg, grid, dict(mi.c_A), base)
            L = lv.china_levels(Pd, cfg, grid, base, run, draw_ids=ids, rows=rows_lv)
            for arm, key in (("nnc", "baseline"), ("pkg", "shocked")):
                tot = L[key]["installed"]["total"]
                for y, s in STEP.items():
                    cols[f"{arm}_{y}|{nm}"] = tot[:, s]
            if cfg["model"].get("stock_def") == "fu_pen":
                from model.china import stock_pen
                cols[f"d|{nm}"] = np.broadcast_to(np.asarray(stock_pen(cfg["model"], Pd), float), (a.n,)).copy()
        frames.append(pd.DataFrame(cols))
        print(f"seed {seed} ({time.time() - t0:.0f} s)", flush=True)
    D = pd.concat(frames, ignore_index=True)
    D.to_csv(out / "draws.csv.gz", index=False)
    rows = []
    for nm in names:
        for arm in ("nnc", "pkg"):
            for y in STEP:
                x = D[f"{arm}_{y}|{nm}"].to_numpy(float)
                r = x / D[f"{arm}_{y}|headline"].to_numpy(float)
                rows.append(dict(definition=nm, arm=arm, year=y, stat="level_mh100e", **_q(x)))
                rows.append(dict(definition=nm, arm=arm, year=y, stat="ratio_to_headline_per_draw", **_q(r)))
        if f"d|{nm}" in D:
            rows.append(dict(definition=nm, arm="", year="", stat="small_cluster_value_d", **_q(D[f"d|{nm}"].to_numpy(float))))
    R = pd.DataFrame(rows)
    R["run"] = f"seeds {a.seeds} x n {a.n} at {head}"
    R.to_csv(out / "STOCK_LEVELS_raw.csv", index=False)
    (out / "meta.json").write_text(json.dumps(dict(head=head, n=a.n, seeds=seeds, defs=defs_used, entry=ENTRY,
                                                   seconds=round(time.time() - t0)), indent=1))
    print("done", round(time.time() - t0), flush=True)


def _q(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    p = np.percentile(x, (5, 50, 95)) if len(x) else (np.nan,) * 3
    return dict(p05=p[0], p50=p[1], p95=p[2], n_draws=len(x))


if __name__ == "__main__":
    main()
