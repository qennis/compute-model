"""Writes research/PX1/claims_px1_c.csv (lane PX1, D-RS-PX1-DEV-02 / D-RS-PX1-05): NVIDIA's own unit statements (GTC Washington
keynote, 28 Oct 2025; GTC 2026 keynote), Epoch's caveats on its price model, the anchored NVIDIA revenue per B300e (Epoch's mix
and prices used only to split between NVIDIA's unit anchors), Broadcom's AI revenue by quarter and the XPU / customer shares, and
NVIDIA's supply commitments. Read from evkit captures.
Run from the repository root: python research/PX1/make_claims_px1_c.py
"""
import csv
import json
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parent
STORE = Path("evidence/evkit/store")
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
K = 2.52653          # Epoch's H100e per B300 (PT-P-003; NVIDIA's dense FP8 5 / 1.979 PF)
rows = []


def payload(cid):
    return next((STORE / cid[2:4] / cid).glob("payload.*"))


def r(cid, base, item, quantity, value, unit, as_of, page, quote, notes, low="", high="", ut="point", derivation="", depends=""):
    rows.append(dict(claim_id=cid, item=item, quantity=quantity, value=value, low=low, high=high, unit=unit, uncertainty_type=ut,
                     as_of=as_of, page_or_figure=page, quote=quote, notes=notes, derivation=derivation, depends_on=depends,
                     verifier_status="unverified", **base))


def src(title, url, date, stype, grade, cap, prov="independent"):
    return dict(source_title=title, url=url, date=date, source_type=stype, provenance=prov, grade=grade, capture_id=cap)


GTCDC = src("NVIDIA, GTC Washington DC keynote by Jensen Huang, 28 Oct 2025 (full transcript as published by Investing.com)",
            "https://www.investing.com/news/transcripts/nvidia-at-gtc-october-accelerating-ai-and-computing-innovation-93CH-4314585",
            "2025-10-28", "company statement (CEO keynote; verbatim transcript relayed by a financial news site)", "A",
            "C-debb0cc39d743315")
GTC26 = src("NVIDIA, Transcript: NVIDIA GTC 2026 Keynote with Jensen Huang (published by NVIDIA)",
            "https://www.nvidia.com/gtc/keynote/transcript.md", "2026-03", "company statement (CEO keynote; NVIDIA's own transcript)", "A",
            "C-7017c22d2d051aab")
WCCF = src("Wccftech, NVIDIA's CEO 'Misspoke' About $500 Billion Revenue From Blackwell + Rubin In Next Five Quarters (29 Oct 2025)",
           "https://wccftech.com/nvidia-ceo-jensen-huang-misspoke-about-500-billion-revenue-from-blackwell-rubin/", "2025-10-29",
           "trade press (relaying a company clarification)", "C", "C-a4aca15bb8292fe4")
EPM = src("Epoch AI, AI Chip Sales: methodology (read 2026-12-05)", "https://epoch.ai/data/ai-chip-sales-documentation/methodology",
          "2026-11", "research organisation methodology", "B", "C-302a904e832b3cb6")
EPS = src("Epoch AI, AI chip sales data, timelines by chip (CSV, estimates generated 2026-11-24, read 2026-12-05)",
          "https://epoch.ai/data/ai_chip_sales_timelines_by_chip.csv", "2026-11", "research organisation dataset", "B", "C-efd7a5221d1a2772")
SECA = "https://www.sec.gov/Archives/edgar/data/1730168/"
AV1 = src("Broadcom Inc., press release on first quarter fiscal 2026 results (Form 8-K exhibit 99.1, 4 Mar 2026)",
          SECA + "000173016826000011/avgo-02012026x8kxex99.htm", "2026-03-04", "company filing (SEC 8-K exhibit)", "A", "C-55e6e3cdb3fdef3c")
AV2 = src("Broadcom Inc., press release on second quarter fiscal 2026 results (Form 8-K exhibit 99.1, 3 Jun 2026)",
          SECA + "000173016826000051/avgo-05032026x8kxex99.htm", "2026-06-03", "company filing (SEC 8-K exhibit)", "A", "C-95f0bc18cc555c44")
AV3 = src("Broadcom Inc., press release on third quarter fiscal 2026 results (Form 8-K exhibit 99.1, 2 Sep 2026)",
          SECA + "000173016826000076/avgo-08022026x8kxex99.htm", "2026-09-02", "company filing (SEC 8-K exhibit)", "A", "C-880de79e7049b60b")
C327 = src("NVIDIA, CFO Commentary on Third Quarter Fiscal 2027 Results (Form 8-K exhibit)",
           "https://www.sec.gov/Archives/edgar/data/1045810/000104581026000088/q3fy27cfocommentary.htm", "2026-11-17",
           "company filing (SEC 8-K exhibit)", "A", "C-c0cbf99b88e3f211")

# --- NVIDIA's own unit statements ------------------------------------------------------------------------------------------
r("PX1-P-201", GTCDC, "nvidia.hopper_gpus_lifetime_ex_china", "NVIDIA Hopper GPUs shipped over the generation's life, excluding China (CEO)",
  4000000, "GPUs", "2025-10-28", "keynote, 'Hopper's entire life'",
  "This doesn’t include China and and and Asia, so this is just the West. Okay? This is just we’re excluding China. So Hopper, in its "
  "entire life, 4,000,000 GPUs.",
  "H100 / H200 (Hopper is one die a package, so GPUs = packages), through about October 2025. The slide's revenue figure (about 100 "
  "billion USD, as Epoch reads it, PX1-P-207) is not in the spoken text. A round number: Epoch reads both figures as rounded.")
r("PX1-P-202", GTCDC, "nvidia.blackwell_dies_shipped_to_oct2025", "NVIDIA Blackwell GPU dies shipped in the first 3.5 quarters of production (CEO)",
  6000000, "GPU dies", "2025-10-28", "keynote, after 'Half a trillion dollars worth so far'",
  "we’ve already shipped 6,000,000 of the Blackwells in the first several quarters, I guess, the first four quarters of production, "
  "three and a half quarters of production.",
  "Two dies a package ('each one of the Blackwells has two GPUs in it in one large package', the same passage): 3,000,000 packages "
  "= 3,000,000 B300e (B200 and B300 are each one B300e). Production from about November 2024, so 3.5 quarters reach about "
  "October 2025 (Epoch reads it as 'through October 2025'); excluding China, as the passage says.")
r("PX1-P-203", GTCDC, "nvidia.blackwell_rubin_gpus_2025_2026", "NVIDIA Blackwell and early Rubin GPU dies, 2025 through 2026, against about 500 billion USD (CEO)",
  20000000, "GPU dies", "2025-10-28", "keynote, the same passage",
  "So the next five quarters, there’s 500,000,000 500,000,000,000, half a trillion dollars.",
  "The passage goes on: 'Blackwell, each one of the Blackwells has two GPUs in it in one large package. 20,000,000 GPUs of black "
  "walls in the early parts of Rubin.' 20 million dies = about 10 million packages, excluding China, on the business 'on the books' "
  "for calendar 2025-2026 ('visibility into half a trillion dollars of cumulative Blackwell and early ramps of Rubin through "
  "2026'). NVIDIA later said the 500 billion includes networking and runs over 2025-2026 (PX1-P-206). A forward statement (bookings "
  "and visibility at the time), used as a cross-check on the units, not as an input.")
r("PX1-P-204", GTC26, "nvidia.blackwell_rubin_demand_2025_2026", "NVIDIA's Blackwell and Rubin demand and purchase orders through 2026, as restated at GTC 2026 (CEO)",
  500, "USD billion", "2026-03", "keynote, 'Inference Inflection Drives Strong Growth'",
  "We saw $500 billion of very high confidence demand and purchase orders for Blackwell and Rubin through 2026.",
  "NVIDIA's own transcript restating the GTC Washington figure (PX1-P-203).")
r("PX1-P-205", GTC26, "nvidia.blackwell_rubin_revenue_2025_2027_floor", "NVIDIA's Blackwell and Rubin demand through 2027, 'at least' (CEO, GTC 2026)",
  1000, "USD billion", "2026-03", "keynote, 'Inference Inflection Drives Strong Growth'",
  "I see through 2027. At least $1 trillion.",
  "The CEO's 'at least' (GTC 2026); the CFO's later wording (Q1 fiscal 2027 call, PX1-P-010) is 'the $1 trillion in Blackwell and "
  "Rubin revenue we foresee from 2025 through calendar 2027', without 'at least'. Read as a floor on Blackwell + Rubin Data Center "
  "revenue for calendar 2025-2027 (the lane's reading; standalone Vera CPUs and LPX are said to come on top).")
r("PX1-P-206", WCCF, "nvidia.blackwell_rubin_500bn_scope", "Scope of NVIDIA's 500 billion: cumulative 2025-2026 shipments, networking included (NVIDIA's clarification, as relayed)",
  500, "USD billion", "2025-10-29", "article",
  "the amount factors in \"total cumulative shipments\" of Blackwell + Rubin products over 2025–2026, and it also includes networking products",
  "Trade press relaying NVIDIA's clarification; grade C. Used only to read PX1-P-203 (the 20 million dies go with Data Center "
  "revenue including networking).")

# --- Epoch's caveats on its own price model ---------------------------------------------------------------------------------
r("PX1-P-207", EPM, "epoch.nvidia_model_vs_ceo_units", "Epoch's NVIDIA model against the CEO's unit statements: Blackwell GPUs through October 2025",
  2540000, "GPUs", "2026-11", "Reconciling with Jensen Huang's volume disclosures",
  "Our model puts overall Nvidia GPU shipments through October 2025: 4.3 million H100s, excluding A800s, H800s 2.54 million "
  "Blackwell GPUs (1.6M B200s and 940k B300s) through October 2025 These aren’t perfectly consistent, especially the Blackwell "
  "total which is ~15% lower than 3 million",
  "Epoch's text (an earlier vintage than its 24 Nov 2026 CSV, which gives 2.65 million through October: PX1-P-210). Among the "
  "causes it lists: 'Our Blackwell price estimates could be slightly too high in general'. Its Hopper prices were set with the CEO's "
  "figure in view (PX1-P-208), so its 4.3 million against 4 million is not an independent check.")
r("PX1-P-208", EPM, "epoch.nvidia_hopper_price_adjusted_to_ceo", "Epoch's Hopper price for 2025, adjusted upwards for the CEO's disclosure (USD)",
  25600, "USD", "2025", "Chip prices, H100, price table",
  "2025 22k 30k ~25.6k Entire H100 server costs reportedly in low 20k range by 2025, but H200s are more expensive. Adjusted upwards "
  "due to possible server revenue and CEO’s volume disclosure.",
  "The same note stands against 2024 (28.2k). Epoch's H100 section opens with the disclosure ('Nvidia made a total of $100B in "
  "revenue from selling 4 million Hopper GPUs through October 2025 (excluding China)').", low=22000, high=30000, ut="range")

# --- Epoch's CSV: cumulative units to the anchors, and anchored revenue per B300e ---------------------------------------------
d = pd.read_csv(payload("C-efd7a5221d1a2772"))
raw = open(payload("C-efd7a5221d1a2772"), encoding="utf-8").read().splitlines()
rawline = lambda name: next(x for x in raw if x.startswith(name + ","))   # noqa: E731
d["y"] = d["Start date"].str[:4].astype(int)
d["q"] = (d["Start date"].str[5:7].astype(int) - 1) // 3 + 1
H = "Compute estimate in H100e (median)"
nv = d[d["Chip manufacturer"] == "Nvidia"].copy()
gen = {"H100/H200": "H", "B200": "B", "B300": "B", "R200": "R"}
nv["g"] = nv["Chip type"].map(gen).fillna("O")
w = nv.apply(lambda x: 1.0 if (x.y, x.q) < (2025, 4) else (1 / 3 if (x.y, x.q) == (2025, 4) else 0.0), axis=1)
cumH = round(float((nv["Number of Units"] * w)[nv.g == "H"].sum()))
cumB = round(float((nv["Number of Units"] * w)[nv.g == "B"].sum()))
r("PX1-P-209", EPS, "epoch.nvidia_hopper_units_to_oct2025", "Epoch's H100 / H200 units sold through October 2025 (CSV)", cumH, "GPUs",
  "2025-10", "Nvidia rows 'H100/H200', 2022Q1 to 2025Q3 plus a third of 2025Q4", rawline("Q4 2025 - H100/H200"),
  "Sum of 'Number of Units' over the H100/H200 rows from Q1 2022 to Q3 2025, plus one third of Q4 2025 (October). Excludes A800, "
  "H800 and H20 (China), as the CEO's 4 million does.", derivation="sum(Number of Units) over Nvidia H100/H200 rows to 2025Q3 + "
  "Q4 2025 / 3")
r("PX1-P-210", EPS, "epoch.nvidia_blackwell_units_to_oct2025", "Epoch's Blackwell (B200 + B300) units sold through October 2025 (CSV)", cumB,
  "GPUs", "2025-10", "Nvidia rows 'B200' and 'B300', 2024Q4 to 2025Q3 plus a third of 2025Q4", rawline("Q4 2025 - B300"),
  "As PX1-P-209 for the B200 (with B100) and B300 rows. Epoch's text gives 2.54 million (an earlier vintage, PX1-P-207).",
  derivation="sum(Number of Units) over Nvidia B200 and B300 rows to 2025Q3 + Q4 2025 / 3")
kH, kB = 4e6 / cumH, 3e6 / cumB
k = {"H": kH, "B": kB, "R": kB, "O": 1.0}
PRICE = {"A100": {y: 12247 for y in range(2022, 2024)}, "A800": {y: 12247 for y in range(2022, 2024)},
         "H100/H200": {2022: 29600, 2023: 30700, 2024: 28200, 2025: 25600, 2026: 25600}, "H800": {2022: 29580, 2023: 29580},
         "H20": {2024: 12200, 2025: 11400}, "B200": {y: 37229 for y in (2024, 2025, 2026)}, "B300": {y: 43151 for y in (2025, 2026)},
         "R200": {2026: 75000}}
nv["rev"] = nv.apply(lambda x: x["Number of Units"] * PRICE[x["Chip type"]][x.y], axis=1)
nv["b3e"] = nv[H] / K
nv["b3e_anch"] = nv.b3e * nv.g.map(k)
ANCH = ("Units by chip times Epoch's model price for that chip and year (PX1-P-021..-027), summed, over the anchored B300e: each "
        "chip's 'Compute estimate in H100e (median)' / 2.52653 times the anchor factor of its generation: Hopper 4,000,000 / {cH:,} "
        "= {kH:.4f} (the CEO's 4 million, PX1-P-201, over Epoch's units to October 2025, PX1-P-209); Blackwell 3,000,000 / {cB:,} = "
        "{kB:.4f} (the CEO's 6 million dies = 3 million packages, PX1-P-202, over PX1-P-210); Rubin at Blackwell's factor (no unit "
        "statement of its own; the lane's choice: the same price model, the same correction); A100, A800, H800, H20 at 1 (no "
        "anchor). So the units rest on NVIDIA's revenue (A) and NVIDIA's unit statements (A); Epoch's prices and mix (B) only split "
        "between the anchors (within a generation, across quarters and across generations). Epoch's own caveats: its Blackwell count "
        "is '~15% lower than 3 million' and its Hopper prices were 'Adjusted upwards due to possible server revenue and CEO’s volume "
        "disclosure' (PX1-P-207, -208).").format(cH=cumH, kH=kH, cB=cumB, kB=kB)
PA = {}
for y in range(2022, 2026):
    g = nv[nv.y == y]
    PA[str(y)] = round(float(g.rev.sum() / g.b3e_anch.sum()))
    r(f"PX1-P-{211 + y - 2022}", EPS, f"nvidia.compute_revenue_per_b300e_anchored.{y}",
      f"NVIDIA compute revenue per B300e sold in {y}, anchored on NVIDIA's unit statements (USD per B300e)", PA[str(y)], "USD per B300e",
      str(y), f"Nvidia rows with start dates in {y}", rawline(g.iloc[-1]["Name"]), ANCH,
      derivation=f"sum(units x price) / sum(H100e / 2.52653 x anchor factor) over the CSV's Nvidia rows in {y}",
      depends="PX1-P-201;PX1-P-202;PX1-P-209;PX1-P-210;PX1-P-021;PX1-P-022;PX1-P-023;PX1-P-024;PX1-P-025;PX1-P-026;PX1-P-027")
for qq in range(1, 5):
    g = nv[(nv.y == 2026) & (nv.q == qq)]
    PA[f"2026Q{qq}"] = round(float(g.rev.sum() / g.b3e_anch.sum()))
    rub = float(g.rev[g.g == "R"].sum() / g.rev.sum())
    r(f"PX1-P-{214 + qq}", EPS, f"nvidia.compute_revenue_per_b300e_anchored.2026q{qq}",
      f"NVIDIA compute revenue per B300e sold in calendar 2026Q{qq}, anchored on NVIDIA's unit statements (USD per B300e)",
      PA[f"2026Q{qq}"], "USD per B300e", f"2026Q{qq}", f"Nvidia rows with start date in 2026Q{qq}", rawline(g.iloc[-1]["Name"]),
      ANCH + f" The quarter's own mix (Rubin {rub:.1%} of its revenue at Epoch's prices)."
      + (" Epoch's Q4 2026 rows are marked incomplete (part of the quarter); only their mix is used here: the quarter is priced at "
         "its own mix, not the year's average." if qq == 4 else ""),
      derivation=f"sum(units x price) / sum(H100e / 2.52653 x anchor factor) over the CSV's Nvidia rows in 2026Q{qq}",
      depends="PX1-P-201;PX1-P-202;PX1-P-209;PX1-P-210;PX1-P-021;PX1-P-022;PX1-P-026;PX1-P-027")
    PA[f"rubin_share_2026Q{qq}"] = round(rub, 4)

# --- Broadcom: AI semiconductor revenue by quarter; XPU and Google shares -----------------------------------------------------
r("PX1-P-220", AV1, "broadcom.ai_semiconductor_revenue.q1fy2026", "Broadcom AI semiconductor revenue, Q1 fiscal 2026 (Nov 2025 - Jan 2026)",
  8.4, "USD billion", "Q1 FY2026", "press release",
  "AI revenue of $8.4 billion grew 106% year-over-year, above our forecast, driven by robust demand for custom AI accelerators and AI networking",
  "Broadcom's quarter ended 1 Feb 2026.")
r("PX1-P-221", AV2, "broadcom.ai_semiconductor_revenue.q2fy2026", "Broadcom AI semiconductor revenue, Q2 fiscal 2026 (Feb - Apr 2026)",
  10.8, "USD billion", "Q2 FY2026", "press release",
  "Q2 semiconductor revenue from AI of $10.8 billion grew 143% year-over-year, above our forecast, driven by increasing demand for "
  "custom AI accelerators and AI networking", "Broadcom's quarter ended 3 May 2026.")
r("PX1-P-222", AV3, "broadcom.ai_semiconductor_revenue_outlook.q4fy2026", "Broadcom AI semiconductor revenue outlook, Q4 fiscal 2026 (Aug - Oct 2026)",
  21.7, "USD billion", "Q4 FY2026 (outlook, 2 Sep 2026)", "press release",
  "we expect AI semiconductor revenue to accelerate to $21.7 billion, up 236% year-over-year.",
  "Broadcom's quarter ends 1 Nov 2026. Q3 fiscal 2026 (May - Jul): 16.7 (PX1-P-108).")
r("PX1-P-223", EPM, "broadcom.xpu_share_of_ai_revenue", "Share of Broadcom's AI semiconductor revenue that is custom accelerators (XPUs), as Broadcom's management has said (Epoch relays)",
  0.675, "share", "2025-2026", "Google, TPU Spend",
  "on earnings calls, Broadcom’s leadership has said that XPUs account for roughly 65 - 70% of its AI semiconductor revenue",
  "The rest is AI networking. Central 0.675 = the midpoint.", low=0.65, high=0.70, ut="range")
r("PX1-P-224", EPM, "broadcom.google_share_of_asic_revenue.2026", "Google's share of Broadcom's custom-accelerator (ASIC) revenue in 2026 (HSBC, as Epoch relays)",
  0.78, "share", "2026", "Google, TPU Spend",
  "HSBC estimated that Google will make up 78% of Broadcom ASIC revenue for 2026",
  "An analyst estimate relayed: grade C for this use. Non-Google custom accelerators (Meta's MTIA and others; Anthropic's TPU purchases "
  "through Broadcom may sit on either side) are the other 22%. A cross-check on 2026 Q1-Q2 against Epoch's own Google TPU rows "
  "gives 19-31% non-Google.")
r("PX1-P-225", EPS, "google.tpu_v7_price_per_b300e", "Revenue per B300e of a TPU v7 (Epoch's price over its compute)", 12719, "USD per B300e",
  "2026", "row 'Q2 2026 - TPU v7'", rawline("Q2 2026 - TPU v7"),
  "Chip Cost 11,737 USD a TPU v7; 1,437,727 H100e / 616,658 units = 2.3315 H100e = 0.92281 B300e a unit; 11,737 / 0.92281 = "
  "12,719 USD per B300e. Used for every Broadcom XPU (non-Google customers' chips priced as TPUs: the lane's assumption).",
  derivation="11737 / (1437727 / 616658 / 2.52653)")
for nm in ("Q1 2026 - TPU v7", "Q1 2026 - TPU v6e", "Q2 2026 - TPU v6e", "Q2 2026 - TPU v8i"):
    rawline(nm)

# --- NVIDIA: supply commitments (for sales.2027's upper end) ------------------------------------------------------------------
r("PX1-P-226", C327, "nvidia.supply_capacity_commitments.fy2028", "NVIDIA supply and capacity commitments falling in fiscal 2028 (Feb 2027 - Jan 2028), as of 25 Oct 2026",
  203, "USD billion", "2026-10-25", "Commitments",
  "Future commitments by fiscal year as of October 25, 2026, were as follows: Remainder of 2027 2028 2029 2030 2031 2032 and "
  "thereafter Total (In billions) Supply and capacity $ 69  $ 203  $ 92  $ 10  $ 8  $ 8  $ 390",
  "Of 390 billion in all. Read against Q4 fiscal 2027's outlook gross margin of 71-72% (the same commentary), 203 billion of "
  "purchases consumed in the year would support about 203 / (1 - 0.715) = 712 billion USD of revenue: an inference (grade C), "
  "since commitments include capacity prepaid for later years.")
r("PX1-P-227", C327, "nvidia.gross_margin_outlook.q4fy2027", "NVIDIA GAAP gross margin outlook, Q4 fiscal 2027", 0.715, "share",
  "Q4 FY2027 (outlook)", "Outlook", "GAAP and non-GAAP gross margins are expected to be between 71.0% and 72.0%.", "Central = midpoint.",
  low=0.71, high=0.72, ut="range")

with open(OUT / "claims_px1_c.csv", "w", newline="") as f:
    wr = csv.DictWriter(f, fieldnames=COLS, quoting=csv.QUOTE_MINIMAL)
    wr.writeheader()
    for x in rows:
        wr.writerow({c: x.get(c, "") for c in COLS})
PA.update(kH=kH, kB=kB, cumH=cumH, cumB=cumB)
json.dump(PA, open(OUT / "epoch_anchored.json", "w"), indent=1)
print(len(rows), "rows;", PA)
