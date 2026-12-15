"""Lane FADEDEFAULT, D-RS-FADE-07c items 2-3 (main's note 223 sections 1.1, 1.2). Writes research/FADEDEFAULT/claims_fadedefault.csv:
(a) FADE-213-12-c2, -13-c2, -14-c2 supersede -c1: Lamghari-Idrissi 2020 is vendor (first author also at ASML) and grade C (model
inputs 'inspired by the practice of ASML', not measured means; note 221 section 1), one source key lamghari-idrissi-2020 with
Quinn's IEEE copy (QS-PAP2-001..014, S-61a12dbbd0); quote, value and capture unchanged. (b) FDD-001: svc.scanner_q1.repair_down's
conversion step in the parameter's dimension (share of scanner hours; the D-RS-PX1-08 pattern for test_units): failures a tool-year
(365 / 113 days, Timmermans, FADE-204-06) x 48 h the emergency-shipment mean (FADE-213-12-c2) / 8,760 h = 0.018, citing the source it
converts (Timmermans' thesis, capture C-a37dbb70b661feff). Run from the repository root."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COLS = None
rows = []
src = {r["claim_id"]: r for f in ("c1", "c1b") for r in csv.DictReader(open(ROOT / f"research/FADEEV2/claims_fadeev2_{f}.csv", encoding="utf-8"))}
KEY = ("One source key lamghari-idrissi-2020 (evidence/tables/testimony_sources.csv: S-b0784fd419, this TU/e open copy, and "
       "S-61a12dbbd0, Quinn's IEEE accepted-manuscript copy behind QS-PAP2-001..014; QS-FR-016-l2 / 017-l1 / 018-l1 are this paper's "
       "staged rows, already vendor / C): never an independent second source.")
for n, role in (("12", "the 48 h leg of svc.scanner_q1.repair_down's central (now C; the 3.2 failures a year rest on Timmermans, "
                       "FADE-204-06, A; Fearing FADE-209-01, B, bounds the high)"),
                ("13", "context for repair_down (engineering time per down)"),
                ("14", "context for repair_down and the parts-supply states (spare parts are the key source of variation)")):
    r = dict(src[f"FADE-213-{n}-c1"])
    COLS = COLS or list(r)
    old = f"FADE-213-{n}-c1"
    # -14-c1 carries no evkit capture id (its quote was found by pymupdf in the manifest capture, not by evkit's reader): kept so
    cap = "evkit capture C-123222a2c9a93e3a; " if r["capture_id"] else "the manifest capture only, as -c1: "
    r.update(claim_id=f"FADE-213-{n}-c2", supersedes=old, provenance="vendor", grade="C",
             notes=(f"Lane FADEDEFAULT, D-RS-FADE-07c item 2 (main's note 223 section 1.1; note 221 section 1). Provenance independent "
                    f"-> vendor and grade B -> C: Lamghari-Idrissi 2020, first author also at ASML; model inputs 'inspired by the "
                    f"practice of ASML', not measured field data. {KEY} Role: {role}. A regrade, not a move: no value moves. Quote, "
                    f"value and capture as {old} ({cap}sourcing/captures_2026-12-06/a49ed6aa3db732ec.pdf, "
                    f"private, sha256 a49ed6aa3db732ec9371436269ce56795dc9a92daaa00ad36824d336a3083a96). Supersedes {old}."))
    rows.append(r)
rd = round(365 / 113 * 48 / 8760, 3)
assert rd == 0.018
rows.append({k: "" for k in COLS} | dict(
    claim_id="FDD-001", quantity="svc.scanner_q1.repair_down central: extra share of scanner hours lost to slower repair",
    item="extra share of scanner hours lost a tool-year without ASML repair logistics (conversion step)", value=str(rd),
    unit="share", uncertainty_type="point", as_of="2012",     # a share of scanner hours (params unit "share of scanner hours")
    source_title=("B.L.R. Timmermans, Development and application of a decision model for synchronizing condition-based maintenance "
                  "at ASML (TU Eindhoven MSc thesis with ASML Customer Support, Nov 2012)"),
    url="https://pure.tue.nl/ws/files/46920607/750547-1.pdf", date="2012-11", page_or_figure="section 4.1, p. 39",
    quote="one random failure every 113 days", source_type="MSc thesis (with ASML Customer Support), converted by the lane",
    provenance="vendor", grade="C",
    derivation=("failures a tool-year (365 / d, d = 113 days between random failures, FADE-204-06) x em (48 h, the mean emergency-"
                "shipment time, FADE-213-12-c2) / 8,760 h a year; formula: round(365 / 113 * 48 / 8760, 3) = 0.018"),
    depends_on="FADE-204-06;FADE-213-12-c2", verifier_status="unverified",
    notes=("Lane FADEDEFAULT, D-RS-FADE-07c item 3 (main's note 223 section 1.2; the D-RS-PX1-08 pattern): the conversion step of "
           "svc.scanner_q1.repair_down's central, recorded in the parameter's dimension (share of scanner hours, a share) so the "
           "derivation's first evidence row carries its unit (tests/test_units.py). Cites the source whose count it converts "
           "(Timmermans, evkit capture C-a37dbb70b661feff). Grade: the weakest of what it rests on (the 48 h leg, C). Provenance: "
           "vendor (both inputs ASML-practice). It moves no value: the parameter's range 0 | 0.018 | 0.1 is unchanged."),
    capture_id="C-a37dbb70b661feff"))
# D-RS-FADE-SW-01 item 0 (merge into restructure/fadeswitch): these four rows were ingested on integration by lane GRADEOF
# (D-RS-GRD-02a, research/GRADEOF/claims_grd02_a/_b/_c.csv, the same rows field for field); evidence ids are unique, so this
# file no longer holds them (every row of a research claims file is stored verbatim, tests/test_evidence.py).
INGESTED_BY_GRADEOF = {"FADE-213-12-c2", "FDD-001", "FADE-204-06-c1", "FDD-001-c1"}
rows = [r for r in rows if r["claim_id"] not in INGESTED_BY_GRADEOF]
with open(ROOT / "research/FADEDEFAULT/claims_fadedefault.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, COLS)
    w.writeheader()
    w.writerows(rows)
print(len(rows), "rows")
