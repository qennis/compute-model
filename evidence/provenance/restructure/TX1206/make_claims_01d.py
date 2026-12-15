"""D-RS-TX-01d: superseding rows after Fable's re-check (TX-R2-*).

Writes claims_tx1206_01d.csv:
- TX-MK-01-a2 / TX-MK-03-a2 (supersede the -a1 rows): the transcribed re-check window from the fixed align_windows.py; -a2 of MK-01
  cites Q5-R2-029 beside TEXT_DIFF-003.1-q1 (item 6); MK-03's verifier_notes say the roll-call request is not in the re-check;
- TX-LP-02-p2 (supersedes TX-LP-02-p1): item reworded, so it shares no 5-word run with the internal interview (the quote is the
  podcast's own words and stays, allowlisted);
- E1-BIS-001-t1 / E1-BIS-002-t1 (supersede lane E1's rows): same claim, quote and capture; notes cite XLG ids only (item 2).
Run: python evidence/provenance/restructure/TX1206/make_claims_01d.py
"""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
E1 = HERE.parent / "E1" / "claims_bis.csv"
WIN = {"TX-MK-01-a1": ("04:23:28-04:24:24", "04:23:37-04:24:21"), "TX-MK-03-a1": ("04:38:16-04:38:55", "04:38:16-04:38:50")}
FIX = ("transcribed window corrected by the fixed alignment (the cue holding the first / last re-transcribed word; D-RS-TX-01d item 5)")


def main() -> None:
    out = []
    for r in csv.DictReader((HERE / "claims_tx1206_01b.csv").open()):
        old = r["claim_id"]
        if old in WIN:
            r["claim_id"], r["supersedes"] = old[:-1] + "2", old
            a, b = WIN[old]
            assert f"over {a} (" in r["verifier_notes"], old
            r["verifier_notes"] = r["verifier_notes"].replace(f"over {a} (", f"over {b} ({FIX}; ")
            if old == "TX-MK-01-a1":
                r["depends_on"] = "TEXT_DIFF-003.1-q1;Q5-R2-029;Q5-R2-042"
                r["notes"] = ("D-RS-TX-01d items 5 and 6: window corrected; Q5-R2-029 (the ANS clause unelided, same source and clause as "
                              "TEXT_DIFF-003.1-q1, as D-RS-TX-01b registered) added to depends_on. " + r["notes"])
            else:
                r["verifier_notes"] = r["verifier_notes"].replace(
                    "Differences are recognition", "The quote's words lie in 04:38:33-04:38:46, inside the window; the roll-call request "
                    "the notes cite (04:38:51-04:38:55) is after it, so it is read from the committed transcript only. Differences are recognition")
                r["notes"] = "D-RS-TX-01d item 5: window corrected. " + r["notes"]
            out.append(r)
        elif old == "TX-LP-02-p1":
            r["claim_id"], r["supersedes"] = "TX-LP-02-p2", old
            r["item"] = "nothing stops at the cut; Chinese fabs hold spare-parts stock of their own, built up (he believes) since April 2026"
            r["notes"] = "D-RS-TX-01d item 4: item reworded (no wording shared with internal rows beyond the podcast quote). " + r["notes"]
            out.append(r)
    for r in csv.DictReader(E1.open()):
        old = r["claim_id"]
        r["claim_id"], r["supersedes"] = old + "-t1", old
        if old == "E1-BIS-001":
            r["notes"] = ("D-RS-TX-01d item 2: supersedes E1-BIS-001 with notes that cite XLG ids only. Settles XLG-020: the US rule's "
                          "line is 2.40 nm (3B993.f.1.b.2, above 1.50 nm and up to 2.40 nm). Read from capture C-9f4cba7ee5a257c2 (evkit "
                          "store), as E1-BIS-001.")
        else:
            r["notes"] = ("D-RS-TX-01d item 2: supersedes E1-BIS-002 with notes that cite XLG ids only. The 1.50 nm line is the 3B001 "
                          "(multilateral) threshold; the Dutch national list (W2-138, 3B801.f.6) also covers the 1.50 to 2.40 nm band; see "
                          "XLG-019. Read from capture C-9f4cba7ee5a257c2 (evkit store), as E1-BIS-002.")
        out.append(r)
    cols = [c for c in out[0] if c != "capture_id"]
    with (HERE / "claims_tx1206_01d.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(out)
    print([r["claim_id"] for r in out])


if __name__ == "__main__":
    main()
