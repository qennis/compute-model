"""D-RS-TX-01g: E1-BIS-001-t2 supersedes E1-BIS-001-t1 (its notes put the rule's figure right after an XLG id, which the widened
detector reads as an XLG id followed by a figure). Same claim, quote and capture. Writes claims_tx1206_01g.csv.
Run: python evidence/provenance/restructure/TX1206/make_claims_01g.py
"""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> None:
    r = next(x for x in csv.DictReader((HERE / "claims_tx1206_01d.csv").open()) if x["claim_id"] == "E1-BIS-001-t1")
    r["claim_id"], r["supersedes"] = "E1-BIS-001-t2", "E1-BIS-001-t1"
    r["notes"] = ("D-RS-TX-01g: E1-BIS-001-t1's notes reordered (no figure right after an XLG id). The US rule's line is 2.40 nm "
                  "(3B993.f.1.b.2, above 1.50 nm and up to 2.40 nm); this settles XLG-020. Read from capture C-9f4cba7ee5a257c2 "
                  "(evkit store), as E1-BIS-001.")
    with (HERE / "claims_tx1206_01g.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, list(r))
        w.writeheader()
        w.writerow(r)
    print(r["claim_id"])


if __name__ == "__main__":
    main()
