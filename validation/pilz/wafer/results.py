"""PILZ-5 (lane wafer): RESULTS.csv from the paired reference runs (validation/pilz/wafer/ref_run.py, combo ndaa_fy27_final, static
China, the article's reference path) with the lumped row (old, the model today) and model.chip_gain_form factors (new), on the same
draws (seeds 1-5 x 2,000), plus the backtest (BACKTEST.csv) and GAP_WHY_PILZ5.csv headline rows.

Run (after ref_run for both arms):  python validation/pilz/wafer/results.py --ref DIR  (DIR holds old_s<k>.csv and new_s<k>.csv)
"""

from __future__ import annotations

import argparse
import csv
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
KEYS = [  # (column, quantity, date, unit)
    ("delay_ndaa_2028", "China installed delay, FY27 NDAA package (static China)", "end-2028", "months"),
    ("delay_ndaa_2030", "China installed delay, FY27 NDAA package (static China)", "end-2030", "months"),
    ("dom_all_2027", "China domestic AI-chip output during the year, all chips, baseline", "2027", "M H100e"),
    ("dom_all_2028", "China domestic AI-chip output during the year, all chips, baseline", "2028", "M H100e"),
    ("dom_all_2030", "China domestic AI-chip output during the year, all chips, baseline", "2030", "M H100e"),
    ("dom_fu_2030", "China domestic AI-chip output during the year, frontier-usable (the export's basis), baseline", "2030", "M H100e"),
    ("dom_all_shocked_2030", "China domestic AI-chip output during the year, all chips, under the package", "2030", "M H100e"),
    ("installed_base_end2026", "China installed stock (FU), baseline", "end-2026", "M H100e"),
    ("installed_base_end2027", "China installed stock (FU), baseline", "end-2027", "M H100e"),
    ("installed_base_end2028", "China installed stock (FU), baseline", "end-2028", "M H100e"),
    ("installed_base_end2030", "China installed stock (FU), baseline", "end-2030", "M H100e"),
    ("installed_ndaa_end2030", "China installed stock (FU), under the package", "end-2030", "M H100e"),
]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--out", default=HERE)
    a = ap.parse_args(argv)
    old = pd.concat([pd.read_csv(os.path.join(a.ref, f"old_s{s}.csv")) for s in range(1, 6)], ignore_index=True)
    new = pd.concat([pd.read_csv(os.path.join(a.ref, f"new_s{s}.csv")) for s in range(1, 6)], ignore_index=True)
    assert (old[["seed", "draw"]].to_numpy() == new[["seed", "draw"]].to_numpy()).all()
    sha = os.popen(f"git -C {HERE} rev-parse --short HEAD").read().strip()
    rows = []
    for col, q, date, unit in KEYS:
        for var, x in (("old", old[col]), ("new", new[col]), ("diff", new[col] - old[col])):
            p = np.percentile(x, [5, 50, 95])
            rows.append([col, q, var, date, unit, *[round(float(v), 4) for v in p], len(x), sha,
                         "old = conv.chip_growth_q lumped (model today); new = model.chip_gain_form factors (D-PILZ-WAFER-02); paired per draw"])
    bt = pd.read_csv(os.path.join(HERE, "BACKTEST.csv"))
    sel = bt[(bt.hbm_pre2027 == "off") & (bt.quantity == "ratio_model_over_observed") & (bt.design == "fwd25") & (bt.year != 2025)]
    for _, r in sel.iterrows():
        rows.append([f"backtest_{r.series}_{r.draws}", f"backtest ratio model / observed (anchor 2025), {r.series} ({r.draws} draws)",
                     "old" if r.gain_mode == "lumped" else "new", str(r.year), "ratio", r.p05, r.p50, r.p95, r.n_draws, r.code_sha,
                     "D-PILZ-WAFER-01; HBM gate off before 2027"])
    gw = pd.read_csv(os.path.join(HERE, "GAP_WHY_PILZ5.csv"))
    for _, r in gw[gw.row != "note"].iterrows():
        for var in ("old", "new"):
            if np.isfinite(r[f"{var}_p50"]):
                rows.append([f"gapwhy_{r.row}", f"GAP_WHY row {r.row}: {r.factor.strip()}", var, "2030", "x or M H100e",
                             r[f"{var}_p05"], r[f"{var}_p50"], r[f"{var}_p95"], r.n_draws, r.code_sha,
                             f"CTS {r.cts_value}; ratio CTS/ours {r[f'{var}_ratio_cts_over_ours']}; log share of gap {r[f'{var}_log_share_of_gap']}"])
    with open(os.path.join(a.out, "RESULTS.csv"), "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["key", "quantity", "variant", "date", "unit", "p05", "p50", "p95", "n_draws", "run_or_sha", "note"])
        w.writerows(rows)


if __name__ == "__main__":
    main()
