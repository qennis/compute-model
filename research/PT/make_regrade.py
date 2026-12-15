"""Writes research/PT/regrade_claims.csv (lane PT, D-RS-PT-04 item 7): one QAG row `<id>-g1` per CTS row in the lane's scope that was
graded A/B, lowering it to C with the same values (the ruling: CTS passages and CTS model outputs are grade C, D-RS-PT-01 3(ii)), so
that the census rule (pipeline.validation.census_rule apply) carries the regrade to every derivation that reads the row.
The scope is research/D1E/cts_inventory.csv's rows marked "open" (the lane's 102); the three comparison targets and D1e's split rows
are not touched. Run from the repository root: python research/PT/make_regrade.py
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes"]


def main() -> None:
    inv = [r for r in csv.DictReader(open(ROOT / "research/D1E/cts_inventory.csv")) if r["tracing"].startswith("open")]
    ev = {r["evidence_id"]: r for r in csv.DictReader(open(ROOT / "evidence/tables/evidence.csv", newline="", encoding="utf-8"))}
    rows = []
    for i in inv:
        e = ev[i["evidence_id"]]
        if e["grade"] not in ("A", "B"):
            continue
        why = ("a relay of the paywalled FT article (19 Dec 2025)" if e["evidence_id"] == "P2S-066-q1"
               else "a CTS passage or CTS model output")
        rows.append({"claim_id": e["evidence_id"] + "-g1", "quantity": e["quantity"], "item": e["item"], "value": e["value"], "low": e["low"],
                     "high": e["high"], "unit": e["unit_text"], "uncertainty_type": e["uncertainty_type"], "as_of": e["as_of"],
                     "source_title": e["source_title"], "url": e["url"], "date": "", "page_or_figure": e["locator"], "quote": e["quote"],
                     "quote_en": e["quote_en"], "source_type": e["source_type"], "provenance": e["provenance"], "grade": "C", "derivation": "",
                     "depends_on": "", "verifier_status": "", "verifier_notes": "", "supersedes": e["evidence_id"],
                     "notes": f"Corrects {e['evidence_id']}: grade {e['grade']} -> C (lane PT, D-RS-PT-04 item 7: {why} is graded C, "
                              f"D-RS-PT-01 3(ii)); values unchanged. Notes of {e['evidence_id']}, as written: {e['notes']}"})
    out = ROOT / "research/PT/regrade_claims.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS, quoting=csv.QUOTE_ALL)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} rows -> {out}")


if __name__ == "__main__":
    main()
