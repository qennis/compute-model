"""G2-G5 on model build 1857fdc1 (run grid-20261209-1857fdc1): the FY27 NDAA package (ndaa_fy27_final+retal_tc) and Sec. 10323
(match_ndaa10323+retal_tc). One axis per figure, no retaliation / reallocation wording, no '+ all measures' lines (kept in the data
files with plotted=False). Overrides figs.G2..G5 and runs figs.main.
usage: same arguments as figs.py, plus G2 / G3 / G4 / G5."""

import sys
import csv
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import figs as F
from figs import PKG_C, M23_C, C, NNC, qs, frame, finish, band, year_axis, log_y, cts_points, cts, cts_pts, SRC_MODEL, SRC_CTS, independence

COL = {NNC: "#5C544C", M23_C: "#E7691E", PKG_C: "#810404"}  # G1's palette
NAME = {NNC: "No new controls", M23_C: "FY27 NDAA Sec. 10323", PKG_C: "FY27 NDAA package"}
DROP = {}  # no "+ all measures" combos on build 1857fdc1
NP = "plotted=False (Quinn 8 Dec: no '+ all measures' lines)"
GAP = Path(__file__).parents[1] / "GAP_DRIVER.csv"


SHORT = {"No new controls": "no new controls", "Targeted controls": "targeted", "Comprehensive controls": "comprehensive"}
CTS_SC = (("No new controls", "G1-NNC", "o"), ("Targeted controls", "G2-TGT", "D"), ("Comprehensive controls", "G3-CMP", "s"))


def lag_on(path_x, path_y, x, level):
    """Years from the date the path (log-linear between its points) first reached level, to x. None if level is below
    the path's first point (not reached within the published range)."""
    ly, lv = np.log(np.asarray(path_y, float)), np.log(level)
    if lv >= ly[-1] and path_x[-1] <= x + 1e-9 and lv > ly[-1]:
        return 0.0
    if lv < ly[0] - 1e-12:
        return None
    for j in range(1, len(ly)):
        if lv <= ly[j] + 1e-12:
            f = (lv - ly[j - 1]) / (ly[j] - ly[j - 1]) if ly[j] > ly[j - 1] else 1.0
            return x - (path_x[j - 1] + f * (path_x[j] - path_x[j - 1]))
    return 0.0


def hollow_m(a, x, y, mk, color=C.INK, size=8, lo=None, hi=None):
    """A hollow marker, with a whisker when lo and hi are given."""
    if lo is not None and hi is not None:
        a.vlines(x, lo, hi, color=color, lw=1.3, zorder=5)
    a.plot(x, y, marker=mk, ms=size, mfc=C.CREAM, mec=color, mew=1.8, ls="none", zorder=6)


def endticks(a):
    """Year-end ticks end-2026 .. end-2030."""
    t = [2027.0, 2028.0, 2029.0, 2030.0, 2031.0]
    a.set_xticks(t)
    a.set_xticklabels([f"end-{int(v) - 1}" for v in t])


def spread(ys, gap):
    """Label positions pushed apart to at least gap (keeps order)."""
    o = np.argsort(ys)
    out = np.array(ys, float)
    for k in range(1, len(o)):
        if out[o[k]] - out[o[k - 1]] < gap:
            out[o[k]] = out[o[k - 1]] + gap
    return out


def labels(a, x, items, gap, fmt, log=False):
    """items: (y, text, colour); de-overlapped end labels right of x."""
    ys = [np.log10(y) if log else y for y, _, _ in items]
    for (y, t, c), yy in zip(items, spread(ys, gap)):
        a.text(x + 0.06, 10**yy if log else yy, t, color=c, fontsize=11.5, fontweight="bold", va="center", ha="left", clip_on=False)


def G2(E, out, stub):
    """G2: China-alone delay by calendar quarter, one line per package with its 80% band."""
    R = F.Rows("G2")
    cols = E.m["columns"]["delay"]
    xa = np.array([F.dec(v) for v in cols["china_instant"]])
    sel = (xa >= 2027.25 - 1e-9) & (xa <= 2031.0 + 1e-9)
    x = xa[sel]
    res = {}
    for combo in list(COL)[1:] + list(DROP):
        if not E.has_pkg(combo):
            continue
        d, cut, src = E.delay(combo, "delay_china_installed")  # the model's own delay (D-RS-LAGFIX-02)
        d = d[:, sel]
        q = qs(np.where(np.isfinite(d), d, 0.0))
        nm = NAME.get(combo, DROP.get(combo))
        R.add_q(
            nm,
            "China alone: months behind its own no-new-controls path",
            combo,
            x,
            q,
            "months",
            d.shape[0],
            src + f" [columns {np.nonzero(sel)[0].min()}..{np.nonzero(sel)[0].max()} at the China instant; NaN before the draw's cut read as 0]",
            extra=None if combo == PKG_C else "plotted=False (Quinn 8 Dec: FY27 NDAA package is the only package shown)",
        )
        res[combo] = q
    s4, nd = res[M23_C]["p50"][-1], res[PKG_C]["p50"][-1]
    R.d("China-alone delay at end-2030, median, FY27 NDAA Sec. 10323", float(s4), "G2_data p50 end-2030")
    R.d("China-alone delay at end-2030, median, FY27 NDAA package", float(nd), "G2_data p50 end-2030")
    pts = cts_points()
    fig, axes = frame(
        f"The FY27 NDAA package sets China's AI compute back {nd:.0f} months by end-2030",
        "Months China's installed AI compute lags its no-new-controls path, by calendar quarter (x ticks at year-end);\n"
        + "median, band 80%. China alone, on the model's own China basis (canonical export).\n"
        + "CTS-derived, medians only (no interval published): ◇ targeted, □ comprehensive, vs CTS's no-new-controls path.",
        SRC_MODEL + "; CTS net assessment (Pilz & Khan, 3 Dec 2026), Tables G1-G3",
        1,
        1,
        stub=stub,
        right=0.76,
    )
    a = axes[0]
    items = []
    cn = {k: cts(pts, f"{pre}-CN") for k, pre, _ in CTS_SC}
    nx, ny = [t[0] for t in cn["No new controls"]], [t[1] for t in cn["No new controls"]]
    for k, pre, mk in CTS_SC[1:]:
        for t in cn[k]:
            if t[0] < 2027.5:
                continue
            lag = lag_on(nx, ny, t[0], t[1])
            mo = None if lag is None else 12 * lag
            R.add_pt(
                "CTS-derived",
                f"CTS-derived delay, {k} vs no new controls (medians only)",
                k,
                t[0],
                "months",
                "" if mo is None else mo,
                source=f"CTS_POINTS {t[4]['point_id']} on G1-NNC-CN path (log-linear between year-end medians), Tables G1-G3 pp. 160-162",
                extra="derived; medians only" if mo is not None else "beyond the published range",
            )
            if mo is not None:
                hollow_m(a, t[0] + (-0.03 if mk == "s" else -0.09), mo, mk)
        last = [r for r in R.rows if r["series"].startswith(f"CTS-derived delay, {k}")][-1]["p50"]
        items.append((last, f"CTS {SHORT[k]}, derived  {last:.0f}", C.INK))
    for combo in (PKG_C,):
        q = res[combo]
        band(a, x, q, COL[combo], alpha=0.16)
        items.append((q["p50"][-1], f"{NAME[combo]}  {q['p50'][-1]:.1f}", COL[combo]))
        items.append((q["p90"][-1], f"80%: {q['p10'][-1]:.1f}-{q['p90'][-1]:.1f}", C.GRAPHITE))
    labels(a, 2031.0, items, 2.2, None)
    year_axis(a, 2027.0, 2031.0)
    a.set_xlim(2027.0, 2031.02)
    a.set_ylim(-1, 38)
    endticks(a)
    a.spines["bottom"].set_position(("data", 0))
    a.tick_params(axis="x", pad=14)
    a.set_ylabel("months", color=C.GRAPHITE, fontsize=10)
    finish(fig, axes, out, "G2")
    R.write(out / "G2_data.csv")


def G3(E, out, stub):
    """G3: US / China installed multiple at year-ends, ours beside CTS's points."""
    R, pts = F.Rows("G3"), cts_points()
    ye = [i for i, d in enumerate(E.cn_dates) if abs(d - round(d)) < 1e-9]
    x = E.cn_dates[ye]
    res = {}
    for combo in (NNC, M23_C, PKG_C) + tuple(DROP):
        if combo != NNC and E.allx is not None and not E.has_all(combo):  # skip packages the all-chips run lacks; without that run, E.cn's labelled fallback
            continue
        m, s_ = F.multiple(E, combo)
        q = qs(m[:, ye])
        res[combo] = q
        nm = NAME.get(combo, DROP.get(combo))
        R.add_q(
            nm,
            f"ours, {nm}",
            combo,
            x,
            q,
            "x",
            m.shape[0],
            s_,
            extra=None if combo in (NNC, PKG_C) else "plotted=False (Quinn 8 Dec: no controls, NDAA and CTS only)",
        )
    c_nnc = cts(pts, "G1-NNC-XI")
    o30 = R.d("our US/China multiple at end-2030, no new controls (median per draw)", float(res[NNC]["p50"][-1]), "G3_data")
    n30 = R.d("our US/China multiple at end-2030, FY27 NDAA package (median per draw)", float(res[PKG_C]["p50"][-1]), "G3_data")
    c30 = R.d("CTS installed multiple at end-2030, no new controls", c_nnc[-1][1], f"CTS_POINTS {c_nnc[-1][4]['point_id']}")
    fig, axes = frame(
        f"Our US lead widens to {o30:.0f}× by 2030 ({n30:.0f}× with the FY27 NDAA package); CTS's narrows to {c30:.0f}×",
        (
            "US installed AI compute ÷ China's (all chips in China, CTS scope), per draw, at year-end; log; median, band 80%."
            if E.allx is not None
            else "US installed AI compute ÷ China's, per draw, at year-end (x ticks); log; median, band 80%.\n"
            "DRAFT: China on the grid default basis (fu) less rented abroad."
        )
        + "\nCTS (hollow; median, 80% interval): ○ no new controls, ◇ targeted, □ comprehensive.",
        SRC_CTS + ", Figure 13 data and Tables G1-G3",
        1,
        1,
        stub=stub,
        right=0.80,
    )
    a = axes[0]
    items = []
    for combo in (NNC, PKG_C):
        q = res[combo]
        band(a, x, q, COL[combo], alpha=0.16)
        items.append((q["p50"][-1], f"{NAME[combo]}  {q['p50'][-1]:.0f}×", COL[combo]))
    for k, pre, mk in CTS_SC:
        dx = {"o": 0.0, "D": -0.07, "s": 0.07}[mk]
        for t in cts(pts, f"{pre}-XI"):
            if mk != "o" and t[0] < 2027.5:
                continue  # end-2026 is 11× (7-17) in all three: one marker
            hollow_m(a, t[0] + dx, t[1], mk, lo=t[2], hi=t[3], size=7)
        t = cts(pts, f"{pre}-XI")[-1]
        items.append((t[1], f"CTS {SHORT[k]}  {t[1]:.1f}×", C.INK))
    labels(a, 2031.12, items, 0.075, None, log=True)
    for xx, med, lo, hi, r in c_nnc:
        R.add_pt("CTS", "CTS installed multiple", r["scenario"], xx, "x", med, lo, hi, source=f"CTS_POINTS {r['point_id']} (p{r['page']})")
    for p in ("G2-TGT-XI", "G3-CMP-XI"):
        for xx, med, lo, hi, r in cts(pts, p):
            R.add_pt(
                "CTS",
                "CTS installed multiple",
                r["scenario"],
                xx,
                "x",
                med,
                lo,
                hi,
                source=f"CTS_POINTS {r['point_id']} (p{r['page']})",
                extra="" if xx > 2027.5 else "plotted as the shared end-2026 marker",
            )
    log_y(a, "{:,.0f}×")
    a.set_ylim(3, 200)
    year_axis(a, 2027.0, 2031.0)
    a.set_xlim(2026.85, 2031.12)
    endticks(a)
    a.set_ylabel("US ÷ China", color=C.GRAPHITE, fontsize=10)
    finish(fig, axes, out, "G3")
    R.write(out / "G3_data.csv")


def G4(E, out, stub):
    """G4: years behind the US at each year-end, ours beside CTS's history."""
    R, pts = F.Rows("G4"), cts_points()
    hist = [(xx, m) for xx, m, lo, hi, r in cts(pts, "HIST-US") if xx < 2027.0 - 1e-9]
    hist_src = "; ".join(f"CTS_POINTS {r['point_id']} (p{r['page']})" for xx, m, lo, hi, r in cts(pts, "HIST-US") if xx < 2027.0 - 1e-9)
    t0 = min(xx for xx, _ in hist)
    show = (NNC, PKG_C)
    res, med = {}, {}
    for combo in show + tuple(DROP):
        if combo != NNC and E.allx is not None and not E.has_all(combo):  # skip packages the all-chips run lacks; without that run, E.cn's labelled fallback
            continue
        cn, s_cn, us, s_us, _b = E.cn(combo)
        dates = E.cn_dates
        ud = np.concatenate([[xx for xx, _ in hist], dates])
        up = np.concatenate([np.tile([m for _, m in hist], (us.shape[0], 1)), us], axis=1)
        ye = [i for i, d in enumerate(dates) if abs(d - round(d)) < 1e-9]
        res[combo] = [(dates[t],) + F.years_behind(cn[:, t], up, ud, dates[t]) for t in ye]
        nm = NAME.get(combo, DROP.get(combo))
        med[combo] = []
        for xd, L, at in res[combo]:
            srt = np.sort(L)
            qv = {k: srt[min(int(np.floor(p / 100 * (len(srt) - 1) + 0.5)), len(srt) - 1)] for k, p in zip(("p05", "p10", "p50", "p90", "p95"), F.PCT)}
            med[combo].append(qv)
            cens = float(np.mean(~np.isfinite(L)))
            R.add_q(
                nm,
                "years behind (inf = behind by more than t - end-2023)",
                combo,
                [xd],
                {k: [v] for k, v in qv.items()},
                "years",
                len(L),
                f"years_behind({s_cn}; US: {hist_src} then {s_us})",
                extra=f"share behind by more than {xd - t0:.0f} years {cens:.3f}"
                + ("" if combo in show else "; plotted=False (Quinn 8 Dec: FY27 NDAA package only)"),
            )
    last = {c: med[c][-1]["p50"] for c in med}
    first = float(med[NNC][0]["p50"])
    R.d("years behind at end-2026, no new controls (median per draw)", first, "G4_data")
    for c in show:
        R.d(f"years behind at end-2030, {NAME[c]} (median per draw)", float(last[c]), "G4_data")
    # D-PILZ-MERGE-PACKS-01: the years a package adds are paired per draw (package minus no new controls, same draw), median and
    # 5th-95th of the difference (draws finite in both), nearest rank; never a difference of medians (CONVENTIONS ranges rule)
    add = {}
    for c in show[1:]:
        for (xd, Lp, _), (xn, Ln, _) in zip(res[c], res[NNC]):
            assert abs(xd - xn) < 1e-9
            ok = np.isfinite(Lp) & np.isfinite(Ln)
            srt = np.sort(Lp[ok] - Ln[ok])
            qv = {k: srt[min(int(np.floor(p / 100 * (len(srt) - 1) + 0.5)), len(srt) - 1)] for k, p in zip(("p05", "p10", "p50", "p90", "p95"), F.PCT)}
            R.add_q(
                NAME[c],
                "years added by the package, paired per draw (package minus no new controls)",
                c,
                [xd],
                {k: [v] for k, v in qv.items()},
                "years",
                int(ok.sum()),
                f"per-draw difference of the two years-behind series above (same draw); draws finite in both: {int(ok.sum())} of {len(ok)}",
                extra="paired per draw; not plotted",
            )
            add[c] = float(qv["p50"])
        R.d(f"years added by {NAME[c]} at end-2030 (paired per draw, median)", add[c], "median over draws of package - no new controls")
    fig, axes = frame(
        f"China slips from {first:.1f} to {last[NNC]:.1f} years behind the US by 2030; the FY27 NDAA package adds {add[PKG_C]:.1f}",
        "Years behind: how many years earlier the US had China's installed compute at each year-end (x ticks), per draw;\n"
        "median, whisker 80%. US before end-2026: CTS's history medians (Tables A5-A14); from end-2026: ours.\n"
        + ("China: all chips less rented abroad and compliant cards (CTS scope)" if E.allx is not None else "DRAFT: China on the grid default basis (fu) less rented abroad")
        + ". Hollow ○ ◇ □: CTS-derived, medians.",
        SRC_CTS + ", Tables A5-A14, G1-G3",
        1,
        1,
        stub=stub,
        right=0.76,
    )
    a = axes[0]
    items = []
    for k, combo in enumerate(show):
        dx = (k - 0.5) * 0.10
        xs = np.array([xd for xd, _, _ in res[combo]]) + dx
        m = [qv["p50"] for qv in med[combo]]
        for xx, qv in zip(xs, med[combo]):
            cap = xx - dx - t0
            lo = qv["p10"] if np.isfinite(qv["p10"]) else cap
            hi = qv["p90"] if np.isfinite(qv["p90"]) else cap
            a.vlines(xx, lo, hi, color=COL[combo], lw=2.0, alpha=0.5)
        a.plot(xs, m, "o-", color=COL[combo], ms=7, lw=1.8, zorder=5)
        items.append((m[-1], f"{NAME[combo]}  {m[-1]:.1f}", COL[combo]))
    hx, hy = [xx for xx, _ in hist], [m for _, m in hist]
    for k, pre, mk in CTS_SC:
        us_ = cts(pts, f"{pre}-US")
        cn_ = cts(pts, f"{pre}-CN")
        px, py = hx + [t[0] for t in us_], hy + [t[1] for t in us_]
        dx = {"o": -0.15, "D": -0.22, "s": -0.29}[mk]
        vals = []
        for t in cn_:
            lag = lag_on(px, py, t[0], t[1])
            R.add_pt(
                "CTS-derived",
                f"CTS-derived years behind, {k} (medians only)",
                k,
                t[0],
                "years",
                "" if lag is None else lag,
                source=f"CTS_POINTS {t[4]['point_id']} vs US path {hist_src}; {pre}-US-2026..2030 (Tables A5-A14, G1-G3 pp. 160-162); log-linear between year-end medians",
                extra="derived; medians only" if lag is not None else f"behind by more than {t[0] - t0:.0f} years",
            )
            if lag is not None:
                if mk == "o" or t[0] > 2027.5:
                    hollow_m(a, t[0] + dx, lag, mk, size=7)
                vals.append(lag)
        items.append((vals[-1], f"CTS {SHORT[k]}, derived  {vals[-1]:.1f}", C.INK))
    labels(a, 2031.1, items, 0.24, None)
    year_axis(a, 2027.0, 2031.0)
    a.set_xlim(2026.8, 2031.15)
    endticks(a)
    a.set_ylim(1, 5.6)
    a.set_yticks([1, 2, 3, 4, 5])
    a.set_ylabel("years behind", color=C.GRAPHITE, fontsize=10)
    finish(fig, axes, out, "G4")
    R.write(out / "G4_data.csv")


def G5(E, out, stub):
    """G5: ours vs CTS by year, no new controls, with the gap drivers (GAP_DRIVER.csv)."""
    R, pts, ind = F.Rows("G5"), cts_points(), independence()
    g = list(csv.DictReader(open(GAP, encoding="utf-8")))
    gap = {r["component"]: r for r in g}
    comp = [
        ("Start stock\n(end-2026)", "China installed end-2026 (start stock; all chips, excl. rented abroad)"),
        ("Made-in-China\noutput 2027-30", "China domestic output 2027-2030 (A+B, made in China)"),
        ("Imports and\ntiming (residual)", "China other: imports (licensed, smuggled, stockpile) less retirement and install timing (residual)"),
    ]
    sh = [float(gap[k]["share_of_china_end2030_gap"]) for _, k in comp]
    tot = gap["China installed end-2030 (total)"]
    for (lab, k), s in zip(comp, sh):
        R.add_pt(
            "Why the gap",
            "share of the end-2030 China gap (CTS - ours)",
            "No new controls",
            2031.0,
            "share",
            s,
            source=f"GAP_DRIVER.csv '{k}' share_of_china_end2030_gap",
            extra=f"CTS - ours {float(gap[k]['cts_minus_ours']):.3f} M H100e",
        )
    X = E.allx
    flow = X.arr(NNC, "china_added_q_domestic_baseline")
    labs = X.m["columns"]["china_flow"]["labels"]
    yrs = [y for y in range(2027, 2031) if sum(l.startswith(f"during-{y}Q") for l in labs[: flow.shape[1]]) == 4]
    ann = np.stack([flow[:, [j for j, l in enumerate(labs[: flow.shape[1]]) if l.startswith(f"during-{y}Q")]].sum(axis=1) for y in yrs], axis=1)
    xf = np.array(yrs, float) + 1.0
    q = qs(ann)
    R.add_q(
        "Made-in-China output",
        "ours, domestic chips added in the year (HBM cap on)",
        NNC,
        xf,
        q,
        "M H100e",
        ann.shape[0],
        f"[{X.m.get('run_id')}] baseline/china_added_q_domestic_baseline summed by calendar year",
    )
    c = [(xx, m, lo, hi, r) for pre in ("F5-MIC", "G4-NNC-MIC") for xx, m, lo, hi, r in cts(pts, pre) if xx >= 2027.0]
    for xx, m, lo, hi, r in c:
        R.add_pt(
            "Made-in-China output",
            "CTS",
            r["scenario"],
            xx,
            "M H100e",
            m,
            lo,
            hi,
            source=f"CTS_POINTS {r['point_id']} (p{r['page']})",
            extra="" if xx >= 2028.0 else "plotted=False (2026 output, before the model's first year)",
        )
    c = [t for t in c if t[0] >= 2028.0]
    rt = R.d("CTS domestic output in 2030 / ours (medians)", c[-1][1] / float(q["p50"][-1]), "CTS_POINTS / G5_data 2030 p50")
    gp = R.d("China end-2030 gap, CTS - ours, M H100e", float(tot["cts_minus_ours"]), "GAP_DRIVER.csv")
    fig, axes = frame(
        f"Why our China is a quarter of CTS's: {sh[1]:.0%} of the gap is chips made in China;\n"
        f"with HBM supply capped, our 2030 output is about a {['', '', 'half', 'third', 'quarter', 'fifth', 'sixth', 'seventh'][round(rt)]} of CTS's",
        f"No new controls. Left: shares of the {gp:.0f}M-H100e gap in China's end-2030 installed compute (CTS less ours).\n"
        "Right: AI chips made in China per year, M H100e (log); ours: median, band 80%; CTS (○): median, 80% interval.\n"
        "No uncapped-HBM run exists in the grid or exports, so the HBM cap's own share is not shown separately.",
        SRC_CTS + ", Tables G1, G4, Figure 5",
        1,
        2,
        sharey=False,
        stub=stub,
        right=0.95,
        wspace=0.30,
        left=0.16,
    )
    a = axes[0]
    yb = np.arange(len(comp))[::-1]
    a.barh(yb, sh, color=[C.MUTED, C.RED, C.MUTED], height=0.6)
    for y, s in zip(yb, sh):
        a.text(max(s, 0) + 0.02, y, f"{s:.0%}", va="center", fontsize=12, fontweight="bold", color=C.RED if s > 0.5 else C.GRAPHITE)
    a.set_yticks(yb)
    a.set_yticklabels([l for l, _ in comp], fontsize=10.5)
    a.axvline(0, color=C.INK, lw=0.8)
    a.set_xlim(-0.1, 0.95)
    a.set_xticks([0, 0.25, 0.5, 0.75])
    a.set_xticklabels(["0", "25%", "50%", "75%"])
    F.ptitle(a, "Where CTS's extra China compute comes from")
    b = axes[1]
    band(b, xf, q, C.RED)
    cts_pts(b, c)
    b.annotate(
        f"ours {q['p50'][-1]:.1f}M",
        xy=(xf[-1], q["p50"][-1]),
        xytext=(0, -34),
        textcoords="offset points",
        ha="right",
        color=C.RED,
        fontsize=11,
        fontweight="bold",
    )
    b.annotate(
        f"CTS {c[-1][1]:.0f}M",
        xy=(c[-1][0], c[-1][1]),
        xytext=(-12, 0),
        textcoords="offset points",
        ha="right",
        va="center",
        color=C.INK,
        fontsize=11,
        fontweight="bold",
    )
    log_y(b, "{:,.0f}")
    year_axis(b, 2027.0, 2031.0)
    b.set_xlim(2027.6, 2031.2)
    xt = [2028.0, 2029.0, 2030.0, 2031.0]
    b.set_xticks(xt)
    b.set_xticklabels([str(int(t) - 1) for t in xt])
    tag = {"no": "not independent of CTS", "partly": "partly independent of CTS", "yes": "independent of CTS"}[ind["D1"]]
    F.ptitle(b, "AI chips made in China, by year")
    b.annotate(
        f"{tag} (comparison D1)", xy=(0, 1.0), xycoords="axes fraction", xytext=(0, -2), textcoords="offset points", fontsize=9.5, color=C.GRAPHITE, va="top"
    )
    finish(fig, axes, out, "G5")
    R.write(out / "G5_data.csv")


F.G2, F.G3, F.G4, F.G5 = G2, G3, G4, G5
if __name__ == "__main__":
    F.main(sys.argv)
