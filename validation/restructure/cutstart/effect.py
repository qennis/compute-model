"""D-RS-CUTSTART-01 effect table: China installed delay (months) at end-2027 / 2028 / 2030, old (cut_start_floor none) -> new (statutory),
on grid.build batch_P draws (seeds 1, 2 x 1,000 = 2,000; lead slice), per combo + retal_tc; share of runs whose start quarter moved.
End of year Y = China step of 2027Q1 + 4 (Y - 2027 + 1) (start-of-quarter levels, D-RS-GRID-36); before the cut the delay is 0.
Usage: python validation/restructure/cutstart/effect.py N SEEDS OUT.csv"""

import sys
import time
import numpy as np
import pandas as pd
from grid.build import setup, batch_P, _mi
from model import bseries
from pipeline.restructure import policy_run as pr

n = int(sys.argv[1])
seeds = [int(s) for s in sys.argv[2].split(",")]
out = sys.argv[3]
cfg0, table, grid, lib = setup()
pr.set_cut_high(table)
POL = ["ndaa_fy27_final", "match_ndaa10323", "match_s4281"]
STEP = {"end-2027": 4, "end-2028": 8, "end-2030": 16}  # China start-of-quarter: end of 2027Q4 = step 4 (D-RS-GRID-36)
rz = dict(_mi(lib, "retal_tc").c_Z)
rows = []
t0 = time.time()
acc = {}
for rule in ("none", "statutory"):
    for pol in POL:
        mi = _mi(lib, pol)
        cfg = dict(
            cfg0,
            model=dict(cfg0["model"], **mi.cfg_model, cut_start_floor=rule),
            phase2={"headline": pol, "allied": {pol: dict(mi.c_A)}, "retaliation": {"R0": {}, "retal_tc": rz}, "report": {"grid": [[pol, "retal_tc"]]}},
        )
        for s in seeds:
            P = batch_P(table, cfg, s, n)
            ser, _ = bseries.series(P, cfg, grid, [(pol, "retal_tc")])
            cut = bseries.cut_steps(bseries.derived(P, cfg), grid) // grid.spq
            d = ser[(pol, "retal_tc")]["delay_china_installed"]
            for lab, st in STEP.items():
                k = st - cut
                v = np.where(k >= 0, d[np.arange(n), np.clip(k, 0, d.shape[1] - 1)], 0.0)
                acc.setdefault((rule, pol, lab), []).append(v)
            acc.setdefault((rule, pol, "cut"), []).append(cut)
        print(rule, pol, round(time.time() - t0), flush=True)
for pol in POL:
    moved = np.mean(np.concatenate(acc[("none", pol, "cut")]) != np.concatenate(acc[("statutory", pol, "cut")]))
    for lab in STEP:
        r = dict(combo=f"{pol}+retal_tc", horizon=lab)
        for rule, tag in (("none", "old"), ("statutory", "new")):
            v = np.concatenate(acc[(rule, pol, lab)])
            r |= {f"{tag}_p50": np.median(v), f"{tag}_p05": np.quantile(v, 0.05), f"{tag}_p95": np.quantile(v, 0.95)}
        r["share_start_moved"] = moved
        r["draws"] = len(v)
        rows.append(r)
df = pd.DataFrame(rows)
df.to_csv(out, index=False, float_format="%.3f")
print(df.to_string(float_format="%.2f"))
