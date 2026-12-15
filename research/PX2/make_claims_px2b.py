"""Writes research/PX2/claims_px2b.csv (lane PX2b, D-RS-PX2-08..): the Select Committee's scope wording and restricted-entity revenue
shares, the Huxiu / Caijing 11 article behind CTS's note 233 (the insider's 80 and <= 5; Shen Bo's ~1,400, a ceiling on all ASML
lithography tools), and the lane's Chinese-owned counts for 2021-24 (the committee's 'to the PRC' totals x CTS's province rule) with the
corrected litho.N_W0 central. Run from the repository root after research/PX2/derive_fleet.py."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
SC = dict(source_title="House Select Committee on the CCP, Selling the Forges of the Future (report, 7 Oct 2025, PDF)",
          url="https://selectcommitteeontheccp.house.gov/sites/evo-subsites/selectcommitteeontheccp.house.gov/files/evo-media-document/selling-the-forges-of-the-future.pdf",
          date="2025-10-07", source_type="government report", provenance="independent", grade="A", verifier_status="unverified",
          capture_id="C-4840f318e6a15aba")
HX = dict(source_title="Gu Lingyu and Wu Junyu, 'Despite the US embargo, why are ASML lithography sales in China soaring?' (Caijing 11, via Huxiu, 9 Nov 2023)",
          url="https://m.huxiu.com/article/2278507.html", date="2023-11-09", source_type="news", provenance="independent",
          verifier_status="unverified", capture_id="C-e26503e64e3f31ef")
rows = [
    dict(SC, claim_id="PX2-SC-SCOPE-1", quantity="Scope of the Select Committee's toolmaker revenue series: sales to semiconductor facilities based in the PRC",
         item="select_committee.scope.prc_based_facilities", uncertainty_type="qualitative", as_of="2024", page_or_figure="Key Finding 2 (p. 15)",
         quote="sales to PRC-based semiconductor facilities",
         notes="The committee's own wording for its PRC revenue series. Lane PX2b (D-RS-PX2-08 3(b)): with PX2-SC-SCOPE-2 it bears on note 198's question 2."),
    dict(SC, claim_id="PX2-SC-SCOPE-2", quantity="ASML's 2024 sales to the PRC as a share of its revenue (the committee's figure; 59% by unit volume)",
         item="select_committee.asml_prc_revenue_share.2024", value="0.36", unit="share", uncertainty_type="point", as_of="2024",
         page_or_figure="Section on ASML (p. 28-29)", quote="ASML’s 2024 sales to the PRC were 36% by revenue compared to 59% by unit",
         derivation="36% as written, percent -> fraction",
         notes=("Our reading, not the committee's words: 36% is ASML's own China share of 2024 total net sales by geographic region (W2-002: 36.07%, "
                "EUR 10,195.1m of 28,262.9m), a region that holds every fab located in China, multinational ones included. So the committee's 'to the "
                "PRC' figures match ASML's all-of-China region, not a Chinese-owned subset. Lane PX2b, D-RS-PX2-08.")),
    dict(SC, claim_id="PX2-SC-SCOPE-3", quantity="Source of the numerator of Table 8's PRC shares: ASML's China-specific sales data reviewed by the committee (not public)",
         item="select_committee.table8.numerator", uncertainty_type="qualitative", as_of="2024", page_or_figure="Endnote 113",
         quote="The sales specific to China (the numerator) were available in data reviewed by the Select Committee.",
         notes="The denominator is ASML's 2024 Annual Report (US GAAP), p. 67. Nothing in the report restricts the numerator to Chinese-owned customers. Lane PX2b."),
    dict(SC, claim_id="PX2-SC-RE-1", quantity="ASML's 2024 revenue from PRC entities restricted at the time of sale",
         item="select_committee.asml_rev_restricted_at_sale.2024", value="2980", unit="USD m", uncertainty_type="point", as_of="2024",
         page_or_figure="Key Finding 4 (p. 23)", quote="while TEL sold $1.23 billion and ASML sold $2.98 billion",
         notes=("Context for the covered-facility shares (litho.covered_share*): about 27% of ASML's 2024 China revenue (EUR 10,195.1m, PX2-A-CN-2024, at "
                "the ECB's 2024 USD 1.082, PX2-FX-2024), systems and service. Revenue, not tools, and 'restricted' (Entity List and other lists) is not "
                "the bill's covered-facility list. Lane PX2b.")),
    dict(SC, claim_id="PX2-SC-RE-2", quantity="Share of four of the five toolmakers' combined 2022-24 China revenue from entities restricted as of February 2025",
         item="select_committee.toolmakers_rev_currently_restricted.2022_24", value="0.45", unit="share", uncertainty_type="point", as_of="2024",
         page_or_figure="Key Finding 4a (p. 23)", quote="45% of their combined 2022 to 2024 total revenue",
         derivation="45% as written, percent -> fraction",
         notes="'For 4 of the 5 Toolmakers ... from China came from currently restricted Chinese companies'. Revenue of four toolmakers (which four is not stated), not ASML's scanners. Lane PX2b."),
    dict(SC, claim_id="PX2-SC-RE-3", quantity="ASML and TEL combined, 2024: revenue from currently restricted (Feb 2025) entities as a share of worldwide revenue (restricted at time of sale: 9%)",
         item="select_committee.asml_tel_rev_currently_restricted.2024", value="0.19", unit="share", uncertainty_type="point", as_of="2024",
         page_or_figure="Key Finding 4 (p. 23)", quote="The same figures for ASML and TEL combined in 2024 were 19% and 9%.",
         derivation="19% as written, percent -> fraction",
         notes="Worldwide revenue base. ASML's China share of 2024 revenue was 36% (W2-002), so for ASML and TEL roughly half of China revenue went to currently restricted entities (our arithmetic; TEL's China share differs). Lane PX2b."),
    dict(HX, claim_id="PX2-HX-001", quantity="An unnamed senior industry insider's own estimate: NXT:1980Di in China at most 80 (Nov 2023)",
         item="china.nxt1980di_stock.2023_insider", value="80", high="80", unit="systems", uncertainty_type="upper bound", as_of="2023-11",
         page_or_figure="article body", quote="国内的NXT1980Di目前不会超过80台", quote_en="the NXT1980Di in China currently number no more than 80",
         grade="D", notes=("CTS's note 233: the only source for its pre-2021 split of NXT:1980i vs older. One anonymous person's estimate ('根据他的估算'), "
                           "relayed by a magazine: grade D. Lane PX2b, D-RS-PX2-08 3(f).")),
    dict(HX, claim_id="PX2-HX-002", quantity="The same insider: NXT:2000i and later models in China at most 5 (Nov 2023)",
         item="china.nxt2000i_plus_stock.2023_insider", value="5", high="5", unit="systems", uncertainty_type="upper bound", as_of="2023-11",
         page_or_figure="article body", quote="而2000i及以后的型号不会超过5台", quote_en="and models 2000i and later no more than 5",
         grade="D", notes=("Contradicted by the Select Committee's Table 7: NXT:2050i / 2100i to China about 2.0 (FY2021) + 3.9 (FY2022) + 21.0 (FY2023), "
                           "measured (PT-P-118); CTS Table 38 reads 28. Lane PX2b.")),
    dict(HX, claim_id="PX2-HX-003", quantity="ASML China president Shen Bo (CIIE, 5 Nov 2023): ASML lithography tools in China, all types, will approach 1,400 by end-2023",
         item="china.asml_litho_all_types_stock.end2023", value="1400", high="1400", unit="systems", uncertainty_type="approximate", as_of="2023-12",
         page_or_figure="article body", quote="到2023年底，ASML在中国的光刻机总数将接近1400台",
         quote_en="by the end of 2023 the total number of ASML lithography machines in China will approach 1,400",
         grade="C", notes=("A ceiling on ALL ASML lithography tools in China (i-line, KrF, ArF dry and immersion; every fab, multinational included). "
                           "Never a DUVi central (note 199). An executive's statement relayed by a magazine: C. Lane PX2b.")),
]
# ---- the lane's Chinese-owned counts, 2021-24 (D-RS-PX2-09..12) -----------------------------------------------------------------------
fd = {(r["period"], r["route"]): r for r in csv.DictReader(open(ROOT / "research/PX2/fleet_derivation.csv"))}
TOT = {"2021": (16.0, "PT-P-118", "the Select Committee's Table 7 bar for FY2021, measured (PT-P-118, B; no Table 8 share for FY2021)"),
       "2022": (81 * 0.26, "PT-P-109;PT-P-110", "ASML's 81 ArFi units (PT-P-109) x the committee's 26% (PT-P-110)"),
       "2023": (125 * 0.45, "PT-P-112;PT-P-111", "ASML's 125 ArFi units (PT-P-112) x 45% (PT-P-111)"),
       "2024": (129 * 0.70, "PT-P-112;PT-P-102", "ASML's 129 ArFi units (PT-P-112) x 70% (PT-P-102)")}
own = {}
for y, (t, dep, txt) in TOT.items():
    s = fd[(y, "xcheck_cts_own_share")]
    v, lo, hi = (t * float(s[k]) for k in ("value", "low", "high"))
    own[y] = (v, lo, hi, t)
    rows.append(dict(claim_id=f"PX2-D-OWN-{y}", quantity=f"ASML immersion scanners to Chinese-owned fabs in China, {y}: the 'to the PRC' total less the multinational fabs by CTS's province rule",
                     item=f"china.duvi_imports.chinese_owned.{y}", value=f"{v:.2f}", low=f"{lo:.2f}", high=f"{hi:.2f}", unit="systems",
                     uncertainty_type="derived bound", as_of=y, source_title="Lane PX2b, research/PX2/claims_px2b.csv (make_claims_px2b.py, on research/PX2/fleet_derivation.csv)",
                     url="local:research/PX2/fleet_derivation.csv", date="2026-12", page_or_figure=f"row {y},xcheck_cts_own_share",
                     quote=",".join(s[k] for k in ("period", "route", "value", "N", "V_usd_m", "Pi_usd_m", "Pd_usd_m", "k", "low", "high")),
                     source_type="computed from primaries and a CTS relay", provenance="independent", grade="C",
                     derivation=(f"{txt} = {t:.2f}, x the Chinese-owned share {float(s['value']):.4f} ({float(s['low']):.4f}-{float(s['high']):.4f}) = "
                                 "1 - (Shaanxi + Liaoning + j x Jiangsu) / China total of Netherlands-origin lithography import value that year, j = 1.00 / 0.85 / 0.70 "
                                 "(CTS's province rule on the GACC province values CTS relays, PX3-R-001..004)"),
                     depends_on=dep + ";PX3-R-001;PX3-R-002;PX3-R-003;PX3-R-004", verifier_status="unverified",
                     notes=("Grade C: the totals are A (B for FY2021's chart bar), the subtraction is CTS's province rule on CTS-relayed province values (C): "
                            "value-weighted over all lithography, consignee registration not fab site, Jiangsu's Chinese-owned fabs (Hua Hong Wuxi) inside j. "
                            "Our own GACC province query failed (Bright Data 502, C-82aa15ca1db0f123). Lane PX2b, note 198."), capture_id=""))
cts = {"2021": 16, "2022": 21, "2023": 57, "2024": 90}
cut = sum(cts[y] - own[y][0] for y in cts)
cut_lo, cut_hi = sum(cts[y] - own[y][2] for y in cts), sum(cts[y] - own[y][1] for y in cts)
rows.append(dict(claim_id="PX2-D-NW0-CTSFIX", quantity="litho.N_W0's central with CTS's 2021-24 Table 38 counts put on its own Chinese-owned convention: CTS's 343 at 2026Q1 less the multinational fabs' 2021-24 imports, plus the 47 of 2026Q2-Q4",
                 item="china.duvi_stock.chinese_owned.2027q1.cts_corrected", value=f"{343 - cut + 47:.1f}", low=f"{343 - cut_hi + 47:.1f}", high=f"{343 - cut_lo + 47:.1f}",
                 unit="systems", uncertainty_type="derived bound", as_of="2027Q1", source_title="Lane PX2b, research/PX2/claims_px2b.csv (make_claims_px2b.py)",
                 url="local:research/PX2/claims_px2b.csv", date="2026-12", page_or_figure="PX2-D-OWN-2021..2024",
                 quote=f"CTS 2021-24 16+21+57+90 = 184; Chinese-owned {'+'.join(f'{own[y][0]:.2f}' for y in cts)} = {sum(own[y][0] for y in cts):.2f}; cut {cut:.2f} ({cut_lo:.2f}-{cut_hi:.2f})",
                 source_type="computed from primaries and a CTS relay", provenance="independent", grade="C",
                 derivation=(f"343 (PT-CTS-101, CTS: 2021-24 entered as Table 38's 184, 'to the PRC', with no multinational subtraction, its note 144) - "
                             f"{cut:.2f} (184 less PX2-D-OWN-2021..2024) + 47 (the row's judgement for 2026Q2-Q4) = {343 - cut + 47:.1f}; ends from j"),
                 depends_on="PT-CTS-101;PX2-D-OWN-2021;PX2-D-OWN-2022;PX2-D-OWN-2023;PX2-D-OWN-2024", verifier_status="unverified",
                 notes="The census-correction of litho.N_W0's central (D-RS-PX2-13). Lane PX2b.", capture_id=""))
with open(ROOT / "research/PX2/claims_px2b.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, COLS)
    w.writeheader()
    for r in rows:
        w.writerow({k: r.get(k, "") for k in COLS})
for y in cts:
    print(y, [round(x, 2) for x in own[y]])
print("cut", round(cut, 2), round(cut_lo, 2), round(cut_hi, 2), "N_W0", round(343 - cut + 47, 1))
