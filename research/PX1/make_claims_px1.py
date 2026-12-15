"""Writes research/PX1/claims_px1.csv (lane PX1, D-RS-PX1-01): the primary sources for the US-designed AI accelerator sales by year
(west_core.sales.<y>), read from evkit captures: NVIDIA's filed Data Center compute revenue (10-K, CFO commentaries), its outlook
and its own forward statements (earnings-call transcripts it publishes), and Epoch's price model and per-chip sales rows (grade B,
not built on TrendForce) for the revenue -> units conversion and the other US designers.

Sums and ratios over Epoch's CSV are computed here from the captured file (no number typed by hand) and stated in `derivation`; the
quote is one of the rows summed (as research/PT/make_claims_primary.py). Prints the derivation inputs and values (research/PX1/
sales_derivations.json) used by research/PX1/make_derivations_px1.py.
Run from the repository root: python research/PX1/make_claims_px1.py
"""
import csv
import glob
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
STORE = ROOT / "evidence" / "evkit" / "store"
OUT = Path(__file__).resolve().parent
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
rows = []
K = 2.52653          # Epoch's H100e per B300 (PT-P-003): its B300e unit


def payload(cid):
    return glob.glob(str(STORE / cid[2:4] / cid / "payload.*"))[0]


def r(cid, base, item, quantity, value, unit, as_of, page, quote, notes, low="", high="", ut="point", derivation="", depends=""):
    rows.append(dict(claim_id=cid, item=item, quantity=quantity, value=value, low=low, high=high, unit=unit, uncertainty_type=ut,
                     as_of=as_of, page_or_figure=page, quote=quote, notes=notes, derivation=derivation, depends_on=depends,
                     verifier_status="unverified", **base))


def src(title, url, date, stype, grade, cap, prov="independent"):
    return dict(source_title=title, url=url, date=date, source_type=stype, provenance=prov, grade=grade, capture_id=cap)


SEC = "https://www.sec.gov/Archives/edgar/data/1045810/"
Q4C = "https://s201.q4cdn.com/141608511/files/doc_financials/"
K26 = src("NVIDIA Corporation, Form 10-K for the fiscal year ended January 25, 2026", SEC + "000104581026000021/nvda-20260125.htm",
          "2026-02-25", "company filing (SEC 10-K)", "A", "C-581e74286ed1c618")
K25 = src("NVIDIA Corporation, Form 10-K for the fiscal year ended January 26, 2025", SEC + "000104581025000023/nvda-20250126.htm",
          "2025-02-26", "company filing (SEC 10-K)", "A", "C-3b3e65a012ba31d5")
C426 = src("NVIDIA, CFO Commentary on Fourth Quarter and Fiscal 2026 Results (Form 8-K exhibit)",
           SEC + "000104581026000019/q4fy26cfocommentary.htm", "2026-02-25", "company filing (SEC 8-K exhibit)", "A", "C-dfae4478ccec63c3")
C127 = src("NVIDIA, CFO Commentary on First Quarter Fiscal 2027 Results (Form 8-K exhibit)",
           SEC + "000104581026000051/q1fy27cfocommentary.htm", "2026-05-20", "company filing (SEC 8-K exhibit)", "A", "C-dd62d2e65699972a")
C227 = src("NVIDIA, CFO Commentary on Second Quarter Fiscal 2027 Results (Form 8-K exhibit)",
           SEC + "000104581026000073/q2fy27cfocommentary.htm", "2026-08-26", "company filing (SEC 8-K exhibit)", "A", "C-da1c5e43736cb2bf")
C327 = src("NVIDIA, CFO Commentary on Third Quarter Fiscal 2027 Results (Form 8-K exhibit)",
           SEC + "000104581026000088/q3fy27cfocommentary.htm", "2026-11-17", "company filing (SEC 8-K exhibit)", "A", "C-c0cbf99b88e3f211")
T127 = src("NVIDIA, Q1 fiscal 2027 earnings call, corrected transcript (20 May 2026; published on NVIDIA's investor site)",
           Q4C + "2027/q1/NVDA-Q1-2027-Earnings-Call-20-May-2026-5_00-PM-ET.pdf", "2026-05-20", "company statement (earnings call)", "A",
           "C-07a76227ba30a70b")
T326 = src("NVIDIA, Q3 fiscal 2026 earnings call, corrected transcript (19 Nov 2025; published on NVIDIA's investor site)",
           Q4C + "2026/q3/NVDA-Q3-2026-Earnings-Call-19-November-2025-5_00-PM-ET.pdf", "2025-11-19", "company statement (earnings call)", "A",
           "C-86fd3f49897d1b08")
EPM = src("Epoch AI, AI Chip Sales: methodology (read 2026-12-05)", "https://epoch.ai/data/ai-chip-sales-documentation/methodology",
          "2026-11", "research organisation methodology", "B", "C-302a904e832b3cb6")
EPS = src("Epoch AI, AI chip sales data, timelines by chip (CSV, estimates generated 2026-11-24, read 2026-12-05)",
          "https://epoch.ai/data/ai_chip_sales_timelines_by_chip.csv", "2026-11", "research organisation dataset", "B", "C-efd7a5221d1a2772")

NOTE_FY = ("NVIDIA's fiscal year ends in late January, so fiscal year N runs from February of calendar N-1 to January of N "
           "(fiscal 2026 = Feb 2025 - Jan 2026). Data Center compute = GPUs, CPUs and interconnects sold as systems, subsystems or "
           "modules, plus DGX Cloud and AI software (a few per cent); networking is reported apart.")

# --- NVIDIA: filed Data Center compute revenue -----------------------------------------------------------------------------
r("PX1-P-001", K26, "nvidia.dc_compute_revenue.fy2026", "NVIDIA Data Center compute revenue, fiscal 2026 (and fiscal 2025, 2024)",
  162361, "USD million", "FY2026", "Item 8, Note 16 (Segment information), Revenue by End Market",
  "Revenue by End Market: (In millions) Data Center $ 193,737 $ 115,186 $ 47,525 Compute 162,361 102,196 38,950",
  NOTE_FY + " Fiscal 2026 / 2025 / 2024: Data Center 193,737 / 115,186 / 47,525; of which compute 162,361 / 102,196 / 38,950 "
  "(USD million).")
r("PX1-P-002", K25, "nvidia.dc_compute_revenue.fy2023", "NVIDIA Data Center compute revenue, fiscal 2023 (and fiscal 2025, 2024)",
  11317, "USD million", "FY2023", "Item 8, Note 17 (Segment information), Revenue by End Market",
  "Revenue by End Market: (In millions) Data Center $ 115,186 $ 47,525 $ 15,005 Compute 102,196 38,950 11,317",
  NOTE_FY + " Fiscal 2023 (Feb 2022 - Jan 2023): Data Center 15,005, compute 11,317 (USD million).")
r("PX1-P-003", C426, "nvidia.dc_compute_revenue.q4fy2026", "NVIDIA Data Center compute revenue, Q4 fiscal 2026 (Nov 2025 - Jan 2026)",
  51.3, "USD billion", "Q4 FY2026", "Revenue", "Data Center compute revenue was a record $51.3 billion",
  "Data Center revenue that quarter 62.3 (USD billion), so compute was 0.823 of Data Center.")
r("PX1-P-004", C127, "nvidia.dc_compute_revenue.q1fy2027", "NVIDIA Data Center compute revenue, Q1 fiscal 2027 (Feb - Apr 2026)",
  60.4, "USD billion", "Q1 FY2027", "Revenue", "Data Center compute revenue was a record $60.4 billion",
  "The last quarter NVIDIA split compute from networking ('Under the previous sub-markets'); from Q2 fiscal 2027 it reports "
  "Data Center as Hyperscale and ACIE only. Data Center that quarter: 75.2 (PX1-P-005); compute share 60.4 / 75.2 = 0.803.")
r("PX1-P-005", C127, "nvidia.dc_revenue.q1fy2027", "NVIDIA Data Center revenue, Q1 fiscal 2027 (Feb - Apr 2026)", 75.2,
  "USD billion", "Q1 FY2027", "Revenue", "Data Center revenue for the first quarter was a record $75.2 billion", "")
r("PX1-P-006", C227, "nvidia.dc_revenue.q2fy2027", "NVIDIA Data Center revenue, Q2 fiscal 2027 (May - Jul 2026)", 89.0,
  "USD billion", "Q2 FY2027", "Revenue", "Data Center revenue for the second quarter was a record $89.0 billion",
  "No compute / networking split from this quarter on.")
r("PX1-P-007", C327, "nvidia.dc_revenue.q3fy2027", "NVIDIA Data Center revenue, Q3 fiscal 2027 (Aug - Oct 2026)", 107.6,
  "USD billion", "Q3 FY2027", "Revenue", "Data Center revenue for the third quarter was a record $107.6 billion",
  "Driven by 'the introduction of our Rubin infrastructure, our fastest architecture ramp ever, standalone Vera CPUs and the "
  "continued growth of Blackwell Ultra'. Shipments of Data Center Hopper products to China in the quarter: 2.4 (USD billion).")
r("PX1-P-008", C327, "nvidia.revenue.q3fy2027", "NVIDIA total revenue, Q3 fiscal 2027 (Aug - Oct 2026)", 115.8, "USD billion",
  "Q3 FY2027", "Revenue", "Revenue for the third quarter was a record $115.8 billion",
  "Data Center 107.6 of it (PX1-P-007): 0.929.")
r("PX1-P-009", C327, "nvidia.revenue_outlook.q4fy2027", "NVIDIA total revenue outlook, Q4 fiscal 2027 (Nov 2026 - Jan 2027, 14 weeks)",
  130.0, "USD billion", "Q4 FY2027 (outlook, 17 Nov 2026)", "Outlook",
  "Outlook for the fourth quarter of fiscal 2027, which includes an additional week, is as follows: • Revenue is expected to be "
  "$130.0 billion, plus or minus 3%.", "The quarter has 14 weeks (fiscal 2027 has 53). The outlook assumes no Data Center compute "
  "revenue from China.", low=126.1, high=133.9, ut="range")
r("PX1-P-010", T127, "nvidia.blackwell_rubin_revenue.2025_2027", "NVIDIA's stated Blackwell and Rubin revenue, 2025 through calendar 2027",
  1000, "USD billion", "2026-05-20 (statement)", "CFO's prepared remarks",
  "giving us full confidence in the $1 trillion in Blackwell and Rubin revenue we foresee from 2025 through calendar 2027",
  "The company's forward statement (Data Center platform revenue, networking included). It updates the 0.5 trillion 'from the "
  "start of this year [2025] through the end of calendar year 2026' of November 2025 (PX1-P-011).")
r("PX1-P-011", T326, "nvidia.blackwell_rubin_revenue.2025_2026", "NVIDIA's stated Blackwell and Rubin revenue visibility, 2025 through 2026",
  0.5, "USD trillion", "2025-11-19 (statement)", "CFO's prepared remarks",
  "We currently have visibility to a $0.5 trillion in Blackwell and Rubin revenue from the start",
  "The sentence continues 'of this year through the end of calendar year 2026'.")

# --- Epoch: price model and per-chip rows ----------------------------------------------------------------------------------
r("PX1-P-020", EPM, "nvidia.compute_revenue_hardware_share", "Share of NVIDIA's compute revenue that is hardware (Epoch's assumption)",
  0.97, "share", "2026-11", "Nvidia, AI GPU revenue", "We assume that ~95-99% of Compute revenue is from hardware sales.",
  "Software and DGX Cloud are the rest (USD 2 billion in one cited year against about 100 billion of compute). Central 0.97 = the "
  "midpoint of 95 and 99.", low=0.95, high=0.99, ut="range")
r("PX1-P-021", EPM, "nvidia.compute_revenue_per_gpu.rubin", "NVIDIA compute revenue per Rubin GPU (Epoch's estimate)", 75000, "USD",
  "2026Q3", "Chip prices, Rubin",
  "We estimate this translated to just over 200,000 Rubin GPUs shipped, based on close to $16 billion in Rubin compute revenue and "
  "~$75k in compute revenue per Rubin GPU.",
  "Epoch's basis: Vera Rubin NVL72 racks at about 7-8 million USD (Morgan Stanley's BOM 7.8M, Rubin GPU 55k; Bernstein 7.52M; "
  "quotes of 5-7M), less networking and the non-NVIDIA parts. NVIDIA's call put Rubin platform revenue at nearly 20 billion in Q3 "
  "fiscal 2027 (as Epoch relays). Grade B (analyst prices).")

d = pd.read_csv(payload("C-efd7a5221d1a2772"))
d["y"] = d["Start date"].str[:4].astype(int)
d["m"] = d["Start date"].str[5:7]
H = "Compute estimate in H100e (median)"
C = "Cost Estimate (USD)"
nv = d[d["Chip manufacturer"] == "Nvidia"]
oth = d[d["Chip manufacturer"].isin(["AMD", "Google", "Amazon"])]


raw = open(payload("C-efd7a5221d1a2772"), encoding="utf-8").read().splitlines()


def rawline(name):
    return next(x for x in raw if x.startswith(name + ","))


# Epoch's price model (its methodology's intervals and geometric means; the CSV's 'Chip Cost (USD)' column is a different point,
# e.g. 25k for every Hopper, which would put NVIDIA's Hopper units about 20% above NVIDIA's own 4 million)
r("PX1-P-022", EPM, "nvidia.price.hopper", "NVIDIA H100 / H200 average price by year, Epoch's interval and geometric mean (USD)", 30700,
  "USD", "2023", "Chip prices, H100, price table",
  "Year Low price High price Geometric mean Notes 2022 27k 35k ~29.6k Low volume in 2022 in any case 2023 27k 35k ~30.7k 2024 25k 32k ~28.2k",
  "Geometric means 29.6k (2022), 30.7k (2023), 28.2k (2024), 25.6k (2025: '2025 22k 30k ~25.6k'); 2026 taken at 2025's. Epoch "
  "reconciles them with NVIDIA's CEO's disclosure of 4 million Hopper GPUs for about 100 billion USD ex-China (its model gives 4.28 "
  "million H100 / H200 through Q3 2025).", low=27000, high=35000, ut="range")
r("PX1-P-023", EPM, "nvidia.price.a100", "NVIDIA A100 price, 2022-2023, Epoch's interval (USD)", 12247, "USD", "2022-2023",
  "Chip prices, A100", "we use an uncertainty interval of $10k to $15k for A100s in 2022-2023",
  "Geometric mean of 10k and 15k = 12,247; used for the A800 too (FT: about 10k each).", low=10000, high=15000, ut="range")
r("PX1-P-024", EPM, "nvidia.price.h800", "NVIDIA H800 price, Epoch's interval (USD)", 29580, "USD", "2023", "Chip prices, H800",
  "Overall, we use a range of 25k to 35k, identical to what we use for H100s.", "Geometric mean 29,580.", low=25000, high=35000, ut="range")
r("PX1-P-025", EPM, "nvidia.price.h20", "NVIDIA H20 price by year, Epoch's interval and geometric mean (USD)", 12200, "USD", "2024",
  "Chip prices, H20, price table",
  "Year Low price High price Geometric mean Notes 2024 10k 15k ~12.2k Most reports in 2024 converge on 12k to 15k 2025 10k 13k ~11.4k",
  "12.2k (2024), 11.4k (2025).", low=10000, high=15000, ut="range")
r("PX1-P-026", EPM, "nvidia.price.gb200", "NVIDIA B200 (GB200) price, Epoch's interval (USD)", 37229, "USD", "2025", "Chip prices, Blackwell",
  "We use a price range of 33k to 42k for GB200s", "Geometric mean 37,229 (also for B100). NVIDIA's CEO put standalone B200s at 30-40k "
  "(March 2024); NVL72 rack prices (SemiAnalysis 3.2-3.5M, HSBC 2.6M) less networking.", low=33000, high=42000, ut="range")
r("PX1-P-027", EPM, "nvidia.price.gb300", "NVIDIA B300 (GB300) price, Epoch's interval (USD)", 43151, "USD", "2025-2026",
  "Chip prices, GB300 vs GB200", "suggests a GB300 price range of 38k to 49k .",
  "Geometric mean 43,151: GB200's interval plus a 10-20% premium (HSBC 3M per GB300 NVL72; Apple's reported 3.7-4M per rack). One "
  "B300 = one B300e.", low=38000, high=49000, ut="range")
PRICE = {"A100": {y: 12247 for y in range(2022, 2024)}, "A800": {y: 12247 for y in range(2022, 2024)},
         "H100/H200": {2022: 29600, 2023: 30700, 2024: 28200, 2025: 25600, 2026: 25600}, "H800": {2022: 29580, 2023: 29580},
         "H20": {2024: 12200, 2025: 11400}, "B200": {y: 37229 for y in (2024, 2025, 2026)}, "B300": {y: 43151 for y in (2025, 2026)},
         "R200": {2026: 75000}}
P, NON = {}, {}
for y in range(2022, 2027):
    g = nv[nv.y == y]
    rev = sum(u * PRICE[t][y] for t, u in zip(g["Chip type"], g["Number of Units"]))
    P[y] = round(rev / (g[H].sum() / K))
    last = g.iloc[-1]["Name"]
    r(f"PX1-P-{30 + y - 2022:03d}", EPS, f"nvidia.compute_revenue_per_b300e.{y}",
      f"NVIDIA compute revenue per B300e sold in {y}, Epoch's chip mix and price model (USD per B300e)", P[y], "USD per B300e", str(y),
      f"NVIDIA rows with start dates in {y}", rawline(last),
      f"Epoch's NVIDIA rows for {y}: units by chip times Epoch's model price for that chip and year (PX1-P-021..-027: Hopper "
      f"29.6k / 30.7k / 28.2k / 25.6k for 2022-25, 2026 at 25.6k; A100 and A800 12.2k; H800 29.6k; H20 12.2k / 11.4k; B200 37.2k; "
      f"B300 43.2k; Rubin 75k), summed, over the sum of 'Compute estimate in H100e (median)' / 2.52653 (B300e). Epoch's prices come "
      f"from NVIDIA's statements (Hopper: 4 million GPUs for about 100 billion USD; B200 30-40k), analysts (SemiAnalysis, HSBC, "
      f"Morgan Stanley, Bernstein) and the press; TrendForce is not among its sources. Its chip mix by quarter follows NVIDIA's "
      f"earnings commentary."
      + (" 2026: Epoch's Q4 rows are marked incomplete (part of the quarter); the mix they carry (Rubin rising) is kept." if y == 2026 else ""),
      derivation=f"sum(Number of Units x model price) / (sum({H}) / 2.52653) over the CSV's Nvidia rows with Start date in {y}",
      depends="PX1-P-021;PX1-P-022;PX1-P-023;PX1-P-024;PX1-P-025;PX1-P-026;PX1-P-027")
    if y < 2026:
        go = oth[oth.y == y]
        NON[y] = round(go[H].sum() / K)
        r(f"PX1-P-{40 + y - 2022:03d}", EPS, f"west.us_designers_ex_nvidia.ai_chip_sales.b300e.{y}",
          f"AI chips sold by AMD, Google (TPU) and Amazon (Trainium) in {y}, B300e (Epoch)", NON[y], "B300e", str(y),
          f"rows of AMD, Google and Amazon with start dates in {y}", rawline(go.iloc[-1]["Name"]) if len(go) else rawline(g.iloc[-1]["Name"]),
          "Epoch's per-chip rows summed (H100e / 2.52653). AMD from its revenue model, Google's TPU from Broadcom's commentary and "
          "a production-cost model, Amazon's Trainium from Alchip / Marvell revenue and press; not built on TrendForce. Not covered: "
          "Meta MTIA, Microsoft Maia, Intel Gaudi and other US designers.", derivation=f"sum({H}) / 2.52653 over the CSV's AMD, "
          f"Google and Amazon rows with Start date in {y}")
go = oth[(oth.y == 2026) & (oth.m <= "04")]
NON["2026H1"] = round(go[H].sum() / K)
r("PX1-P-045", EPS, "west.us_designers_ex_nvidia.ai_chip_sales.b300e.2026h1",
  "AI chips sold by AMD, Google (TPU) and Amazon (Trainium) in January-June 2026, B300e (Epoch)", NON["2026H1"], "B300e", "2026H1",
  "rows of AMD, Google and Amazon with start dates in 2026Q1-Q2", rawline("Q2 2026 - TPU v7"),
  "As PX1-P-040..044, for the two quarters complete in all three designers' rows (Epoch's Q3 2026 rows exist only for Google's "
  "TPU, marked incomplete; AMD and Amazon have none).", derivation=f"sum({H}) / 2.52653 over the CSV's AMD, Google and Amazon rows "
  "with Start date 2026-01-01 or 2026-04-01")

with open(OUT / "claims_px1.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS, quoting=csv.QUOTE_MINIMAL)
    w.writeheader()
    for x in rows:
        w.writerow({k: x.get(k, "") for k in COLS})
json.dump(dict(P=P, NON={str(k): v for k, v in NON.items()}, b300=43151), open(OUT / "epoch_inputs.json", "w"), indent=1)
print(len(rows), "rows;", P, NON)
