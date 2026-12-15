"""Ingest new claims into the evidence table (CONVENTIONS.md: every research claim is ingested through this script, each with an
archived source; findings are never written only to markdown).

Input: a CSV in the claims schema of docs/templates/claims_template.csv (one row per claim; see
docs/templates/RESEARCH_BRIEF_TEMPLATE.md). For each row the script
1. validates it (pydantic): required fields, grade A-D, provenance, verification status, unit (pint; a warning if it is not a unit),
   a verbatim quote for every A or B claim that has a URL, and a claim id not already in the table;
2. registers its source (sources.csv; stable id from the normalised URL, or from the title when there is no URL);
3. archives the source into the raw layer (raw/sources/<id>/: payload as served, WARC, fetch.json, Wayback lookup), unless
   --no-fetch; a source that cannot be fetched is recorded as such, and the claim is still ingested;
4. checks the quote against the archived text (pipeline.evidence.quote_check) and reports the result;
5. appends the row to evidence/tables/evidence.csv with origin "ingested" and the full input row verbatim in legacy_fields.
A claim that names an evkit capture (FIX-039: --capture-id for every row without one, a `capture_id` column, or the
"evkit capture C-..." note that `evkit propose` writes in claims.csv) is checked against that capture's bytes instead: the
capture must be intact in evkit's store (hashes, content address, WARC, hash-chained index), be of the claim's URL, and contain
the claim's quote by evkit's locator (no fuzzy match may change a number); then it is copied into the raw layer
(raw/sources/<id>/captures/<C-id>/, listed in raw/manifests/captures.csv; the source's first capture is never touched), its id
goes into the row's legacy_fields and notes, and nothing is fetched for it.
A claim read from a document of the corpus pull (raw/filings/, listed in the corpus manifests; pipeline.corpus.lookup)
names that payload's SHA-256 in a `corpus_sha256` column instead: the payload must be listed and intact (its body hash recomputed,
a gzip-stored payload decompressed first), the claim's URL, when it has one, must be the document's, and a quote, when there is one,
must be in its text exactly or after normalising (pipeline.evidence.quote_check; a fuzzy match is refused, so no number can change).
A grade-A/B claim must carry a quote; a C/D claim without one is registered without a text check. The source is then registered with
that payload as its archived copy (raw/sources/<id>/fetch.json points at it: `sha256` is the stored file's hash, `body_sha256` the
manifest's; no copy, nothing fetched), and the quote check reads it from there.
Existing rows are never changed: a correction is a new row with `supersedes` naming the old id. Nothing is written if any row fails
validation (use --dry-run to see the report first). Afterwards: rebuild the database (python -m pipeline.evidence.build_db) and, if
a parameter should change, edit its derivation (evidence/tables/derivations.csv or pipeline/derivations), never a params file.

Usage: python -m pipeline.evidence.ingest CLAIMS.csv --collection Q8 --extractor "Q8 team A" [--verifier "Q8 verifier"] [--dry-run] [--no-fetch]
       [--capture-id C-...] [--evkit-store DIR]
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path

import pandas as pd
from pydantic import BaseModel, ValidationError, field_validator, model_validator

from .migrate_legacy import EVIDENCE_COLUMNS, SOURCE_COLUMNS
from .normalize import classify_provenance, csl_type, domain, extract_urls, normalize_status, normalize_url, parse_value, source_id_for_title, source_id_for_url
from .units import evidence_unit

ROOT = Path(__file__).resolve().parents[2]
TABLES = Path(os.environ.get("MATCH_EVIDENCE_TABLES", str(ROOT / "evidence" / "tables")))  # override for tests
RAW_ROOT = Path(os.environ.get("MATCH_RAW_ROOT", str(ROOT)))  # the raw layer's root; override for tests
CAPTURE_NOTE = re.compile(r"\bevkit capture (C-[0-9a-f]{16})\b")
TEMPLATE_COLUMNS = [
    "claim_id",
    "quantity",
    "item",
    "value",
    "low",
    "high",
    "unit",
    "uncertainty_type",
    "as_of",
    "source_title",
    "url",
    "date",
    "page_or_figure",
    "quote",
    "quote_en",
    "source_type",
    "provenance",
    "grade",
    "derivation",
    "depends_on",
    "verifier_status",
    "verifier_notes",
    "supersedes",
    "notes",
]


class Claim(BaseModel):
    """One row of the claims template, validated before it becomes an evidence row."""

    claim_id: str
    quantity: str
    item: str = ""
    value: str = ""
    low: str = ""
    high: str = ""
    unit: str = ""
    uncertainty_type: str = ""
    as_of: str = ""
    source_title: str = ""
    url: str = ""
    date: str = ""
    page_or_figure: str = ""
    quote: str = ""
    quote_en: str = ""
    source_type: str = ""
    provenance: str = ""
    grade: str
    derivation: str = ""
    depends_on: str = ""
    verifier_status: str = ""
    verifier_notes: str = ""
    supersedes: str = ""
    notes: str = ""
    capture_id: str = ""  # an evkit capture the quote was read from (FIX-039); not a template column
    corpus_sha256: str = ""  # a corpus payload the quote was read from (pipeline.corpus.lookup); not a template column
    value_text: str = ""  # D-RS-RQ-01a: the evidence row's value_text verbatim when given; not a template column

    @field_validator("claim_id", "quantity")
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("required")
        return v.strip()

    @field_validator("grade")
    @classmethod
    def grade_ok(cls, v: str) -> str:
        if v.strip() not in ("A", "B", "C", "D"):
            raise ValueError("grade must be A, B, C or D (A primary/recent/specific; B credible secondary; C weak or inferred; D assumption)")
        return v.strip()

    @field_validator("provenance")
    @classmethod
    def provenance_ok(cls, v: str) -> str:
        if v and v not in ("official", "independent", "third-party commercial", "unclear or leaked", "vendor"):
            raise ValueError("provenance must be official / independent / third-party commercial / unclear or leaked / vendor")
        return v

    @field_validator("verifier_status")
    @classmethod
    def status_ok(cls, v: str) -> str:
        # D-RS-STG-02 5 / D-RS-PAY-01 3: the machine-readable flags (a derivation citing such a row is refused)
        from pipeline.evidence.schema import NO_CAPTURE, PAYLOAD_LOST

        if v and v not in ("accepted", "corrected", "rejected", "unverified", "upheld", NO_CAPTURE, PAYLOAD_LOST):
            raise ValueError(f"verifier_status must be accepted / corrected / rejected / unverified / upheld / {NO_CAPTURE} / {PAYLOAD_LOST}")
        return v

    @model_validator(mode="after")
    def sourced(self) -> Claim:
        if not (self.url or self.source_title or self.grade == "D"):
            raise ValueError("a claim needs a url or a source_title (only a grade-D assumption may have neither)")
        if self.grade in ("A", "B") and self.url and not self.quote:
            raise ValueError("an A or B claim with a URL needs a verbatim quote")
        for x in (self.value, self.low, self.high):
            if x:
                try:
                    float(x)
                except ValueError:
                    raise ValueError(f"value/low/high must be numbers (put text in notes): {x!r}") from None
        # BUG-12 (D-RS-AUD-01): the bounds in order, low <= value <= high (each pair where both are given); a second range or a
        # figure for another date goes in its own claim or in notes, not in low/high
        lo, v, hi = (float(x) if x else None for x in (self.low, self.value, self.high))
        for a, b, what in ((lo, v, "low > value"), (v, hi, "value > high"), (lo, hi, "low > high")):
            if a is not None and b is not None and a > b:
                raise ValueError(f"bounds out of order ({what}): low {self.low!r}, value {self.value!r}, high {self.high!r}")
        return self


def legacy_fields(row: dict, c: Claim, kept: dict | None = None) -> str:
    """The evidence row's legacy_fields: the input row verbatim (every column and value as given), then the claim's fields the
    input has no column for (the template's defaults, and the capture id given by --capture-id or the note: FIX-039). An input
    value is never overwritten, with one exception the docstring names: an evkit capture id the row's own column left empty. A url
    the ingest fills from a corpus document goes in the evidence row's url column only (D-RS-INT-18)."""
    dump = c.model_dump(exclude={k for k in ("capture_id", "corpus_sha256", "value_text") if not getattr(c, k)} or None)
    out = {**row, **{k: v for k, v in dump.items() if k not in row}}
    if c.capture_id and not str(row.get("capture_id", "") or "").strip():
        out["capture_id"] = c.capture_id
    for k, v in (kept or {}).items():  # --keep-superseded-labels: kept from the superseded row, never over an input value
        if not str(out.get(k, "") or "").strip():
            out[k] = v
    return json.dumps(out, ensure_ascii=False)


KEPT_LEGACY = ("corpus_sha256", "stg_id", "stg_file")  # identifiers only: stg_row, the free-text staged row, is never copied (D-RS-STG-02f)


def inherited_labels(supersedes: str, labels_from: str, E: pd.DataFrame, extractor: str, collection: str) -> tuple[dict, dict]:
    """--keep-superseded-labels (D-RS-STG-02b 5): the collection, extractor and verifier of a superseding row are those of the row
    it supersedes, or of `labels_from` when given (an earlier row of the same supersession chain, e.g. the original when the
    superseded row itself carries the wrong labels); its legacy corpus_sha256 and stg_* fields are kept. The batch's own extractor
    and collection are recorded in legacy_fields (amended_by, amended_in). Returns (evidence columns, legacy_fields additions);
    raises ValueError when labels_from is not on the chain."""
    Ei = E.set_index("evidence_id")
    src = labels_from or supersedes
    if src != supersedes:
        chain, i = [], supersedes
        while i and i in Ei.index and i not in chain:
            chain.append(i)
            i = (json.loads(Ei.loc[i, "legacy_fields"] or "{}").get("supersedes", "") or "").split(";")[0].strip()
        if src not in chain:
            raise ValueError(f"labels_from {src} is not on the supersession chain of {supersedes} ({chain})")
    r = Ei.loc[src]
    lf = json.loads(r.legacy_fields or "{}")
    cols = dict(collection=r.collection, extractor=r.extractor, verifier=r.verifier)
    extra = {k: lf[k] for k in KEPT_LEGACY if lf.get(k)}
    extra.update(amended_by=extractor, amended_in=collection, labels_from=src)
    return cols, extra


def superseded_dependencies(depends_on: str, supersedes: str, superseded: set[str]) -> list[str]:
    """D-RS-STG-02f 3: the ids a claim's depends_on names that a row (existing, or earlier in the same batch) supersedes; the
    claim's own supersedes id is not a dependency (the ingest writes it into depends_on as a back-link)."""
    own = {x.strip() for x in supersedes.split(";") if x.strip()}
    return [d.strip() for d in depends_on.split(";") if d.strip() and d.strip() not in own and d.strip() in superseded]


def capture_problems(c: Claim, store_root: Path) -> tuple[list[str], list[str]]:
    """(errors, warnings) for a claim that names an evkit capture: the capture is intact, is of the claim's URL, and holds its quote."""
    from pipeline.evkit.capture import Store
    from pipeline.evkit.extract import extract
    from pipeline.evkit.locate import find_quote

    store = Store(store_root)
    if not store.has(c.capture_id):
        return [f"evkit capture {c.capture_id} is not in the store {store_root}"], []
    from pipeline.evkit.capture import nonevidence

    bad = nonevidence().get(c.capture_id)
    if bad is not None:  # D-RS-PAY-02 3: listed in evidence/evkit/NONEVIDENCE_CAPTURES.csv, never citable
        return [f"evkit capture {c.capture_id} is not evidence ({bad}): it may not be cited"], []
    cap = store.load(c.capture_id)
    problem = store.verify_problem(cap)
    if problem:
        return [f"evkit capture {c.capture_id}: {problem}"], []
    if cap.http_status is not None and cap.http_status >= 400:
        return [f"evkit capture {c.capture_id} is an error page (HTTP {cap.http_status})"], []
    url = next(iter(extract_urls(c.url)), "")
    if not url:
        return [f"a claim with an evkit capture needs the URL it was captured from ({c.capture_id})"], []
    urls = {cap.url, cap.url_as_given, cap.final_url, *cap.extra.get("redirects", [])}
    if normalize_url(url) not in {normalize_url(u) for u in urls if u}:
        return [f"evkit capture {c.capture_id} is of {cap.final_url or cap.url}, not of the claim's URL {url}"], []
    if not c.quote.strip():
        return [], [f"{c.claim_id}: no quote to check against capture {c.capture_id}"]
    # evkit's locator (the gate's G2): a fuzzy match may never change a number, a scale word or a negation; the project's own
    # quote check, which forgives those, re-reads the capture afterwards (pipeline.evidence.quote_check)
    doc = extract(store.payload(cap), cap.content_type, cap.final_url)
    qm = find_quote(doc, c.quote)
    if qm.status not in ("exact", "normalised", "fuzzy"):
        return [f"the quote is not in evkit capture {c.capture_id} ({qm.status}{': ' + qm.note if qm.note else ''})"], []
    if doc.kind == "xls":  # D-RS-XLS-01b 1: cells match exactly or after normalising, whole, and hold the row's value
        from pipeline.evkit.locate import xls_quote_problems

        if qm.status == "fuzzy":
            return [f"the quote matches .xls capture {c.capture_id} only fuzzily: a spreadsheet quote must match its cells exactly or after normalising"], []
        cell = xls_quote_problems(doc, c.quote, [c.value, c.low, c.high])
        if cell:
            return [f"evkit capture {c.capture_id} (.xls): " + "; ".join(cell)], []
    return [], ([f"{c.claim_id}: the quote matches capture {c.capture_id} only fuzzily ({qm.note})"] if qm.status == "fuzzy" else [])


def corpus_problems(c: Claim, corpus: dict) -> tuple[list[str], list[str]]:
    """(errors, warnings) for a claim read from a corpus document: listed, intact, of the claim's URL, and holding its quote."""
    from pipeline.corpus.lookup import body_sha256
    from pipeline.evidence.quote_check import extract, find

    d = corpus.get(c.corpus_sha256)
    if d is None:
        return [f"corpus payload {c.corpus_sha256[:16]} is not in the corpus manifests"], []
    p = RAW_ROOT / d.path
    if not p.exists():
        return [f"corpus payload {d.path} is missing"], []
    if body_sha256(p) != d.sha256:
        return [f"corpus payload {d.path} does not match its manifest hash"], []
    url = next(iter(extract_urls(c.url)), "")
    if url and d.url and normalize_url(url) != normalize_url(d.url):
        return [f"the claim's URL {url} is not the corpus document's ({d.url})"], []
    if not c.quote.strip():
        return ([f"a grade-{c.grade} claim from a corpus document needs a verbatim quote"], []) if c.grade in ("A", "B") else ([], [])
    status = find(c.quote, extract(p))[0]
    if status not in ("exact", "normalised") and layout_found(c.quote, p):
        status = "normalised"  # D-RS-VER-04a 4: the same hashed payload read with pdftotext -layout
    if status not in ("exact", "normalised"):
        return [f"the quote is not in {d.path} ({status}; corpus claims must match exactly or after normalising)"], []
    return [], []


def layout_found(quote: str, path: Path) -> bool:
    """D-RS-VER-04a 4: whether the quote is found exact / normalised, page by page, in pdftotext -layout of a PDF (the reading
    pipeline.evidence.verify's fallback uses, D-RS-VER-02a 3 / -03 0). False for anything else or when pdftotext is missing."""
    import shutil
    import subprocess
    from pipeline.evidence.quote_check import find

    if not quote.strip() or Path(path).read_bytes()[:5] != b"%PDF-" or shutil.which("pdftotext") is None:
        return False
    try:
        out = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, timeout=300, check=True).stdout
    except (subprocess.SubprocessError, OSError):
        return False
    return any(find(quote, page)[0] in ("exact", "normalised") for page in out.decode("utf-8", "replace").split("\f"))


def register_corpus_source(sid: str, d) -> None:
    """raw/sources/<sid>/fetch.json pointing at the corpus payload (no copy); kept if the source already has a record."""
    rec = RAW_ROOT / "raw" / "sources" / sid / "fetch.json"
    if rec.exists():
        return
    from pipeline.corpus.lookup import file_sha256

    rec.parent.mkdir(parents=True, exist_ok=True)
    stored = RAW_ROOT / d.path
    rec.write_text(
        json.dumps(
            dict(
                source_id=sid,
                url=d.url,
                url_normalized=normalize_url(d.url) if d.url else "",
                retrieved_at=d.date,
                method=f"corpus pull, raw/manifests/{d.manifest}.csv ({d.kind}); not re-fetched",
                http_status=200,
                final_url=d.url,
                redirects=[],
                content_type="",
                bytes=stored.stat().st_size,
                sha256=file_sha256(stored),
                body_sha256=d.sha256,
                payload=d.path,
                warc="",
                access_status=f"ok (corpus: {d.manifest})",
                error="",
            ),
            indent=1,
            ensure_ascii=False,
        )
    )


def main() -> None:
    """Ingest a claims CSV into the evidence and sources tables, checking each quote against its capture."""
    ap = argparse.ArgumentParser()
    ap.add_argument("claims")
    ap.add_argument("--collection", required=True, help="research unit, e.g. Q8 or B22")
    ap.add_argument("--extractor", required=True)
    ap.add_argument("--verifier", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-fetch", action="store_true")
    ap.add_argument("--capture-id", default="", help="the evkit capture every row without its own capture id was read from (FIX-039)")
    ap.add_argument("--evkit-store", default="", help="evkit's capture store (default: the store in evkit.toml)")
    ap.add_argument(
        "--keep-superseded-labels",
        action="store_true",
        help="a superseding row keeps the collection, extractor and verifier of the row it supersedes (or of its "
        "labels_from column), and its legacy corpus_sha256 / stg_* fields (D-RS-STG-02b 5)",
    )
    args = ap.parse_args()
    if args.capture_id and not re.fullmatch(r"C-[0-9a-f]{16}", args.capture_id):
        sys.exit(f"not an evkit capture id: {args.capture_id!r}")
    if args.evkit_store:
        store_root = Path(args.evkit_store)
    else:
        from pipeline.evkit.cli import load_config

        store_root = Path(load_config(str(ROOT / "evkit.toml"))["store"])
    inp = pd.read_csv(args.claims, dtype=str, keep_default_na=False)
    missing = set(TEMPLATE_COLUMNS) - set(inp.columns)
    if missing:
        sys.exit(f"missing columns: {sorted(missing)} (template: docs/templates/claims_template.csv)")
    E = pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False)
    S = pd.read_csv(TABLES / "sources.csv", dtype=str, keep_default_na=False)
    have = set(E.evidence_id)
    from pipeline.evkit.value_check import superseded_ids

    superseded = superseded_ids(E)
    errors: list[str] = []
    claims: list[Claim] = []
    pending_warnings: list[str] = []
    inputs: dict[str, dict] = {}  # claim id -> the full input row (extra columns included), for legacy_fields
    corpus: dict | None = None
    for i, row in enumerate(inp.to_dict("records"), start=2):
        try:
            c = Claim(**{k: row.get(k, "") for k in TEMPLATE_COLUMNS})
        except ValidationError as e:
            errors.append(f"line {i}: {e.errors()[0]['msg']} ({e.errors()[0].get('loc')})")
            continue
        noted = CAPTURE_NOTE.search(c.notes)
        c.capture_id = (row.get("capture_id") or "").strip() or (noted.group(1) if noted else "") or args.capture_id
        if c.capture_id and not re.fullmatch(r"C-[0-9a-f]{16}", c.capture_id):
            errors.append(f"line {i}: not an evkit capture id: {c.capture_id!r}")
            continue
        c.value_text = str(row.get("value_text") or "").strip()  # D-RS-RQ-01a: optional, verbatim
        c.corpus_sha256 = (row.get("corpus_sha256") or "").strip().lower()
        if c.corpus_sha256 and c.capture_id:
            errors.append(f"line {i}: a claim names either an evkit capture or a corpus payload, not both")
            continue
        if c.corpus_sha256:
            if corpus is None:
                from pipeline.corpus.lookup import docs

                corpus = docs()
            errs, warns = corpus_problems(c, corpus)
            if not errs and not c.url and corpus[c.corpus_sha256].url:
                c.url = corpus[c.corpus_sha256].url
            errors += [f"line {i}: {m}" for m in errs]
            capture_warnings = warns
        elif c.capture_id:
            errs, warns = capture_problems(c, store_root)
            errors += [f"line {i}: {m}" for m in errs]
            capture_warnings = warns
        else:
            capture_warnings = []
        if c.claim_id in have or c.claim_id in {x.claim_id for x in claims}:
            errors.append(f"line {i}: claim id {c.claim_id} already exists")
            continue
        for dep in [d for d in (c.depends_on + ";" + c.supersedes).split(";") if d.strip()]:
            if dep.strip() not in have and dep.strip() not in {x.claim_id for x in claims}:
                errors.append(f"line {i}: depends_on/supersedes names an unknown evidence id {dep.strip()}")
        stale = superseded_dependencies(c.depends_on, c.supersedes, superseded | {y.strip() for x in claims for y in x.supersedes.split(";") if y.strip()})
        if stale:
            errors.append(f"line {i}: depends_on names ids a later row supersedes (cite the row in force): {stale}")
        if args.keep_superseded_labels and c.supersedes:
            try:
                inherited_labels(c.supersedes, (row.get("labels_from") or "").strip(), E, args.extractor, args.collection)
            except (ValueError, KeyError) as e:
                errors.append(f"line {i}: {e}")
        claims.append(c)
        pending_warnings.extend(capture_warnings)
        inputs[c.claim_id] = row
    warnings = pending_warnings
    for c in claims:
        if c.unit and not evidence_unit(c.unit)[1]:
            warnings.append(f"{c.claim_id}: unit {c.unit!r} is not in the pint registry (kept as text)")
    print(f"{len(inp)} rows: {len(claims)} valid, {len(errors)} errors, {len(warnings)} warnings")
    for m in errors + warnings:
        print("  " + m)
    if errors or args.dry_run:
        sys.exit(1 if errors else 0)
    new_sources, new_rows = [], []
    known = set(S.source_id)
    captured: set[str] = set()  # sources of the new rows that came with an evkit capture: never fetched
    capture_rows: list[tuple[str, str]] = []
    corpus_rows: list[tuple[str, str]] = []
    for n, c in enumerate(claims, start=1):
        url = next(iter(extract_urls(c.url)), "")
        sid = source_id_for_url(url) if url else (source_id_for_title(c.source_title) if c.source_title else "")
        if sid and sid not in known:
            prov = classify_provenance(c.provenance, c.source_type, url)
            csl = {"id": sid, "type": csl_type(c.source_type), "title": c.source_title or url, **({"URL": normalize_url(url)} if url else {})}
            new_sources.append(
                dict(
                    source_id=sid,
                    kind="url" if url else "title",
                    url=normalize_url(url) if url else "",
                    url_as_cited=url,
                    domain=domain(url) if url else "",
                    local_path="",
                    title=c.source_title,
                    source_type=c.source_type,
                    provenance_type=prov,
                    csl_json=json.dumps(csl, ensure_ascii=False),
                    first_cited_by=c.claim_id,
                    cited_by_count=1,
                )
            )
            known.add(sid)
        if c.capture_id:
            captured.add(sid)
            capture_rows.append((sid, c.capture_id))
        if c.corpus_sha256:
            captured.add(sid)
            corpus_rows.append((sid, c.corpus_sha256))
        labels, kept = ({}, {})
        if args.keep_superseded_labels and c.supersedes:
            labels, kept = inherited_labels(c.supersedes, (inputs[c.claim_id].get("labels_from") or "").strip(), E, args.extractor, args.collection)
        v, lo, hi = (c.value, c.low, c.high) if (c.value or c.low or c.high) else tuple("" if x is None else x for x in parse_value(c.value))
        unit, valid = evidence_unit(c.unit)
        new_rows.append(
            {
                **{k: "" for k in EVIDENCE_COLUMNS},
                **dict(
                    evidence_id=c.claim_id,
                    origin="ingested",
                    collection=args.collection,
                    legacy_file=str(Path(args.claims)),
                    legacy_row=n + 1,
                    legacy_id=c.claim_id,
                    source_id=sid,
                    source_title=c.source_title,
                    url=c.url,
                    locator=c.page_or_figure,
                    quote=c.quote,
                    quote_en=c.quote_en,
                    item=c.item,
                    quantity=c.quantity,
                    value_text=c.value_text or c.value or "|".join(x for x in (c.low, c.high) if x),
                    value=v,
                    low=lo,
                    high=hi,
                    unit_text=c.unit,
                    unit=unit,
                    unit_valid=valid,
                    uncertainty_type=c.uncertainty_type,
                    as_of=c.as_of or c.date,
                    grade=c.grade,
                    grade_text=c.grade,
                    source_type=c.source_type,
                    provenance=classify_provenance(c.provenance, c.source_type, url),
                    extractor=args.extractor,
                    verifier=args.verifier,
                    verification_status=normalize_status(c.verifier_status),
                    verifier_notes=c.verifier_notes,
                    derivation=c.derivation,
                    depends_on=";".join(x for x in (c.depends_on, c.supersedes) if x),
                    notes=(f"supersedes {c.supersedes}. " if c.supersedes else "")
                    + c.notes
                    + (
                        f"{' ' if c.notes else ''}evkit capture {c.capture_id} (raw/sources/{sid}/captures/{c.capture_id}/)."
                        if c.capture_id and not CAPTURE_NOTE.search(c.notes)
                        else ""
                    ),
                    legacy_fields=legacy_fields(inputs[c.claim_id], c, kept),
                ),
                **labels,
            }
        )
    if capture_rows:
        from pipeline.evkit.capture import Store
        from pipeline.evkit.project import export_to_raw_layer
        from pipeline.raw.manifest import write_captures

        store = Store(store_root)
        for sid, cid in dict.fromkeys(capture_rows):
            export_to_raw_layer(store, store.load(cid), RAW_ROOT, sid)
            print(f"  raw layer: capture {cid} -> raw/sources/{sid}/captures/{cid}/")
        write_captures(RAW_ROOT)
    for sid, sha in dict.fromkeys(corpus_rows):
        register_corpus_source(sid, corpus[sha])  # type: ignore[index]
        print(f"  raw layer: {sid} -> corpus payload {corpus[sha].path}")  # type: ignore[index]
    if not args.no_fetch:
        from pipeline.raw.fetch_sources import fetch_one

        for s in new_sources:
            if s["kind"] == "url" and s["source_id"] not in captured:
                fetched = fetch_one(dict(source_id=s["source_id"], url=s["url"], url_as_cited=s["url_as_cited"]), retry_failed=False)
                print(f"  archived {s['source_id']}: {fetched['access_status']}")
    with open(TABLES / "sources.csv", "a", newline="") as fh:
        csv.DictWriter(fh, fieldnames=SOURCE_COLUMNS, quoting=csv.QUOTE_NONNUMERIC, lineterminator="\n").writerows(new_sources)
    with open(TABLES / "evidence.csv", "a", newline="") as fh:
        csv.DictWriter(fh, fieldnames=EVIDENCE_COLUMNS, quoting=csv.QUOTE_NONNUMERIC, lineterminator="\n").writerows(new_rows)
    print(
        f"ingested {len(new_rows)} claims and {len(new_sources)} new sources. Next: python -m pipeline.raw.manifest; python -m pipeline.evidence.quote_check; "
        "python -m pipeline.evidence.build_db (or `make evidence`)."
    )


if __name__ == "__main__":
    main()
