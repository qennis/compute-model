"""Lane PX2b: the same own-central probe as probe_px2b.py on the table before the lane (litho.N_W0 325|390|445, litho_cn.vintage.2021-24
16 / 21 / 56 / 90), to check that the direct call reproduces the grid's before figures (-0.13 / +0.31 months at q16)."""
import os, sys
sys.path.insert(0, os.getcwd())
os.environ.setdefault("NUMBA_NUM_THREADS", "2")
import numpy as np
import pandas as pd
from grid import build
build.probe_pins = lambda prm, table, ranged_rows: (np.nan, np.nan, "")
_setup = build.setup
OLD = {"litho.N_W0": (325, 390, 445), "litho_cn.vintage.2021": (None, 16, None), "litho_cn.vintage.2022": (None, 21, None),
       "litho_cn.vintage.2023": (None, 56, None), "litho_cn.vintage.2024": (None, 90, None)}
def setup_old():
    cfg, table, grid, lib = _setup()
    for p, (lo, c, hi) in OLD.items():
        table.loc[p, "value_central"] = c
        if lo is not None:
            table.loc[p, "value_low"], table.loc[p, "value_high"] = lo, hi
    return cfg, table, grid, lib
build.setup = setup_old
scratch, out = sys.argv[1], sys.argv[2]
info = {"litho.N_W0": ("cts_sets_central", 377.0, None), "litho.M0": ("cts_sets_central", 13.9, None)}
d = pd.read_csv(build.probe_job((0, list(info), 1000, scratch, info)))
d.to_csv(out, index=False, float_format="%.10g")
s = d[(d.pin_kind == "own_central") & (d.side == "relative") & (d.combo == "match_s4281+retal_tc+realloc_none")]
print(s[["param", "horizon", "low", "high", "p50_low", "p50_high", "swing"]].to_string())
