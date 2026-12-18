"""FILL_A3.csv from the final exports grid-20261209-bb59b233 (read-only): grid_a3.py's rows (same code) plus the
delay-by-realloc-state rows (delay_china_installed[:, 8] / [:, 16], 5-95 range only), as the pack's FILL_A3 computed them.
Usage: python fill_a3.py EXPORT_DIR WORK_DIR OUT_CSV"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grid_a3  # noqa: E402
from rgids import GRID_NOTE  # noqa: E402  (MATCH_GRID_NOTE; default cov239 + CUTSTART + LAGFIX-06)

exp, work, out = sys.argv[1:4]
grid_a3.main(exp, work)
grid_a3.fill(work, out)
F = pd.read_csv(out)
rid = Path(exp).name
F["source"] = F.source.str.replace(
    "validation/restructure/artfig2/src/grid_a3.py", "validation/restructure/rgnum/src/fill_a3.py (grid_a3.py, branch restructure/combo-a5)"
)
F.loc[F.key != "delay_fold_h200_2030", "status"] = f"filled; final grid ({GRID_NOTE})"
rows = []
for s in ("none", "floor", "mix", "full"):
    x = grid_a3.load(exp, f"ndaa_fy27_final+retal_tc+realloc_{s}", "delay_china_installed")
    lab = "realloc none (static China)" if s == "none" else f"realloc {s} (assumed response)"
    for yr, c in (("2028", 8), ("2030", 16)):
        v = x[:, c]
        assert np.isfinite(v).all()
        p05, p95 = np.quantile(v, [0.05, 0.95])
        rows.append(
            dict(
                key=f"delay_realloc_{s}_{yr}",
                value_text=f"{p05:.1f}{' to ' if p05 < 0 else '-'}{p95:.1f} months",
                unit=f"months of China's installed-compute delay at end-{yr} (calendar), per run; FY27 NDAA package, {lab}; "
                f"ndaa_fy27_final+retal_tc+realloc_{s}",
                stat="5-95 range only",
                source=f"~/match_data/qexport/{rid} (D-RS-QX-01) delay_china_installed[:, {c}]; run {rid} seeds 1-5 n {v.size}",
                status=f"filled; final grid ({GRID_NOTE})",
            )
        )
F = pd.concat([F, pd.DataFrame(rows)], ignore_index=True)
F.to_csv(out, index=False)
print(F[["key", "value_text"]].to_string())
