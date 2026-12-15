"""Side computation (figsg/alt_02): D-RS-FIGSG-03 / -03a on G2 and G8, summaries and bars. usage: python run_03.py"""

import numpy as np
import sys
import pandas as pd

sys.path.insert(0, ".")
sys.path.append(str(__import__("pathlib").Path(__file__).resolve().parents[4]))  # the repo root, for pipeline.paths
from delay_03 import delay_03

from pipeline.paths import data_dir

Q = str(data_dir() / "qexport") + "/"
CAN, RE = Q + "grid-20261209-1857fdc1/", Q + "grid-20261209-1857fdc1-realloc/"
L = lambda r, c, k: np.concatenate([np.load(f"{r}{c}/s{s}.npz")[k] for s in range(1, 6)]).astype(float)
cols = {"2027Q1": 1, "2027Q2": 2, "2028Q4": 8, "2030Q4": 16}
cases = [("G2 package", CAN, "ndaa_fy27_final+retal_tc"), ("G2 Sec. 10323", CAN, "match_ndaa10323+retal_tc")] + [
    (f"G8 {st}", RE, f"ndaa_fy27_final+retal_tc+realloc_{st}") for st in ("none", "floor", "mix", "full")
]
rows, bars, arr = [], [], {}
for name, root, c in cases:
    G, cut, ref, pk = (
        L(root, c, "delay_china_installed"),
        L(root, c, "cut").astype(int),
        L(root, c, "china_installed_total_baseline"),
        L(root, c, "china_installed_total_shocked"),
    )
    d, kind, st = delay_03(ref, pk, cut, G)
    arr[name.replace(" ", "_").replace(".", "")] = d
    rows.append(
        dict(
            figure=name,
            variant="D-RS-FIGSG-03a",
            **{f"p90_{k}": round(float(np.percentile(d[:, j], 90)), 3) for k, j in cols.items()},
            end2030_p05=round(float(np.percentile(d[:, 16], 5)), 3),
            end2030_p50=round(float(np.median(d[:, 16])), 3),
            end2030_p95=round(float(np.percentile(d[:, 16], 95)), 3),
        )
    )
    T = np.arange(17)[None, :]
    post = (T >= cut[:, None]) & np.isfinite(G)
    mono = (np.diff(ref, axis=1) >= 0).all(1)
    diff = np.abs(d - np.nan_to_num(G))
    m1 = post & mono[:, None]
    bars.append(
        dict(
            figure=name,
            nan_cells=int(np.isnan(d).sum()),
            bar1_cells=int(m1.sum()),
            bar1_off=int((diff > 1e-9)[m1].sum()),
            bar1_maxabs=float(np.nanmax(diff[m1])),
            cells_differ=int((diff > 1e-9).sum()),
            cells_differ_gt_0p01mo=int((diff > 0.01).sum()),
            bar2_abs_from_9p1=round(abs(float(np.median(d[:, 16])) - 9.1), 4) if name == "G2 package" else "",
            **st,
        )
    )
prev = pd.read_csv("ALT02_SUMMARY.csv")
prev = prev[~prev.variant.str.startswith("D-RS-FIGSG-03")]
allr = pd.concat([prev, pd.DataFrame(rows)]).sort_values(["figure", "variant"], kind="stable")
allr.to_csv("ALT02_SUMMARY.csv", index=False)
pd.DataFrame(bars).to_csv("ALT03_BARS.csv", index=False)
np.savez_compressed("delay_03.npz", **arr)
print(allr.to_string(index=False))
print(pd.DataFrame(bars).to_string(index=False))
