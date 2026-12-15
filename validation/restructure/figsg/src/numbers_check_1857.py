"""cts_pack/numbers_check.csv for the pack on model build 1857fdc1. Independent re-derivation of every number in
the G1-G4, G7, G8, G9a, G9b titles, captions, alt text and data files, read straight from the npz exports, GRID.csv (integration
d4c87443), the LFP237 retaliation runs and the CTS-side rows of the earlier pack, cts_pack_2026-12-08 (verified then; the CTS side did not change). Imports
nothing from figs.py / figs236.py / g8_ndaa.py / figs89.py / captions_1857.py. Starts the CSV afresh (the earlier rows for withdrawn
figures and packages are dropped); numbers_check_g5why.py then adds the G5 rows. Shown values are parsed from the captions where a
caption states them and otherwise entered here, so a changed caption needs its row checked.
usage: numbers_check_1857.py [--allx=DIR | --draft]   (default DIR: grid-20261209-1857fdc1-all, which the pack uses; --draft checks G1 / G3 / G4 on fu less rented)"""

import csv
import hashlib
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from build_cfg import CANON, RDIR, RUN as RUN_, ALLX as ALLX_
from pipeline.paths import comms_dir, data_dir, release_dir

Q = data_dir() / "qexport"

assert Q == CANON.parent
ALLX = next(
    (Path(a.split("=", 1)[1]).expanduser() for a in sys.argv[1:] if a.startswith("--allx=")), ALLX_
)  # the pack's G1 / G3 / G4 are on the all-chips export of build_cfg's build
if "--draft" in sys.argv[1:]:
    ALLX = None
GRID = Path(__file__).resolve().parents[4] / "grid/GRID.csv"
RUNS = data_dir() / "retal_v2_runs/d438/runs_c_z10f_floor002_lfp237"
RUN9 = "a2-rv2-floor002-lfp237-05c8907d14ad"
OUT = release_dir() / "work/figsg/out1857"
PK = release_dir() / "cts_pack"
PF, WD = PK / "figures", PK / "figures/_withdrawn_2026-12-09"
CTS_TXT = comms_dir() / "to_mini/ct_style/cts_netassessment_text.txt"
NC = PK / "numbers_check.csv"
PKG, M23, NNC = "ndaa_fy27_final+retal_tc", "match_ndaa10323+retal_tc", "baseline"
rows = []


def add(file, loc, shown, mine, src, ok):
    """Append one check row (PASS / FAIL)."""
    rows.append(dict(file=file, location=loc, shown_value=shown, rederived_value=mine, source=src, result="PASS" if ok else "FAIL"))


_c = {}


def L(root, combo, key):
    """Per-draw array key of combo in an export, seeds 1-5 stacked (cached)."""
    k = (str(root), combo, key)
    if k not in _c:
        _c[k] = np.concatenate([np.load(root / combo / f"s{s}.npz")[key] for s in range(1, 6)]).astype(float)
    return _c[k]


lv = lambda c: "baseline" if c == NNC else "shocked"
COL = {"end-2026": 0, "end-2027": 4, "end-2028": 8, "end-2029": 12, "end-2030": 16}  # 17-column arrays (end-2026 + 16 quarters)
pct = lambda a, p: float(np.percentile(a, p))
QL = ["end-2026"] + ["end-" + q for q in __import__("json").load(open(CANON / "manifest.json"))["quarter_labels"]]


def dcol(date):
    """Column index of a quarter label."""
    return COL[date] if date in COL else QL.index(date)


f1, f0 = (lambda x: f"{x:.1f}"), (lambda x: f"{x:.0f}")
caps = {l.split(":", 1)[0]: l.split(": ", 1)[1] for l in (OUT / "captions.txt").read_text(encoding="utf-8").splitlines() if l[:1] == "G"}
alts = {l.split(":", 1)[0]: l.split(": ", 1)[1] for l in (OUT / "alt_text.txt").read_text(encoding="utf-8").splitlines() if l[:1] == "G"}


def incap(fig, s, loc=None, file="captions.txt"):
    """Check that a caption or alt text states s."""
    t = caps if file == "captions.txt" else alts
    add(file, loc or f'{fig} states "{s}"', s, "found" if s in t[fig] else "not found", f"{file} {fig}", s in t[fig])


def china(c, root=None):
    """DRAFT basis (no all-chips export): installed total less rented abroad; all-chips: total less rented abroad less compliant."""
    r = root or CANON
    x = L(r, c, f"china_installed_total_{lv(c)}") - L(r, c, f"china_installed_rented_abroad_{lv(c)}")
    return x - L(r, c, f"china_installed_compliant_{lv(c)}") if root is not None else x


def us(c, root=None):
    """US installed per draw: end-2026 then the core's quarter-ends."""
    r = root or CANON
    return np.concatenate([L(r, c, "us_installed_end2026_baseline")[:, None], L(r, c, f"us_installed_{lv(c)}")], axis=1)


def cmp_data(fig, df, series_pred, getter, key_cols=("combo", "date"), stats=("p10", "p50", "p90"), tol=1e-9, src=""):
    """Every row of a data file whose series matches: its stats equal the percentiles re-derived here."""
    sub = df[series_pred(df)]
    bad = 0
    for _, r in sub.iterrows():
        a = getter(r)
        if a is None:
            continue
        for s in stats:
            if abs(pct(a, int(s[1:])) - float(r[s])) > tol * max(1, abs(float(r[s]))):
                bad += 1
    add(
        f"{fig}_data.csv",
        f"{fig} model rows ({len(sub)} rows x {len(stats)} stats) = my percentiles",
        "all",
        f"{bad} mismatches",
        src,
        bad == 0 and len(sub) > 0,
    )


def same_cts(fig, series_pred):
    """CTS-side rows: identical to the earlier pack's verified rows (the CTS side did not change)."""
    new, old = pd.read_csv(OUT / f"{fig}_data.csv"), pd.read_csv(WD / f"{fig}_data.csv")
    a, b = new[series_pred(new)], old[series_pred(old)]
    k = [c for c in ("series", "combo", "date") if c in a.columns]
    m = a.merge(b, on=k, suffixes=("", "_old"))
    num = [c for c in ("p05", "p10", "p50", "p90", "p95") if c in a.columns]
    d = max((np.nanmax(np.abs(m[c].astype(float) - m[c + "_old"].astype(float))) for c in num if m[c].notna().any()), default=0.0)
    add(
        f"{fig}_data.csv",
        f"{fig} CTS-side rows = 8 Dec pack (verified then)",
        f"{len(a)} rows",
        f"{len(m)} matched, max diff {d:.3g}",
        f"_withdrawn_2026-12-09/{fig}_data.csv",
        len(m) == len(a) == len(b) and len(a) > 0 and d < 1e-9,
    )


draft = ALLX is None
base = "DRAFT (fu less rented abroad)" if draft else "all chips (CTS scope)"
R = ALLX
# ================= G1
g1 = pd.read_csv(OUT / "G1_data.csv")
pl = g1[g1.series.str.startswith("China installed") & g1.series.str.endswith("(plotted)")]
cmp_data(
    "G1",
    g1,
    lambda d: d.series.isin(pl.series.unique()),
    lambda r: china(r.combo, R)[:, dcol(r.date)],
    src=f"{CANON.name} china_installed_total - rented_abroad" + ("" if draft else " - compliant (all-chips export)"),
)
e30 = {c: float(np.median(china(c, R)[:, 16])) for c in (NNC, M23, PKG)}
cut = {c: 1 - e30[c] / e30[NNC] for c in e30}
t1 = (OUT / "G1.svg").read_text(encoding="utf-8")
add("G1.png", "title 'cuts China's AI compute by about N%'", f"{cut[PKG]:.0%}", f"{cut[PKG]:.4f}", "median paths end-2030", f"by about {cut[PKG]:.0%}" in t1)
for c, lab in ((NNC, "no new controls"), (M23, "Sec. 10323"), (PKG, "the package")):
    add("G1.png / captions.txt", f"G1 end-2030 median, {lab}", f"{f0(e30[c])}M", f"{e30[c]:.3f}", base, f"{f0(e30[c])}M" in caps["G1"])
for c in (M23, PKG):
    incap("G1", f"({cut[c]:.0%} less;")
ch = china(PKG, R)[:, 16] if R is not None else None
for c, lab in ((NNC, "no new controls"), (PKG, "the package")):  # G1's 80% bands (both lines carry one)
    x = china(c, R)[:, 16]
    incap("G1", f"{f0(pct(x, 10))}-{f0(pct(x, 90))}M", f"G1 end-2030 80% band, {lab}")
add(
    "G1.png",
    "exactly two lines (no new controls, FY27 NDAA package); Sec. 10323 not drawn; log y 2-200",
    "2 lines",
    "Sec. 10323 label " + ("absent" if "Sec. 10323" not in t1 else "present") + ", 'log' in subtitle " + str("(log)" in t1),
    "G1.svg",
    "Sec. 10323" not in t1 and "(log)" in t1,
)
add(
    "G1.png",
    "DRAFT basis labelled on the figure while the all-chips export is pending",
    "DRAFT" if draft else "all chips",
    "found" if (("DRAFT" in t1) == draft) else "not found",
    "G1.svg",
    ("DRAFT" in t1) == draft,
)
same_cts("G1", lambda d: d.series.str.startswith("CTS installed in China"))
ctsg = g1[g1.series.str.startswith("CTS installed in China") & (g1.date == "end-2030")].set_index("combo").p50
for sc in ("No new controls", "Targeted controls", "Comprehensive controls"):
    incap("G1", f"{f0(ctsg[sc])}M", f"G1 CTS {sc} end-2030 {f0(ctsg[sc])}M")
# ================= G2
g2 = pd.read_csv(OUT / "G2_data.csv")
dch = lambda c: np.nan_to_num(L(CANON, c, "delay_china_installed"), nan=0.0)


dg2 = dch  # G2 reads the model's own exported delay (D-RS-LAGFIX-02 at the source)
cmp_data(
    "G2",
    g2,
    lambda d: d.series.str.startswith("China alone"),
    lambda r: dg2(r.combo)[:, COL[r.date]] if r.date in COL else None,
    src=f"{CANON.name} delay_china_installed (NaN = 0)",
)
a = dg2(PKG)[:, 16]
add(
    "G2.png / captions.txt",
    "G2 package end-2030 median (80% band)",
    f"{f1(np.median(a))} ({f1(pct(a, 10))}-{f1(pct(a, 90))})",
    f"{np.median(a):.4f} ({pct(a, 10):.4f}-{pct(a, 90):.4f})",
    "delay_china_installed col end-2030",
    f"{f1(np.median(a))} months (80% band {f1(pct(a, 10))}-{f1(pct(a, 90))})" in caps["G2"],
)
incap("G2", f"back {f0(np.median(a))} months by end-2030")
incap("G2", f"{f1(np.median(dg2(M23)[:, 16]))} months at end-2030", "G2 Sec. 10323 alone at end-2030")
g = pd.read_csv(GRID, low_memory=False)
for e in ("ndaa_fy27_final", "match_ndaa10323"):
    x, y = g[(g.combo == e) & (g.side == "china")], g[(g.combo == e + "+retal_tc") & (g.side == "china")]
    k = ["axis", "level", "line", "country", "sector", "firm", "horizon"]
    m = x.merge(y, on=k, suffixes=("_a", "_b"))
    d = max(float(np.nanmax(np.abs(m[c + "_a"].astype(float) - m[c + "_b"].astype(float)))) for c in ("p05", "p50", "p95"))
    add(
        "captions.txt",
        f"G2 retaliation leaves China's cells unchanged: {e}",
        "0 difference over 338 cells",
        f"{len(m)} cells, max diff {d}",
        "GRID.csv (integration d4c87443)",
        len(m) == 338 and d == 0,
    )
incap("G2", "0 difference over 338 cells")
same_cts("G2", lambda d: d.series.str.startswith("CTS-derived"))
ct2 = g2[g2.series.str.startswith("CTS-derived") & (g2.date == "end-2030")].set_index("combo").p50
incap("G2", f"{f0(ct2['Targeted controls'])} months for targeted and {f0(ct2['Comprehensive controls'])} for comprehensive")
incap("G2", f"about {f0(np.median(a))} months by end-2030", file="alt_text.txt")
# ================= G3
g3 = pd.read_csv(OUT / "G3_data.csv")
mult = lambda c: us(c, R) / china(c, R)[:, :17]
cmp_data("G3", g3, lambda d: d.series.str.startswith("ours"), lambda r: mult(r.combo)[:, COL[r.date]] if r.date in COL else None, src="per-draw US / China")
for c, d_ in ((NNC, "end-2026"), (NNC, "end-2030"), (PKG, "end-2030")):
    v = mult(c)[:, COL[d_]]
    incap("G3", f"{f0(np.median(v))}×", f"G3 {c} {d_} median multiple {np.median(v):.3f}")
    if d_ == "end-2030":
        incap("G3", f"{f1(pct(v, 10))}-{f1(pct(v, 90))}", f"G3 {c} end-2030 80% band")
same_cts("G3", lambda d: d.series.str.startswith("CTS"))
# ================= G4 (years behind; own implementation)
T = CTS_TXT.read_text(encoding="utf-8").split("\n")


def hist(table):
    """CTS's US history (median, p10, p90) from one table of the CTS text."""
    i = next(k for k, l in enumerate(T) if l.startswith(table + ":"))
    for l in T[i : i + 12]:
        m_ = re.match(r"^\s*United States\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s", l)
        if m_:
            return float(m_.group(2).replace(",", ""))


USH = np.array([hist(t) for t in ("Table A14", "Table A11", "Table A8")]) * 2.52653 / 1e6


def years_behind(c, col):
    """Per draw: years the US was ahead of China's level at column col (own implementation)."""
    ch, u = china(c, R)[:, col], us(c, R)
    dates = np.concatenate([[2024.0, 2025.0, 2026.0], 2027.0 + 0.25 * np.arange(17)])
    path = np.concatenate([np.tile(USH, (len(ch), 1)), u], axis=1)
    t, k = 2027.0 + 0.25 * col, 3 + col + 1
    P, D, lc = np.log(path[:, :k]), dates[:k], np.log(ch)
    lag = np.full(len(ch), np.inf)
    for i in range(len(ch)):
        if lc[i] >= P[i, -1]:
            lag[i] = 0
            continue
        if lc[i] < P[i, 0]:
            continue
        j = np.argmax(P[i] > lc[i])
        f = (lc[i] - P[i, j - 1]) / (P[i, j] - P[i, j - 1]) if P[i, j] > P[i, j - 1] else 1.0
        lag[i] = t - (D[j - 1] + f * (D[j] - D[j - 1]))
    return lag


g4 = pd.read_csv(OUT / "G4_data.csv")
nr = lambda a, p: float(np.sort(a)[min(int(np.floor(p / 100 * (len(a) - 1) + 0.5)), len(a) - 1)])  # nearest rank (0-based, round half up)
yb = {(c, d_): years_behind(c, COL[d_]) for c in (NNC, PKG) for d_ in ("end-2026", "end-2030")}
bad = 0
for (c, d_), v in yb.items():
    r = g4[(g4.combo == c) & (g4.date == d_) & g4.series.str.startswith("years behind")].iloc[0]
    for s in ("p10", "p50", "p90"):
        bad += abs(nr(v, int(s[1:])) - float(r[s])) > 1e-6  # data file written to ~7 significant figures
add(
    "G4_data.csv",
    "G4 years behind, nnc / package at end-2026 / end-2030 (p10/p50/p90, nearest rank)",
    "12 values",
    f"{bad} mismatches",
    "own years-behind on the export + CTS US history (Tables A14/A11/A8)",
    bad == 0,
)
incap("G4", f"from {f1(nr(yb[NNC, 'end-2026'], 50))} years behind")
incap("G4", f"to {f1(nr(yb[NNC, 'end-2030'], 50))} at end-2030")
incap("G4", f"adds {f1(nr(yb[PKG, 'end-2030'], 50) - nr(yb[NNC, 'end-2030'], 50))} years ({f1(nr(yb[PKG, 'end-2030'], 50))}")
same_cts("G4", lambda d: d.series.str.startswith("CTS"))
# ================= G7
g7n, g7o = pd.read_csv(OUT / "G7_data.csv"), pd.read_csv(WD / "G7_data.csv")
num = [c for c in g7n.columns if c in ("p05", "p10", "p50", "p90", "p95")]
d = float(np.nanmax(np.abs(g7n[num].to_numpy(float) - g7o[num].to_numpy(float))))
add("G7_data.csv", "G7 values identical to the 8 Dec pack", "identical", f"max diff {d}", "_withdrawn_2026-12-09/G7_data.csv", d == 0)
u = us(NNC)
for lab, col, s in (("end-2026", 0, "38M"), ("end-2027", 4, "104M"), ("end-2030", 16, "513M")):
    add(
        "captions.txt",
        f"G7 US installed {lab} median",
        s,
        f"{np.median(u[:, col]):.3f}",
        f"{CANON.name} baseline us_installed",
        f"{np.median(u[:, col]):.0f}M" == s,
    )
incap("G7", "29-49", "G7 80% band 29-49 at end-2026")
add(
    "captions.txt",
    "G7 80% band end-2026",
    "29-49",
    f"{pct(u[:, 0], 10):.2f}-{pct(u[:, 0], 90):.2f}",
    "us_installed_end2026_baseline",
    f"{pct(u[:, 0], 10):.0f}-{pct(u[:, 0], 90):.0f}" == "29-49",
)
incap("G7", RUN_)
# ================= G8
g8 = pd.read_csv(OUT / "G8_data.csv")
rd = lambda st: np.nan_to_num(L(RDIR, f"{PKG}+realloc_{st}", "delay_china_installed"), nan=0.0)
cmp_data(
    "G8",
    g8,
    lambda d: d.series.str.startswith("China alone, reallocation"),
    lambda r: rd(r.series.rsplit(" ", 1)[1])[:, COL[r.date]] if r.date in COL else None,
    src=f"{RDIR.name} delay_china_installed",
)
nn = rd("none")
gn = np.nan_to_num(L(RDIR, f"{PKG}+realloc_none", "delay_china_installed"), nan=0.0)
add(
    "G8_CONSISTENCY.csv",
    "realloc none's grid delay = canonical package export's, every draw",
    "identical",
    f"max diff {np.max(np.abs(gn - dch(PKG)))}",
    f"{RDIR.name} vs {CANON.name}",
    np.max(np.abs(gn - dch(PKG))) == 0,
)
for st in ("none", "floor", "mix", "full"):
    v = rd(st)[:, 16]
    s = f"{f1(np.median(v))} ({f1(pct(v, 10))}-{f1(pct(v, 90))})" if st != "none" else f"{f1(np.median(v))} months (80% band {f1(pct(v, 10))}-{f1(pct(v, 90))})"
    incap("G8", s, f"G8 {st} end-2030 median (80% band)")
for st in ("floor", "mix", "full"):
    sh = [1 - np.median(rd(st)[:, COL[d_]]) / np.median(nn[:, COL[d_]]) for d_ in ("end-2028", "end-2029", "end-2030")]
    shown = ", ".join(f"{x:.0%}" for x in sh)
    add(
        "captions.txt",
        f"G8 share of the no-reallocation median delay removed by {st} (2028/29/30)",
        shown,
        ", ".join(f"{x:.4f}" for x in sh),
        "1 - median ratio",
        (f"{sh[0]:.0%}, {sh[1]:.0%} and {sh[2]:.0%}" in caps["G8"]) if st == "floor" else (f"{st} {sh[0]:.0%}, {sh[1]:.0%}, {sh[2]:.0%}" in caps["G8"]),
    )
cons = pd.read_csv(OUT / "G8_CONSISTENCY.csv")
add(
    "G8_CONSISTENCY.csv",
    "every consistency row ok",
    "all ok",
    f"{len(cons)} rows; {(cons.iloc[:, -1].astype(str).str.lower().str.startswith(('ok', 'true', 'pass'))).sum()} ok",
    "G8_CONSISTENCY.csv",
    bool(cons.iloc[:, -1].astype(str).str.lower().str.startswith(("ok", "true", "pass")).all()),
)
# ================= G9a / G9b
gw = g[(g.side == "west") & (g.axis == "usd") & (g.line == "output_va") & (g.horizon.astype(str) == "2027")]
cell = lambda combo, ctry=None: gw[(gw.combo == combo) & (gw.country.isna() if ctry is None else gw.country == ctry) & gw.sector.isna()].iloc[0]
g9 = pd.read_csv(OUT / "G9a_data.csv")
bad = 0
for _, r in g9.iterrows():
    combo = re.search(r"(rv2_\S+)", r.source).group(1)
    c_ = cell(combo)
    bad += any(abs(float(c_[s]) - float(r[s])) > 1e-6 for s in ("p05", "p50", "p95")) or c_.run_id != RUN9
add("G9a_data.csv", f"G9a {len(g9)} rows = GRID rv2 cells (p05/p50/p95) of run {RUN9}", "all", f"{bad} mismatches", "GRID.csv", bad == 0)
money = lambda v: (f"${v / 1000:.3g}bn" if v >= 1000 else f"${v:.3g}M").replace("$2.07e+04", "")
sig = lambda v: f"${v / 1000:.1f}bn" if v >= 1000 else f"${v:.0f}M"  # the pack's dollar format: 1 decimal in $bn, whole $M
cr, osr, olk, sq, uo = (cell(f"rv2_{s}_Tc3") for s in ("S4_policed", "S2_policed", "S2_tolerated", "S0q_squeezed", "C0_S4_policed_relabel_ev"))
for lab, c_ in (("crackdown", cr), ("Oct strict", osr), ("Oct leaky", olk), ("licence squeeze", sq), ("US-only strict", uo)):
    s = sig(float(c_.p50)).replace("$20.7bn", "$20.7bn")
    add(
        "captions.txt",
        f"G9a {lab} median ($bn 1 dp / whole $M)",
        s,
        f"{float(c_.p50):.3f}",
        f"GRID {c_.combo}",
        s in caps["G9a"] or s.replace(".0bn", "bn") in caps["G9a"],
    )
ratio = float(cr.p50) / float(osr.p50)
incap("G9a", f"{ratio:.0f} times the", f"G9a crackdown / Oct strict = {ratio:.2f}")
add("captions.txt", "G9a crackdown / Oct strict ratio, replaces 8 Dec's 32x text", "21", f"{ratio:.3f}", "GRID medians", f"{ratio:.0f}" == "21")
org = cell("rv2_C0_S1_tolerated_origin_Tc3")
incap("G9a", f"{sig(float(org.p50))} ({sig(float(org.p05))}-{sig(float(org.p95))}) on the origin reading")
add(
    "G9a_data.csv",
    "leaky US-only ban, bill-of-lading reading = $0",
    "$0",
    f"{float(cell('rv2_C0_S1_tolerated_Tc3').p95)}",
    "GRID p95",
    float(cell("rv2_C0_S1_tolerated_Tc3").p95) == 0,
)
for ct, nm in (("US", "US"), ("JP", "Japan"), ("KR", "Korea"), ("NL", "Netherlands"), ("TW", "Taiwan")):
    v = float(cell("rv2_S4_policed_Tc3", ct).p50)
    incap("G9b", f"{nm} ({sig(v)})", f"G9b crackdown {nm} {v:.2f}")
g9b = pd.read_csv(OUT / "G9b_data.csv")
bad = 0
for _, r in g9b.iterrows():
    m_ = re.search(r"(rv2_\S+) west usd output_va (\w\w) 2027", str(r.source))
    if m_:
        c_ = cell(m_.group(1), m_.group(2))
        bad += any(abs(float(c_[s]) - float(r[s])) > 1e-6 for s in ("p05", "p50", "p95"))
add("G9b_data.csv", f"G9b {len(g9b)} rows = GRID rv2 country cells", "all", f"{bad} mismatches", "GRID.csv", bad == 0)
# TW residue: numerator from the runs, denominator the GRID mean (figs89 uses the grid part file)
BLOCK = {"S4_policed": "ann58_hd_lfp", "S2_policed": "ann58_anode_lfp", "S2_tolerated": "ann58_anode_lfp"}
tw, whole = {}, {}
for st, inp in BLOCK.items():
    tv, wv = [], []
    for s in range(1, 6):
        d_ = pd.read_csv(RUNS / f"seed{s}" / st / "V2_LOSSES_LINESUB-sub.csv")
        d_ = d_[(d_.input == inp) & (d_.variant == "Tc3") & (d_.line == "headline_va_musd") & (d_.window == "year_1")]
        tv.append(float(d_[d_.country == "TW"]["mean"].sum()))
        wv.append(float(d_[d_.country != "ALL"]["mean"].sum()))
    den = float(cell(f"rv2_{st}_Tc3")["mean"])
    tw[st], whole[st] = np.mean(tv) / den, np.mean(wv) / den
    add(
        "G9_TW_RESIDUE.csv",
        f"G9 TW block share {st} ({inp})",
        f"{tw[st]:.4%}",
        f"{np.mean(tv):.3f} / {den:,.1f}",
        f"{RUNS.name}/seed1-5/{st} TW rows / GRID mean",
        abs(tw[st] - float(pd.read_csv(OUT / "G9_TW_RESIDUE.csv").set_index("state").loc[st].iloc[0])) < 1e-6,
    )
for k in ("G9a", "G9b"):
    for st, shown in (("S4_policed", "0.04%"), ("S2_policed", "2.4%"), ("S2_tolerated", "3.2%")):
        nd = 2 if st == "S4_policed" else 1
        r_ = f"{tw[st] * 100:.{nd}f}%"
        add("captions.txt", f"{k} TW residue footnote {st} '{shown}' (rounded)", shown, f"{tw[st]:.5%} -> {r_}", "rows above", r_ == shown and shown in caps[k])
    incap(k, "an upper bound", f"{k} footnote: upper bound, whole anode + LFP block counted")
    incap(k, "D-RS-A2-07", f"{k} footnote cites D-RS-A2-07")
    for old in ("32-fold", "0.16%", "44-49%", "Why provisional", "PROVISIONAL", "hatched"):
        add(
            "captions.txt / alt_text.txt",
            f"{k} 8 Dec text gone: '{old}'",
            "absent",
            "present" if (old in caps[k] or old in alts[k]) else "absent",
            "captions / alt_text",
            old not in caps[k] and old not in alts[k],
        )
add(
    "G9",
    "whole anode + LFP block share (context for the upper bound)",
    "not shown",
    ", ".join(f"{st} {whole[st]:.2%}" for st in BLOCK),
    "runs / GRID mean",
    True,
)
src89 = (release_dir() / "work/figsg/src/figs89.py").read_text()
add(
    "G9a.png / G9b.png",
    "no hatching, no PROVISIONAL marks",
    "none",
    "HATCHED = {}" if "HATCHED = {}" in src89 else "hatched",
    "src/figs89.py",
    "HATCHED = {}" in src89 and "PROVISIONAL (grid status)" not in src89,
)
for fn in ("G9a.svg", "G9b.svg"):
    t = (OUT / fn).read_text(encoding="utf-8")
    add(
        fn,
        "rendered figure has no 'PROVISIONAL' / 'provisional' text",
        "absent",
        "present" if "rovisional" in t or "PROVISIONAL" in t else "absent",
        fn,
        "rovisional" not in t and "PROVISIONAL" not in t,
    )
# ================= G5 (figure unchanged; the earlier pack's rows carried, plus this build's check)
OLD8 = PK / "_withdrawn_2026-12-09/numbers_check_2026-12-08.csv"
P8 = comms_dir() / "to_main/cts_pack_2026-12-08/figures"
for fn in ("G5.png", "G5.svg", "G5_data.csv"):
    a_, b_ = (hashlib.sha256((dd / fn).read_bytes()).hexdigest() for dd in (PF, P8))
    add(fn, "G5 file unchanged from the 8 Dec pack", b_[:12], a_[:12], "sha256 vs to_main/cts_pack_2026-12-08", a_ == b_)
old8 = [
    r
    for r in csv.DictReader(open(OLD8))
    if r["file"].startswith("G5") or (r["file"].startswith(("captions.txt", "alt_text.txt")) and r["location"].startswith("G5"))
]
for r in old8:
    r["source"] = r["source"] + " [8 Dec check, carried: G5 unchanged]"
    if r["file"].startswith("captions.txt") and r["shown_value"] and r["location"].startswith('G5 "'):
        r["result"] = r["result"] if r["shown_value"] in caps["G5"] else "FAIL"
rows.extend(old8)
add(
    "numbers_check.csv",
    "G5: 8 Dec rows carried",
    f"{len(old8)} rows",
    f"{sum(r['result'] == 'PASS' for r in old8)} PASS",
    str(OLD8.name),
    len(old8) > 0 and all(r["result"] == "PASS" for r in old8),
)
bc = pd.read_csv(OUT / "G5_BUILD_CHECK.csv").set_index("array")
for k in ("china_added_q_total_baseline", "cts_china_added_all_baseline", "us_installed_baseline"):
    a_ = np.concatenate([np.load(Q / "grid-20261208-f247787f-qx/baseline" / f"s{s_}.npz")[k] for s_ in range(1, 6)]).astype(float)
    b_ = L(CANON, NNC, k)
    add(
        "G5_BUILD_CHECK.csv",
        f"G5 caption: {k} identical, 8 Dec vs this build",
        "identical",
        f"max diff {np.max(np.abs(a_ - b_))}",
        "npz exports",
        np.max(np.abs(a_ - b_)) == 0,
    )
mx = max(float(bc.loc[k, "max_rel_diff"]) for k in bc.index if k.startswith("china_installed"))
add("G5_BUILD_CHECK.csv", "G5 caption: China's installed stocks move by at most 1.3% in any draw", "1.3%", f"{mx:.4%}", "G5_BUILD_CHECK.csv", mx <= 0.013)
incap("G5", "at most 1.3% in any draw")
# ================= pack-wide
for fn in sorted(p.name for p in OUT.iterdir() if p.suffix in (".png", ".svg", ".csv", ".txt") and (PF / p.name).exists()):
    a_, b_ = (hashlib.sha256((dd / fn).read_bytes()).hexdigest() for dd in (PF, OUT))
    add(fn, "cts_pack/figures copy = work/figsg/out1857 copy", a_[:12], b_[:12], "sha256", a_ == b_)
for fn in ("G1.svg", "G2.svg", "G3.svg", "G4.svg", "G7.svg", "G8.svg", "G9a.svg", "G9b.svg"):
    t = (PF / fn).read_text(encoding="utf-8")
    add(fn, "no watermark (CTS pack rule)", "absent", "present" if "watermark" in t.lower() else "absent", fn, "watermark" not in t.lower())
pat = r"(\b6040\b|SA ?6691|S\.? ?4281|§ ?6040|s4281|ndaa6040)"
hits = subprocess.run(["grep", "-rlE", pat, str(PK), "--exclude=inventory.csv", "--exclude=numbers_check.csv"], capture_output=True, text=True).stdout.split()
hits = [h for h in hits if "/_withdrawn_" not in h]
add(
    "cts_pack/*",
    "no 6040 / SA 6691 / S.4281 / §6040 outside _withdrawn_* (inventory.csv and this file excluded: repo file names, hashes)",
    "0 files",
    f"{len(hits)} files: {', '.join(Path(h).name for h in hits)}",
    f"grep -rlE '{pat}'",
    not hits,
)
inc = (OUT / "captions.txt").read_text(encoding="utf-8") + (OUT / "alt_text.txt").read_text(encoding="utf-8")
add(
    "captions.txt / alt_text.txt",
    "labels: 'FY27 NDAA package' / 'FY27 NDAA Sec. 10323'",
    "present",
    str("FY27 NDAA package" in inc and "FY27 NDAA Sec. 10323" in inc),
    "captions / alt text",
    "FY27 NDAA package" in inc and "FY27 NDAA Sec. 10323" in inc,
)

with open(NC, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["file", "location", "shown_value", "rederived_value", "source", "result"])
    w.writeheader()
    w.writerows(rows)
nf = [r for r in rows if r["result"] != "PASS"]
print(f"{len(rows)} rows, {len(nf)} FAIL ({'DRAFT basis' if draft else 'all-chips'} for G1/G3/G4)")
for r in nf:
    print("FAIL", r["file"], "|", r["location"], "|", r["shown_value"], "|", r["rederived_value"])
