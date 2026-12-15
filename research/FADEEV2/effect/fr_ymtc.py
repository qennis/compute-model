"""Lane FADEREACH, note 214 task 1 and D-RS-FADE-06j: the YMTC replay (configs/ymtc.yaml, pipeline.validation.episodes.YMTC) on the
first n draws of its sampler under fade_form continuous, fade_form reach (headline tiers; china.reach copied from the toy config so the
flag can bite) and service_mode none (no service fade). Output under the cut over the no-cut path at 2023Q4 / 2024Q4 / 2025Q4 / 2026Q1
(quarter steps 4 / 8 / 12 / 13). Loss = 1 - that ratio, in points; the service fade's share is PAIRED: per draw, the loss under
continuous minus the loss under service_mode none, on the same draw. Writes a CSV. Run from the repository root:
<py> research/FADEEV2/effect/fr_ymtc.py out.csv n"""
import copy
import csv
import os
import sys

sys.path.insert(0, os.getcwd())
import numpy as np  # noqa: E402
import yaml  # noqa: E402

from model.core import values  # noqa: E402
from pipeline.validation.episodes import EPISODES  # noqa: E402

out, n = sys.argv[1], int(sys.argv[2])
ep = EPISODES["ymtc"]
table, cfg, grid = ep.setup()
toy = yaml.safe_load(open("configs/toy.yaml"))
names, X = ep.draws(n)
FORMS = {"continuous": {"fade_form": "continuous"},
         "reach": {"fade_form": "reach", "cal_reach_F": "all", "cal_reach_O": "none", "reach_coupling": "F"},
         "service_mode none": {"service_mode": "none"}}
Q = (("2023Q4", 4), ("2024Q4", 8), ("2025Q4", 12), ("2026Q1", 13))
L = {}
for form, over in FORMS.items():
    c = copy.deepcopy(cfg)
    c["model"] = dict(c["model"], **over)
    c.setdefault("china", {})["reach"] = toy["china"]["reach"]
    ys = []
    for i in range(n):
        res = ep.china_runs(values(table, dict(zip(names, X[i]))), (table, c, grid))
        qs = grid.quarter_steps
        base = res["0"]["china"]["chip_rate"][qs]
        cut = res["US_only"]["china"]["chip_rate"][qs]
        ys.append(100 * (1 - cut / np.maximum(base, 1e-12)))
    L[form] = np.array(ys)          # loss in points, by draw and quarter
REC = {"2023Q4": "94.42%", "2024Q4": "95.43%", "2025Q4": "97.91%", "2026Q1": "98.02%"}
rows = []
for lab, j in Q:
    for meas, x in (("loss vs no-cut path, continuous", L["continuous"][:, j]),
                    ("loss vs no-cut path, reach (headline tiers)", L["reach"][:, j]),
                    ("loss vs no-cut path, service_mode none (no service fade)", L["service_mode none"][:, j]),
                    ("service fade's share of the loss: continuous - service_mode none, paired per draw", L["continuous"][:, j] - L["service_mode none"][:, j]),
                    ("reach - continuous, paired per draw", L["reach"][:, j] - L["continuous"][:, j])):
        rows.append(dict(quarter=lab, measure=meas, unit="points", p05=round(float(np.quantile(x, .05)), 2), p50=round(float(np.median(x)), 2),
                         p95=round(float(np.quantile(x, .95)), 2), record=f"YMTC utilisation {REC[lab]} (FADE-214-08, A)", draws=n))
rows.append(dict(quarter="all", measure="reading", unit="", p05="", p50="", p95="", draws=n, record=(
    "Reach is inert here (reach - continuous is 0 on every draw): configs/ymtc.yaml cuts only US etch and deposition; litho is untouched "
    "and its scanners read the 'scanner' table, not scanner_q1. The record is utilisation (no fall); the model's measure is output against "
    "the no-cut path, which includes expansion YMTC did not make (Fab 2 stalled), so part of any gap is the measure. A utilisation "
    "backtest cannot falsify a yield-channel loss (note 217): utilisation can hold while yield falls (SMIC 2025Q1), and YMTC is NAND, "
    "looser overlay than logic N+2. Every figure above is computed by this script; none is typed. CXMT: no config or replay (open item).")))
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, list(rows[0]))
    w.writeheader()
    w.writerows(rows)
for r in rows[:-1]:
    print(r["quarter"], r["measure"][:60], r["p50"], f"[{r['p05']}, {r['p95']}]")
