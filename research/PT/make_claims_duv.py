"""Writes research/PT/claims_duv.csv (lane PT, D-RS-PT-01; the DUVi-report batch, D-RS-PT-03): the primary sources behind the CTS figures the model's parameters use,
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



SC = src("House Select Committee on the CCP, Selling the Forges of the Future (report, 7 Oct 2025, PDF)",
         "https://chinaselectcommittee.house.gov/sites/evo-subsites/selectcommitteeontheccp.house.gov/files/evo-media-document/selling-the-forges-of-the-future.pdf",
         "2025-10", "government report", "A", "C-106460ea05374484")
AR = src("ASML Holding N.V., 2025 Annual Report based on IFRS (exhibit 99.1 to Form 6-K, SEC EDGAR, 25 Feb 2026)",
         "https://www.sec.gov/Archives/edgar/data/937966/000162828026011377/asml-2025xannualxreportx.htm", "2026-02", "company filing", "A",
         "C-859333c2be32b078")
SA23 = src("SemiAnalysis (Patel, Ahmad, Xie), China AI & Semiconductors Rise: US Sanctions Have Failed (newsletter, public part, 12 Sep 2023)",
           "https://newsletter.semianalysis.com/p/china-ai-and-semiconductors-rise", "2023-09", "industry analyst newsletter", "C", "C-8e476cf0f4416118")
SDF = src("Sino Defence Forum, 'Chinese Semiconductor Industry' thread, page 2790 (anonymous posts, Sep 2023)",
          "https://www.sinodefenceforum.com/t/chinese-semiconductor-industry.8479/page-2790", "2023-09", "forum post", "D", "C-50058825d017ae15")
CTSD = src("Brown and Khan, DUV Immersion Lithography: The Foundation of the US AI Advantage (Center for Technology & Statecraft, 2026), PDF",
           "https://techstatecraft.org/duv/", "2026-10", "think tank report", "C", "C-9e39e2cd14e1a2ae")

r("PT-P-101", SC, "china.asml_duvi_orders.nxt1980i.2024_vs_2023", "ASML NXT:1980i orders by PRC manufacturers, 2024 against 2023, and NXT:2100i / 2050i orders (Select Committee)",
  "", "", "", "", "qualitative", "2024", "pp. 25-29 and Table 7 (p. 29)",
  "nearly tripling their orders for the NXT:1980i between 2023 and 2024, while their orders for the NXT:2100i and 2050i dropped to zero",
  "The primary CTS cites for its Table 38 (DUVi sales to Chinese-owned fabs, 2021-2024). The yearly counts are in the report's Table 7 "
  "('ASML Immersion Lithography Systems to China -- Unit Volume by Model', p. 29), a chart image with no numbers in the text; read off the "
  "chart (this lane, 2026-12-05): FY2021 about 16, FY2022 about 21, FY2023 about 57 (NXT:2100i about 6, NXT:2050i about 16, NXT:1980i "
  "about 35), FY2024 about 90 (NXT:1980i only), as CTS's Table 38 states (14/17/35/90 NXT:1980i, 2/4/16/0 NXT:2050i, 0/0/6/0 NXT:2100i). "
  "The chart is titled 'to China'; CTS reads it as sales to Chinese-owned fabs (its Table 38), a reading the chart does not state.")
r("PT-P-102", SC, "china.share_asml_duvi_units.fy2024", "PRC share of ASML's DUV immersion system sales by unit volume, FY2024 (FY2022 26%, FY2023 45%)", 0.70, "", "",
  "share", "point", "2024", "Table 8 (p. 28)", "DUV immersion             26%             45%               70%",
  "The primary behind CTS's 'China's share of ASML shipments surged from 26% in 2022' (P2S-003). The 60-70% over 2024Q1-2026Q1 is CTS's own "
  "extension past FY2024 (ASML's disclosures; PT-P-104, PT-P-105).", derivation="70% as written, percent -> fraction")
r("PT-P-103", SC, "asml.units_sold.2024", "ASML system units sold in 2024 (all) and lithography systems among them", 418, "", "", "systems", "point", "2024",
  "footnote 7", "In 2024, ASML sold 583 total units (of them 418 were lithography systems)", "Lithography systems 418 of 583 units (the rest metrology and inspection).")
r("PT-P-104", AR, "asml.arf_immersion_units.2025", "ASML ArF immersion systems sold worldwide, 2025 (2023: 125, 2024: 129)", 131, "", "", "systems", "point", "2025",
  "Notes to the financial statements, disaggregation of revenue (net system sales per technology)",
  "ArF immersion  125  9,017.4  129  9,667.0  131  10,311.4",
  "Units and EUR m of net system sales: 2023 125 / 9,017.4; 2024 129 / 9,667.0; 2025 131 / 10,311.4. The base of CTS's Table 26 (China's ArFi "
  "shipments 2025 66/85/111, 2024 68/87/114), which CTS computes with ASML's China share of system sales and its own price multipliers "
  "(PT-CTS-105).")
r("PT-P-105", AR, "asml.net_sales.china.eur_m.2025", "ASML total net sales to China, EUR m, 2025 (2023: 7,251.8; 2024: 10,195.1)", 9519.7, "", "", "EUR m", "point", "2025",
  "Notes, totals by geographic region", "China  7,251.8  44.5  10,195.1  75.9  9,519.7  89.3",
  "Total net sales (systems and service) by customer location; China 2025 = 9,519.7 of 32,667 (29%). CTS uses ASML's China share with its own "
  "split of ArFi revenue (PT-CTS-105).")
r("PT-P-106", SA23, "smic.asml_arfi_tools.2023", "SMIC's advanced ArFi tools from ASML (hearsay reported by SemiAnalysis), and its first 7nm fab's", 30, "", "", "systems",
  "lower bound", "2023-09", "body",
  "We hear SMIC has well over 30 advanced ArFi tools from ASML. They have many more lithography tools on order as well, including the latest 1980Fi. These tools support all their process nodes, but can be used for 7nm and 5nm. We also hear they will have 15 total ArFi tools for their first 7nm fab",
  "The count CTS builds its SMIC Shanghai estimate on (Table 30; B14_fabs-001.1) and B20-001's 15-tool fab. Hearsay ('we hear'), graded C.")
r("PT-P-107", SA23, "smic.n7_wpm.2023", "SMIC 7nm capacity reachable on its ArFi tools, SemiAnalysis's reading (30k WPM; 'optimistic 50k WPM claims')", 30000, "", 50000,
  "wafers per month", "range stated", "2023-09", "body",
  "it does appear to be very easy for SMIC to get ramp to 30k WPM of actual production in their 7nm fab",
  "A capability reading, not measured output. CTS's 60,000 wafers a month of SMIC advanced-node capacity (B14_fabs-001.2, RMGR-101) is "
  "SemiAnalysis's later estimate (paid content, not inspected).")
r("PT-P-108", SDF, "china.advanced_litho.ledger.2023", "Forum ledger of advanced ASML immersion tools in mainland China (anonymous)", 6, "", "", "systems", "point",
  "2023-09", "post, 6 Sep 2023", "1980i: 6 SMIC South (2018), 6 SMIC Beijing",
  "The 'forum ledger' CTS cites (DUVi report note [238]) for SMIC and others: also '2000i: 5 SMIC South (2023/7)', '2050i: 4 SMIC South'. "
  "Anonymous: D.")
AR23 = src("ASML Holding N.V., Annual Report on Form 20-F for 2023 (SEC EDGAR, Feb 2024)",
            "https://www.sec.gov/Archives/edgar/data/937966/000093796624000008/asml-20231231.htm", "2024-02", "company filing", "A",
            "C-d96ae92c398ae7bf")
r("PT-P-109", AR23, "asml.arf_immersion_units.2022", "ASML ArF immersion systems sold worldwide, 2022 (2021: 81)", 81, "", "", "systems", "point", "2022",
  "Notes to the consolidated financial statements, net system sales per technology (2022 block)", "ArFi 81 5,236.5",
  "2022: ArFi 81 units, EUR 5,236.5m; 2021: ArFi 81 units, EUR 4,959.6m (the same table). With the Select Committee's PRC unit share for "
  "FY2022 (26%, PT-P-110): 81 x 0.26 = 21.1, CTS's Table 25 count for 2022 (21).")
r("PT-P-110", SC, "china.share_asml_duvi_units.fy2022", "PRC share of ASML's DUV immersion system sales by unit volume, FY2022", 0.26, "", "",
  "share", "point", "2022", "Table 8 (p. 28)", "DUV immersion             26%             45%               70%", "FY2022 column.",
  derivation="26% as written, percent -> fraction")
r("PT-P-111", SC, "china.share_asml_duvi_units.fy2023", "PRC share of ASML's DUV immersion system sales by unit volume, FY2023", 0.45, "", "",
  "share", "point", "2023", "Table 8 (p. 28)", "DUV immersion             26%             45%               70%",
  "FY2023 column. With ASML's 125 ArFi units in 2023 (PT-P-112): 56.3, against CTS's 57 (the Select Committee's chart, PT-P-101).",
  derivation="45% as written, percent -> fraction")
r("PT-P-112", AR, "asml.arf_immersion_units.2024", "ASML ArF immersion systems sold worldwide, 2024 (2023: 125)", 129, "", "", "systems", "point", "2024",
  "Notes to the financial statements, disaggregation of revenue (net system sales per technology)",
  "ArF immersion  125  9,017.4  129  9,667.0  131  10,311.4",
  "2024 column (2023: 125). With the Select Committee's PRC unit share for FY2024 (70%, PT-P-102): 129 x 0.70 = 90.3, CTS's Table 25 count "
  "for 2024 (90).")
NL25 = src("Netherlands, Regeling van de Staatssecretaris van Buitenlandse Zaken van 20 november 2025 (Staatscourant 2025, nr. 38653), "
            "amending the Regeling geavanceerde productieapparatuur voor halfgeleiders", "https://zoek.officielebekendmakingen.nl/stcrt-2025-38653.pdf",
            "2025-11", "government regulation", "A", "C-918a731e97b7a498")
CYM = src("ASML, 'Cymer' (company page)", "https://www.asml.com/en/company/about-asml/cymer", "2026-12", "company page", "A", "C-003ce6cd967bfa0c")
GIG = src("Gigaphoton, Products (company page)", "https://www.gigaphoton.com/en/products/", "2026-12", "company page", "A", "C-8f8807a366aadacc")
TRI = src("Paul Triolo, Innovation under Pressure: China's Semiconductor Industry at a Crossroads (American Affairs, 20 Feb 2026)",
          "https://americanaffairsjournal.org/2026/02/innovation-under-pressure-chinas-semiconductor-industry-at-a-crossroads/", "2026-02",
          "journal article (secondary)", "C", "C-f4feea91eec26849")
r("PT-P-113", NL25, "nl.servicing_control.nxt1970i_1980i", "Dutch licence requirement on technology for the use (operation, maintenance, repair) of DUVi scanners with DCO 1.5-2.4 nm (the NXT:1970i / 1980i class)",
  1, "", "", "indicator", "point", "2025-11", "Bijlage, 3E806 (and 3B801.f.6)",
  "‘Technologie’ die ‘noodzakelijk’ is voor de ‘ontwikkeling’, ‘productie’ of het ‘gebruik’ van apparatuur, vermeld in deze regeling onder post 3B801.f.6.",
  "The primary behind CTS's footnote 8 (B17-057-q1): 3B801.f.6 is a step-and-scan tool at >= 193 nm, MRF <= 45 nm, DCO > 1.50 and <= 2.40 nm "
  "(the NXT:1970i / 1980i class); 'gebruik' (use) under EU Regulation 2021/821 covers operation, installation, maintenance, repair, overhaul "
  "and refurbishing. Licences granted before 15 Nov 2025 stay valid (Artikel III). CTS's 'exception for the minimum technical support' is "
  "not in this text (not traced).")
r("PT-P-114", CYM, "light_source.supplier.cymer", "Cymer (ASML group) develops, manufactures and services DUV light sources", "", "", "", "qualitative", "point",
  "2026-12", "page body", "Cymer is an independently operated business within the ASML group that develops, manufactures and services deep-ultraviolet (DUV) light sources",
  "With Gigaphoton (PT-P-115), the primary for CTS's footnote 14 (B17-050-n1): ArFi light sources come from Cymer (US, San Diego) or Gigaphoton (Japan).")
r("PT-P-115", GIG, "light_source.supplier.gigaphoton", "Gigaphoton's product line includes ArF immersion light sources (GT61A-GT80A)", "", "", "", "qualitative", "point",
  "2026-12", "products list", "ArF Immersion GT80A", "Company product list (GT61A to GT80A, ArF immersion).")
r("PT-P-116", TRI, "light_source.keyi_hongyuan.spec", "Keyi Hongyuan's ArF excimer light source, 6 kHz / 60 W, as relayed by Triolo from Open Source Securities (2020)",
  60, "", "", "W", "point", "2020-06", "note on Keyi Hongyuan", "has completed manufacturing of a 6 kHz / 60 W lithography-machine light source",
  "CTS's note [83] for P2S-021 cites Triolo; Triolo cites a broker report (Open Source Securities, 29 Jun 2020; not reachable as a public "
  "document here). A secondary relay: C.")
r("PT-CTS-101", CTSD, "china.duvi_stock.chinese_owned.2026q1", "CTS's DUVi imports attributable to Chinese-owned fabs, 2012-2026Q1 (its model on ASML data, customs and the Select Committee)",
  343, 312, 383, "systems", "range stated", "2026Q1", "Appendix E, China's aggregate installed base",
  "Subtracting an estimated 42 / 52 / 67 imports at four multinational fabs yields an estimated 312 / 343 / 383 systems imported for Chinese-owned fabs",
  "CTS's model output: ASML's ArFi revenue x China share / price (PT-P-104, PT-P-105), China's province customs data (GACC portal, a query "
  "interface: the project's own customs rows TRADE-A3, CU1 hold the national series), the Select Committee's 2021-24 counts (PT-P-101), less "
  "multinational fabs 42/52/67. Graded C here as CTS's model on those inputs.")
r("PT-CTS-102", CTSD, "fleet.ai_allocation.china_advanced_fabs.2026", "CTS's share of advanced lithography capacity at advanced logic and DRAM fabs devoted to AI chips, 2026",
  0.10, 0.05, 0.20, "share", "range stated", "2026", "Appendix F, AI allocation",
  "We estimate that 5% / 10% / 20% of advanced lithography capacity is devoted to AI chips.",
  "CTS's judgement (C): Ascend 950 dies at 4-7% of SemiAnalysis's 60k wafers a month (SemiAnalysis paid content, not inspected; PT-P-107 the "
  "public 2023 reading), Huawei volumes from Epoch (D1E-P-001/002; Epoch's chip-sales CSV, PT-P-003's capture), CXMT HBM 9-17% on "
  "Epoch's 30k wafers (Epoch traces it to SemiAnalysis).")

out = Path(__file__).with_name("claims_duv.csv")
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS, quoting=csv.QUOTE_MINIMAL)
    w.writeheader()
    for row in rows:
        w.writerow({k: row.get(k, "") for k in COLS})
print(len(rows), "rows ->", out)
