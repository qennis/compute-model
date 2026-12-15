"""Writes research/PX2/claims_px2b_15.csv and validation/restructure/px/px2b_subtraction.csv (lane PX2b, D-RS-PX2-15): CTS Table 28's
immersion-priced imports for the three multinational provinces (a CTS relay, C), the Chinese-owned 2021-24 counts on that basis
(PX2-D-OWN28-<y>) and the corrected litho.N_W0 central (PX2-D-NW0-CTSFIX2); the per-province table sets the Table 37 (value, all
lithography) basis beside the Table 28 one, with Hua Hong Wuxi flagged. Run from the repository root."""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
YEARS = ["Total", "2026Q1", "2025", "2024", "2023", "2022", "2021", "2020", "2019", "2018", "2017", "2016", "2015"]
T28 = {  # CTS Table 28 rows as printed (P10/P50/P90), techstatecraft.org/duv, capture C-5eac95a5ae36636b
    "Jiangsu": "Jiangsu 25/31/42 0/0/0 0/0/1 1/2/3 2/3/4 0/0/0 0/0/0 6/7/10 5/6/8 6/8/11 3/4/5 0/0/0 1/1/2",
    "Shaanxi": "Shaanxi 6/8/11 0/0/0 0/0/0 0/0/0 0/0/0 0/0/0 2/2/3 0/1/1 1/2/2 1/2/2 0/0/0 0/0/0 1/2/3",
    "Liaoning": "Liaoning 6/8/11 0/0/0 0/0/0 0/0/0 0/0/0 0/0/0 0/0/0 0/0/0 0/0/0 3/4/5 1/2/3 2/3/4 0/0/0"}
t28 = {p: dict(zip(YEARS, [tuple(float(x) for x in c.split("/")) for c in s.split()[1:]])) for p, s in T28.items()}
CTS = dict(source_title="Center for Technology & Statecraft (Brown and Khan), DUV Immersion Lithography (web report), Table 28",
           url="https://techstatecraft.org/duv/", date="2026-09", page_or_figure="Appendix E, Table 28 (PDF printed p. 97)",
           source_type="think-tank report (CTS's price-based split of China customs)", provenance="independent", grade="C",
           uncertainty_type="P10 / P50 / P90", verifier_status="unverified", capture_id="C-5eac95a5ae36636b")
rows = []
for i, (p, s) in enumerate(T28.items(), start=1):
    rows.append(dict(CTS, claim_id=f"PX2-CTS28-00{i}", quantity=f"Immersion-priced imports (excluding NXT:2000i and above) registered in {p}, 2015-2026Q1 by year, P10/P50/P90 (CTS's estimate)",
                     item=f"china.immersion_priced_imports.{p.lower()}", value=str(t28[p]["Total"][1]), low=str(t28[p]["Total"][0]), high=str(t28[p]["Total"][2]),
                     unit="systems", as_of="2026Q1", quote=s,
                     notes=(f"Years in the row: {', '.join(YEARS[1:])} after the total. CTS's mixture split of China's customs value into immersion-priced units "
                            "at assumed prices (its p. 96 bullets: NXT:1980i priced on a line from $63M in 2018 to $76M in 2024, x [0.8, 1, 1.2]); province is the "
                            "importer's registration. CTS's own input to its multinational subtraction. Lane PX2b, D-RS-PX2-15.")))
TOT = {"2021": (16.0, "PT-P-118", "the committee's Table 7 bar for FY2021, measured (PT-P-118, B; no Table 8 share for FY2021)"),
       "2022": (81 * 0.26, "PT-P-109;PT-P-110", "ASML's 81 ArFi units (PT-P-109) x Table 8's 26% (PT-P-110)"),
       "2023": (125 * 0.45, "PT-P-112;PT-P-111", "ASML's 125 ArFi units (PT-P-112) x Table 8's 45% (PT-P-111)"),
       "2024": (129 * 0.70, "PT-P-112;PT-P-102", "ASML's 129 ArFi units (PT-P-112) x Table 8's 70% (PT-P-102)")}
tab, own = [], {}
for y, (t, dep, txt) in TOT.items():
    sx, ln, js = t28["Shaanxi"][y], t28["Liaoning"][y], t28["Jiangsu"][y]
    sub_c = sx[1] + ln[1] + 0.85 * js[1]
    sub_lo = sx[0] + ln[0] + 0.70 * js[0]
    sub_hi = sx[2] + ln[2] + 1.00 * js[2]
    c, lo, hi = round(t - sub_c, 2), round(t - sub_hi, 2), round(t, 2)
    own[y] = (lo, c, hi, sub_c, sub_lo, sub_hi, t)
    rng = "" if lo == hi else f" ({lo:g}-{hi:g})"
    rows.append(dict(claim_id=f"PX2-D-OWN28-{y}", quantity=f"ASML immersion scanners to Chinese-owned fabs in China, {y}: the committee total less the multinational provinces' immersion-priced imports (CTS Table 28, province rule)",
                     item=f"china.duvi_imports.chinese_owned.t28.{y}", value=f"{c:g}", low=f"{lo:g}", high=f"{hi:g}", unit="systems", uncertainty_type="derived bound", as_of=y,
                     source_title="Lane PX2b, research/PX2/claims_px2b_15.csv (make_claims_px2b_15.py)", url="local:research/PX2/claims_px2b_15.csv", date="2026-12",
                     page_or_figure=f"PX2-CTS28-001..003, year {y}",
                     quote=f"total {t:.2f}; Shaanxi {sx}, Liaoning {ln}, Jiangsu {js}; subtraction {sub_c:.2f} ({sub_lo:.2f}-{sub_hi:.2f})",
                     source_type="computed from primaries and a CTS relay", provenance="independent", grade="C",
                     derivation=(f"{txt} = {t:.2f}, less Shaanxi + Liaoning + j x Jiangsu of CTS Table 28 (central: P50s, j 0.85 = {sub_c:.2f}; "
                                 f"high subtraction: P90s, j 1.00 = {sub_hi:.2f}) -> {c:g}; low = total - high subtraction = {lo:g}; high = total (no subtraction) = {hi:g}"),
                     depends_on=dep + ";PX2-CTS28-001;PX2-CTS28-002;PX2-CTS28-003", verifier_status="unverified", supersedes=f"PX2-D-OWN-{y}",
                     notes=("Grade C: Table 28 is CTS's price-based mixture split. Customs (calendar) years are not ASML's fiscal years; 3 of 22 NXT:2050i "
                            "are unassigned in CTS Table 27. Jiangsu includes Hua Hong Wuxi (Chinese-owned), allowed for by j. Lane PX2b, D-RS-PX2-15."),
                     capture_id=""))
cts184 = 16 + 21 + 57 + 90
s_c, s_lo, s_hi = (sum(own[y][i] for y in own) for i in (1, 0, 2))
n_c, n_lo, n_hi = 343 - cts184 + s_c + 47, 343 - cts184 + s_lo + 47, 343 - cts184 + s_hi + 47
rows.append(dict(claim_id="PX2-D-NW0-CTSFIX2", quantity="litho.N_W0's central with CTS's 2021-24 Table 38 counts (184, 'to the PRC') swapped for the Chinese-owned counts on the Table 28 basis, plus the 47 of 2026Q2-Q4",
                 item="china.duvi_stock.chinese_owned.2027q1.cts_corrected.t28", value=f"{n_c:.1f}", low=f"{n_lo:.1f}", high=f"{n_hi:.1f}", unit="systems",
                 uncertainty_type="derived bound", as_of="2027Q1", source_title="Lane PX2b, research/PX2/claims_px2b_15.csv (make_claims_px2b_15.py)",
                 url="local:research/PX2/claims_px2b_15.csv", date="2026-12", page_or_figure="PX2-D-OWN28-2021..2024",
                 quote=f"343 - 184 + {s_c:.2f} ({s_lo:.2f}-{s_hi:.2f}) + 47", source_type="computed from primaries and a CTS relay", provenance="independent", grade="C",
                 derivation=f"343 (PT-CTS-101) - 184 (CTS Table 38, 2021-24) + {s_c:.2f} (PX2-D-OWN28-2021..2024 centrals; lows {s_lo:.2f}, highs {s_hi:.2f}) + 47 (the row's 2026Q2-Q4 judgement)",
                 depends_on="PT-CTS-101;PX2-D-OWN28-2021;PX2-D-OWN28-2022;PX2-D-OWN28-2023;PX2-D-OWN28-2024", verifier_status="unverified",
                 supersedes="PX2-D-NW0-CTSFIX", notes="litho.N_W0's census correction on the like-for-like basis (D-RS-PX2-15). Lane PX2b.", capture_id=""))
with open(ROOT / "research/PX2/claims_px2b_15.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, COLS)
    w.writeheader()
    for r in rows:
        w.writerow({k: r.get(k, "") for k in COLS})
# ---- the per-province table (note 200 item 1) --------------------------------------------------------------------------------------
ev = {r["evidence_id"]: r for r in csv.DictReader(open(ROOT / "evidence/tables/evidence.csv", newline=""))}
PER = [str(y) for y in range(2015, 2026)] + ["2026Q1"]
v37 = {}
for eid, name in (("PX3-R-001", "Shaanxi"), ("PX3-R-002", "Liaoning"), ("PX3-R-003", "Jiangsu"), ("PX3-R-004", "China total")):
    nums = [float(x.replace(",", "")) for x in re.search(re.escape(name) + r" ((?:[\d,]+\.\d ){12})", ev[eid]["quote"] + " ").group(1).split()]
    v37[name] = dict(zip(PER, nums))
HH = {"2021": "Fab 7 (12-inch, 90-65/55nm) expanding to 65k wpm, completed 2022-08: 17 scanners of all types, whole fab (Q3-I-001, A); immersion count not separated",
      "2022": "Fab 7 expansion completed 2022-08 (Q3-I-001, Q3-I-091: phase 2.95k-wpm-x10 expansion CIP closing)",
      "2023": "Fab 7 complete; Fab 9 buildings only (CIP RMB 1.50bn, no transfers; Q3-I-091)",
      "2024": "Fab 9 tool move-in from 2024Q4, risk production end-2024 (Q3-I-092; RMB 8.73bn to fixed assets in 2024, Q3-I-091)"}
J = "our judgement, no source counts Hua Hong Wuxi's immersion tools: "
HH_EST = {"2021": J + "0 (0-1); Fab 7 runs 90-65/55nm, dry / KrF layers", "2022": J + "0 (0-1); Table 28 shows no Jiangsu immersion that year",
          "2023": J + "0 (0-1); no Fab 9 tools until 2024Q4", "2024": J + "1 (0-2) of Jiangsu's 2 (P50); Fab 9 tool move-in 2024Q4"}
cols = ["year", "basis", "total_tools", "shaanxi", "liaoning", "jiangsu", "jiangsu_x0.70", "jiangsu_x0.85", "jiangsu_x1.00",
        "subtraction_low", "subtraction_central", "subtraction_high", "chinese_owned_low", "chinese_owned_central", "chinese_owned_high",
        "huahong_wuxi_flag", "huahong_wuxi_immersion_best_estimate", "source"]
for y, (t, _, _) in TOT.items():
    tv = v37["China total"][y]
    k = t / tv          # tools per USD m of all-lithography value, that year (the Table 37 method)
    sx, ln, js = (v37[p][y] * k for p in ("Shaanxi", "Liaoning", "Jiangsu"))
    s37 = (sx + ln + 0.70 * js, sx + ln + 0.85 * js, sx + ln + 1.00 * js)
    tab.append([y, "Table 37 (value, all lithography; superseded)", f"{t:.2f}", f"{sx:.2f}", f"{ln:.2f}", f"{js:.2f}", f"{0.70 * js:.2f}", f"{0.85 * js:.2f}", f"{js:.2f}",
                f"{s37[0]:.2f}", f"{s37[1]:.2f}", f"{s37[2]:.2f}", f"{t - s37[2]:.2f}", f"{t - s37[1]:.2f}", f"{t - s37[0]:.2f}",
                "Jiangsu holds Hua Hong Wuxi (Chinese-owned)", HH_EST[y], "PX3-R-001..004 (CTS Table 37 relay, C); tools = total x province value / China value"])
    o = own[y]
    sxp, lnp, jsp = t28["Shaanxi"][y], t28["Liaoning"][y], t28["Jiangsu"][y]
    tab.append([y, "Table 28 (immersion-priced units; applied)", f"{t:.2f}", "/".join(f"{x:g}" for x in sxp), "/".join(f"{x:g}" for x in lnp), "/".join(f"{x:g}" for x in jsp),
                f"{0.70 * jsp[0]:.2f}", f"{0.85 * jsp[1]:.2f}", f"{1.00 * jsp[2]:.2f}", f"{o[4]:.2f}", f"{o[3]:.2f}", f"{o[5]:.2f}", f"{o[0]:g}", f"{o[1]:g}", f"{o[2]:g}",
                "Jiangsu holds Hua Hong Wuxi (Chinese-owned): " + HH[y], HH_EST[y],
                "PX2-CTS28-001..003 (CTS Table 28, C), P10/P50/P90; low subtraction P10s x j 0.70, central P50s x 0.85, high P90s x 1.00"])
with open(ROOT / "validation/restructure/px/px2b_subtraction.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(cols)
    w.writerows(tab)
for y in own:
    print(y, own[y])
print("N_W0", round(n_c, 2), round(n_lo, 2), round(n_hi, 2))
