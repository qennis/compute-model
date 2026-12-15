"""History matching, ABC and held-out scoring on the backtest episodes.

Reads validation/results/episode_<name>.parquet (pipeline.validation.episodes: each draw's predicted observables and their
implausibility). For each episode:
- history matching: a draw is not ruled out yet (NROY) when its largest implausibility is under 3 (Pukelsheim's 3-sigma rule);
- the parameters the episode constrains: the NROY marginal against the prior marginal (two-sample Kolmogorov-Smirnov, median shift);
- ABC (rejection): the 10% of draws closest to the record (smallest largest-implausibility), as a second reading.
Held-out evaluation: weights from calibrating on one episode (its NROY draws) score another episode's record with a proper scoring
rule, CRPS for continuous observables and the Brier score for events the record says did not happen, against the prior (equal
weights). Draws line up across episodes because each parameter has its own random stream (see episodes.py).
Diagnostic only, not adopted: the canonical run's headline weighted by the China-side episodes' NROY draws.

Usage: python -m pipeline.validation.calibrate   (writes validation/results/*.csv)
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

from pipeline.runs.roles import current

from .episodes import EPISODES

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "validation" / "results"
CUTOFF = 3.0
ABC_SHARE = 0.10


def crps_weighted(samples: np.ndarray, w: np.ndarray, y: float) -> float:
    """CRPS of a weighted ensemble at observation y: E|X - y| - 0.5 E|X - X'| (weights normalised)."""
    w = w / w.sum()
    order = np.argsort(samples)
    x, w = samples[order], w[order]
    term1 = np.sum(w * np.abs(x - y))
    cw = np.cumsum(w)  # E|X - X'| = 2 * sum_i w_i x_i (2 F(x_i) - w_i - 1) for sorted x
    term2 = 2 * np.sum(w * x * (2 * cw - w - 1))
    return float(term1 - 0.5 * term2)


def load() -> dict[str, tuple[pd.DataFrame, pd.DataFrame]]:
    """The episode replays on disk: (predictions, draws) by episode name."""
    out = {}
    for name in EPISODES:
        f = RESULTS / f"episode_{name}.parquet"
        if f.exists():
            out[name] = (pd.read_parquet(f), pd.read_parquet(RESULTS / f"episode_{name}_draws.parquet"))
    return out


def score(ep_name: str, pred: pd.DataFrame, w: np.ndarray) -> list[dict]:
    """Weighted scores of one episode's observables (CRPS for two-sided ones, event probabilities otherwise)."""
    rows = []
    for o in EPISODES[ep_name].observables:
        x = pred[o.name].to_numpy(dtype=float)
        if o.kind == "two-sided":
            rows.append(dict(observable=o.name, rule="CRPS (on the observable's scale)", value=crps_weighted(o.transform(x), w, float(o.transform(o.value)))))
        else:
            event = (x > 0.5) if o.kind == "not-observed" else (x > o.value)
            p = float(np.sum(w * event) / np.sum(w))
            rows.append(dict(observable=o.name, rule="Brier (the record: did not happen)", value=p**2))
    return rows


def main() -> None:
    """Command line: history matching and calibration weights from the episode replays."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=str(ROOT / "runs" / current("canonical")), help="run whose headline the NROY weights are applied to (diagnostic)")
    run = Path(ap.parse_args().run)
    data = load()
    hm_rows: list[dict] = []
    cons_rows: list[dict] = []
    nroy = {}
    for name, (pred, draws) in data.items():
        keep = pred.I_max.to_numpy() < CUTOFF
        nroy[name] = keep
        close = pred.I_max.to_numpy() <= np.quantile(pred.I_max, ABC_SHARE)
        hm_rows.append(
            dict(
                episode=name,
                draws=len(pred),
                nroy=int(keep.sum()),
                nroy_share=float(keep.mean()),
                abc_accepted=int(close.sum()),
                **{f"share_I_{o.name}_under_3": float((pred[f"I_{o.name}"] < CUTOFF).mean()) for o in EPISODES[name].observables},
                **{f"mean_{o.name}": float(pred[o.name].mean()) for o in EPISODES[name].observables},
            )
        )
        if 0 < keep.sum() < len(keep):
            for c in draws.columns:
                if c == "draw" or draws[c].nunique() < 3:
                    continue
                x = draws[c].to_numpy()
                ks = ks_2samp(x[keep], x).statistic
                lo, hi = np.min(x), np.max(x)
                crit = 1.36 * np.sqrt(1 / keep.sum() + 1 / len(keep))  # two-sample KS at 5% (indicative: the NROY draws are a subset)
                cons_rows.append(
                    dict(
                        episode=name,
                        param=c,
                        ks_nroy_vs_prior=float(ks),
                        ks_critical_5pct=float(crit),
                        notable=bool(ks > crit),
                        prior_median=float(np.median(x)),
                        nroy_median=float(np.median(x[keep])),
                        abc_median=float(np.median(x[close])),
                        median_shift_in_range=float((np.median(x[keep]) - np.median(x)) / (hi - lo)) if hi > lo else 0.0,
                    )
                )
    hm = pd.DataFrame(hm_rows)
    cons = pd.DataFrame(cons_rows).sort_values(["episode", "ks_nroy_vs_prior"], ascending=[True, False]) if cons_rows else pd.DataFrame()
    RESULTS.mkdir(parents=True, exist_ok=True)
    hm.to_csv(RESULTS / "history_matching.csv", index=False)
    if len(cons):
        cons.groupby("episode").head(25).to_csv(RESULTS / "constrained_parameters.csv", index=False)
    # held-out scores
    held = []
    for a in data:
        for b in data:
            if a == b:
                continue
            w_cal = nroy[a].astype(float)
            if w_cal.sum() == 0:
                continue
            prior = score(b, data[b][0], np.ones(len(w_cal)))
            cal = score(b, data[b][0], w_cal)
            for p0, p1 in zip(prior, cal):
                held.append(
                    dict(
                        calibrated_on=a,
                        scored_on=b,
                        observable=p0["observable"],
                        rule=p0["rule"],
                        prior=p0["value"],
                        calibrated=p1["value"],
                        skill=(1 - p1["value"] / p0["value"]) if p0["value"] > 0 else 0.0,
                    )
                )
    pd.DataFrame(held).to_csv(RESULTS / "heldout_scores.csv", index=False)
    # diagnostic: the canonical headline weighted by the China-side NROY draws (not adopted)
    draws_pq = run / "outputs" / "draws.parquet"
    if draws_pq.exists() and "smic" in nroy and "ymtc" in nroy:
        o = pd.read_parquet(draws_pq)
        o = o[(o.slice == "p-central_op-defect") & (o.series == "relative_installed") & o.q_since_cut.isin([8, 16, 28])]
        rows = []
        for label, w in (
            ("prior (canonical)", np.ones(1000)),
            ("SMIC NROY", nroy["smic"].astype(float)),
            ("YMTC NROY", nroy["ymtc"].astype(float)),
            ("SMIC and YMTC NROY", (nroy["smic"] & nroy["ymtc"]).astype(float)),
        ):
            for (a, r, q), g in o.groupby(["allied", "retaliation", "q_since_cut"]):
                if (a, r) not in (("M", "TC"), ("M-full", "TC"), ("M-fold", "TCf")):
                    continue
                g = g.sort_values("draw")
                x, ww = g.value.to_numpy(), w[g.draw.to_numpy()]
                if ww.sum() == 0:
                    continue
                order = np.argsort(x)
                cw = np.cumsum(ww[order]) / ww.sum()
                q50 = float(x[order][np.searchsorted(cw, 0.5)])
                rows.append(dict(weights=label, n_draws=int(ww.sum()), allied=a, retaliation=r, q_since_cut=q, median_months=q50))
        pd.DataFrame(rows).to_csv(RESULTS / "headline_under_calibration.csv", index=False)
    print(hm.to_string())
    if len(cons):
        print(cons.groupby("episode").head(6)[["episode", "param", "ks_nroy_vs_prior", "prior_median", "nroy_median"]].to_string())
    print(pd.DataFrame(held).to_string())


if __name__ == "__main__":
    main()
