"""Lane PX1b (D-RS-PX1B-01 item 6): writes research/PX1B/indep_px1b.csv, the round-2 results for the 13 PX1 rows that were
cts_only_no_primary_found. research/PX1/make_independence_px1.py overlays these rows (status, CTS value, evidence, method, difference,
basis, sets) on its own; values, old values and grades stay computed from the tree and the base by that script.
Run from the repository root: python research/PX1B/make_indep_px1b.py
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "research/PX1B/indep_px1b.csv"
COLS = ["param_id", "status", "cts_ifp_value", "primary_evidence_ids", "method", "diff_and_why", "basis", "cts_ifp_sets"]

CN_TRACE = ("CTS's footnotes: TrendForce's Huawei + Cambricon (purchased October 2026 data, paywalled; CTS Table A28, D1E-CTS-024 / -027) "
            "x CTS's 1.35 for the other Chinese designers (80% interval 1.15-1.7, 'mainly on IDC market data ... (via Reuters)', "
            "corrected with Enflame's prospectus and MetaX's annual report; D1E-CTS-025, C). ")
CN_PRIM = ("Primaries: Huawei files no Ascend unit counts (none found); Cambricon files units sold of 'intelligent chips and boards' "
           "(2024 38,941, 2025 117,436; PX1B-P-031-g1 / -030-g1, A), all product lines and not B300e, about 5% of the Huawei + Cambricon "
           "compute. Convention: calendar year of sale, B300e (dense 8-bit / 5,000), world. ")
R = {}
for y in (2022, 2023):
    R[f"west_core.cn_sales.{y}"] = (
        "cts_only_no_primary_found", {2022: "11000", 2023: "15000"}[y], "PX1B-P-030-g1, -031-g1 (Cambricon units, A: later years, a minority part)",
        "kept: the formula reads CTS's row alone (TrendForce Huawei + Cambricon x CTS's 1.35)",
        CN_TRACE + CN_PRIM + "No public unit series for this year (Epoch starts in 2024; Cambricon's 2022-23 reports not read: under 5% "
        "of the total). Kept, grade C.", "cts_ifp_relay", "central")
for y, cts, ep, hi, eid in ((2024, "68000", "73,800", "100,000", "PX1B-P-040-g1"), (2025, "220000", "220,200", "297,000", "PX1B-P-041-g1"),
                            (2026, "450000", "353,000 on Epoch's full-year 2026 view (1.5M Ascend units by chip x Epoch's H100e a chip; "
                             "Cambricon at its H1 rows only)", "477,000", "PX1B-P-043; PX1B-P-042-g1")):
    R[f"west_core.cn_sales.{y}"] = (
        "cts_as_one_of_several", cts,
        f"{eid} (Epoch Huawei + Cambricon, C as the house grades Epoch's Ascend rows; its Cambricon rows rest on Cambricon's filed units); PX1B-P-030-g1, -031-g1 (Cambricon, A); D1E-CTS-025 (C)",
        f"widened (D-RS-PX1B-02, -04): low = central = CTS's {int(cts):,}; high = Epoch's Huawei + Cambricon x CTS's 1.35, drawn PERT",
        CN_TRACE + CN_PRIM + f"Epoch's Huawei + Cambricon {ep} B300e x 1.35 = {hi}, above CTS's point. One B secondary cannot move the "
        "central (range rule (a), single-quantity reading); a source on the row's basis outside it widens the row. The high reuses CTS's "
        "1.35 (CTS's judgement). Huawei (about 95% of Epoch's figure) has no primary; Epoch's Ascend counts follow one analyst "
        "(SemiAnalysis), so the Epoch sums are C. Grade C." + (" 2026: the first filing used H1 x 2 (461,000), a floor; replaced by "
        "Epoch's full-year view (D-RS-PX1B-04, F2)." if y == 2026 else ""), "mixed", "central;low;high")
R["west_core.cn_sales.2027"] = (
    "cts_only_no_primary_found", "1100000", "",
    "kept: the formula reads CTS's row alone (TrendForce's forecast x 1.35)",
    CN_TRACE + "A forecast: no primary can state 2027 sales; Epoch publishes no 2027 Huawei series. Kept, grade C.", "cts_ifp_relay", "central")

R["west_core.sales_scale"] = (
    "cts_only_no_primary_found", "+-25% (80%) on TrendForce",
    "USC1-CTS-020-g1 (C); PX1 robustness rows (px1_sales.csv); PX1-P-201/-202-g1 (unit statements, B); PX1B-P-010-g1 (NT 10-Q, A)",
    "kept: the formula reads CTS's judgement alone",
    "CTS's footnote: 'We think it is 80% likely the TrendForce yearly totals ... are within 25% of actual sales', correlated across years "
    "(Appendix A spreadsheet, Compute allocation row 96): CTS's own judgement on a paid series, no source named. No primary states the "
    "error of a unit series. Since PX1 the series is NVIDIA's filed revenue (A) / a price per B300e anchored on the CEO's unit statements "
    "(B: a machine-transcript relay; NVIDIA's own transcript of the October 2025 keynote not found) plus the other designers (Epoch, B, "
    "about a third). Its components on 2026 (inference, C): Epoch's price ends -8% / +9%, the Blackwell anchor read through September "
    "+11%, the other designers' +-35% x 0.32 = +-11%: about +-18% in quadrature, about +-30% all at one end, against this band's "
    "+-31%. Narrowing to the quadrature figure would need the anchors at A (or a ruling extending D-RS-PX1-09a's part-by-part reading "
    "to this row, not taken here); the NVIDIA board's investigation (NT 10-Q, 4 Dec 2026, PX1B-P-010-g1) is a further caveat on the CEO's "
    "statements as anchors (the filing says the historical statements were not misstated). Kept, grade C.",
    "cts_ifp_relay", "low;central;high")

R["west_core.us_share"] = (
    "cts_only_no_primary_found", "0.75 (0.67-0.80 p10-p90)",
    "PX1B-P-001..-007, -060 (NVIDIA customer-HQ revenue, Taiwan end-customer estimates, fiscal 2025 Singapore billing, A, another basis; reliance caveat PX1B-P-010-g1); PX1B-P-008/-009 (China Hopper "
    "shipments, A); PX1B-P-020..-023 (hyperscaler long-lived assets, A; their reading C); PT-P-012, -013 (Epoch customs-based arrivals, B)",
    "kept: the formula reads CTS's model output alone, widened",
    "CTS's footnotes: a model output, not data: world production less China's installs, allocated to nine regions 'in proportion to the "
    "AI data center capacity each added that year' (USC1-CTS-021), the additions from FERC (2023-24, converted to IT power) and "
    "SemiAnalysis's paid estimates (2025-26) (USC1-CTS-033); the US 25 of 30 GW ex-China added 2023-26 (USC1-CTS-022/-023). Primaries "
    "found are on other bases. NVIDIA reports revenue by DIRECT customers' headquarters since Q3 fiscal 2026 (before: billing location, "
    "18% Singapore-billed in fiscal 2025 against under 2% shipped there, PX1B-P-060): US-headquartered 69.3% of fiscal 2026 (Feb 2025-Jan 2026) and "
    "69.6% of the first half of fiscal 2027 (78% Q1, 62% Q2); Taiwan-headquartered (ODMs) 20.7% (fiscal 2026 + H1 fiscal 2027 pooled; fiscal 2026 alone 19.6%), of whose Data Center revenue NVIDIA "
    "puts 76% (fiscal 2026) / 86% (Q3 fiscal 2026) with end customers in the US AND Europe (no US-only split). Reading that on the row's "
    "basis needs two judged steps (the US-sited share of US-headquartered buyers' chips 0.75-0.9; the US part of 'US and Europe' "
    "0.8-0.95) and the Chinese-designed chips in the world base (about 4%): 0.62-0.76 (inference, C). Microsoft + Alphabet + Meta put "
    "0.756 (0.62-0.92) of their latest year's increase in long-lived assets in the US (all assets, three buyers, Microsoft on a "
    "statutory-company basis; C). Epoch's customs-based arrivals: 0.720 cumulative to 2026Q2 and 0.777 in H1 2026 (B); about 0.74 at end-2026 is lane PX1's extrapolation (C). All inside 0.59-0.85; none states the installed-"
    "location share of world AI compute on the row's basis with A, so the central stays (range rule (a)), and C readings inside the "
    "range do not widen it. Convention: installed location, share of world installed B300e (US- and Chinese-designed) at end-2026, "
    "calendar; NVIDIA's are headquarters / revenue / fiscal. Grade C.", "cts_ifp_relay", "central")

R["west_core.allies_share"] = (
    "cts_only_no_primary_found", "0.097 (84.7% - 75%)", "PX1B-P-001..-004 (NVIDIA, A, another basis); PT-P-019 (Epoch, B; cross-check)",
    "kept: CTS's shares' difference; range judgement 0.05-0.15",
    "CTS's footnotes: two model outputs' difference (US and allies 84.7% less the US 75%), allies being the regions whose end-2026 AI "
    "compute is mostly in NATO members or major non-NATO allies (CTS's definition). Primaries: NVIDIA's only end-customer estimate joins "
    "the US and Europe (Taiwan-headquartered Data Center revenue, 76-86%), and 'Other' headquarters are 1.8% of its revenue: neither "
    "isolates the allies. Epoch's arrivals 0.113 (B), inside the range. Kept, grade C.", "cts_ifp_relay", "central")

FLOW = ("CTS's footnote: 'We put it at 82% (70-87%) in 2027 and 76% (63-84%) in 2028, based on' SemiAnalysis's datacenter forecasts "
        "(USC1-CTS-030; SemiAnalysis's public text: US +38 GW IT in 2027, ex-US 'gain a lot of market share in 2028', PT-P-015/-017, B; "
        "its regional additions are paid). A forecast share: no primary can state it. History on another basis (A filings, C reading): "
        "the US share of the year's increase in long-lived assets was Microsoft 62% (to June 2025) and 68% (to June 2026), Alphabet 73% "
        "(2025), Meta 92% (2025): no fall visible through mid-2026, which neither confirms nor refutes a 2027-28 fall. ")
R["west_core.us_flow_ratio.2027"] = (
    "cts_only_no_primary_found", "82% (70-87%) of ex-China AI MW added", "PX1B-P-020..-023 (hyperscaler assets, A; reading C); PT-P-015, -017 (B)",
    "kept: CTS's judgement on SemiAnalysis's forecasts (the formula reads CTS's rows)", FLOW + "Kept, grade C.", "cts_ifp_relay", "low;central;high")
R["west_core.us_flow_ratio.2028"] = (
    "cts_only_no_primary_found", "76% (63-84%)", "PX1B-P-020..-023 (hyperscaler assets, A; reading C); PT-P-015, -017 (B)",
    "kept: CTS's judgement on SemiAnalysis's forecasts", FLOW + "Kept, grade C.", "cts_ifp_relay", "low;central;high")

WAFER = ("CTS's footnote 117 (PX1B-P-050): a B300 is two dies of 'about 800 mm²' ('like the B100 in the DUVi report'), 63 gross dies a "
         "300 mm wafer, 77% yield 'at the same defect density' as its DUVi report's Tables 17-18: 63 x 0.77 / 2 = 24.3; a Rubin is two "
         "compute dies of about the same size at 3.5 B300e: 85. CTS's yield is its own model's yield WITH redundancy (DUVi report: "
         "defect-free 50-65% for a 500 mm² die, 'overall yield approaching 70–80% after accounting for redundancy ... and binning', PX1B-P-051-g1), while "
         "lane PX1's 0.42-0.6 is a Poisson defect-free yield: two definitions, so part of the gap is definitional. Primaries: NVIDIA "
         "says 'reticle-limited' dies (PX1-P-101, A) and ASML's field is 858 mm² (PX1-P-102, A); NVIDIA states no die area; TSMC "
         "publishes no product yields (its defect-density curves are relative charts: chart reads, not used). CTS's own text also cites "
         "'TSMC's yield of 60% for NVIDIA's H100s' (a press relay), which on its geometry gives 63 x 0.6 / 2 = 18.9. ")
R["west_core.b300e_per_wafer.n4"] = (
    "cts_only_no_primary_found", "24", "PX1B-P-050, -051-g1 (CTS's arithmetic and yield definition, C); PX1-P-101, -102 (NVIDIA, ASML, A: geometry)",
    "kept: the formula reads CTS's 24 alone; no primary for the die area or the yield",
    WAFER + "Diagnostic only (implied wafers); no probed output reads it. Kept, grade C.", "cts_ifp_relay", "central")
R["west_core.b300e_per_wafer.n3"] = (
    "cts_only_no_primary_found", "85", "PX1B-P-050, -051-g1 (C); PX1-P-101..-105 (NVIDIA, ASML, A; die count relayed B)",
    "kept: the formula reads CTS's 85 alone; no primary for the die area or the yield",
    WAFER + "On N3 the Rubin's 3.5 B300e is NVIDIA's (17.5 / 5 PF, A); the yield is the open factor. Diagnostic only. Kept, grade C.",
    "cts_ifp_relay", "central")

with OUT.open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, quoting=csv.QUOTE_ALL, lineterminator="\n")
    w.writerow(COLS)
    for k, v in R.items():
        w.writerow((k,) + v)
print(len(R), "rows ->", OUT)
