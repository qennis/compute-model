"""Lane D1e (D-RS-D1E-04): China baseline installed H100e by source at 2027Q1 and 2027Q4, P10 / P50 / P90 over 5 seeds x 2,000 draws, on
this tree (pipeline.levels.extract outputs in <dir>), beside D1's (dce4c50b) and D-RS-D1E-02's (da1fd900) from by_source_quantiles.csv.
Usage: quantiles4.py <dir> <out.csv>"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SRC = ("domestic", "smuggled", "licensed", "compliant", "stockpile", "rented_abroad", "total")
prev = pd.read_csv(Path(__file__).with_name("by_source_quantiles.csv"))
prev["split"] = prev.split.map({"old": "D1 (dce4c50b)", "new": "D1E-02 (da1fd900)"})
zs = [np.load(f"{sys.argv[1]}/levels_{s}_0_2000.npz") for s in range(1, 6)]
q = list(zs[0]["quarters"])
rows = []
for stock in ("fu", "all"):
    for h in ("2027Q1", "2027Q4"):
        j = q.index(h)
        for k in SRC:
            x = np.concatenate([z[f"{stock}/baseline/baseline/installed/{k}"][:, j] for z in zs])
            p10, p50, p90 = np.percentile(x, [10, 50, 90])
            rows.append(dict(split="D1E-04 (this tree)", stock=stock, horizon=h, source=k, p10=p10, p50=p50, p90=p90))
df = pd.concat([prev, pd.DataFrame(rows)], ignore_index=True)
df.to_csv(sys.argv[2], index=False, float_format="%.4f")
w = df[df.source.isin(["domestic", "smuggled", "licensed", "total"])].pivot_table(
    index=["stock", "horizon", "source"], columns="split", values=["p10", "p50", "p90"]).round(3)
print(w.to_string())
