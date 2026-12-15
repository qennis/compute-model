"""Writes research/PX2/claims_misc.csv (lane PX2, D-RS-PX2-01 3(e), (f)): SMIC's FinFET capacity (2020 annual report; the May 2020 SMSC
announcement; the 4Q22 release), BIS's statement on the former VEU fabs, TSMC Nanjing's planned capacity
and ASML's 2026 China guidance. Quotes are substrings of the evkit capture's text (pdftotext / tags stripped, whitespace collapsed).
Run from the repository root."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
B = dict(provenance="independent", grade="A", verifier_status="unverified", quote_en="", derivation="", depends_on="", verifier_notes="",
         supersedes="", low="", high="")
R = [
    dict(claim_id="PX2-S-001", item="smic.finfet_capacity_installed.2020", quantity="SMIC's installed FinFET capacity at end-2020 (12-inch wafers a month; SMSC's SN1 line)",
         value=15000, unit="wafers per month", uncertainty_type="point", as_of="2020-12", source_title="SMIC, Annual Report 2020 (Chairman's statement)",
         url="https://smic.cdn.shwebspace.com/uploads/e00981.pdf", date="2021-04", page_or_figure="Chairman's statement (PDF p. 9)", source_type="company filing",
         quote="as for FinFET technology, the Company reached the target of 15,000 wafers installed FinFET capacity as planned", capture_id="C-f7072f75f27bd53e",
         notes="SMIC's only FinFET line in 2020 was SMSC's SN1 (Shanghai); SMIC does not disclose FinFET capacity after 2020."),
    dict(claim_id="PX2-S-002", item="smic.smsc_capacity.2020-05", quantity="SMSC (SMIC South) 14nm capacity reached by May 2020, and its target (wafers a month)",
         value=6000, high=35000, unit="wafers per month", uncertainty_type="point", as_of="2020-05", source_title="SMIC, HKEX announcement: capital increase in SMSC (15 May 2020)",
         url="https://www1.hkexnews.hk/listedco/listconews/sehk/2020/0515/2020051502013.pdf", date="2020-05", page_or_figure="p. 4-5", source_type="company filing",
         quote="SMSC has reached a manufacturing capacity of 6,000 14 nanometer wafers per month and aims to reach a manufacturing capacity of 35,000 14 nanometer and below wafers per month",
         capture_id="C-bd1c5e359c98678f", notes="high = the target (35,000), not a range. Total investment US$9.059 billion (same page)."),
    dict(claim_id="PX2-S-003", item="smic.capacity_8in_eq.2022q4", quantity="SMIC monthly capacity, 8-inch equivalent wafers, 4Q22",
         value=714000, unit="wafers per month", uncertainty_type="point", as_of="2022-12", source_title="SMIC, Fourth quarter 2022 earnings release (9 Feb 2023)",
         url="https://smic.cdn.shwebspace.com/uploads/63e4d9b4/Q422_EN.pdf", date="2023-02", page_or_figure="Capacity (p. 7)", source_type="company filing",
         quote="Monthly capacity increased to 714,000 8’’ equivalent wafers in 4Q22 from 706,000 8” equivalent wafers in 3Q22", capture_id="C-a73359c1d3280108",
         notes="Company-wide, all nodes; utilisation 79.5% in 4Q22."),
    dict(claim_id="PX2-F-001", item="us.bis.former_veu_fabs_china.licensing_policy", quantity="BIS licensing policy for the former VEU fabs in China (Samsung, SK hynix, Intel Dalian): operate, not expand",
         value="", unit="", uncertainty_type="qualitative", as_of="2025-08", source_title="BIS, Department of Commerce Closes Export Controls Loophole for Foreign-Owned Semiconductor Fabs in China (press release, 29 Aug 2025)",
         url="https://www.bis.gov/press-release/department-commerce-closes-export-controls-loophole-foreign-owned-semiconductor-fabs-china", date="2025-08", page_or_figure="body",
         source_type="government press release", quote="BIS intends to grant export license applications to allow former VEU participants to operate their existing fabs in China. However, BIS does not intend to grant licenses to expand capacity or upgrade technology at fabs in China",
         capture_id="C-80bc748a46f35d96", notes="Bounds the multinational fabs' share of 2026 imports (US-origin tools only; ASML scanners are not US items, but an expansion needs the US tools too)."),
    dict(claim_id="PX2-F-002", item="tsmc.nanjing.planned_capacity", quantity="TSMC Nanjing planned capacity (12-inch wafers a month, 16nm, from 2H 2018)",
         value=20000, unit="wafers per month", uncertainty_type="point", as_of="2016-03", source_title="TSMC, press release 28 Mar 2016 (Nanjing investment)",
         url="https://pr.tsmc.com/english/news/1887", date="2016-03", page_or_figure="body", source_type="company press release",
         quote="Planned capacity is 20,000 12-inch wafers per month, and the facility is scheduled to commence production of 16nm process technology in the second half of 2018",
         capture_id="C-a928869c18988fa3", notes="A multinational fab in China; its immersion tools are in 'to China' but not in the Chinese-owned fleet."),
    dict(claim_id="PX2-Q-001", item="asml.china_share_of_revenue.2026_guidance", quantity="ASML's expected China share of 2026 revenue (guidance, Jan 2026)",
         value=0.2, unit="share", uncertainty_type="point", as_of="2026", source_title="ASML, Q4 and FY2025 results video transcript (28 Jan 2026)",
         url="https://ourbrand.asml.com/m/2c5d94d7b9619350/original/ASML-Results-Video-Transcript-Q4-and-FY-2025.pdf", date="2026-01", page_or_figure="p. 2",
         source_type="company statement", quote="which is around 20% of the backlog and therefore 20% of our revenue is what we expect the China business to come in at",
         derivation="percent -> fraction", capture_id="C-f03d5e46132b84d7", notes="2025: China 33% of net system sales (29.1% of total net sales)."),
]
with open(ROOT / "research/PX2/claims_misc.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, COLS)
    w.writeheader()
    for r in R:
        w.writerow({c: {**B, **r}.get(c, "") for c in COLS})
print(len(R))
