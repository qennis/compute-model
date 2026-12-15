"""Score the pre-registered forecasts with proper scoring rules as they resolve.

Reads validation/forecasts.yaml (frozen; pipeline.validation.forecasts --check verifies it) and its `resolutions` block, filled in by
hand when a forecast resolves: `observed` (the number, or true/false for a binary forecast), `resolved_on`, `source` (the record
it was read from; archive it in raw/ with the ingest script) and `condition_held` (false voids the forecast: a new allied control
took effect first; a forecast with its own `condition` is void when that fails). Scores:
- continuous: CRPS from the registered ensemble (validation/forecast_ensembles.csv), CRPS = E|X - y| - E|X - X'| / 2, in the
  forecast's own units; and the PIT (share of draws below the observation; across many forecasts these should look uniform);
- binary: Brier score (p - o)^2 and log score -ln(p if o else 1 - p).
Writes validation/results/forecast_scores.csv (one row per forecast: pending, void or scored).

Usage: python -m pipeline.validation.score_forecasts
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]


def crps_ensemble(x: np.ndarray, y: float) -> float:
    """CRPS of an ensemble forecast x at observation y (the energy form; exact for the empirical distribution of x)."""
    x = np.sort(np.asarray(x, dtype=float))
    n = len(x)
    term1 = float(np.mean(np.abs(x - y)))
    # E|X - X'| for the empirical distribution: (2 / n^2) * sum_i (2i - n - 1) x_(i), i = 1..n
    term2 = float(2.0 / n**2 * np.sum((2 * np.arange(1, n + 1) - n - 1) * x))
    return term1 - 0.5 * term2


def brier(p: float, o: bool) -> float:
    """Brier score of probability p for outcome o."""
    return (p - float(o)) ** 2


def log_score(p: float, o: bool) -> float:
    """Log score of probability p for outcome o (infinite when the outcome had probability 0)."""
    q = p if o else 1 - p
    return math.inf if q <= 0 else -math.log(q)


def score(doc: dict, ens: pd.DataFrame) -> pd.DataFrame:
    """Score every resolved forecast (CRPS and PIT, or Brier and log score)."""
    rows = []
    for f in doc["forecasts"]:
        r = (doc.get("resolutions") or {}).get(f["id"]) or {}
        base = dict(
            id=f["id"],
            kind=f["kind"],
            resolution_date=f["resolution_date"],
            observed=r.get("observed"),
            resolved_on=r.get("resolved_on"),
            source=r.get("source"),
            crps=np.nan,
            pit=np.nan,
            brier=np.nan,
            log_score=np.nan,
        )
        if r.get("observed") is None:
            rows.append(base | dict(status="pending"))
        elif r.get("condition_held") is False:
            rows.append(base | dict(status="void (condition failed)"))
        elif f["kind"] == "continuous":
            x = ens[f["id"]].to_numpy()
            y = float(r["observed"])
            rows.append(base | dict(status="scored", crps=crps_ensemble(x, y), pit=float(np.mean(x < y) + 0.5 * np.mean(x == y))))
        else:
            o = bool(r["observed"])
            rows.append(base | dict(status="scored", brier=brier(float(f["probability"]), o), log_score=log_score(float(f["probability"]), o)))
    return pd.DataFrame(rows)


def ensembles(doc: dict) -> pd.DataFrame:
    """Every registered ensemble, one column a forecast: the first registration's (validation/forecast_ensembles.csv) and each later
    registration's own file (its `ensemble`). Columns from different registrations come from different runs; each is scored alone."""
    ens = pd.read_csv(ROOT / "validation" / "forecast_ensembles.csv").drop(columns="draw", errors="ignore")
    for r in doc.get("registrations") or []:
        more = pd.read_csv(ROOT / r["ensemble"])[r["forecasts"]]
        if len(more) != len(ens) or set(more.columns) & set(ens.columns):
            raise SystemExit(f"registration {r['id']}: its ensemble has {len(more)} draws or repeats a forecast id")
        ens = pd.concat([ens, more], axis=1)
    return ens


def main() -> None:
    """Score the forecasts and write forecast_scores.csv."""
    doc = yaml.safe_load((ROOT / "validation" / "forecasts.yaml").read_text())
    ens = ensembles(doc)
    out = score(doc, ens)
    (ROOT / "validation" / "results").mkdir(parents=True, exist_ok=True)
    out.to_csv(ROOT / "validation" / "results" / "forecast_scores.csv", index=False)
    print(out[["id", "status", "resolution_date", "crps", "pit", "brier", "log_score"]].to_string(index=False))


if __name__ == "__main__":
    main()
