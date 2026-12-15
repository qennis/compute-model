"""Writes research/S0/claims_s0.csv (lane S0, D-RS-S0-01): two primary claims read from evkit captures and three derived rows
(the H200 and Cambricon updates to Q4's legs and the recomposed end-2026 split), numbers from research/S0/s0.py.
Ingest: python -m pipeline.evidence.ingest research/S0/claims_s0.csv --collection S0 --extractor "lane S0"."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s0  # noqa: E402

COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
rows = []


def r(**kw):
    rows.append({"verifier_status": "unverified", "provenance": "independent", **kw})


r(claim_id="S0-P-001", item="nvidia.china.dc_compute_revenue_outlook.usd.fy27q4",
  quantity="NVIDIA's outlook for Q4 FY2027 (Nov 2026 to Jan 2027): Data Center compute revenue from China assumed",
  value=0, unit="USD", uncertainty_type="point", as_of="2026-11",
  source_title="NVIDIA, CFO commentary on third quarter fiscal 2027 results (SEC EDGAR exhibit, Nov 2026)",
  url="https://www.sec.gov/Archives/edgar/data/1045810/000104581026000088/q3fy27cfocommentary.htm", date="2026-11",
  page_or_figure="Outlook", quote="We are not assuming any Data Center compute revenue from China in our outlook.",
  source_type="company filing", grade="A", capture_id="C-271f030998372f6b",
  notes="An assumption of the guidance, not a shipment record: the same sentence stood in the Q3 FY2027 outlook (Q6-2-001), and USD 2.4bn "
        "of Data Center Hopper products then shipped to China in that quarter (D1E-P-004, same document). Lane S0 reads it as the central "
        "for Nov-Dec 2026 H200 shipments, with Q4's 60k high kept.")
r(claim_id="S0-P-002", item="china.domestic.enflame.cards_sold.units.2025",
  quantity="Enflame AI accelerator cards and modules sold (销量, incl. those in its systems and clusters), 2025; 2024 38,045; 2023 24,661",
  value=66330, low="", high="", unit="cards", uncertainty_type="point", as_of="2025",
  source_title="上海燧原科技股份有限公司 首次公开发行股票并在科创板上市招股说明书 (Enflame, STAR Market IPO prospectus, cninfo, Sep 2026)",
  url="https://static.cninfo.com.cn/finalpage/2026-09-08/1225552227.PDF", date="2026-09-08",
  page_or_figure="Section 6, 三、(一) 主要产品的产销情况, p. 1-1-175 (PDF page 176)",
  quote="2025 年度\n74,159\n66,330\n89.44%",
  quote_en="2025: produced 74,159, sold 66,330, sell-through 89.44% (unit: cards); 2024: 49,422 / 38,045; 2023: 24,795 / 24,661",
  source_type="IPO prospectus", grade="A", capture_id="C-b45005890055932a",
  notes="The primary behind CTS's footnote on its 1.35 multiplier (CTS appendix A: 'correct them with Enflame's prospectus'). The table "
        "note: 销量 includes cards sold as cards and those integrated in its computing systems and clusters. Differs from the 36Kr relay "
        "Q4-1-022 (2023 21,173; 2024 21,789; 2025 64,890), which no derivation reads; Q4's other-designer rows use IDC's remainder for the "
        "central and the filings for the low, so the difference (+1,440 cards in 2025) moves no leg by more than about 0.001M H100e. "
        "The same prospectus puts Enflame's 2025 share of China's AI accelerator market at about 1.7% (IDC with its own units), "
        "Cambricon's at about 2.9% (IDC).")

ho, hn = s0.h200_old, s0.h200_new
H = s0.H200
r(claim_id="S0-D-001", item="china.licensed.h200.h100e.2026",
  quantity="Licensed H200s shipped to China (Hong Kong included, Q4's convention), calendar 2026, H100e (8-bit; 1.0 per H200)",
  value=round(hn[1]), low=round(hn[0]), high=round(hn[2]), unit="H100e", uncertainty_type="range derived", as_of="2026-12",
  source_title="Lane S0 derivation (research/S0/s0.py)", url="", date="2026-12-06", page_or_figure="", quote="",
  source_type="derivation", grade="C",
  derivation=(f"Feb-Apr 0 (RDR-009, A). May-Jul: 0 | {H['may_jul'][1]:,.0f} | {H['may_jul'][2]:,.0f}: FT's ~20,000 to ByteDance and Tencent "
              f"(Q6-2-003, C) as the central; high = under 1% of Data Center revenue (F2-005, A) x USD 89bn (RTT-013, B) / USD 22k. "
              f"Aug-Oct: USD 2.4bn (D1E-P-004, A) / USD 30k | 25.6k | 22k (PX1-P-022, B: Epoch's 2025 H100 / H200 interval and geometric "
              f"mean, 2026 at 2025's) = {H['aug_oct'][0]:,.0f} | {H['aug_oct'][1]:,.0f} | {H['aug_oct'][2]:,.0f}. Nov-Dec: 0 | 0 | 60,000 "
              f"(S0-P-001's zero guidance, A; Q4's high, Q6-2-001). x 1.0 H100e per H200 (RC-031, B; Q4-4-018, A)."),
  depends_on="RDR-009;Q6-2-003;F2-005;RTT-013;D1E-P-004;PX1-P-022;S0-P-001;Q6-2-001;RC-031;Q4-4-018",
  notes=(f"Replaces Q4's rows 8-9 in research/Q4/vintage_stock.csv ({ho[0]:,.0f} | {ho[1]:,.0f} | {ho[2]:,.0f} H100e: FT ~20k to Aug, C, plus "
         "a Sep-Dec projection on NVIDIA's zero guidance, D), made before NVIDIA reported USD 2.4bn of Hopper shipments to China in "
         "Aug-Oct. The FT's 20k may already sit in Aug-Oct (overlap at most 20k, inside the range). CTS 80k (40k-150k) and IFP 100k "
         "(20k-200k) H200s (D1E-CTS-017, D1E-IFP-006) are cross-checks only. About 600,000 H200s reported held in Hong Kong awaiting "
         "Beijing's approval (F2-001, C) are not NVIDIA shipments recorded as revenue and are not counted."))
co, cn = s0.cam_old, s0.cam_new
r(claim_id="S0-D-002", item="china.domestic.cambricon.h100e.2026h2",
  quantity="Cambricon AI chips shipped, 2026H2, H100e: Q3 from the filed revenue, Q4 at half of Q4's H2 projection",
  value=round(cn[1]), low=round(cn[0]), high=round(cn[2]), unit="H100e", uncertainty_type="range derived", as_of="2026-12",
  source_title="Lane S0 derivation (research/S0/s0.py)", url="", date="2026-12-06", page_or_figure="", quote="",
  source_type="derivation", grade="D",
  derivation=(f"Q3 2026: revenue RMB 3,530,828,294.64 (ROUT-009, A) / H1 2026 revenue RMB 5,995,573,619.61 (same filing) x Epoch's H1 "
              f"Siyuan 590 units 95,717 (Q4-1-007, B; Epoch allocates Cambricon's units in proportion to reported revenue) = "
              f"{s0.cam_q3_units:,.0f} units x Epoch's 0.2587 H100e a unit (24,763 / 95,717) = {s0.cam_q3_h100e:,.0f} H100e. Q4 2026: half of "
              f"Q4's 2026H2 projection ({co[0]:,.0f} | {co[1]:,.0f} | {co[2]:,.0f} H100e, D). Sum."),
  depends_on="ROUT-009;Q4-1-007;D1E-P-002",
  notes="Replaces Q4's row 21 (Cambricon 2026H2 projection, D) for the quarter now filed; the unfiled quarter stays Q4's projection, so D.")
oc = s0.old_c
nc = s0.new_c
r(claim_id="S0-D-003", item="china.stock0.composition.end2026",
  quantity="Composition of China's in-China base AI chip stock at end-2026 (shipped, 8-bit H100e, ex-RTX, ex-rented abroad): domestic share; "
           "smuggled and licensed in the derivation",
  value=round(nc["domestic"], 4), low="", high="", unit="dimensionless", uncertainty_type="point", as_of="2026-12",
  source_title="Lane S0 derivation (research/S0/s0.py on research/Q4/vintage_stock.csv)", url="", date="2026-12-06", page_or_figure="",
  quote="", source_type="derivation", grade="D",
  derivation=(f"Q4's vintage rows (Q4-D-001-c1: central sums domestic {s0.old_legs['domestic'][1]:,.0f}, smuggled {s0.old_legs['smuggled'][1]:,.0f}, "
              f"licensed {s0.old_legs['licensed'][1]:,.0f} H100e; {oc['domestic']:.4f} / {oc['smuggled']:.4f} / {oc['licensed']:.4f}) with rows "
              f"8-9 replaced by S0-D-001 and row 21 by S0-D-002: domestic {s0.new_legs['domestic'][1]:,.0f}, smuggled "
              f"{s0.new_legs['smuggled'][1]:,.0f}, licensed {s0.new_legs['licensed'][1]:,.0f} H100e = {nc['domestic']:.4f} / "
              f"{nc['smuggled']:.4f} / {nc['licensed']:.4f} (domestic / smuggled / licensed). One stream at its low or high, the others "
              "central (D-RS-D1-05's method): domestic " + " | ".join(f"{x:.4f}" for x in s0.oaat_new["domestic"]) + ", smuggled "
              + " | ".join(f"{x:.4f}" for x in s0.oaat_new["smuggled"]) + ", licensed " + " | ".join(f"{x:.4f}" for x in s0.oaat_new["licensed"]) + "."),
  depends_on="Q4-D-001-c1;S0-D-001;S0-D-002",
  notes="CTS / IFP-free: Q4's rows rest on Epoch, the designers' filings, IDC relays, NVIDIA / AMD filings and press, none on CTS or IFP. "
        "Grade D: the largest unfiled leg, Huawei's 2026H2 (Q4 row 17, a projection), and 2026 smuggling (row 30) have no primary.")

out = Path(__file__).with_name("claims_s0.csv")
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=COLS, quoting=csv.QUOTE_MINIMAL)
    w.writeheader()
    for row in rows:
        w.writerow({k: row.get(k, "") for k in COLS})
print(f"wrote {out} ({len(rows)} rows)")
