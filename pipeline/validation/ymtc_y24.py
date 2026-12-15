"""YMTC years 2-4 as a held-out observable (D236; analysis_plan/prereg/YMTC_Y24.md, executed as registered).

Runs the YMTC replay (configs/ymtc.yaml) on the first `--draws` (300) draws of its sampler in one process and scores the held-out
observables (episodes.YMTC.held_out) with the implausibility every observable uses. Writes:
- validation/results/ymtc_y24_scores.csv: per observable the share of draws not ruled out (implausibility under 3), the verdict
  (PASS >= 0.5, WEAK 0.05-0.5, FAIL < 0.05), the record's central's percentile in the predictions, the median signed residual,
  prediction quantiles, the directional flag, the CRPS skill of the year-1 NROY weights; the joint shares; the no-cut diagnostics.
- validation/results/ymtc_y24_params.csv: per observable and sampled parameter, the Spearman correlation of the signed residual
  with the parameter, the KS statistic of the observable's NROY draws against all draws (5% critical value), the median shift as a
  share of the sampled range (calibrate.py's measures);
- validation/results/ymtc_y24_draws.parquet: each draw's replay outputs and implausibilities.
The held-out observables never enter I_max, history matching or the calibration's weights.

Usage: python -m pipeline.validation.ymtc_y24 [--draws 300]
"""

from __future__ import annotations

import argparse
import math

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp, spearmanr

from .calibrate import CUTOFF, crps_weighted
from .episodes import EPISODES, RESULTS

NAMED = [
    "etch.alpha_tool",
    "etch.delta_tool_q",
    "etch.A_rel_start",
    "etch.A_rel_end",
    "etch.A_ramp_q",
    "etch.qual_lag_q",
    "etch.tau_D_rel",
    "sample.china_soften.factor",
    "ymtc.us_share",
    "etch.service_loss",
    "etch.service_tau_q",
    "litho.M0",
    "litho.N_W0",
    "etch.M0_rel",
    "etch.headroom",
]
DIAGNOSTICS = ["base_2026q1", "base_2024q4", "cut_ratio_2026q1"]


def verdict(share_ok: float) -> str:
    """PASS, WEAK or FAIL by the share of draws within the cutoff."""
    return "PASS" if share_ok >= 0.5 else "WEAK" if share_ok >= 0.05 else "FAIL"


def signed_residual(o, pred) -> np.ndarray:
    """The observable's standardised residual (observation and discrepancy variance)."""
    s = math.sqrt(o.sigma_obs() ** 2 + o.model_discrepancy**2)
    return (o.transform(np.asarray(pred, dtype=float)) - o.transform(o.value)) / s


def simulate(n: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Replay the YMTC episode over n draws."""
    from model.core import values

    ep = EPISODES["ymtc"]
    ctx = ep.setup()
    names, X = ep.draws(n)
    rows = [dict(draw=i, **ep.simulate(values(ctx[0], dict(zip(names, X[i]))), ctx)) for i in range(n)]
    d = pd.DataFrame(rows)
    for o in ep.observables + ep.held_out:
        d[f"I_{o.name}"] = o.implausibility(d[o.name])
    d["I_max"] = d[[f"I_{o.name}" for o in ep.observables]].max(axis=1)
    d["I_max_held_out"] = d[[f"I_{o.name}" for o in ep.held_out]].max(axis=1)
    return d, pd.DataFrame(X, columns=names)


def score(d: pd.DataFrame, draws: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Score the held-out 2024 observables on the draws that pass history matching."""
    ep = EPISODES["ymtc"]
    y1 = (d.I_max < CUTOFF).to_numpy()
    rows, prow = [], []
    for o in ep.held_out:
        x = d[o.name].to_numpy(dtype=float)
        ok = (d[f"I_{o.name}"] < CUTOFF).to_numpy()
        res = signed_residual(o, x)
        q5, q50, q95 = np.quantile(x, [0.05, 0.5, 0.95])
        prior = crps_weighted(o.transform(x), np.ones(len(x)), float(o.transform(o.value)))
        cal = crps_weighted(o.transform(x), y1.astype(float), float(o.transform(o.value))) if y1.any() else float("nan")
        rows.append(
            dict(
                observable=o.name,
                value=o.value,
                low=o.low,
                high=o.high,
                scale=o.scale,
                discrepancy=o.model_discrepancy,
                draws=len(x),
                share_ok=float(ok.mean()),
                verdict=verdict(float(ok.mean())),
                median_I=float(np.median(d[f"I_{o.name}"])),
                record_percentile=float((x <= o.value).mean()),
                median_signed_residual=float(np.median(res)),
                pred_p5=float(q5),
                pred_p50=float(q50),
                pred_p95=float(q95),
                directional_flag=("model low" if o.value > q95 else "model high" if o.value < q5 else ""),
                share_ok_given_year1_nroy=float(ok[y1].mean()) if y1.any() else float("nan"),
                crps_prior=prior,
                crps_year1_nroy=cal,
                skill_year1_nroy=(1 - cal / prior) if prior > 0 else 0.0,
            )
        )
        for c in draws.columns:
            v = draws[c].to_numpy()
            if np.unique(v).size < 3:
                continue
            lo, hi = v.min(), v.max()
            ks = ks_2samp(v[ok], v).statistic if 0 < ok.sum() < len(ok) else 0.0
            crit = 1.36 * math.sqrt(1 / ok.sum() + 1 / len(ok)) if ok.sum() else float("nan")
            prow.append(
                dict(
                    observable=o.name,
                    param=c,
                    named=c in NAMED,
                    spearman_residual=float(spearmanr(v, res).statistic) if np.ptp(res) > 0 else float("nan"),
                    ks_nroy_vs_prior=float(ks),
                    ks_critical_5pct=crit,
                    notable=bool(ks > crit),
                    prior_median=float(np.median(v)),
                    nroy_median=float(np.median(v[ok])) if ok.any() else float("nan"),
                    median_shift_in_range=float((np.median(v[ok]) - np.median(v)) / (hi - lo)) if ok.any() and hi > lo else 0.0,
                )
            )
    joint = (d.I_max_held_out < CUTOFF).to_numpy()
    rows.append(
        dict(
            observable="joint (all three under 3)",
            draws=len(d),
            share_ok=float(joint.mean()),
            verdict=verdict(float(joint.mean())),
            share_ok_given_year1_nroy=float(joint[y1].mean()) if y1.any() else float("nan"),
        )
    )
    rows.append(dict(observable="year-1 NROY (existing observables)", draws=len(d), share_ok=float(y1.mean())))
    for k in DIAGNOSTICS:
        q5, q50, q95 = np.quantile(d[k], [0.05, 0.5, 0.95])
        rows.append(dict(observable=f"diagnostic: {k}", draws=len(d), pred_p5=float(q5), pred_p50=float(q50), pred_p95=float(q95)))
    params = pd.DataFrame(prow).sort_values(["observable", "ks_nroy_vs_prior"], ascending=[True, False])
    return pd.DataFrame(rows), params


def main() -> None:
    """Command line: the YMTC 2024 held-out scores."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws", type=int, default=300)
    n = ap.parse_args().draws
    d, draws = simulate(n)
    scores, params = score(d, draws)
    RESULTS.mkdir(parents=True, exist_ok=True)
    scores.to_csv(RESULTS / "ymtc_y24_scores.csv", index=False)
    params.to_csv(RESULTS / "ymtc_y24_params.csv", index=False)
    d.to_parquet(RESULTS / "ymtc_y24_draws.parquet", index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(scores.to_string(index=False))


if __name__ == "__main__":
    main()
