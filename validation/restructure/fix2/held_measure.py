"""D-RS-FIX2-03a: model.scarce_life_held true vs false on seed 1 x N draws (the grid draw index), the headline pair (M x TC) x realloc
none / floor / mix / full, numpy path: the share of draw-steps where the removal acts, relative months q8 / q16 / q28 (paired held - unheld
p05 / p50 / p95, max |d|), China N_Z and C (H100e) at q16 / q28 (held / unheld - 1). python validation/restructure/fix2/held_measure.py 1000
"""

import sys
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
import numpy as np
import pandas as pd
from grid import build as gb
from model import bseries, bchina, bchina_jit as jit
from pipeline.restructure import policy_run as pr

n = int(sys.argv[1])
cfg0, table, grid, lib = gb.setup()
pr.set_cut_high(table)
Pl = gb.plan(lib, cfg0)
cs = [
    c
    for c in Pl["core"]
    if (c["policy"], c["retal"]) == gb.HEADLINE
    and len(c["responses"]) == 1
    and c["responses"][0] in ("realloc_none", "realloc_floor", "realloc_mix", "realloc_full")
]
P = gb.batch_P(table, cfg0, 1, n)
jit.ON = False
rows = []
for c in cs:
    pair = (gb._scen(c), c["retal"])
    retal = {"R0": {}, c["retal"]: dict(gb._mi(lib, c["retal"]).c_Z)}
    R = {}
    for held in (True, False):
        cfg = dict(
            cfg0,
            model=dict(cfg0["model"], **c["cfg_model"], scarce_life_held=held),
            phase2={"headline": pair[0], "allied": {pair[0]: c["c_A"]}, "retaliation": retal, "report": {"grid": [list(pair)]}},
        )
        bchina.HELD_LOG = []
        cache = {}
        ser, _ = bseries.series(P, cfg, grid, [pair], cache=cache)
        Pd = bseries.derived(P, cfg)
        _, _, cz, _ = bseries.run_pairs(Pd, cfg, grid, [pair], cache=cache)
        acts = sum(bchina.HELD_LOG) / 2
        bchina.HELD_LOG = None  # run_pairs re-runs the scenario (cache unused): counted twice
        cut = bseries.cut_steps(Pd, grid)
        d = {"acts": acts}
        for q in (8, 16, 28):
            d[f"rel_q{q}"] = ser[pair]["relative_installed"][:, q]
        z = cz[pair[0]]
        for k in ("N_Z", "C"):
            A = np.asarray(z[k])
            A = A if A.shape[0] == n else A.T
            for q in (16, 28):
                idx = np.minimum(cut + q * grid.spq, A.shape[1] - 1).astype(int)
                d[f"{k}_q{q}"] = A[np.arange(n), idx]
        d["T"] = A.shape[1]
        R[held] = d
    h, u = R[True], R[False]
    row = dict(combo=c["combo"], realloc=c["responses"][0], n=n, removal_acts_share=h["acts"] / (n * h["T"]))
    for q in (8, 16, 28):
        dd = h[f"rel_q{q}"] - u[f"rel_q{q}"]
        row[f"rel_q{q}_p50"] = np.median(h[f"rel_q{q}"])
        row[f"rel_q{q}_paired_p05"], row[f"rel_q{q}_paired_p50"], row[f"rel_q{q}_paired_p95"] = np.quantile(dd, [0.05, 0.5, 0.95])
        row[f"rel_q{q}_paired_maxabs"] = np.abs(dd).max()
    for k in ("N_Z", "C"):
        for q in (16, 28):
            r = h[f"{k}_q{q}"] / u[f"{k}_q{q}"] - 1
            row[f"cn_{k}_q{q}_rel_p50"], row[f"cn_{k}_q{q}_rel_maxabs"] = np.median(r), np.abs(r).max()
    rows.append(row)
    print(row, flush=True)
pd.DataFrame(rows).to_csv(ROOT / "validation" / "restructure" / "fix2" / "HELD_MEASURE.csv", index=False, float_format="%.6g")
