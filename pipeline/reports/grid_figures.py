"""Figures for a restructure grid run (D-RS-FIG-01), written from the run's own files; no number is typed in.

Reads through pipeline.reports.grid_docs' loader, so the run checks are the docs' own: grid/GRID_MANIFEST.json's run_id must be the
run asked for, grid/GRID_CTS_PROBE.csv must be the run's, grid/GRID.csv must hold only the run's rows, and a run that is not
canonical needs --pending (every figure's footer then says "pending canonical").

Inputs: grid/GRID.csv, GRID_MANIFEST.json, GRID_CTS_PROBE.csv; validation/restructure/waterfall/WATERFALL.csv;
validation/restructure/b4a/CONSISTENT_SLICE_SIZES.csv; validation/restructure/px/CTS_INDEPENDENCE_px*.csv;
validation/restructure/adversary/CHALLENGE_NUMBERS.csv (AN-08's paired fade share, as the docs cite it).

Writes, per figure, <name>.png (200 dpi) and <name>.svg, and FIGURE_CAPTIONS.csv (figure_file, title, caption, source_files, run_id).

Usage:
    python -m pipeline.reports.grid_figures --grid-run grid-20261205-acd398fc --pending --out-dir validation/restructure/figures/drafts
"""

from __future__ import annotations

import argparse
import csv
import re
import textwrap
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

from . import grid_docs as G  # noqa: E402

ROOT = G.ROOT
DRAFTS = ROOT / "validation" / "restructure" / "figures" / "drafts"
CAPTIONS = "FIGURE_CAPTIONS.csv"
DPI = 200

# dataviz reference palette (light): categorical slots 1-3 validate all-pairs; blue <-> red is the diverging pair
TEXT, TEXT2, GRIDC, SURF = "#191919", "#666666", "#e6e6e6", "#ffffff"
BLUE, ORANGE, AQUA, RED, LEVEL = "#257de0", "#f47230", "#00b894", "#ec4647", "#5c5c5c"
CTS_SET_MARK = "◆"  # a probe row where the CTS / IFP figure sets a value (dep_kind cts_sets_*)
CTS_ONLY_MARK = "■"  # a probe row resting on CTS alone, no primary found (dep_kind cts_only), the same weight
BLUE_RAMP = ("#0f4a96", "#2370cd", "#6aabf1", "#b6d5f8")  # palette sequential blue, steps 650 / 500 / 300 / 150 (ordinal, dark first)
HATCH = "////"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 9,
        "text.color": TEXT,
        "axes.labelcolor": TEXT,
        "axes.edgecolor": "#bdbdbd",
        "xtick.color": TEXT2,
        "ytick.color": TEXT2,
        "axes.titlesize": 10,
        "axes.titleweight": "bold",
        "axes.titlecolor": TEXT,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": GRIDC,
        "grid.linewidth": 0.6,
        "axes.axisbelow": True,
        "legend.frameon": False,
        "legend.fontsize": 8,
        "figure.facecolor": SURF,
        "axes.facecolor": SURF,
        "svg.hashsalt": "grid_figures",
        "svg.fonttype": "none",
        "lines.linewidth": 1.6,
        "lines.solid_capstyle": "round",
    }
)


@dataclass
class Fig:
    """One written figure: name, title, caption and source files."""

    name: str
    title: str
    caption: str
    sources: tuple[str, ...]


def qnum(h: str) -> int | None:
    """The quarter number of a "q<k>" horizon, or None."""
    m = re.fullmatch(r"q(\d+)", str(h))
    return int(m.group(1)) if m else None


def short_label(g: G.GridRun) -> str:
    """The run's role label for a footer."""
    return "pending canonical" if g.pending else g.label.split(":")[0]


def footer(fig, g: G.GridRun, sources: tuple[str, ...]) -> None:
    """Write the provenance footer (run, role, commit, parameters, sources) on a figure."""
    fig.text(
        0.01,
        0.008,
        f"Run {g.run_id} · {short_label(g)} · code {g.commit} · parameters "
        f"{g.manifest.get('param_table_version', 'unknown')} · the ChinaTalk compute model · source: " + ", ".join(Path(s).name for s in sources),
        fontsize=6.5,
        color=TEXT2,
        ha="left",
        va="bottom",
    )


def save(fig, out: Path, name: str) -> list[Path]:
    """Save a figure as PNG and SVG (no timestamps) and close it; returns the paths."""
    out.mkdir(parents=True, exist_ok=True)
    paths = [out / f"{name}.png", out / f"{name}.svg"]
    fig.savefig(paths[0], dpi=DPI, metadata={"Software": None})
    fig.savefig(paths[1], metadata={"Date": None, "Creator": None})
    plt.close(fig)
    return paths


TITLE_IN, LEGEND_IN, FOOTER_IN = 0.42, 0.30, 0.24  # inches kept at the top for the title (and a legend row), at the bottom for the footer


def subplots(*a, legend: bool = False, **k):
    """Constrained layout inside a rect that keeps a top strip for the title (and a legend row) and a bottom strip for the footer."""
    fig, ax = plt.subplots(*a, layout="constrained", **k)
    h = fig.get_figheight()
    top = (TITLE_IN + (LEGEND_IN if legend else 0)) / h
    bot = FOOTER_IN / h
    fig.get_layout_engine().set(rect=(0, bot, 1, 1 - top - bot), w_pad=0.06, h_pad=0.06)
    return fig, ax


def suptitle(fig, title: str) -> None:
    """A left-aligned bold title at the top of a figure."""
    fig.text(0.01, 1 - 0.1 / fig.get_figheight(), title, ha="left", va="top", fontsize=11.5, fontweight="bold", color=TEXT)


def top_legend(fig, handles, **kw) -> None:
    """One legend row under the title, left-aligned (not over the data, not under the footer)."""
    fig.legend(
        handles=handles,
        loc="upper left",
        bbox_to_anchor=(0.005, 1 - (TITLE_IN - 0.02) / fig.get_figheight()),
        ncol=len(handles),
        fontsize=kw.pop("fontsize", 7.8),
        handlelength=1.6,
        columnspacing=1.6,
        **kw,
    )


def m2(x: float) -> str:
    """Two decimals, with no negative zero."""
    return "0.00" if abs(float(x)) < 0.005 else f"{float(x):.2f}"


def wrap(s: str, n: int) -> str:
    """Text wrapped to `n` characters per line."""
    return "\n".join(textwrap.wrap(s, n))


# ---------------------------------------------------------------- data beyond grid_docs' cells


def levels(g: G.GridRun, combo: str) -> pd.DataFrame:
    """installed h100e (China, West) baseline and shocked rows of one combo, straight from GRID.csv."""
    cols = ["combo", "side", "axis", "level", "line", "horizon", "p05", "p50", "p95", "status", "run_id"]
    keep = []
    for c in pd.read_csv(G.GRID / "GRID.csv", usecols=cols, chunksize=400_000, dtype=str):
        keep.append(c[(c.combo == combo) & (c.axis == "h100e") & (c.line == "installed") & c.level.isin(["baseline", "shocked"])])
    d = pd.concat(keep, ignore_index=True)
    bad = set(d.run_id.dropna().unique()) - {g.run_id}
    if bad:
        raise SystemExit(f"grid/GRID.csv holds rows of {sorted(bad)}, not only {g.run_id}")
    for k in ("p05", "p50", "p95"):
        d[k] = d[k].astype(float)
    d["q"] = d.horizon.map(qnum)
    return d[d.q.notna()].sort_values("q")


def months_series(g: G.GridRun, combo: str, side: str) -> pd.DataFrame:
    """The months-of-delay rows of a combo and side by quarter."""
    x = g.cells[(g.cells.combo == combo) & (g.cells.side == side) & (g.cells.axis == "months") & (g.cells.line == "delay_installed")].copy()
    x["q"] = x.horizon.map(qnum)
    return x[x.q.notna()].sort_values("q")


# ---------------------------------------------------------------- figures


def fig_headline(g: G.GridRun, out: Path) -> Fig:
    """Figure: the headline delay over time, relative and China's own."""
    combo = G.headline_combo(g)
    pair = dict(G.PAIRS).get(combo, combo)
    src = ("grid/GRID.csv", "grid/GRID_MANIFEST.json")
    fig, axes = subplots(1, 2, figsize=(9, 4.2), sharey=True)
    rows = {}
    for ax, side, col, name in ((axes[0], "relative", BLUE, "Relative: China's delay less the West's"), (axes[1], "china", ORANGE, "China's own delay")):
        s = months_series(g, combo, side)
        rows[side] = s.set_index("horizon")
        ax.fill_between(s.q, s.p05.astype(float), s.p95.astype(float), color=col, alpha=0.16, lw=0, label="5-95% band")
        ax.plot(s.q, s.p50.astype(float), color=col, lw=2, marker="o", ms=5, mec=SURF, mew=1.2, label="median")
        for h in ("q16", "q28"):
            r = s[s.horizon == h]
            if len(r):
                ax.annotate(
                    f"{float(r.p50.iloc[0]):.2f}",
                    (r.q.iloc[0], float(r.p50.iloc[0])),
                    xytext=(-6, 7),
                    textcoords="offset points",
                    ha="right",
                    fontsize=8,
                    color=TEXT,
                )
        ax.axhline(0, color="#bdbdbd", lw=0.8)
        ax.set_title(name, loc="left", fontsize=9.5)
        ax.set_xticks(s.q)
        ax.set_xticklabels([f"q{int(v)}" for v in s.q])
        ax.set_xlabel("quarters after the cut")
        ax.legend(loc="upper left")
    axes[0].set_ylabel("months of delay, installed compute")
    t = f"Headline: months of delay of installed AI compute under {pair}, by horizon"
    suptitle(fig, t)
    footer(fig, g, src)
    save(fig, out, "fig1_headline")
    r, c = rows["relative"], rows["china"]
    d = g.manifest.get("draws", {}).get("total", 0)
    cap = (
        f"{pair}: the relative installed delay is a median {float(r.loc['q16', 'p50']):.2f} months at q16 (5-95%: "
        f"{float(r.loc['q16', 'p05']):.2f} to {float(r.loc['q16', 'p95']):.2f}) and {float(r.loc['q28', 'p50']):.2f} at q28; China's "
        f"own delay {float(c.loc['q16', 'p50']):.2f} / {float(c.loc['q28', 'p50']):.2f}; {d:,} draws, horizons q4-q28 as built."
    )
    return Fig("fig1_headline", t, cap, src)


def waterfall_rows(g: G.GridRun, q: str) -> tuple[list[tuple[str, str, float, str]], dict]:
    """(kind, label, value, d_numbers): levels carry the level, steps the change; steps under 0.005 fold into one 'other' row so the
    steps add from the like-for-like start to the end."""
    w = G.waterfall(g, "relative", q)
    t = g.waterfall[(g.waterfall.side == "relative") & (g.waterfall.q == q)].set_index("step")
    dn = lambda s: "" if pd.isna(t.loc[s, "d_numbers"]) else str(t.loc[s, "d_numbers"])
    if w["has_draws"]:
        rows = [
            ("level", f"Start: {w['start_run']} (last canonical)", w["start"], ""),
            ("step", "0d Draw set: seed 1 x 1,000 -> the grid's draws", w["draws"], dn("0d")),
            ("level", f"Like for like: {w['start_run'][:7]}'s code on the grid's draws", w["like"], ""),
        ]
    else:  # D-RS-CAND-01: a candidate waterfall, same draws throughout
        rows = [("level", f"Start: {w['start_run']} (on this build's draws)", w["start"], "")]
    shown = 0.0
    for s, lab, d in w["steps"]:
        rows.append(("step", f"{s} {lab}", d, dn(s)))
        shown += d
    other = w["end"] - w["like"] - shown
    rows.append(("step", "Every other step (each under 0.005) and residuals", other, ""))
    rows.append(("level", f"End: {w['end_run']} ({Path(g.waterfall_file).name}'s end run)", w["end"], ""))
    return rows, w


def fig_waterfall(g: G.GridRun, out: Path) -> Fig:
    """Figure: the waterfall from the start to the headline at 16 and 28 quarters."""
    src = (g.waterfall_file, "grid/GRID.csv")
    fig, axes = subplots(1, 2, figsize=(12, 7.2), sharey=True, legend=True)
    info = {}
    for ax, q in zip(axes, ("q16", "q28")):
        rows, w = waterfall_rows(g, q)
        info[q] = w
        own = G.cell(g, G.headline_combo(g), "relative", q)
        info[q]["own"] = float(own.p50) if own is not None else float("nan")
        y = np.arange(len(rows))[::-1]
        run = 0.0
        span = max(r[2] for r in rows if r[0] == "level") - min(r[2] for r in rows if r[0] == "level")
        for yi, (kind, lab, v, _) in zip(y, rows):
            if kind == "level":
                run = v
                ax.plot([v, v], [yi - 0.38, yi + 0.38], color=LEVEL, lw=3, solid_capstyle="butt")
                ax.annotate(f"{v:.2f}", (v, yi), xytext=(6, 0), textcoords="offset points", va="center", fontsize=8.5, fontweight="bold", color=TEXT)
            else:
                col = RED if v > 0 else BLUE
                ax.barh(yi, v, left=run, height=0.56, color=col, edgecolor=SURF, linewidth=1)
                end = run + v
                ax.annotate(
                    "0.00" if abs(v) < 0.005 else f"{v:+.2f}",
                    (max(run, end), yi),
                    xytext=(4, 0),
                    textcoords="offset points",
                    va="center",
                    fontsize=7.5,
                    color=TEXT,
                )
                run = end
        ax.axvline(info[q]["own"], color=TEXT2, lw=0.8, ls=(0, (2, 2)))
        ax.annotate(
            f"this run {info[q]['own']:.2f}",
            (info[q]["own"], y[-1] - 0.55),
            xytext=(0, -2),
            textcoords="offset points",
            ha="center",
            va="top",
            fontsize=7,
            color=TEXT2,
            bbox=dict(boxstyle="square,pad=0.15", fc=SURF, ec="none"),
        )
        ax.set_title(f"{q}: {w['start']:.2f} -> {w['end']:.2f} ({w['total']:+.2f})", loc="left", fontsize=9.5)
        ax.set_xlabel("relative installed delay, median (months)")
        lo = min(r[2] for r in rows if r[0] == "level")
        ax.set_xlim(lo - 0.12 * span - 0.3, lo + 1.18 * span + 0.3)
        ax.set_ylim(y[-1] - 1.1, y[0] + 0.6)
        ax.grid(axis="y", visible=False)
    labs = [wrap(lab, 52) + (f"\n{wrap(dn, 60)}" if dn else "") for _, lab, _, dn in waterfall_rows(g, "q16")[0]]
    axes[0].set_yticks(np.arange(len(labs))[::-1])
    axes[0].set_yticklabels(labs, fontsize=7)
    top_legend(
        fig,
        [
            Patch(color=BLUE, label="step lowers the median"),
            Patch(color=RED, label="step raises it"),
            Line2D([], [], color=LEVEL, lw=3, label="level (median)"),
        ],
    )
    t = (
        "Why the headline moved: from the last canonical p6 run to the grid, as changes in the median"
        if info["q16"]["has_draws"]
        else f"Why the headline moved: from {info['q16']['start_run']} to this build, as changes in the median (same draws)"
    )  # D-RS-CAND-01
    suptitle(fig, t)
    footer(fig, g, src)
    save(fig, out, "fig2_waterfall")
    a, b = info["q16"], info["q28"]
    if not a["has_draws"]:  # D-RS-CAND-01
        cap = (
            f"Relative q16: {a['start_run']}'s {a['start']:.2f} -> {a['end']:.2f} ({a['end'] - a['start']:+.2f} in the median; paired "
            f"median of per-draw changes {a['paired'].get('T', float('nan')):+.2f}); q28: {b['start']:.2f} -> {b['end']:.2f} "
            f"({b['paired'].get('T', float('nan')):+.2f} paired). Steps are changes in the median on the same draws, so they add; the "
            f"file's end run is {a['end_run']}, this run's own median is {a['own']:.2f} / {b['own']:.2f} ({g.waterfall_file}; "
            f"D-RS-GRID-41 method, D-RS-CAND-01)."
        )
        return Fig("fig2_waterfall", t, cap, src)
    cap = (
        f"Relative q16: {a['start_run']}'s {a['start']:.2f} -> like for like {a['like']:.2f} (draw set {a['draws']:+.2f}) -> "
        f"{a['end']:.2f} (code {a['end'] - a['like']:+.2f}); q28: {b['start']:.2f} -> {b['like']:.2f} -> {b['end']:.2f}. Steps are "
        f"changes in the median on the same draws, so they add; the file's end run is {a['end_run']}, this run's own median is "
        f"{a['own']:.2f} / {b['own']:.2f} (D-RS-GRID-41 / 41a)."
    )
    return Fig("fig2_waterfall", t, cap, src)


def tornado_table(g: G.GridRun, top: int = 12, min_swing: float = 0.005) -> pd.DataFrame:
    """The probe's largest swings per parameter, range and own pins, at 16 and 28 quarters."""
    p = G.probe_rows(g).copy()
    p["pin"] = np.where(p.pin_kind.isin(G.RANGE_PINS), "range", np.where(p.pin_kind.isin(["own_central", "interpretation"]), "own", ""))
    p = p[p.pin != ""]
    t = p.pivot_table(index=["param", "dep_kind"], columns=["pin", "horizon"], values="swing", aggfunc="first")
    t.columns = [f"{a}_{b}" for a, b in t.columns]
    t = t.reset_index()
    for c in ("range_q16", "range_q28", "own_q16", "own_q28"):
        if c not in t:
            t[c] = np.nan
    t["size"] = t[["range_q16", "range_q28", "own_q16", "own_q28"]].abs().max(axis=1)
    t = t[t["size"] >= min_swing].sort_values("size", ascending=False).head(top)
    t["cts_set"] = t.dep_kind.str.startswith("cts_sets")
    return t


def fig_tornado(g: G.GridRun, out: Path) -> Fig:
    """Figure: the CTS / IFP probe tornado."""
    src = ("grid/GRID_CTS_PROBE.csv",)
    t = tornado_table(g).iloc[::-1]
    fig, axes = subplots(1, 2, figsize=(11, 0.42 * len(t) + 2.4), sharey=True, legend=True)
    y = np.arange(len(t))
    for ax, q in zip(axes, ("q16", "q28")):
        ax.barh(y + 0.19, t[f"range_{q}"].fillna(0), height=0.36, color=BLUE, edgecolor=SURF, lw=1, label="range pin (low vs high)")
        ax.barh(y - 0.19, t[f"own_{q}"].fillna(0), height=0.36, color=ORANGE, edgecolor=SURF, lw=1, label="own central vs kept value")
        ax.axvline(0, color=TEXT2, lw=0.8)
        ax.set_title(f"{q}", loc="left", fontsize=9.5)
        ax.set_xlabel("swing in the relative median (months)")
        lo_, hi_ = ax.get_xlim()
        ax.set_xlim(lo_ - 0.08 * (hi_ - lo_), hi_)
        ax.grid(axis="y", visible=False)
        big = t[f"range_{q}"].abs().idxmax()
        v = float(t.loc[big, f"range_{q}"])
        ax.annotate(
            f"{v:+.2f}",
            (v, y[list(t.index).index(big)] + 0.19),
            xytext=(-4 if v < 0 else 4, 0),
            textcoords="offset points",
            ha="right" if v < 0 else "left",
            va="center",
            fontsize=7.5,
            color=TEXT,
        )
    axes[0].set_yticks(y)
    axes[0].set_yticklabels([f"{CTS_SET_MARK if r.cts_set else CTS_ONLY_MARK} {r.param}" for r in t.itertuples()], fontsize=8, fontweight="bold", color=TEXT)
    top_legend(
        fig,
        [
            Patch(color=BLUE, label="range pin: median at the high end minus at the low end"),
            Patch(color=ORANGE, label="our own central minus the kept value"),
            Line2D([], [], ls="", label=f"{CTS_SET_MARK} CTS / IFP sets the value (cts_sets_*)   {CTS_ONLY_MARK} CTS only, no primary found (cts_only)"),
        ],
    )
    t_ = "CTS / IFP dependence: single-parameter swings of the headline (relative months)"
    suptitle(fig, t_)
    footer(fig, g, src)
    save(fig, out, "fig3_cts_probe_tornado")
    full = tornado_table(g, top=10_000)
    r16 = full.loc[full.range_q16.abs().idxmax()]
    r28 = full.loc[full.range_q28.abs().idxmax()]
    cap = (
        f"Largest range-pin swings on the headline: {r16.param} {r16.range_q16:+.2f} months at q16, {r28.param} "
        f"{r28.range_q28:+.2f} at q28; {int(full.cts_set.sum())} of the {len(full)} parameters moving it by 0.005 or more are "
        f"CTS-set ({CTS_SET_MARK}), the other {int((~full.cts_set).sum())} are CTS-only ({CTS_ONLY_MARK}); top {len(t)} shown. Single-parameter swings, not shares (D-RS-GRID-42 / 42a)."
    )
    return Fig("fig3_cts_probe_tornado", t_, cap, src)


def fig_wear(g: G.GridRun, out: Path) -> Fig:
    """Figure: the fleet-wear slices against the default."""
    src = ("validation/restructure/b4a/CONSISTENT_SLICE_SIZES.csv", "grid/GRID.csv")
    head = G.PAIRS[0][0]
    rows = G.wear_slices(g, head)
    base = G.combo_of(head, "realloc_none")
    order = [r for k in ("fleet_wear_anchored_v1", "fleet_wear_by_group", "fleet_wear_shared") for r in rows if r["slice"] == k]
    fig, axes = subplots(1, 2, figsize=(11.5, 4.0), sharey=True, legend=True)
    y = np.arange(len(order))[::-1]
    for ax, q in zip(axes, ("q16", "q28")):
        for yi, r in zip(y, order):
            s = g.slices[(g.slices.combo == base) & (g.slices.slice == r["slice"])] if g.slices is not None else pd.DataFrame()
            if len(s) == 1:
                ax.plot([float(s[f"relative_{q}_p05"].iloc[0]), float(s[f"relative_{q}_p95"].iloc[0])], [yi, yi], color=BLUE, lw=1.4, alpha=0.45)
            ax.plot(r[f"paired_{q}"], yi, "o", color=BLUE, ms=8, mec=SURF, mew=1.2)
            ax.plot(r[f"dmed_{q}"], yi, "D", color=ORANGE, ms=6.5, mfc=SURF, mew=1.8)
            ax.annotate(f"{r[f'paired_{q}']:+.2f}", (r[f"paired_{q}"], yi), xytext=(0, 8), textcoords="offset points", ha="center", fontsize=7.5, color=TEXT)
        ax.axvline(0, color=TEXT2, lw=0.9)
        ax.annotate("default (consistent)", (0, y[0] + 0.45), ha="center", fontsize=7, color=TEXT2, bbox=dict(boxstyle="square,pad=0.15", fc=SURF, ec="none"))
        ax.set_title(q, loc="left", fontsize=9.5)
        ax.set_xlabel("relative installed delay vs the default (months)")
        ax.set_ylim(y[-1] - 0.6, y[0] + 0.75)
        ax.grid(axis="y", visible=False)
    labels = {"anchored_v1": "anchored_v1\n(the default before D-RS-B4A-05)", "by_group": "by_group", "shared": "shared\n(known wrong in mechanism)"}
    axes[0].set_yticks(y)
    axes[0].set_yticklabels([labels.get(r["short"], r["short"]) for r in order], fontsize=8)
    top_legend(
        fig,
        [
            Line2D([], [], marker="o", ls="", color=BLUE, ms=7, label="paired median of per-draw differences"),
            Line2D([], [], color=BLUE, alpha=0.45, lw=1.4, label="paired 5-95%"),
            Line2D([], [], marker="D", ls="", color=ORANGE, mfc=SURF, mew=1.8, ms=6, label="difference of medians (this run)"),
        ],
    )
    prov = all(r[f"status_{q}"] != "ok" for r in rows for q in ("q16", "q28"))
    t = f"Fleet-wear slices against the default, {G.PAIRS[0][1]}, no reallocation" + (" (provisional slices, never the headline)" if prov else "")
    suptitle(fig, t)
    footer(fig, g, src)
    save(fig, out, "fig4_fleet_wear_slices")
    sl = {r["short"]: r for r in rows}
    cap = (
        f"Paired (CONSISTENT_SLICE_SIZES.csv) q16 / q28: anchored_v1 {sl['anchored_v1']['paired_q16']:+.2f} / "
        f"{sl['anchored_v1']['paired_q28']:+.2f}, by_group {sl['by_group']['paired_q16']:+.2f} / {sl['by_group']['paired_q28']:+.2f}, "
        f"shared (known wrong in mechanism) {sl['shared']['paired_q16']:+.2f} / {sl['shared']['paired_q28']:+.2f} months; this run's difference of medians (hollow) is "
        + ("larger in size for every slice" if all(abs(r[f"dmed_{q}"]) >= abs(r[f"paired_{q}"]) for r in rows for q in ("q16", "q28")) else "beside each")
        + f" (shared {sl['shared']['dmed_q16']:+.2f} at q16). Slices are provisional, never the headline."
    )
    return Fig("fig4_fleet_wear_slices", t, cap, src)


def fig_fade(g: G.GridRun, out: Path) -> Fig:
    """Figure: the service-fade twins."""
    src = ("grid/GRID.csv", "validation/restructure/adversary/CHALLENGE_NUMBERS.csv")
    f = G.fade(g, G.PAIRS[0][0])
    if not f["ok"]:
        raise SystemExit("the fade_none / fade_discrete twins are not in this run")
    fig, ax = subplots(figsize=(8.6, 4.6))
    keys = (
        ("default", "default (continuous fade)", BLUE, "realloc_none"),
        ("discrete", "fade_discrete", AQUA, "fade_discrete+realloc_none"),
        ("none", "fade_none", ORANGE, "fade_none+realloc_none"),
    )
    x = np.arange(2)
    wdt = 0.26
    plt.rcParams["hatch.linewidth"] = 1.2
    n_prov = 0
    for i, (k, lab, col, suf) in enumerate(keys):
        vals = [f[h][k] for h in ("q16", "q28")]
        for xi, h, v in zip(x, ("q16", "q28"), vals):
            c = G.cell(g, G.combo_of(G.PAIRS[0][0], suf), "relative", h)
            prov = c is None or c.status != "ok"
            n_prov += prov
            ax.bar(xi + (i - 1) * wdt, v, width=wdt - 0.02, color=SURF if prov else col, edgecolor=col, lw=1.4 if prov else 0, hatch=HATCH if prov else None)
    handles = [Patch(color=col, label=lab) for _, lab, col, _ in keys]
    if n_prov:
        handles.append(Patch(facecolor=SURF, edgecolor=TEXT2, hatch=HATCH, label="hatched: provisional cell"))
    for i, (k, lab, col, suf) in enumerate(keys):
        vals = [f[h][k] for h in ("q16", "q28")]
        for xi, v in zip(x, vals):
            ax.annotate(f"{v:.2f}", (xi + (i - 1) * wdt, v), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=7.5)
    p = f["paired"]
    sample = paired_sample(g)
    for xi, h in zip(x, ("q16", "q28")):
        txt = f"fade share\ndifference of medians: {100 * f[h]['share']:.0f}%"
        if p:
            txt += f"\npaired median ({sample}AN-08): {p[0 if h == 'q16' else 1]}%"
        ax.annotate(txt, (xi - 1.5 * wdt, f[h]["default"] * 1.08 + 0.6), fontsize=7.5, color=TEXT, ha="left", va="bottom")
    ax.set_xticks(x)
    ax.set_xticklabels(["16 quarters after the cut (q16)", "28 quarters (q28)"])
    ax.set_ylabel("relative installed delay, median (months)")
    ax.set_ylim(0, max(f[h]["default"] for h in ("q16", "q28")) * 1.45)
    ax.grid(axis="x", visible=False)
    ax.legend(handles=handles, loc="upper left")
    t = f"Service fade: its share of the headline ({G.PAIRS[0][1]}, no reallocation)"
    suptitle(fig, t)
    footer(fig, g, src)
    save(fig, out, "fig5_service_fade")
    pair = f" and {p[0]}% / {p[1]}% as a paired median of per-draw differences ({sample}CHALLENGE_NUMBERS AN-08)" if p else ""
    cap = (
        f"Default {f['q16']['default']:.2f} / {f['q28']['default']:.2f} months (q16 / q28), fade_discrete {f['q16']['discrete']:.2f} / "
        f"{f['q28']['discrete']:.2f}, fade_none {f['q16']['none']:.2f} / {f['q28']['none']:.2f}: the fade carries "
        f"{100 * f['q16']['share']:.0f}% / {100 * f['q28']['share']:.0f}% of the median as a difference of medians{pair}."
        + (" The fade twins (fade_none, fade_discrete) are provisional cells, drawn hatched." if n_prov else "")
    )
    return Fig("fig5_service_fade", t, cap, src)


def paired_sample(g: G.GridRun) -> str:
    """AN-08's sample as the challenger filed it (e.g. 'seed 1 x 300, '), or '' when the row does not say."""
    if g.challenge is None:
        return ""
    r = g.challenge[g.challenge.iloc[:, 0] == "AN-08"]
    m = re.search(r"seed \d+ x [\d,]+", " ".join(str(v) for v in r.values.ravel()))
    return f"{m.group(0)}, " if m else ""


def fig_levels(g: G.GridRun, out: Path) -> Fig:
    """Figure: China's and the West's compute levels for the headline combo."""
    src = ("grid/GRID.csv", "grid/GRID_MANIFEST.json")
    combo = G.headline_combo(g)
    d = levels(g, combo)
    unit = g.manifest.get("units", {}).get("h100e", "H100e")
    fig, axes = subplots(1, 2, figsize=(10, 4.2))
    for ax, side, name in ((axes[0], "china", "China"), (axes[1], "west", "The West")):
        for lev, col, lab in (("baseline", BLUE, "baseline (without the policy)"), ("shocked", ORANGE, "shocked (the policy with retaliation)")):
            s = d[(d.side == side) & (d.level == lev)]
            ax.fill_between(s.q, s.p05, s.p95, color=col, alpha=0.13, lw=0)
            ax.plot(s.q, s.p50, color=col, lw=2, marker="o", ms=5, mec=SURF, mew=1.2, label=lab)
            last = s.iloc[-1]
            ax.annotate(
                f"{last.p50:,.0f}" if last.p50 >= 100 else f"{last.p50:,.1f}",
                (last.q, last.p50),
                xytext=(5, 5 if lev == "baseline" else -5),
                textcoords="offset points",
                va="bottom" if lev == "baseline" else "top",
                fontsize=7.5,
                color=TEXT,
            )
        ax.set_yscale("log")
        ax.set_title(f"{name}: installed compute", loc="left", fontsize=9.5)
        qs = sorted(d.q.unique())
        ax.set_xticks(qs)
        ax.set_xticklabels([f"q{int(v)}" for v in qs])
        ax.set_xlim(min(qs) - 1, max(qs) + 3.5)
        ax.set_xlabel("quarters after the cut (end of quarter cut + k)")
        ax.set_ylabel(f"{unit} (log scale)")
    axes[0].legend(loc="upper left")
    t = f"Installed AI compute, China and the West, baseline vs shocked ({dict(G.PAIRS).get(combo, combo)})"
    suptitle(fig, t)
    footer(fig, g, src)
    save(fig, out, "fig6_installed_levels")
    tm = g.manifest.get("timing", {})
    v = lambda side, lev, h: float(d[(d.side == side) & (d.level == lev) & (d.horizon == h)].p50.iloc[0])
    cap = (
        f"Medians with 5-95% bands, {unit}: at q16 China {v('china', 'baseline', 'q16'):.1f} baseline vs "
        f"{v('china', 'shocked', 'q16'):.1f} shocked, the West {v('west', 'baseline', 'q16'):,.0f} vs {v('west', 'shocked', 'q16'):,.0f}. "
        f"Level timing ({tm.get('rule', 'D-RS-GRID-36')}): a level at q<k> is the end of quarter cut + k, one quarter later than "
        f"China's months at q<k>."
    )
    return Fig("fig6_installed_levels", t, cap, src)


BASIS_ORDER = ("primary_derived", "mixed", "own_judgement")
BASIS_LABEL = {"primary_derived": "primary-derived", "mixed": "mixed", "own_judgement": "own judgement", "cts_ifp_relay": "CTS / IFP relay"}
STATUS = (
    ("independent", "independent", BLUE),
    ("cts_as_one_of_several", "CTS one of several", AQUA),
    ("cts_only_no_primary_found", "CTS only (no primary found)", ORANGE),
)


def fig_cts_independence(g: G.GridRun, out: Path) -> Fig:
    """Figure: the CTS independence statuses by px file."""
    src = ("validation/restructure/px/CTS_INDEPENDENCE_px*.csv", "validation/restructure/CTS_INDEPENDENCE*.csv")  # D-RS-EUNDO-01c
    c = G.cts_counts(g)
    lanes = sorted(c["by_lane"])
    allp = pd.concat([d.assign(_lane=k) for k, d in g.px.items()], ignore_index=True)
    ind = allp[allp.status == "independent"]
    basis = ind["basis"].fillna("not stated").astype(str) if "basis" in ind else pd.Series("not stated", index=ind.index)
    order = [b for b in BASIS_ORDER if b in set(basis)] + sorted(set(basis) - set(BASIS_ORDER))
    fig, ax = subplots(figsize=(9.2, 4.8))
    x = np.arange(len(lanes) + 1)
    wdt = 0.26
    handles = []
    for i, (k, lab, col) in enumerate(STATUS):
        vals = [c["by_lane"][ln].get(k, 0) for ln in lanes] + [c["total"].get(k, 0)]
        if k == "independent":  # split by the files' basis column, one ordinal blue ramp
            bottom = np.zeros(len(x))
            for j, b in enumerate(order):
                seg = [int(((ind._lane == ln) & (basis == b)).sum()) for ln in lanes] + [int((basis == b).sum())]
                colb = BLUE_RAMP[min(j, len(BLUE_RAMP) - 1)]
                ax.bar(x + (i - 1) * wdt, seg, bottom=bottom, width=wdt - 0.02, color=colb, edgecolor=SURF, lw=1)
                handles.append(Patch(color=colb, label=f"independent: {BASIS_LABEL.get(b, b)}"))
                bottom += seg
        else:
            ax.bar(x + (i - 1) * wdt, vals, width=wdt - 0.02, color=col, edgecolor=SURF, lw=1)
            handles.append(Patch(color=col, label=lab))
        for xi, v in zip(x, vals):
            ax.annotate(str(v), (xi + (i - 1) * wdt, v), xytext=(0, 2), textcoords="offset points", ha="center", fontsize=7.5)
    ax.axvline(len(lanes) - 0.5, color=GRIDC, lw=1)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{ln.upper()}\n({sum(c['by_lane'][ln].values())} rows)" for ln in lanes] + [f"All lanes\n({c['rows']} rows)"])
    ax.set_ylabel("parameter rows (count)")
    ax.grid(axis="x", visible=False)
    ax.legend(handles=handles, loc="upper left", fontsize=7.5)
    ax.set_ylim(0, max(c["total"].values()) * 1.12)
    t = f"Status of the {c['rows']} CTS / IFP-dependent parameter rows after the re-derivation lanes"
    suptitle(fig, t)
    footer(fig, g, src)
    save(fig, out, "fig7_cts_independence")
    tt = c["total"]
    split = ", ".join(f"{BASIS_LABEL.get(b, b)} {int((basis == b).sum())}" for b in order)
    cap = (
        f"Of {c['rows']} rows examined: independent {tt.get('independent', 0)}, CTS as one of several "
        f"{tt.get('cts_as_one_of_several', 0)}, CTS only (no primary found) {tt.get('cts_only_no_primary_found', 0)}; by lane "
        + "; ".join(f"{ln.upper()} " + "/".join(str(c["by_lane"][ln].get(k, 0)) for k, _, _ in STATUS) for ln in lanes)
        + ". "
        f"'Independent' means the value does not rest on the CTS / IFP figure; it need not come from a primary source, and it "
        f"includes rows resting on our own judgement (by basis: {split})."
    )
    return Fig("fig7_cts_independence", t, cap, src)


def fig_responses(g: G.GridRun, out: Path) -> Fig:
    """Figure: the relative delay under each of China's responses."""
    src = ("grid/GRID.csv",)
    fig, axes = subplots(1, 2, figsize=(10.5, 5.2), sharey=True, legend=True)
    n = len(G.RESPONSES)
    y = np.arange(n)[::-1]
    labels = [lab for _, lab in G.RESPONSES]
    for ax, q in zip(axes, ("q16", "q28")):
        for (head, _plab), col, off in zip(G.PAIRS, (BLUE, ORANGE), (0.15, -0.15)):
            for yi, (lab, _k, a, b) in zip(y, G.responses(g, head)):
                r = a if q == "q16" else b
                if r is None or not np.isfinite(float(r.p50)):
                    continue
                prov = r.status != "ok"
                ax.plot([float(r.p05), float(r.p95)], [yi + off] * 2, color=col, lw=1.3, alpha=0.5)
                ax.plot(float(r.p50), yi + off, "o", color=col, ms=7, mec=col if prov else SURF, mfc=SURF if prov else col, mew=1.6 if prov else 1.0)
        ax.axvline(0, color=TEXT2, lw=0.8)
        fade_y = [yi for yi, (suf, _) in zip(y, G.RESPONSES) if suf.startswith("fade_")]
        if fade_y:
            ax.axhline(max(fade_y) + 0.5, color=TEXT2, lw=0.8, ls=(0, (4, 3)))
        ax.set_title(q, loc="left", fontsize=9.5)
        ax.set_xlabel("relative installed delay (months), median and 5-95%")
        ax.grid(axis="y", visible=False)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels(labels, fontsize=8)
    top_legend(
        fig,
        [
            Line2D([], [], marker="o", ls="-", color=BLUE, ms=7, label=G.PAIRS[0][1]),
            Line2D([], [], marker="o", ls="-", color=ORANGE, ms=7, label=G.PAIRS[1][1]),
            Line2D([], [], marker="o", ls="", color=TEXT2, mfc=SURF, mew=1.6, ms=7, label="hollow: provisional cell"),
        ],
    )
    t = "China's responses and the fade twins: the relative installed delay under each"
    suptitle(fig, t)
    footer(fig, g, src)
    save(fig, out, "fig8_responses")
    rs = {lab: (a, b) for lab, _, a, b in G.responses(g, G.PAIRS[0][0])}
    lo = min(((lab, float(a.p50)) for lab, (a, _) in rs.items() if a is not None), key=lambda x: x[1])
    d = rs[G.RESPONSES[0][1]][0]
    cap = (
        f"{G.PAIRS[0][1]}: the default (no reallocation) is {float(d.p50):.2f} months at q16; the lowest median at q16 is "
        f"{lo[0]}, {m2(lo[1])}; {G.PAIRS[1][1]} beside it. Below the dashed line, the fade twins: a mechanism switched, not a response; hollow points are provisional cells."
    )
    return Fig("fig8_responses", t, cap, src)


FIGURES = (fig_headline, fig_waterfall, fig_tornado, fig_wear, fig_fade, fig_levels, fig_cts_independence, fig_responses)


def render(g: G.GridRun, out: Path) -> list[Fig]:
    """Write every figure and the captions file, refusing a title or caption that uses the code name."""
    figs = [f(g, out) for f in FIGURES]
    for f in figs:
        for s in (f.title, f.caption):
            if "MATCH" in s:
                raise SystemExit(f"{f.name}: a title or caption names the code name; the model is {G.MODEL_NAME}")
    with open(out / CAPTIONS, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["figure_file", "title", "caption", "source_files", "run_id"])
        for f in figs:
            w.writerow([f"{f.name}.png", f.title, f.caption, "; ".join(f.sources), g.run_id])
    print(f"-> {len(figs)} figures (PNG + SVG) and {CAPTIONS} in {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")
    return figs


def links(figs: list[Fig], rel: str = "figures") -> list[str]:
    """Markdown lines linking the figures (for the docs hook)."""
    out = ["## Figures", ""]
    for f in figs:
        out += [f"![{f.title}]({rel}/{f.name}.png)", "", f"*{f.title}.* {f.caption} ([SVG]({rel}/{f.name}.svg))", ""]
    return out


def main(argv: list[str] | None = None) -> None:
    """Command line: write the figures of a grid run."""
    ap = argparse.ArgumentParser(description="write the figures of a grid run")
    ap.add_argument("--grid-run", help="the grid run id (default: the canonical run in evidence/tables/run_roles.csv)")
    ap.add_argument("--pending", action="store_true", help="render a run that is not (yet) canonical, labelled 'pending canonical'")
    ap.add_argument("--out-dir", default=str(DRAFTS), help=f"where to write (default {DRAFTS.relative_to(ROOT)})")
    a = ap.parse_args(argv)
    g = G.load(a.grid_run, a.pending)
    out = Path(a.out_dir)
    render(g, out if out.is_absolute() else ROOT / out)


if __name__ == "__main__":
    main()
