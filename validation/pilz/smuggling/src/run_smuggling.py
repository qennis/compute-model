"""PILZ-1234 lane 1 (smuggling): the smuggled stream anchored on global AI-chip volume (model.smuggled_anchor world) against the
rule before (fab), on the FY27 NDAA package (ndaa_fy27_final, R0: static China, no retaliation; US on its no-new-controls path),
paired per draw (D-PILZ-SMUGGLING-01..).

Usage (worktree root):
  PYTHONPATH=$PWD OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 python -W ignore validation/pilz/smuggling/src/run_smuggling.py \
      --out DIR [--seeds 1 2 3 4 5] [--n 2000] [--inject name=lo,mid,hi ...]

Same code path as validation/restructure/artfig2/src/a2_a4_a7.py (A2: delay_ndaa_2028 / delay_ndaa_2030, the article's keys): gb.setup,
gb.batch_P, bseries._china for the no-new-controls baseline and the package, 3 x bseries.lag on the installed level by calendar
quarter (step 8 = end-2028Q4, step 16 = end-2030Q4); q16 / q28 = the same matrix at cut + 16 / cut + 28 (grid.build's export map);
China's installed stock in M H100e from pipeline.levels.china.china_levels (frontier-usable, the grid's h100e line; step s = end of
label s - 1: 0 end-2026, 4 end-2027, 8 end-2028, 16 end-2030). Writes DIR/DRAWS.csv (per draw), DIR/FLOWS.csv (per draw and
year: world volume and the gross smuggled stream, no-new-controls path) and DIR/meta.json; summarise.py writes the committed CSVs.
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
CSA = "csa_ndaa10301"
ANCHORS = ("fab", "world")
STEPS = {"2028": 8, "2030": 16}
STOCK_STEPS = {"2026": 0, "2027": 4, "2028": 8, "2030": 16}
QK = (16, 28)
YEARS = (2026, 2027, 2028, 2029, 2030)


def flows(p, cfg, grid, anchor):
    """(N, Q) gross smuggled stream (M H100e a quarter, the no-new-controls path, before any reach) and world volume (N, Q) on the
    calendar 2022Q4 .. the grid's end, as the model builds them (china.smuggled_world_stream / the two-phase share rows)."""
    from model import west_core
    from model.china import SMUGGLED_ANCHOR_OFFSET_Q

    N = len(np.ravel(p["nonfab.smuggled.share"]))
    S0, _, CN, years, c0 = west_core.shipments({k: np.ravel(v) for k, v in p.items() if k.startswith("west_core.")}, cfg, grid, {}, N)
    W = (S0 + CN) * np.ravel(p["west_core.h100e_per_b300e"])[:, None] / 1e6
    q = np.arange(W.shape[1]) - c0  # quarters since 2027Q1 (negative before)
    col = lambda k: np.ravel(p[k])[:, None]  # noqa: E731
    if anchor == "world":
        sh = (
            col("nonfab.smuggled.world_share")
            * (1 + col("nonfab.smuggled.world_drift_near")) ** (SMUGGLED_ANCHOR_OFFSET_Q + np.minimum(q, 4.0))
            * (1 + col("nonfab.smuggled.world_drift_late")) ** np.maximum(q - 4.0, 0.0)
        )
        X = sh * W
    else:
        X = (
            col("nonfab.smuggled.share")
            * (1 + col("nonfab.smuggled.growth_q_near")) ** np.minimum(q, 4.0)
            * (1 + col("nonfab.smuggled.growth_q_late")) ** np.maximum(q - 4.0, 0.0)
            * col("nonfab.x_unit_mh100e")
        )
        X = np.where(q[None, :] >= 0, X, np.nan)  # the rule before has no flow before 2027Q1
    return X, W, years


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
    mi_csa = gb._mi(lib, CSA)
    D, F = [], []
    for seed in a.seeds:
        P = gb.batch_P(table, cfg0, seed, a.n)
        ids = np.column_stack([np.full(a.n, seed), np.arange(a.n)])
        cols = {"seed": np.full(a.n, seed), "draw": np.arange(a.n)}
        cut = bseries.cut_steps(P, grid)
        cols["cut_step"] = cut
        for anchor in ANCHORS:
            extra = {"smuggled_anchor": "world"} if anchor == "world" else {}  # fab: the reference config exactly (no key)
            cfg = dict(cfg0, model=dict(cfg0["model"], **mi.cfg_model, **extra))
            Pd = bseries.derived(P, cfg)
            base = bseries._china(Pd, cfg, grid, None, None)
            run = bseries._china(Pd, cfg, grid, dict(mi.c_A), base)
            zs, z0 = bseries._level(run, "installed")[:, qs], bseries._level(base, "installed")[:, qs]
            Dm = 3 * bseries.lag(zs, z0, lag_basis(cfg))[0]
            for y, s in STEPS.items():
                cols[f"delay_ndaa_{y}_{anchor}"] = Dm[:, s]
            for k in QK:
                cols[f"delay_q{k}_{anchor}"] = Dm[np.arange(a.n), cut + k]
            L = lv.china_levels(Pd, cfg, grid, base, run, draw_ids=ids, rows=rows_lv)
            for lev in ("baseline", "shocked"):
                I = L[lev]["installed"]
                for y, s in STOCK_STEPS.items():
                    cols[f"stock_{lev}_{y}_{anchor}"] = I["total"][:, s]
                    cols[f"stock_smuggled_{lev}_{y}_{anchor}"] = I["smuggled"][:, s]
            # the Chip Security Act alone (csa_ndaa10301, the A2 key delay_csa10301_<y>) on the same baseline
            run_csa = bseries._china(Pd, cfg, grid, dict(mi_csa.c_A), base)
            Dc = 3 * bseries.lag(bseries._level(run_csa, "installed")[:, qs], z0, lag_basis(cfg))[0]
            for y, s in STEPS.items():
                cols[f"delay_csa_{y}_{anchor}"] = Dc[:, s]
            X, W, years = flows(P, cfg, grid, anchor)
            for y in YEARS:
                sel = years == y
                F.append(
                    pd.DataFrame(
                        {
                            "seed": seed,
                            "draw": np.arange(a.n),
                            "anchor": anchor,
                            "year": y,
                            "world_h100e_m": W[:, sel].sum(axis=1),
                            "smuggled_h100e_m": X[:, sel].sum(axis=1),
                        }
                    )
                )
            del base, run, run_csa, L
        # the CSA's in-force step: the package's smuggled lever, cut step + its lag rounded (china.simulate's certified())
        lag = np.asarray(P[mi.c_A["lag:CHIPS_smuggled"]], dtype=float)
        csa = cut + np.array([grid.steps(v) for v in lag])
        cols["csa_step"] = csa
        D.append(pd.DataFrame(cols))
        print(f"seed {seed} ({time.time() - t0:.0f} s)", flush=True)
    DD, FF = pd.concat(D, ignore_index=True), pd.concat(F, ignore_index=True)
    labels = [grid.labels[s] for s in qs]
    DD["csa_quarter"] = [labels[i] if i < len(labels) else "after" for i in DD.csa_step]
    DD["cut_quarter"] = [labels[i] for i in DD.cut_step]
    DD.to_csv(out / "DRAWS.csv", index=False)
    FF.to_csv(out / "FLOWS.csv", index=False)
    meta = dict(git_head=head, tree_dirty=dirty, seeds=a.seeds, n=a.n, inject=a.inject, entry=PKG, seconds=round(time.time() - t0))
    (out / "meta.json").write_text(json.dumps(meta, indent=1))
    print(f"done {meta['seconds']} s", flush=True)


if __name__ == "__main__":
    main()
