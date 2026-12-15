"""Lane PX1b (D-RS-PX1B-01): primaries for the 13 PX1 rows still cts_only_no_primary_found. Writes research/PX1B/claims_px1b.csv
(collection PX1B), every row read from an evkit capture made or re-read in this lane:

  NVIDIA's geographic revenue (customer-headquarters basis since Q3 fiscal 2026) and its end-customer estimate for
  Taiwan-headquartered Data Center revenue (10-K FY2026, 10-Qs Q3 FY2026, Q1 / Q2 FY2027), its China Hopper shipments
  (Q2 FY2027 10-Q, Q3 FY2027 CFO commentary), the hyperscaler share of Data Center revenue (Q1 FY2027 10-Q), the NT 10-Q of
  4 Dec 2026 (export-control review); the long-lived assets by geography of Microsoft, Alphabet and Meta (10-Ks); Cambricon's
  units sold (annual reports 2024 / 2025); Epoch's Huawei + Cambricon B300e by year (its CSV); CTS's per-wafer footnote and its
  DUVi report's yield-with-redundancy sentence.
Run from the repository root: python research/PX1B/make_claims_px1b.py
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "research/PX1B/claims_px1b.csv"
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
H100E_PER_B300E = 2.52653      # west_core.h100e_per_b300e (PX1-P-104 / PT-P-002, A)

NV10K26 = dict(source_title="NVIDIA Corporation, Form 10-K for the fiscal year ended January 25, 2026",
               url="https://www.sec.gov/Archives/edgar/data/1045810/000104581026000021/nvda-20260125.htm", date="2026-02-25",
               source_type="company filing (SEC 10-K)", capture_id="C-581e74286ed1c618")
NVQ3FY26 = dict(source_title="NVIDIA Corporation, Form 10-Q for the quarter ended October 26, 2025",
                url="https://www.sec.gov/Archives/edgar/data/1045810/000104581025000230/nvda-20251026.htm", date="2025-11-19",
                source_type="company filing (SEC 10-Q)", capture_id="C-9607a996e71174f8")
NVQ1FY27 = dict(source_title="NVIDIA Corporation, Form 10-Q for the quarter ended April 26, 2026",
                url="https://www.sec.gov/Archives/edgar/data/1045810/000104581026000052/nvda-20260426.htm", date="2026-05-20",
                source_type="company filing (SEC 10-Q)", capture_id="C-95c269f2f978b3a3")
NVQ2FY27 = dict(source_title="NVIDIA Corporation, Form 10-Q for the quarter ended July 26, 2026",
                url="https://www.sec.gov/Archives/edgar/data/1045810/000104581026000075/nvda-20260726.htm", date="2026-08-26",
                source_type="company filing (SEC 10-Q)", capture_id="C-6cc55513ff9e0b32")
NVQ3FY27C = dict(source_title="NVIDIA, CFO Commentary on Third Quarter Fiscal 2027 Results (SEC exhibit)",
                 url="https://www.sec.gov/Archives/edgar/data/1045810/000104581026000088/q3fy27cfocommentary.htm", date="2026-11",
                 source_type="company filing (SEC 8-K exhibit)", capture_id="C-c0cbf99b88e3f211")
NVNT = dict(source_title="NVIDIA Corporation, Form 12b-25 (NT 10-Q) for the quarter ended October 25, 2026",
            url="https://www.sec.gov/Archives/edgar/data/1045810/000104581026000095/q3fy27nt10-q.htm", date="2026-12-04",
            source_type="company filing (SEC NT 10-Q)", capture_id="C-05975fa1b7a6bf88")
MSFT = dict(source_title="Microsoft Corporation, Form 10-K for the fiscal year ended June 30, 2026",
            url="https://www.sec.gov/Archives/edgar/data/789019/000119312526323660/msft-20260630.htm", date="2026-07-29",
            source_type="company filing (SEC 10-K)", capture_id="C-3aa43a012cf4f74d")
GOOG = dict(source_title="Alphabet Inc., Form 10-K for the fiscal year ended December 31, 2025",
            url="https://www.sec.gov/Archives/edgar/data/1652044/000165204426000018/goog-20251231.htm", date="2026-02-05",
            source_type="company filing (SEC 10-K)", capture_id="C-502ad12d80d01eed")
META = dict(source_title="Meta Platforms, Inc., Form 10-K for the fiscal year ended December 31, 2025",
            url="https://www.sec.gov/Archives/edgar/data/1326801/000162828026003942/meta-20251231.htm", date="2026-01-29",
            source_type="company filing (SEC 10-K)", capture_id="C-83d2553bcf29d40e")
CAMB25 = dict(source_title="Cambricon Technologies (中科寒武纪科技股份有限公司), 2025 Annual Report (2025 年年度报告)",
              url="https://static.cninfo.com.cn/finalpage/2026-03-13/1225007336.PDF", date="2026-03-13",
              source_type="company filing (SSE STAR annual report)", capture_id="C-a65a9e0e2b0942e3")
CAMB24 = dict(source_title="Cambricon Technologies (中科寒武纪科技股份有限公司), 2024 Annual Report (2024 年年度报告)",
              url="https://static.cninfo.com.cn/finalpage/2025-04-19/1223155683.PDF", date="2025-04-19",
              source_type="company filing (SSE STAR annual report)", capture_id="C-93e25e3e194ca1d1")
EPOCH = dict(source_title="Epoch AI, AI chip sales data, timelines by chip (CSV, estimates generated 2026-11-24, read 2026-12-05)",
             url="https://epoch.ai/data/ai_chip_sales_timelines_by_chip.csv", date="2026-11", source_type="research organisation dataset",
             capture_id="C-efd7a5221d1a2772")
CTS = dict(source_title="Center for Technology & Statecraft, A US-China Net Assessment in AI Compute (web report, read 2026-12-04)",
           url="https://techstatecraft.org/compute", date="2026-12", source_type="think tank report", capture_id="C-0cb1973876a911b4")
DUV = dict(source_title="CTS (Brown & Khan), The case for a China-wide ban on DUVi exports", url="https://techstatecraft.org/duv/",
           date="2026-12", source_type="think tank report", capture_id="C-5eac95a5ae36636b")

HQ = ("Convention: NVIDIA's geographic revenue is by the location of its DIRECT customers' headquarters since Q3 fiscal 2026 (before: "
      "billing location, which put 18% of fiscal 2025 revenue in Singapore though 'Shipments to Singapore were less than 2 %'); "
      "it is not the installed (end-use) location the model's shares are on, and it is TOTAL revenue (Data Center about 90%). NVIDIA's "
      "fiscal year N runs Feb N-1 - Jan N.")


def row(**k):
    base = dict(low="", high="", uncertainty_type="point", quote_en="", provenance="independent", derivation="", depends_on="",
                verifier_status="unverified", verifier_notes="", supersedes="")
    base.update(k)
    return base


def epoch_cn():
    """Epoch's Huawei + Cambricon B300e by calendar year (H100e median / 2.52653), with one quoted CSV line per year."""
    path = next((ROOT / "evidence/evkit/store").glob("*/C-efd7a5221d1a2772")) / "payload.csv"
    lines = path.read_text(encoding="utf-8").splitlines()
    rows = list(csv.reader(lines))
    out = {}
    for x in rows[1:]:
        if x[1] in ("Huawei", "Cambricon"):
            # D-RS-PX1B-04 (F1): the quoted line is the raw line that starts with the row's name. Pairing raw lines with parsed
            # rows (zip) drifted where a field holds a line break, and PX1B-P-042 quoted an AMD row.
            line = next(s for s in lines if s.startswith(x[0] + ","))
            y = x[2][:4]
            o = out.setdefault(y, {"Huawei": 0.0, "Cambricon": 0.0, "lo": 0.0, "hi": 0.0, "quote": None})
            o[x[1]] += float(x[8])
            o["lo"] += float(x[9] or x[8])
            o["hi"] += float(x[10] or x[8])
            if x[1] == "Huawei" and o["quote"] is None:
                o["quote"] = line
    return out


def main():
    rows = [
        row(**NV10K26, claim_id="PX1B-P-001", quantity="NVIDIA total revenue from customers headquartered in the United States, fiscal 2026",
            item="nvidia.revenue_by_customer_hq.us.fy2026", value="149617", unit="USD million", as_of="FY2026",
            page_or_figure="Item 8, Note 16 (Segment information), Geographic Revenue based upon Customer Headquarters Location",
            quote="Geographic Revenue based upon Customer Headquarters Location (1): (In millions) United States $ 149,617", grade="A",
            notes=HQ + " Fiscal 2026 (Feb 2025 - Jan 2026): United States 149,617; Taiwan 42,345; China (including Hong Kong) 19,677; "
                  "Other 4,299; total 215,938 (USD million). US-headquartered direct customers: 69.3% of total revenue."),
        row(**NV10K26, claim_id="PX1B-P-002", quantity="Share of NVIDIA's Data Center revenue from Taiwan-headquartered customers attributed to end customers in the United States and Europe, fiscal 2026",
            item="nvidia.dc_revenue_taiwan_hq.end_customer_us_europe_share.fy2026", value="0.76", unit="share", as_of="FY2026",
            page_or_figure="Item 8, Note 16, footnote (2) to the geographic revenue table",
            quote="we estimate 76 % of Data Center revenue from Taiwan-headquartered customers was attributed to end customers based in the United States and Europe",
            grade="A", notes=HQ + " NVIDIA's own estimate of the END-CUSTOMER location for the Taiwan-headquartered part (ODMs), US and "
                  "Europe together; no US-only split is given."),
        row(**NV10K26, claim_id="PX1B-P-003", quantity="Share of NVIDIA's total revenue from customers headquartered outside the United States, fiscal 2026 (2025, 2024: 41%, 48%)",
            item="nvidia.revenue_share_customer_hq_outside_us.fy2026", value="0.31", unit="share", as_of="FY2026",
            page_or_figure="Item 8, Note 16", quote="Revenue from sales to customers headquartered outside of the United States accounted for 31 %, 41 %, and 48 % of total revenue for fiscal years 2026, 2025, and 2024",
            grade="A", notes=HQ),
        row(**NVQ3FY26, claim_id="PX1B-P-004", quantity="Share of NVIDIA's Data Center revenue from Taiwan-headquartered customers attributed to end customers in the United States and Europe, Q3 fiscal 2026 (Aug - Oct 2025)",
            item="nvidia.dc_revenue_taiwan_hq.end_customer_us_europe_share.q3fy2026", value="0.86", unit="share", as_of="Q3FY2026",
            page_or_figure="Notes, geographic revenue table, footnote (2)",
            quote="we estimate 86 % of Data Center revenue from Taiwan-headquartered customers is attributed to end customers based in the United States and Europe",
            grade="A", notes=HQ + " The quarter in which NVIDIA changed from billing location to customer headquarters (footnote (1): billing "
                  "location 'often reflected a customer’s centralized invoicing location, even though our products were almost always shipped elsewhere')."),
        row(**NVQ1FY27, claim_id="PX1B-P-005", quantity="Share of NVIDIA's total revenue from customers headquartered outside the United States, Q1 fiscal 2027 (Feb - Apr 2026)",
            item="nvidia.revenue_share_customer_hq_outside_us.q1fy2027", value="0.22", unit="share", as_of="Q1FY2027",
            page_or_figure="Notes, geographic revenue",
            quote="Revenue from sales to customers headquartered outside of the United States accounted for 22 % of total revenue for the first quarter of fiscal year 2027",
            grade="A", notes=HQ + " Q1 fiscal 2027: United States 63,769; Taiwan 12,006; China (including Hong Kong) 4,550; Other 1,290; "
                  "total 81,615 (USD million). No end-customer footnote for Taiwan this quarter."),
        row(**NVQ1FY27, claim_id="PX1B-P-006", quantity="Hyperscalers' share of NVIDIA's Data Center revenue, Q1 fiscal 2027",
            item="nvidia.dc_revenue_hyperscaler_share.q1fy2027", value="0.5", unit="share", as_of="Q1FY2027",
            page_or_figure="Management's discussion, Data Center",
            quote="Hyperscaler revenue increased sequentially and remained at approximately 50% of Data Center revenue",
            grade="A", notes="About half of Data Center revenue goes to hyperscalers (US-headquartered CSPs), the rest to AI clouds, "
                  "industrial, enterprise and sovereign customers. Bears on how much of the US-headquartered revenue a hyperscaler "
                  "asset geography (PX1B-P-020..-022) can speak for."),
        row(**NVQ2FY27, claim_id="PX1B-P-007", quantity="Share of NVIDIA's total revenue from customers headquartered outside the United States, Q2 fiscal 2027 (May - Jul 2026)",
            item="nvidia.revenue_share_customer_hq_outside_us.q2fy2027", value="0.38", unit="share", as_of="Q2FY2027",
            page_or_figure="Notes, geographic revenue",
            quote="Revenue from sales to customers headquartered outside of the United States accounted for 38 % and 30 % of total revenue for the second quarter and first half of fiscal year 2027",
            grade="A", notes=HQ + " Q2 fiscal 2027: United States 60,074; Taiwan 26,985; China (including Hong Kong) 7,880; Other 1,282; "
                  "total 96,221; first half 123,843 / 38,991 / 12,430 / 2,573, total 177,837 (USD million)."),
        row(**NVQ2FY27, claim_id="PX1B-P-008", quantity="NVIDIA Data Center Hopper shipments to China, Q2 fiscal 2027, share of Data Center revenue (upper bound)",
            item="nvidia.dc_hopper_china_share.q2fy2027", value="0.01", unit="share", uncertainty_type="upper bound", as_of="Q2FY2027",
            page_or_figure="Management's discussion, Data Center",
            quote="Shipments of Data Center Hopper products to China during the second quarter of fiscal year 2027 were less than 1% of Data Center revenue",
            grade="A", notes="Legal US-designed shipments into China were under 1% of Data Center revenue in May - Jul 2026."),
        row(**NVQ3FY27C, claim_id="PX1B-P-009", quantity="NVIDIA Data Center Hopper shipments to China, Q3 fiscal 2027 (Aug - Oct 2026)",
            item="nvidia.dc_hopper_china.q3fy2027", value="2.4", unit="USD billion", as_of="Q3FY2027",
            page_or_figure="Data Center paragraph",
            quote="Shipments of Data Center Hopper products to China during the quarter were $2.4 billion", grade="A",
            notes="Against Data Center revenue of the quarter (PX1-P-007): a few per cent. Hopper (H200 under the USG licences) has more "
                  "B300e per dollar than H20; bears on the part of 2026's US-designed sales installed in China (1 - us_share - allies_share - rest)."),
        row(**NVNT, claim_id="PX1B-P-010", quantity="NVIDIA's board investigation includes whether export-control rules were violated (late Q3 fiscal 2027 10-Q)",
            item="nvidia.nt10q.q3fy2027.export_control_review", value="", unit="", uncertainty_type="qualitative", as_of="2026-12-04",
            page_or_figure="Part III, Narrative",
            quote="In addition, the investigation is reviewing whether there have been violations of export control rules.", grade="A",
            notes="The board's investigation (from 8 Nov 2026) concerns the CEO's relationship with a former executive of Megaspeed "
                  "International Pte. Ltd.; material weaknesses in internal control were identified; the filing says they 'did not result "
                  "in a misstatement' of previously issued historical statements. Qualitative: diversion risk on the end-use location "
                  "of Singapore-routed sales, and a caveat on the CEO's unit statements (PX1-P-201 / -202) as anchors; no number moves."),
        row(**MSFT, claim_id="PX1B-P-020", quantity="Microsoft long-lived assets classified as United States, 30 June 2026 (by the location of the controlling statutory company)",
            item="msft.long_lived_assets.us.fy2026", value="300354", unit="USD million", as_of="2026-06-30",
            page_or_figure="Item 8, Note 19 (Segment information and geographic data)",
            quote="United States $ 300,354 $ 230,069 $ 186,106 Other countries 175,159 141,833 115,263 Total $ 475,513 $ 371,902 $ 301,369",
            grade="A", notes="Basis: 'classified by the location of the controlling statutory company', not the physical site. 30 June "
                  "2026 / 2025 / 2024: US 300,354 / 230,069 / 186,106; other 175,159 / 141,833 / 115,263. US share of the stock 63.2%; of "
                  "the year's increase to June 2026 67.9% (to June 2025 62.3%). All long-lived assets, not AI accelerators alone."),
        row(**GOOG, claim_id="PX1B-P-021", quantity="Alphabet long-lived assets in the United States, 31 December 2025",
            item="googl.long_lived_assets.us.2025", value="195337", unit="USD million", as_of="2025-12-31",
            page_or_figure="Item 8, Note 15 (Information about segments and geographic areas)",
            quote="Long-lived assets: United States $ 138,993 $ 195,337 International 45,631 66,481 Total long-lived assets $ 184,624 $ 261,818",
            grade="A", notes="Property and equipment, net and operating lease assets by geography. 2024 / 2025: US 138,993 / 195,337; "
                  "international 45,631 / 66,481. US share of the stock 74.6%; of the 2025 increase 73.0%."),
        row(**META, claim_id="PX1B-P-022", quantity="Meta long-lived assets in the United States, 31 December 2025",
            item="meta.long_lived_assets.us.2025", value="173390", unit="USD million", as_of="2025-12-31",
            page_or_figure="Item 8, Note 15 (Segment and geographical information)",
            quote="United States $ 173,390 $ 117,478 Rest of the world (1) 23,414 18,790 Total long-lived assets $ 196,804 $ 136,268",
            grade="A", notes="Property and equipment, net and operating lease right-of-use assets. 2025 / 2024: US 173,390 / 117,478; "
                  "rest of the world 23,414 / 18,790. US share of the stock 88.1%; of the 2025 increase 92.4%."),
        row(claim_id="PX1B-P-023", quantity="US share of the year's increase in long-lived assets, Microsoft + Alphabet + Meta (latest fiscal year each)",
            item="hyperscalers3.long_lived_assets.us_share_of_increase", value="0.756", low="0.623", high="0.924", unit="share",
            uncertainty_type="range (across the three)", as_of="2025/2026", source_title="Lane PX1b computation on PX1B-P-020..-022",
            url="", date="2026-12-06", page_or_figure="", quote="", source_type="derivation", grade="C",
            derivation="(dUS) / (dUS + dOther) summed: Alphabet 2025 (56,344 / 20,850), Meta 2025 (55,912 / 4,624), Microsoft FY2026 "
                       "(70,285 / 33,326): 182,541 / 241,341 = 0.756; range = the three firms' own shares 0.68 / 0.73 / 0.92 and "
                       "Microsoft's FY2025 0.62", depends_on="PX1B-P-020;PX1B-P-021;PX1B-P-022", capture_id="",
            notes="An inference for west_core.us_share / us_flow_ratio on another basis: all long-lived assets (not AI chips), three "
                  "US-headquartered hyperscalers only (about half of NVIDIA's Data Center revenue, PX1B-P-006), Microsoft on a "
                  "statutory-company basis. Grade C; cross-check only."),
        row(**CAMB25, claim_id="PX1B-P-030", quantity="Cambricon intelligent chips and boards sold, 2025 (units)",
            item="cambricon.chips_and_boards_sold.2025", value="117436", unit="units", as_of="2025",
            page_or_figure="Section 3, (2) 产销量情况分析表 (production and sales volume table), p. 28-29",
            quote="智能芯片 片 127,673 117,436 857,057", quote_en="Intelligent chips and boards, pieces: produced 127,673; sold 117,436; inventory 857,057",
            grade="A", notes="All product lines (cloud and edge) in pieces; revenue 6,497 million RMB, 'nearly 100%' domestic. Epoch's "
                  "2025 Siyuan 590 count is 110,000 (Epoch strips edge units from this figure: evidence Q4-1-007), i.e. Epoch's "
                  "Cambricon rows rest on this primary. Cambricon is about 5% of the Huawei + Cambricon B300e (PX1B-P-041)."),
        row(**CAMB24, claim_id="PX1B-P-031", quantity="Cambricon intelligent chips and boards sold, 2024 (units)",
            item="cambricon.chips_and_boards_sold.2024", value="38941", unit="units", as_of="2024",
            page_or_figure="Section 3, (2) 产销量情况分析表, p. 30",
            quote="智能芯片 片 25,042 38,941 851,666", quote_en="Intelligent chips and boards, pieces: produced 25,042; sold 38,941; inventory 851,666",
            grade="A", notes="All product lines in pieces. Epoch's 2024 Siyuan 590 count: 25,000."),
        row(**CTS, claim_id="PX1B-P-050", quantity="CTS's B300 compute per 4nm-class wafer and its arithmetic (sidenote 117)",
            item="cts.b300e_per_wafer.n4.arithmetic", value="24", unit="B300e per wafer", as_of="2026",
            page_or_figure="Sidenote 117", quote="a wafer holds 63, with 77% yield at the same defect density, which makes 24 B300s",
            grade="C", provenance="independent",
            notes="CTS's own computation: two dies of 'about 800 mm²' a B300 ('like the B100 in the DUVi report (Figure 4)'), 63 gross "
                  "dies a 300 mm wafer, 77% yield at the defect density of its DUVi report's Tables 17 / 18, 63 x 0.77 / 2 = 24.3; Rubin "
                  "'two compute dies of about the same size, at 3.5 B300e', 24.3 x 3.5 = 85. The die area is CTS's (NVIDIA states "
                  "'reticle-limited', PX1-P-101; ASML's field 858 mm², PX1-P-102); the yield is CTS's model (PX1B-P-051)."),
        row(**DUV, claim_id="PX1B-P-051", quantity="CTS's DUVi report: overall yield with redundancy for a large die (its yield model)",
            item="cts.duvi.yield_with_redundancy_large_die", value="0.75", low="0.7", high="0.8", unit="share", uncertainty_type="range",
            as_of="2026", page_or_figure="Section on 7nm throughput (Table 17's discussion; Appendix C)",
            quote="with overall yield approaching 70–80% after accounting for redundancy", grade="C",
            notes="CTS's yield counts dies usable after redundancy (defects that do not affect the chip's capabilities), not defect-free "
                  "dies; defect-free yield for a 500 mm² 7nm die is put at 50-65% in the same sentence. This is why CTS's 77% for a "
                  "B300 die sits above lane PX1's Poisson defect-free 0.42-0.6 (D-RS-PX1-06): two definitions, neither a primary."),
    ]

    # Epoch's Huawei + Cambricon B300e by year, on the row's basis with CTS's 1.35 for the other Chinese designers (CTS's judgement)
    ep = epoch_cn()
    for cid, y, extra in (("PX1B-P-040", "2024", ""), ("PX1B-P-041", "2025", ""),
                          ("PX1B-P-042", "2026", " January-June only (the CSV's 2026 rows; Q3 not yet in it).")):
        o = ep[y]
        b = (o["Huawei"] + o["Cambricon"]) / H100E_PER_B300E
        rows.append(row(**EPOCH, claim_id=cid, quantity=f"Huawei + Cambricon AI chips sold, {y}, B300e (Epoch){' (H1)' if y == '2026' else ''}",
                        item=f"epoch.huawei_cambricon_b300e.{y}{'h1' if y == '2026' else ''}", value=f"{round(b, -2):.0f}",
                        low=f"{round(o['lo'] / H100E_PER_B300E, -2):.0f}", high=f"{round(o['hi'] / H100E_PER_B300E, -2):.0f}",
                        unit="B300e", uncertainty_type="median (5th-95th percentile sums)", as_of=y,
                        page_or_figure=f"Huawei and Cambricon rows with start dates in {y}", quote=o["quote"], grade="B",
                        derivation="sum of 'Compute estimate in H100e (median)' (and the 5th / 95th columns) / 2.52653 over the year's "
                                   "Huawei and Cambricon rows",
                        notes=f"Huawei {o['Huawei'] / H100E_PER_B300E:,.0f} + Cambricon {o['Cambricon'] / H100E_PER_B300E:,.0f} B300e. "
                              "Low / high are sums of the rows' 5th / 95th percentiles (an outer bound, not the sum's percentiles). On "
                              "west_core.cn_sales' basis this is x CTS's 1.35 for the other Chinese designers." + extra))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    if OUT.exists():  # the ingested record (D-RS-PX1B-04): never rewritten; corrections go to claims_px1b_b.csv as superseding rows
        print(OUT, "exists (ingested); not rewritten")
        return
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS, quoting=csv.QUOTE_ALL)
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "rows ->", OUT)
    for k in sorted(ep):
        print(k, {a: round(v / H100E_PER_B300E) for a, v in ep[k].items() if a != "quote"})


if __name__ == "__main__":
    main()
