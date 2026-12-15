"""D-RS-TX-03 (note 223 section 4) and D-RS-TX-04a (f) (note 229): text / attribution-only superseding rows for the tx1206 rows.
Same claim fields as the superseded rows (read from their legacy_fields); only item / notes change. Writes
claims_tx1206_evfix223.csv. Run: python evidence/provenance/restructure/TX1206/make_claims_evfix223.py
"""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parents[2] / "tables" / "evidence.csv"
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes"]
# old id -> (new id, entry, [(field, old text, new text)])
EDITS = {
    "TX-SCA-03": ("TX-SCA-03-n1", "D-RS-TX-03 item 1", [
        ("notes", "Speaker: Chris McGuire (CFR), attributed from context: the answer directly follows the chair's question addressed "
                  "to him by name (00:37:27); not matched to video.",
         "Speaker: Chris McGuire (CFR), on the public record of the hearing: his answer directly follows the chair's question "
         "addressed to him by name (00:37:27); normal public attribution under main's ruling (note 223)."),
    ]),
    "TX-MK-03-a2": ("TX-MK-03-a3", "D-RS-TX-03 item 2", [
        ("notes", "Speaker: the presiding officer, attributed from context (named Chairman Brian Mast in the transcript manifest, not "
                  "in this segment); main decides whether the attribution stands.",
         "Speaker: Chairman Brian Mast, presiding: the chair's motion on the public record of the markup (named in the transcript "
         "manifest; the segment says 'the chair'); normal public attribution under main's ruling (note 223)."),
    ]),
    "TX-NT-01": ("TX-NT-01-n1", "D-RS-TX-03 item 3", [
        ("notes", "Speaker: one of the two hosts (Austin Lyons or Vik Sekar), unconfirmed: the speaker quotes the other host's take; "
                  "two voices, not matched to names.",
         "Speaker: not attributed: a host of the podcast relaying the other host's earlier take; the transcript names neither "
         "voice (a paraphrase of another's words is attributed as the transcript shows, or not at all: note 223)."),
    ]),
    "TX-SCA-04": ("TX-SCA-04-n1", "D-RS-TX-04a (f)", [
        ("item", "witness's claim: only ASML can service;", "claim (speaker unconfirmed): only ASML can service;"),
        ("notes", "The practitioner evidence disagrees on the first step", "The public podcast rows disagree on the first step"),
        ("notes", "Speaker: witness, unconfirmed: the question at 01:23:39 names no one (the chair's previous question, 01:21:45, "
                  "was to McGuire, which suggests him); the hearing page confirms the three witnesses (Ball, McGuire, Wolf), not who "
                  "spoke at this minute; no video match.",
         "Speaker unconfirmed: the question at 01:23:39 names no one; the hearing page lists the witnesses, not who spoke at this "
         "minute; no video match; no attribution is made or suggested."),
    ]),
}


def main() -> None:
    csv.field_size_limit(10 ** 9)
    rows = {r["evidence_id"]: json.loads(r["legacy_fields"]) for r in csv.DictReader(EVIDENCE.open()) if r["evidence_id"] in EDITS}
    out = []
    for old, (new, entry, edits) in EDITS.items():
        r = {k: rows[old].get(k, "") for k in COLS}
        for f, a, b in edits:
            assert r[f].count(a) == 1, (old, f, a)
            r[f] = r[f].replace(a, b)
        r["claim_id"], r["supersedes"] = new, old
        r["notes"] = f"{entry}: text / attribution only (same quote, locator, grade, source, audio check). " + r["notes"]
        out.append(r)
    with (HERE / "claims_tx1206_evfix223.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, COLS)
        w.writeheader()
        w.writerows(out)
    print([r["claim_id"] for r in out])


if __name__ == "__main__":
    main()
