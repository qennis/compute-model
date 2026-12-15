#!/usr/bin/env python3
"""Merge verdicts (work/verdicts.jsonl) + derivations (work/derivations.jsonl) -> claims.csv. Run from research/Q4."""
import csv, json, os
COLS = ["claim_id","cand_id","workstream","topic","chip_model","stream","owner","owner_type","cluster_size","quantity","value","low","high","unit",
        "uncertainty_type","as_of","source_title","url","date","page_or_figure","quote","quote_en","source_type","provenance","grade",
        "depends_on","derivation","analogue","verifier_status","verifier_notes","correction_class"]
OVERRIDE_NOTES = {
 "R1-041": "Arithmetic re-run: 156.5+280.0+218.0+37.9+114.2+23.2 = 829.8 EF FP16 dense (licensed+domestic cumulative to 2025-06-30, no retirement) vs MIIT 788 EF (Q4-2-032); +406.9 EF smuggled = 1,237. Unit inputs verified (Q4-1-001..004, Q4-4-036); 910B 0.313 PF and Cambricon 0.314 PF are assumptions. The match is not a validation: MIIT's scope is unknown. MIIT's next figure (2,185 EF at mid-2026, B9) implies +1,397 EF in a year; new chips in that year were ~1.0-1.3M H100e (~1,000-1,300 EF FP16 dense incl. smuggled), so MIIT's growth is at or above supply and its precision basis may differ. Don't calibrate on MIIT.",
 "R3-013": "Not re-opened: URL is an EDGAR folder, not the document. The filer (CIK 1549802) is JD.com, per the researcher's notes, not VNET. Accepted on the excerpt ('Electronic equipment 3-5 years'), capped at C.",
}
rows = []
for line in open("work/verdicts.jsonl", encoding="utf-8"):
    if not line.strip(): continue
    v = json.loads(line)
    r = {c: v.get(c, "") for c in COLS}
    r["workstream"] = v.get("researcher", "")
    if v["cand_id"] in OVERRIDE_NOTES: r["verifier_notes"] = OVERRIDE_NOTES[v["cand_id"]]
    rows.append(r)
if os.path.exists("work/derivations.jsonl"):
    for line in open("work/derivations.jsonl", encoding="utf-8"):
        if line.strip():
            d = json.loads(line); rows.append({c: d.get(c, "") for c in COLS})
for r in rows:
    for k, val in r.items():
        if isinstance(val, (list, dict)): r[k] = json.dumps(val, ensure_ascii=False)
def key(r):
    p = r["claim_id"].split("-")
    return (p[1], int(p[2]) if len(p) > 2 and p[2].isdigit() else 0)
rows.sort(key=key)
with open("claims.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(rows)
from collections import Counter
print(len(rows), Counter(r["verifier_status"] for r in rows), Counter(r["grade"] for r in rows if r["verifier_status"]!="rejected"))
