"""Lane FADEDEFAULT, D-RS-FADE-07d items 1 and 5, 07e item 4. Writes two claims files (run from the repository root):
- research/FADEDEFAULT/claims_fadedefault_b.csv (ingested with --keep-superseded-labels): FADE-204-06-c1 (Timmermans: a judgement
  input to svc.scanner_q1.repair_down's rate, not a basis; 07d item 5) and FADE-212-25-c3 (GalaxyCore ad at C, the bebee aggregator
  copy as QS-CAL-021; matching / matching_up in tier O, 07d item 1). Quotes, values and captures unchanged.
- research/FADEDEFAULT/claims_fadedefault_c.csv (ingested with the verifier named, status accepted -> verified): the F-basis rows
  verified by the lead's independent quote-vs-capture review (227 lens 5, 6 Dec) and found verbatim by this lane (07e item 4):
  FADE-212-10-c3 (dose), FADE-212-45-c1 (handling), QS-RW-010-v1, QS-RW-016-v1, QS-RW-013-v1, FADE-216-R02-c1 (coupling).
Each row is the in-force row's own claim (its legacy_fields) with the changes stated in its notes."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
EV = {r["evidence_id"]: r for r in csv.DictReader(open(ROOT / "evidence/tables/evidence.csv", encoding="utf-8"))}


def claim(eid, new_id, **kw):
    e = EV[eid]
    c = json.loads(e["legacy_fields"])
    r = {k: str(c.get(k, "") or "") for k in COLS}
    # the in-force row's own fields where the claim dict is older (grade, provenance, quote as in force)
    r.update(grade=e["grade"], provenance=e["provenance"], quote=e["quote"], claim_id=new_id, supersedes=eid, verifier_status="",
             verifier_notes="", notes=e["notes"])
    r.update(kw)
    return r


REVIEW = "independent quote-vs-capture review (lead, 227 lens 5, 6 Dec)"
VERDICT = ("Verified (D-RS-FADE-07e item 4; main's 22:05 section 3): the lead's independent quote-vs-capture review (227 lens 5, "
           "6 Dec) found the capture's sha256 intact, the quote verbatim and the locator right; this lane found the quote verbatim in "
           "the evkit capture too (pipeline.evidence.ingest's capture check). ")
b = [
    claim("FADE-204-06", "FADE-204-06-c1", capture_id="C-a37dbb70b661feff",
          notes=("Lane FADEDEFAULT, D-RS-FADE-07d item 5 (main's note 228 section 3). Role: a JUDGEMENT INPUT to svc.scanner_q1."
                 "repair_down's central (the failure rate, 365 / 113 = 3.2 a tool-year, via FDD-001), not a basis: PROXY ONLY for NXT "
                 "(AT/XT, 2008-12), context only; the central is a registered judgement, grade D (the derivation's grade cap). Quote, "
                 "value, grade and capture unchanged. Supersedes FADE-204-06: its role stated. " + EV["FADE-204-06"]["notes"])),
    claim("FADE-212-25-c2", "FADE-212-25-c3", grade="C",
          notes=("Lane FADEDEFAULT, D-RS-FADE-07d item 1 (main's ruling via debate, 228 / 226). Grade A -> C: the capture is the bebee "
                 "aggregator's copy of the GalaxyCore ad, graded C as QS-CAL-021 grades the same ad (one grade for one source). Tier "
                 "role: context for rows matching, matching_up, now in tier O ('设备调试和matching' is commissioning, not recurring "
                 "fleet matching: research/FADEEV2/tier_map.csv); the basis of no tier-F row. No value effect. Supersedes "
                 "FADE-212-25-c2. " + EV["FADE-212-25-c2"]["notes"].replace("Tier role (D-RS-FADE-06l): the BASIS", "Was (D-RS-FADE-06l): the basis"))),
]
c = [
    claim("FADE-212-10-c2", "FADE-212-10-c3", verifier_status="accepted", verifier_notes=REVIEW, capture_id="C-25af365b0d8a60e8",
          notes=VERDICT + "Tier role unchanged (dose, tier F; D-RS-FADE-07e: RECURRING, weak). Supersedes FADE-212-10-c2. " + EV["FADE-212-10-c2"]["notes"]),
    claim("FADE-212-45", "FADE-212-45-c1", verifier_status="accepted", verifier_notes=REVIEW, capture_id="C-25af365b0d8a60e8",
          notes=VERDICT + "Tier role: the basis of handling (tier F; D-RS-FADE-07e: RECURRING, weak, '全模块日常点检'; FADE-212-46, reactive "
                          "repair, is context only). Supersedes FADE-212-45. " + EV["FADE-212-45"]["notes"]),
    claim("QS-RW-010", "QS-RW-010-v1", verifier_status="accepted", verifier_notes=REVIEW, capture_id="C-3f4f2bdb766d4437",
          notes=VERDICT + "Bears on the coupling loop term (tier F, D-RS-FADE-07e): a Chinese fab (Hua Hong Wuxi) running the stability "
                          "loop (BMMO monitoring). Supersedes QS-RW-010. " + EV["QS-RW-010"]["notes"]),
    claim("QS-RW-016", "QS-RW-016-v1", verifier_status="accepted", verifier_notes=REVIEW, capture_id="C-91a189449276bc04",
          notes=VERDICT + "Bears on the coupling loop term (tier F, D-RS-FADE-07e): monitor substrates worn out are scrapped and remade "
                          "(recurrence by design). Supersedes QS-RW-016. " + EV["QS-RW-016"]["notes"]),
    claim("QS-RW-013", "QS-RW-013-v1", verifier_status="accepted", verifier_notes=REVIEW, capture_id="C-4673dbd96c200470",
          notes=VERDICT + "Bears on the coupling loop term (tier F, D-RS-FADE-07e): re-use 10-20 times. Supersedes QS-RW-013. " + EV["QS-RW-013"]["notes"]),
    claim("FADE-216-R02", "FADE-216-R02-c1", verifier_status="accepted", verifier_notes=REVIEW, capture_id="C-4673dbd96c200470",
          notes=VERDICT + "evkit capture C-4673dbd96c200470 attached (the same patent page as QS-RW-013). Bears on the coupling loop "
                          "term (tier F, D-RS-FADE-07e). Supersedes FADE-216-R02. " + EV["FADE-216-R02"]["notes"]),
]
# D-RS-FADE-SW-01 item 0 (merge into restructure/fadeswitch): these four rows were ingested on integration by lane GRADEOF
# (D-RS-GRD-02a, research/GRADEOF/claims_grd02_a/_b/_c.csv, the same rows field for field); evidence ids are unique, so this
# file no longer holds them (every row of a research claims file is stored verbatim, tests/test_evidence.py).
INGESTED_BY_GRADEOF = {"FADE-213-12-c2", "FDD-001", "FADE-204-06-c1", "FDD-001-c1"}
for name, rows in (("b", b), ("c", c)):
    rows = [r for r in rows if r["claim_id"] not in INGESTED_BY_GRADEOF]
    with open(ROOT / f"research/FADEDEFAULT/claims_fadedefault_{name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS)
        w.writeheader()
        w.writerows(rows)
    print(name, len(rows), "rows")
