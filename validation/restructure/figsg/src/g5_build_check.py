"""G5_BUILD_CHECK.csv: every baseline array of the 8 Dec export (grid-20261208-f247787f-qx) vs this build's canonical export (build_cfg),
max abs / rel difference and end-column medians. usage: g5_build_check.py OUT_DIR
The 8 Dec export ($MATCH_G5_OLD_EXPORT, default <data_dir>/qexport/grid-20261208-f247787f-qx) was deleted in Dec 2026: when it is
missing the script says so and exits 0 without writing (run_pack.sh then copies no G5_BUILD_CHECK.csv)."""

import csv
import os
import sys
from pathlib import Path
import numpy as np
from build_cfg import CANON, RUN, Q

OLD = Path(os.environ.get("MATCH_G5_OLD_EXPORT") or Q / "grid-20261208-f247787f-qx").expanduser()
if not (OLD / "baseline/s1.npz").exists():
    print(f"G5_BUILD_CHECK SKIPPED: the 8 Dec export {OLD} is gone (set MATCH_G5_OLD_EXPORT to compare against another export)")
    sys.exit(0)
L = lambda r, k: np.concatenate([np.load(r / "baseline" / f"s{s}.npz")[k] for s in range(1, 6)]).astype(float)
keys = sorted(set(np.load(OLD / "baseline/s1.npz").files) & set(np.load(CANON / "baseline/s1.npz").files))
rows = []
for k in keys:
    a, b = L(OLD, k), L(CANON, k)
    if a.shape != b.shape or a.ndim not in (1, 2):
        continue
    a, b = a.reshape(len(a), -1), b.reshape(len(b), -1)
    with np.errstate(all="ignore"):
        rel = np.nanmax(np.abs(b - a) / np.maximum(np.abs(a), 1e-12))
    rows.append(
        dict(
            array=k,
            old_run=f"{OLD.name} (stock_def fu)",
            new_run=f"{RUN} (stock_def fu)",
            max_abs_diff=float(np.nanmax(np.abs(b - a))),
            max_rel_diff=float(rel),
            median_last_col_old=float(np.nanmedian(a[:, -1])),
            median_last_col_new=float(np.nanmedian(b[:, -1])),
        )
    )
out = Path(sys.argv[1]) / "G5_BUILD_CHECK.csv"
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(len(rows), "arrays ->", out)
