"""Writes research/PX1/regrade_claims_px1.csv (lane PX1, D-RS-PX1-07; the second-model re-check 18525dd7): QAG rows `<id>-g1`
superseding PX1-P-201..-203 (A -> B: the GTC Washington keynote is read through Investing.com's machine transcript, a relay; NVIDIA
publishes no transcript or slide text of that keynote that could be captured) and PX1-P-224 (B -> C: HSBC's 78% is an analyst estimate
relayed by Epoch). Values and quotes unchanged; the derivations are repointed to the -g1 rows (research/PX1/make_derivations_px1_e.py).
Run from the repository root: python research/PX1/make_regrade_px1.py
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes", "capture_id"]
WHY = {"PX1-P-201": ("B", "the keynote is read through Investing.com's machine transcript (a relay); NVIDIA's own transcript or slide of "
                          "the GTC Washington keynote was not found (nvidia.com/gtc/dc/keynote/transcript.md: 404)"),
       "PX1-P-224": ("C", "HSBC's 78% is an analyst estimate relayed by Epoch")}
WHY["PX1-P-202"] = WHY["PX1-P-203"] = WHY["PX1-P-201"]
cap = {r["claim_id"]: r["capture_id"] for r in csv.DictReader(open(ROOT / "research/PX1/claims_px1_c.csv", encoding="utf-8"))}
ev = {r["evidence_id"]: r for r in csv.DictReader(open(ROOT / "evidence/tables/evidence.csv", newline="", encoding="utf-8"))}
rows = []
for i, (g, why) in WHY.items():
    e = ev[i]
    rows.append({"claim_id": i + "-g1", "quantity": e["quantity"], "item": e["item"], "value": e["value"], "low": e["low"], "high": e["high"],
                 "unit": e["unit_text"], "uncertainty_type": e["uncertainty_type"], "as_of": e["as_of"], "source_title": e["source_title"],
                 "url": e["url"], "date": "", "page_or_figure": e["locator"], "quote": e["quote"], "quote_en": e["quote_en"],
                 "source_type": e["source_type"], "provenance": e["provenance"], "grade": g, "derivation": "", "depends_on": "",
                 "verifier_status": "", "verifier_notes": "", "supersedes": i, "capture_id": cap[i],
                 "notes": f"Corrects {i}: grade {e['grade']} -> {g} (lane PX1, D-RS-PX1-07: {why}); values unchanged. Notes of {i}, "
                          f"as written: {e['notes']}"})
out = ROOT / "research/PX1/regrade_claims_px1.csv"
with out.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=COLS, quoting=csv.QUOTE_ALL)
    w.writeheader()
    w.writerows(rows)
print(len(rows), "rows ->", out)
