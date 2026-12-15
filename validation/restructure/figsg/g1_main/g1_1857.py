"""G1 on model build 1857fdc1: the China-only G1 design (to_main/g89/g1.py: log axis 2-200, an 80% band on
both lines, CTS hollow with p10-p90 whiskers) with the FY27 NDAA package in place of the earlier package. Reads G1_data.csv written by figs.G1 (src/figs236.py ... G1) and plots its '(plotted)' China series: on CTS's all-chips
scope when the all-chips export was given (--all=), else the grid default basis less rented abroad (draft, labelled).
usage: python g1_1857.py G1_DATA_CSV OUT_DIR"""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[4]))  # the repo root, for pipeline.paths
from pipeline.paths import release_dir  # noqa: E402

sys.path.insert(0, str(release_dir() / "work/figsg/theme"))
import pandas as pd
from chinatalk_theme import ct

sys.path.insert(0, str(release_dir() / "work/figsg/src"))
from build_cfg import BUILD, RUN

data, out = Path(sys.argv[1]), Path(sys.argv[2])
full = pd.read_csv(data)
pl = full[full.series.str.startswith("China installed") & full.series.str.endswith("(plotted)")]
basis = pl.series.iloc[0]
allchips = "all chips in China (CTS scope)" in basis
d = pl[pl.series == basis]
S = [("baseline", "No new controls", "#5C544C", "-", 2.6), ("ndaa_fy27_final+retal_tc", "FY27 NDAA package", "#810404", "-", 3.0)]
# Sec. 10323 alone stays in G1_data.csv and the caption; it is not drawn (the design has exactly two lines, as in to_main/g89/g1.py)
end = {c: float(d[d.combo == c].sort_values("date_decimal").p50.iloc[-1]) for c, *_ in S}
cut = {c: 1 - end[c] / end["baseline"] for c in end}
title = f"By 2030 the FY27 NDAA package cuts China's AI compute by about {cut['ndaa_fy27_final+retal_tc']:.0%}"
line2 = (
    "China: all chips in China (CTS scope); no reallocation. CTS (hollow): pathways A-E, median, 80% interval."
    if allchips
    else "DRAFT basis: grid default less rented abroad, not CTS scope. CTS (hollow): China installed, pathways A-E."
)
fig, ax = ct.figure(
    title=title,
    subtitle="China's installed AI compute, M H100e (log); median; fill and dashes: each path's 80% band.\n" + line2,
    source=f"ChinaTalk compute model, model build {BUILD}, run " + (f"{RUN}-all (all-chips export)" if allchips else f"{RUN} (canonical export)"),
    plot_left=0.075,
)
for combo, lab, col, ls, lw in S:
    x = d[d.combo == combo].sort_values("date_decimal")
    ax.fill_between(x.date_decimal, x.p10, x.p90, color=col, alpha=0.10, lw=0)
    for q in ("p10", "p90"):
        ax.plot(x.date_decimal, x[q], color=col, lw=1.0, ls=(0, (3, 2)), alpha=0.9)
    ax.plot(x.date_decimal, x.p50, color=col, ls=ls, lw=lw)
    print(lab, round(x.p50.iloc[-1], 2), x.date.iloc[-1], f"cut {cut[combo]:.1%}")
ys = []
for v, lab, col in sorted((end[c], lab, col) for c, lab, col, *_ in S):
    y = v if not ys or v / ys[-1] >= 1.2 else ys[-1] * 1.2
    ys.append(y)
    ax.text(2031.06, y, f"{lab}  {v:.0f}M", color=col, va="center", fontsize=12, fontweight="bold")
YM = 200
cts = full[full.series.str.startswith("CTS installed in China")]
mk = {"No new controls": ("o", "no new controls"), "Targeted controls": ("D", "targeted"), "Comprehensive controls": ("s", "comprehensive")}
off = {"No new controls": 0.0, "Targeted controls": 0.06, "Comprehensive controls": -0.06}
for sc, (m, lab) in mk.items():
    for _, r in cts[cts.combo == sc].iterrows():
        xx = r.date_decimal + off[sc]
        if r.p50 <= YM:
            ax.errorbar(
                xx,
                r.p50,
                yerr=[[r.p50 - r.p10], [r.p90 - r.p50]],
                fmt=m,
                ms=9 if m != "D" else 8,
                mfc="#F8F3EA",
                mec="#1A1512",
                mew=1.8,
                ecolor="#1A1512",
                elinewidth=1.2,
                capsize=0,
                zorder=5,
            )
        else:
            ax.annotate(
                f"CTS {lab}\n{r.p50:.0f}M ↑",
                xy=(xx, YM),
                xytext=(xx - 0.05, YM - 5),
                ha="right",
                va="top",
                fontsize=11,
                color="#1A1512",
                arrowprops=dict(arrowstyle="->", color="#1A1512", lw=1.2),
            )
from matplotlib.lines import Line2D

h = [Line2D([], [], marker=mk[k][0], mfc="#F8F3EA", mec="#1A1512", mew=1.8, ls="none", ms=9, label="CTS " + mk[k][1]) for k in mk]
ax.legend(handles=h, loc="upper left", frameon=False, fontsize=12)
ax.set_xlim(2026.9, 2031.1)
ax.set_xticks([2027, 2028, 2029, 2030, 2031])
ax.set_xticklabels(["end-2026", "end-2027", "end-2028", "end-2029", "end-2030"])
ax.set_yscale("log")
ax.set_ylim(2, YM)
from matplotlib.ticker import FixedLocator, FixedFormatter

ax.yaxis.set_major_locator(FixedLocator([2, 5, 10, 20, 50, 100]))
ax.yaxis.set_major_formatter(FixedFormatter(["2", "5", "10", "20", "50", "100"]))
ax.yaxis.set_minor_locator(FixedLocator([]))
ax.tick_params(axis="x", pad=10)
ax.set_ylabel("M H100e")
fig.subplots_adjust(right=0.72)
ct.finish(fig, ax, str(out / "G1.png"))
fig.savefig(out / "G1.svg")
