"""Lane PT, D-RS-PT-05 item 3: the QAG regrade rows (<id>-g1, research/PT/regrade_claims.csv, D-RS-PT-04) carry every field of the row
they supersede except their own id, collection, grade (C), provenance of the correction (depends_on, notes, extractor) and ingest
record (legacy_file / legacy_row / legacy_id / legacy_fields). Ingest re-derived some fields from the claims template (the verification
status and the verifier's notes, the range text in value_text, the source id by title, source_ids_extra); the quote, value and url are
identical, so the superseded row's verification still holds. Rewrites evidence/tables/evidence.csv in place for those rows only and
drops the source rows that ingest created for them and nothing else cites. Run from the repository root."""
import csv
import io
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EV, SRC = ROOT / "evidence/tables/evidence.csv", ROOT / "evidence/tables/sources.csv"
OWN = {"evidence_id", "collection", "grade", "grade_text", "depends_on", "notes", "extractor", "legacy_file", "legacy_row", "legacy_id",
       "legacy_fields"}


def line(row: dict, cols: list[str]) -> str:
    """One evidence line as pipeline.evidence.ingest writes it (QUOTE_NONNUMERIC, legacy_row an integer)."""
    buf = io.StringIO()
    csv.DictWriter(buf, fieldnames=cols, quoting=csv.QUOTE_NONNUMERIC, lineterminator="\n").writerow(
        {**row, "legacy_row": int(row["legacy_row"])})
    return buf.getvalue()


def main() -> None:
    ids = {r["claim_id"] for r in csv.DictReader(open(ROOT / "research/PT/regrade_claims.csv"))}
    text = EV.read_text(encoding="utf-8")
    rows = list(csv.DictReader(io.StringIO(text, newline="")))
    cols = list(rows[0])
    by = {r["evidence_id"]: r for r in rows}
    changed, dropped_src, out = 0, set(), {}
    nxt = {r["evidence_id"]: (rows[i + 1]["evidence_id"] if i + 1 < len(rows) else None) for i, r in enumerate(rows)}
    for r in rows:
        if r["evidence_id"] in ids and r["collection"] == "QAG":
            start = text.index(f'\n"{r["evidence_id"]}",') + 1          # the record as written (fields may hold newlines)
            end = text.index(f'\n"{nxt[r["evidence_id"]]}",', start) + 1 if nxt[r["evidence_id"]] else len(text)
            o, before = by[r["depends_on"]], text[start:end]
            for c in cols:
                if c not in OWN and r[c] != o[c]:
                    if c == "source_id":
                        dropped_src.add(r[c])
                    r[c] = o[c]
                    changed += 1
            out[before] = line(r, cols)
    for before, after in out.items():          # only these rows' lines change; every other byte stays
        assert text.count(before) == 1, before[:60]
        text = text.replace(before, after)
    EV.write_text(text, encoding="utf-8")
    cited = {x for r in rows for x in (r["source_id"] + ";" + r["source_ids_extra"]).split(";") if x}
    dropped_src -= cited
    lines = SRC.read_text(encoding="utf-8").splitlines(keepends=True)
    SRC.write_text("".join(x for x in lines if not any(x.startswith(f'"{s}",') for s in dropped_src)), encoding="utf-8")
    print(f"{changed} fields carried over in {len(out)} rows; sources dropped: {sorted(dropped_src)}")


if __name__ == "__main__":
    main()
