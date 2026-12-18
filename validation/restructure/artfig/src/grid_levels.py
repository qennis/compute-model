"""A1 (four files: A1_china, A1_china_log, A1_us, A1_us_log), A9 and A26 on build 1857fdc1, run grid-20261209-1857fdc1.
Levels of installed AI compute in million H100-equivalents, end-2026 to end-2030, from the per-draw export (see artgrid.py):
China = china_installed_total (China alone, frontier-usable stock, stock_def fu); US = us_installed (the US alone).
No new controls = the export's baseline arrays; the package = ndaa_fy27_final+retal_tc shocked arrays (static China; retal_tc leaves
China unchanged on this build). Reallocation (A1 bands, A9, A26) reads ndaa_fy27_final+retal_tc+realloc_{none,floor,mix,full}
from the realloc export (grid-20261209-1857fdc1-realloc) when it exists; floor / mix / full are Class U (bands only, no median).
The export starts at end-2026; history from 2023 is not in it (STATUS).

usage: python validation/restructure/artfig/src/grid_levels.py OUT_DIR"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

LANE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(LANE / "src")]
import artgrid as G  # noqa: E402
from artstyle import C, SRC_MODEL, finish, fmt_months, frame, nolabel, range_bar, write  # noqa: E402
import stockdef  # noqa: E402  (the one headline stock definition; follows the export's manifest, so the 9 Dec fu export keeps its wording)

STOCK = stockdef.HEADLINE_SHORT  # "frontier-usable" (9 Dec export) | "all installed AI chips"
FU = stockdef.HEADLINE_DEF == "fu"

PKG = "ndaa_fy27_final+retal_tc"
RL = {k: f"ndaa_fy27_final+retal_tc+realloc_{k}" for k in ("none", "floor", "mix", "full")}
RLAB = {
    "none": "fabs keep their product mix (static China)",
    "mix": "AI work first within each fab",
    "full": "AI first call on every tool across the fleet",
    "floor": "fleet-wide AI priority down to a floor on non-AI output (60%, assumed range 30-90%)",
}
SRC = f"{SRC_MODEL}, run {G.RUN} (build {G.BUILD}); per-run export"
FOOT = f"{SRC_MODEL}; run and code in caption"  # no run ids in the figure footer
BAND = "5th-95th percentile of 10,000 model runs"
Q = (5, 25, 50, 75, 95)
X = np.arange(17)
TICKS = ([0, 4, 8, 12, 16], ["end-\n2026", "end-\n2027", "end-\n2028", "end-\n2029", "end-\n2030"])
NUMS: list = []
ORANGE, GREEN = "#C8742C", "#4C8C6A"


def have_realloc():
    """True when the realloc export holds every reallocation state."""
    return all((G.QXR / c / "s5.npz").exists() for c in RL.values())


def levels():
    """Per-draw installed levels (China and the US, no new controls and the package, plus the reallocation states if present)."""
    uk = {k: G.us_key(PKG, k) for k in ("us_installed_baseline", "us_installed_shocked", "us_installed_end2026_baseline")}  # D-PILZ-MERGE-MIRROR-01
    z = G.load(PKG, ["china_installed_total_baseline", "china_installed_total_shocked", *uk.values()])
    us_b = np.column_stack([z[uk["us_installed_end2026_baseline"]], z[uk["us_installed_baseline"]]])
    us_s = np.column_stack([z[uk["us_installed_end2026_baseline"]], z[uk["us_installed_shocked"]]])
    # D-RS-NORETAL-01: no retaliation in the NDAA article; the package alone does not act on the West, so its US path is us_b
    out = {"cn_nnc": z["china_installed_total_baseline"], "cn_ndaa": z["china_installed_total_shocked"], "us_nnc": us_b, "us_ndaa": us_b, "us_tc": us_s}
    if have_realloc():
        for k, c in RL.items():
            zz = G.load(c, ["china_installed_total_shocked", "china_installed_total_baseline", "delay_china_installed"])
            assert np.allclose(zz["china_installed_total_baseline"], out["cn_nnc"]), "realloc baseline differs"
            out[f"cn_{k}"] = zz["china_installed_total_shocked"]
            out[f"d_{k}"] = np.nan_to_num(zz["delay_china_installed"], nan=0.0)
        assert np.allclose(out["cn_none"], out["cn_ndaa"]), "realloc none differs from the static package"
    return out


def band(a, arr, col, lab, med=True, alpha=0.16, ls="-"):
    """Draw a 5-95 band and, if `med`, its median line."""
    p = np.percentile(arr, Q, axis=0)
    a.fill_between(X, p[0], p[4], color=col, alpha=alpha, lw=0)
    if med:
        a.plot(X, p[2], color=col, lw=2.2, ls=ls)
    else:
        a.plot(X, p[0], color=col, lw=0.9)
        a.plot(X, p[4], color=col, lw=0.9)
    return p


def rows_for(fig, panel, series, arr, plotted):
    """_data.csv rows for one series, one per quarter end."""
    lab = ["end-2026Q4"] + [f"end-{q}" for q in G.manifest()["quarter_labels"]]
    out = []
    for j in range(17):
        p = np.percentile(arr[:, j], Q)
        out.append(
            dict(
                figure=fig,
                panel=panel,
                series=series,
                x=lab[j],
                x_label=lab[j],
                unit="M H100e",
                p05=p[0],
                p25=p[1],
                p50=p[2],
                p75=p[3],
                p95=p[4],
                n_draws=arr.shape[0],
                plotted=plotted,
                status="ok",
                source=SRC,
            )
        )
    return out


def a1(out, L):
    """No reallocation lines (one thing at a time: the package vs no new controls); reallocation is A9."""
    for name, us, log in (("A1_china", False, False), ("A1_china_log", False, True), ("A1_us", True, False), ("A1_us_log", True, True)):
        sub = (
            f"Installed AI compute; China alone, {STOCK}"
            + ("; the US alone" if us else "")
            + ".\n"
            + "Line: median; band: 5th-95th percentile of 10,000 runs. Package: static China (no reallocation)."
        )
        fig, axes = frame(
            "The NDAA package slows China's AI build-out; it does not stop it"
            if not us
            else "The NDAA package changes little relative to the existing US-China gap",
            sub,
            FOOT,
            right=0.80,
        )
        a = axes[0]
        rows = []
        p = band(a, L["cn_nnc"], C.GRAPHITE, "No new controls")
        # on the linear US file the two China lines end a few pixels apart; their labels are pulled apart in points (they overlapped)
        sep = 8 if us and not log else 0
        a.annotate(
            "China, no new controls",
            (16.3, p[2][-1]),
            xytext=(0, sep),
            textcoords="offset points",
            color=C.GRAPHITE,
            fontsize=10,
            va="center",
            fontweight="bold",
            annotation_clip=False,
        )
        rows += rows_for(name, "China", "no new controls", L["cn_nnc"], "median + 5-95")
        p2 = band(a, L["cn_ndaa"], C.BLUE, "Package")
        a.annotate(
            "China, FY27 NDAA package" if sep else "China, FY27 NDAA\npackage",
            (16.3, p2[2][-1] * (0.85 if log else 0.9 if not us else 1.0)),
            xytext=(0, -1.25 * sep),
            textcoords="offset points",
            color=C.BLUE,
            fontsize=10,
            va="center",
            fontweight="bold",
            annotation_clip=False,
        )
        rows += rows_for(name, "China", "FY27 NDAA package (static)", L["cn_ndaa"], "median + 5-95")
        if us:
            p3 = band(a, L["us_ndaa"], C.INK, "US", alpha=0.10)
            a.text(16.3, p3[2][-1], "US", color=C.INK, fontsize=10, va="center", fontweight="bold")
            rows += rows_for(name, "US", "US (the package does not change it)", L["us_ndaa"], "median + 5-95")
        if log:
            import matplotlib.ticker as mt

            a.set_yscale("log")
            a.yaxis.set_major_locator(mt.LogLocator(base=10, subs=(1.0, 2.0, 5.0)))
            a.yaxis.set_minor_formatter(mt.NullFormatter())
        a.set_xticks(TICKS[0])
        a.set_xticklabels(TICKS[1])
        a.set_xlim(0, 16)
        a.set_ylabel(("Installed AI compute, million H100e" if FU else stockdef.HEADLINE_UNIT[0].upper() + stockdef.HEADLINE_UNIT[1:]) + (" (log scale)" if log else ""))
        a.set_xlabel("Quarter end")
        a.yaxis.set_major_formatter(
            __import__("matplotlib").ticker.FuncFormatter(lambda v, _: "0" if v == 0 else (f"{v:,.0f}" if v >= 1 else f"{v:g}"))
        )  # unit only in the axis title
        finish(fig, axes, out / "figures", name)
        write(rows, out / "figures" / f"{name}_data.csv")
    for k, arr in (("nnc", L["cn_nnc"]), ("ndaa", L["cn_ndaa"])):
        for y in ("2028", "2030"):
            num(
                f"china_installed_{k}_{y}",
                f"China's installed AI compute, end-{y}, {k} (China alone, {STOCK})",
                PKG,
                f"end-{y}",
                "M H100e",
                arr[:, G.STEP[y]],
                f"export china_installed_total_{'baseline' if k == 'nnc' else 'shocked'}",
            )
    for y in ("2028", "2030"):
        num(
            f"us_installed_{y}",
            f"US installed AI compute, end-{y} (US alone; the package alone does not change it; D-RS-NORETAL-01)",
            PKG,
            f"end-{y}",
            "M H100e",
            L["us_ndaa"][:, G.STEP[y]],
            "export us_installed_baseline",
        )


def num(key, quantity, state, date, unit, a, srccol, range_only=False):
    """Append one ARTICLE_NUMBERS row computed from a per-draw array."""
    p = np.percentile(a, Q)
    NUMS.append(
        dict(
            key=key,
            quantity=quantity + (" (range only: named state, Class U)" if range_only else ""),
            scenario_state=state,
            date=date,
            unit=unit,
            p05=p[0],
            p25=p[1],
            p50=None if range_only else p[2],
            p75=p[3],
            p95=p[4],
            n_draws=len(a),
            run_id=G.RUN,
            source_column=srccol,
        )
    )


def a9(out, L):
    """One big dot-and-range for static China, a range bar per reallocation
    state (named states: range only), end-2030, one shared axis; end-2028 stays in the data file and ARTICLE_NUMBERS."""
    items = [
        ("none", "Static China: fabs keep\ntheir product mix"),
        ("mix", "AI work first\nwithin each fab"),
        ("full", "AI first call on every\ntool across the fleet"),
    ]
    fig, axes = frame(
        "Reallocating fabs to AI claws back much of the package's delay",
        "China's delay behind its no-new-controls path at end-2030 under the FY27 NDAA package,\nby how China's fabs shift to AI work.",
        FOOT,
        left=0.31,
        right=0.93,
    )
    a = axes[0]
    rows = []
    n = len(items)
    for i, (k, lab) in enumerate(items):
        y = n - 1 - i
        for yr in ("2028", "2030"):
            rows.append(
                dict(
                    figure="A9",
                    panel=f"end-{yr}",
                    series=f"package, reallocation {k}: {RLAB[k]}",
                    x=f"end-{yr}",
                    x_label=lab.replace("\n", " "),
                    unit="months",
                    **dict(zip(("p05", "p25", "p50", "p75", "p95"), np.percentile(L[f"d_{k}"][:, G.STEP[yr]], Q))),
                    n_draws=L[f"d_{k}"].shape[0],
                    plotted=("median + 5-95" if k == "none" else "5-95 only") if yr == "2030" else "not plotted (data only)",
                    status="ok",
                    source=SRC,
                )
            )
        p = np.percentile(L[f"d_{k}"][:, G.STEP["2030"]], Q)
        if k == "none":
            range_bar(a, y, p[0], p[4], C.BLUE, width=0.42, alpha=0.22, zorder=3)
            a.plot([p[2]], [y], "o", color=C.BLUE, ms=22, zorder=5)
            a.axvline(p[2], color=C.BLUE, lw=1, ls=(0, (2, 2)), alpha=0.6, zorder=1)
            a.text(
                p[4] + 0.3, y, f"{fmt_months(p[2])} months\n({fmt_months(p[0])}-{fmt_months(p[4])})", va="center", fontsize=13, fontweight="bold", color=C.BLUE
            )
        else:
            range_bar(a, y, p[0], p[4], C.GRAPHITE, width=0.42, alpha=0.30, zorder=3)
            a.text(p[4] + 0.3, y, f"{fmt_months(p[0])} to {fmt_months(p[4])}", va="center", fontsize=12, color=C.INK)
    a.set_yticks(range(n)[::-1], [lab for _, lab in items], fontsize=11.5)
    for t_, (k, _) in zip(a.get_yticklabels(), items):
        if k == "none":
            t_.set_color(C.BLUE)
            t_.set_fontweight("bold")
    nolabel(a, "y")
    a.set_ylim(-0.6, n - 0.4)
    a.set_xlim(left=min(0, a.get_xlim()[0]))
    a.set_xlim(right=a.get_xlim()[1] + 2.5)
    a.axvline(0, color=C.MUTED, lw=0.8)
    a.set_xlabel("China's delay at end-2030, months (bar: 5th-95th percentile of 10,000 runs)")
    a.grid(axis="y", visible=False)
    finish(fig, axes, out / "figures", "A9")
    write(rows, out / "figures" / "A9_data.csv")
    for k in ("none", "floor", "mix", "full"):
        for y in ("2028", "2030"):
            num(
                f"delay_ndaa_{k}_{y}",
                f"China's delay at end-{y}, package, reallocation {k}: {RLAB[k]}",
                RL[k],
                f"end-{y}",
                "months",
                L[f"d_{k}"][:, G.STEP[y]],
                f"realloc export delay_china_installed step {G.STEP[y]}",
                range_only=(k != "none"),
            )


def a26(out, L):
    """A26: China's installed AI compute under each reallocation state. Mix is kept: it is "AI first within each fab"
    (configs/toy.yaml phase4 policies: M-mix "the AI fabs' other products make way"; model/china.py CHANNELS: the mix channel
    moves the AI fabs' own other lines); it is shown under a plain name. Log-axis tick labels are formatted as text
    (rcParams text.parse_math is off, so the default log formatter printed raw LaTeX)."""
    from matplotlib.ticker import FixedLocator, FuncFormatter, NullFormatter, NullLocator

    fig, axes = frame(
        "Reallocation keeps China's AI compute near its no-new-controls path",
        f"China alone, {STOCK}. Line: median; band: 5th-95th percentile of 10,000 runs.\nReallocation states (named): range only, dashed edges.",
        FOOT,
        right=0.76,
    )
    a = axes[0]
    rows = []
    for key, lab, col, med in (
        ("cn_nnc", "No new controls", C.GRAPHITE, True),
        ("cn_none", "Package, static China\n(no reallocation)", C.BLUE, True),
        ("cn_mix", "Package, AI first\nwithin each fab", GREEN, False),
        ("cn_full", "Package, AI first call\non every tool, fleet-wide", ORANGE, False),
    ):
        if med:
            band(a, L[key], col, lab, med=True, alpha=0.08 if key == "cn_nnc" else 0.14)
        else:  # a named state: range only, an unfilled band (its two edges, dashed, in the state's colour)
            pk = np.percentile(L[key], Q, axis=0)
            for e in (pk[0], pk[4]):
                a.plot(X, e, color=col, lw=1.5, ls=(0, (3, 2)))
        rows += rows_for("A26", "China", lab.replace("\n", " "), L[key], "median + 5-95" if med else "5-95 only")
    ends = {"cn_nnc": None, "cn_none": None, "cn_mix": None, "cn_full": None}
    a.set_yscale("log")
    lo, hi = a.get_ylim()
    dec = [v for v in (0.5, 1, 2, 3, 5, 10, 20, 30, 50, 100) if lo <= v <= hi]
    a.yaxis.set_major_locator(FixedLocator(dec))
    a.yaxis.set_minor_locator(NullLocator())
    a.yaxis.set_minor_formatter(NullFormatter())
    a.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    a.set_ylabel("Million H100-equivalents, log scale" if FU else f"{stockdef.HEADLINE_UNIT[0].upper() + stockdef.HEADLINE_UNIT[1:]}, log scale", fontsize=11, color=C.GRAPHITE)
    a.set_xlabel("Quarter end", fontsize=11, color=C.GRAPHITE)
    for key, lab, col, med in (
        ("cn_nnc", "No new controls", C.GRAPHITE, True),
        ("cn_none", "Package, static China\n(no reallocation)", C.BLUE, True),
        ("cn_mix", "Package, AI first\nwithin each fab", GREEN, False),
        ("cn_full", "Package, AI first call\non every tool, fleet-wide", ORANGE, False),
    ):
        p = np.percentile(L[key][:, -1], Q)
        ends[key] = (p[2] if med else p[4], lab, col)
    # labels at the right edge, spread so they do not collide (log space)
    order = sorted(ends.values(), key=lambda t: t[0])
    ys, last = [], None
    for v, lab, col in order:
        y = v if last is None else max(v, last * 1.28)
        ys.append((y, lab, col))
        last = y
    for y, lab, col in ys:
        a.text(16.3, y, lab, color=col, fontsize=10, va="center", fontweight="bold")
    a.set_xticks(TICKS[0])
    a.set_xticklabels(TICKS[1])
    a.set_xlim(0, 16)
    a.grid(axis="x", visible=False)
    finish(fig, axes, out / "figures", "A26")
    write(rows, out / "figures" / "A26_data.csv")
    num(
        "china_installed_ndaa_mix_2030",
        "China's installed AI compute, end-2030, package with mix reallocation (AI first within each fab)",
        RL["mix"],
        "end-2030",
        "M H100e",
        L["cn_mix"][:, 16],
        "realloc export china_installed_total_shocked",
        range_only=True,
    )
    num(
        "china_installed_ndaa_full_2030",
        "China's installed AI compute, end-2030, package with full reallocation",
        RL["full"],
        "end-2030",
        "M H100e",
        L["cn_full"][:, 16],
        "realloc export china_installed_total_shocked",
        range_only=True,
    )


def main(out: Path, figs=None):
    """Render A1, A9 and A26 (or the requested ones) and write ARTICLE_NUMBERS rows."""
    L = levels()
    if not figs or "A1" in figs:
        a1(out, L)
    if "d_none" in L:
        if not figs or "A9" in figs:
            a9(out, L)
        if not figs or "A26" in figs:
            a26(out, L)
    else:
        print("realloc export not complete: A1 without floor band; A9 / A26 skipped")
    pd.DataFrame(NUMS).to_csv(out / "numbers_levels.csv", index=False)
    for n in NUMS:
        print(n["key"], round(n["p05"], 1), n["p50"] and round(n["p50"], 1), round(n["p95"], 1))


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2:])
