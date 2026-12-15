"""A reduced-draw replication of the canonical run, compared under the tolerance of docs/history/TOY_MODEL_PHASE7.md (E.1, E.2):
"medians within 0.05 months; quantiles within bootstrap Monte Carlo error".

The replication runs the headline step (p6) on the first N draws of the canonical sample (`make replication`; workflow/Snakefile,
rule replication_run, N = workflow/config.yaml replication_draws). Draws are prefix-consistent (each parameter has its own random
stream, model.core.sample), so the replication's draw i is the canonical run's draw i, on any platform. At the lead slice (p central,
defect-limited), for every reported pair, outcome series and claim quarter, two comparisons:

- same draws: the replication against the canonical run's draws 0..N-1: the largest per-draw difference, and the 5th, 50th and
  95th percentiles, each within 0.05 months (they should agree to floating-point precision; the Dockerfile's platform note says
  how far);
- full ensemble: the canonical run's percentiles over all its draws against the replication's N-draw estimates: each within the
  95% bootstrap interval of the N-draw estimate (2,000 resamples, seeded), the Monte Carlo error of a run of N draws.

Both read the runs' committed per-draw table (slice_p-central_op-defect/p5_draws.csv), so a fresh clone can compare without the
canonical run's (gitignored) Parquet. Writes <out>.csv (one row per column and percentile) and <out>.md, with the draw count.

Usage: python -m pipeline.runs.replication runs/<replication> --canonical runs/<canonical> --out build/replication/<name>
"""
from __future__ import annotations

import argparse
import platform
import sys
from pathlib import Path

import numpy as np
import pandas as pd

LEAD = "slice_p-central_op-defect/p5_draws.csv"
MEDIAN_TOL = 0.05            # months (docs/history/TOY_MODEL_PHASE7.md, E.1)
QUANTILES = {"p05": 0.05, "p50": 0.5, "p95": 0.95}
BOOT = 2000


def text_columns(rep: pd.DataFrame) -> list[str]:
    """The table's text columns (the regime and the West's stage by retaliation case: FIX-015)."""
    return [c for c in rep.columns if not pd.api.types.is_numeric_dtype(rep[c])]


def text_mismatches(rep: pd.DataFrame, can: pd.DataFrame) -> int:
    """Draws on which a text column differs from the canonical run's same draw."""
    same = can.iloc[:len(rep)].reset_index(drop=True)
    return int(sum((rep[c].astype(str) != same[c].astype(str)).sum() for c in text_columns(rep)))


def compare(rep: pd.DataFrame, can: pd.DataFrame, seed: int = 20261016) -> pd.DataFrame:
    """Per numeric column, the replication against the canonical run, with bootstrap intervals."""
    n = len(rep)
    same = can.iloc[:n].reset_index(drop=True)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(BOOT, n))
    rows = []
    for c in (c for c in rep.columns if c not in text_columns(rep)):
        r, s, f = rep[c].to_numpy(float), same[c].to_numpy(float), can[c].to_numpy(float)
        boot = r[idx]
        for k, q in QUANTILES.items():
            rq, sq, fq = np.quantile(r, q), np.quantile(s, q), np.quantile(f, q)
            lo, hi = np.quantile(np.quantile(boot, q, axis=1), [0.025, 0.975])
            rows.append(dict(column=c, quantile=k, replication=rq, canonical_same_draws=sq, same_draws_diff=rq - sq,
                             same_draws_ok=bool(abs(rq - sq) <= MEDIAN_TOL), max_abs_draw_diff=float(np.max(np.abs(r - s))),
                             canonical_all_draws=fq, mc_low=lo, mc_high=hi, within_mc_error=bool(lo <= fq <= hi)))
    return pd.DataFrame(rows)


def main() -> None:
    """Compare a replication run with the canonical run and write the table."""
    ap = argparse.ArgumentParser()
    ap.add_argument("replication")
    ap.add_argument("--canonical", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rep = pd.read_csv(Path(a.replication) / LEAD)
    can = pd.read_csv(Path(a.canonical) / LEAD)
    if list(rep.columns) != list(can.columns) or len(rep) > len(can):
        sys.exit(f"the replication's per-draw table does not match the canonical run's ({len(rep)} vs {len(can)} draws)")
    R = compare(rep, can)
    bad_text = text_mismatches(rep, can)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    R.to_csv(out.with_suffix(".csv"), index=False)
    med = R[R["quantile"] == "p50"]
    lines = [f"# Replication: {Path(a.replication).name} against {Path(a.canonical).name}", "",
             f"Platform: {platform.system()} {platform.machine()}, Python {platform.python_version()}. Draws: **{len(rep)}** (the canonical "
             f"run's first {len(rep)} of {len(can)}), lead slice (p central, defect-limited), {len(rep.columns)} outputs (pair, series, "
             "claim quarter). Tolerance (TOY_MODEL_PHASE7.md, E.1): medians within 0.05 months; quantiles within bootstrap Monte Carlo "
             "error.", "",
             "| Comparison | Result |", "|---|---|",
             f"| Same draws: largest per-draw difference | {R.max_abs_draw_diff.max():.3g} months |",
             f"| Same draws: medians within 0.05 months | {int(med.same_draws_ok.sum())} of {len(med)} |",
             f"| Same draws: 5th, 50th and 95th percentiles within 0.05 months | {int(R.same_draws_ok.sum())} of {len(R)} |",
             f"| All draws: canonical percentiles within the replication's 95% Monte Carlo interval | {int(R.within_mc_error.sum())} of {len(R)} "
             f"({R.within_mc_error.mean():.1%}; about 95% expected by chance) |",
             f"| Same draws: text columns ({len(text_columns(rep))}) equal draw for draw | {'yes' if bad_text == 0 else f'no: {bad_text} differences'} |", ""]
    ok = bool(R.same_draws_ok.all()) and bad_text == 0
    lines.append("The replication reproduces the canonical run within the tolerance." if ok else
                 "**The replication differs from the canonical run beyond the tolerance on the same draws.**")
    out.with_suffix(".md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
