"""A10: China's non-AI fab output given up to reallocate tools to AI chips, by reallocation state, end of 2028 and
2030, range only (named states), beside what the package's servicing cut already removes from the same non-AI fleet in the same year.
Reads the realloc grid's GRID.csv cells (no model run).

Usage: python validation/restructure/artfig2/src/fig_a10.py GRID_CSV OUT_DIR MODEL_BUILD [PAIRED_KEYS_CSV]

PAIRED_KEYS_CSV (D-RS-A10PAIR-01): validation/restructure/a10pair/src/a10_paired.py's A10PAIR_keys.csv; when given, the grey bars
are its paired reading (fade_loss_rest_fleet_usd_<year>_paired, against the same package with no service fade on the same draws)
in place of the grid's capped fade_loss cell. A grid built at or after D-RS-A10PAIR-01 carries the paired reading in the cell itself.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import artstyle as S  # noqa: E402
from artstyle import C, plt  # noqa: E402

PKG = "ndaa_fy27_final+retal_tc"
# plain names (model/china.py realloc_policy: mix = only the AI fabs' own other products make way, far False)
STATES = (
    ("mix", "AI first within each AI fab\n(its other products make way)"),
    ("full", "AI first call on every tool\nacross the fleet"),
)
YEARS = ("2028", "2030")


def cell(G, combo, line, year, sector=""):
    """The single GRID row of one combo / line / year / sector (China, USD)."""
    r = G[(G.combo == combo) & (G.side == "china") & (G.axis == "usd") & (G.line == line) & (G.horizon.astype(str) == year) & (G.sector.fillna("") == sector)]
    assert len(r) == 1, (combo, line, year, sector, len(r))
    return r.iloc[0]


def main(argv):
    """Render A10 and write its data file."""
    gpath, out, build = Path(argv[0]).expanduser(), Path(argv[1]), argv[2]  # noqa: F841 (kept for the caption numbers)
    out.mkdir(parents=True, exist_ok=True)
    G = pd.read_csv(gpath, low_memory=False)
    paired = pd.read_csv(Path(argv[3]).expanduser()).set_index("key") if len(argv) > 3 else None
    run_id = str(G.run_id.dropna().iloc[0])
    fr = cell(G, f"{PKG}+realloc_full", "realloc_cost", "2030")  # D-RS-ARTFIG2-11 (3): the title states the plotted 5-95% range
    title = f"Full fleet-wide reallocation could cost China ${S.fmt_bn(fr.p05)}-{S.fmt_bn(fr.p95)}bn a year by 2030"  # two significant figures
    sub = (
        "Non-AI chip output China gives up to move tools to AI chips, by how far it reallocates; FY27 NDAA package.\n"
        "Bars: 5-95% of model runs (ranges only). Grey: what the package's servicing cut already removes from\n"
        "the same non-AI fleet that year, with no reallocation."
    )
    fig, axes = S.frame(title, sub, S.FOOT, n_cols=2, left=0.25, right=0.95)
    rows = []
    for a, year in zip(axes, YEARS):
        ys = []
        for i, (st, lab) in enumerate(STATES):
            r = cell(G, f"{PKG}+realloc_{st}", "realloc_cost", year)
            y = len(STATES) - i
            S.range_bar(a, y, r.p05 / 1e3, r.p95 / 1e3, C.RED, width=0.32, alpha=0.55)
            a.text(r.p95 / 1e3 + 0.3, y, f"{S.fmt_bn(r.p05)}-{S.fmt_bn(r.p95)}", va="center", fontsize=11, color=C.INK)
            ys.append((y, lab))
            rows.append(
                dict(
                    figure="A10",
                    panel=f"in {year}",
                    series=lab.replace("\n", " "),
                    x=y,
                    x_label=lab.replace("\n", " "),
                    unit="USD million a year, 2025 dollars (grid usd axis; B16-001 fab-gate value at 2025-26 prices)",
                    p05=r.p05,
                    p25="",
                    p50="",
                    p75="",
                    p95=r.p95,
                    n_draws=10000,
                    plotted=True,
                    status=str(r.status),
                    source=f"GRID.csv {PKG}+realloc_{st} china usd diff realloc_cost {year} ({run_id}, grade {r.grade}); key realloc_cost_usd_{year}_{st}",
                )
            )
        f = cell(G, PKG, "fade_loss", year, "rest_fleet")
        fsrc = f"GRID.csv {PKG} china usd diff fade_loss rest_fleet {year} ({run_id}, grade {f.grade}); key fade_loss_rest_fleet_usd_{year}"
        if paired is not None:  # D-RS-A10PAIR-01: the paired reading from the a10pair run
            pk = paired.loc[f"fade_loss_rest_fleet_usd_{year}_paired"]
            f = pd.Series({"p05": float(pk.p05), "p95": float(pk.p95), "status": "ok", "grade": "D"})
            fsrc = (f"a10pair A10PAIR_keys.csv fade_loss_rest_fleet_usd_{year}_paired ({pk.run_id}; paired against the package with "
                    f"model.service_mode none on the grid's draws, D-RS-A10PAIR-01; grade D)")
        S.range_bar(a, 0, f.p05 / 1e3, f.p95 / 1e3, C.GRAPHITE, width=0.32, alpha=0.55)
        a.text(f.p95 / 1e3 + 0.3, 0, f"{S.fmt_bn(f.p05)}-{S.fmt_bn(f.p95)}", va="center", fontsize=11, color=C.INK)
        prov = str(f.status) != "ok"
        ys.append((0, "Already lost to the package's\nservicing cut (non-AI fleet)" + ("\n(provisional estimate)" if prov else "")))
        rows.append(
            dict(
                figure="A10",
                panel=f"in {year}",
                series="Already lost to the package's servicing cut (non-AI fleet)",
                x=0,
                x_label="package's cut, non-AI fleet",
                unit="USD million a year, 2025 dollars (grid usd axis; B16-001 fab-gate value at 2025-26 prices)",
                p05=f.p05,
                p25="",
                p50="",
                p75="",
                p95=f.p95,
                n_draws=10000,
                plotted=True,
                status=str(f.status),
                source=fsrc,
            )
        )
        a.set_yticks([])
        if a is axes[0]:
            for y, lab in ys:
                a.text(-0.03, y, lab, transform=a.get_yaxis_transform(), ha="right", va="center", fontsize=12, color=C.INK)
        a.set_ylim(-0.7, len(STATES) + 0.7)
        a.set_xlim(0, 22)
        a.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"${v:.0f}bn"))
        a.grid(axis="y", visible=False)
        a.set_xlabel("USD bn a year (2025 dollars)", color=C.GRAPHITE)
        S.ptitle(a, f"In {year}")
    S.finish(fig, list(axes), out, "A10")
    S.write(rows, out / "A10_data.csv")


if __name__ == "__main__":
    main(sys.argv[1:])
