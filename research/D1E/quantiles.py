"""Lane D1e: China baseline installed H100e by source at 2027Q1 (t=0) and 2027Q4, P10 / P50 / P90 over 5 seeds x 2,000 draws, from
pipeline.levels.extract outputs of two trees (old split, new split). Usage: quantiles.py <old_dir> <new_dir> <out.csv>"""
import sys

import numpy as np
import pandas as pd

SRC = ("domestic", "smuggled", "licensed", "compliant", "stockpile", "rented_abroad", "total")
rows = []
for tag, d in (("old", sys.argv[1]), ("new", sys.argv[2])):
    zs = [np.load(f"{d}/levels_{s}_0_2000.npz") for s in range(1, 6)]
    q = list(zs[0]["quarters"])
    for stock in ("fu", "all"):
        for h in ("2027Q1", "2027Q4"):
            j = q.index(h)
            for k in SRC:
                x = np.concatenate([z[f"{stock}/baseline/baseline/installed/{k}"][:, j] for z in zs])
                p10, p50, p90 = np.percentile(x, [10, 50, 90])
                rows.append(dict(split=tag, stock=stock, horizon=h, source=k, p10=p10, p50=p50, p90=p90))
df = pd.DataFrame(rows)
df.to_csv(sys.argv[3], index=False, float_format="%.4f")
w = df.pivot_table(index=["stock", "horizon", "source"], columns="split", values=["p10", "p50", "p90"]).round(3)
print(w.to_string())
