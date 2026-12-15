"""Compare library-path arrays (a1_repro npz: '<id>[+retal_tc]|<series>' -> (N, K+1)) with the canonical run's per-draw table.
usage: canon_cmp.py <npz> <p5_draws.csv> <out.csv> id=Allied ...   (R0 for '<id>', TC for '<id>+retal_tc')"""

import sys
import numpy as np
import pandas as pd

npz, p5, out = sys.argv[1:4]
amap = dict(a.split("=", 1) for a in sys.argv[4:])
z = np.load(npz)
can = pd.read_csv(p5, float_precision="round_trip")
rows = []
for k in z.files:
    key, series = k.split("|")
    eid, _, r = key.partition("+")
    retal = "TC" if r == "retal_tc" else "R0"
    if eid not in amap:
        continue
    allied = amap[eid]
    cols = [c for c in can.columns if c.startswith(f"{allied}|{retal}|{series}|")]
    if not cols:
        continue
    qs = [int(c.rsplit("|", 1)[1]) for c in cols]
    x = z[k][:, qs]
    y = can[cols].to_numpy()
    n = min(len(x), len(y))
    x, y = x[:n], y[:n]
    eq = np.array_equal(x, y, equal_nan=True)
    d = np.nanmax(np.abs(x - y)) if not eq else 0.0
    nd = int((np.abs(x - y) > 0).any(axis=1).sum())
    rows.append(
        dict(
            entry=eid,
            paired=retal,
            canonical=f"{allied}|{retal}",
            series=series,
            draws=n,
            quarters=",".join(map(str, qs)),
            bit_for_bit=eq,
            draws_differing=nd,
            max_abs_diff=d,
        )
    )
df = pd.DataFrame(rows)
df.to_csv(out, index=False)
print(df.groupby(["series"])["bit_for_bit"].agg(["sum", "count"]))
print(df[~df.bit_for_bit].to_string(max_rows=60))
