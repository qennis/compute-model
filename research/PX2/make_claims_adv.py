"""Writes research/PX2/claims_adv.csv (lane PX2, D-RS-PX2-07): the BIS rule of 17 Oct 2023 (88 FR 73424) for ally.leakage.window_q's
high end (AC-07), and PX2-D-NW0-3, PX2-D-NW0-2 restated at grade C with the owner-share judgement named (AC-11). Run from the
repository root."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
FR = dict(source_title="BIS, Export Controls on Semiconductor Manufacturing Items, interim final rule, 88 FR 73424 (released 17 Oct 2023, published 25 Oct 2023)",
          url="https://www.govinfo.gov/content/pkg/FR-2023-10-25/html/2023-23049.htm", date="2023-10-25", source_type="gov", provenance="independent",
          grade="A", uncertainty_type="qualitative", verifier_status="unverified", capture_id="C-044022b9de2f4d8f")
rows = [
    dict(FR, claim_id="PX2-R-001", quantity="Effective date of BIS's SME rule of October 2023", item="us.bis.sme_rule_2023.effective_date", as_of="2023-11-17",
         page_or_figure="DATES", quote="DATES: Effective dates: This rule is effective November 17, 2023, except for amendatory instruction 5, which is effective January 1, 2026.",
         notes="Lane PX2, D-RS-PX2-07 (AC-07): cited for ally.leakage.window_q's high end in place of CTS's relay (RS1-006-g1)."),
    dict(FR, claim_id="PX2-R-002", quantity="Scope of BIS's SME rule of October 2023: the 3B001 licence requirement extended to Macau and Country Group D:5, and a 0% de minimis for the specified lithography equipment of 3B001.f.1.b.2.b",
         item="us.bis.sme_rule_2023.scope", as_of="2023-11-17", page_or_figure="SUMMARY / Background",
         quote="expand the license requirement to Macau and destinations specified in Country Group D:5; (6) revises the de minimis provisions to add a 0% de minimis rule for items described in new ECCN 3B001.f.1.b.2.b",
         notes="China is in D:5, so the requirement runs country-wide; with the 0% de minimis it reaches the listed DUV immersion class shipped from abroad. Lane PX2, D-RS-PX2-07 (AC-07)."),
]
line = [ln for ln in (ROOT / "research/PX2/fleet_derivation.csv").read_text().splitlines() if ln.startswith("N_W0,chinese_owned_v05,")][0]
v = line.split(",")
rows.append(dict(claim_id="PX2-D-NW0-3", quantity="ASML immersion scanners acquired by Chinese-owned fabs by end-2026 (the stock at 2027Q1): to-China counts from primaries x the lane's owner-share judgement by period",
                 item="china.duvi_stock.chinese_owned.end2026.v05", value=v[2], low=v[8], high=v[9], unit="systems", uncertainty_type="range stated", as_of="N_W0",
                 source_title="Lane PX2, research/PX2/fleet_derivation.csv (derive_fleet.py)", url="local:research/PX2/fleet_derivation.csv", date="2026-12",
                 page_or_figure="row N_W0,chinese_owned_v05", quote=line, source_type="computed from primaries and a judgement", provenance="independent", grade="C",
                 derivation=("sum over 2010-2026 of imports to China (ASML 20-F units x the Select Committee's PRC shares for 2022-24; China's customs at ASML's prices, "
                             "n = k (V - N Pd) / (Pi - Pd), other years; 2026 at ASML's 2026 quarterly prices, Q4 at the Q1-Q3 mean) x the lane's JUDGEMENT of the "
                             "Chinese-owned share by period: before 2019 0.25 / 0.40 / 0.65, 2019-21 0.55 / 0.70 / 0.90, 2022 0.77 / 0.95 / 1.00, 2023-26 0.90 / 0.95 / 1.00 "
                             "(no fab-level tool counts exist; bounded by the multinational fabs' records and the CTS-relayed province cross-check); low / central / high "
                             "take the low / central / high shares; no retirements"),
                 depends_on="PX2-D-NW0-2;PX2-D-2025-C2;PX2-D-2026-FY2;PX2-F-001;PX2-F-002", verifier_status="unverified", supersedes="PX2-D-NW0-2",
                 notes="Grade C: a model output that embeds the lane's owner-share judgement, graded as CTS's equivalent (PT-CTS-101, C, D-RS-PT-04 item 7). Lane PX2, D-RS-PX2-07 (AC-11).",
                 capture_id=""))
with open(ROOT / "research/PX2/claims_adv.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, COLS)
    w.writeheader()
    for r in rows:
        w.writerow({c: r.get(c, "") for c in COLS})
print(len(rows))
