"""ARTICLE_NUMBERS rows for A2 (gap keys), A4, A7, A23 and A27 from the keys CSVs (D-RS-ARTFIG2-02, -03, -04).
Class U rows (reallocation states) carry the 5th and 95th percentiles only.

Usage: python validation/restructure/artfig2/src/numbers_a2_a4_a7_a23_a27.py A23_DIR A27_DIR A2A4A7_DIR OUT_CSV [REALLOC_GRID_CSV]
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

COLS = ["key", "quantity", "scenario/state", "date", "unit", "p05", "p25", "p50", "p75", "p95", "n_draws", "run id", "source column"]
Q = ("p05", "p25", "p50", "p75", "p95")
STATE = {"nnc": "no new controls", "ndaa": "ndaa_fy27_final (static China)"}


def main(argv):
    """Builds the rows from the A23, A27 and A2 / A4 / A7 keys directories and writes OUT_CSV."""
    d23, d27, d247, out = (Path(x) for x in argv[:4])
    rows = []
    K = pd.read_csv(d23 / "A23_keys.csv")
    for r in K.itertuples():
        u = r.cls.startswith("Class U")
        q = {k: ("" if u and k in ("p25", "p50", "p75") else getattr(r, k)) for k in Q}
        rows.append(
            dict(
                key=r.key,
                quantity="allied-origin share of the package's China delay" if r.key.startswith("allied") else "China's delay, " + r.state,
                **{"scenario/state": f"ndaa_fy27_final, {r.state}, R0, China only"},
                date="end-2030Q4",
                unit=r.unit,
                **q,
                n_draws=r.n,
                **{"run id": r.run_id, "source column": f"A23_keys.csv {r.key}"},
            )
        )
    K = pd.read_csv(d27 / "A27_keys.csv")
    for r in K.itertuples():
        rows.append(
            dict(
                key=r.key,
                quantity="China's delay under Sec. 10323 by layer" if "increment" not in r.key else "per-run layer increment",
                **{"scenario/state": f"match_ndaa10323, {r.state}, realloc_none, R0, China only"},
                date="end-2030Q4",
                unit=r.unit,
                **{k: getattr(r, k) for k in Q},
                n_draws=r.n,
                **{"run id": r.run_id, "source column": f"A27_keys.csv {r.key}"},
            )
        )
    K = pd.read_csv(d247 / "A2_keys.csv")
    for r in K.itertuples():
        rows.append(
            dict(
                key=r.key,
                quantity="China's delay, standalone entry (calendar)",
                **{"scenario/state": f"{r.entry}, R0, China only"},
                date=r.date,
                unit=r.unit,
                **{k: getattr(r, k) for k in Q},
                n_draws=r.n,
                **{"run id": r.run_id, "source column": f"A2_keys.csv {r.key}"},
            )
        )
    K = pd.read_csv(d247 / "A4_A7_keys.csv")
    for r in K.itertuples():
        rows.append(
            dict(
                key=r.key,
                quantity=r.unit,
                **{"scenario/state": STATE[r.state]},
                date=r.date,
                unit=r.unit,
                **{k: ("" if pd.isna(getattr(r, k)) else getattr(r, k)) for k in Q},
                n_draws=r.n,
                **{"run id": r.run_id, "source column": f"A4_A7_keys.csv {r.key}"},
            )
        )
    if len(argv) > 4:  # A10 realloc_cost_usd cells, read as the grid writes them (Class U: 5th and 95th only)
        G = pd.read_csv(argv[4], low_memory=False)
        G = G[
            (G.entry == "ndaa_fy27_final")
            & (G.side == "china")
            & (G.axis == "usd")
            & (G.line == "realloc_cost")
            & G.combo.str.contains("realloc_")
            & G.horizon.astype(str).isin(["2028", "2030"])
        ]
        for r in G.itertuples():
            st = r.combo.split("+")[-1]
            rows.append(
                dict(
                    key=f"realloc_cost_usd_{r.horizon}_{st.replace('realloc_', '')}",
                    quantity="non-AI fab output China gives up to reallocate",
                    **{"scenario/state": f"{r.combo} (China side; retal_tc does not touch it)"},
                    date=str(r.horizon),
                    unit="USD million (the grid usd axis; Chinese-owned basis per GRID_NOTES)",
                    p05=r.p05,
                    p95=r.p95,
                    n_draws=10000,
                    **{"run id": r.run_id, "source column": f"GRID.csv {r.combo} usd realloc_cost {r.horizon}"},
                )
            )
    pd.DataFrame(rows, columns=COLS).to_csv(out, index=False)
    print(f"{len(rows)} rows")


if __name__ == "__main__":
    main(sys.argv[1:])
