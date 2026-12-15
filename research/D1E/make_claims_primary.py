"""Writes research/D1E/claims_primary.csv (lane D1e follow-up, D-RS-D1E-03 item 1): the primary sources behind the CTS and IFP figures the
split's legs use, each read from an evkit capture, and CTS's and IFP's own adjustments as separate rows graded as their judgements.
Epoch's sums over its chip-sales rows are stated in `derivation` (the quote is one of the rows summed; the CSV is the capture)."""
import csv
from pathlib import Path

from make_claims import COLS, CTS, IFP

rows = []


def r(cid, base, item, quantity, value, low, high, unit, ut, as_of, page, quote, notes, grade=None, derivation="", depends=""):
    b = dict(base)
    if grade:
        b["grade"] = grade
    rows.append(dict(claim_id=cid, item=item, quantity=quantity, value=value, low=low, high=high, unit=unit, uncertainty_type=ut,
                     as_of=as_of, page_or_figure=page, quote=quote, notes=notes, derivation=derivation, depends_on=depends,
                     verifier_status="unverified", **b))


def src(title, url, date, stype, grade, cap):
    return dict(source_title=title, url=url, date=date, source_type=stype, provenance="independent", grade=grade, capture_id=cap)


EPS = src("Epoch AI, AI chip sales data, timelines by chip (CSV, estimates generated 2026-11-24, read 2026-12-05)",
          "https://epoch.ai/data/ai_chip_sales_timelines_by_chip.csv", "2026-11", "research organisation dataset", "B", "C-efd7a5221d1a2772")
EPM = src("Epoch AI, AI chip sales: methodology (read 2026-12-05)", "https://epoch.ai/data/ai-chip-sales-documentation/methodology",
          "2026-11", "research organisation methodology", "B", "C-302a904e832b3cb6")
EPI = src("Epoch AI, AI chip imports data by country (CSV, read 2026-12-05)", "https://epoch.ai/data/ai_chip_trade/ai_chip_trade_by_country.csv",
          "2026-11", "research organisation dataset", "B", "C-a235b5d821dc70d7")
NV27 = src("NVIDIA, CFO commentary on third quarter fiscal 2027 results (SEC EDGAR exhibit, Nov 2026)",
           "https://www.sec.gov/Archives/edgar/data/1045810/000104581026000088/q3fy27cfocommentary.htm", "2026-11", "company filing", "A",
           "C-c0cbf99b88e3f211")
NV26 = src("NVIDIA, CFO commentary on second quarter fiscal 2026 results (SEC EDGAR exhibit, Aug 2025)",
           "https://www.sec.gov/Archives/edgar/data/1045810/000104581025000207/q2fy26cfocommentary.htm", "2025-08", "company filing", "A",
           "C-e1ae450766a3d2f7")
NVK = src("NVIDIA, Form 10-K for fiscal year ended 25 Jan 2026 (SEC EDGAR)",
          "https://www.sec.gov/Archives/edgar/data/1045810/000104581026000021/nvda-20260125.htm", "2026-02", "company filing", "A",
          "C-581e74286ed1c618")
AMD = src("AMD, AMD Reports Fourth Quarter and Full Year 2025 Financial Results (press release)",
          "https://ir.amd.com/news-events/press-releases/detail/1276/amd-reports-fourth-quarter-and-full-year-2025-financial-results",
          "2026-02", "company press release", "A", "C-850097d4571ef148")
IDC = src("Reuters (syndicated on Yahoo Finance), Chinese chipmakers claim nearly half of local market as Nvidia's lead shrinks (IDC data "
          "reviewed by Reuters, 1 Apr 2026; reuters.com itself refused automated fetches and Bright Data blocks it)",
          "https://finance.yahoo.com/sectors/technology/articles/chinese-chipmakers-claim-nearly-half-091441757.html", "2026-04",
          "news report of a market-research report", "C", "C-012f2befbd455f71")
CTSJ = dict(CTS, grade="C")
IFPJ = dict(IFP, grade="C")

ep = "Epoch's 90% interval (5th-95th percentile) per row, summed (assumes errors in the same direction, as IFP does)."
r("D1E-P-001", EPS, "china.domestic.huawei_cambricon.h100e.to_end2025", "Huawei Ascend + Cambricon Siyuan AI chips sold, Q1 2024 to Q4 2025 (Epoch)",
  742900, 597600, 945300, "H100e", "range stated", "end-2025", "rows Huawei and Cambricon, start dates 2024-01-01 to 2025-10-01",
  "Q4 2025 Ascend 910C,Huawei,2025-10-01,2025-12-31,,150000,125000,175000,115147.25",
  ep + " Epoch's Huawei rows synthesise analyst and press estimates (D1E-P-007); Cambricon's rest on its annual report. Equals IFP's end-2025 "
  "domestic stock (743k, D1E-IFP-001's base) and underlies Q4's Huawei / Cambricon rows. Covers Huawei and Cambricon only.",
  derivation="sum of the CSV's Huawei and Cambricon rows with start date before 2026-01-01 (column Compute estimate in H100e (median), 5th, 95th)")
r("D1E-P-002", EPS, "china.domestic.huawei_cambricon.h100e.2026h1", "Huawei Ascend + Cambricon Siyuan AI chips sold, H1 2026 (Epoch)",
  431900, 186400, 725500, "H100e", "range stated", "2026H1", "rows Huawei and Cambricon, start dates 2026-01-01 and 2026-04-01",
  "Q1 2026 Ascend 910C,Huawei,2026-01-01,2026-03-31,,256783,83000,467000,202416.0", ep + " H1 2026 update (estimates generated 2026-10-01).",
  derivation="sum of the CSV's Huawei and Cambricon rows with start date in 2026")
r("D1E-P-003", EPS, "china.licensed.china_spec.h100e.to_end2025", "China-specific Nvidia / AMD chips sold, Q4 2022 to 2025: A800, H800, H20, MI308X (Epoch)",
  391600, 306400, 502300, "H100e", "range stated", "end-2025", "rows A800, H800, H20, MI308X",
  "Q4 2024 - H20,Nvidia,2024-10-01,2024-12-31,,380621,293697,495791,56929.0",
  ep + " Includes the $650M of H20s Nvidia sold outside China (D1E-P-006; about 0.01M H100e). CTS's legal units and IFP's legal stock rest on it.",
  derivation="sum of the CSV's A800, H800, H20 and MI308X rows")
r("D1E-P-004", NV27, "nvidia.china.dc_hopper_shipments.usd.fy27q3", "Nvidia Data Center Hopper shipments to China, Q3 FY2027 (Aug-Oct 2026)",
  2.4, "", "", "USD bn", "point", "2026-10", "Data Center revenue paragraph",
  "Shipments of Data Center Hopper products to China during the quarter were $2.4 billion.",
  "Licensed H200s (the only Hopper licensed for China then). Units are not stated: $2.4B at an assumed $25-30k a chip is about 80-96k H200s "
  "(1.0 H100e each at 8-bit). The primary behind CTS's 80k H200s (D1E-CTS-017).")
r("D1E-P-005", NVK, "nvidia.china.h20_licensed_revenue.usd.fy26", "Nvidia revenue from H20s shipped to China under the August 2025 licences, FY2026",
  60, "", "", "USD m", "point", "2026-01", "Item 7 / export controls discussion",
  "We generated approximately $60 million in H20 revenue under those licenses.", "Primary for IFP's and CTS's post-April-2025 H20 adjustment.")
r("D1E-P-006", NV26, "nvidia.h20_sold_outside_china.usd.fy26q2", "H20s Nvidia sold to an unrestricted customer outside China, Q2 FY2026",
  650, "", "", "USD m", "point", "2025-07", "Q2 FY2026 commentary",
  "the sale of approximately $650 million of H20 to an unrestricted customer outside of China",
  "Primary for IFP's removal of these H20s from China's legal stock; inside Epoch's H20 rows (D1E-P-003).")
r("D1E-P-008", AMD, "amd.china.mi308_revenue.usd.2025q4", "AMD Instinct MI308 revenue to China, Q4 2025", 390, "", "", "USD m", "point", "2025Q4",
  "Q4 2025 results", "Fourth quarter AMD Instinct MI308 revenue to China was approximately $390 million.",
  "Primary behind CTS's MI308X units (CTS divides by Epoch's $12,300 a chip: about 32k chips, 0.01M H100e).")
r("D1E-P-009", EPI, "china.ai_chip_imports_cum.h100e.2026q2", "AI chips arriving in China by customs records, cumulative 2022 to 2026Q2 (Epoch)",
  2706192.8, "", "", "H100e", "point", "2026Q2", "row 2026 Q2, China (cumulative compute capacity, H100e)",
  "2026 Q2,China,CN,2775598710.5,347179.7,172767.1,678002.3,278668.8,137625.2,757086.6,50516693662.4,4400384.5,3263313.7,6602538.8,2706192.8",
  "Customs arrivals of foreign-made AI chips and servers (legal and gray-market alike; domestic production is not in it). CTS's 2026 smuggling "
  "is twice the H1 2026 arrivals (D1E-CTS-026). Range 1.96M-4.26M on Epoch's page.")
r("D1E-P-007", EPM, "method.epoch.huawei_volumes_source", "How Epoch estimates Huawei Ascend volumes (its sources)", "", "", "", "", "method", "2026-11",
  "Huawei section", "Huawei Ascend volumes are covered fairly extensively by other analysts, so we primarily summarize and synthesize this external work.",
  "Epoch's Huawei sources: 36kr, SemiAnalysis, Bernstein, the FT, Bloomberg and the US Commerce Department (2024-25); TrendForce and IDC are not "
  "among them. So Epoch's Huawei + Cambricon level (IFP's end-2025 base) does not share CTS's TrendForce base.")
idcn = "IDC's market data as reported by Reuters (relay of a paid report; IDC's method not stated): units (cards), not compute."
r("D1E-P-010", IDC, "china.ai_accelerators.units.2025", "AI accelerator cards shipped in China, 2025 (Nvidia, AMD and Chinese vendors)", 4000000, "", "", "cards",
  "point", "2025", "body", "Total shipments of AI accelerator cards by Nvidia, AMD, and Chinese chipmakers reached approximately 4 million units in China in 2025",
  idcn, grade="C")
r("D1E-P-011", IDC, "china.ai_accelerators.nvidia.units.2025", "Nvidia AI accelerator cards shipped in China, 2025", 2200000, "", "", "cards", "point", "2025",
  "body", "Nvidia remained the market leader, shipping around 2.2 million cards and holding a 55% share.",
  idcn + " Mostly H20s (Q1 2025) and RTX-class cards; IDC does not say whether gray-market chips are in it.", grade="C")
r("D1E-P-012", IDC, "china.ai_accelerators.domestic.units.2025", "Chinese vendors' AI accelerator cards shipped, 2025", 1650000, "", "", "cards", "point", "2025",
  "body", "Chinese vendors collectively shipped 1.65 million cards, accounting for 41% of the total market", idcn, grade="C")
r("D1E-P-013", IDC, "china.ai_accelerators.huawei.units.2025", "Huawei AI chips shipped, 2025", 812000, "", "", "chips", "point", "2025", "body",
  "Huawei Technologies emerged as the runaway leader among Chinese vendors, shipping around 812,000 AI chips",
  idcn + " Epoch's 2025 Huawei rows: 800k units (D1E-P-001's base).", grade="C")
r("D1E-P-014", IDC, "china.ai_accelerators.thead.units.2025", "Alibaba T-Head AI cards shipped, 2025", 265000, "", "", "cards", "point", "2025", "body",
  "Alibaba's chip design unit T-Head claimed second place, shipping approximately 265,000 cards.", idcn, grade="C")
A28 = "Appendix A, Table A28 (Huawei and Cambricon, TrendForce, and all Chinese designers, B300e)"
tf = ("CTS's relay of TrendForce's purchased shipment data (October 2026 edition). The primary is paywalled and was not inspected (no sign-in): "
      "graded C as a relay of a document we cannot check. TrendForce covers only Huawei and Cambricon among Chinese designers.")
r("D1E-CTS-024", CTSJ, "cn_designed.huawei_cambricon.trendforce.b300e.2026", "Huawei + Cambricon AI chip sales, 2026 (TrendForce via CTS)", 330400, "", "",
  "B300e", "point", "2026", A28, "Year of sale Huawei and Cambricon (TrendForce, rounded to 100) All Chinese designers, central (× 1.35; range 1.15–1.70) Share made abroad, low (p10) Share made abroad, median Share made abroad, high (p90) Made abroad, central Made in China, central 2022 8,300 11,205 70% 99% 100% 11,093 112 2023 11,300 15,255 55% 92% 100% 14,035 1,220 2024 50,500 68,175 50% 85% 95% 57,949 10,226 2025 165,900 223,965 40% 79% 90% 176,932 47,033 2026 330,400 446,040", tf)
r("D1E-CTS-027", CTSJ, "cn_designed.huawei_cambricon.trendforce.b300e.2025", "Huawei + Cambricon AI chip sales, 2025 (TrendForce via CTS)", 165900, "", "",
  "B300e", "point", "2025", A28, "Year of sale Huawei and Cambricon (TrendForce, rounded to 100) All Chinese designers, central (× 1.35; range 1.15–1.70) Share made abroad, low (p10) Share made abroad, median Share made abroad, high (p90) Made abroad, central Made in China, central 2022 8,300 11,205 70% 99% 100% 11,093 112 2023 11,300 15,255 55% 92% 100% 14,035 1,220 2024 50,500 68,175 50% 85% 95% 57,949 10,226 2025 165,900 223,965 40% 79% 90% 176,932 47,033",
  tf + " 2022-2024 in the same table: 8,300, 11,300, 50,500.")
r("D1E-CTS-025", CTSJ, "cn_designed.other_designers_multiplier", "CTS's multiplier for Chinese designers other than Huawei and Cambricon (on TrendForce's two)",
  1.35, 1.15, 1.70, "ratio", "range stated", "2026", "Appendix A, Chinese designers section",
  "multiply TrendForce’s Huawei and Cambricon compute by 1.35× (80% interval 1.15–1.7; Table A28)",
  "CTS's judgement (graded C), based on IDC unit shares via Reuters (D1E-P-010..014), Enflame's prospectus (captured C-b45005890055932a, "
  "figures not extracted in this lane) and MetaX's annual report (not captured). IFP's +30% (D1E-IFP-011) is the same construct.")
r("D1E-CTS-026", CTSJ, "china.smuggled.datacenter.b300e.2026.method", "CTS's 2026 smuggling: twice Epoch's H1 2026 customs-based imports", 180000, 70000, 450000,
  "B300e", "range stated", "2026", "Appendix A, smuggling section",
  "For 2026, we estimate a smuggling volume of about 180,000 B300e of data center chips, twice the first-half imports in",
  "CTS's judgement (graded C) on Epoch's chip-imports data (D1E-P-009). The level row is D1E-CTS-022.")
r("D1E-IFP-010", IFPJ, "china.domestic.ascend950pr.units.2026", "Ascend 950PR units, 2026, IFP's choice", 500000, 250000, 750000, "chips", "range stated", "2026",
  "Appendix notes (domestic production)",
  "we use 500,000 (range 250,000–750,000) to reflect SMIC capacity constraints and consistency with TrendForce’s 2026 sales estimate",
  "IFP's judgement (graded C), set for consistency with TrendForce: about 253k H100e of IFP's 2026 production rests on CTS's base.")
r("D1E-IFP-011", IFPJ, "china.domestic.other_designers_uplift", "IFP's uplift for Chinese designers other than Huawei and Cambricon", 0.30, 0.15, 0.60, "ratio",
  "range stated", "2026", "Appendix notes (H100-equivalents)", "we follow an approach based on TrendForce data and add 30% (range 15–60%) to Huawei and Cambricon compute",
  "IFP's judgement (graded C): about 191k H100e of IFP's 2026 production; the same construct as CTS's x1.35 (D1E-CTS-025).")

out = Path(__file__).with_name("claims_primary.csv")
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS, quoting=csv.QUOTE_MINIMAL)
    w.writeheader()
    for row in rows:
        w.writerow({k: row.get(k, "") for k in COLS})
print(len(rows), "rows ->", out)
