"""h200_uplift_2027 as the modelled net add: (ndaa_fy27_final_h200 - ndaa_fy27_final) installed total at end-2027
over China's end-2026 installed compute (baseline, own: total less rented abroad), per run, final exports; plus the nominal ratio on
the drawn stock h200.hk_stock_m (x conv.h100e_per_h200) over the same base, before netting against the licensed flow and the cap.
Usage: python h200_uplift.py QEXPORT OUT_JSON"""

import json
import sys
import numpy as np

qx, out = sys.argv[1:3]
S = (1, 2, 3, 4, 5)
ld = lambda c, k: np.concatenate([np.load(f"{qx}/{c}/s{s}.npz")[k] for s in S])  # noqa: E731
base = ld("baseline", "china_installed_total_baseline")[:, 0] - ld("baseline", "china_installed_rented_abroad_baseline")[:, 0]
h = ld("ndaa_fy27_final_h200+retal_tc", "china_installed_total_shocked")[:, 4]
p = ld("ndaa_fy27_final+retal_tc", "china_installed_total_shocked")[:, 4]
lh = ld("ndaa_fy27_final_h200+retal_tc", "china_installed_licensed_shocked")[:, 4] - ld("ndaa_fy27_final+retal_tc", "china_installed_licensed_shocked")[:, 4]
ids = ld("baseline", "draw_ids")
from grid import build as gb  # noqa: E402

cfg0, table, grid, lib = gb.setup()
stock = np.concatenate([np.asarray(gb.batch_P(table, cfg0, s, 2000)["h200.hk_stock_m"], float) for s in S])
q = lambda x: [float(v) for v in np.quantile(x, [0.05, 0.5, 0.95])]  # noqa: E731
tot = ld("baseline", "china_installed_total_baseline")[:, 0]
R = dict(
    net_add_share_total=q((h - p) / tot),
    nominal_ratio_total=q(stock / tot),
    net_add_share=q((h - p) / base),
    net_add_mh100e=q(h - p),
    licensed_stock_diff=q(lh),
    share_zero=float(np.mean(np.abs(h - p) < 1e-9)),
    nominal_ratio=q(stock / base),
    stock_m=q(stock),
    base_end2026=q(base),
    step="china_level step 4 = end-2027Q4; step 0 = end-2026",
)
json.dump(R, open(out, "w"), indent=1)
print(json.dumps(R, indent=1))
