"""Lane FADEDEFAULT, D-RS-FADE-07i: two superseding rows, no value change. Writes research/FADEDEFAULT/claims_fadedefault_e.csv (ingested
with --keep-superseded-labels). Run from the repository root.
- FDD-001-c1 supersedes FDD-001 (Fable FB-FD-07): depends_on names the in-force FADE-204-06-c1 (not the superseded FADE-204-06), with
  FADE-213-12-c2; graded D to match repair_down's grade cap D (D-RS-FADE-07d: a registered judgement). Value, unit, quote, capture unchanged.
- FADE-212-42-c2 supersedes FADE-212-42-c1 (07i item 5, the 07h addendum): a capture-ref row on C-9b2afbb464e7a2ab, another capture of
  the same URL whose payload sha256 is the one -c1 records and which holds the quote verbatim (checked by this lane). Quote, value,
  grade, labels and verification status unchanged."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
ev = {r["evidence_id"]: r for r in csv.DictReader(open(ROOT / "evidence/tables/evidence.csv", encoding="utf-8"))}


def base(eid):
    e = ev[eid]
    c = json.loads(e["legacy_fields"])
    r = {k: str(c.get(k, "") or "") for k in COLS}
    r.update(quote=e["quote"], grade=e["grade"], provenance=e["provenance"], verifier_notes=e["verifier_notes"] or c.get("verifier_notes", ""))
    return e, r


rows = []
e, r = base("FDD-001")
r.update(claim_id="FDD-001-c1", supersedes="FDD-001", grade="D", depends_on="FADE-204-06-c1;FADE-213-12-c2",
         capture_id=r["capture_id"] or "C-a37dbb70b661feff",
         derivation=r["derivation"].replace("FADE-204-06)", "FADE-204-06-c1)"),
         notes=("Lane FADEDEFAULT, D-RS-FADE-07i item 3 (Fable FB-FD-07): depends_on names the in-force FADE-204-06-c1 in place of the "
                "superseded FADE-204-06; grade C -> D, consistent with the grade cap D on svc.scanner_q1.repair_down (D-RS-FADE-07d: "
                "a registered judgement). Value, unit, quote and capture unchanged; no value change. Supersedes FDD-001. " + e["notes"]))
rows.append(r)
e, r = base("FADE-212-42-c1")
r.update(claim_id="FADE-212-42-c2", supersedes="FADE-212-42-c1", capture_id="C-9b2afbb464e7a2ab",
         notes=("Lane FADEDEFAULT, D-RS-FADE-07i item 5 (07h addendum; verifier via the lead, verifypass's draft "
                "claims_ver_capref.csv): capture-ref supersession. -c1 fails the verifier only on its capture sha; this row points at "
                "C-9b2afbb464e7a2ab, another capture of the same URL (payload sha256 c0d1b1af4a39d0e415399b8451dc8589bc1ce835c959dce8451c940257d2d824, "
                "the sha -c1 records), which holds the quote verbatim (checked by this lane on the payload). Quote, value, grade, labels "
                "and verification status unchanged; no value change. Supersedes FADE-212-42-c1. " + e["notes"]))
rows.append(r)
# D-RS-FADE-SW-01 item 0 (merge into restructure/fadeswitch): these four rows were ingested on integration by lane GRADEOF
# (D-RS-GRD-02a, research/GRADEOF/claims_grd02_a/_b/_c.csv, the same rows field for field); evidence ids are unique, so this
# file no longer holds them (every row of a research claims file is stored verbatim, tests/test_evidence.py).
INGESTED_BY_GRADEOF = {"FADE-213-12-c2", "FDD-001", "FADE-204-06-c1", "FDD-001-c1"}
rows = [r for r in rows if r["claim_id"] not in INGESTED_BY_GRADEOF]
with open(ROOT / "research/FADEDEFAULT/claims_fadedefault_e.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, COLS)
    w.writeheader()
    w.writerows(rows)
print(len(rows), "rows")
