"""Parameter draws for the CTS comparison: the canonical grid's own sampler (grid.build.batch_P on the lead
configuration's table), seeds 1-5 x 2,000 draws, as the grid build draws them. Run from the freeze tree root.
Writes per-parameter quantiles (p05, p50, p95) to the path given.
usage (from the tree root, the tree whose grid/build.py made the grid): python <repo>/validation/pilz/merge_cts/scripts/param_draws.py WORK/PARAM_DRAWS.csv"""
import sys, csv
if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
    print(__doc__)
    sys.exit(0 if sys.argv[1:] in (["-h"], ["--help"]) else 2)
import numpy as np
sys.path.insert(0, '.')
from grid import build

NAMES = ["litho.N_W0", "litho.M0", "litho_cn.vintage.2016", "litho_cn.vintage.2019", "litho_cn.vintage.2020",
         "litho_cn.vintage.2021", "litho_cn.vintage.2022", "litho_cn.vintage.2023", "litho_cn.vintage.2024",
         "litho_cn.vintage.2025", "litho_cn.vintage.2026",
         "conv.output_mh100e_q", "hbm.headroom", "stock.cover_months", "nonfab.smuggled.share",
         "nonfab.rented.share", "nonfab.rented.rule_reach", "west_core.h100e_per_b300e", "conv.rent_stock0"]
cfg, table, grid, lib = build.setup()
cols = {n: [] for n in NAMES}
for seed in (1, 2, 3, 4, 5):
    P = build.batch_P(table, cfg, seed, 2000)
    for n in NAMES:
        v = P.get(n, float(table.value_central[n]) if n in table.index else np.nan)
        cols[n].append(np.broadcast_to(np.asarray(v, float), (2000,)).copy())
out = []
for n in NAMES:
    x = np.concatenate(cols[n])
    out.append(dict(param=n, n=x.size, p05=np.quantile(x, .05), p50=np.quantile(x, .5), p95=np.quantile(x, .95),
                    p10=np.quantile(x, .10), p90=np.quantile(x, .90), share_below_1=float((x < 1).mean()), table_low=table.value_low.get(n), table_central=table.value_central.get(n),
                    table_high=table.value_high.get(n)))
x = 4 * np.concatenate(cols["conv.output_mh100e_q"])
out.append(dict(param="derived: 4 x conv.output_mh100e_q (domestic output, M H100e a year at 2027Q1)", n=x.size,
                p05=np.quantile(x, .05), p50=np.quantile(x, .5), p95=np.quantile(x, .95), p10=np.quantile(x, .10), p90=np.quantile(x, .90),
                share_below_1=float((x < 1).mean()), table_low="", table_central="", table_high=""))
with open(sys.argv[1], "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0]))
    w.writeheader(); w.writerows(out)
print(open(sys.argv[1]).read())
