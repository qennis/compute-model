"""China's calendar-2027 AI-chip additions by source, in M H100e, on the headline's no-controls (baseline) run: the levels
post-processor's added_q (pipeline/levels/china.py) summed over 2027Q1-2027Q4, as grid/build.py computes the GRID's China levels
(same setup, same draws: seeds 1-5 x 2,000). Saves per-draw sums by source and the GRID check values.
usage: d1_eval.py --root TREE --out X.npz"""
from __future__ import annotations
import argparse, os, sys
from pathlib import Path
import numpy as np


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    ap.add_argument("--stock-def", default="", help="override model.stock_def (all: every chip, CTS's counting basis)")
    a = ap.parse_args()
    root = Path(a.root).resolve()
    sys.path.insert(0, str(root)); os.chdir(root)
    from model import bseries, core
    from grid import build as gb
    from pipeline.restructure import policy_run as pr
    from pipeline.levels import china as lv
    cfg0, table, grid_, lib = gb.setup()
    pr.set_cut_high(table)
    by = {x["combo"]: x for x in gb.plan(lib, cfg0)["core"]}
    hc = by["+".join(gb.HEADLINE)]
    pair = (gb._scen(hc), hc["retal"])
    c = dict(cfg0, model=dict(cfg0["model"], **hc["cfg_model"]),
             phase2={"headline": pair[0], "allied": {pair[0]: hc["c_A"]}, "retaliation": {"R0": {}, pair[1]: dict(gb._mi(lib, pair[1]).c_Z)},
                     "report": {"grid": [list(pair)]}})
    if a.stock_def:
        c = dict(c, model=dict(c["model"], stock_def=a.stock_def))
    grid = core.make_grid(cfg0["horizon"])
    labels = [grid.labels[s] for s in grid.quarter_steps]
    q27 = [labels.index(f"2027Q{i}") for i in (1, 2, 3, 4)]
    rows = lv.load_rows()
    res = {}
    for seed in a.seeds:
        P = gb.batch_P(table, c, seed, a.n)
        Pd = bseries.derived(P, c)
        base = bseries._china(Pd, c, grid, None, None)
        ids = np.column_stack([np.full(a.n, seed), np.arange(a.n)])
        L = lv.china_levels(Pd, c, grid, base, None, draw_ids=ids, rows=rows)
        for src, v in L["baseline"]["added_q"].items():
            v = np.asarray(v, dtype=float)
            res[f"added2027|{src}_s{seed}"] = v[:, q27].sum(axis=1)
            res[f"added2027Q1|{src}_s{seed}"] = v[:, q27[0]]
        del P, Pd, base, L
    np.savez(a.out, **res)
    print("domestic 2027 p50", float(np.median(np.concatenate([res[f"added2027|domestic_s{s}"] for s in a.seeds]))))
    print("total 2027 p50", float(np.median(np.concatenate([res[f"added2027|total_s{s}"] for s in a.seeds]))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
