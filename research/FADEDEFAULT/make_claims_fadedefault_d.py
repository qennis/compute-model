"""Lane FADEDEFAULT, D-RS-FADE-07g item 2: FADE-216-R02-c2 supersedes FADE-216-R02-c1, provenance official -> vendor (US9177219B2 is
ASML's patent, the same page as QS-RW-013-v1, vendor). Quote, value, grade, capture and verification unchanged. Writes
research/FADEDEFAULT/claims_fadedefault_d.csv (ingested with --keep-superseded-labels). Run from the repository root."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
e = next(r for r in csv.DictReader(open(ROOT / "evidence/tables/evidence.csv", encoding="utf-8")) if r["evidence_id"] == "FADE-216-R02-c1")
c = json.loads(e["legacy_fields"])
r = {k: str(c.get(k, "") or "") for k in COLS}
r.update(claim_id="FADE-216-R02-c2", supersedes="FADE-216-R02-c1", provenance="vendor", grade=e["grade"], quote=e["quote"],
         verifier_status="accepted", verifier_notes=e["verifier_notes"] or c.get("verifier_notes", ""), capture_id="C-4673dbd96c200470",
         notes=("Lane FADEDEFAULT, D-RS-FADE-07g item 2: provenance official -> vendor (US9177219B2 is ASML's patent on its own products / "
                "service, the same page as QS-RW-013-v1, vendor; D-RS-STG-01 ruling 4). Quote, value, grade, capture and verification "
                "unchanged; no value change. Supersedes FADE-216-R02-c1. " + e["notes"]))
with open(ROOT / "research/FADEDEFAULT/claims_fadedefault_d.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, COLS)
    w.writeheader()
    w.writerow(r)
print("1 row")
