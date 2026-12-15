"""The reviewer pack (D-RS-TX-05 B) for the held Lithos release. Every cell the public
export withholds (the 58 cells, the 24 derivation reasons among them) with the exact text that would be released, and every
field of the rows a register flip would export (the interview's evidence rows and source rows). Holds no identity-list entry: a
field with an identity hit is not copied (the marker says so; the text stays in the tracked table), and the guard columns give
counts only. Writes validation/restructure/evfix223e/TX_CANDIDATES.csv (listed in internal_sources.csv
claims_files, so release_paths drops it). Run from the worktree root (needs the private transcript and identity list):
python -m pipeline.restructure.evfix223_candidates <scratch export dir with withheld_cells.csv>
"""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

import pandas as pd

from pipeline.evidence.build_db import load_tables
from pipeline.evidence.visibility import Detector, history_ids, internal_ids

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "evfix223e" / "TX_CANDIDATES.csv"
NOT_COPIED = "[identity hit: text not copied into the pack (D-RS-TX-05 C.6); read it in the tracked table]"
CITE = re.compile(r"\b(?:XLG-\d{3}(?:-[a-z]\d+)?|B3-L-005(?:-c1)?|TX-LP-0\d(?:-p\d)?|T-b6af7911ac|T-149441796a|T-4730744743)\b")
EV_FIELDS = (
    "source_title",
    "locator",
    "quote",
    "quote_en",
    "item",
    "quantity",
    "value_text",
    "notes",
    "verifier_notes",
    "derivation",
    "depends_on",
    "legacy_fields",
)


def main() -> None:
    """Write the reviewer pack: every withheld cell with the rows and files it appears in."""
    withheld = pd.read_csv(Path(sys.argv[1]) / "withheld_cells.csv", dtype=str, keep_default_na=False)
    tables = load_tables()
    det = Detector(tables["evidence"])
    rows = []

    hist = history_ids(tables["evidence"])

    def add(kind, table, key, col, text, extra="", anchored=False):
        cites = sorted(set(CITE.findall(text)) | set(CITE.findall(extra)))
        span = max((n for _, n, _ in det.transcript_runs(text)), default=0)
        ident = sum(k == "identity" for k, _ in det.identity_hits(text, anchored))
        rows.append(
            dict(
                kind=kind,
                table=table,
                key=key,
                column=col,
                text=NOT_COPIED if ident else text,
                cites=";".join(cites),
                history_row="y" if key in hist else "n",
                guard_identity_hits=ident,
                longest_transcript_run_tokens=span,
            )
        )

    for t, k, c in withheld[["table", "key", "column"]].itertuples(index=False):
        df = tables[t]
        r = df[df[df.columns[0]].astype(str) == k].iloc[0]
        extra = " ".join(str(r[x]) for x in ("evidence_ids", "sources", "evidence") if x in df.columns)
        add("withheld cell", t, k, c, str(r[c]), extra, det.row_anchored(r.to_dict(), list(df.columns)))
    E = tables["evidence"]
    src, ev = internal_ids(E)
    for r in E[E.evidence_id.isin(ev)].to_dict("records"):
        for c in EV_FIELDS:
            if str(r.get(c, "") or "").strip():
                add("evidence row (register flip)", "evidence", r["evidence_id"], c, str(r[c]), anchored=True)
    S = tables["sources"]
    for r in S[S.source_id.isin(src)].to_dict("records"):
        for c in ("title", "source_type", "csl_json"):
            if str(r.get(c, "") or "").strip():
                add("source row (register flip)", "sources", r["source_id"], c, str(r[c]), anchored=True)
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    d = pd.DataFrame(rows)
    print(
        d.groupby("kind").agg(
            cells=("key", "size"), keys=("key", "nunique"), identity=("guard_identity_hits", "sum"), max_run=("longest_transcript_run_tokens", "max")
        )
    )
    print("derivation reasons:", int(((d.kind == "withheld cell") & (d.table == "derivations")).sum()))


if __name__ == "__main__":
    main()
