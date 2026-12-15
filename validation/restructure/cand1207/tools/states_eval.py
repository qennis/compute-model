"""Named-states evaluator (adapted from cand1207/rederive_eval.py, grid path). Runs inside an exported tree.
argv: root out.npz n seed combo [combo ...]. Each combo from grid.build.plan; the same seed's draws for every combo (paired).
Saves per-draw delay series (china, west, relative; installed) for each combo."""

import os
import sys
from pathlib import Path
import numpy as np

root, out, n, seed = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
combos = sys.argv[5:]
sys.path.insert(0, str(root))
os.chdir(root)
from model import bseries, core
from grid import build as gb
from pipeline.restructure import policy_run as pr

cfg0, table, grid_, lib = gb.setup()
gb.WEST_CORE_DEFAULT[0] = cfg0["model"].get("west_core", "buildout") == "stockflow"
pr.set_cut_high(table)
P_ = gb.plan(lib, cfg0)
by = {x["combo"]: x for x in P_["core"]}
print("config fade_form", cfg0["model"].get("fade_form"), flush=True)
grid = core.make_grid(cfg0["horizon"])
res = {}
for cid in combos:
    hc = by[cid]
    pair = (gb._scen(hc), hc["retal"])
    c = dict(
        cfg0,
        model=dict(cfg0["model"], **hc["cfg_model"]),
        phase2={
            "headline": pair[0],
            "allied": {pair[0]: hc["c_A"]},
            "retaliation": {"R0": {}, pair[1]: dict(gb._mi(lib, pair[1]).c_Z)},
            "report": {"grid": [list(pair)]},
        },
    )
    P = gb.batch_P(table, c, seed, n)
    ser, _ = bseries.series(P, c, grid, [pair])
    s = ser[pair]
    for k in ("delay_china_installed", "delay_west_installed", "relative_installed"):
        res[f"{cid}|{k}"] = np.asarray(s[k], dtype=float)
    print(cid, hc["cfg_model"], "q16 rel p50", float(np.median(res[f"{cid}|relative_installed"][:, 16])), flush=True)
    del ser, P
np.savez(out, **res)
