"""The project's quote check (D-RS-PAP2-01 7) (pipeline.evidence.quote_check: pypdf / pdfminer text, a second reader
beside evkit's locator) on every row papers2_ingest wrote, against the capture of its own paper (the gated capture_id, else the
hand-attached one, else, for a flagged row, the paper's capture in the store). Writes validation/restructure/papers2/PAP2_QUOTECHECK.csv.
A record, not a gate: a flagged row stays flagged whatever this finds (the hand-attach rule, D-RS-PAP2-01).

Usage: python -m pipeline.restructure.papers2_quotecheck --store DIR
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from pipeline.evidence.quote_check import check

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "validation" / "restructure" / "papers2" / "PAP2_QUOTECHECK.csv"


def main() -> None:
    """Run the quote check on every ingested row against its own paper's capture."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--store", required=True)
    a = ap.parse_args()
    from pipeline.evkit.capture import Store

    store = Store(Path(a.store).resolve())
    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
    caps = pd.read_csv(ROOT / "validation" / "restructure" / "papers2" / "PAP2_CAPTURES.csv", dtype=str)
    by_url = dict(zip(caps.url, caps.capture_id))
    mine = E[E.extractor.str.contains("lane PAPERS2") | E.legacy_fields.str.contains('"amended_by": "Quinn (staged 2026-12-06), lane PAPERS2"', regex=False)]
    rows = []
    for r in mine.itertuples():
        lf = json.loads(r.legacy_fields or "{}")
        cid = lf.get("capture_id") or lf.get("capture_id_hand_attached") or by_url.get(r.url, "")
        raw = ROOT / "raw" / "sources" / r.source_id / "captures" / cid / "payload.pdf" if cid else None
        if raw is not None and not raw.exists() and cid and store.has(cid):
            raw = store.root / store.load(cid).payload_path
        path = str(raw.relative_to(ROOT)) if raw is not None and raw.is_relative_to(ROOT) and raw.exists() else ""
        res = check(dict(evidence_id=r.evidence_id, source_id=r.source_id, quote=r.quote, archive_path=path))
        res.update(
            capture=cid,
            gated=bool(lf.get("capture_id")),
            hand_attached=bool(lf.get("capture_id_hand_attached")),
            verification_status=r.verification_status,
            grade=r.grade,
            provenance=r.provenance,
        )
        rows.append(res)
    pd.DataFrame(rows).to_csv(OUT, index=False)
    d = pd.DataFrame(rows)
    print(d.groupby(["verification_status", "status"]).size().to_string())


if __name__ == "__main__":
    main()
