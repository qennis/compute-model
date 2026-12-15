"""Lane B3 (checker f6ab9ec, item 2): apply the money units registered for this lane (pipeline/evidence/units.py: EUR million,
JPY million, USD thousand, ...) to this lane's own rows (B3-L/E/J/W-*, ingested on restructure/b3 and not yet merged), exactly as
the ingest would have set them: unit and unit_valid from evidence_unit(unit_text). A text edit of those two fields in those rows
only (the ingest's own QUOTE_NONNUMERIC layout: "<unit_text>","<unit>",<True|False>); nothing else in the file changes.

Usage: python research/B3/apply_units.py
"""
from __future__ import annotations

import csv
import io
from pathlib import Path

from pipeline.evidence.units import evidence_unit

ROOT = Path(__file__).resolve().parents[2]
F = ROOT / "evidence" / "tables" / "evidence.csv"
PREFIXES = ("B3-L-", "B3-E-", "B3-J-", "B3-W-", "B3-D-")


def main() -> None:
    text = F.open(encoding="utf-8", newline="").read()
    start = min(i for i in (text.find(f'\n"{p}') for p in PREFIXES) if i >= 0) + 1
    head, tail = text[:start], text[start:]
    # split the tail into records (a record may hold newlines inside quotes)
    recs, buf = [], ""
    for line in tail.splitlines(keepends=True):
        buf += line
        if buf.count('"') % 2 == 0:
            recs.append(buf)
            buf = ""
    assert buf == "", "unbalanced quotes in the tail"
    out, n = [], 0
    for rec in recs:
        r = next(csv.reader(io.StringIO(rec)))
        eid = r[0]
        if eid.startswith(PREFIXES):
            cols = next(csv.reader(io.StringIO(text[:text.find("\n")])))
            row = dict(zip(cols, r))
            u, ok = evidence_unit(row["unit_text"])
            old = f'"{row["unit_text"]}","{row["unit"]}",{row["unit_valid"]},'
            new = f'"{row["unit_text"]}","{u}",{ok},'
            if old != new:
                assert rec.count(old) == 1, (eid, old)
                rec = rec.replace(old, new)
                n += 1
        out.append(rec)
    with F.open("w", encoding="utf-8", newline="") as fh:
        fh.write(head + "".join(out))
    print(n, "rows updated")


if __name__ == "__main__":
    main()
