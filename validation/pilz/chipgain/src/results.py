"""PILZ-1234 lane 4 (chipgain): RESULTS.csv from run_paired.py's draws, old vs new paired per draw, one block per change (series alone,
packaging alone, both), plus the lane's rate rows (CHINA_RATE.csv, the params) and the reproduction check against the article's A2 draws.

Usage (worktree root): python validation/pilz/chipgain/src/results.py --runs DIR [--a2 PATH/A2_draws.csv]
Columns: key, quantity, variant (old | new | diff), date, unit, p05, p50, p95, n_draws, run_or_sha, note.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

D = Path(__file__).resolve().parents[1]
ROOT = D.parents[2]
CHANGES = {"series": "chip_growth_basis: series", "pkg": "pkg_penalty: four_die", "both": "chip_growth_basis: series + pkg_penalty: four_die"}
DELAY_UNIT = "months behind China's no-new-controls path (frontier-usable installed)"
STOCK_UNIT = "M H100e (China installed total, N_Z / rate0 x conv.output_mh100e_q as the grid export china_installed_total)"


def q(x):
    x = np.asarray(x, dtype=float)
    return np.quantile(x, [0.05, 0.5, 0.95])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--a2", default="")
    a = ap.parse_args(argv)
    runs = Path(a.runs)
    meta = json.loads((runs / "meta.json").read_text())
    d = pd.concat([pd.read_parquet(f) for f in sorted(runs.glob("draws_s*.parquet"))], ignore_index=True)
    tag = f"run_paired {meta['git_head']}{'+dirty' if meta['dirty_tracked'] else ''}, seeds {meta['seeds']} x {meta['n']}"
    rows = []

    def add(key, quantity, variant, date, unit, x, note=""):
        p = q(x)
        rows.append(dict(key=key, quantity=quantity, variant=variant, date=date, unit=unit, p05=p[0], p50=p[1], p95=p[2], n_draws=len(x),
                         run_or_sha=tag, note=note))

    qty = [(f"delay_ndaa_{y}", f"delay_{y}", f"end-{y}Q4", DELAY_UNIT, "China's delay under ndaa_fy27_final") for y in ("2028", "2030")]
    for y in ("2026", "2027", "2028", "2030"):
        qty.append((f"stock_base_{y}", f"stock_base_{y}", f"end-{y}", STOCK_UNIT, "China's stock, no new controls"))
        qty.append((f"stock_ndaa_{y}", f"stock_ndaa_{y}", f"end-{y}", STOCK_UNIT, "China's stock under ndaa_fy27_final"))
    for ch, label in CHANGES.items():
        if f"{ch}_delay_2030" not in d:
            continue
        for key, col, date, unit, what in qty:
            old, new = d[f"old_{col}"].to_numpy(), d[f"{ch}_{col}"].to_numpy()
            k = f"{ch}.{key}"
            add(k, what, "old", date, unit, old, "released flags")
            add(k, what, "new", date, unit, new, label)
            add(k, what, "diff", date, unit, new - old, f"new - old per draw ({label})")
            if col.startswith("stock"):
                add(k + ".ratio", what, "diff", date, "new / old per draw", new / old, f"ratio per draw ({label})")
    # the rates (Monte Carlo of the ruling) and the parameter rows
    cr = pd.read_csv(D / "CHINA_RATE.csv").set_index("component")
    params = pd.read_csv(ROOT / "params/china_conversion.csv").set_index("param")
    for comp, unit, note in (("near_q", "per quarter", "conv.chipser.near_q, 2027 to conv.growth_break_yr (Monte Carlo of the ruling, D-PILZ-CHIPGAIN-03)"),
                             ("late_q", "per quarter", "conv.chipser.late_q, after the break")):
        r = cr.loc[comp]
        rows.append(dict(key=f"rate.{comp}", quantity="growth in compute per chip made (per unit of fab capacity)", variant="new", date="",
                         unit=unit, p05=r.p05, p50=r.p50, p95=r.p95, n_draws=200000, run_or_sha="CHINA_RATE.csv", note=note))
    rows.append(dict(key="rate.near_q", quantity="growth in compute per chip made", variant="old", date="", unit="per quarter",
                     p05=np.nan, p50=0.1, p95=np.nan, n_draws=np.nan, run_or_sha="params/china_conversion.csv",
                     note="conv.chip_growth_q PERT 0.01|0.1|0.2 (draws 5/50/95 about 0.043|0.101|0.161); late = x conv.growth_late_share 0|0.33|1"))
    for prm in ("conv.chipser.near_q", "conv.chipser.late_q", "conv.pkg4.loss", "conv.pkg4.start_yr", "conv.pkg4.ramp_q", "conv.chip_growth_q"):
        r = params.loc[prm]
        rows.append(dict(key=f"param.{prm}", quantity="parameter row (PERT low | mode | high, written in p05 | p50 | p95)", variant="new" if "chip_growth_q" not in prm else "old",
                         date="", unit=r.unit, p05=r.value_low, p50=r.value_central, p95=r.value_high, n_draws=np.nan, run_or_sha="params/china_conversion.csv",
                         note="ends are the PERT bounds, not 5th / 95th"))
    # the old variant reproduces the article's A2 draws exactly
    if a.a2:
        A2 = pd.read_csv(a.a2)
        m = d.merge(A2[["seed", "draw", "delay_ndaa_2028", "delay_ndaa_2030"]], on=["seed", "draw"], how="inner")
        for y in ("2028", "2030"):
            diff = np.abs(m[f"old_delay_{y}"] - m[f"delay_ndaa_{y}"]).max()
            rows.append(dict(key=f"check.a2_repro_{y}", quantity="max |old - article A2 delay_ndaa| over matched draws", variant="diff",
                             date=f"end-{y}Q4", unit="months", p05=np.nan, p50=diff, p95=np.nan, n_draws=len(m), run_or_sha=a.a2,
                             note="float noise only: the old flags equal the release-clean HEAD code (ed1c2050) bit for bit (checked on seed 1 x 300); HEAD itself differs from the bb59b233 article draws by <= 4e-15 months"))
    out = pd.DataFrame(rows)
    out.to_csv(D / "RESULTS.csv", index=False, float_format="%.6g")
    show = out[out.key.str.contains("delay|stock_ndaa_2030|check|rate")]
    print(show[["key", "variant", "p05", "p50", "p95", "n_draws"]].to_string(index=False))


if __name__ == "__main__":
    main()
