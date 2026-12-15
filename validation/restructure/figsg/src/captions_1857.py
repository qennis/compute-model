"""CTS-pack captions.txt and alt_text.txt on model build 1857fdc1. Every number is read from the figures' own
data files in OUT (G1-G4, G7, G8, G9a, G9b) or computed from the named inputs here; numbers_check_1857.py re-derives them independently
from the exports / grid / runs. G5's text is carried over from the pack (figure unchanged on this build: see G5_BUILD_CHECK); G6 is
withdrawn (its state runs were never re-run on this build).
usage: captions_1857.py OUT_DIR"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import figs89  # noqa: E402  (tw_residue only)

from pipeline.paths import release_dir  # noqa: E402

O = Path(sys.argv[1])
PACK = release_dir() / "cts_pack/figures"
PKG, M23, NNC = "ndaa_fy27_final+retal_tc", "match_ndaa10323+retal_tc", "baseline"
from build_cfg import BUILD, RUN as _RUN, RRUN

RUN = f"run {_RUN}, model build {BUILD}"


def rd(f):
    """Read a CSV from OUT."""
    return pd.read_csv(O / f)


def v(d, combo, date, col="p50", series=None):
    """One statistic of a figure data file for combo, date and (optionally) series."""
    x = d[(d.combo == combo) & (d.date == date)]
    if series is not None:
        x = x[x.series.str.startswith(series)]
    assert len(x) >= 1, (combo, date, series)
    return float(x[col].iloc[0])


f1, f0 = lambda x: f"{x:.1f}", lambda x: f"{x:.0f}"
money = figs89.money
cap, alt = {}, {}

# ---------------- G1
g1 = rd("G1_data.csv")
pl = g1[g1.series.str.startswith("China installed") & g1.series.str.endswith("(plotted)")]
allchips = "all chips in China (CTS scope)" in pl.series.iloc[0]
import re as _re

_rx = _re.search(r"\[(grid-\d+-([0-9a-f]{8})-all)\]", " ".join(g1.source.astype(str)))  # the run G1 / G3 / G4 were built from
RUNX = f"run {_rx.group(1)}, the all-chips export, model build {_rx.group(2)}" if (allchips and _rx) else RUN
e = {c: v(pl, c, "end-2030") for c in (NNC, M23, PKG)}
bd = {c: (v(pl, c, "end-2030", "p10"), v(pl, c, "end-2030", "p90")) for c in (NNC, PKG)}
cb = {
    c: (v(g1, c, "end-2030", "p10", series="CTS installed in China"), v(g1, c, "end-2030", "p90", series="CTS installed in China"))
    for c in ("No new controls", "Targeted controls", "Comprehensive controls")
}
ct = {c: v(g1, c, "end-2030", series="CTS installed in China") for c in ("No new controls", "Targeted controls", "Comprehensive controls")}
basis = (
    "all chips in China, CTS's scope"
    if allchips
    else "DRAFT on the grid default basis (frontier-usable) less rented abroad; the all-chips export on this build is pending, so this is not yet CTS's scope"
)
cap["G1"] = (
    f"By 2030 the FY27 NDAA package cuts China's AI compute by about {1 - e[PKG] / e[NNC]:.0%}. China's installed AI compute ({basis}) at "
    f"end-2030, median path: {f0(e[NNC])}M H100e with no new controls (80% band {f0(bd[NNC][0])}-{f0(bd[NNC][1])}M); {f0(e[PKG])}M under the "
    f"FY27 NDAA package ({1 - e[PKG] / e[NNC]:.0%} less; {f0(bd[PKG][0])}-{f0(bd[PKG][1])}M). The percentages compare median paths. Each line "
    f"carries its 80% band (fill and dashed edges); the y axis is log. FY27 NDAA Sec. 10323 alone is not drawn: {f0(e[M23])}M "
    f"({1 - e[M23] / e[NNC]:.0%} less; in the data file). CTS's China installed compute (pathways A-E, B300e x 2.53 in H100e; median and 80% "
    f"interval as whiskers): {f0(ct['No new controls'])}M ({f0(cb['No new controls'][0])}-{f0(cb['No new controls'][1])}) with no new "
    f"controls, {f0(ct['Targeted controls'])}M ({f0(cb['Targeted controls'][0])}-{f0(cb['Targeted controls'][1])}) targeted and "
    f"{f0(ct['Comprehensive controls'])}M ({f0(cb['Comprehensive controls'][0])}-{f0(cb['Comprehensive controls'][1])}) comprehensive "
    f"at end-2030 (CTS Tables G1-G3, pp. 160-162). "
    f"The US ÷ China multiple is in G3; CTS's China figures are compared in G5. Data: G1_data.csv ({RUNX}" + (")." if allchips else ", canonical export).")
)
alt["G1"] = (
    f"One line chart on a log scale of China's installed AI compute from end-2026 to end-2030 under no new controls and the "
    f"FY27 NDAA package, each with a shaded 80% band; by end-2030 no new controls reaches {f0(e[NNC])} million H100-equivalents and "
    f"the package about {f0(e[PKG])} million; hollow markers with whiskers show CTS's own China estimates, which rise much faster under no new controls "
    f"({f0(ct['No new controls'])} million by end-2030)."
)

# ---------------- G2
g2 = rd("G2_data.csv")
lo, md, hi = (v(g2, PKG, "end-2030", c) for c in ("p10", "p50", "p90"))
tg = v(g2, "Targeted controls", "end-2030", series="CTS-derived delay")
cm = v(g2, "Comprehensive controls", "end-2030", series="CTS-derived delay")
cap["G2"] = (
    f"The FY27 NDAA package sets China's installed AI compute back {f0(md)} months by end-2030. Delay = months China's installed compute "
    "lags its own no-new-controls path at the same date, per draw (China alone; a package does nothing before the draw's controls bite, "
    f"read as 0); at end-2030 the median is {f1(md)} months (80% band {f1(lo)}-{f1(hi)}). China's response (retaliation) does not change "
    "China's own path: the grid's China cells are identical with and without it (0 difference over 338 cells for the package and for "
    "Sec. 10323), so none is named. No reallocation (China's fabs keep their product mix). Sec. 10323 alone is in the data file "
    f"(plotted=False): {f1(v(g2, M23, 'end-2030'))} months at end-2030. CTS-derived (hollow ◇ targeted, □ comprehensive; medians only, "
    "CTS publishes no interval for this quantity): at each year-end, the months CTS's no-new-controls path for China's installed compute "
    "(pathways A-E) took to reach the controlled scenario's level, log-linear between CTS's year-end medians (Tables G1-G3, pp. 160-162); "
    f"{f0(tg)} months for targeted and {f0(cm)} for comprehensive at end-2030, all within CTS's published range. Data: G2_data.csv "
    f"(canonical export, {RUN})."
)
alt["G2"] = (
    f"One line chart of the months China's installed AI compute falls behind its no-new-controls path under the FY27 NDAA package, from "
    f"zero in 2027 to about {f0(md)} months by end-2030, with a shaded 80% band from about {f0(lo)} to {f0(hi)} months."
)

# ---------------- G3
g3 = rd("G3_data.csv")
ours = lambda c, d, col="p50": v(g3, c, d, col, series="ours")
cts3 = g3[g3.series == "CTS installed multiple"]
cv = lambda sc, d, col="p50": float(cts3[(cts3.combo == sc) & (cts3.date == d)][col].iloc[0])
b3 = (
    "China on CTS's all-chips scope (all chips in China less rented abroad and compliant cards)"
    if allchips
    else "DRAFT: China on the grid default basis (frontier-usable) less rented abroad, pending the all-chips export"
)
cap["G3"] = (
    f"With no new controls our US lead over China widens from {f0(ours(NNC, 'end-2026'))}× at end-2026 to {f0(ours(NNC, 'end-2030'))}× at "
    f"end-2030 (80% band {f1(ours(NNC, 'end-2030', 'p10'))}-{f1(ours(NNC, 'end-2030', 'p90'))}), and to {f0(ours(PKG, 'end-2030'))}× under the "
    f"FY27 NDAA package ({f1(ours(PKG, 'end-2030', 'p10'))}-{f1(ours(PKG, 'end-2030', 'p90'))}); CTS's no-new-controls multiple narrows from "
    f"{f0(cv('No new controls', 'end-2026'))}× ({f0(cv('No new controls', 'end-2026', 'p10'))}-{f0(cv('No new controls', 'end-2026', 'p90'))}) to "
    f"{f1(cv('No new controls', 'end-2030'))}× ({f1(cv('No new controls', 'end-2030', 'p10'))}-{f1(cv('No new controls', 'end-2030', 'p90'))}). "
    f"The multiple is US installed AI compute ÷ China's, per draw, median of the ratio; {b3}. The y axis is log. CTS's multiples (Tables "
    "G1-G3, pp. 160-162; Figure 13 data) are plotted for all three of their scenarios with their 80% intervals; end-2026 is the same in all "
    f"three, drawn once. Data: G3_data.csv ({RUNX})."
)
alt["G3"] = (
    f"One log-scale line chart of the US-to-China ratio of installed AI compute at year-ends 2026-2030: ours rises from "
    f"{f0(ours(NNC, 'end-2026'))} to {f0(ours(NNC, 'end-2030'))} times with no new controls and to {f0(ours(PKG, 'end-2030'))} times under the "
    f"FY27 NDAA package, while CTS's hollow markers fall from {f0(cv('No new controls', 'end-2026'))} to about "
    f"{f0(cv('No new controls', 'end-2030'))} times."
)

# ---------------- G4
g4 = rd("G4_data.csv")
yb = lambda c, d, col="p50": v(g4, c, d, col, series="years behind")
c4 = g4[g4.series.str.startswith("CTS-derived years behind")]
cy = lambda sc, d: float(c4[(c4.combo == sc) & (c4.date == d)].p50.iloc[0])
cap["G4"] = (
    f"China slips from {f1(yb(NNC, 'end-2026'))} years behind the US at end-2026 (80% whisker {f1(yb(NNC, 'end-2026', 'p10'))}-"
    f"{f1(yb(NNC, 'end-2026', 'p90'))}) to {f1(yb(NNC, 'end-2030'))} at end-2030 ({f1(yb(NNC, 'end-2030', 'p10'))}-{f1(yb(NNC, 'end-2030', 'p90'))}) "
    f"with no new controls; the FY27 NDAA package adds {f1(yb(PKG, 'end-2030') - yb(NNC, 'end-2030'))} years ({f1(yb(PKG, 'end-2030'))}, "
    f"{f1(yb(PKG, 'end-2030', 'p10'))}-{f1(yb(PKG, 'end-2030', 'p90'))}). Years behind at date t = t minus the date at which the US first had "
    "China's installed compute at t, per draw (log-linear between quarters); the US before end-2026 is CTS's history medians (Tables "
    "A5-A14), from end-2026 ours. Quantiles are nearest-rank over 10,000 draws. "
    + (
        "China on CTS's all-chips scope. "
        if allchips
        else "DRAFT: China on the grid default basis (frontier-usable) less rented abroad, pending the all-chips export. "
    )
    + "CTS-derived (hollow ○ no new controls, ◇ targeted, □ comprehensive; medians only): the same definition on CTS's own medians, "
    f"against their China installed compute (Tables G1-G3, pp. 160-162): {f1(cy('No new controls', 'end-2026'))} years at end-2026, and at "
    f"end-2030 {f1(cy('No new controls', 'end-2030'))} with no new controls, {f1(cy('Targeted controls', 'end-2030'))} targeted, "
    f"{f1(cy('Comprehensive controls', 'end-2030'))} comprehensive. Data: G4_data.csv ({RUNX})."
)
alt["G4"] = (
    f"One dot-and-whisker chart of how many years China trails the US at each year-end, rising from about {f1(yb(NNC, 'end-2026'))} years "
    f"at end-2026 to {f1(yb(NNC, 'end-2030'))} with no new controls and {f1(yb(PKG, 'end-2030'))} under the FY27 NDAA package."
)

# ---------------- G5 (carried over) and G7
old = {
    l.split(":", 1)[0]: l.split(": ", 1)[1]
    for l in (PACK / "_withdrawn_2026-12-09" / "captions_2026-12-08.txt").read_text(encoding="utf-8").splitlines()
    if l[:1] == "G"
}
olda = {
    l.split(":", 1)[0]: l.split(": ", 1)[1]
    for l in (PACK / "_withdrawn_2026-12-09" / "alt_text_2026-12-08.txt").read_text(encoding="utf-8").splitlines()
    if l[:1] == "G"
}
cap["G5"] = old["G5"] + (
    f" Build check (9 Dec, model build {BUILD}, run {_RUN} against the 8 Dec run, same 10,000 "
    "draws; G5_BUILD_CHECK.csv): China's no-new-controls additions (china_added_q_total, cts_china_added_all) are "
    "identical draw for draw, the US path is identical, and China's installed stocks move by at most 1.3% in any draw "
    "(medians at end-2030 within 0.2%). The CTS side is unchanged. The figure stays on its 8 Dec exports until "
    "its 2030 domestic output is re-derived on this build's all-chips export."
)
alt["G5"] = olda["G5"]
g7 = rd("G7_data.csv")
cap["G7"] = old["G7"].replace("canonical export grid-20261208-f247787f-qx", f"canonical export {_RUN}; identical to the 8 Dec export")
alt["G7"] = olda["G7"]
cap["G6"] = (
    "Withdrawn 9 Dec: its servicing-fade, spare-parts and migration state runs were made for a package no longer in this pack and have "
    f"not been re-run on model build {BUILD} (files in _withdrawn_2026-12-09/)."
)

# ---------------- G8
g8 = rd("G8_data.csv")
s8 = lambda st, d, col="p50": float(g8[(g8.series == f"China alone, reallocation {st}") & (g8.date == d)][col].iloc[0])
rm = lambda st, d: 1 - s8(st, d) / s8("none", d)
st8 = ", ".join(f"{f1(s8(s, 'end-2030'))} ({f1(s8(s, 'end-2030', 'p10'))}-{f1(s8(s, 'end-2030', 'p90'))}) with {s}" for s in ("floor", "mix", "full"))
cap["G8"] = (
    f"If China moves fab capacity to AI chips, the FY27 NDAA package does much less to China's own compute: at end-2030 China's installed "
    f"AI compute lags its no-new-controls path by {f1(s8('none', 'end-2030'))} months (80% band {f1(s8('none', 'end-2030', 'p10'))}-"
    f"{f1(s8('none', 'end-2030', 'p90'))}) with no reallocation (the default, as in G2-G7), {st8}. Delay = months by which a draw's installed "
    "AI compute in China lags the same draw's no-new-controls path at the same date (China alone), read quarterly from end-2027Q1 to "
    "end-2030; lines are medians and bands p10-p90 across 10,000 draws. The four reallocation states are named states with no registered "
    f"odds, all four in one export ({RRUN}); the default state is identical, array for array, to G2's package line, "
    "and every state matches the grid's own cells (G8_CONSISTENCY.csv). CTS assumes one moderate reallocation (p. 118: under a DUVi ban "
    'China keeps "93% in 2028, 80% in 2029, and 65% (45–90%) in 2030"; p. 119, footnote 131: "reallocating tools to AI chips recovers '
    'about half of that loss in 2028 and 2029 and about a quarter in 2030"). CTS counts recovered output, not months of delay, so it is not '
    f"plotted; as a rough placement, our floor state removes {rm('floor', 'end-2028'):.0%}, {rm('floor', 'end-2029'):.0%} and "
    f"{rm('floor', 'end-2030'):.0%} of the no-reallocation median delay at end-2028, end-2029 and end-2030 (mix {rm('mix', 'end-2028'):.0%}, "
    f"{rm('mix', 'end-2029'):.0%}, {rm('mix', 'end-2030'):.0%}; full {rm('full', 'end-2028'):.0%}, {rm('full', 'end-2029'):.0%}, "
    f"{rm('full', 'end-2030'):.0%}). Data: export {RRUN}, array delay_china_installed; G8_data.csv, G8_derived.csv, "
    "G8_CONSISTENCY.csv."
)
alt["G8"] = (
    f"Line chart of the months China's installed AI compute lags its no-new-controls path under the FY27 NDAA package, end-2026 to "
    f"end-2030, for four reallocation states, each with an 80% band: with no reallocation the delay rises to about {f0(s8('none', 'end-2030'))} "
    f"months by end-2030, with floor reallocation to about {f0(s8('floor', 'end-2030'))}, and with mix or full reallocation to about "
    f"{f0(s8('mix', 'end-2030'))} and {f0(s8('full', 'end-2030'))}."
)

# ---------------- G9a / G9b
g9 = rd("G9a_data.csv")
q9 = lambda lab, tc="3 months fixed": g9[g9.series == f"{lab} | {tc}"][["p05", "p50", "p95"]].astype(float).iloc[0].values
cr, sq, os_, ol, us_ = (q9(k) for k in ("Full crackdown", "Licence squeeze", "Oct. 2025 package, strict", "Oct. 2025 package, leaky", "US-only ban, strict"))
no = g9[g9.x_label == "footnote"]
org = no[no.series.str.contains("origin")][["p05", "p50", "p95"]].astype(float).iloc[0].values
tw = {st: figs89.tw_residue(st) for st in ("S4_policed", "S2_policed", "S2_tolerated")}
up = lambda x, nd: f"{x * 100:.{nd}f}%"
TW = (
    "Taiwan's LFP block: the grid's one open item in these states (finding D-RS-A2-07: no Taiwan import record could be captured, so "
    f"Taiwan's block is unchanged while the other economies' blocks now rest on China's own export record). Taiwan's block is {up(tw['S4_policed'], 2)} "
    f"of the crackdown's West loss and {up(tw['S2_policed'], 1)} / {up(tw['S2_tolerated'], 1)} of the strict / leaky October-package bars "
    "(means over the runs; an upper bound for the open LFP part, because in the October states the whole graphite-anode + LFP block is "
    "counted), so no bar is marked."
)
R9 = (
    "Values are the grid's own cells rv2_<state>_<contracts>, side west, usd output_va, 2027 (GRID.csv at integration d4c87443), from the "
    "LFP237 dollar run a2-rv2-floor002-lfp237-05c8907d14ad (floor 0.02; runs_c_z10f_floor002_lfp237)."
)
cap["G9a"] = (
    f"A full Chinese crackdown would cost the West about {money(cr[1])} of value added in 2027 (5-95%: {money(cr[0])}-{money(cr[2])}, "
    f"contracts fixed for 3 months), {cr[1] / os_[1]:.0f} times the {money(os_[1])} if the October 2025 package returns strictly enforced; "
    f"a licence squeeze costs {money(sq[1])}, the leaky October package {money(ol[1])} and a strictly enforced US-only ban {money(us_[1])}. "
    "Year 1 is January-December 2027: every state's month 0 is January 2027. Contracts re-traded on day 1 cost less, contracts fixed all "
    "year more. These are named retaliation states with no registered odds; rows overlap and cannot be added. A leaky US-only ban costs $0 "
    f"on the bill-of-lading reading or {money(org[1])} ({money(org[0])}-{money(org[2])}) on the origin reading. {R9} Data: G9a_data.csv. {TW} "
    "CTS does not estimate retaliation dollar losses."
)
g9b = rd("G9b_data.csv")
b9 = lambda cc: float(g9b[(g9b.panel == "Full crackdown") & (g9b.series == cc)].p50.iloc[0])
cap["G9b"] = (
    f"A crackdown's cost falls on the US ({money(b9('US'))}), Japan ({money(b9('Japan'))}) and Korea ({money(b9('Korea'))}) in 2027; the "
    f"Netherlands ({money(b9('Netherlands'))}) and Taiwan ({money(b9('Taiwan'))}) lose far less. Value added lost in year 1 (January-December "
    "2027) by covered economy, contracts fixed for 3 months, median with 5-95% whiskers; Taiwan is not in the licence squeeze. Named "
    f"retaliation states, no registered odds. {R9} Data: G9b_data.csv. {TW} CTS does not estimate retaliation dollar losses."
)
alt["G9a"] = (
    f"A dot chart on a log dollar scale of West value added lost in 2027 under five retaliation states: a full crackdown about "
    f"{money(cr[1])}, a licence squeeze {money(sq[1])}, the October 2025 package about {money(os_[1])} strict or {money(ol[1])} leaky, and a "
    f"US-only ban about {money(us_[1])}."
)
alt["G9b"] = (
    f"Four dot charts of 2027 losses by economy under four retaliation states; in a full crackdown the US, Japan and Korea each lose "
    f"{money(min(b9('US'), b9('Japan'), b9('Korea')))}-{money(max(b9('US'), b9('Japan'), b9('Korea')))} while the Netherlands and Taiwan lose far less."
)

order = ["G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9a", "G9b"]
(O / "captions.txt").write_text("\n".join(f"{k}: {cap[k]}" for k in order) + "\n", encoding="utf-8")
(O / "alt_text.txt").write_text("\n".join(f"{k}: {alt[k]}" for k in order if k in alt) + "\n", encoding="utf-8")
pd.DataFrame([dict(state=k, tw_share_of_west_y1_mean=x) for k, x in tw.items()]).to_csv(O / "G9_TW_RESIDUE.csv", index=False)
print("wrote captions / alt_text;", {k: round(100 * x, 4) for k, x in tw.items()})
