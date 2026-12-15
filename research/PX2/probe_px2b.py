"""Lane PX2b: the grid's own-central probe (grid.build.probe_job, D-RS-GRID-42) for litho.N_W0 and litho.M0, seed 1 x 1,000, the two
PROBE_COMBOS, without grid.build. The range pins are skipped (probe_pins returns no kind), so only the own-central pins run.
Run from the worktree root: python probe_px2b.py <scratch dir> <out csv>"""
import os, sys
sys.path.insert(0, os.getcwd())
os.environ.setdefault("NUMBA_NUM_THREADS", "2")
import numpy as np
import pandas as pd
from grid import build
build.probe_pins = lambda prm, table, ranged_rows: (np.nan, np.nan, "")
scratch, out = sys.argv[1], sys.argv[2]
info = {"litho.N_W0": ("cts_sets_central", 377.0, None), "litho.M0": ("cts_sets_central", 13.9, None)}
part = build.probe_job((0, list(info), 1000, scratch, info))
d = pd.read_csv(part)
d.to_csv(out, index=False, float_format="%.10g")
s = d[(d.pin_kind == "own_central") & (d.side == "relative") & (d.axis == "months")] if "relative" in set(d.side) else d[d.pin_kind == "own_central"]
print(s[["param", "combo", "side", "horizon", "low", "high", "p50_low", "p50_high", "swing"]].to_string())
