"""GRID figures for the article pack on build 1857fdc1, run grid-20261209-1857fdc1 (no model runs; reads GRID.csv at
integration d4c87443 and the per-draw export, see artgrid.py).

Figures: A2 (per-provision bars), A8 (static-China delay path), A13 (China's delay vs the West's own delay, net gap per run),
A14 (fold / stand-down; lapse dropped), A15 (US-China multiple and years behind), A18 (scorecard; reallocation rows when the
realloc export exists), A25 (fold rows; no H200 state), plus NDAA_PROVISIONS.csv and the needed_from_grid keys it can fill.
Basis on every figure: China alone, frontier-usable installed stock (stock_def fu), months behind China's own no-new-controls path.
Note: on this build retal_tc leaves China's delay unchanged (GRID: ndaa_fy27_final and +retal_tc cells are identical), so the
"+retal_tc" exports are static China with no reallocation (also equal to +retal_tc+realloc_none; checked in code).

usage: python validation/restructure/artfig/src/grid_figs.py OUT_DIR [figure ...]"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

LANE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(LANE / "src"), str(LANE.parents[2])]
import artgrid as G  # noqa: E402
from artstyle import C, SRC_MODEL, finish, fmt_months, frame, ptitle, write  # noqa: E402
from pipeline.paths import data_dir  # noqa: E402
import stockdef  # noqa: E402  (the one headline stock definition; follows the export's manifest, so the 9 Dec fu export keeps its wording)

STOCK = stockdef.HEADLINE_SHORT  # "frontier-usable" (9 Dec export) | "all installed AI chips"

PKG = "ndaa_fy27_final+retal_tc"
# D-RS-NORETAL-01: the NDAA article carries no retaliation. The export holds the package only paired with retal_tc; China's arrays are
# identical with or without it (GRID: every China cell of ndaa_fy27_final equals +retal_tc), and the package alone does not act on the
# West, so the package-alone US path is the no-new-controls US path (the export's baseline arrays).
PKG_ALONE = "ndaa_fy27_final (package alone, no retaliation; US on its no-new-controls path)"
M23 = "match_ndaa10323+retal_tc"
FOLD = "match_ndaa10323_fold+retal_tcf"
STAND = "match_ndaa10323_standdown+retal_tc"
LAPSE = "match_ndaa10323_lapse+retal_tc"
BASIS = (
    f"China alone; {STOCK + ' installed AI compute' if stockdef.HEADLINE_DEF == 'fu' else stockdef.HEADLINE_LABEL}; "
    "months behind its own no-new-controls path"
)
BAND = "5th-95th percentile of 10,000 model runs"
SRC = f"{SRC_MODEL}, run {G.RUN} (build {G.BUILD})"
FOOT = f"{SRC_MODEL}; run and code in caption"  # no run ids in the figure footer
LIGHT = "#9AA9DE"
Q = (5, 25, 50, 75, 95)
NUMS: list = []


def num(key, quantity, state, date, unit, a, srccol, range_only=False):
    """Append one ARTICLE_NUMBERS row computed from a per-draw array."""
    a = np.asarray(a, float)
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
    return p


def numcell(key, quantity, state, date, unit, r, srccol):
    """Append one ARTICLE_NUMBERS row read from a GRID cell."""
    NUMS.append(
        dict(
            key=key,
            quantity=quantity,
            scenario_state=state,
            date=date,
            unit=unit,
            p05=r.p05,
            p50=r.p50,
            p95=r.p95,
            n_draws=10000,
            run_id=G.RUN,
            source_column=srccol,
        )
    )


def row(fig, panel, series, x, a, unit="months", plotted="median + 5-95", status="ok", src=SRC):
    """One _data.csv row (percentiles of a per-draw array)."""
    p = np.percentile(a, Q)
    return dict(
        figure=fig,
        panel=panel,
        series=series,
        x=x,
        x_label=x,
        unit=unit,
        p05=p[0],
        p25=p[1],
        p50=p[2],
        p75=p[3],
        p95=p[4],
        n_draws=len(a),
        plotted=plotted,
        status=status,
        source=src,
    )


def check_static():
    """Check that retal_tc and realloc_none leave China's delay unchanged on this build; returns GRID.csv."""
    g = G.grid()
    for e in ("ndaa_fy27_final", "match_ndaa10323"):
        a, b = G.cell(g, e, horizon="q16"), G.cell(g, e + "+retal_tc", horizon="q16")
        assert abs(a.p50 - b.p50) < 1e-12 and abs(a.p95 - b.p95) < 1e-12, e
    r = G.cell(g, "ndaa_fy27_final+retal_tc+realloc_none", horizon="q16")
    assert abs(r.p50 - G.cell(g, PKG, horizon="q16").p50) < 1e-12
    return g


# ------------------------------------------------------------------ A2 + NDAA_PROVISIONS
PROVS = [
    (
        "Sec. 10323 (MATCH: allied tool, parts and servicing controls)",
        "match_ndaa10323",
        "Sec. 10323",
        "tools, spare parts, servicing (allies under US jurisdiction)",
    ),
    ("Sec. 10321 (AI OVERWATCH: chip export review)", "overwatch_ndaa10321", "Sec. 10321", "advanced-chip exports (congressional review, 1758A)"),
    ("Sec. 10321, 1758A(e) (remote access)", "remote_ndaa10321e", "Sec. 10321", "remote / cloud access to controlled chips"),
    ("Secs. 10301-10306 (Chip Security Act)", "csa_ndaa10301", "Secs. 10301-10306", "location verification of exported chips (smuggling)"),
    ("Sec. 10322 (ECRA enforcement)", "enf_ndaa10322", "Sec. 10322", "enforcement resources (not modelled)"),
    ("Secs. 10311-10316 (BLADE)", "blade_ndaa10311", "Secs. 10311-10316", "model-distillation attackers list (not modelled)"),
    ("FY27 NDAA package (all of the above)", "ndaa_fy27_final", "package", "all modelled channels together"),
]


A2CAL = Path(os.environ["MATCH_A2CAL"]) if os.environ.get("MATCH_A2CAL") else LANE.parents[2] / "validation/restructure/artfig2/data/final/a2a4a7/A2_keys.csv"  # artfig2's outputs (D-RS-ARTFIG2-04), read-only
A2KEY = {
    "match_ndaa10323": "delay_match10323",
    "overwatch_ndaa10321": "delay_overwatch10321",
    "remote_ndaa10321e": "delay_remote10321e",
    "csa_ndaa10301": "delay_csa10301",
    "ndaa_fy27_final": "delay_ndaa",
}


def a2_calendar():
    """Calendar end-2028 / end-2030 delays per provision alone: artfig2's per-run standalone runs (A2_keys.csv). The package and
    Sec. 10323 rows are checked against this script's own export percentiles (same 10,000 draws)."""
    k = pd.read_csv(A2CAL).set_index("key")
    for e, yr in ((PKG, "2028"), (PKG, "2030"), (M23, "2028"), (M23, "2030")):
        mine = np.percentile(G.china_delay(e)[yr], (5, 50, 95))
        theirs = k.loc[f"{A2KEY[e.split('+')[0]]}_{yr}", ["p05", "p50", "p95"]].to_numpy(float)
        assert np.allclose(mine, theirs, atol=1e-9), (e, yr, mine, theirs)
    return k


def a2(out, g):
    """Render A2 (per-provision bars) and write NDAA_PROVISIONS.csv."""
    rows = []
    k = a2_calendar()
    fig, axes = frame(
        "Sec. 10323 does most of the work in the FY27 NDAA package",
        "Delay, months, each provision alone and the package. China alone; " + STOCK + ".\n"
        "At end-2028 and end-2030 (cut starts in a drawn quarter, 2027Q3-2028Q2). Static China (no reallocation).\n"
        f"Bars: median; whiskers: {BAND}.",
        f"{SRC}; runs artfig2-a2a4a7",
        n_cols=2,
        sharey=True,
        left=0.37,
        right=0.97,
        wspace=0.08,
    )
    y = np.arange(len(PROVS))[::-1]
    for a, (yr, lab) in zip(axes, (("2028", "End-2028"), ("2030", "End-2030"))):
        for yi, (name, e, sec, ch) in zip(y, PROVS):
            if e not in A2KEY:
                a.text(0.2, yi, "not modelled", va="center", fontsize=10, color=C.MUTED, style="italic")
                rows.append(
                    dict(
                        figure="A2",
                        panel=lab,
                        series=e,
                        x=f"end-{yr}",
                        x_label=name,
                        unit="months",
                        plotted=False,
                        status="not_built (out of scope)",
                        source="library status out_of_scope",
                    )
                )
                continue
            r = k.loc[f"{A2KEY[e]}_{yr}"]
            col = C.BLUE if e in ("ndaa_fy27_final", "match_ndaa10323") else LIGHT
            a.barh(yi, r.p50, height=0.55, color=col, zorder=3)
            a.plot([r.p05, r.p95], [yi, yi], color=C.INK, lw=1.2, zorder=4)
            a.text(max(r.p95, r.p50) + 0.4, yi, fmt_months(r.p50), va="center", fontsize=10, color=C.GRAPHITE)
            rows.append(
                dict(
                    figure="A2",
                    panel=lab,
                    series=e,
                    x=f"end-{yr}",
                    x_label=name,
                    unit="months",
                    p05=r.p05,
                    p25=r.p25,
                    p50=r.p50,
                    p75=r.p75,
                    p95=r.p95,
                    n_draws=int(r.n),
                    plotted="median + 5-95",
                    status="ok",
                    source=f"{A2CAL.name} {A2KEY[e]}_{yr} ({r.run_id})",
                )
            )
        ptitle(a, lab)
        a.set_xlim(0, 25)
        a.grid(axis="y", visible=False)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels([p[0] for p in PROVS], fontsize=10.5)
    axes[1].tick_params(labelleft=False)
    finish(fig, axes, fig_dir(out, "A2"), "A2", check=False)
    write(rows, fig_dir(out, "A2") / "A2_data.csv")
    # NDAA_PROVISIONS.csv
    sec = pd.read_csv(data_dir() / "ndaa_fy27_capture/SECTIONS.csv")
    params = pd.read_csv(G.INTEG / "library/params/a1_policies.csv")
    a3 = pd.read_csv(LANE / "data/A3_data.csv")
    import yaml

    prov = []
    for name, e, s_, ch in PROVS:
        y_ = yaml.safe_load((next((G.INTEG / "library").glob(f"*/{e}.yaml"))).read_text())
        fam = {"match_ndaa10323": "ndaa10323.", "overwatch_ndaa10321": "ndaa10321.", "remote_ndaa10321e": "ndaa10321e.", "csa_ndaa10301": "ndaa10301."}.get(e)
        pr = params[params.param.str.startswith(fam)] if fam else params.iloc[:0]
        readings = "; ".join(
            f"{r.param}={r.value_central:g}" + (f" ({r.value_low:g}-{r.value_high:g})" if pd.notna(r.value_low) else "") for r in pr.itertuples()
        )
        if s_ == "package":
            pages = ""
        else:
            secs = [x.strip() for x in s_.replace("Secs.", "").replace("Sec.", "").split("-")]
            m = (
                sec[sec.section.str.contains("|".join(secs[:1]), regex=True)]
                if s_ != "Secs. 10301-10306"
                else sec[sec.section.str.contains("1030[1-6]", regex=True)]
            )
            pages = (
                (
                    (f"p. {int(m.page.min())}" if m.page.min() == m.page.max() else f"pp. {int(m.page.min())}-{int(m.page.max())}")
                    + " (rows in ndaa_fy27_capture/SECTIONS.csv)"
                )
                if len(m)
                else "not in SECTIONS.csv capture"
            )
        grp = {"Sec. 10323": "Sec. 10323", "Sec. 10321": "Sec. 10321", "Secs. 10301-10306": "Secs. 10305-06"}.get(s_)
        ev = a3[a3.group.astype(str).str.startswith(grp) & a3.date_if_enacted_22dec2026.notna()] if grp else a3.iloc[:0]
        if e == "remote_ndaa10321e":
            ev = ev[ev.event.str.contains("Remote")]
        elif e == "overwatch_ndaa10321":
            ev = ev[~ev.event.str.contains("Remote")]
        dates = "; ".join(f"{' '.join(str(r.event).split())}: {r.date_if_enacted_22dec2026}" for r in ev.itertuples())
        d = {}
        for h in ("q8", "q16"):
            r = G.cell(g, e, horizon=h)
            d[h] = r if (r is not None and r.status != "not_built") else None
        cal = G.china_delay({"match_ndaa10323": M23, "ndaa_fy27_final": PKG}[e]) if e in ("match_ndaa10323", "ndaa_fy27_final") else None
        prov.append(
            dict(
                section=s_,
                provision=name,
                library_entry=e,
                library_status=y_.get("status"),
                library_label=y_.get("label"),
                channel=ch,
                readings_central_low_high=readings or "no drawn policy parameter (statutory switch)",
                dates_if_enacted_22dec2026=dates,
                delay_end2028_p05_p50_p95="/".join(fmt_months(v) for v in np.percentile(cal["2028"], (5, 50, 95))) if cal else "",
                delay_end2030_p05_p50_p95="/".join(fmt_months(v) for v in np.percentile(cal["2030"], (5, 50, 95))) if cal else "",
                delay_q8_p05_p50_p95="/".join(fmt_months(v) for v in (d["q8"].p05, d["q8"].p50, d["q8"].p95)) if d["q8"] is not None else "not built",
                delay_q16_p05_p50_p95="/".join(fmt_months(v) for v in (d["q16"].p05, d["q16"].p50, d["q16"].p95)) if d["q16"] is not None else "not built",
                delay_basis=BASIS + "; q<k> = k quarters after each run's cut; end-<year> = calendar (export, only where the entry alone was exported)",
                page_cite=pages,
                build=G.BUILD,
                run_id=G.RUN,
            )
        )
    pd.DataFrame(prov).to_csv(out / "NDAA_PROVISIONS.csv", index=False)
    for name, e, s_, ch in PROVS:
        key = {
            "match_ndaa10323": "delay_match10323",
            "overwatch_ndaa10321": "delay_overwatch10321",
            "remote_ndaa10321e": "delay_remote10321e",
            "csa_ndaa10301": "delay_csa10301",
            "ndaa_fy27_final": "delay_ndaa",
        }.get(e)
        for h, tag in (("q8", "q8"), ("q16", "q16")):
            r = G.cell(g, e, horizon=h)
            if key and r is not None and r.status != "not_built":
                numcell(
                    f"{key}_{tag}",
                    f"China's delay, {name} alone, {h[1:]} quarters after the cut ({BASIS})",
                    e,
                    h,
                    "months",
                    r,
                    f"GRID.csv {e} china months delay_installed {h}",
                )
    kc = a2_calendar()
    for name, e, s_, ch in PROVS:
        if e in ("overwatch_ndaa10321", "remote_ndaa10321e", "csa_ndaa10301"):
            for yr in ("2028", "2030"):
                r = kc.loc[f"{A2KEY[e]}_{yr}"]
                NUMS.append(
                    dict(
                        key=f"{A2KEY[e]}_{yr}",
                        quantity=f"China's delay at end-{yr}, {name} alone, static China ({BASIS})",
                        scenario_state=e,
                        date=f"end-{yr}",
                        unit="months",
                        p05=r.p05,
                        p25=r.p25,
                        p50=r.p50,
                        p75=r.p75,
                        p95=r.p95,
                        n_draws=int(r.n),
                        run_id=r.run_id,
                        source_column=f"ARTFIG2 A2_keys.csv {A2KEY[e]}_{yr}",
                    )
                )
    for e, key in (("match_ndaa10323_svcpod", "delay_ndaa_svcpod_q16"),):
        r = G.cell(g, e, horizon="q16")
        numcell(
            key, "China's delay, Sec. 10323 with servicing under presumption of denial, 16 quarters after the cut", e, "q16", "months", r, f"GRID.csv {e} q16"
        )


# ------------------------------------------------------------------ A8
def a8(out):
    """Render A8: the static-China delay path under the package and Sec. 10323."""
    P, M = G.china_delay_path(PKG), G.china_delay_path(M23)
    labels = ["end-2026Q4"] + [f"end-{q}" for q in G.manifest()["quarter_labels"]]
    x = np.arange(17)
    words = {3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve"}
    med30 = float(np.median(P[:, 16]))  # end-2030Q4 (step 16); the title reads the median, never a hand-written number
    fig, axes = frame(
        f"The package delays China's AI compute by about {words.get(round(med30), f'{med30:.0f}')} months by 2030",
        "China's delay behind its no-new-controls path; static China (no reallocation).\n"
        "Line: median; band and dotted lines: 5th-95th percentile of 10,000 runs.",
        FOOT,
        right=0.80,
    )
    a = axes[0]
    rows = []
    for arr, lab, col, al in ((P, "FY27 NDAA package", C.BLUE, 0.18), (M, "Sec. 10323 alone", C.GRAPHITE, 0.0)):
        p = np.percentile(arr, Q, axis=0)
        if al:
            a.fill_between(x, p[0], p[4], color=col, alpha=al, lw=0)
        else:
            a.plot(x, p[0], color=col, lw=0.8, ls=":")
            a.plot(x, p[4], color=col, lw=0.8, ls=":")
        a.plot(x, p[2], color=col, lw=2.2)
        a.text(16.3, p[2][-1], lab, color=col, va="center", fontsize=11, fontweight="bold")
        for j in range(17):
            rows.append(row("A8", "delay path", lab, labels[j], arr[:, j]))
    a.set_xticks([0, 4, 8, 12, 16])
    a.set_xticklabels(["end-\n2026", "end-\n2027", "end-\n2028", "end-\n2029", "end-\n2030"])
    a.set_xlim(0, 16)
    a.set_ylabel("China's delay, months")
    a.set_xlabel("Quarter end")
    a.text(16, np.percentile(M, 95, axis=0)[-1], "Sec. 10323 alone, 5-95%\n(dotted)", fontsize=9, color=C.GRAPHITE, ha="right", va="bottom")
    finish(fig, axes, out / "figures", "A8")
    write(rows, out / "figures" / "A8_data.csv")
    for k, arr in (("ndaa", G.china_delay(PKG)), ("match10323", G.china_delay(M23))):
        for y in ("2028", "2030"):
            num(
                f"delay_{k}_{y}",
                f"China's delay at end-{y}, {'the FY27 NDAA package' if k == 'ndaa' else 'Sec. 10323 alone'}, static China ({BASIS})",
                PKG if k == "ndaa" else M23,
                f"end-{y}",
                "months",
                arr[y],
                f"export delay_china_installed step {G.STEP[y]}",
            )


# ------------------------------------------------------------------ A13
def a13(out):
    """Curves over time. China's delay under the FY27 NDAA package (static China; median + 5-95 band) and the
    West's own delay under the full truce collapse paired with it (retal_tc, the package's standard pairing; range only: a named
    retaliation state), by quarter on one calendar axis. China: export delay_china_installed step s = end of label s - 1
    (end-2026Q4 .. end-2030Q4); West: delay_west_installed index j = end of label j (end-2027Q1 .. end-2030Q4). NaN (before a
    draw's cut) read as 0, as china_delay / west_delay do."""
    from artstyle import band, nolabel

    cn = G.china_delay_path(PKG)  # (draws, 17)
    wz = np.nan_to_num(G.load(PKG, ["delay_west_installed"])["delay_west_installed"], nan=0.0)[:, :16]  # (draws, 16)
    chk_c, chk_w = G.china_delay(PKG), G.west_delay(PKG)
    for y in ("2028", "2030"):
        assert np.allclose(cn[:, G.STEP[y]], chk_c[y]) and np.allclose(wz[:, G.WSTEP[y]], chk_w[y])
    xc, xw = np.arange(17), np.arange(1, 17)  # x = quarters after end-2026
    fig, axes = frame(
        "A truce collapse costs the West dollars rather than compute",
        "Months behind each side's own no-new-controls path, by quarter; each side alone.\n"
        "Full truce collapse: both packages lapse, paired with the FY27 NDAA package (static China).",
        FOOT,
        right=0.80,
    )
    a = axes[0]
    pc = np.percentile(cn, Q, axis=0)
    pw = np.percentile(wz, Q, axis=0)
    band(a, xc, pc[0], pc[4], C.BLUE, alpha=0.16)
    a.plot(xc, pc[2], color=C.BLUE, lw=2.4)
    band(a, xw, pw[0], pw[4], C.RED, alpha=0.30)
    a.text(16.3, pc[2][-1], "China's delay under\nthe package (median;\nband 5th-95th pct)", color=C.BLUE, fontsize=10.5, va="center", fontweight="bold")
    a.text(
        16.3,
        max(pw[4][-1], 0.6) + 0.4,
        "West's own delay, full\ntruce collapse (band:\n5th-95th pct)",
        color=C.RED,
        fontsize=10.5,
        va="bottom",
        fontweight="bold",
    )
    a.set_xticks([0, 4, 8, 12, 16], ["end-\n2026", "end-\n2027", "end-\n2028", "end-\n2029", "end-\n2030"])
    a.set_xlim(0, 16)
    a.set_ylim(0, None)
    a.set_ylabel("Months of delay", fontsize=11, color=C.GRAPHITE)
    a.grid(axis="x", visible=False)
    nolabel(a, "x")
    labs = ["end-2026Q4"] + [f"end-{q}" for q in G.manifest()["quarter_labels"]]
    rows = []
    for j in range(17):
        rows.append(row("A13", "delay by quarter", "China's delay (FY27 NDAA package, static China)", labs[j], cn[:, j]))
    for j in range(16):
        rows.append(row("A13", "delay by quarter", "West's own delay (full truce collapse: both packages lapse)", labs[j + 1], wz[:, j], plotted="5-95 only"))
    for y in ("2028", "2030"):
        net = chk_c[y] - chk_w[y]
        rows.append(row("A13", f"end-{y}", "Net gap per run (China minus West), not plotted", f"end-{y}", net, plotted="not plotted (caption)"))
        num(
            f"west_delay_tc_{y}",
            f"West's own compute delay at end-{y} under the full truce collapse (retal_tc) paired with the package",
            PKG,
            f"end-{y}",
            "months",
            chk_w[y],
            f"export delay_west_installed index {G.WSTEP[y]}",
            range_only=True,
        )
        num(f"net_gap_{y}", f"China's delay minus the West's, per run, end-{y}", PKG, f"end-{y}", "months", net, "per-run difference", range_only=True)
        NUMS.append(
            dict(
                key=f"net_gap_share_pos_{y}",
                quantity=f"share of runs in which China's end-{y} delay exceeds the West's (a share of model runs, not a probability)",
                scenario_state=PKG,
                date=f"end-{y}",
                unit="share of runs",
                p50=float((net > 0).mean()),
                n_draws=len(net),
                run_id=G.RUN,
                source_column="per-run comparison",
            )
        )
        NUMS.append(
            dict(
                key=f"west_delay_zero_share_{y}",
                quantity=f"share of runs in which the full truce collapse (retal_tc) leaves "
                f"Western compute undelayed at end-{y} (delay exactly 0; a share of model runs, not a probability)",
                scenario_state=PKG,
                date=f"end-{y}",
                unit="share of runs",
                p50=float(np.mean(chk_w[y] == 0)),
                n_draws=len(chk_w[y]),
                run_id=G.RUN,
                source_column=f"export delay_west_installed index {G.WSTEP[y]} == 0",
            )
        )
    finish(fig, axes, out / "figures", "A13")
    write(rows, out / "figures" / "A13_data.csv")


# ------------------------------------------------------------------ A14 / A25 / A18 (non-realloc rows)
# A2, A14, A25 are rendered by the artfig2 scripts and A18 is not in the article. This script still computes their numbers
# (ARTICLE_NUMBERS) but renders them to figures/_legacy/ with the style checks off, so they never overwrite the pack's files.
LEGACY = {"A2", "A14", "A25"}  # A18: not in the article but re-rendered in the shared style on the final run


def fig_dir(out, fig_id):
    """The output folder of a figure (figures/_legacy/ for the figures rendered elsewhere)."""
    return out / "figures" / "_legacy" if fig_id in LEGACY else out / "figures"


def dotrows(out, fig_id, title, subtitle, items, years=("2028", "2030"), xlim=(-1, 22), extra_note=None):
    """A dot-and-range figure, one row per item and one panel per year; returns its data rows."""
    rows = []
    fig, axes = frame(title, subtitle, FOOT, n_cols=len(years), sharey=True, left=0.30, right=0.97, wspace=0.08, title_max=200 if fig_id in LEGACY else None)
    for a, y in zip(axes, years):
        for i, (lab, arr, med) in enumerate(items):
            yy = len(items) - 1 - i
            v = arr[y]
            p = np.percentile(v, Q)
            if med:
                a.plot([p[0], p[4]], [yy, yy], color=C.BLUE, lw=1.4, zorder=3)
                a.plot([p[2]], [yy], "o", color=C.BLUE, ms=8, zorder=4)
                a.text(p[4] + 0.4, yy, f"{fmt_months(p[2])} ({fmt_months(p[0])}-{fmt_months(p[4])})", va="center", fontsize=10)
            else:
                a.plot([p[0], p[4]], [yy, yy], color=C.GRAPHITE, lw=6, solid_capstyle="butt", zorder=3)
                a.text(p[4] + 0.4, yy, f"{fmt_months(p[0])} to {fmt_months(p[4])}", va="center", fontsize=10)
            rows.append(row(fig_id, f"end-{y}", lab, f"end-{y}", v, plotted="median + 5-95" if med else "5-95 only"))
        ptitle(a, f"End-{y}")
        a.set_xlim(*xlim)
        a.set_ylim(-0.6, len(items) - 0.4)
        a.grid(axis="y", visible=False)
        a.axvline(0, color=C.MUTED, lw=0.8)
    axes[0].set_yticks(range(len(items))[::-1])
    axes[0].set_yticklabels([i[0] for i in items], fontsize=10.5)
    for a in axes[1:]:
        a.tick_params(labelleft=False)
    finish(fig, axes, fig_dir(out, fig_id), fig_id, check=fig_id not in LEGACY)
    write(rows, fig_dir(out, fig_id) / f"{fig_id}_data.csv")


def a14(out):
    """Render A14 (Sec. 10323 central vs the executive fold)."""
    a, b = G.china_delay_path(LAPSE), G.china_delay_path(M23)
    assert np.abs(a - b).max() < 1e-9, "lapse differs from central before 2031: keep it"
    items = [
        ("Sec. 10323, central", G.china_delay(M23), True),
        ("Executive fold (with Beijing's\nfold retaliation, retal_tcf)", G.china_delay(FOLD), False),
        ("Allied servicing stand-down", G.china_delay(STAND), False),
    ]
    dotrows(
        out,
        "A14",
        "Folding or standing down allied servicing gives back little of Sec. 10323's delay by 2030",
        "Delay, months, Sec. 10323 and two weakening states. China alone; " + STOCK + ".\n"
        "5-95%, 10,000 runs. Central: median + range; named states: range only. Stand-down: allied servicing only.\n"
        "The 'lapse' state equals the central through 2030 (sunset Dec 2031) and is not shown.",
        items,
    )
    for k, c in (("match10323", M23), ("fold", FOLD), ("standdown", STAND)):
        d = G.china_delay(c)
        for y in ("2028", "2030"):
            if k != "match10323":
                num(
                    f"delay_ndaa_{k}_{y}",
                    f"China's delay at end-{y}, Sec. 10323 under the {k} state ({BASIS})",
                    c,
                    f"end-{y}",
                    "months",
                    d[y],
                    f"export delay_china_installed step {G.STEP[y]}",
                    range_only=True,
                )


def a25(out):
    """Render A25 (the package, Sec. 10323 and the fold)."""
    items = [
        ("FY27 NDAA package, central", G.china_delay(PKG), True),
        ("Sec. 10323 alone, central", G.china_delay(M23), True),
        ("Executive fold of Sec. 10323\n(with retal_tcf)", G.china_delay(FOLD), False),
    ]
    dotrows(
        out,
        "A25",
        "An executive fold trims China's delay only slightly",
        "Delay, months (negative = ahead of the no-new-controls path). China alone; " + STOCK + ".\n"
        f"{BAND}. Central rows: median + range; the fold: range only.\n"
        "No Hong Kong H200 release state is in the library, so that case is not modelled (footnote).",
        items,
    )


def a18(out, realloc=None):
    """A18 scorecard (not used in the article; re-rendered in the shared style on the final run so no stale file sits in the
    pack). Only the static package row is a central case (median + range); every other row is a named state: range only."""
    from artstyle import nolabel, range_bar

    items = [("FY27 NDAA package, static China", G.china_delay(PKG), True), ("Sec. 10323 alone", G.china_delay(M23), False)]
    if realloc:
        for k, nm in (("floor", "AI priority down to a floor"), ("mix", "AI first within each fab"), ("full", "AI first on every tool")):
            items.append((f"Package, fabs: {nm}", realloc[k], False))
    items += [
        ("Sec. 10323 folded, US only", G.china_delay(FOLD), False),
        ("Allied servicing stand-down", G.china_delay(STAND), False),
        ("West's own delay, full truce collapse", G.west_delay(PKG), False),
    ]
    fig, axes = frame(
        "What the package does to China's AI compute, and what can undo it",
        "Only the static package row shows a median; every other row is a named state (range only).\n"
        "Bottom row: the West's own delay, on its own no-new-controls path.",
        FOOT,
        n_cols=2,
        sharey=True,
        left=0.31,
        right=0.97,
        wspace=0.08,
    )
    rows = []
    for a, y in zip(axes, ("2028", "2030")):
        for i, (lab, arr, med) in enumerate(items):
            yy = len(items) - 1 - i
            v = arr[y]
            p = np.percentile(v, Q)
            col = C.BLUE if med else (C.RED if lab.startswith("West") else C.GRAPHITE)
            range_bar(a, yy, p[0], p[4], col, width=0.5, alpha=0.30 if med else 0.25, zorder=2)
            if med:
                a.plot([p[2]], [yy], "o", color=C.BLUE, ms=8, zorder=4)
                a.text(p[4] + 0.4, yy, f"{fmt_months(p[2])} ({fmt_months(p[0])}-{fmt_months(p[4])})", va="center", fontsize=10, color=C.BLUE)
            else:
                a.text(p[4] + 0.4, yy, f"{fmt_months(p[0])} to {fmt_months(p[4])}", va="center", fontsize=10, color=C.GRAPHITE)
            rows.append(row("A18", f"end-{y}", lab, f"end-{y}", v, plotted="median + 5-95" if med else "5-95 only"))
        ptitle(a, f"End-{y}")
        a.set_xlim(-1, 22)
        a.set_ylim(-0.6, len(items) - 0.4)
        a.grid(axis="y", visible=False)
        a.axvline(0, color=C.MUTED, lw=0.8)
        a.set_xlabel("Months of delay")
        nolabel(a, "y")
    axes[0].set_yticks(range(len(items))[::-1])
    axes[0].set_yticklabels([i[0] for i in items], fontsize=10.5)
    for a in axes[1:]:
        a.tick_params(labelleft=False)
    finish(fig, axes, out / "figures", "A18")
    write(rows, out / "figures" / "A18_data.csv")


# ------------------------------------------------------------------ A15
def years_behind_us(cn: np.ndarray, us: np.ndarray, rate: str = "first_year") -> np.ndarray:
    """D-ART-A15-YB-01: years since the US alone held China's level, per quarter end (17 points, end-2026Q4..end-2030Q4).
    In-sample: the observed US path (log-linear between quarters, on its running max). A China level below the US's end-2026
    level: the observed span back to end-2026 plus extrapolation before end-2026 at the US path's first-year rate (end-2026 to
    end-2027 log growth a quarter; the 2027-30 average where that is higher, as model.phase2.lag's lagfix02 lookup has it).
    rate "average": the extrapolation at the 2027-30 average rate instead (the sensitivity in the caption). Not LAGFIX-06's
    rule (i), which extrapolates back from t and so shortens the in-sample years (the review in D-ART-A15-YB-01)."""
    x, x0 = np.log(cn), np.log(us)
    assert np.all(np.diff(x0) >= 0), "years_behind_us: the US path is not non-decreasing"
    n = len(x0)
    g_first, g_avg = (x0[4] - x0[0]) / 4.0, (x0[-1] - x0[0]) / (n - 1)
    g = max(g_first, g_avg, 1e-3) if rate == "first_year" else max(g_avg, 1e-3)
    out = np.zeros(n)
    for t in range(n):
        assert x[t] < x0[t], "years_behind_us: China at or above the US"
        hit = np.flatnonzero(x0[:t] <= x[t])
        tp = hit[-1] + (x[t] - x0[hit[-1]]) / (x0[hit[-1] + 1] - x0[hit[-1]]) if hit.size else (x[t] - x0[0]) / g
        out[t] = t - tp
    return out / 4.0


def a15(out):
    """Render A15: the US-China multiple and the years China is behind the US."""
    lag, _ = G._lag()
    rows = []
    res = {}
    for k, c, side in (("nnc", PKG, "baseline"), ("ndaa", PKG, "shocked")):
        ub, u0 = G.us_key(c, "us_installed_baseline"), G.us_key(c, "us_installed_end2026_baseline")  # mirrored US when exported
        z = G.load(c, [f"china_installed_total_{side}", ub, u0])
        cn = z[f"china_installed_total_{side}"]  # step 0..16 = end-2026Q4..end-2030Q4
        us = np.column_stack([z[u0], z[ub]])  # same 17 dates; D-RS-NORETAL-01; D-PILZ-MERGE-MIRROR-01
        mult = us / cn
        yrs = np.array([years_behind_us(cn[i], us[i]) for i in range(len(cn))])
        yav = np.array([years_behind_us(cn[i], us[i], "average")[16] for i in range(len(cn))])
        ref = np.array([lag(cn[i], us[i], "level", "lagfix02")[0] / 4.0 for i in range(len(cn))])  # D-ART-A15-YB-01 check
        assert np.abs(yrs - ref).max() < 1e-9, "years_behind_us differs from the lagfix02 lookup"
        res[k] = (mult, yrs)
        g1 = np.exp(np.log(us[:, 4] / us[:, 0]))
        num(
            f"lead_years_{k}_2030_avg_rate",
            f"years behind the US, end-2030, {k}, extrapolated before end-2026 at the US's 2027-30 average rate (sensitivity; D-ART-A15-YB-01)",
            PKG_ALONE,
            "end-2030",
            "years",
            yav,
            "years_behind_us(rate='average')",
        )
        num(
            f"us_first_year_rate_{k}",
            f"US installed growth end-2026 to end-2027, x a year ({k}; the extrapolation rate)",
            PKG_ALONE,
            "2027",
            "x a year",
            g1,
            "us_installed end-2027Q4 / end-2026Q4",
        )
    fig, axes = frame(
        "Even without the package, China stays years behind the US",
        f"China alone vs the US alone; {STOCK}; package with static China.\nLine: median; band: 5th-95th percentile of 10,000 runs.",
        FOOT,
        n_cols=2,
        sharey=False,
        left=0.075,
        right=0.86,
        wspace=0.55,
    )
    x = np.arange(17)
    for a, j, lab in ((axes[0], 0, "US multiple of China (x)"), (axes[1], 1, "years behind the US")):
        for k, col, nm in (("nnc", C.GRAPHITE, "No new controls"), ("ndaa", C.BLUE, "FY27 NDAA package")):
            arr = res[k][j]
            p = np.percentile(arr, Q, axis=0)
            a.fill_between(x, p[0], p[4], color=col, alpha=0.15, lw=0)
            a.plot(x, p[2], color=col, lw=2.2)
            a.text(
                16.3,
                p[2][-1] * (1.04 if k == "ndaa" else 0.96),
                nm.replace("FY27 NDAA package", "Package"),
                color=col,
                fontsize=10,
                va="center",
                fontweight="bold",
            )
            for s in range(17):
                rows.append(row("A15", lab, nm, f"end-{2026 + (s + 3) // 4}Q{(s + 3) % 4 + 1}", arr[:, s], unit=lab))
        ptitle(a, lab[0].upper() + lab[1:])
        a.set_ylabel("US compute / China's, x" if j == 0 else "Years behind the US")
        a.set_xlabel("Quarter end")
        a.set_xticks([0, 4, 8, 12, 16])
        a.set_xticklabels(["end-\n2026", "end-\n2027", "end-\n2028", "end-\n2029", "end-\n2030"])
        a.set_xlim(0, 16)
    finish(fig, axes, out / "figures", "A15")
    write(rows, out / "figures" / "A15_data.csv")
    for k in ("nnc", "ndaa"):
        mult, yrs = res[k]
        for y, s in (("2026", 0), ("2027", 4), ("2030", 16)):
            num(
                f"lead_years_{k}_{y}",
                f"years since the US had China's installed level, end-{y}, {k} (China alone vs US alone, "
                f"{STOCK}; observed US path in-sample, levels below the US's end-2026 level extrapolated at the US path's first-year rate, D-ART-A15-YB-01)",
                PKG_ALONE,
                f"end-{y}",
                "years",
                yrs[:, s],
                "lag(China, US) on the export levels",
            )
        num(f"multiple_{k}_2030", f"US installed AI compute / China's, end-2030, {k}", PKG_ALONE, "end-2030", "x", mult[:, 16], "per-run ratio")
    num(
        "lead_years_added_ndaa_2030",
        "years added to the US lead by the package at end-2030, per run (ndaa minus nnc)",
        PKG,
        "end-2030",
        "years",
        res["ndaa"][1][:, 16] - res["nnc"][1][:, 16],
        "per-run difference",
    )


# ------------------------------------------------------------------ needed_from_grid keys that the export can fill
def extra_keys(g):
    """Append the needed_from_grid keys that the GRID can fill (reallocation costs)."""
    for k in ("floor", "mix", "full"):
        c = f"ndaa_fy27_final+retal_tc+realloc_{k}"
        for y in ("2028", "2030"):
            r = g[(g.combo == c) & (g.line == "realloc_cost") & (g.horizon.astype(str) == y) & g.country.isna() & g.sector.isna()]
            assert len(r) == 1, (c, y)
            r = r.iloc[0]
            NUMS.append(
                dict(
                    key=f"realloc_cost_usd_{k}_{y}",
                    quantity=f"China's non-AI output given up to reallocate fabs to AI, {y}, "
                    f"package with {k} reallocation (Chinese-owned fleet, calendar year; range only: named state, Class U)",
                    scenario_state=c,
                    date=y,
                    unit="USD million",
                    p05=r.p05,
                    p95=r.p95,
                    n_draws=10000,
                    run_id=G.RUN,
                    source_column=f"GRID.csv {c} china usd realloc_cost {y} (grade {r.grade})",
                )
            )
    z = G.load(PKG, ["china_added_q_domestic_shocked", "china_added_q_total_shocked", "china_added_q_domestic_baseline", "china_added_q_total_baseline"])
    for y, sl in (("2027", slice(0, 4)), ("2030", slice(12, 16))):
        for side, k in (("shocked", "ndaa"), ("baseline", "nnc")):
            sh = z[f"china_added_q_domestic_{side}"][:, sl].sum(1) / z[f"china_added_q_total_{side}"][:, sl].sum(1)
            num(
                f"domestic_share_adds_{k}_{y}",
                f"share of China's {y} additions to its {STOCK + ' stock' if stockdef.HEADLINE_DEF == 'fu' else 'installed AI chips (all cluster sizes)'} from its own fabs ({'package' if k == 'ndaa' else 'no new controls'})",
                PKG_ALONE,
                y,
                "share",
                sh,
                "export china_added_q_domestic / total",
            )


def main(out: Path, figs):
    """Render the requested figures (all by default) and write ARTICLE_NUMBERS rows."""
    g = check_static()
    todo = figs or ["A2", "A8", "A13", "A14", "A15", "A18", "A25", "keys"]
    if "A2" in todo:
        a2(out, g)
    if "A8" in todo:
        a8(out)
    if "A13" in todo:
        a13(out)
    if "A14" in todo:
        a14(out)
    if "A15" in todo:
        a15(out)
    if "A25" in todo:
        a25(out)
    if "A18" in todo:
        rl = None
        if all((G.QXR / f"{PKG}+realloc_{k}" / "s5.npz").exists() for k in ("none", "floor", "mix", "full")):
            assert np.allclose(G.china_delay(PKG + "+realloc_none")["2030"], G.china_delay(PKG)["2030"])
            rl = {k: G.china_delay(f"{PKG}+realloc_{k}") for k in ("floor", "mix", "full")}
        a18(out, rl)
    if "keys" in todo:
        extra_keys(g)
        covered_keys()
    pd.DataFrame(NUMS).to_csv(out / "numbers_grid.csv", index=False)
    for n in NUMS:
        print(n["key"], {k: (round(n[k], 3) if isinstance(n.get(k), float) else n.get(k)) for k in ("p05", "p50", "p95")})


def covered_keys():
    """Sec. 10323 (c)(1)(C) covered-facility prohibition. The package's central inherits covered_tier: prohibit from
    match_ndaa10323 (library/policies, checked at build 1857fdc1); the share of each tool group's Chinese fleet at (k)(8) covered
    facilities is drawn from params_resp/ndaa10323_text.csv (grid/build.py PARAM_DIRS reads params_resp). Range only."""
    import subprocess

    def show(f):  # the file at the build's commit; a tree without that commit (a release copy) reads its own files
        r = subprocess.run(["git", "-C", str(G.INTEG), "show", f"{G.BUILD}:{f}"], capture_output=True, text=True)
        return r.stdout if r.returncode == 0 else (G.INTEG / f).read_text()
    assert "covered_tier: prohibit" in show("library/policies/match_ndaa10323.yaml")
    assert "base: match_ndaa10323" in show("library/policies/ndaa_fy27_final.yaml")
    import io

    t = pd.read_csv(io.StringIO(show("params_resp/ndaa10323_text.csv")))
    for r in t[t.param.str.contains("covered_share")].itertuples():
        grp = r.param.split(".covered_share")[0].replace("default.group", "other groups (HBM back end)")
        NUMS.append(
            dict(
                key=f"covered_share_{r.param.split('.')[0]}_ndaa10323",
                quantity=f"share of China's {grp} fleet at Sec. 10323(k)(8) "
                "covered facilities, where (c)(1)(C) prohibits tools and parts (covered_tier: prohibit, on in the package's "
                "central) (range only: drawn input)",
                scenario_state="ndaa_fy27_final (via match_ndaa10323)",
                date="",
                unit=r.unit,
                p05=r.value_low,
                p50=None,
                p95=r.value_high,
                n_draws=None,
                run_id=f"build {G.BUILD}",
                source_column=f"params_resp/ndaa10323_text.csv {r.param} low/high (assumed range; central {r.value_central})",
            )
        )


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2:])
