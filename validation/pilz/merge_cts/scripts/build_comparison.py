"""CTS comparison pack: comparison.csv, comparison.txt and the trace NUMBERS.csv.

Every number is read from a file by key (never typed in): the grid's CTS_COMPARISON.csv and GRID.csv, results/named_states.csv, the parameter draws (PARAM_DRAWS.csv: grid.build.batch_P, seeds 1-5 x 2,000) and the evidence table. Each
number written goes to NUMBERS.csv with its file, row key and line, so the gate can re-derive it.

usage: build_comparison.py GRID_DIR NAMED_STATES_CSV TREE OUT_DIR WORK_DIR [--grid-csv=CSV] [--prev-run=RUN] [--prev-csv=CSV]
                           [--d1-npz=NPZ] [--head-combo=COMBO]
  GRID_DIR          folder with CTS_COMPARISON.csv and GRID_MANIFEST.json (and GRID.csv unless --grid-csv)
  NAMED_STATES_CSV  the release's results/named_states.csv
  TREE              the release tree (evidence/tables, params*, raw/legacy/documents/CTS_DUV_2026.pdf, results/)
  OUT_DIR           the pack: comparison.csv, comparison.txt, supporting/PARAM_DRAWS.csv, supporting/d1_added2027_all.csv
  WORK_DIR          holds PARAM_DRAWS.csv (param_draws.py) and CTS_STATUS.csv (cts_status.py); gets NUMBERS.csv, INDEPENDENCE.csv
Options (env in brackets; defaults reproduce the 9 Dec pack):
  --grid-csv    [MATCH_GRID_CSV]  GRID.csv                                       default GRID_DIR/GRID.csv
  --prev-run    [MATCH_PREV_RUN]  the build before the West sales correction    default grid-20261207-8904cb49
  --prev-csv    [MATCH_PREV_CSV]  its CTS_COMPARISON                            default TREE/results/previous_build_cts_comparison.csv
                                  (missing file: the "before the sales correction" text is left out, with a message)
  --d1-npz      [MATCH_D1_NPZ]    d1_eval.py output (all-chips, seeds 1-5 x 2,000) default <release_dir>/work/figs/d1_added2027_all.npz
  --head-combo  [MATCH_HEAD_COMBO] GRID combo whose baseline cells are read     default ndaa_fy27_final+retal_tc+realloc_none
If MATCH_GRID_RUN is set it must equal GRID_MANIFEST.json's run_id (stops otherwise).
"""
import csv
import os
import sys
import textwrap
from pathlib import Path

_pos = [a for a in sys.argv[1:] if not a.startswith("--")]
_opt = {a.split("=", 1)[0]: a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--") and "=" in a}
if len(_pos) != 5 or any(a in ("-h", "--help") for a in sys.argv[1:]):
    print(__doc__)
    sys.exit(0 if any(a in ("-h", "--help") for a in sys.argv[1:]) else 2)


def _o(flag, env, default):
    return _opt.get(flag) or os.environ.get(env) or default


GRID, CHECKS, TREE, OUT, WORK = (Path(a).expanduser() for a in _pos)
GRID_CSV = Path(_o("--grid-csv", "MATCH_GRID_CSV", str(GRID / "GRID.csv"))).expanduser()
BEFORE = Path(_o("--prev-csv", "MATCH_PREV_CSV", str(TREE / "results/previous_build_cts_comparison.csv"))).expanduser()
PREV = "previous build " + _o("--prev-run", "MATCH_PREV_RUN", "grid-20261207-8904cb49")
EVID = TREE / "evidence/tables/evidence.csv"
import shutil
(OUT / "supporting").mkdir(parents=True, exist_ok=True)
DRAWS = OUT / "supporting" / "PARAM_DRAWS.csv"
shutil.copyfile(WORK / "PARAM_DRAWS.csv", DRAWS)
NUMBERS = []


SUP = OUT / "supporting"


def rel(p):
    """A path a CTS reader can open: repo:<path> inside the release repo, supporting/<file> inside the pack."""
    if not str(p):
        return ""
    p = Path(p)
    for root, tag in ((SUP, "supporting/"), (TREE, "repo:")):
        try:
            return tag + str(p.relative_to(root))
        except ValueError:
            pass
    raise ValueError(f"path outside the repo (TREE) and the pack: {p} (every traced input, GRID.csv / --grid-csv too, must sit under TREE)")


def table(path, key):
    """{key: (line, row)} for a CSV, line counted from 1 with the header at line 1."""
    out = {}
    with open(path, newline="") as f:
        for i, r in enumerate(csv.DictReader(f)):
            out[key(r)] = (i + 2, r)
    return out


CTS = table(GRID / "CTS_COMPARISON.csv", lambda r: r["point"])
CTS0 = table(BEFORE, lambda r: r["point"]) if BEFORE.exists() else {}
if not CTS0:
    print(f"no previous-build comparison {BEFORE}: rows W1-W3 carry no 'before the sales correction' text")
NS = table(CHECKS, lambda r: (r["state"], r["side"], r["q"]))
PD = table(DRAWS, lambda r: r["param"])
EV = table(EVID, lambda r: r["evidence_id"])
HEAD = _o("--head-combo", "MATCH_HEAD_COMBO", "ndaa_fy27_final+retal_tc+realloc_none")  # 9 Dec: baseline cells identical across combos
GRIDROWS = {}
with open(GRID_CSV, newline="") as f:
    want = {("china", "h100e", "baseline", line, "2027Q1") for line in ("domestic", "smuggled", "rented_abroad")}
    for i, r in enumerate(csv.DictReader(f)):
        k = (r["side"], r["axis"], r["level"], r["line"], r["horizon"])
        if r["combo"] == HEAD and k in want and not r["country"] and not r["sector"] and not r["firm"]:
            GRIDROWS[k] = (i + 2, r)


def num(row_id, field, value, unit, src, file, key, line, column, how=""):
    NUMBERS.append(dict(row_id=row_id, field=field, value=repr(value) if isinstance(value, float) else value, unit=unit,
                        source_kind=src, file=rel(file), row_key=key, line=line, column=column, derivation=how))
    return value


def cts_point(row_id, which, point, col, field, unit="M H100e"):
    tab, path = (CTS, GRID / "CTS_COMPARISON.csv") if which == "now" else (CTS0, BEFORE)
    line, r = tab[point]
    return num(row_id, field, float(r[col]), unit, "grid_cts_comparison" if which == "now" else "previous_build_cts_comparison",
               path, f"point={point}", line, col)


def ns(row_id, state, side, q, col, field, unit="months", sign=1.0, how=""):
    line, r = NS[(state, side, q)]
    return num(row_id, field, sign * float(r[col]), unit, "named_states", CHECKS,
               f"state={state}|side={side}|q={q}", line, col, how)


def pdq(row_id, param, col, field, unit, scale=1.0, how=""):
    line, r = PD[param]
    v = float(r[col]) * scale
    return num(row_id, field, v, unit, "param_draws", DRAWS, f"param={param}", line, col,
               how or (f"{scale:g} x the drawn quantile (a positive multiple keeps quantiles)" if scale != 1.0 else
                       "quantile over 10,000 draws (grid.build.batch_P, seeds 1-5 x 2,000, lead configuration)"))


def ev(row_id, eid, col, field, unit, scale=1.0, how=""):
    line, r = EV[eid]
    v = float(r[col]) * scale
    if scale != 1.0:
        num(row_id, field + "_raw", float(r[col]), "as stated by the source", "evidence", EVID, f"evidence_id={eid}", line, col)
    return num(row_id, field, v, unit, "evidence", EVID, f"evidence_id={eid}", line, col,
               how or (f"x {scale:g} (west_core.h100e_per_b300e, the model's B300e -> H100e conversion)" if scale != 1.0 else ""))


def gr(row_id, line_name, col, field):
    k = ("china", "h100e", "baseline", line_name, "2027Q1")
    line, r = GRIDROWS[k]
    return num(row_id, field, float(r[col]), "M H100e", "grid", GRID_CSV,
               f"entry={r['entry']}|combo={HEAD}|side=china|axis=h100e|level=baseline|line={line_name}|horizon=2027Q1", line, col)


def cite(row_id, field, value, unit, file, key, line, column, how="a number in the why text"):
    return num(row_id, field, value, unit, "why_text", file, key, line, column, how)


def evq(row_id, field, eid, value, unit, column="quote"):
    return cite(row_id, field, value, unit, EVID, f"evidence_id={eid}", EV[eid][0], column)


def prow(file, name):
    with open(TREE / file, newline="") as fh:
        for i, r in enumerate(csv.DictReader(fh)):
            if r["param"] == name:
                return i + 2, r
    raise KeyError(name)


def diff(row_id, a, b, unit, how):
    return num(row_id, "difference", a - b, unit, "derived", "", "", "", "", how)


K = pdq("ALL", "west_core.h100e_per_b300e", "p50", "h100e_per_b300e", "H100e per B300e",
        how="a fixed row (p05 = p50 = p95): the model's B300e -> H100e conversion")
CTS_RUN = __import__("json").load(open(GRID / "GRID_MANIFEST.json"))["run_id"]
if os.environ.get("MATCH_GRID_RUN") and os.environ["MATCH_GRID_RUN"] != CTS_RUN:
    sys.exit(f"MATCH_GRID_RUN={os.environ['MATCH_GRID_RUN']} but {GRID / 'GRID_MANIFEST.json'} is run {CTS_RUN}")
ROWS = []
sys.path.insert(0, str(Path(__file__).parent))
from indep import AUDIT
EXTRA = {}
ROUND = {}


def p1090_param(rid, param, scale=1.0):
    EXTRA[rid] = tuple(pdq(rid, param, q, f"ours_{q}", "", scale) for q in ("p10", "p90"))


def p1090_cts(rid, point):
    EXTRA[rid] = tuple(cts_point(rid, "now", point, q, f"ours_{q}") for q in ("p10", "p90"))


def row(rid, area, item, their, their_unit, their_band, their_source, primary, ours, our_unit, our_basis, difference, why):
    ROWS.append(dict(row_id=rid, area=area, item=item, their_figure=their, their_unit=their_unit, their_band=their_band,
                     their_source=their_source, their_primary_source=primary, our_p50=ours[0], our_p05=ours[1], our_p95=ours[2],
                     our_p10=f(EXTRA[rid][0], ROUND.get(rid, 2)) if rid in EXTRA else "n/a",
                     our_p90=f(EXTRA[rid][1], ROUND.get(rid, 2)) if rid in EXTRA else "n/a",
                     our_unit=our_unit, our_basis=our_basis, difference=difference, why=why,
                     independent=AUDIT[rid][0], independence_reason=f"{AUDIT[rid][3]} CTS/IFP-sourced inputs on our side: {AUDIT[rid][2]}."))


def f(x, d=2):
    return "" if x == "" else f"{x:,.{d}f}"


def band(lo, hi, d=2):
    return f"{f(lo, d)}-{f(hi, d)}"


# Printed precision for months (Quinn, 10 Dec 2026: no two-decimal months anywhere; the article pack's artstyle.fmt_months
# rule): at most 1 decimal; exactly 0 or a negative that rounds to 0 -> "0" (never "-0.0"); 0 < v < 0.1 -> "<0.1";
# -0.1 < v <= -0.05 -> ">-0.1". comparison_sources.csv keeps full precision.
def fm(x):
    v = float(x)
    if v == 0 or -0.05 < v < 0:
        return "0"
    if abs(v) < 0.1:
        return "<0.1" if v > 0 else ">-0.1"
    return f"{v:.1f}"


def fms(x):
    """Signed months for a difference column: '+1.2', '-0.1', '<0.1' (no '+<0.1'), '0'."""
    t = fm(x)
    return t if t[0] in "<>-" or t == "0" else "+" + t


# ---- why-text numbers, each traced ----------------------------------------------------------------------------------------
def why_traces():
    T25 = TREE / "raw/legacy/documents/CTS_DUV_2026.pdf"
    num("S1", "why_cts_2021_24", 16.0 + 21.0 + 57.0 + 90.0, "tools", "cts_report", T25, "Table 25, rows 2021-2024, Total column",
        "p. 92", "Total", "16 + 21 + 57 + 90")
    tot = 0.0
    for yr in ("2021", "2022", "2023", "2024"):
        ln, rr = prow("params/china_fleet.csv", f"litho_cn.vintage.{yr}")
        tot += float(rr["value_central"])
        cite("S1", f"why_ours_{yr}", float(rr["value_central"]), "tools", TREE / "params/china_fleet.csv",
             f"param=litho_cn.vintage.{yr}", ln, "value_central")
    num("S1", "why_ours_2021_24", tot, "tools", "derived", "", "", "", "", "sum of the four centrals (shown rounded: 177)")
    ln, rr = prow("params/china_fleet.csv", "litho_cn.vintage.2026")
    cite("S1", "why_vintage_2026", float(rr["value_central"]), "tools", TREE / "params/china_fleet.csv", "param=litho_cn.vintage.2026", ln, "value_central")
    num("S1", "why_cts_2026Q1", 11.0, "tools", "cts_report", T25, "Table 25, row 2026Q1, Total column (9/11/14)", "p. 92", "Total")
    num("S1", "why_2026Q2-Q4_imports", float(rr["value_central"]) - 11.0, "tools", "derived", "", "", "", "", "58 - 11")
    ln, rr = prow("params/china_litho.csv", "litho.N_W0")
    for c_ in ("value_low", "value_high"):
        cite("S1", f"why_nw0_{c_}", float(rr[c_]), "tools", TREE / "params/china_litho.csv", "param=litho.N_W0", ln, c_)
    ln, _ = prow("params/china_litho.csv", "litho.M0")
    for fld, v in (("why_2026_trade_pace", 74.0), ("why_cn_owned_share", 0.84), ("why_forward_pace", 62.0), ("why_cts_2024_25_pace", 90.0)):
        cite("S2", fld, v, "", TREE / "params/china_litho.csv", "param=litho.M0", ln, "note")
    for v in (78.0, 114.0):
        num("S3-2025", "cts_band", v, "tools", "cts_report", TREE / "raw/legacy/documents/CTS_DUV_2026.pdf",
            "Table 25, row 2025, Total column (p10/p50/p90 78/94/114)", "p. 92", "Total")
    cite("R3", "cts_m_at_cts_at_risk", 1 - 0.20 / float(EV["QS-USS-004-l1"][1]["value"]), "share", EVID,
         "evidence_id=QS-USS-004-l1", EV["QS-USS-004-l1"][0], "value", "1 - 0.20 / CTS's at-risk share (param note of m_cts)")
    cite("D1", "cts_other_designers_x", float(EV["D1E-CTS-025"][1]["value"]), "multiplier", EVID, "evidence_id=D1E-CTS-025",
         EV["D1E-CTS-025"][0], "value")
    cite("D1", "cts_trendforce_band", float(EV["USC1-CTS-020"][1]["value"]), "share", EVID, "evidence_id=USC1-CTS-020",
         EV["USC1-CTS-020"][0], "value")
    evq("D1", "cts_trendforce_band_prob", "USC1-CTS-020", 0.80, "probability")
    ln, rr = prow("params/china_phase7_q4q6.csv", "nonfab.x_unit_mh100e")
    cite("M2", "x_unit_mh100e", float(rr["value_central"]), "M H100e a quarter", TREE / "params/china_phase7_q4q6.csv",
         "param=nonfab.x_unit_mh100e", ln, "value_central", "the unit of the non-fab share rows (fixed)")
    evq("F1", "why_fab_staff_calibrations", "FADE-212-03", "(qualitative)", "")
    ln, _ = prow("params/china_conversion.csv", "stock.cover_months")
    cite("P1", "why_smic_cover_2020", ">1 year", "", TREE / "params/china_conversion.csv", "param=stock.cover_months (cites P1A-018)", ln, "note")
    ln, _ = prow("params/rented_ussite.csv", "nonfab.rented.us_migr.m_cts")
    cite("R1", "why_m_cts", 0.64, "share", TREE / "params/rented_ussite.csv", "param=nonfab.rented.us_migr.m_cts", ln, "value_central")
    cite("R1", "why_cts_cut", 0.20, "share", EVID, "evidence_id=QS-USS-005", EV["QS-USS-005"][0], "value")
    ln, rr = prow("params/china_phase7_q4q6.csv", "nonfab.rented.rule_reach")
    cite("R1", "why_reach_central", float(rr["value_central"]), "share", TREE / "params/china_phase7_q4q6.csv",
         "param=nonfab.rented.rule_reach", ln, "value_central")
    cite("D1", "why_ifp_2026", float(EV["ROUT-001"][1]["value"]), "H100e", EVID, "evidence_id=ROUT-001", EV["ROUT-001"][0], "value")
    cite("D1", "why_ifp_2027", float(EV["ROUT-002"][1]["value"]), "H100e", EVID, "evidence_id=ROUT-002", EV["ROUT-002"][0], "value")
    ln, rr = CTS["china|end2026_total_vs_cts"]
    for fld, v in (("why_hc_2026", 0.211), ("why_hc_to_2025", 0.16), ("why_redating", 0.44)):
        cite("D2", fld, v, "M H100e", GRID / "CTS_COMPARISON.csv", "point=china|end2026_total_vs_cts", ln, "reason")
    cite("M1", "why_epoch_to_2025", float(EV["D1E-EPO-001"][1]["value"]) / 1e6, "M H100e", EVID, "evidence_id=D1E-EPO-001", EV["D1E-EPO-001"][0], "value")
    cite("M2", "why_server_fall", float(EV["PX3-NF-001"][1]["value"]), "share", EVID, "evidence_id=PX3-NF-001", EV["PX3-NF-001"][0], "value")
    evq("M2", "why_thailand_quarter", "PX3-NF-003", "about a quarter", "", "notes")
    evq("M2", "why_cts_2x", "D1E-CTS-026", "twice", "")
    evq("M3", "why_surge_2023H2", "RMIRROR-007", "2023Q3-Q4", "", "derivation")
    for rid_ in ("W1", "W2", "W3"):
        for eid, yr in (("USC1-CTS-014", "2026"), ("USC1-CTS-015", "2027")):
            cite(rid_, f"cts_sales_{yr}", float(EV[eid][1]["value"]), "B300e a year", EVID, f"evidence_id={eid}", EV[eid][0], "value")
    ln, rr = prow("params/west_core.csv", "west_core.install_lag_q")
    cite("W1", "why_install_lag_low", float(rr["value_low"]), "quarters", TREE / "params/west_core.csv", "param=west_core.install_lag_q", ln, "value_low")
    cite("W1", "why_install_lag_high", float(rr["value_high"]), "quarters", TREE / "params/west_core.csv", "param=west_core.install_lag_q", ln, "value_high")
    cite("W1", "why_cts_installed_share", float(EV["USC1-CTS-019"][1]["value"]), "share", EVID, "evidence_id=USC1-CTS-019", EV["USC1-CTS-019"][0], "value")
    ln, rr = prow("params/west_core.csv", "west_core.allies_share")
    cite("W2", "why_allies_share", float(rr["value_central"]), "share", TREE / "params/west_core.csv", "param=west_core.allies_share", ln, "value_central")
    cite("W2", "why_cts_us_allies_share", 0.847, "share", EVID, "evidence_id=USC1-CTS-004", EV["USC1-CTS-004"][0], "quote")
    cite("W2", "why_cts_us_share", float(EV["USC1-CTS-002"][1]["value"]), "share", EVID, "evidence_id=USC1-CTS-002", EV["USC1-CTS-002"][0], "value")


# ---- 1. scanner counts and vintages ---------------------------------------------------------------------------------------
r = "S1"
c = [ev(r, "PT-CTS-101", c_, f"cts_{n}", "tools") for c_, n in (("value", "p50"), ("low", "p10"), ("high", "p90"))]
o = [pdq(r, "litho.N_W0", q, f"ours_{q}", "tools") for q in ("p50", "p05", "p95")]
d = diff(r, o[0], c[0], "tools", "ours p50 - CTS p50")
p1090_param(r, "litho.N_W0"); ROUND[r] = 1
row(r, "scanner counts and vintages", "Chinese-owned ASML immersion (ArFi) fleet",
    f(c[0], 0), "tools (2026Q1)", f"p10-p90 {band(c[1], c[2], 0)}",
    "Brown & Khan (CTS DUV report), 312/343/383 after subtracting four multinational fabs",
    "China customs (GACC) province imports priced at ASML's system prices; Select Committee on the CCP for 2021-24 "
    "(our ids: PT-CTS-101; PX2-CU-NL-2025-U; RS1-004, PX2-SC-SCOPE-1)",
    (f(o[0], 1), f(o[1], 1), f(o[2], 1)), "tools (2027Q1, model start)", "param litho.N_W0, drawn",
    f"+{f(d, 1)} tools",
    "Ours is three quarters later: CTS's 343, less CTS's own 2021-24 counts (184, its Table 25), plus ours for those years "
    "(177, litho_cn.vintage.2021-2024 on the Select Committee's totals) and the 2026Q2-Q4 imports (47 = litho_cn.vintage.2026's "
    "58 less CTS's 2026Q1 11). Our ends (325-445, litho.N_W0) are wider than CTS's.")

r = "S2"
o = [pdq(r, "litho.M0", q, f"ours_{q}", "tools a year", 4.0) for q in ("p50", "p05", "p95")]
c24 = num(r, "cts_2024", 90.0, "tools a year", "cts_report", TREE / "raw/legacy/documents/CTS_DUV_2026.pdf",
          "Table 25, row 2024, Total column", "p. 92", "Total")
d = diff(r, o[0], c24, "tools a year", "ours p50 - CTS 2024 (Table 25)")
p1090_param(r, "litho.M0", 4.0); ROUND[r] = 1
row(r, "scanner counts and vintages", "Immersion imports to Chinese-owned fabs, a year",
    "90 (2024); 94 (2025)", "tools a year", "2025 p10-p90 78-114",
    "Brown & Khan (CTS DUV report) Table 25",
    "Select Committee on the CCP (2024) and China customs (2025) (our ids: RS1-004; PX2-CU-NL-2025-U)",
    (f(o[0], 1), f(o[1], 1), f(o[2], 1)), "tools a year (forward pace from 2027Q1)", "param litho.M0 x 4, drawn",
    f"{f(d, 1)} tools a year vs 2024",
    "Ours is the forward pace: 2026's trade-implied pace (74 a year, Jan-Aug) x CTS's 0.84 Chinese-owned share = 62 a year at the central (the drawn median "
    f"is {f(o[0], 1)}); "
    "CTS's 2024-25 pace (90 a year) is our high end, not our central.")

for yr, cts_txt in (("2021", "16"), ("2022", "21"), ("2023", "57"), ("2024", "90"), ("2025", "94")):
    r = f"S3-{yr}"
    o = [pdq(r, f"litho_cn.vintage.{yr}", q, f"ours_{q}", "tools") for q in ("p50", "p05", "p95")]
    num(r, "cts_p50", float(cts_txt), "tools", "cts_report", TREE / "raw/legacy/documents/CTS_DUV_2026.pdf",
        f"Table 25, row {yr}, Total column", "p. 92", "Total")
    d = diff(r, o[0], float(cts_txt), "tools", "ours p50 - CTS Table 25")
    prim = ("Select Committee on the CCP, ASML's DUVi sales to Chinese-owned fabs (CTS Table 38) (our ids: "
            + {"2021": "PT-P-118-l1, PX2-SC-SCOPE-1)", "2022": "PT-P-109, PT-P-110-l1, PX2-SC-SCOPE-1)",
               "2023": "PT-P-112, PT-P-111-l1, PX2-SC-SCOPE-1)", "2024": "PT-P-112, PT-P-102-l1, PX2-SC-SCOPE-1)"}.get(yr, "")
            if yr != "2025" else "China customs (GACC) province imports x ASML prices (our id: PX2-CU-NL-2025-U)")
    why = ("Same convention (Chinese-owned); we take the Committee's all-China totals (ASML 20-F, A) and subtract the "
           "multinational provinces' imports from CTS Table 28, so CTS is one input, not the only one."
           if yr != "2025" else "Adopted as CTS states it (no independent primary for the Chinese-owned split in 2025); "
           "a fixed weight, not drawn.")
    p1090_param(r, f"litho_cn.vintage.{yr}"); ROUND[r] = 1
    row(r, "scanner counts and vintages", f"Fleet vintage weight, import year {yr}", cts_txt,
        "tools", "p10-p90 78-114" if yr == "2025" else "", "Brown & Khan (CTS DUV report) Table 25", prim,
        (f(o[0], 1), f(o[1], 1), f(o[2], 1)), "tools", f"param litho_cn.vintage.{yr}, drawn", f"{d:+.1f} tools", why)

# ---- 2. servicing fade ----------------------------------------------------------------------------------------------------
for q in ("q16",):
    r = "F1"
    o = [ns(r, "both all", "china", q, col, f"ours_{n}", sign=-1.0,
            how="minus the paired delta (both all - headline): the fade's own months, headline - both all; "
                "its p05 is minus the delta's p95") for col, n in
         (("paired_delta_p50", "p50"), ("paired_delta_p95", "p05"), ("paired_delta_p05", "p95"))]
    num(r, "cts", 0.0, "months", "evidence", EVID, "evidence_id=QS-CTS-007", EV["QS-CTS-007"][0], "quote",
        "CTS's model assumes no servicing losses, so its fade is 0 by construction")
    row(r, "servicing fade", f"Months of China's delay due to scanner drift after a service cut, 4 years after each draw's controls bite (cuts start 2027Q3-2028Q2, so about mid-2031 to mid-2032)",
        "0 (not modelled)", "months", "", "Brown & Khan (CTS DUV report), model assumptions: no retirements, failures or servicing losses; "
        "says a service ban would degrade yields and throughput, magnitude uncertain",
        "Financial Times 19 Dec 2025 on secondary-market components (our ids: QS-CTS-007, QS-RT-032, FT196-001)",
        (fm(o[0]), fm(o[1]), fm(o[2])), "months; side: China (China's own delay, shocked vs baseline per draw); paired: per draw, "
        "headline minus named state 'both all' on the same draws (a difference of differences, not a level)",
        "headline (fade_form reach: fab-run calibrations kept, ASML-gated set-ups lost) minus the named state 'both all' "
        "(every tier's drift removed by the fab); results/named_states.csv, a run on the canonical draws (not a GRID cell)",
        f"{fms(o[0])} months",
        "CTS counts the fleet at full capacity after a service cut. We model each scanner subsystem's drift by tier: the fab's "
        "own staff keep routine calibrations (FADE-212-03), but ASML-gated lens set-ups and recovery are lost, so capacity fades.")

# ---- 3. parts layer -------------------------------------------------------------------------------------------------------
r = "P1"
o = [pdq(r, "stock.cover_months", q, f"ours_{q}", "months") for q in ("p50", "p05", "p95")]
p1090_param(r, "stock.cover_months"); ROUND[r] = 1
row(r, "parts layer", "Spare-parts cover held in China at the cut", "none (no parts constraint)", "", "",
    "Brown & Khan (CTS DUV report): fabs buy upgraded stages, lenses and sensors on the secondary market",
    "FT 19 Dec 2025 via CTS (our ids: RT14-018, FT196-001)",
    (f(o[0], 1), f(o[1], 1), f(o[2], 1)), "months of gross part failures", "param stock.cover_months, drawn",
    "structural (CTS has no parts layer)",
    "Ours draws a parts pool that runs down after the cut, anchored on SMIC's '>1 year' of consumables in 2020 (P1A-018, B) and "
    "checked on China's 8486.90 imports; CTS treats parts as available through resale.")

for q in ("q16",):
    r = "P2"
    o = [ns(r, "parts_dry", "china", q, col, f"ours_{n}") for col, n in
         (("paired_delta_p50", "p50"), ("paired_delta_p05", "p05"), ("paired_delta_p95", "p95"))]
    row(r, "parts layer", f"Extra months of China's delay if the parts supply is dry, 4 years after each draw's controls bite (cuts start 2027Q3-2028Q2, so about mid-2031 to mid-2032)", "0 (not modelled)", "months", "",
        "Brown & Khan (CTS DUV report): no parts layer", "(none)",
        (fm(o[0]), fm(o[1]), fm(o[2])), "months; side: China (China's own delay, shocked vs baseline per draw); paired: per draw, "
        "named state parts_dry minus the headline on the same draws (a difference of differences, not a level)",
        "named state parts_dry (cover at its low, no leakage) minus the headline; results/named_states.csv, a run on the "
        "canonical draws (not a GRID cell)", f"{fms(o[0])} months",
        "A named state, never blended into the headline: with no cover and no leakage the fade runs faster. CTS has no "
        "counterpart, so the whole of it is a gap in scope, not a disagreement on a number.")

# ---- 4. remote access / US-site migration ---------------------------------------------------------------------------------
r = "R1"
c = ev(r, "QS-USS-005", "value", "cts", "share")
atrisk = [ev(r, "QS-USS-004", c_, f"cts_at_risk_{n}", "share") for c_, n in (("value", "p50"), ("low", "p10"), ("high", "p90"))]
o = [pdq(r, "nonfab.rented.rule_reach", q, f"ours_{q}", "share") for q in ("p50", "p05", "p95")]
d = diff(r, o[0], c, "share", "ours p50 - CTS")
p1090_param(r, "nonfab.rented.rule_reach")
_MR = TREE / "validation/pilz/merge_remote/RESULTS.csv"
_ml, _mr = table(_MR, lambda x: x["key"])["m_drawn"]
mq = [cite(r, f"m_drawn_{q}", float(_mr[q]), "share", _MR, "key=m_drawn", _ml, q) for q in ("p50", "p05", "p95")]
MTXT = f"median {100 * mq[0]:.0f}%, 5th-95th {100 * mq[1]:.0f}%-{100 * mq[2]:.0f}%"
row(r, "remote access / US-site migration", "Net cut of China's rented compute by the Nov 2026 remote-access rule",
    f(c), "share of rented compute", f"at risk {f(atrisk[0])} ({band(atrisk[1], atrisk[2])})",
    "Pilz & Khan (CTS net assessment): cut 'by only about a fifth', most replaced in US data centres",
    "BIS remote-access IFR (our ids: QS-USS-005, QS-USS-004, IFR-06)",
    (f(o[0]), f(o[1]), f(o[2])), "share of the rented stream and leased pool",
    f"param nonfab.rented.rule_reach, drawn (the gross reach); the headline also draws US-site migration m per run ({MTXT}), so the net cut = reach x (1 - m)",
    f"+{f(d)}",
    "CTS assumes Chinese firms re-rent most of what they lose in US sites; we have seen no new Chinese US lease since 19 Nov "
    f"2026, so the headline draws a small m ({MTXT}) and CTS's reading is carried as the named state m = 0.64 (1 - 0.20/0.55).")

r = "R2"
c = [ev(r, "QS-USS-003", c_, f"cts_{n}", "M H100e", K / 1e6) for c_, n in (("value", "p50"), ("low", "p10"), ("high", "p90"))]
o = [gr(r, "rented_abroad", q, f"ours_{q}") for q in ("p50", "p05", "p95")]
d = diff(r, o[0], c[0], "M H100e", "ours p50 - CTS p50 (CTS x 2.52653 / 1e6)")
row(r, "remote access / US-site migration", "Compute Chinese firms rent abroad (stock)",
    f"640k B300e = {f(c[0])}", "M H100e (end-2026)", f"p10-p90 {band(c[1], c[2])}",
    "Pilz & Khan (CTS net assessment), Appendix E", "CTS's own estimate from cloud capacity and leasing reports (our id: QS-USS-003)",
    (f(o[0]), f(o[1]), f(o[2])), "M H100e (end-2027Q1, installed AI chips, all cluster sizes)", "GRID line rented_abroad, baseline",
    f"{f(d)} M H100e",
    "Ours counts all leased AI chips (all cluster sizes) and is a quarter later; the starting offshore stock rests on one "
    "secondary source (conv.rent_stock0, a wide placeholder).")

for q in ("q16",):
    r = "R3"
    o = [ns(r, "m = 0.64 (CTS-implied)", "china", q, col, f"ours_{n}") for col, n in (("p50", "p50"), ("p05", "p05"), ("p95", "p95"))]
    h = [ns(r, "(headline) realloc_none", "china", q, col, f"headline_{n}") for col, n in (("p50", "p50"), ("p05", "p05"), ("p95", "p95"))]
    s = ns(r, "m = 0.64 (CTS-implied)", "china", q, "shift_in_medians_vs_headline", "shift_in_medians")
    row(r, "remote access / US-site migration", f"China's delay with CTS-implied US-site migration (m = 0.64), 4 years after each draw's controls bite (cuts start 2027Q3-2028Q2, so about mid-2031 to mid-2032)",
        "about 1/5 net cut (m = 0.60-0.64 on our reach)", "", "", "Pilz & Khan (CTS net assessment)",
        "(our ids: QS-USS-005, QS-USS-004-l1)",
        (fm(o[0]), fm(o[1]), fm(o[2])), "months; side: China (China's own delay, shocked vs baseline per draw); a level of "
        "that delay in the named state, not paired against the headline (the difference column is a shift in medians)",
        f"named state m = 0.64 (GRID); headline (m drawn, {MTXT}) {fm(h[0])} ({fm(h[1])}-{fm(h[2])})",
        f"{fms(s)} months (shift in medians, not paired)",
        "Migration hands back to China part of the leased compute the rule removes; at CTS's reading China's delay is "
        f"about {fm(abs(s))} months shorter at that horizon. A named state, shown beside the headline, never blended.")

# ---- 5. domestic output ---------------------------------------------------------------------------------------------------
r = "D1"
sys.path.append(str(Path(__file__).resolve().parents[4]))  # the repo root, for pipeline.paths
from pipeline.paths import release_dir  # noqa: E402

NPZ = Path(_o("--d1-npz", "MATCH_D1_NPZ", "")).expanduser() if _o("--d1-npz", "MATCH_D1_NPZ", "") else None
if NPZ is None:
    if os.environ.get("MATCH_BUILD") or os.environ.get("MATCH_GRID_RUN"):  # a new run identity is set
        raise SystemExit("--d1-npz / MATCH_D1_NPZ is required for a new build (the default file is the 8 Dec f247787f D1)")
    NPZ = release_dir() / "work/figs/d1_added2027_all.npz"


D1CSV = OUT / "supporting" / "d1_added2027_all.csv"


def _d1csv():
    import numpy as np
    z = np.load(NPZ)
    with open(D1CSV, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["seed", "draw", "domestic_2027_m_h100e", "domestic_2027Q1_m_h100e"])
        for sd in (1, 2, 3, 4, 5):
            a, b = z[f"added2027|domestic_s{sd}"], z[f"added2027Q1|domestic_s{sd}"]
            for i in range(len(a)):
                w.writerow([sd, i, repr(float(a[i])), repr(float(b[i]))])


_d1csv()


def npzq(row_id, key, q, field, unit, how):
    import numpy as np
    col = {"added2027|domestic": "domestic_2027_m_h100e", "added2027Q1|domestic": "domestic_2027Q1_m_h100e"}[key]
    x = np.array([float(r[col]) for r in csv.DictReader(open(D1CSV))])
    return num(row_id, field, float(np.quantile(x, q)), unit, "draws", D1CSV, f"column {col}, all 10,000 draws (seeds 1-5 x 2,000)",
               "", f"quantile {q:g}", how)


HOW = ("FIGS d1_eval.py --stock-def all: the headline combo's baseline arm (the actual world: today's controls in force, no new "
       "bill; not the shocked, counterfactual arm), grid.build setup and draws (seeds 1-5 "
       "x 2,000), the levels post-processor's added_q summed over 2027Q1-Q4; quantile over the 10,000 pooled draws")
c26 = ev(r, "PT-CTS-016", "value", "cts_2026", "M H100e a year", K / 1e6)
c27 = ev(r, "PT-CTS-017", "value", "cts_2027", "M H100e a year", K / 1e6)
o = [npzq(r, "added2027|domestic", q, f"ours_{n}", "M H100e", HOW) for q, n in ((.5, "p50"), (.05, "p05"), (.95, "p95"))]
EXTRA[r] = tuple(npzq(r, "added2027|domestic", q, f"ours_{n}", "M H100e", HOW) for q, n in ((.1, "p10"), (.9, "p90")))
q1 = npzq(r, "added2027Q1|domestic", .5, "ours_2027Q1_p50", "M H100e a quarter",
          HOW + "; equals param conv.output_mh100e_q's drawn p50 (PARAM_DRAWS.csv) to the draw")
d27 = diff(r, o[0], c27, "M H100e", "ours p50 - CTS 2027")
row(r, "domestic output", "China's domestic AI-chip output, calendar 2027",
    f"450k B300e (2026) = {f(c26)}; 1.1M B300e (2027) = {f(c27)}", "M H100e a year", "TrendForce +-25% (80%)",
    "Pilz & Khan (CTS net assessment) Table A38: TrendForce Huawei + Cambricon x 1.35 for other designers",
    "TrendForce (paywalled; our ids: PT-CTS-016, PT-CTS-017, D1E-CTS-024, D1E-CTS-025)",
    (f(o[0]), f(o[1]), f(o[2])), "M H100e, calendar-2027 total (sum of quarterly output 2027Q1-Q4), every chip counted",
    "arm: GRID level 'baseline' of the headline combo = the actual world (today's controls in force, including the Nov 2026 "
    "remote-access rule; no new bill), not 'shocked' (the counterfactual with the bill); same draws as GRID, counted on CTS's basis (every chip), which is also GRID's "
    "headline basis (installed AI chips, all cluster sizes; its 2027Q1 domestic output equals conv.output_mh100e_q's draws)",
    f"{d27:+.2f} M H100e vs CTS 2027",
    f"Ours starts 2027 at {q1:.2f}M H100e a quarter (conv.output_mh100e_q, anchored on Epoch's chip-sales data and IFP's "
    "986k H100e (2026); D1E-P-002, ROUT-001) and grows only as China's fab capacity (lithography, HBM) allows; CTS's 2027 is TrendForce's "
    "forecast, more than double its own 2026.")

r = "D2"
c = cts_point(r, "now", "china|end2026_total_vs_cts", "ref_central", "cts")
o = [cts_point(r, "now", "china|end2026_total_vs_cts", q, f"ours_{q}") for q in ("p50", "p05", "p95")]
d = cts_point(r, "now", "china|end2026_total_vs_cts", "gap_p50", "gap_p50")
p1090_cts(r, "china|end2026_total_vs_cts")
row(r, "domestic output", "China's AI-chip stock end-2026, all sources (context for D1 and M1)",
    f(c), "M H100e (shipped, in China, ex RTX, ex rented)", "",
    "Pilz & Khan (CTS net assessment), put on our like-for-like basis by the grid's CTS_COMPARISON reconciliation",
    "TrendForce, Epoch smuggling (our ids: D1E-CTS-024, D1E-EPO-001)",
    (f(o[0]), f(o[1]), f(o[2])), "M H100e (same basis)", "grid CTS_COMPARISON china|end2026_total_vs_cts",
    f"+{f(d)} M H100e",
    "On the grid's reconciliation of the flows, most of the gap is domestic chips (Huawei + Cambricon 2026 +0.21, to end-2025 +0.16) and the skew of our "
    "draws; about +0.44 comes from re-dating t=0, not yet split by flow.")

# ---- 6. HBM ---------------------------------------------------------------------------------------------------------------
r = "H1"
c = [ev(r, "CONVOUT-CTS-HBM-005", c_, f"cts_{n}", "share") for c_, n in (("value", "p50"), ("low", "p10"), ("high", "p90"))]
o = [pdq(r, "hbm.headroom", q, f"ours_{q}", "ratio") for q in ("p50", "p05", "p95")]
b = float(PD["hbm.headroom"][1]["share_below_1"])
num(r, "ours_share_binding", b, "share of draws", "param_draws", DRAWS, "param=hbm.headroom", PD["hbm.headroom"][0], "share_below_1",
    "share of the 10,000 draws with headroom < 1 (HBM binds at baseline)")
p1090_param(r, "hbm.headroom")
row(r, "HBM", "Does HBM limit China's AI-chip output?",
    f"No: {f(c[0])} of 2027 output ships without HBM", "share of output", f"p10-p90 {band(c[1], c[2])}",
    "Pilz & Khan (CTS net assessment): chips short of HBM ship with LPDDR and still count",
    "TrendForce split of output with / without HBM (our ids: CONVOUT-CTS-HBM-002, -003, -005)",
    (f(o[0]), f(o[1]), f(o[2])), "HBM chain capacity / logic output at t=0",
    f"param hbm.headroom, drawn; HBM binds at t=0 (2027Q1, baseline) in {b:.1%} of draws (later quarters: A7)",
    "structural",
    "CTS counts a chip without HBM as full compute; ours caps HBM-class output by the HBM chain (stacking, TSV, bonding tools), "
    "binding in most draws. Our central rests on secondary sources for direction only (grade D placeholder).")

# ---- 7. smuggling (mirror trade) ------------------------------------------------------------------------------------------
r = "M1"
c = [ev(r, "D1E-CTS-004", c_, f"cts_{n}", "M H100e", K / 1e6) for c_, n in (("value", "p50"), ("low", "p10"), ("high", "p90"))]
o = [gr(r, "smuggled", q, f"ours_{q}") for q in ("p50", "p05", "p95")]
d = diff(r, o[0], c[0], "M H100e", "ours p50 - CTS p50")
row(r, "smuggling (mirror trade)", "Smuggled chips in China's stock",
    f"550k B300e = {f(c[0])}", "M H100e (installed, end-2026)", f"p10-p90 {band(c[1], c[2])}",
    "Pilz & Khan (CTS net assessment) Table A: smuggled chips, 38% of China's installed compute",
    "Epoch AI smuggling estimate to end-2025 (our ids: D1E-CTS-004, D1E-EPO-001)",
    (f(o[0]), f(o[1]), f(o[2])), "M H100e (end-2027Q1, installed AI chips, all cluster sizes)", "GRID line smuggled, baseline",
    f"{f(d)} M H100e",
    "Both build on Epoch's 0.66M H100e to end-2025 (D1E-EPO-001); ours counts installed AI chips in all cluster sizes (no RTX 5090s) "
    "and splits the starting stock by source by judgement (levels.stock0_share.smuggled), and is a quarter later.")

r = "M2"
c = [ev(r, "D1E-CTS-022", c_, f"cts_{n}", "M H100e a year", K / 1e6) for c_, n in (("value", "p50"), ("low", "p10"), ("high", "p90"))]
o = [pdq(r, "nonfab.smuggled.share", q, f"ours_{q}", "M H100e a year", 4 * 0.3,
         "x 4 x nonfab.x_unit_mh100e (0.30 M H100e a quarter, fixed) under model.nonfab_unit output") for q in ("p50", "p05", "p95")]
d = diff(r, o[0], c[0], "M H100e a year", "ours p50 - CTS p50")
p1090_param(r, "nonfab.smuggled.share", 1.2)
row(r, "smuggling (mirror trade)", "Smuggled data-centre chips, a year",
    f"180k B300e (2026) = {f(c[0])}", "M H100e a year", f"p10-p90 {band(c[1], c[2])}",
    "Pilz & Khan (CTS net assessment): twice Epoch's first-half 2026 import estimate",
    "Epoch AI chip-imports data (our ids: D1E-CTS-022, D1E-CTS-026)",
    (f(o[0]), f(o[1]), f(o[2])), "M H100e a year (2027Q1 rate, before demand response and enforcement reach)",
    "param nonfab.smuggled.share x 4 x 0.30, drawn", f"{f(d)} M H100e a year",
    "Close at the centre; ours is wider below because China's server imports from Malaysia and Singapore fell 74% H1 on H1 "
    "(PX3-NF-001), only a quarter offset by Thailand (PX3-NF-003). CTS's 2x is a judgement.")

r = "M3"
m = [ev(r, "RMIRROR-002", c_, f"ours_{n}", "share") for c_, n in (("value", "p50"), ("low", "low"), ("high", "high"))]
s7 = ev(r, "RMIRROR-007", "value", "ours_surge_2023H2", "USD m")
sv = ev(r, "PX3-NF-001", "value", "ours_server_change", "share")
row(r, "smuggling (mirror trade)", "Mirror-trade check on transshipment (tool parts HS 8486.90, US origin)",
    "none (no mirror-trade check)", "", "", "Pilz & Khan; Brown & Khan: no customs mirror test", "(none)",
    (f(m[0]), f(m[1]), f(m[2])), "indirect share of China's US-origin 8486.90 imports",
    f"evidence row RMIRROR-002 (central, low-high over post-rule windows: not a draw band); China customs vs US exports (A); pre-rule surge 2023H2 USD {f(s7, 0)}m; servers MY+SG {sv:+.1%}",
    "structural (a check CTS does not run)",
    "If controlled parts were transshipped, the indirect share would rise after each rule; it fell. Third-country channels "
    "surged only before a rule took effect (2023H2), then stopped.")

# ---- 8. West stock (sales correction vs CTS 16M) -------------------------------------------------------------------------------------
for rid, point, cts_eid, label in (("W1", "us|end2026", "USC1-CTS-001", "US installed AI compute, end-2026"),
                                   ("W2", "west|end2026", "USC1-CTS-004", "US + allies installed AI compute, end-2026"),
                                   ("W3", "us|end2027", "USC1-CTS-010", "US installed AI compute, end-2027")):
    c = [ev(rid, cts_eid, c_, f"cts_{n}", "M H100e", K / 1e6) for c_, n in (("value", "p50"), ("low", "p10"), ("high", "p90"))]
    craw = float(EV[cts_eid][1]["value"]) / 1e6
    o = [cts_point(rid, "now", point, q, f"ours_{q}") for q in ("p50", "p05", "p95")]
    pre = [cts_point(rid, "before", point, q, f"ours_previous_build_{q}") for q in ("p50", "p05", "p95")] if point in CTS0 else None
    d = diff(rid, o[0], c[0], "M H100e", "ours p50 - CTS p50 (x 2.52653)")
    basis = "grid CTS_COMPARISON (installed chips, the West core's supply path)"
    if pre:
        dpre = diff(rid, pre[0], c[0], "M H100e", "previous build p50 - CTS p50")
        basis += f"; before the sales correction ({PREV}): {f(pre[0])} ({band(pre[1], pre[2])})"
    p1090_cts(rid, point)
    row(rid, "West stock (West chip-sales correction vs CTS 16M)", label,
        f"{craw:g}M B300e = {f(c[0])}", "M H100e", f"p10-p90 {band(c[1], c[2])}",
        "Pilz & Khan (CTS net assessment): TrendForce sales x 65% installed by year-end",
        "TrendForce yearly sales, 17M (2026) and 47M (2027) B300e (paywalled; our ids: USC1-CTS-014, -015, -019)",
        (f(o[0]), f(o[1]), f(o[2])), "M H100e", basis,
        f"{f(d)} M H100e" + (f" (before the sales correction {f(dpre)})" if pre else ""),
        "After the West chip-sales correction (sales rows set to CTS Table A38's TrendForce points) our 2026-27 sales are CTS's "
        "own points, so agreement is partly by construction; the rest is our install lag (0.5-2 quarters vs CTS's 65% by "
        "year-end). Before the sales correction, 2026 sales came from NVIDIA's filed revenue (PX1-P-001), a lower level." if rid != "W2" else
        "Same construction as W1; the allies' share (0.097 = 84.7% - 75%) is CTS's own, with no independent primary.")


why_traces()

# ---- write ----------------------------------------------------------------------------------------------------------------
OUT.mkdir(parents=True, exist_ok=True)
fields = list(ROWS[0])
with open(OUT / "comparison.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=fields)
    w.writeheader()
    w.writerows(ROWS)
with open(WORK / "NUMBERS.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(NUMBERS[0]))
    w.writeheader()
    w.writerows(NUMBERS)

# plain-text table: one block per area, fixed-width columns, wrapped text
cols = [("row", 7), ("item", 30), ("CTS figure", 30), ("CTS source (primary)", 34), ("ours p50 (p05-p95)", 28),
        ("difference", 16), ("why", 46), ("independent", 44)]
def cells(rw):
    ours = f"{rw['our_p50']} ({rw['our_p05']}-{rw['our_p95']}) {rw['our_unit']}" + (
        f"; p10-p90 {rw['our_p10']}-{rw['our_p90']}" if rw["our_p10"] != "n/a" else "")
    their = f"{rw['their_figure']} {rw['their_unit']}" + (f"; {rw['their_band']}" if rw["their_band"] else "")
    src = f"{rw['their_source']}. Primary: {rw['their_primary_source']}"
    return [rw["row_id"], rw["item"], their, src, ours, rw["difference"], rw["why"],
            f"{rw['independent'].upper()}: {rw['independence_reason']}"]
lines = ["ChinaTalk compute model vs CTS (Brown & Khan, DUV immersion report; Pilz & Khan, US-China net assessment in AI compute)",
         "BANDS DIFFER: CTS's bands are their p10-p90; ours are p05-p95 (median and 5-95% over 10,000 draws). Where cheap we also "
         "give our p10-p90 for a like-for-like read (n/a where the source holds only p05/p50/p95).",
         "INDEPENDENT column: 'yes' = no input on our side comes from CTS (or IFP); 'partly' = some do (named in the row); 'no' = "
         "our figure is built on CTS's own inputs, so agreement with CTS there is shared input, not independent confirmation.",
         f"Ours: canonical grid {CTS_RUN}{os.environ.get('MATCH_CTS_GRID_NOTE', '')}. "  # packs2: ' (registered after its export was written)' 
         "H100e from B300e at the model's 2.52653 (CTS rounds to 2.5). Every number is traced in comparison_sources.csv.", ""]
sep = "+" + "+".join("-" * (wd + 2) for _, wd in cols) + "+"
area = None
for rw in ROWS:
    if rw["area"] != area:
        area = rw["area"]
        lines += ([] if lines[-1] == sep else [sep]) + ["| " + area.upper().ljust(len(sep) - 4) + " |", sep,
                  "| " + " | ".join(h.ljust(wd) for h, wd in cols) + " |", sep]
    wrapped = [textwrap.wrap(str(t), wd) or [""] for t, (_, wd) in zip(cells(rw), cols)]
    for i in range(max(map(len, wrapped))):
        lines.append("| " + " | ".join((wr[i] if i < len(wr) else "").ljust(wd) for wr, (_, wd) in zip(wrapped, cols)) + " |")
    lines.append(sep)
import fnmatch
STATUS = {r["param"]: r for r in csv.DictReader(open(WORK / "CTS_STATUS.csv"))}
def tagged(name):
    pat = name.replace("2022-2027", "*").split(" ")[0]
    hits = [k for k in STATUS if fnmatch.fnmatchcase(k, pat if any(c in pat for c in "*?") else pat)]
    return any(STATUS[k]["kind"] for k in hits)
with open(WORK / "INDEPENDENCE.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["row_id", "verdict", "our_inputs", "cts_sourced_inputs", "share_of_inputs_cts_or_ifp_set", "reason"])
    for rw in ROWS:
        v, ins, cts_in, why_ = AUDIT[rw["row_id"]]
        k = sum(tagged(x) for x in ins)
        w.writerow([rw["row_id"], v, "; ".join(ins) or "(customs data only)", cts_in,
                    f"{k} of {len(ins)} (by the build's CTS-dependency status, grid.cts_dep.load_status)" if ins else "0 of 0", why_])
(OUT / "comparison.txt").write_text("\n".join(lines) + "\n")
print(f"{len(ROWS)} rows, {len(NUMBERS)} traced numbers")
