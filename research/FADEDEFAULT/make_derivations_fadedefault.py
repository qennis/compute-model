"""Lane FADEDEFAULT (D-RS-FADE-07c items 2-3): svc.scanner_q1.repair_down's derivation (a) lists FDD-001, its conversion step in the
parameter's dimension (share of scanner hours), first (the D-RS-PX1-08 pattern; tests/test_units.py), and (b) cites FADE-213-12-c2,
the in-force row of the 48 h leg (Lamghari-Idrissi 2020 regraded vendor / C; the census rule). Formula and values unchanged; the
grade follows the weakest input, now C. D-RS-FADE-07d: grade cap D, FADE-204-06-c1. D-RS-FADE-07i: FDD-001-c1 and FADE-212-42-c2 cited.
Run from the repository root."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "evidence" / "tables" / "derivations.csv"
rows = list(csv.DictReader(open(P, newline="", encoding="utf-8")))
cols = list(rows[0].keys())
(r,) = [x for x in rows if x["param_id"] == "svc.scanner_q1.repair_down"]
if "D-RS-FADE-07c" not in r["reason"]:
    assert r["evidence_ids"] == "FADE-204-06;FADE-213-12-c1;FADE-213-24-c1;FADE-209-01", r["evidence_ids"]
    a = json.loads(r["args"])
    assert a["inputs"]["em"] == ["FADE-213-12-c1", 48] and (a["value_low"], a["value_central"], a["value_high"]) == ("0", "0.018", "0.1")
    a["inputs"]["em"] = ["FADE-213-12-c2", 48]
    r["args"] = json.dumps(a, ensure_ascii=False)
    r["evidence_ids"] = "FDD-001;FADE-204-06;FADE-213-12-c2;FADE-213-24-c1;FADE-209-01"
    old = r["reason"]
    r["reason"] = (old.split(" [was:")[0]
                   .replace("x em = 48 h, the emergency-shipment mean (FADE-213-12-c1, B)",
                            "x em = 48 h, the emergency-shipment mean (FADE-213-12-c2, C: Lamghari-Idrissi 2020, vendor)")
                   .replace("Grade: the weakest input, B.", "Grade: the weakest input, C (the 48 h leg).")
                   + " [lane FADEDEFAULT, D-RS-FADE-07c] Units: the central's conversion step (failures a tool-year x hours per failure "
                     "/ 8,760 = a share of scanner hours) is recorded as FDD-001 (share, listed first). The 48 h leg cites FADE-213-12-c2 "
                     "(vendor / C, one source key lamghari-idrissi-2020), superseding -c1 (B, independent): a regrade, not a move; "
                     "values unchanged. [was: em on FADE-213-12-c1 (B), grade B; " + old.split(" [was:", 1)[1].lstrip()
                   if " [was:" in old else "")
    assert "FADE-213-12-c2, C" in r["reason"] and "weakest input, C" in r["reason"], r["reason"]
# D-RS-FADE-07d item 5 (note 228 section 3): the central is a registered judgement, grade D (a grade cap; no value move); the rate
# leg cites FADE-204-06-c1 (Timmermans: a judgement input, not a basis; PROXY ONLY for NXT)
if "D-RS-FADE-07d" not in r["reason"]:
    a = json.loads(r["args"])
    assert a["inputs"]["d"] == ["FADE-204-06", 113]
    a["inputs"]["d"] = ["FADE-204-06-c1", 113]
    a["grade_cap"] = {"grade": "D", "reason": (
        "D-RS-FADE-07d item 5 (note 228 section 3): a registered judgement. The rate leg (365 / 113 a tool-year) is Timmermans' AT/XT "
        "figure, PROXY ONLY for NXT and context only (FADE-204-06-c1); the 48 h leg is the serviced emergency-shipment time (C, "
        "vendor) standing in for the unserviced extra wait. No value move.")}
    r["args"] = json.dumps(a, ensure_ascii=False)
    r["evidence_ids"] = r["evidence_ids"].replace("FADE-204-06;", "FADE-204-06-c1;")
    r["reason"] = (r["reason"].replace("d = 113 days between random failures (FADE-204-06, A; 365/113 = 3.2 a year)",
                                       "d = 113 days between random failures (FADE-204-06-c1, A, PROXY ONLY for NXT: a judgement input; "
                                       "365/113 = 3.2 a year)")
                   .replace("Grade: the weakest input, C (the 48 h leg).", "Grade: D, a registered judgement (grade cap, D-RS-FADE-07d).")
                   + " [lane FADEDEFAULT, D-RS-FADE-07d] The central is a registered judgement, grade D (note 228 section 3): the rate "
                     "leg rests on Timmermans (PROXY ONLY, context only), not on Fearing (07c item 2's wording, corrected: Fearing "
                     "FADE-209-01 bounds the high); the 48 h leg is the serviced emergency time standing in for the unserviced extra. "
                     "The high 0.10 checked against Lamghari's no-emergency case (QS-PAP2-008 / -009: availability gap 0.058 / 0.017 / "
                     "0.016 at budgets 0.5B / 1B / 1.5B; QS-PAP2-011's 2,390-2,935 h is the maximum single repair, a tail, not a share "
                     "of hours): inside 0.10, no widening. Values unchanged.")
    assert "FADE-204-06-c1, A, PROXY ONLY" in r["reason"] and "Grade: D" in r["reason"], r["reason"]
# D-RS-FADE-07i items 3 and 5: cite the superseding rows FDD-001-c1 (depends_on the in-force FADE-204-06-c1, grade D) and
# FADE-212-42-c2 (capture-ref row on C-9b2afbb464e7a2ab); no value change
if "D-RS-FADE-07i" not in r["reason"]:
    assert r["evidence_ids"].startswith("FDD-001;"), r["evidence_ids"]
    r["evidence_ids"] = r["evidence_ids"].replace("FDD-001;", "FDD-001-c1;", 1)
    r["reason"] += (" [lane FADEDEFAULT, D-RS-FADE-07i] The conversion step cites FDD-001-c1 (depends_on the in-force FADE-204-06-c1; "
                    "grade D, as the cap), superseding FDD-001. Values unchanged.")
for h in [x for x in rows if "FADE-212-42-c1" in x["evidence_ids"].split(";")]:
    if "D-RS-FADE-07i" not in h["reason"]:
        h["evidence_ids"] = ";".join("FADE-212-42-c2" if e == "FADE-212-42-c1" else e for e in h["evidence_ids"].split(";"))
        h["reason"] += (" [lane FADEDEFAULT, D-RS-FADE-07i] Cites FADE-212-42-c2, the capture-ref row superseding -c1 (capture "
                        "C-9b2afbb464e7a2ab, same URL, quote verbatim). Values unchanged.")
with open(P, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=cols, quoting=csv.QUOTE_ALL, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
print(r["evidence_ids"]); print(r["reason"])
