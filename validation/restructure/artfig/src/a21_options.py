"""A21: Beijing's other options. West value added lost in the first 12 months (year_1 = Jan-Dec 2027,
US$ million at 2025 prices), 5th-95th percentile only (named retaliation states are Class U: no central value), log scale.

Rows (all Tc3, LINESUB-sub; the per-draw arrays behind grid part a2-rv2-floor002-lfp237-05c8907d14ad, restructure/lfp237 98a6372d):
    rv2_neither_leaky_Tc3, rv2_neither_strict_Tc3   both truce packages lapse (registered per-draw sums, D-RS-A2-04)
    rv2_S0q_squeezed_Tc3                            licence squeeze, every text renewed
    rv2_S4_policed_Tc3                              crackdown: texts lapse plus policing
The rows overlap (they are alternative states of one world); they are not additive.
Targeted AI-input cut: no state in the current library (grep -ril targeted library/ is empty; retal_r* are compute-model months
states, not a dollar state and not a targeted cut), so the figure has no marker for it.
Also writes crackdown_y1_by_economy: S4_policed year_1 by economy (US, JP, KR, NL, TW), 5-95 range plus per-draw share.

usage: python validation/restructure/artfig/src/a21_options.py OUT_DIR"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

LANE = Path(__file__).resolve().parents[1]
REPO = LANE.parents[2]
sys.path[:0] = [str(LANE / "src"), str(REPO)]
from artstyle import C, SRC_MODEL, finish, frame, nolabel, range_bar, write  # noqa: E402
from pipeline.paths import data_dir  # noqa: E402

REF = data_dir() / "lfp237/draws_lfp237.npz"
RUN_ID = "a2-rv2-floor002-lfp237-05c8907d14ad"
ROWS = [
    ("rv2_neither_leaky_Tc3", "Both truce packages lapse,\nrerouting tolerated (leaky)"),
    ("rv2_neither_strict_Tc3", "Both truce packages lapse,\nthird-country routes policed (strict)"),
    ("rv2_S0q_squeezed_Tc3", "Licence squeeze,\nevery text renewed"),
    ("rv2_S4_policed_Tc3", "Crackdown:\ntexts lapse plus policing"),
]
ECON = [("US", "US"), ("JP", "Japan"), ("KR", "South Korea"), ("NL", "Netherlands"), ("TW", "Taiwan")]
Q = (5, 25, 50, 75, 95)


def money(v):
    """US$ million as text, rounded to two significant figures ($<x>M or $<x>bn)."""
    from math import floor, log10

    if v >= 1000:
        v /= 1000
        r = round(v, -int(floor(log10(abs(v)))) + 1)
        return f"${r:,.{1 if r < 10 else 0}f}bn"
    r = round(v, -int(floor(log10(abs(v)))) + 1)
    return f"${r:,.0f}M"


def main(out: Path):
    """Render A21 and write its data, number and crackdown-by-economy files to `out`."""
    z = np.load(REF)
    rows, nums = [], []
    A = {k: z[f"{k}|output_va/year_1/ALL"] for k, _ in ROWS}
    for k in A:
        assert A[k].shape == (10000,), k
    fig, axes = frame(
        "What each of Beijing's options would cost the West in the first year",
        "West value added lost in the first 12 months (2027); 5th-95th percentile of 10,000 runs.\nRows overlap; not additive.",
        f"{SRC_MODEL}; runs and code in caption",
        left=0.30,
        right=0.95,
    )
    a = axes[0]
    for i, (k, lab) in enumerate(ROWS):
        p = np.percentile(A[k], Q)
        y = len(ROWS) - 1 - i
        col = C.BLUE if k.startswith("rv2_neither") else C.MUTED
        range_bar(a, y, p[0], p[4], col, width=0.36, alpha=0.55, zorder=3)
        a.text(p[4] * 1.12, y, f"{money(p[0])} to {money(p[4])}", va="center", ha="left", fontsize=11, color=C.GRAPHITE)
        rows.append(
            dict(
                figure="A21",
                panel="West, first 12 months",
                series=k,
                x=k,
                x_label=lab.replace("\n", " "),
                unit="$M (2025 prices)",
                p05=p[0],
                p25=p[1],
                p50=p[2],
                p75=p[3],
                p95=p[4],
                n_draws=len(A[k]),
                plotted="p05-p95 only",
                status="ok",
                source=f"draws_lfp237.npz {k}|output_va/year_1/ALL",
            )
        )
        nums.append(
            dict(
                key=f"options_y1_{k}",
                quantity=f"West value added lost, first 12 months (2027): {lab.replace(chr(10), ' ')}",
                scenario_state=k,
                date="2027",
                unit="$M",
                p05=p[0],
                p25=p[1],
                p50=p[2],
                p75=p[3],
                p95=p[4],
                n_draws=len(A[k]),
                run_id=RUN_ID,
                source_column=f"draws_lfp237.npz {k}|output_va/year_1/ALL",
            )
        )
    a.set_yticks(range(len(ROWS)))
    a.set_yticklabels([lab for _, lab in ROWS][::-1], fontsize=12)
    a.set_xscale("log")
    a.set_xlim(100, 200000)
    a.set_ylim(-0.6, len(ROWS) - 0.4)
    a.set_xticks([100, 1000, 10000, 100000])
    a.set_xticklabels(["$100M", "$1bn", "$10bn", "$100bn"])
    a.grid(axis="x", color=C.MUTED, alpha=0.3, lw=0.6)
    a.grid(axis="y", visible=False)
    a.set_xlabel("US$ at 2025 prices, log scale", fontsize=11, color=C.GRAPHITE)
    nolabel(a, "y")
    finish(fig, axes, out / "figures", "A21")
    write(rows, out / "figures" / "A21_data.csv")
    # crackdown by economy (S4_policed, year 1)
    k = "rv2_S4_policed_Tc3"
    for c, cl in ECON:
        v = z[f"{k}|output_va/year_1/{c}"]
        p = np.percentile(v, Q)
        nums.append(
            dict(
                key=f"crackdown_y1_by_economy_{c}",
                quantity=f"{cl} value added lost, first 12 months (2027): crackdown (texts lapse plus policing); range only (Class U)",
                scenario_state=k,
                date="2027",
                unit="$M",
                p05=p[0],
                p25=p[1],
                p50=p[2],
                p75=p[3],
                p95=p[4],
                n_draws=len(v),
                run_id=RUN_ID,
                source_column=f"draws_lfp237.npz {k}|output_va/year_1/{c}",
            )
        )
        s = v / A[k]
        p = np.percentile(s, Q)
        nums.append(
            dict(
                key=f"crackdown_y1_by_economy_{c}_share",
                quantity=f"{cl} share of the West's crackdown loss, first 12 months (per run)",
                scenario_state=k,
                date="2027",
                unit="share",
                p05=p[0],
                p25=p[1],
                p50=p[2],
                p75=p[3],
                p95=p[4],
                n_draws=len(v),
                run_id=RUN_ID,
                source_column="per-run ratio",
            )
        )
    tot = sum(z[f"{k}|output_va/year_1/{c}"] for c, _ in ECON)
    assert np.allclose(tot, A[k], rtol=1e-9, atol=1e-6), "economies must add to the West total"
    import pandas as pd

    pd.DataFrame(nums).to_csv(out / "numbers_A21.csv", index=False)
    for n in nums:
        print(n["key"], round(n["p05"], 1), round(n["p95"], 1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
