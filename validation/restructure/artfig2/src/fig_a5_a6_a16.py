"""Render A5 (servicing fade), A6 (spares) and A16 (sensitivity tornado + VOI) (D-RS-ARTFIG2-01, -01a).

Reads the outputs of a16_sensitivity.py and a5_a6_fleet.py (nothing here re-runs the model) and writes, per figure, A<n>.png
(2400 x 1500), A<n>.svg and A<n>_data.csv (one row per plotted value: p05 / p25 / p50 / p75 / p95 over draws, n_draws, source).

Usage (repo root): python validation/restructure/artfig2/src/fig_a5_a6_a16.py A16_DIR A56_DIR OUT_DIR MODEL_BUILD
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import artstyle as S  # noqa: E402
from artstyle import C, plt  # noqa: E402

SCRIPT = "validation/restructure/artfig2/src/fig_a5_a6_a16.py"
PKG = "FY27 NDAA package"
LABEL = {  # plain names (rows' notes in params / library/params); range = the row's low-high
    "scenario.cut_effectiveness.part": "Share of cut spare parts that stop reaching China",
    "etch.headroom": "China's spare etch capacity (etch over litho, AI fabs)",
    "ndaa10323.service_denial": "Share of servicing denied under Sec. 10323 licences",
    "scenario.cut_start_q": "Quarter the cuts start (2027Q3 to 2028Q2)",
    "etch.rate_q": "China's pre-cut Western etch imports per quarter",
    "litho.resist.delta_q": "Quarters for domestic resist to replace Japan's",
    "service.scanner.cover_growth_q": "Growth of Chinese scanner servicing per quarter",
    "fleet.logic.ai_fab_share": "Share of logic tools at AI-relevant fabs",
    "svc.scanner.stages.recal": "Scanner stage drift China can correct",
    "svc.scanner.sensors.recal": "Scanner sensor drift China can correct",
    "conv.compliant_stock0": "Compliant-chip stock at the start (M H100e)",
    "service.scanner.cover_max": "Ceiling of Chinese scanner servicing cover",
    "service.hbm.cover": "Chinese servicing cover of HBM tools at the cut",
    "litho.light_src.r_keep": "Light-source repair capability kept after the cut",
    "hbm.thin.share_jp": "Share of HBM wafer-thinning tools on Japan's lever",
    "litho.resist.alpha": "Share of lost resist replaced by domestic supply",
    "litho.resist.dom_share_end": "China's own share of its resist supply (baseline)",
    "svc.etch.software.recal": "Etch software and recipe drift China can correct",
    "svc.bond.alignment.recal": "HBM bonder alignment drift China can correct",
    "service.hbm.cover_growth_q": "Growth of Chinese HBM-tool servicing per quarter",
    "hbm_thin.wheel_blade.delta_q": "Quarters to replace thinning wheels and blades",
    "litho.light_src.delta_q": "Quarters to replace light-source parts",
    "litho.stage_optics.delta_q": "Quarters to replace stage and optics parts",
    "svc.scanner.lens.recal": "Scanner lens drift China can correct",
    "svc.scanner.calibration.recal": "Scanner calibration drift China can correct",
    "svc.scanner.immersion.recal": "Scanner immersion drift China can correct",
    "etch.rf_gen.alpha": "Share of lost etch RF generators replaced by domestic supply",
    "litho.gen_spares.delta_q": "Quarters to replace general scanner spares",
    "litho.beta": "How much scanner downtime cuts litho capacity (judgement)",
    "conv.chip_growth_q": "Growth per quarter of compute per chip China makes",
    "scenario.cut_effectiveness.tool": "Share of cut tools that stop reaching China",
    "hbm_thin.wheel_blade.alpha": "Share of lost HBM thinning wheels replaced at home",
    "etch.sic_ring.alpha": "Share of lost etch SiC rings replaced at home",
    # PILZ merge (18 Dec): inputs that entered the tornado / VOI lists under the smuggling world (D-PILZ-MERGE-SMUGGLING-01)
    "nonfab.smuggled.reach.ndaa_fy27_pkg": "Share of smuggled compute the package removes",
    "nonfab.smuggled.reach.csa10301": "Share of smuggled compute the Chip Security Act removes",
    "nonfab.smuggled.world_share": "China's 2026 smuggled share of world AI-chip volume",
    "nonfab.smuggled.world_drift_near": "Quarterly drift of that smuggled share to end-2027",
    "nonfab.smuggled.e_short": "Response of smuggling to China's shortfall (elasticity)",
    "west_core.ship_growth_yr": "Yearly growth of US AI-chip shipments from 2028",
    "conv.output_mh100e_q": "China's own AI-chip output per quarter at 2027Q1",
    "etch.esc.alpha": "Share of lost etch chucks (ESCs) replaced at home",
    "etch.esc.delta_q": "Quarters to replace etch chucks (ESCs)",
    "etch.esc.r_keep": "Etch chuck (ESC) repair capability kept after the cut",
    "service.etch.cover": "Chinese servicing cover of etch tools at the cut",
    "service.etch.cover_growth_q": "Growth of Chinese etch-tool servicing per quarter",
    "svc.etch.rf.recal": "Etch RF and endpoint drift China can correct",
    "svc.scanner.diagnostics.recal": "Scanner diagnostics drift China can correct",
}
STATE_NAME = {
    "headline": "Headline (fab runs its own calibrations)",
    "fade_all": "Fab runs all calibrations",
    "fade_none": "Fab runs none",
    "parts_dry": "No spare parts leak in (no leakage on scanner parts)",
}


SHORT = {
    "scenario.cut_effectiveness.part": "parts-cut leakage",
    "etch.headroom": "China's spare etch capacity",
    "ndaa10323.service_denial": "servicing denials",
    "litho.beta": "scanner downtime's toll",
    "scenario.cut_start_q": "the cut date",
    "conv.chip_growth_q": "chip compute growth",
    "litho.resist.delta_q": "resist replacement time",
    "service.scanner.cover_max": "Chinese scanner servicing",
    "nonfab.smuggled.reach.ndaa_fy27_pkg": "the package's smuggling cut",
    "nonfab.smuggled.world_share": "China's smuggled share",
    "west_core.ship_growth_yr": "US shipment growth",
}


def fmt(v, sig=2):
    """A number to `sig` significant figures, as text."""
    if not np.isfinite(v):
        return "n/a"
    if v == 0:
        return "0"
    d = max(sig - 1 - int(np.floor(np.log10(abs(v)))), 0)
    return f"{round(v, d):.{d}f}"


def dated(build):
    """The dating sentence of the figure source line (artstyle.dated, i.e. packenv, without its closing full stop)."""
    return S.dated(build).removesuffix(".")


def qx(label):
    """'2027Q3' -> 2027.75 (the end of the quarter; a tick at Y + 1 is end-Y)."""
    return int(label[:4]) + int(label[-1]) / 4.0


# ----------------------------------------------------------------------------------------------------------------------- A16 ---
def m1(v):
    """Months for print: at most one decimal, 0 as 0, below 0.1 as <0.1 (artstyle.fmt_months)."""
    return S.fmt_months(v)


def A16(d16: Path, out: Path, build: str):
    """Render A16 (tornado and value of information)."""
    T = pd.read_csv(d16 / "A16_tornado.csv")
    V = pd.read_csv(d16 / "A16_voi.csv")
    meta = json.loads((d16 / "A16_meta.json").read_text())
    n = meta["n"]
    y = meta["y_p05_p25_p50_p75_p95"]
    T = T[T.tornado_rank > 0].sort_values("tornado_rank").head(10)
    V = V[V.voi_rank > 0].sort_values("voi_rank").head(10)
    src = f"ChinaTalk compute model. {dated(build)}."  # noqa: F841 (kept for the caption numbers)
    # A16a: tornado
    rows = []
    t1, t2 = (SHORT.get(p_, p_) for p_ in T.param.head(2))
    assert list(T.param.head(2)) == ["scenario.cut_effectiveness.part", "etch.headroom"], list(T.param.head(2))
    title = "Parts leakage and spare etch capacity swing the 2030 delay most"
    sub = (
        "Change in China's end-2030 delay under the FY27 NDAA package when one input moves from its low to its high,\n"
        "per run, same runs, all else as drawn. Bar: median; whisker: 5-95% of runs."
    )
    fig, (a,) = S.frame(title, sub, S.FOOT, left=0.40, right=0.93)
    yy = np.arange(len(T))[::-1]
    for k, r in enumerate(T.itertuples()):
        a.barh(yy[k], r.swing_p50, color=C.RED if r.swing_p50 >= 0 else C.GRAPHITE, height=0.6, zorder=3)
        S.whisker(a, yy[k], r.swing_p05, r.swing_p95, C.INK, lw=1.2, cap=0.12)
        lab = f"{'+' if r.swing_p50 >= 0.1 else ''}{m1(r.swing_p50)} ({m1(r.swing_p05)} to {m1(r.swing_p95)})"
        if m1(r.swing_p05) == m1(r.swing_p50) == m1(r.swing_p95):  # the whole 5-95% range under 0.1 month: one token
            lab = m1(r.swing_p50)
        a.text(max(r.swing_p95, 0) + 0.4, yy[k], lab, va="center", ha="left", fontsize=10, color=C.INK)
        a.text(
            -0.015,
            yy[k],
            (f"{LABEL.get(r.param, r.param)}" if r.param == "scenario.cut_start_q" else f"{LABEL.get(r.param, r.param)} [{fmt(r.low)}-{fmt(r.high)}]"),
            transform=a.get_yaxis_transform(),
            ha="right",
            va="center",
            fontsize=10,
            color=C.INK,
        )
        for tag, v_, q5, q95 in (("low", r.p50_at_low, r.p05_at_low, r.p95_at_low), ("high", r.p50_at_high, r.p05_at_high, r.p95_at_high)):
            rows.append(
                dict(
                    figure="A16a",
                    panel="tornado",
                    series=(
                        f"{r.param} pinned low (each run's earliest allowed start; median {fmt(r.low)} = 2027Q3)"
                        if r.param == "scenario.cut_start_q" and tag == "low"
                        else f"{r.param} pinned {tag} ({fmt(r.low if tag == 'low' else r.high)})"
                    ),
                    x=r.tornado_rank,
                    x_label=f"rank {r.tornado_rank}",
                    unit="months (China delay at end-2030)",
                    p05=q5,
                    p50=v_,
                    p95=q95,
                    n_draws=n,
                    plotted=False,
                    status="final",
                    source=f"A16_tornado.csv (run artfig2-a16, scripts {meta['git_head']}, model {build}, n {n})",
                )
            )
        rows.append(
            dict(
                figure="A16a",
                panel="tornado",
                series=f"{r.param} per-run swing high - low",
                x=r.tornado_rank,
                x_label="bar",
                unit="months",
                p05=r.swing_p05,
                p25=r.swing_p25,
                p50=r.swing_p50,
                p75=r.swing_p75,
                p95=r.swing_p95,
                n_draws=n,
                plotted=True,
                status="final",
                source=f"A16_tornado.csv (run artfig2-a16, scripts {meta['git_head']}, model {build}, n {n})",
            )
        )
    a.axvline(0, color=C.INK, lw=1.0, zorder=5)
    rows.append(
        dict(
            figure="A16a",
            panel="tornado",
            series="unpinned (all as drawn)",
            x=0,
            x_label="reference",
            unit="months",
            p05=y[0],
            p25=y[1],
            p50=y[2],
            p75=y[3],
            p95=y[4],
            n_draws=n,
            plotted=False,
            status="final",
            source=f"A16_meta.json (run artfig2-a16, scripts {meta['git_head']}, model {build}, n {n})",
        )
    )
    a.set_yticks([])
    a.set_ylim(-0.6, len(T) - 0.4)
    a.set_xlim(min(0, T.swing_p05.min()) - 0.5, max(T.swing_p95.max(), 0) + 6.5)
    a.grid(axis="x")
    a.grid(axis="y", visible=False)
    a.set_xlabel("months, input at its high minus at its low (same runs)", color=C.GRAPHITE)
    S.finish(fig, [a], out, "A16a")
    S.write(rows, out / "A16a_data.csv")
    # A16b: value of information
    rows = []
    v1, v2 = (SHORT.get(p_, p_) for p_ in V.param.head(2))
    assert V.param.iloc[0] == "etch.headroom", V.param.iloc[0]
    title = "Better data on spare etch capacity would sharpen the estimate most"
    sub = (
        "Share of the value of perfect information each input removes, for the claims 'the package delays China's\n"
        "AI compute at end-2030 by over 1/3/6/12 months'. A share of decision value, not a probability."
    )
    fig, (b,) = S.frame(title, sub, S.FOOT, left=0.36, right=0.93)
    yv = np.arange(len(V))[::-1]
    b.barh(yv, 100 * V.ranked, color=C.RED, height=0.6)
    for k, r in enumerate(V.itertuples()):
        b.text(-0.015, yv[k], LABEL.get(r.param, r.param), transform=b.get_yaxis_transform(), ha="right", va="center", fontsize=10)
        b.text(100 * r.ranked + 0.25, yv[k], S.fmt_pct(r.ranked), va="center", fontsize=10)
        rows.append(
            dict(
                figure="A16b",
                panel="voi",
                series=r.param,
                x=r.voi_rank,
                x_label=f"rank {r.voi_rank}",
                unit="share of EVPI of the compound claim decision, percent",
                p50=100 * r.ranked,
                n_draws=n,
                plotted=True,
                status="final",
                source=f"A16_voi.csv (95% permutation floor {fmt(100 * r.noise_floor_95)}%)",
            )
        )
    b.set_yticks([])
    b.set_xlim(0, 100 * V.ranked.max() * 1.18)
    b.set_xticks(np.arange(0, 100 * V.ranked.max() * 1.18, 2.0))
    b.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    b.grid(axis="x")
    b.grid(axis="y", visible=False)
    b.set_xlabel("share of the value of perfect information, %", color=C.GRAPHITE)
    S.finish(fig, [b], out, "A16b")
    S.write(rows, out / "A16b_data.csv")
    return T, V, meta


# ------------------------------------------------------------------------------------------------------------------------ A5 ---
def _series(D, state, series, group):
    x = D[(D.state == state) & (D.series == series) & (D.group == group)].sort_values("step")
    return x


def _band(a, x, q, color, alpha=0.16, lw=2.6, ls="-", median=True):
    a.fill_between(x, q.p05, q.p95, color=color, alpha=alpha, linewidth=0)
    if median:  # named states: band only (range rule)
        a.plot(x, q.p50, color=color, lw=lw, ls=ls, solid_capstyle="round")
    else:
        a.plot(x, q.p05, color=color, lw=0.8, ls=(0, (2, 2)))
        a.plot(x, q.p95, color=color, lw=0.8, ls=(0, (2, 2)))


def _rows(rows, fig, panel, name, x, unit, n, src, plotted=True):
    for r in x.itertuples():
        rows.append(
            dict(
                figure=fig,
                panel=panel,
                series=name,
                x=r.quarter,
                x_label=f"during {r.quarter}" if r.quarter[0] == "2" else r.quarter,
                unit=unit,
                p05=r.p05,
                p25=r.p25,
                p50=r.p50,
                p75=r.p75,
                p95=r.p95,
                n_draws=n,
                plotted=plotted,
                status="final",
                source=src,
            )
        )


def year_axis(a):
    """The shared 2027-2030 year axis."""
    a.set_xlim(2027.0, 2031.05)
    a.set_xticks([2027, 2028, 2029, 2030, 2031])
    a.set_xticklabels(["", "2027", "2028", "2029", "2030"])


def pct_axis(a, lo, hi, step=0.1):
    """A percentage y axis from lo to hi."""
    a.set_ylim(lo, hi)
    a.set_yticks(np.arange(lo, hi + 1e-9, step))
    a.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    a.tick_params(axis="x", pad=8)
    a.tick_params(axis="y", pad=6)


def A5(d56: Path, out: Path, build: str):
    """Render A5 (servicing fade)."""
    D = pd.read_csv(d56 / "A5_A6_series.csv")
    K = pd.read_csv(d56 / "A5_A6_keys.csv")
    meta = json.loads((d56 / "A5_A6_meta.json").read_text())
    n = meta["n"]
    rows = []
    kl = K[(K.state == "headline") & (K.group == "litho") & (K.key == "service_loss_end2030")].iloc[0]
    ke = K[(K.state == "headline") & (K.group == "etch") & (K.key == "service_loss_end2030")].iloc[0]  # noqa: F841 (kept for the caption numbers)
    title = f"Unserviced, China's AI-fab scanners lose about {S.fmt_pct(kl.p50)} of output by 2030"
    sub = (
        f"Output of China's unserviced Western AI-fab tools as % of serviced output, {PKG}; right: share of\n"
        "scanners Chinese servicers can recalibrate. Line: median; band and whiskers: 5-95% of model runs."
    )
    fig, (a, e, b) = S.frame(title, sub, S.FOOT, n_rows=1, n_cols=3, sharey=False, wspace=0.30, right=0.965)
    x = _series(D, "headline", "service_multiplier_ai", "litho")
    xs = np.array([qx(q) for q in x.quarter])
    _band(a, xs, x, C.RED)
    _rows(
        rows,
        "A5",
        "scanners",
        f"Scanners (lithography), {STATE_NAME['headline']}",
        x,
        "share of serviced output (1 = serviced)",
        n,
        f"A5_A6_series.csv service_multiplier_ai litho (scripts {meta['git_head']})",
    )
    a.plot([], [], color=C.RED, lw=2.6, label="Central case: China's fabs do\ntheir own routine calibrations")
    for st, dx in (("fade_all", 0.25), ("fade_none", 0.52)):  # named states: 5-95 range at end-2030 only
        y_ = _series(D, st, "service_multiplier_ai", "litho")
        e_ = y_.iloc[-1]
        S.whisker(a, xs[-1] + dx, e_.p05, e_.p95, C.INK, horizontal=False, cap=0.05)
        if st == "fade_all":
            a.text(xs[-1] + dx, e_.p95 + 0.012, "fabs do every\ncalibration", ha="center", va="bottom", fontsize=8.5, color=C.INK)
        else:
            a.text(xs[-1] + dx, e_.p05 - 0.012, "fabs do\nnone", ha="center", va="top", fontsize=8.5, color=C.INK)
        _rows(
            rows,
            "A5",
            "scanners",
            f"Scanners (lithography), {STATE_NAME[st]}",
            y_,
            "share of serviced output",
            n,
            f"A5_A6_series.csv service_multiplier_ai litho, state {st}",
            plotted="range only (end-2030)",
        )
    a.legend(loc="lower left", frameon=False, fontsize=9, handlelength=2.2)
    S.ptitle(a, "Scanners: output kept")
    x = _series(D, "headline", "service_multiplier_ai", "etch")
    _band(e, xs, x, C.BLUE)
    _rows(rows, "A5", "etch", f"Etch, {STATE_NAME['headline']}", x, "share of serviced output (1 = serviced)", n, "A5_A6_series.csv service_multiplier_ai etch")
    S.ptitle(e, "Etch: output kept")
    for ax_ in (a, e):
        pct_axis(ax_, 0.4, 1.0)
        year_axis(ax_)
        ax_.set_ylabel("% of serviced output", color=C.GRAPHITE)
        ax_.set_xlabel("end of year", color=C.GRAPHITE)
    x = _series(D, "headline", "scanner_cn_recal_cover", "litho").dropna(subset=["p50"])
    xb = np.array([qx(q) for q in x.quarter])
    _band(b, xb, x, C.GREEN)
    pct_axis(b, 0.0, 1.0, 0.2)
    year_axis(b)
    b.set_ylabel("% of scanners", color=C.GRAPHITE)
    b.set_xlabel("end of year", color=C.GRAPHITE)
    a.set_xlim(2027.0, 2031.8)  # room for the two named-state whiskers at end-2030
    S.ptitle(b, "Chinese scanner cover")
    b.text(0.03, 0.97, "runs whose cut has started", transform=b.transAxes, fontsize=9.5, color=C.GRAPHITE, va="top")
    _rows(
        rows,
        "A5",
        "Chinese cover",
        "Scanner recalibration cover (service.scanner.*)",
        x,
        "share of the scanner fleet",
        n,
        "A5_A6_series.csv scanner_cn_recal_cover (runs whose cut has started)",
    )
    S.finish(fig, [a, e, b], out, "A5")
    S.write(rows, out / "A5_data.csv")
    return K, meta


def A6(d56: Path, out: Path, build: str):
    """Render A6 (spares)."""
    D = pd.read_csv(d56 / "A5_A6_series.csv")
    K = pd.read_csv(d56 / "A5_A6_keys.csv")
    meta = json.loads((d56 / "A5_A6_meta.json").read_text())
    n = meta["n"]
    rows = []
    tr = K[(K.state == "headline") & (K.group == "litho") & (K.key == "tools_up_share_trough_to_2030")].iloc[0]
    td = K[(K.state == "parts_dry") & (K.group == "litho") & (K.key == "tools_up_share_trough_to_2030")].iloc[0]  # noqa: F841 (kept for the caption numbers)
    # stated as RUNNABLE shares, both states, from the per-run trough rows
    title = f"At the low point, about {int(round(10 * tr.p50))} in 10 of China's Western scanners still run"
    sub = (
        f"% of China's installed Western tools with every part slot filled (runnable), {PKG}; no new controls:\n"
        "100%. Band: 5-95% of model runs; line: median (central case only). Centre: no spare parts leak in (range only)."
    )
    fig, axes = S.frame(title, sub, S.FOOT, n_rows=1, n_cols=3, sharey=True, wspace=0.16, right=0.965)
    for a, (st, g, col, nm) in zip(
        axes,
        (
            ("headline", "litho", C.RED, "Scanners, central case"),
            ("parts_dry", "litho", C.ORANGE, "Scanners, no spare parts leak in"),
            ("headline", "etch", C.BLUE, "Etch, central case"),
        ),
    ):
        x = _series(D, st, "western_tools_up_share", g)
        xs = np.array([qx(q) for q in x.quarter])
        _band(a, xs, x, col, median=st != "parts_dry")
        S.ptitle(a, nm, col)
        pct_axis(a, 0.0, 1.0, 0.2)
        year_axis(a)
        _rows(
            rows,
            "A6",
            nm,
            f"{nm} ({STATE_NAME[st]})",
            x,
            "share of Western tools installed that are runnable",
            n,
            f"A5_A6_series.csv western_tools_up_share {g}, state {st} (scripts {meta['git_head']})",
            plotted="range only" if st == "parts_dry" else "median + 5-95",
        )
    for a in axes[1:]:
        a.tick_params(labelleft=False)
    axes[0].set_ylabel("% of Western tools runnable", color=C.GRAPHITE)
    for a in axes:
        a.set_xlabel("end of year", color=C.GRAPHITE)
    S.finish(fig, axes, out, "A6")
    S.write(rows, out / "A6_data.csv")


def main(argv):
    """Render A16, A5 and A6."""
    d16, d56, out, build = Path(argv[1]), Path(argv[2]), Path(argv[3]), argv[4]
    out.mkdir(parents=True, exist_ok=True)
    A16(d16, out, build)
    A5(d56, out, build)
    A6(d56, out, build)


if __name__ == "__main__":
    main(sys.argv)
