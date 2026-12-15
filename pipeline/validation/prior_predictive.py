"""Prior predictive checks on the baseline: do the baseline's draws reproduce known 2023-26 observables?

The observables come from research finished after the parameters were first set (research/Q4, Q4/Q6; verified claims, graded).
Several input checks' rows have since been derived from the same research (conv.N_Z0_quarters, conv.chip_growth_q and
conv.fu.use_share cite Q4 proposals), so those checks are no longer independent. Two kinds of check, labelled as such:
- output checks: the baseline's own outputs, simulated for every draw of the canonical ensemble (main config, lead slice), against
  an observed value and range: China's installed AI compute growth a quarter in the first year, and the non-domestic share of
  what China adds in 2027;
- input checks: a parameter's prior against an independent estimate of the same quantity (starting stock in quarters of output,
  retirement, per-chip growth, use share).
For each: the observed value and range, the evidence ids, the prior predictive 5/50/95% quantiles, the PIT (share of draws below
the observed value; near 0 or 1 means the prior misses it), and whether the observed central lies inside the 90% interval.

Usage: python -m pipeline.validation.prior_predictive [--draws 1000] [--workers 6]
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "validation" / "results"
_C: dict = {}

OUTPUT_CHECKS: list[dict[str, Any]] = [
    dict(
        check="China's installed AI compute, growth a quarter in the first year of the baseline (2027Q1-2028Q1)",
        kind="output",
        quantity="compute_growth_q",
        observed=0.125,
        low=0.10,
        high=0.17,
        evidence=["Q4-D-001"],
        grade="C",
        note="Q4: in-China stock 2.30M H100e at end-2025 and 2.91M by mid-2026 (verified) is 12.5% a quarter; to 2027Q1 (4.65M, P10-P90 4.23-5.12, with a "
        "2026H2 projection, grade D) 13-17%. The model counts all streams (non-fab included); the observation is in-China only.",
    ),
    dict(
        check="Non-domestic share of what China adds to its compute in 2027 (licensed, smuggled, stockpiled and rented over all additions)",
        kind="output",
        quantity="nonfab_share_2027",
        observed=0.48,
        low=0.26,
        high=0.67,
        evidence=["Q6-D-001", "Q6-D-002", "Q4-D-006"],
        grade="C/D",
        note="Q6 flows entering 2027, as multiples of domestic output a quarter: rented 0.55 (0.25-1.1), smuggled 0.3 (0.1-0.8), licensed in the ration state "
        "0.07 (0.01-0.15, B9b): 0.92 / (1 + 0.92) = 0.48 (ends 0.36 -> 0.26, 2.05 -> 0.67).",
    ),
]
INPUT_CHECKS: list[dict[str, Any]] = [
    dict(
        check="Starting chip stock at end-2026 (the model's t=0) in quarters of 2027Q1 domestic output (all chips, in China and offshore)",
        kind="input",
        param="conv.N_Z0_quarters",
        observed=14.6,
        low=5.3,
        high=31.4,
        evidence=["Q4-D-003"],
        grade="C/D",
        note="Q4's Monte Carlo read at end-2026 (D-RS-D1T-01, pipeline/levels/stock0_date.py): P50 14.6 (P10-P90 12.2-17.3), corners 5.3-31.4; at the "
        "end of 2027Q1 16.4 (14.0-19.2), corners 6.1-35; proposal 9 / 16 / 28 re-dated 7.2 / 14.2 / 26.2.",
    ),
    dict(
        check="Chip retirement a quarter (physical loss plus economic exit; the row read under model.retire_mode lifetime)",
        kind="input",
        param="conv.rho",
        observed=0.037,
        low=0.026,
        high=0.053,
        evidence=["Q4-3-032", "Q4-3-025", "Q4-3-006"],
        grade="C",
        note="Q4: rho = h_p + 1/L_e = 0.026 / 0.037 / 0.053 (physical 0.0005-0.003, economic life 20-40 q). Since phase 7 the default (retire_mode split) "
        "reads conv.rho_phys and conv.life_econ_q, adopted from the same figures (Q4-P13, Q4-P14).",
    ),
    dict(
        check="Compute per chip made, growth a quarter (design per die plus yield)",
        kind="input",
        param="conv.chip_growth_q",
        observed=0.10,
        low=0.03,
        high=0.20,
        evidence=["Q4-4-021", "Q4-4-003", "Q4-4-047"],
        grade="C",
        note="Q4: per-die design 0.00 / 0.05 / 0.09 plus yield 0.03 / 0.05 / 0.11.",
    ),
    dict(
        check="Share of installed compute in use (frontier-usable fleet; the row the default stock_def fu reads)",
        kind="input",
        param="conv.fu.use_share",
        observed=0.8,
        low=0.3,
        high=0.95,
        evidence=["Q4-2-046", "Q4-2-040"],
        grade="C",
        note="Q4: China Mobile >90% use; ChinaTalk's demand floor ~0.24 of the FU stock.",
    ),
]


def _init():
    from model.core import load_params, make_grid

    cfg = yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))
    _C["cfg"], _C["table"], _C["grid"] = cfg, load_params(ROOT / cfg["params_dir"]), make_grid(cfg["horizon"])


def _baseline(args):
    i, names, x = args
    if not _C:
        _init()
    from model import china
    from model.core import values

    cfg, table, grid = _C["cfg"], _C["table"], _C["grid"]
    p = values(table, dict(zip(names, x)))
    z = china.simulate(p, cfg, grid)
    qs = grid.quarter_steps
    C = z["C"][qs]
    made, inflow = z["made"][qs], z["inflow"][qs]
    sel = slice(0, 4)
    share = float(inflow[sel].sum() / max((made[sel] + inflow[sel]).sum(), 1e-12))
    return dict(
        draw=i,
        compute_growth_q=float((C[4] / max(C[0], 1e-12)) ** 0.25 - 1),
        nonfab_share_2027=share,
        made_growth_q=float((made[4] / max(made[0], 1e-12)) ** 0.25 - 1),
    )


def main() -> None:
    """Command line: the prior predictive checks over the toy config's draws."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws", type=int, default=1000)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    from model.core import load_params, sample, sampling_args

    cfg = yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))
    table = load_params(ROOT / cfg["params_dir"])
    st = cfg["stochastic"]
    names, X = sample(table, args.draws, st["seed"], *sampling_args(cfg))
    with ProcessPoolExecutor(args.workers) as ex:
        sims = pd.DataFrame(list(ex.map(_baseline, [(i, names, X[i]) for i in range(args.draws)], chunksize=10)))
    RESULTS.mkdir(parents=True, exist_ok=True)
    sims.to_parquet(RESULTS / "prior_predictive_baseline.parquet", index=False)
    Xd = pd.DataFrame(X, columns=names)
    rows = []
    for c in OUTPUT_CHECKS + INPUT_CHECKS:
        v = (
            sims[c["quantity"]].to_numpy()
            if c["kind"] == "output"
            else Xd[c["param"]].to_numpy()
            if c["param"] in Xd
            else np.full(args.draws, float(table.value_central[c["param"]]))
        )
        q05, q50, q95 = np.quantile(v, [0.05, 0.5, 0.95])
        pit = float((v < c["observed"]).mean())
        overlap = not (c["high"] < q05 or c["low"] > q95)
        rows.append(
            dict(
                check=c["check"],
                kind=c["kind"],
                model_quantity=c.get("quantity") or c.get("param"),
                observed=c["observed"],
                observed_low=c["low"],
                observed_high=c["high"],
                evidence=";".join(c["evidence"]),
                grade=c["grade"],
                prior_q05=q05,
                prior_q50=q50,
                prior_q95=q95,
                pit=pit,
                observed_inside_prior_90=bool(q05 <= c["observed"] <= q95),
                ranges_overlap=overlap,
                verdict=(
                    "consistent"
                    if q05 <= c["observed"] <= q95
                    else "observed outside the prior's 90% interval" + ("" if overlap else "; ranges do not overlap")
                ),
                note=c["note"],
            )
        )
    R = pd.DataFrame(rows)
    R.to_csv(RESULTS / "prior_predictive.csv", index=False)
    print(R[["check", "observed", "prior_q05", "prior_q50", "prior_q95", "pit", "verdict"]].to_string())


if __name__ == "__main__":
    main()
