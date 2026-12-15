"""Writes research/PT/claims_primary.csv (lane PT, D-RS-PT-01): the primary sources behind the CTS figures the model's parameters use,
each read from an evkit capture, and CTS's own adjustments and judgements as separate rows graded as CTS's judgement (C).

Sums over Epoch's dataset rows are computed here from the captured CSVs (the store path below; no number typed by hand) and stated in
`derivation`; the quote is one of the rows summed, as in research/D1E/make_claims_primary.py.
Run from the repository root: python research/PT/make_claims_primary.py
"""
import csv
import glob
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
STORE = ROOT / "evidence" / "evkit" / "store"
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
rows = []


def payload(cid):
    return glob.glob(str(STORE / cid[2:4] / cid / "payload.*"))[0]


def r(cid, base, item, quantity, value, low, high, unit, ut, as_of, page, quote, notes, grade=None, derivation="", depends=""):
    b = dict(base)
    if grade:
        b["grade"] = grade
    rows.append(dict(claim_id=cid, item=item, quantity=quantity, value=value, low=low, high=high, unit=unit, uncertainty_type=ut,
                     as_of=as_of, page_or_figure=page, quote=quote, notes=notes, derivation=derivation, depends_on=depends,
                     verifier_status="unverified", **b))


def src(title, url, date, stype, grade, cap, prov="independent"):
    return dict(source_title=title, url=url, date=date, source_type=stype, provenance=prov, grade=grade, capture_id=cap)


def g(x, n=4):
    return f"{x:.{n}g}"


# --- sources ------------------------------------------------------------------------------------------------------------------
CTS = src("Center for Technology & Statecraft, A US-China Net Assessment in AI Compute (web report, read 2026-12-04)",
          "https://techstatecraft.org/compute", "2026-12", "think tank report", "C", "C-0cb1973876a911b4")
EPS = src("Epoch AI, AI chip sales data, timelines by chip (CSV, estimates generated 2026-11-24, read 2026-12-05)",
          "https://epoch.ai/data/ai_chip_sales_timelines_by_chip.csv", "2026-11", "research organisation dataset", "B", "C-efd7a5221d1a2772")
EPI = src("Epoch AI, AI chip imports data by country (CSV, read 2026-12-05)", "https://epoch.ai/data/ai_chip_trade/ai_chip_trade_by_country.csv",
          "2026-11", "research organisation dataset", "B", "C-a235b5d821dc70d7")
EPO = src("Epoch AI, AI Chip Owners: methodology (read 2026-12-05)", "https://epoch.ai/data/ai-chip-owners-documentation/methodology",
          "2026-11", "research organisation methodology", "B", "C-f99724d3cc7344c1")
NVGB = src("NVIDIA, GB300 NVL72 product page, specifications (read 2026-12-05)", "https://www.nvidia.com/en-us/data-center/gb300-nvl72/",
           "2026-12", "company product specification", "A", "C-6ef023e77e61989a")
NVH = src("NVIDIA, H100 Tensor Core GPU product page, specifications (read 2026-12-05)", "https://www.nvidia.com/en-us/data-center/h100/",
          "2026-12", "company product specification", "A", "C-5123799686e80cf1")
FERC = src("Federal Energy Regulatory Commission, 2025 State of the Markets (staff report, Mar 2026)",
           "https://www.ferc.gov/sites/default/files/2026-03/26_State-of-the-Market_0324_1430.pdf", "2026-03", "government report", "A",
           "C-9473f6cca9889c1e")
SAM = src("SemiAnalysis, Everyone says datacenter moratoriums ... (newsletter, public part, 2026, read 2026-12-05)",
          "https://newsletter.semianalysis.com/p/everyone-says-datacenter-moratoriums", "2026-11", "industry analyst newsletter", "B",
          "C-95871481f7c5b98c")
SAE = src("SemiAnalysis, AI Datacenter Energy Dilemma - Race for AI Datacenter Space (newsletter, public part, Mar 2024, read 2026-12-05)",
          "https://newsletter.semianalysis.com/p/ai-datacenter-energy-dilemma-race", "2024-03", "industry analyst newsletter", "B",
          "C-7719a32e684e16f1")
SA27 = src("SemiAnalysis, Datacenters 2027: The Year of Acceleration, +50GW in a Single Year (newsletter, public part, read 2026-12-05)",
           "https://newsletter.semianalysis.com/p/datacenters-2027-the-year-of-acceleration", "2026-11", "industry analyst newsletter", "B",
           "C-ccb32eb1f88eacf4")

# --- Epoch's chip-sales rows (US designers: Nvidia, AMD, Google, Amazon) ---------------------------------------------------------
eps = pd.read_csv(payload("C-efd7a5221d1a2772"), parse_dates=["Start date"])
eps["y"], eps["q"] = eps["Start date"].dt.year, eps["Start date"].dt.quarter
US_DES = ["Nvidia", "AMD", "Google", "Amazon"]
us = eps[eps["Chip manufacturer"].isin(US_DES)]
H = "Compute estimate in H100e (median)"
yr = us.groupby("y")[H].sum()
yq = us.groupby(["y", "q"])[H].sum().unstack()
allq = eps.groupby(["y", "q"])[H].sum().unstack()
jansep = (allq[[1, 2, 3]].sum(axis=1) / allq.sum(axis=1))
b300 = eps[eps.Name == "Q3 2025 - B300"].iloc[0]
H_PER_B300 = b300[H] / b300["Number of Units"]
r200 = eps[eps.Name == "Q3 2026 - R200"].iloc[0]
R200_B300E = r200[H] / r200["Number of Units"] / H_PER_B300
# Jan-Sep 2026: Q3 rows missing (AMD, Amazon) or marked incomplete (Google) carried at the designer's Q2 total
q3_26 = us[(us.y == 2026) & (us.q == 3)]
q2_26 = us[(us.y == 2026) & (us.q == 2)].groupby("Chip manufacturer")[H].sum()
q3_by = q3_26[q3_26["Incomplete"] != True].groupby("Chip manufacturer")[H].sum()  # noqa: E712 (the CSV's flag is True or empty)
q3_fill = sum(q3_by.get(m, 0.0) if m == "Nvidia" else max(q3_by.get(m, 0.0), q2_26.get(m, 0.0)) for m in US_DES)
js26_pub = yq.loc[2026, [1, 2, 3]].sum()
js26_fill = yq.loc[2026, [1, 2]].sum() + q3_fill
line = lambda name: next(l.rstrip("\n") for l in open(payload("C-efd7a5221d1a2772"), encoding="utf-8") if l.startswith(name + ","))

epn = ("Epoch's per-chip rows summed for the US designers it covers (Nvidia, AMD, Google TPU, Amazon Trainium; not Meta MTIA, Microsoft "
       "Maia or Intel Gaudi, which TrendForce counts). Epoch estimates units from company revenue disclosures, analyst and press reports (its "
       "methodology); TrendForce is not among its stated sources, so it is independent of CTS's TrendForce base. H100e = dense 8-bit compute "
       f"relative to an H100 (a B300 row gives {H_PER_B300:.4f} H100e a unit, NVIDIA's dense FP8 ratio, PT-P-003).")
for y, cid in ((2023, "PT-P-004"), (2024, "PT-P-005"), (2025, "PT-P-006")):
    q4name = {2023: "Q4 2023 - H100/H200", 2024: "Q4 2024 - H100/H200", 2025: "Q4 2025 - B300"}[y]
    r(cid, EPS, f"west.us_designers.ai_chip_sales.h100e.{y}", f"AI chips sold by US designers in {y}, H100e (Epoch; B300e = H100e / {H_PER_B300:.4f})",
      f"{yr[y]:.0f}", "", "", "H100e", "point", str(y), f"rows of Nvidia, AMD, Google and Amazon with start dates in {y}", line(q4name),
      epn + f" In B300e: {yr[y] / H_PER_B300:,.0f}; CTS's TrendForce-based total for US designers that year: "
      f"{ {2023: '590,000', 2024: '2,200,000', 2025: '6,300,000'}[y]} B300e (PT-CTS-{y - 2020:03d}), so Epoch / TrendForce = "
      f"{yr[y] / H_PER_B300 / {2023: 590000, 2024: 2200000, 2025: 6300000}[y]:.3f}.",
      derivation=f"sum of column '{H}' over the CSV's rows with Chip manufacturer in {US_DES} and Start date in {y}")
r("PT-P-007", EPS, "west.us_designers.ai_chip_sales.h100e.2026_jan_sep", "AI chips sold by US designers, Jan-Sep 2026, H100e (Epoch; incomplete Q3 rows carried at Q2)",
  f"{js26_fill:.0f}", f"{js26_pub:.0f}", "", "H100e", "range stated", "2026Q3", "rows of Nvidia, AMD, Google and Amazon with start dates 2026-01-01 to 2026-07-01",
  line("Q3 2026 - B300"),
  epn + f" Value: Q1-Q2 as published plus Q3 with the rows that are missing (AMD, Amazon) or marked Incomplete (Google) carried at that "
  f"designer's Q2 total; low: the rows as published ({js26_pub:,.0f}). In B300e: {js26_fill / H_PER_B300:,.0f} ({js26_pub / H_PER_B300:,.0f}). "
  f"Against CTS's TrendForce-based 2026 forecast for US designers (17,000,000 B300e, PT-CTS-006) at CTS's own Jan-Sep share (65% of a year's "
  f"sales by Sep, USC1-CTS-019; Epoch's 2023-25 shares PT-P-008..010): Epoch / TrendForce = {js26_fill / H_PER_B300 / (17e6 * 0.65):.3f} "
  f"({js26_pub / H_PER_B300 / (17e6 * 0.65):.3f} as published). Nvidia's rows are complete to Q3 2026.",
  derivation=f"sum of column '{H}' over the CSV's US-designer rows with Start date in 2026Q1-Q3; Q3 rows missing or Incomplete replaced by the designer's Q2 sum")
r("PT-P-003", EPS, "h100e_per_unit.b300", "Epoch's compute per B300 in H100e (dense 8-bit), from its Q3 2025 B300 row", g(H_PER_B300, 6), "", "",
  "H100e per B300", "point", "2025Q3", "row Q3 2025 - B300", line("Q3 2025 - B300"),
  "Compute estimate in H100e (median) / Number of Units; the same for every B300 row. Independent of CTS's 'about 2.5'.",
  derivation="1369166.0 / 541916 (columns Compute estimate in H100e (median) and Number of Units)")
r("PT-P-018", EPS, "b300e_per_unit.r200", "Epoch's compute per Rubin (R200) in B300e (its H100e per R200 / its H100e per B300)", g(R200_B300E, 4), "", "",
  "B300e per R200", "point", "2026Q3", "row Q3 2026 - R200", line("Q3 2026 - R200"),
  "Primary-side check of CTS's 3.5 B300e a Rubin (behind its 85 B300e per 3nm wafer, USC1-CTS-031/032, PT-CTS-030).",
  derivation="(1295274.0 / 146477) / (1369166.0 / 541916)")
for y, cid in ((2023, "PT-P-008"), (2024, "PT-P-009"), (2025, "PT-P-010")):
    r(cid, EPS, f"west.ai_chip_sales.jan_sep_share.{y}", f"Share of a year's AI chip compute sold January-September, {y} (Epoch, all designers)",
      g(jansep[y], 3), "", "", "share", "point", str(y), f"rows with start dates in {y}", line({2023: "Q3 2023 - H100/H200", 2024: "Q3 2024 - H100/H200", 2025: "Q3 2025 - B300"}[y]),
      "The primary behind CTS's 59%, 62%, 68% and its 65% installed by year-end (USC1-CTS-019; west_core.install_lag_q).",
      derivation=f"sum of '{H}' over rows starting {y}Q1-Q3 / sum over rows starting in {y}")

# --- Epoch's chip-imports rows -----------------------------------------------------------------------------------------------------
epi = pd.read_csv(payload("C-a235b5d821dc70d7"))
CUM = "Cumulative compute capacity (H100e)"
QC = "Quarterly compute capacity (H100e)"
c26 = epi[epi.Quarter == "2026 Q2"].set_index("Country")[CUM]
h126 = epi[epi.Quarter.isin(["2026 Q1", "2026 Q2"])].groupby("Country")[QC].sum()
ALLIES = ["European Union", "United Kingdom", "Canada", "Australia", "New Zealand", "Japan", "South Korea", "Taiwan", "Norway", "Switzerland",
          "Iceland", "Turkey", "Ukraine", "Greenland", "Albania", "Bosnia and Herzegovina", "Montenegro", "North Macedonia", "Serbia", "Kosovo"]
al = c26.reindex(ALLIES).fillna(0).sum()
iline = next(l.rstrip("\n") for l in open(payload("C-a235b5d821dc70d7"), encoding="utf-8") if l.startswith("2026 Q2,United States,"))
ein = ("Customs-based arrivals of AI chips by country (Epoch's chip-imports data; a different method from CTS's, which allocates TrendForce's "
       "supply by AI data-centre MW added). CTS cites it as a check: 'Epoch's 72% of arrivals from 2022 through June 2026'.")
r("PT-P-012", EPI, "us.share_world_ai_chip_arrivals.cum_2026q2", "US share of world AI chip arrivals, cumulative 2022 to 2026Q2, H100e (Epoch)",
  g(c26["United States"] / c26.sum(), 4), "", "", "share", "point", "2026Q2", "rows 2026 Q2, all countries, column Cumulative compute capacity (H100e)",
  iline, ein + f" US {c26['United States']:,.0f} of {c26.sum():,.0f} H100e.", derivation="US cumulative H100e at 2026 Q2 / sum over all countries")
r("PT-P-013", EPI, "us.share_world_ai_chip_arrivals.2026h1", "US share of world AI chip arrivals, H1 2026, H100e (Epoch)",
  g(h126["United States"] / h126.sum(), 4), "", "", "share", "point", "2026H1", "rows 2026 Q1 and Q2, column Quarterly compute capacity (H100e)",
  iline, ein + " CTS: 'the United States took 78% of first-half 2026 arrivals'.", derivation="US quarterly H100e 2026Q1+Q2 / sum over all countries")
r("PT-P-019", EPI, "allies.share_world_ai_chip_arrivals.cum_2026q2", "US allies' share of world AI chip arrivals, cumulative to 2026Q2 (CTS's ally regions: Five Eyes ex-US, Europe, Japan / Korea / Taiwan), H100e (Epoch)",
  g(al / c26.sum(), 4), "", "", "share", "point", "2026Q2", "rows 2026 Q2 of the countries named in notes", iline,
  ein + f" Countries summed: {', '.join(ALLIES)} (those present in the data). {al:,.0f} H100e. CTS's allies at end-2026: 84.7 - 75 = 9.7% of world installed compute.",
  derivation="sum of the allied countries' cumulative H100e at 2026 Q2 / sum over all countries")

# --- primary sources: specs, power ---------------------------------------------------------------------------------------------
r("PT-P-001", NVGB, "gb300_nvl72.fp8_pflops_sparse", "GB300 NVL72 FP8 tensor throughput, 72 Blackwell Ultra GPUs, with sparsity (NVIDIA)", 720, "", "",
  "PFLOP/s", "point", "2026", "Specifications table", "72 NVIDIA Blackwell Ultra GPUs, 36 NVIDIA Grace CPUs ... FP8/FP6 Tensor Core 720 PFLOPS",
  "With sparsity (table footnote 1); dense per GPU = 720 / 72 / 2 = 5 PFLOP/s, CTS's 5,000 TFLOP/s B300 (the B300e definition).")
r("PT-P-002", NVH, "h100_sxm.fp8_tflops_sparse", "H100 SXM FP8 tensor throughput, with sparsity (NVIDIA)", 3958, "", "", "TFLOP/s", "point", "2026",
  "Specifications table", "FP8 Tensor Core * 3,958 teraFLOPS", "With sparsity (* in the table); dense 1,979. One B300e = (720 / 72) / 3.958 = 2.5265 H100e "
  "(sparsity cancels), against CTS's 'about 2.5' (USC1-CTS-018).")
r("PT-P-011", EPO, "lag.sale_to_deployment.quarters", "Epoch's lag from Nvidia's booking of chip revenue to deployment (CoreWeave case)", 1, 0.4, 1, "quarters",
  "range stated", "2025", "CoreWeave section", "We model a median lag of one quarter for Q1 and Q2 2025",
  "The analysis CTS cites for its one-quarter lag (USC1-CTS-019). Epoch shortens it to 0.8 quarters for Q3 2025 and 0.4 (about 5 weeks) for Q4 2025.")
r("PT-P-014", FERC, "us.data_centre_capacity_in_service.gw.end2025", "US in-service data-centre capacity at end-2025 (FERC staff, Yes Energy data)", 50, "", "",
  "GW", "lower bound", "end-2025", "p. 7, Figure 5",
  "Staff’s analysis in Figure 5 estimates that data centers with a collective capacity of more than 50 GW were in service at the end of 2025, representing 24% compound annual growth since 2020",
  "The source CTS uses for US data-centre additions in 2023-24 (USC1-CTS-028/029, 'converted from facility power to IT power'). The yearly "
  "additions CTS takes are bars of Figure 5, not written in the report's text; CTS's reading of them and its AI shares are CTS's judgement "
  "(PT-CTS-008). Facility capacity of all data centres, not AI only.")
r("PT-P-015", SAM, "us.data_centre_it_added.gw.2027", "US data-centre IT capacity delivered in 2027, SemiAnalysis Datacenter Industry Model", 38, "", "", "GW",
  "point", "2027", "body", "forecasts +38GW of Datacenter IT capacity delivered in the US in 2027, more than double that of 2026",
  "Public part of a paid model (granular data for clients only, not inspected). 'More than double that of 2026' puts 2026 below 19 GW: "
  "consistent with CTS's 18,000 MW median for 2026 (USC1-CTS-024), which CTS takes from SemiAnalysis; the 2026 figure itself is not "
  "in the public text.")
r("PT-P-016", SAE, "world.dc_critical_it.gw.2023_2026", "World data-centre critical IT demand 2023 -> 2026 and AI's part of the growth (SemiAnalysis, Mar 2024)",
  0.9, "", "", "share", "point", "2026",
  "body", "total Datacenter Critical IT Power demand will double from about 49 GW in 2023 to 96 GW by 2026, with 90% of the growth coming from AI-related demand",
  "World, not US. The US-specific projections CTS cites ('about 80% of additions' AI in 2025 and 2026) are in the subscriber part ('half is "
  "available to subscribers below'): paywalled, not inspected (no sign-in). Supports an AI share of additions near 0.8-0.9.")
r("PT-P-017", SA27, "ex_us.share_of_dc_build.2028", "SemiAnalysis's expectation that building outside the US gains share in 2028", "", "", "", "",
  "qualitative", "2028", "body",
  "the ex-US buildout is sharply accelerating in 2027, and we expect it to gain a lot of market share in 2028, largely driven by US challenges",
  "The basis CTS cites for the US share of AI capacity added falling to 76% in 2028 (USC1-CTS-030). The capacity additions by region behind "
  "CTS's 73-78% (and the 51.2 GW for 2027) are in charts and the paid model, not in the public text.")

# --- CTS's relays and judgements (graded C) --------------------------------------------------------------------------------------
A38 = ("Year of sale US designers, B300e Chinese designers, B300e US ÷ China US designers, bandwidth B300e Chinese designers, bandwidth B300e "
       "US ÷ China, bandwidth B300e 2022 250,000 11,000 23 460,000 18,000 26 2023 590,000 15,000 39 930,000 24,000 38 2024 2,200,000 68,000 32 "
       "3,300,000 110,000 30 2025 6,300,000 220,000 28 7,100,000 360,000 20 2026 (forecast) 17,000,000 450,000 39 15,000,000 820,000 19 2027 "
       "(forecast) 47,000,000 1,100,000 42 36,000,000 2,200,000 16")
tf = ("CTS's relay of TrendForce's purchased AI accelerator shipment data (October 2026 edition), converted by CTS to B300e with its AI "
      "Hardware Database. The primary is paywalled and was not inspected (no sign-in): graded C as a relay of a document we cannot check. "
      "Independent check: Epoch's chip-sales data (PT-P-004..007), which CTS says undercounts TrendForce by about 25%.")
US_S = {2022: 250000, 2023: 590000, 2024: 2200000, 2025: 6300000, 2026: 17000000, 2027: 47000000}
CN_S = {2022: 11000, 2023: 15000, 2024: 68000, 2025: 220000, 2026: 450000, 2027: 1100000}
for y in range(2022, 2028):
    fc = " 2026 and 2027 are TrendForce's forecasts (2027 under the export controls of Oct 2026)." if y >= 2026 else ""
    r(f"PT-CTS-{y - 2020:03d}", CTS, f"west.us_designers.ai_chip_sales.b300e.{y}.trendforce", f"US-designed AI chip sales, {y} (TrendForce via CTS)", US_S[y], "", "",
      "B300e", "point", str(y), "Appendix A, Table A38", A38, tf + fc)
    r(f"PT-CTS-{y - 2020 + 10:03d}", CTS, f"cn_designed.ai_chip_sales.b300e.{y}.trendforce_x135", f"Chinese-designed AI chip sales, {y} (TrendForce's Huawei + Cambricon via CTS x CTS's 1.35)",
      CN_S[y], "", "", "B300e", "point", str(y), "Appendix A, Table A38", A38,
      "TrendForce's Huawei + Cambricon (paywalled, via CTS; D1E-CTS-024/-027 on lane D1e's branch) times CTS's judgement of 1.35 (1.15-1.7) for "
      "the other designers, based on IDC unit shares via Reuters, Enflame's prospectus and MetaX's annual report (D-RS-D1E-04 item 2). "
      "Graded C: a relay of a paywalled source times CTS's judgement." + fc)
r("PT-CTS-020", CTS, "trendforce.band_80pct", "CTS's judgement: TrendForce's yearly totals within 25% of actual sales with 80% probability", 0.25, "", "",
  "share", "point", "2026", "Appendix A, Monte Carlo",
  "We think it is 80% likely the TrendForce yearly totals for the world and for Huawei and Cambricon are within 25% of actual sales.",
  "CTS's judgement (no source given); its own check against Epoch: 'Epoch undercounts AI chip production relative to TrendForce by about 25%'. "
  "Epoch / TrendForce by year: PT-P-004..007.")
r("PT-CTS-021", CTS, "us.ai_share_dc_added.2026", "CTS's AI share of US data-centre capacity added in 2026 (on SemiAnalysis)", 0.85, 0.55, 0.9, "share",
  "range stated", "2026", "Appendix A, Table A29", "United States 10,000 18,000 21,600 55% 85% 90% 12.9 7.3–17.7",
  "CTS's judgement on SemiAnalysis's March 2024 projections (about 80% of US additions AI in 2025-26; the US figures paywalled, PT-P-016) "
  "and its 2026 IT additions (18 GW; PT-P-015). Same row as USC1-CTS-024/-026.")
r("PT-CTS-022", CTS, "us.share_ai_capacity_added_ex_china.2027_2028", "CTS's US share of AI capacity added outside China, 2027 (2028: 76%, 63-84%)", 0.82, 0.70, 0.87,
  "share", "range stated", "2027", "Appendix G, sidenote 116",
  "At 2026’s AI shares the US would take 84% of new AI capacity, and 81–82% if the AI share elsewhere rose again by 11 points, as it did from 2025 to 2026 (Table A30 of the same appendix), while the US share stayed at 85–90%. We use 82% (70–87%). For 2028, SemiAnalysis expects building outside the US to “gain a lot of market share in 2028, largely driven by US challenges” and its projected capacity additions implies a US share of 73–78% in 2028; we use 76% (63–84%).",
  "CTS's judgement on SemiAnalysis's forecasts (51.2 GW outside China and 38 GW in the US in 2027, PT-P-015, PT-P-017; the 2028 additions "
  "by region in charts and the paid model, not inspected). Same text as USC1-CTS-030.")
r("PT-CTS-030", CTS, "b300e_per_wafer.n4_n3", "CTS's compute per wafer: B300 about 24 B300e per 4nm-class wafer (Rubin about 85 per 3nm)", 24, "", "",
  "B300e per wafer", "point", "2026", "Appendix G, sidenote 117",
  "A B300 has two dies of about 800 mm², like the B100 in the DUVi report (Figure 4); a wafer holds 63, with 77% yield at the same defect density, which makes 24 B300s. A Rubin has two compute dies of about the same size, at 3.5 B300e",
  "CTS's computation (graded C): dies per wafer and yield from its DUVi report's Tables 17-18 and an assumed defect density; die areas "
  "'about 800 mm²' not sourced in the text. Rubin: 24 x 3.5 = 84, about 85; Epoch's R200 rows give 3.5 B300e a unit (PT-P-018).")

out = Path(__file__).with_name("claims_primary.csv")
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS, quoting=csv.QUOTE_MINIMAL)
    w.writeheader()
    for row in rows:
        w.writerow({k: row.get(k, "") for k in COLS})
print(len(rows), "rows ->", out)
print(f"Epoch US H100e by year: {yr.round(0).to_dict()}; Jan-Sep 2026 published {js26_pub:,.0f} filled {js26_fill:,.0f}; jan-sep shares {jansep.round(3).to_dict()}")
print(f"H100e per B300 {H_PER_B300:.5f}; R200 B300e {R200_B300E:.3f}; US share cum {c26['United States'] / c26.sum():.4f}; allies {al / c26.sum():.4f}")
