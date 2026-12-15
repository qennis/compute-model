"""D-RS-B4A-01: the headline and realloc_cost under model.fleet_wear anchored, shared and by_group, on 10,000 draws.

The run is B4w's (validation/restructure/b4w/fleet_wear.py run: the registered pairs match_s4281 + retal_tc and match_fold +
retal_tcf x realloc_none / mix / floor / full, on the grid's shared draw index, seeds 1-5 x 2,000, the lead slice; each setting with
nothing else changed), with the three settings. The summary gives, per combo x side x quarter (q8 / q16 / q28), p05 / p50 / p95 under
each setting and the per-draw paired differences anchored - shared and anchored - by_group (median, p05, p95), with the 0.3-month and
sign-flip flags of D-RS-B4W-01 (reported, not gating: D-RS-B4A-01); and realloc_cost direct and paired by year likewise.

    python validation/restructure/b4a/fleet_wear.py run --scratch DIR [--seeds 1 2 3 4 5] [--n 2000] [--settings anchored shared by_group]
    python validation/restructure/b4a/fleet_wear.py summarise --scratch DIR

Writes validation/restructure/b4a/FLEET_WEAR_ANCHORED_HEADLINE.csv and FLEET_WEAR_ANCHORED_REALLOC.csv.
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "validation" / "restructure" / "b4a"
SETTINGS = ("anchored", "shared", "by_group")
DIFFS = (("anchored", "shared"), ("anchored", "by_group"), ("by_group", "shared"))


def _b4w():
    spec = importlib.util.spec_from_file_location("b4w_fleet_wear", ROOT / "validation/restructure/b4w/fleet_wear.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def run(scratch, seeds, n, settings):
    """Run B4w's per-draw evaluation under the given fleet_wear settings into the scratch folder."""
    w = _b4w()
    w.SETTINGS = tuple(settings)
    w.run(Path(scratch), seeds, n)


def summarise(scratch: Path, seeds):
    """Summarise the per-draw arrays into the headline and realloc_cost CSVs."""
    w = _b4w()
    from grid import build as gb

    cfg0, _table, _grid, lib = gb.setup()
    cs = w.combos(lib, cfg0)
    D = {st: [np.load(scratch / f"{st}_s{s}.npz") for s in seeds] for st in SETTINGS}
    cat = lambda st, key: np.concatenate([d[key] for d in D[st]])  # noqa: E731
    n = len(cat("shared", "value"))
    for st in SETTINGS:  # one draw index: the drawn fab-gate value and the cut step are the same in every setting
        assert np.array_equal(cat(st, "value"), cat("shared", "value")) and np.array_equal(cat(st, "cut"), cat("shared", "cut"))
    rows = []
    for c in cs:
        k = c["combo"]
        for side in w.SIDES:
            for q in w.QS:
                x = {st: cat(st, f"{k}|{side}|q{q}") for st in SETTINGS}
                row = dict(combo=k, regime=c["regime"], realloc=c["realloc"], side=side, line="delay_installed", horizon=f"q{q}")
                for st in SETTINGS:
                    row.update({f"{st}_p05": np.quantile(x[st], 0.05), f"{st}_p50": np.quantile(x[st], 0.5), f"{st}_p95": np.quantile(x[st], 0.95)})
                for a, b in DIFFS:
                    d = x[a] - x[b]
                    t = f"{a}_minus_{b}"
                    row.update(
                        {
                            f"{t}_paired_median": np.quantile(d, 0.5),
                            f"{t}_paired_p05": np.quantile(d, 0.05),
                            f"{t}_paired_p95": np.quantile(d, 0.95),
                            f"{t}_diff_of_medians": np.quantile(x[a], 0.5) - np.quantile(x[b], 0.5),
                            f"{t}_moves_over_0p3_paired": bool(abs(np.quantile(d, 0.5)) > w.THRESH),
                            f"{t}_median_sign_flip": w._flip(np.quantile(x[a], 0.5), np.quantile(x[b], 0.5), w.FLIP_MONTHS),
                            f"{t}_share_draws_sign_flip": float(np.mean(np.sign(x[a]) * np.sign(x[b]) < 0)),
                        }
                    )
                row["n_draws"] = n
                rows.append(row)
    H = pd.DataFrame(rows)
    rows = []
    for c in cs:
        k = c["combo"]
        for reading in ("direct", "paired"):
            for y in w.YEARS:
                key = f"{k}|realloc|{reading}|grid_basis|{y}"
                if key not in D["shared"][0].files:
                    continue
                x = {st: cat(st, key) for st in SETTINGS}
                row = dict(
                    combo=k, regime=c["regime"], realloc=c["realloc"], line="realloc_cost", reading=reading, scale="grid_basis", year=y, unit="USD million"
                )
                for st in SETTINGS:
                    row.update(
                        {
                            f"{st}_p05": np.quantile(x[st], 0.05),
                            f"{st}_p50": np.quantile(x[st], 0.5),
                            f"{st}_p95": np.quantile(x[st], 0.95),
                            f"{st}_share_negative": float(np.mean(x[st] < 0)),
                        }
                    )
                for a, b in DIFFS:
                    d = x[a] - x[b]
                    t = f"{a}_minus_{b}"
                    row.update(
                        {
                            f"{t}_paired_median": np.quantile(d, 0.5),
                            f"{t}_paired_p05": np.quantile(d, 0.05),
                            f"{t}_paired_p95": np.quantile(d, 0.95),
                            f"{t}_median_sign_flip": w._flip(np.quantile(x[a], 0.5), np.quantile(x[b], 0.5), w.FLIP_USD),
                        }
                    )
                row["n_draws"] = n
                rows.append(row)
    R = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    H.to_csv(OUT / "FLEET_WEAR_ANCHORED_HEADLINE.csv", index=False, float_format="%.6g")
    R.to_csv(OUT / "FLEET_WEAR_ANCHORED_REALLOC.csv", index=False, float_format="%.6g")
    cols = [
        "combo",
        "side",
        "horizon",
        "shared_p50",
        "by_group_p50",
        "anchored_p50",
        "anchored_minus_shared_paired_median",
        "anchored_minus_shared_paired_p05",
        "anchored_minus_shared_paired_p95",
        "anchored_minus_by_group_paired_median",
    ]
    print(H[H.side == "relative"][cols].round(3).to_string())
    print(
        R[["combo", "reading", "year", "shared_p50", "by_group_p50", "anchored_p50", "anchored_share_negative", "anchored_minus_shared_paired_median"]]
        .round(1)
        .to_string()
    )


def main():
    """Command-line entry point: run or summarise."""
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "summarise"])
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--settings", nargs="+", default=list(SETTINGS))
    a = ap.parse_args()
    if a.cmd == "run":
        run(a.scratch, a.seeds, a.n, a.settings)
    else:
        summarise(Path(a.scratch), a.seeds)


if __name__ == "__main__":
    main()
