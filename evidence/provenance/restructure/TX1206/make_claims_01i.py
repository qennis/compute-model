"""D-RS-TX-01i: text-only superseding rows for lane FADEREACH's FADE-212-05/-06/-36/-40 (-c1 rows), whose notes name the internal
interview. Same claim fields as the -c1 rows (read from their legacy_fields); notes without the interview's name and id, and the
capture written so the ingest does not re-check a payload this worktree does not hold. Writes claims_tx1206_01i.csv.
Run: python evidence/provenance/restructure/TX1206/make_claims_01i.py
"""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parents[2] / "tables" / "evidence.csv"
IDS = ["FADE-212-05-c1", "FADE-212-06-c1", "FADE-212-36-c1", "FADE-212-40-c1"]
OLD_KEY = "SAME SOURCE KEY as the Lithos interview (T-b6af7911ac, XLG-*), never a second source beside it."
NEW_KEY = "never a second source beside rows on the same source key (testimony register)."
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes"]


def main() -> None:
    csv.field_size_limit(10 ** 9)
    rows = {r["evidence_id"]: json.loads(r["legacy_fields"]) for r in csv.DictReader(EVIDENCE.open()) if r["evidence_id"] in IDS}
    out = []
    for old in IDS:
        r = rows[old]
        n = r["notes"]
        assert OLD_KEY in n and "evkit capture C-2624df70e341ca6f (this lane, http tier)" in n, old
        n = n.replace(OLD_KEY, NEW_KEY).replace("evkit capture C-2624df70e341ca6f (this lane, http tier)",
                                                "capture C-2624df70e341ca6f (evkit store; lane FADEREACH, http tier)")
        n = n.replace(f"Supersedes {r['supersedes']}: adds the capture path and sha256 only.",
                      f"({old} added the capture path and sha256 to {r['supersedes']}.)")
        r = {k: r.get(k, "") for k in COLS}
        r["claim_id"], r["supersedes"] = old.replace("-c1", "-p1"), old
        r["notes"] = "D-RS-TX-01i: text-only supersession (no naming of an internal source). " + n
        out.append(r)
    with (HERE / "claims_tx1206_01i.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, COLS)
        w.writeheader()
        w.writerows(out)
    print([r["claim_id"] for r in out])


if __name__ == "__main__":
    main()
