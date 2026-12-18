"""G8 (superseded by g8_ndaa.py) and G9a / G9b (retaliation dollars) for the CTS pack, in figs.py's style.

G9a / G9b use the LFP237 dollar runs: GRID.csv at integration d4c87443 (run grid-20261209-1857fdc1), whose rv2_* cells come from the
grid part a2-rv2-floor002-lfp237-05c8907d14ad (runs ~/match_data/retal_v2_runs/d438/runs_c_z10f_floor002_lfp237). No hatching or
provisional marks; the Taiwan LFP residue is a caption footnote (tw_residue()).

Inputs (no model runs):
  G8   the earlier frozen GRID.csv (freeze_f247787f_b, sha256 95ae0f71...), side relative, months delay_installed, q4 / q8 / q12 / q16,
       the DEFAULT buy-ahead cells: match_s4281+retal_tc+realloc_{none,floor,mix,full} and match_fold+retal_tcf+realloc_{...}. GRID
       carries p05 / p50 / p95 only, so bands are 5-95% and say so.
  G9a  GRID.csv entries rv2_<state>_<tc>, side west, usd output_va, horizon 2027 (year 1), total row (the grid's own pooling, v2()):
       year-1 West value added lost, $M.
  G9b  the same GRID.csv, entries rv2_<state>_Tc3, side west, usd output_va by country, horizon 2027 (year 1).
usage: figs89.py OUT_DIR [G8] [G9a] [G9b]"""

from __future__ import annotations

import csv
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_cfg  # noqa: E402  (MATCH_GRID_CSV, MATCH_RUN9)
from figs import C, finish, frame, ptitle  # noqa: E402
from pipeline.paths import data_dir, worktrees_dir  # noqa: E402
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter  # noqa: E402
import matplotlib  # noqa: E402

matplotlib.rcParams["text.parse_math"] = False  # dollar signs are text

GRID = build_cfg.GRID  # MATCH_GRID_CSV, default <repo>/grid/GRID.csv (d4c87443 for the 9 Dec pack)
GRID_F = worktrees_dir() / "freeze_f247787f_b/grid/GRID.csv"  # the earlier frozen grid (old G8 only; gone since Dec 2026)
RUN9 = build_cfg.RUN9  # MATCH_RUN9, default a2-rv2-floor002-lfp237-05c8907d14ad (the rv2_* cells' grid part)
V2 = Path(__file__).resolve().parents[4] / "validation/restructure/a2/V2_FLOOR_002.csv"
SRC = "ChinaTalk compute model"
REALLOC = [("none", "none"), ("floor", "floor"), ("mix", "mix"), ("full", "full")]
RSTYLE = {
    "none": dict(color=C.RED, lw=3.0, ls="-"),
    "floor": dict(color=C.GRAPHITE, lw=2.4, ls="-"),
    "mix": dict(color=C.GRAPHITE, lw=2.0, ls=(0, (5, 3))),
    "full": dict(color=C.MUTED, lw=2.4, ls="-"),
}
PANELS8 = [("match_s4281+retal_tc", "MATCH S.4281, retaliation TC"), ("match_fold+retal_tcf", "S.4281 with the US fold, retaliation TCF")]
STATES9 = [
    ("S4_policed", "Full crackdown"),
    ("S0q_squeezed", "Licence squeeze"),
    ("S2_policed", "Oct. 2025 package, strict"),
    ("S2_tolerated", "Oct. 2025 package, leaky"),
    ("C0_S4_policed_relabel_ev", "US-only ban, strict"),
]
TCS = [("Tc0", "re-traded day 1", "o"), ("Tc3", "3 months fixed", "o"), ("Tcinf", "fixed all year", "s")]
COUNTRIES = [("US", "US"), ("JP", "Japan"), ("KR", "Korea"), ("NL", "Netherlands"), ("TW", "Taiwan")]
COLS = ["figure", "panel", "series", "x", "x_label", "unit", "p05", "p50", "p95", "status", "source"]


def grid():
    """The integration GRID.csv, all columns as text."""
    return pd.read_csv(GRID, dtype=str, keep_default_na=False)


RUNS = Path(os.environ.get("MATCH_RUN9_RUNS") or data_dir() / "retal_v2_runs/d438/runs_c_z10f_floor002_lfp237").expanduser()
PART = Path(__file__).resolve().parents[4] / "grid/parts/a2_west_econ.csv"
HATCHED = {}  # no hatching on this build
LFPBLOCK = {"S4_policed": "ann58_hd_lfp", "S2_policed": "ann58_anode_lfp", "S2_tolerated": "ann58_anode_lfp"}


def tw_residue(st):
    """Taiwan's LFP block (the one block D-RS-A2-07 still leaves open: LFP_OPEN = (\"TW\",)) as a share of the West's mean year-1 (2027,
    Tc3) loss: mean over seeds 1-5 of the TW row of the block's headline_va_musd, over a2_west_econ.csv output_va mean. In the
    October-package states the block is graphite anode + LFP together, so the share is an upper bound for the LFP part."""
    inp = LFPBLOCK[st]
    v = []
    for s_ in range(1, 6):
        d = pd.read_csv(RUNS / f"seed{s_}" / st / "V2_LOSSES_LINESUB-sub.csv")
        d = d[(d.input == inp) & (d.variant == "Tc3") & (d.line == "headline_va_musd") & (d.window == "year_1") & (d.country == "TW")]
        v.append(float(d["mean"].sum()))
    g = pd.read_csv(PART, dtype=str, keep_default_na=False)
    t = g[(g.combo == f"rv2_{st}_Tc3") & (g.side == "west") & (g.line == "output_va") & (g.country == "") & (g.horizon == "2027") & (g.sector == "")]
    assert (t.run_id == RUN9).all()
    return float(np.mean(v)) / float(t["mean"].iloc[0])


def lfp_share(st):
    """The combined graphite-anode + LFP block's share of the West's mean year-1 (2027, Tc3) loss: mean over seeds 1-5 of the block's
    headline_va_musd summed over the economies, over a2_west_econ.csv output_va mean."""
    inp = HATCHED[st]
    v = []
    for s_ in range(1, 6):
        d = pd.read_csv(RUNS / f"seed{s_}" / st / "V2_LOSSES_LINESUB-sub.csv")
        d = d[(d.input == inp) & (d.variant == "Tc3") & (d.line == "headline_va_musd") & (d.window == "year_1") & (d.country != "ALL")]
        v.append(float(d["mean"].sum()))
    g = pd.read_csv(PART, dtype=str, keep_default_na=False)
    t = g[(g.combo == f"rv2_{st}_Tc3") & (g.side == "west") & (g.line == "output_va") & (g.country == "") & (g.horizon == "2027") & (g.sector == "")]
    return float(np.mean(v)) / float(t["mean"].iloc[0])


def note(st):
    """Caption note for a hatched state: the LFP block's share of the loss."""
    return f"{lfp_share(st):.0%}: anode+LFP block, LFP part may be overstated"


def hatch_key(fig, x, y):
    """Legend key for hatched (provisional) bars."""
    import matplotlib.patches as mpatches

    h = mpatches.Patch(facecolor="none", hatch="////", edgecolor=C.GRAPHITE, label="provisional: see note")
    fig.legend(handles=[h], loc="lower right", bbox_to_anchor=(x, y), frameon=False, fontsize=10, labelcolor=C.GRAPHITE, handlelength=2.0)


def write(rows, path):
    """Write the figure's data rows to path."""
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)


def spread(ys, gap):
    """Label positions: the values, pushed apart to at least `gap` (keeps order)."""
    order = np.argsort(ys)
    pos = np.array(ys, dtype=float)[order]
    for i in range(1, len(pos)):
        pos[i] = max(pos[i], pos[i - 1] + gap)
    out = np.empty_like(pos)
    out[order] = pos
    return out


def money(v):
    """Format $M as '$1.2bn' or '$450M'."""
    return f"${v / 1000:.1f}bn" if v >= 1000 else f"${v:.0f}M"


def log_x(a):
    """Log x axis in dollars."""
    a.set_xscale("log")
    a.xaxis.set_major_locator(LogLocator(base=10, numticks=12))
    a.xaxis.set_minor_formatter(NullFormatter())
    a.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v / 1000:g}bn" if v >= 1000 else f"${v:g}M"))


# ------------------------------------------------------------------------------------------------------------------------ G8 ---
def G8(out: Path):
    """G8 from the earlier frozen grid (superseded by g8_ndaa.py)."""
    if not GRID_F.exists():
        print(f"G8 (old) SKIPPED: the frozen grid {GRID_F} is gone; the pack's G8 is g8_ndaa.py")
        return None
    g = pd.read_csv(GRID_F, dtype=str, keep_default_na=False)  # superseded by g8_ndaa.py
    r = g[(g.side == "relative") & (g.axis == "months") & (g.line == "delay_installed")]
    H = [("q4", 1), ("q8", 2), ("q12", 3), ("q16", 4)]
    rows, val = [], {}
    for combo, pname in PANELS8:
        for st, _ in REALLOC:
            k = f"{combo}+realloc_{st}"
            for h, yr in H:
                c = r[(r.combo == k) & (r.horizon == h)]
                assert len(c) == 1 and c.status.iloc[0] == "ok", (k, h, len(c))
                p05, p50, p95 = (float(c[s].iloc[0]) for s in ("p05", "p50", "p95"))
                val[(combo, st, yr)] = (p05, p50, p95)
                rows.append(
                    dict(
                        figure="G8",
                        panel=pname,
                        series=f"reallocation {st}",
                        x=yr,
                        x_label=f"{yr} years after the controls bite ({h})",
                        unit="months (China less West)",
                        p05=p05,
                        p50=p50,
                        p95=p95,
                        status=c.status.iloc[0],
                        source=f"GRID.csv 95ae0f71 {k} relative months delay_installed {h}",
                    )
                )
    s = lambda st: val[("match_s4281+retal_tc", st, 4)][1]
    title = f"If China moves fab capacity to AI chips, S.4281's delay shrinks from {s('none'):.1f} months to {s('floor'):.1f}, or under 1"
    fig, axes = frame(
        title,
        "China-less-West delay of installed compute, months, by years after the controls bite; median, band 5-95%.\n"
        "Reallocation: none (default) / floor / mix / full, named states, no odds. Retaliation: TC left, TCF right (fold p 0.44).\n"
        "Year 4 is past end-2030 for most draws, so it is not comparable with G2's end-2030 5.3 months.",
        SRC + " (frozen grid, run grid-20261208-f247787f)",
        1,
        2,
        right=0.88,
        wspace=0.30,
    )
    for a, (combo, pname) in zip(axes, PANELS8):
        x = np.array([yr for _, yr in H])
        ends = []
        for st, lab in REALLOC:
            q = np.array([val[(combo, st, yr)] for yr in x])
            sty = RSTYLE[st]
            a.fill_between(x, q[:, 0], q[:, 2], color=sty["color"], alpha=0.10 if st != "none" else 0.14, lw=0, zorder=2)
            a.plot(x, q[:, 1], color=sty["color"], lw=sty["lw"], ls=sty["ls"], zorder=4, solid_capstyle="round")
            a.plot(x, q[:, 1], "o", color=sty["color"], ms=5, zorder=5)
            ends.append((st, q[-1, 1], sty["color"]))
        ys = spread([e[1] for e in ends], gap=1.15)
        for (st, v, col), yl in zip(ends, ys):
            a.annotate(
                f"{st} {v:.1f}" if st != "full" else f"{st} {abs(v):.1f}",
                xy=(4, v),
                xytext=(4.14, yl),
                textcoords="data",
                color=col if st != "full" else C.GRAPHITE,
                fontweight="bold",
                fontsize=10.5,
                va="center",
                ha="left",
                annotation_clip=False,
            )
        a.set_xlim(0.75, 4.25)
        a.set_xticks([1, 2, 3, 4])
        a.set_xticklabels(["1", "2", "3", "4"])
        a.set_xlabel("years after the controls bite", color=C.GRAPHITE, fontsize=10)
        a.set_ylim(-1, 16)
        a.plot([0.75, 4.0], [0, 0], color=C.INK, lw=0.8, zorder=1)
        ptitle(a, pname)
    axes[0].set_ylabel("months", color=C.GRAPHITE, fontsize=10)
    finish(fig, axes, out, "G8")
    write(rows, out / "G8_data.csv")
    return val


# ----------------------------------------------------------------------------------------------------------------------- G9a ---
def v2():
    """The grid's own pooling of the LFP237 run (GRID.csv rv2_<state>_<tc> west usd output_va 2027, total row), keyed as the
    old V2_FLOOR_002 reader was: (entry, q05 / median / q95)."""
    g = grid()
    d = g[
        g.combo.str.startswith("rv2_")
        & (g.side == "west")
        & (g.axis == "usd")
        & (g.line == "output_va")
        & (g.horizon == "2027")
        & (g.country == "")
        & (g.sector == "")
    ]
    assert (d.run_id == RUN9).all(), d.run_id.unique()
    out = {}
    for _, r in d.iterrows():
        for k, c in (("q05", "p05"), ("median", "p50"), ("q95", "p95")):
            out[(r.combo, k)] = float(r[c])
    return out


def G9a(out: Path):
    """G9a: the West's year-1 value added lost by retaliation state and timing, from the grid's pooled rv2 cells."""
    V = v2()
    gs = grid()
    stat = {}
    for st, _ in STATES9:
        for tc, _, _ in TCS:
            c = gs[
                (gs.combo == f"rv2_{st}_{tc}")
                & (gs.side == "west")
                & (gs.axis == "usd")
                & (gs.line == "output_va")
                & (gs.horizon == "2027")
                & (gs.country == "")
                & (gs.sector == "")
            ]
            stat[(st, tc)] = c.status.iloc[0] if len(c) else "absent"
    rows = []
    get = lambda st, tc: tuple(V[(f"rv2_{st}_{tc}", k)] for k in ("q05", "median", "q95"))
    big, oct_s = get("S4_policed", "Tc3")[1], get("S2_policed", "Tc3")[1]
    title = f"A full Chinese crackdown would cost the West about {money(big)} in 2027, {big / oct_s:.0f} times the October package's return"
    fig, axes = frame(
        title,
        "West value added lost in year 1 (Jan-Dec 2027; each state starts January 2027), $M, log; median, band 5-95%.\n"
        "Rows: retaliation states (named, no odds). Contracts: ○ re-traded day 1, ● 3 months fixed (band), ■ fixed all year.",
        SRC + f" (GRID.csv rv2_* cells, run {RUN9})",
        1,
        1,
        left=0.36,
        right=0.84,
    )
    a = axes[0]
    n = len(STATES9)
    for i, (st, lab) in enumerate(STATES9):
        y = n - 1 - i
        hot = st in ("S4_policed", "S0q_squeezed")
        col = C.RED if hot else C.GRAPHITE
        lo, md, hi = get(st, "Tc3")
        if st in HATCHED:
            a.barh(y, hi - lo, left=lo, height=0.2, facecolor="none", hatch="////", edgecolor=col, lw=0.8, alpha=0.8, zorder=2)
        else:
            a.hlines(y, lo, hi, color=col, lw=9, alpha=0.18 if hot else 0.14, zorder=2)
        for tc, tl, mk in TCS:
            q = get(st, tc)
            fill = C.CREAM if tc == "Tc0" else col
            a.plot(q[1], y, marker=mk, ms=9 if mk == "o" else 8, mfc=fill, mec=col, mew=1.8, ls="none", zorder=5)
            rows.append(
                dict(
                    figure="G9a",
                    panel="",
                    series=f"{lab} | {tl}",
                    x=y,
                    x_label=lab,
                    unit="$M, year 1 (2027), West value added lost",
                    p05=q[0],
                    p50=q[1],
                    p95=q[2],
                    status=stat[(st, tc)],
                    source=f"GRID.csv ({build_cfg.GRID_TAG}) rv2_{st}_{tc} west usd output_va 2027 p05/p50/p95, run {RUN9}",
                )
            )
        prov = ""
        a.text(
            -0.02,
            y,
            lab + prov,
            transform=a.get_yaxis_transform(),
            ha="right",
            va="center",
            fontsize=11.5,
            color=C.RED if hot else C.INK,
            fontweight="bold" if hot else "normal",
        )
        a.annotate(
            f"{money(md)} ({money(lo)}-{money(hi)})",
            xy=(max(hi, get(st, "Tcinf")[1]) * 1.12, y),
            xytext=(8, 0),
            textcoords="offset points",
            va="center",
            ha="left",
            fontsize=10.5,
            color=col,
            fontweight="bold",
        )
        if st in HATCHED:
            a.annotate(
                note(st),
                xy=(max(hi, get(st, "Tcinf")[1]) * 1.12, y - 0.30),
                xytext=(8, 0),
                textcoords="offset points",
                va="center",
                ha="left",
                fontsize=9.5,
                color=col,
                fontstyle="italic",
            )
    o = tuple(V[("rv2_C0_S1_tolerated_origin_Tc3", k)] for k in ("q05", "median", "q95"))
    z = V[("rv2_C0_S1_tolerated_Tc3", "median")]
    rows.append(
        dict(
            figure="G9a",
            panel="note",
            series="US-only ban returns, leaky | 3 months fixed | origin reading",
            x="",
            x_label="footnote",
            unit="$M",
            p05=o[0],
            p50=o[1],
            p95=o[2],
            status="ok",
            source=f"GRID.csv ({build_cfg.GRID_TAG}) rv2_C0_S1_tolerated_origin_Tc3 west usd output_va 2027, run {RUN9}",
        )
    )
    rows.append(
        dict(
            figure="G9a",
            panel="note",
            series="US-only ban returns, leaky | 3 months fixed | bill-of-lading reading",
            x="",
            x_label="footnote",
            unit="$M",
            p05=0,
            p50=z,
            p95=0,
            status="ok",
            source=f"GRID.csv ({build_cfg.GRID_TAG}) rv2_C0_S1_tolerated_Tc3 west usd output_va 2027, run {RUN9}",
        )
    )
    fig.text(
        0.075,
        0.072,
        f"Not drawn: US-only ban returns, leaky: ${z:.0f} (bill-of-lading reading) or {money(o[1])} "
        f"(${o[0]:.1f}M-{money(o[2])}) (origin reading), 3 months fixed.",
        fontsize=10,
        color=C.GRAPHITE,
        ha="left",
    )
    a.set_yticks([])
    a.set_ylim(-0.6, n - 0.4)
    log_x(a)
    a.set_xlim(40, 1.2e5)
    a.grid(axis="y", visible=False)
    a.grid(axis="x", visible=True)
    finish(fig, axes, out, "G9a")
    write(rows, out / "G9a_data.csv")
    return V


# ----------------------------------------------------------------------------------------------------------------------- G9b ---
def G9b(out: Path):
    """G9b: year-1 value added lost by country (Tc3), from the grid's rv2 cells."""
    g = grid()
    r = g[g.combo.str.startswith("rv2_") & (g.side == "west") & (g.axis == "usd") & (g.line == "output_va") & (g.horizon == "2027") & (g.sector == "")]
    S = STATES9[:4]
    val, rows = {}, []
    for st, lab in S:
        for cc, cn in COUNTRIES:
            c = r[(r.combo == f"rv2_{st}_Tc3") & (r.country == cc)]
            if not len(c):
                continue
            q = tuple(float(c[k].iloc[0]) for k in ("p05", "p50", "p95"))
            val[(st, cc)] = (q, c.status.iloc[0])
            rows.append(
                dict(
                    figure="G9b",
                    panel=lab,
                    series=cn,
                    x="",
                    x_label="year 1 (2027), 3 months fixed",
                    unit="$M",
                    p05=q[0],
                    p50=q[1],
                    p95=q[2],
                    status=c.status.iloc[0],
                    source=f"GRID.csv ({build_cfg.GRID_TAG}) rv2_{st}_Tc3 west usd output_va {cc} 2027 (run {c.run_id.iloc[0]})",
                )
            )
    us, jp, kr = (val[("S4_policed", k)][0][1] for k in ("US", "JP", "KR"))
    nl, tw = (val[("S4_policed", k)][0][1] for k in ("NL", "TW"))
    title = f"A crackdown costs the US, Japan and Korea ${kr / 1000:.0f}-{us / 1000:.0f}bn each in 2027; the Netherlands and Taiwan far less"
    fig, axes = frame(
        title,
        "West value added lost in year 1 (Jan-Dec 2027) by covered economy, $M, log; median, whisker 5-95%.\n"
        "Panels: retaliation states (named, no odds), contracts fixed 3 months. Taiwan is not in the licence squeeze.",
        SRC + f" (GRID.csv rv2_* cells, run {RUN9})",
        2,
        2,
        sharey=False,
        wspace=0.42,
        hspace=0.55,
        right=0.93,
        left=0.13,
    )
    for a, (st, lab) in zip(axes, S):
        hot = st == "S4_policed"
        col = C.RED if hot else C.GRAPHITE
        cs = [(cc, cn) for cc, cn in COUNTRIES if (st, cc) in val]
        for j, (cc, cn) in enumerate(cs):
            (lo, md, hi), status = val[(st, cc)]
            y = len(cs) - 1 - j
            if st in HATCHED:
                a.barh(y, hi - lo, left=lo, height=0.36, facecolor="none", hatch="////", edgecolor=col, lw=0.8, alpha=0.8, zorder=2)
            else:
                a.hlines(y, lo, hi, color=col, lw=1.8, alpha=0.7, zorder=2)
            a.plot(md, y, "o", ms=8, color=col, zorder=4)
            a.annotate(
                money(md),
                xy=(hi, y),
                xytext=(6, 0),
                textcoords="offset points",
                va="center",
                ha="left",
                fontsize=10,
                color=col,
                fontweight="bold" if hot else "normal",
            )
        a.set_yticks(range(len(cs)))
        a.set_yticklabels([cn for _, cn in cs][::-1], fontsize=10.5)
        a.set_ylim(-0.6, len(cs) - 0.4)
        log_x(a)
        a.set_xlim(0.5, 2e5)
        a.grid(axis="y", visible=False)
        a.grid(axis="x", visible=True)
        prov = ""
        ptitle(a, lab + prov, color=C.RED if hot else C.INK)
        if st in HATCHED:
            a.text(
                0.99,
                0.03,
                f"West total: {lfp_share(st):.0%}:\nanode+LFP block,\nLFP part may be\noverstated",
                transform=a.transAxes,
                ha="right",
                va="bottom",
                fontsize=9.2,
                color=C.GRAPHITE,
                fontstyle="italic",
                linespacing=1.15,
            )
    finish(fig, axes, out, "G9b")
    write(rows, out / "G9b_data.csv")
    return val


if __name__ == "__main__":
    o = Path(sys.argv[1])
    only = sys.argv[2:] or ["G8", "G9a", "G9b"]
    for k in only:
        if globals()[k](o) is not None:
            print("wrote", k)
