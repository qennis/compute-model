"""Lane PX1b, D-RS-PX1B-04 (fixes from CHECK_PX1B_FABLE.csv, 8747ff95). Writes research/PX1B/claims_px1b_b.csv (collection PX1B):
superseding rows (-g1) for PX1B-P-010, -020, -030, -031, -040, -041, -042, -051, and two new claims: PX1B-P-043 (Huawei + Cambricon,
calendar 2026, B300e, on Epoch's full-year 2026 view) and PX1B-P-060 (NVIDIA's fiscal 2025 Singapore footnote).
Run from the repository root: python research/PX1B/make_claims_px1b_b.py
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_claims_px1b import COLS, H100E_PER_B300E, epoch_cn  # noqa: E402

OUT = ROOT / "research/PX1B/claims_px1b_b.csv"
base = {r["claim_id"]: r for r in csv.DictReader(open(ROOT / "research/PX1B/claims_px1b.csv", newline="", encoding="utf-8"))}
SUP = " [Supersedes {old} (D-RS-PX1B-04, {f}).]"


def sup(old, f, **k):
    r = dict(base[old])
    r.update(k)
    r["claim_id"], r["supersedes"] = old + "-g1", old
    r["notes"] = r["notes"] + SUP.format(old=old, f=f)
    return r


ep = epoch_cn()
rows = []
# F1 / F3: the Epoch sums, graded C (the house grades the same Epoch Ascend rows C: Q4-1-002 / -004, one analyst's 910C count);
# -042 quotes a Huawei 2026 row (the old quote was an AMD row) and says it is H1 only, a floor on the year
C3 = (" Graded C, as the house grades the same Epoch Ascend rows (Q4-1-002, -004: Epoch's 910C count follows one analyst, "
      "SemiAnalysis's ~600,000).")
rows.append(sup("PX1B-P-040", "F3", grade="C", notes=base["PX1B-P-040"]["notes"] + C3))
rows.append(sup("PX1B-P-041", "F3", grade="C", notes=base["PX1B-P-041"]["notes"] + C3))
rows.append(sup("PX1B-P-042", "F1, F3", grade="C", quote=ep["2026"]["quote"],
                notes=base["PX1B-P-042"]["notes"] + C3 + " January-June only: a floor on the year, not a reading of it (PX1B-P-043 is "
                "the full-year reading). The earlier row's quote was an AMD line (a line-pairing error in make_claims_px1b.py, fixed)."))

# F2: Epoch's full-year 2026 view on the row's basis
mix = {"950PR": (750000, 0.505), "910C": (430000, 0.76), "950DT": (320000, 0.505)}   # RHBM2-013 / RVOL-009 units; ROUT-003 H100e
hua_h100e = sum(u * h for u, h in mix.values())
hua = hua_h100e / H100E_PER_B300E
camb = ep["2026"]["Cambricon"] / H100E_PER_B300E
tot = hua + camb
rows.append(dict(
    claim_id="PX1B-P-043", quantity="Huawei + Cambricon AI chips, calendar 2026, B300e, on Epoch's full-year 2026 view",
    item="epoch.huawei_cambricon_b300e.2026.full_year", value=f"{round(tot, -2):.0f}", low="", high="", unit="B300e",
    uncertainty_type="point (Epoch's median units)", as_of="2026", source_title="Lane PX1b computation on Epoch's Huawei roadmap and chip rows",
    url="", date="2026-12-06", page_or_figure="", quote="", quote_en="", source_type="derivation", provenance="independent", grade="C",
    derivation=("Huawei: Epoch's median 1.5M Ascend units for 2026 by chip, 750,000 950PR + 430,000 910C + 320,000 950DT (240,000 on "
                "CXMT / XMC HBM + 80,000 on smuggled HBM) (RHBM2-013 / RVOL-009), x Epoch's H100e a chip (950PR and 950DT 0.505, "
                f"910C 0.76: ROUT-003) = {hua_h100e:,.0f} H100e / 2.52653 = {hua:,.0f} B300e; Cambricon: Epoch's CSV, January-June "
                f"2026 only, {camb:,.0f} B300e (no full-year figure; counted at H1, an understatement of at most about 3% of the total)"),
    depends_on="RHBM2-013;RVOL-009;ROUT-003;PX1B-P-042-g1", verifier_status="unverified", verifier_notes="", supersedes="",
    notes=("On west_core.cn_sales' basis (calendar year, B300e, dense 8-bit / 5,000) before CTS's 1.35. Units: Epoch's 'produce' "
           "series; its 2025 figure (800,000, Q4-1-038) equals the CSV's 2025 Huawei units sold (800,000), so the roadmap's units and "
           "the CSV's are one series. Every step is Epoch's (units by chip and H100e by chip); no mix is judged here. Grade C (Epoch's "
           "Ascend counts, as Q4-1-002 / -004)."), capture_id=""))

# F4: verbatim Cambricon quotes; F5: locators and the DUVi quote; U2: the NT 10-Q note
rows.append(sup("PX1B-P-030", "F4", quote="智能芯片 片 127,673 117,436 857,057 409.84 201.57 0.63 及板卡", notes=base["PX1B-P-030"]["notes"] + " The quote follows the PDF's text order: the product cell '智能芯片及板卡' (intelligent chips and boards) wraps, so '及板卡' comes after the row's numbers and percentages (production / sales / inventory change)."))
rows.append(sup("PX1B-P-031", "F4", quote="智能芯片 片 25,042 38,941 851,666 -88.90 51.05 -2.22 及板卡", notes=base["PX1B-P-031"]["notes"] + " The quote follows the PDF's text order: the product cell '智能芯片及板卡' (intelligent chips and boards) wraps, so '及板卡' comes after the row's numbers and percentages (production / sales / inventory change)."))
rows.append(sup("PX1B-P-020", "F5", page_or_figure="Item 8, Note 18 (Segment information and geographic data)"))
rows.append(sup("PX1B-P-051", "F5", page_or_figure="Main text beside Figure 10 (NXT:1980i and more advanced DUVi systems enable Ascend AI chips)",
                quote="with overall yield approaching 70–80% after accounting for redundancy (i.e. excluding defects that do not affect chip "
                      "capability due to redundant circuits) and binning",
                notes=base["PX1B-P-051"]["notes"] + " The yield also counts binning: chips that 'achieve lower performance than "
                      "defect-free versions but are still marketable'."))
rows.append(sup("PX1B-P-010", "U2", notes=(
    "The board's investigation (from 8 Nov 2026) concerns the CEO's relationship with a former executive of Megaspeed International "
    "Pte. Ltd. (the only firm the filing names); material weaknesses in internal control were identified; the filing says they 'did "
    "not result in a misstatement' of previously issued historical statements. The filing also says NVIDIA 'is re-evaluating certain "
    "shipments of controlled products in Taiwan for compliance with U.S. rules and regulations', and that management's ICFR conclusion "
    "in the fiscal 2026 10-K and its disclosure-controls conclusions in that 10-K and the 10-Qs for the quarters ended 26 Apr and 26 Jul "
    "2026 'should no longer be relied upon'. Those filings are the sources of PX1B-P-001..-008 (revenue by customer headquarters, the "
    "Taiwan end-customer estimates, China shipments). Our inference, not the filing's words: a diversion risk on the end-use location "
    "of sales routed through Singapore-registered buyers; a caveat on the CEO's unit statements (PX1-P-201 / -202) as anchors. "
    "Qualitative; no number moves.")))

# F6: the fiscal 2025 Singapore footnote
rows.append(dict(
    claim_id="PX1B-P-060", quantity="Share of NVIDIA's fiscal 2025 revenue billed to Singapore, and shipments to Singapore (upper bound)",
    item="nvidia.revenue_share_singapore_billing.fy2025", value="0.18", low="", high="", unit="share", uncertainty_type="point",
    as_of="FY2025", source_title="NVIDIA Corporation, Form 10-K for the fiscal year ended January 26, 2025",
    url="https://www.sec.gov/Archives/edgar/data/1045810/000104581025000023/nvda-20250126.htm", date="2025-02-26",
    page_or_figure="Item 8, Note 17, footnote (1) to the geographic revenue table",
    quote=("Singapore represented 18 % of fiscal year 2025 total revenue based upon customer billing location. Customers use Singapore to "
           "centralize invoicing while our products are almost always shipped elsewhere. Shipments to Singapore were less than 2 % of "
           "fiscal year 2025 total revenue."), quote_en="", source_type="company filing (SEC 10-K)", provenance="independent", grade="A",
    derivation="", depends_on="", verifier_status="unverified", verifier_notes="", supersedes="",
    notes=("Why NVIDIA's billing-location figures (fiscal 2025 and before) say nothing on where chips are installed; NVIDIA moved to "
           "customer headquarters in Q3 fiscal 2026 (PX1B-P-004's note)."), capture_id="C-3b3e65a012ba31d5"))

with OUT.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=COLS, quoting=csv.QUOTE_ALL)
    w.writeheader()
    w.writerows(rows)
print(len(rows), "rows ->", OUT)
print(f"Huawei 2026 {hua:,.0f} + Cambricon H1 {camb:,.0f} = {tot:,.0f} B300e; x 1.35 = {tot * 1.35:,.0f}")
