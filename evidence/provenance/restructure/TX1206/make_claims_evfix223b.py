"""D-RS-TX-05 A.5 (Fable FB-EV-01): the four tx1206 rows of D-RS-TX-05 A.1-4 copied verifier_notes from their predecessors, so a
stale speaker clause survived in an exported column. Each is superseded once more, text only: the speaker clause of
verifier_notes restated as in the row's notes. Same claim fields otherwise (read from the superseded row's legacy_fields).
Writes claims_tx1206_evfix223b.csv. Run: python evidence/provenance/restructure/TX1206/make_claims_evfix223b.py
"""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parents[2] / "tables" / "evidence.csv"
COLS = ["claim_id", "quantity", "item", "value", "low", "high", "unit", "uncertainty_type", "as_of", "source_title", "url", "date",
        "page_or_figure", "quote", "quote_en", "source_type", "provenance", "grade", "derivation", "depends_on", "verifier_status",
        "verifier_notes", "supersedes", "notes"]
# old id -> (new id, the stale speaker clause of verifier_notes, its restatement)
EDITS = {
    "TX-SCA-03-n1": ("TX-SCA-03-n2",
                     "Speaker: Chris McGuire (CFR), attributed from context: the answer directly follows the chair's question "
                     "addressed to him by name (00:37:27); not matched to video.",
                     "Speaker: Chris McGuire (CFR), on the public record of the hearing: his answer directly follows the chair's "
                     "question addressed to him by name (00:37:27); normal public attribution (main's ruling, note 223)."),
    "TX-MK-03-a3": ("TX-MK-03-a4",
                    "Speaker: the presiding officer, attributed from context (named Chairman Brian Mast in the transcript manifest, "
                    "not in this segment); main decides whether the attribution stands.",
                    "Speaker: Chairman Brian Mast, presiding: the chair's motion on the public record of the markup (named in the "
                    "transcript manifest; the segment says 'the chair'; the presiding minute is not matched to video); normal public "
                    "attribution (main's ruling, note 223)."),
    "TX-NT-01-n1": ("TX-NT-01-n2",
                    "Speaker: one of the two hosts (Austin Lyons or Vik Sekar), unconfirmed: the speaker quotes the other host's "
                    "take; two voices, not matched to names.",
                    "Speaker: not attributed: a host of the podcast relaying the other host's earlier take; the transcript names "
                    "neither voice."),
    "TX-SCA-04-n1": ("TX-SCA-04-n2",
                     "Speaker: witness, unconfirmed: the question at 01:23:39 names no one (the chair's previous question, 01:21:45, "
                     "was to McGuire, which suggests him); the hearing page confirms the three witnesses (Ball, McGuire, Wolf), not "
                     "who spoke at this minute; no video match.",
                     "Speaker unconfirmed: the question at 01:23:39 names no one; the hearing page lists the witnesses, not who "
                     "spoke at this minute; no video match; no attribution is made or suggested."),
}
STALE = ("attributed from context", "main decides whether", "Austin Lyons or Vik Sekar", "witness, unconfirmed", "suggests him")


def main() -> None:
    csv.field_size_limit(10 ** 9)
    rows = {r["evidence_id"]: json.loads(r["legacy_fields"]) for r in csv.DictReader(EVIDENCE.open()) if r["evidence_id"] in EDITS}
    out = []
    for old, (new, a, b) in EDITS.items():
        r = {k: rows[old].get(k, "") for k in COLS}
        assert r["verifier_notes"].count(a) == 1, old
        r["verifier_notes"] = r["verifier_notes"].replace(a, b)
        r["claim_id"], r["supersedes"] = new, old
        r["notes"] = ("D-RS-TX-05 A.5 (Fable FB-EV-01): verifier_notes' speaker clause restated as in the notes; text only "
                      "(same quote, locator, grade, source, audio check). " + r["notes"])
        assert not any(s in json.dumps(r) for s in STALE), (new, [s for s in STALE if s in json.dumps(r)])
        out.append(r)
    with (HERE / "claims_tx1206_evfix223b.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, COLS)
        w.writeheader()
        w.writerows(out)
    print([r["claim_id"] for r in out])


if __name__ == "__main__":
    main()
