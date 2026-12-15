"""ARTICLE_NUMBERS rows for A5, A6, A16, computed from the run outputs (nothing typed).

Usage (repo root): python validation/restructure/artfig2/src/numbers_a5_a6_a16.py A16_DIR A56_DIR OUT_CSV
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

COLS = ["key", "quantity", "scenario/state", "date", "unit", "p05", "p25", "p50", "p75", "p95", "n_draws", "run id", "source column"]


def cut_window(d56, k):
    """The calendar window of 'k quarters after the draw's cut', from the run's own cut quarters (A5_A6_meta.json cut_quarter_counts)."""
    cq = sorted(json.loads((Path(d56) / "A5_A6_meta.json").read_text())["cut_quarter_counts"], key=LABELS.index)
    lo, hi = LABELS.index(cq[0]) + k, LABELS.index(cq[-1]) + k
    return f"{LABELS[lo]}-{LABELS[min(hi, len(LABELS) - 1)]}" + ("" if hi < len(LABELS) else " (to 2030Q4)")


LABELS = [
    "2027Q1",
    "2027Q2",
    "2027Q3",
    "2027Q4",
    "2028Q1",
    "2028Q2",
    "2028Q3",
    "2028Q4",
    "2029Q1",
    "2029Q2",
    "2029Q3",
    "2029Q4",
    "2030Q1",
    "2030Q2",
    "2030Q3",
    "2030Q4",
]


def r4(v):
    """v to 4 significant figures; empty for None or a non-finite value."""
    return "" if v is None or (isinstance(v, float) and not np.isfinite(v)) else float(f"{v:.4g}")


def main(d16, d56, out, build="d10ec50f"):
    """Builds the rows from the A16 and A5 / A6 run directories and writes OUT_CSV."""
    d16, d56 = Path(d16), Path(d56)
    m16 = json.loads((d16 / "A16_meta.json").read_text())
    m56 = json.loads((d56 / "A5_A6_meta.json").read_text())
    rid16 = f"artfig2-a16 seeds 1-5 n {m16['n']} (scripts {m16['git_head']}, model {build}, ndaa_fy27_final, R0)"
    rid56 = f"artfig2-a56 seeds 1-5 n {m56['n']} (scripts {m56['git_head']}, model {build}, ndaa_fy27_final)"
    rows = []

    def add(key, q, st, date, unit, vals, n, rid, src):
        rows.append(dict(zip(COLS, [key, q, st, date, unit, *[r4(v) for v in vals], n, rid, src])))

    y = m16["y_p05_p25_p50_p75_p95"]
    add(
        "a16_delay_china_ndaa_2030",
        "China's own installed-AI-compute delay, FY27 NDAA package (the tornado's reference; not the grid headline)",
        "ndaa_fy27_final, no retaliation, no reallocation response, default config",
        "end-2030",
        "months",
        y,
        m16["n"],
        rid16,
        "A16_meta.json y_p05_p25_p50_p75_p95 (A16_base.csv delay_china_end2030_months)",
    )
    T = pd.read_csv(d16 / "A16_tornado.csv")
    T = T[T.tornado_rank > 0].sort_values("tornado_rank")
    for r in T.head(10).itertuples():
        add(
            f"a16_swing_rank{r.tornado_rank}_{r.param}",
            f"Per-run swing in China's end-2030 delay, input pinned at high ({r.high:g}) minus at low ({r.low:g}); {r.param}",
            "ndaa_fy27_final, R0; all other inputs as drawn",
            "end-2030",
            "months",
            [r.swing_p05, r.swing_p25, r.swing_p50, r.swing_p75, r.swing_p95],
            int(r.n_draws),
            rid16,
            "A16_tornado.csv swing_p05..swing_p95",
        )
        add(
            f"a16_pinned_rank{r.tornado_rank}_{r.param}_low_high_p50",
            f"Median China end-2030 delay with {r.param} pinned at low (p25 column) / high (p75 column); the bar ends",
            "ndaa_fy27_final, R0",
            "end-2030",
            "months",
            [None, r.p50_at_low, None, r.p50_at_high, None],
            int(r.n_draws),
            rid16,
            "A16_tornado.csv p50_at_low, p50_at_high",
        )
    V = pd.read_csv(d16 / "A16_voi.csv")
    V = V[V.voi_rank > 0].sort_values("voi_rank")
    for r in V.head(10).itertuples():
        add(
            f"a16_voi_rank{r.voi_rank}_{r.param}",
            f"Share of the EVPI of the claims 'delay > 1/3/6/12 months' (losses 9:1) removed by learning {r.param} "
            f"(a point estimate; 95% permutation floor {100 * r.noise_floor_95:.2g}%; not a probability)",
            "ndaa_fy27_final, R0",
            "end-2030",
            "percent of EVPI",
            [None, None, 100 * r.ranked, None, None],
            m16["n"],
            rid16,
            "A16_voi.csv ranked (= counted on moving rows)",
        )
    K = pd.read_csv(d56 / "A5_A6_keys.csv")
    Ds = pd.read_csv(d56 / "A5_A6_series.csv")
    qcols = ["p05", "p25", "p50", "p75", "p95"]
    for st in ("headline", "fade_all", "fade_none"):
        for g in ("litho", "etch") if st == "headline" else ("litho",):
            for key, date in (
                ("service_loss_1yr_after_cut", f"4 quarters after the draw's cut ({cut_window(d56, 4)})"),
                ("service_loss_2yr_after_cut", f"8 quarters after the draw's cut ({cut_window(d56, 8)})"),
                ("service_loss_end2030", "2030Q4"),
            ):
                if st != "headline" and key != "service_loss_end2030":
                    continue
                r = K[(K.state == st) & (K.group == g) & (K.key == key)].iloc[0]
                add(
                    f"a5_{g}_{key}_{st}",
                    f"Output lost by China's unserviced Western {'scanners' if g == 'litho' else 'etch tools'} at AI fabs "
                    "(1 - service multiplier, AI subfleet)",
                    f"ndaa_fy27_final, fade state {st}",
                    date,
                    "share of serviced output",
                    [r[c] for c in qcols],
                    int(r.n),
                    rid56,
                    f"A5_A6_keys.csv {key} ({g}, {st})",
                )
    c = Ds[(Ds.state == "headline") & (Ds.series == "scanner_cn_recal_cover") & (Ds.quarter == "2030Q4")].iloc[0]
    add(
        "a5_scanner_cn_cover_2030Q4",
        "Share of the scanner fleet Chinese servicers can recalibrate",
        "ndaa_fy27_final, headline",
        "2030Q4",
        "share of the scanner fleet",
        [c[q] for q in qcols],
        int(c.n),
        rid56,
        "A5_A6_series.csv scanner_cn_recal_cover 2030Q4",
    )
    for st in ("headline", "parts_dry"):
        for g in ("litho", "etch"):
            r = K[(K.state == st) & (K.group == g) & (K.key == "spares_bind_step")].iloc[0]
            lab = [("not by 2030Q4" if not np.isfinite(r[q]) else LABELS[int(r[q])]) for q in qcols]
            rows.append(
                dict(
                    zip(
                        COLS,
                        [
                            f"a6_{g}_spares_bind_quarter_{st}",
                            f"First quarter China's Western {'scanners' if g == 'litho' else 'etch tools'} runnable share falls below 99% "
                            "(per run; 'not by 2030Q4' kept in the quantiles)",
                            f"ndaa_fy27_final, parts state {st}",
                            "quarter",
                            "calendar quarter",
                            *lab,
                            int(r.n),
                            rid56,
                            "A5_A6_keys.csv spares_bind_step (step 0 = 2027Q1)",
                        ],
                    )
                )
            )
            for key, date in (("tools_up_share_trough_to_2030", "lowest quarter after the draw's cut, to 2030Q4"), ("tools_up_share_end2030", "2030Q4")):
                r = K[(K.state == st) & (K.group == g) & (K.key == key)].iloc[0]
                add(
                    f"a6_{g}_{key}_{st}",
                    f"Share of China's installed Western {'scanners' if g == 'litho' else 'etch tools'} that are runnable",
                    f"ndaa_fy27_final, parts state {st}",
                    date,
                    "share of Western tools installed",
                    [r[q] for q in qcols],
                    int(r.n),
                    rid56,
                    f"A5_A6_keys.csv {key} ({g}, {st})",
                )
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, COLS)
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "rows")


if __name__ == "__main__":
    main(*sys.argv[1:5])
