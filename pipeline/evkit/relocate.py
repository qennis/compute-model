"""Re-locate every quoted evidence row with evkit's locator and compare with the project's quote check.

The project's quote check (pipeline.evidence.quote_check) accepts a quote as exact, normalised or fuzzy (similarity >= 0.85,
any word or number may differ). evkit's locator (pipeline.evkit.locate.find_quote) refuses a match that changes a meaning token
(a number, a label, a scale word, a negation), an elision that drops a negation, and a quote too thin to locate. The rows the
project accepts and evkit refuses are the worklist: each is either a real mismatch (a digit that differs, the wrong table column,
a dropped negation) or extraction noise.

Texts: for each row, the archived copy its quote was checked against (the evkit capture it names, else its source's archived
copy; the same resolution as the quote check), read two ways, and the better locator result is kept:
- the quote check's cached text of that file (.cache/source_text, created by the quote check if missing);
- evkit's own extraction of the file (pipeline.evkit.extract: one segment per PDF page or HTML view).
The research agent's saved excerpt is not used: it is not the source.

Usage: python -m pipeline.evkit.relocate [--out build/evkit/quote_relocation.csv] [--worklist build/evkit/quote_relocation_rejections.csv]
"""

from __future__ import annotations

import argparse
import gzip
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

from pipeline.evidence import quote_check as qc
from pipeline.evkit.extract import Document, Segment, extract
from pipeline.evkit.locate import find_quote

ROOT = Path(__file__).resolve().parents[2]
ACCEPTED = ("exact", "normalised", "fuzzy")
REJECTED = ("meaning differs", "elision drops a negation", "too thin")
ORDER = ["exact", "normalised", "fuzzy", "meaning differs", "elision drops a negation", "too thin", "not found", "no text"]


def rows(root: Path = ROOT) -> pd.DataFrame:
    """One row per quoted evidence row: its quote, grade, numbers, the archived file its quote is checked against, and the row
    that supersedes it, if any."""
    E = pd.read_csv(root / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
    from pipeline.evidence.inforce import resolve, steps

    step = steps(E)  # the shared in-force rule over every row (D-RS-STG-02b 2), before the quote filter
    E = E[E.quote.str.strip() != ""]
    A = pd.read_csv(root / "raw" / "manifests" / "sources.csv", dtype=str, keep_default_na=False).set_index("source_id")
    cman = root / "raw" / "manifests" / "captures.csv"
    C = pd.read_csv(cman, dtype=str, keep_default_na=False).set_index("capture_id") if cman.exists() else pd.DataFrame()
    lf = {r.evidence_id: json.loads(r.legacy_fields or "{}") for r in E.itertuples()}
    by = {old: ";".join(resolve(old, step)) for old in step}  # every in-force row, ";"-joined
    out = []
    for r in E.itertuples():
        cid = lf[r.evidence_id].get("capture_id", "")
        if cid:
            ap, ct = (C.loc[cid, "archive_path"], C.loc[cid, "content_type"]) if cid in C.index else ("", "")
        else:
            ap, ct = (A.loc[r.source_id, "archive_path"], A.loc[r.source_id, "content_type"]) if r.source_id in A.index else ("", "")
        out.append(
            dict(
                evidence_id=r.evidence_id,
                source_id=r.source_id,
                grade=r.grade,
                value=r.value,
                low=r.low,
                high=r.high,
                archive_path=ap,
                content_type=ct,
                superseded_by=by.get(r.evidence_id, ""),
                quote=r.quote,
            )
        )
    return pd.DataFrame(out)


def evkit_document(path: Path, content_type: str = "") -> Document:
    """Extract a stored file (gunzipped if needed) with evkit's extractor."""
    data = path.read_bytes()
    if data[:2] == b"\x1f\x8b":
        try:
            data = gzip.decompress(data)
        except (OSError, EOFError):
            pass
    return extract(data, content_type, str(path))


def relocate(row: dict) -> dict:
    """The better of evkit's locator results on the cached text and on evkit's extraction of the row's archived file."""
    p = ROOT / row["archive_path"] if row.get("archive_path") else None
    if not (p and p.exists()):
        return {"evkit": "no text", "evkit_sim": 0.0, "evkit_basis": "", "evkit_note": "no archived file"}
    docs = [("cached text", Document([Segment(qc.source_text(row["source_id"], row["archive_path"]), "text")], "text"))]
    if not row.get("cached_only"):
        try:
            docs.append(("evkit extraction", evkit_document(p, row.get("content_type", ""))))
        except Exception as e:  # a payload evkit's extractor cannot read: the cached text alone decides
            docs.append(("evkit extraction", Document([], "error", [f"{type(e).__name__}: {e}"])))
    best = None
    for basis, doc in docs:
        m = find_quote(doc, row["quote"])
        if best is None or ORDER.index(m.status) < ORDER.index(best[1].status):
            best = (basis, m)
    assert best is not None
    basis, m = best
    return {"evkit": m.status, "evkit_sim": round(m.similarity, 1), "evkit_basis": basis, "evkit_locator": m.locator, "evkit_note": m.note}


def run(checks: pd.DataFrame, rws: pd.DataFrame, workers: int = 8, cached_only: bool = False) -> pd.DataFrame:
    """cached_only=True reads only the quote check's cached texts (no evkit extraction)."""
    m = checks[["evidence_id", "status", "similarity", "text_basis"]].merge(rws, on="evidence_id", how="inner")
    m = m[m.status.isin(list(ACCEPTED) + ["mismatch"])].reset_index(drop=True)
    recs = [{**r, "cached_only": cached_only} for r in m.to_dict("records")]
    if workers <= 1:
        res = [relocate(r) for r in recs]
    else:
        with ProcessPoolExecutor(workers) as ex:
            res = list(ex.map(relocate, recs, chunksize=8))
    return pd.concat([m, pd.DataFrame(res)], axis=1)


def worklist(out: pd.DataFrame) -> pd.DataFrame:
    """The rows the project accepts (exact, normalised, fuzzy) and evkit's locator refuses, less rows a later row supersedes."""
    w = out[out.status.isin(ACCEPTED) & out.evkit.isin(REJECTED) & (out.superseded_by == "")]
    cols = ["evidence_id", "source_id", "grade", "status", "evkit", "evkit_sim", "evkit_basis", "evkit_locator", "evkit_note", "value", "low", "high", "quote"]
    return w[cols].sort_values(["evkit", "evidence_id"]).reset_index(drop=True)


def main() -> None:
    """Command line: relocate the failed quotes in evkit's captures and write the relocation and its rejections."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--checks", default=str(ROOT / "build" / "quote_checks.csv"))
    ap.add_argument("--out", default=str(ROOT / "build" / "evkit" / "quote_relocation.csv"))
    ap.add_argument("--worklist", default=str(ROOT / "build" / "evkit" / "quote_relocation_rejections.csv"))
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--cached-only", action="store_true", help="read only the quote check's cached texts (the kit's trial)")
    a = ap.parse_args()
    checks = pd.read_csv(a.checks, dtype={"evidence_id": str}, keep_default_na=False)
    out = run(checks, rows(), a.workers, a.cached_only)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    out.drop(columns=["quote"]).to_csv(a.out, index=False)
    w = worklist(out)
    w.to_csv(a.worklist, index=False)
    print(pd.crosstab(out.status, out.evkit, margins=True).to_string())
    print(f"\naccepted by the project, refused by evkit (rows not superseded): {len(w)}")
    print(pd.crosstab(w.status, w.evkit, margins=True).to_string())


if __name__ == "__main__":
    main()
