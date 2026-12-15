"""Lane PX1 (D-RS-PX1-07): repoints west_core.sales.<y> from PX1-P-201..-203 and PX1-P-224 to their superseding rows (-g1: grades
B and C, research/PX1/regrade_claims_px1.csv), with the census rule's record and the full 'excluding China' passage in the reason.
Values unchanged. Rows edited in place in evidence/tables/derivations.csv (QUOTE_ALL). Run from the repository root:
    python research/PX1/make_derivations_px1_e.py
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "evidence" / "tables" / "derivations.csv"
OLD = re.compile(r"PX1-P-(201|202|203|224)(?!-g1)")
GR = {"201": "A -> B", "202": "A -> B", "203": "A -> B", "224": "B -> C"}
PASSAGE = ("[lane PX1, D-RS-PX1-07] The Hopper anchor (PX1-P-201) in full, as the keynote transcript has it: 'This doesn’t include "
           "China and and and Asia, so this is just the West. Okay? This is just we’re excluding China. So Hopper, in its entire life, "
           "4,000,000 GPUs.' The central reads it as the world less China: Epoch's H100 / H200 bucket already excludes the China-only "
           "parts (A800, H800, H20) and H100 / H200 sales to China were barred from September 2022, so the bucket and the CEO's count "
           "cover the same sales; 'and Asia' is a spoken aside, with no sign that Japan, Korea, Singapore, Taiwan or India are left out. "
           "Under the 'West only' reading 4 million is not a count of the bucket and Hopper stays unrescaled (factor 1.0): 2022 / 2023 / "
           "2024 / 2025 = 121,000 / 527,000 / 1,961,000 / 5,586,000 against 120,000 / 502,000 / 1,890,000 / 5,568,000 (px1_sales.csv, "
           "robustness rows hopper_unrescaled), inside sales_scale.")
rows = list(csv.DictReader(open(P, newline="", encoding="utf-8")))
cols = list(rows[0].keys())
for r in rows:
    if not r["param_id"].startswith("west_core.sales.") or r["param_id"] == "west_core.sales_scale":
        continue
    hit = sorted(set(m.group(1) for m in OLD.finditer(r["evidence_ids"] + r["args"])))
    r["evidence_ids"] = OLD.sub(lambda m: m.group(0) + "-g1", r["evidence_ids"])
    r["args"] = OLD.sub(lambda m: m.group(0) + "-g1", r["args"])
    if hit and "D-RS-PX1-07" not in r["reason"]:
        rec = "; ".join(f"PX1-P-{h}-g1, which supersedes PX1-P-{h} (QAG: grade {GR[h]}; values unchanged)" for h in hit)
        r["reason"] += (" " + PASSAGE + f" Census rule (phase 8, CONVENTIONS.md section 2): reads {rec} (lane PX1, D-RS-PX1-07: the "
                        "GTC Washington keynote is read through Investing.com's machine transcript, a relay; HSBC's share is an analyst "
                        "estimate relayed by Epoch).")
    print(r["param_id"], hit)
with open(P, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=cols, quoting=csv.QUOTE_ALL, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
