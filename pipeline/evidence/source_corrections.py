"""Corrections to the source registry (evidence/tables/sources.csv), kept append-only like the evidence table.

sources.csv is written by the migration and appended to by the ingest; nothing rewrites a row, so a wrong title (e.g. S-be3e39e356, a
SemiAnalysis article registered as "sourcing/CTS_DUV_2026.pdf (Brown and Khan 2026; ...)") is fixed here instead. A correction is a
row of evidence/tables/source_corrections.csv: the source, the field (title, source_type or provenance_type), the value it replaces
(which must be the registry's current value, after earlier corrections), the new value, the evidence for it (an archived capture or
the page's own title), the date and who made it. sources.csv itself is never edited; `corrected()` gives the registry with every
correction applied in order (and the csl_json title kept in step), which the database (pipeline.evidence.build_db) loads.

Usage: python -m pipeline.evidence.source_corrections check
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "evidence" / "tables"
FIELDS = ("title", "source_type", "provenance_type")
COLUMNS = ["source_id", "field", "before", "after", "evidence", "date", "by", "reason"]


def load(tables: Path = TABLES) -> pd.DataFrame:
    """The source corrections table (empty when the file is absent)."""
    p = tables / "source_corrections.csv"
    return pd.read_csv(p, dtype=str, keep_default_na=False) if p.exists() else pd.DataFrame(columns=COLUMNS)


def problems(S: pd.DataFrame, C: pd.DataFrame) -> list[str]:
    """Corrections that do not apply to the sources table: unknown source, field or stale 'before' value."""
    out = []
    if list(C.columns) != COLUMNS:
        return [f"source_corrections.csv columns {list(C.columns)}, expected {COLUMNS}"]
    cur = S.set_index("source_id")[list(FIELDS)].to_dict("index")
    for i, r in enumerate(C.itertuples(), start=2):
        if r.source_id not in cur:
            out.append(f"line {i}: unknown source {r.source_id}")
            continue
        if r.field not in FIELDS:
            out.append(f"line {i}: field {r.field!r} cannot be corrected here (one of {FIELDS})")
            continue
        if cur[r.source_id][r.field] != r.before:
            out.append(f"line {i}: {r.source_id} {r.field} is {cur[r.source_id][r.field]!r}, not {r.before!r}")
        if not (r.after.strip() and r.evidence.strip() and r.reason.strip() and r.date.strip() and r.by.strip()):
            out.append(f"line {i}: after, evidence, reason, date and by are required")
        cur[r.source_id][r.field] = r.after
    return out


def corrected(S: pd.DataFrame | None = None, tables: Path = TABLES) -> pd.DataFrame:
    """The registry with every correction applied, in the order written (raises on a correction that does not apply)."""
    S = (S if S is not None else pd.read_csv(tables / "sources.csv", dtype=str, keep_default_na=False)).copy()
    C = load(tables)
    bad = problems(S, C)
    if bad:
        raise ValueError("source_corrections.csv: " + "; ".join(bad))
    idx = {s: i for i, s in enumerate(S.source_id)}
    for r in C.itertuples():
        S.iat[idx[r.source_id], S.columns.get_loc(r.field)] = r.after
        if r.field == "title":
            csl = json.loads(S.iat[idx[r.source_id], S.columns.get_loc("csl_json")] or "{}")
            csl["title"] = r.after
            S.iat[idx[r.source_id], S.columns.get_loc("csl_json")] = json.dumps(csl, ensure_ascii=False)
    return S


def main() -> None:
    """Check that every source correction applies (argument: check)."""
    if sys.argv[1:] != ["check"]:
        sys.exit(__doc__)
    S = pd.read_csv(TABLES / "sources.csv", dtype=str, keep_default_na=False)
    bad = problems(S, load())
    print("\n".join(bad) if bad else f"{len(load())} source corrections apply")
    if bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
