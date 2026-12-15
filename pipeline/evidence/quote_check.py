"""Re-check every quote against the text of its archived source, automatically wherever text is extractable.

For each evidence row with a verbatim quote:
1. take the text of its source's archived copy (raw/sources/<id>/payload.* or the Wayback copy; a gzip-encoded payload is
   decompressed first; HTML -> visible text (decoded by its charset first, as evkit's locator does), JSON -> evkit's "$.path: value"
   lines, PDF -> text via pypdf, falling back to pdfminer; cached in .cache/source_text/ by content; D-RS-QC-01), and
   the saved research excerpt of that source (raw/legacy/research_excerpts/<Q>/<cand_id>.txt) where there is one; the
   better of the two results is kept;
2. look for the quote: exact; then after folding case, whitespace, quote marks and dashes ("normalised"), also with words
   hyphenated across PDF line breaks joined and, for Chinese and Japanese text, with all whitespace removed (PDF extraction puts
   spaces between characters); then by partial fuzzy alignment (rapidfuzz; similarity >= 0.85 is "fuzzy"); a quote with ellipses
   is split and every fragment must be found. A quote field that opens with a bracketed note ("[derivation]", "[chart labels]")
   is not a verbatim quote and is reported as such;
3. record status, similarity and the character offsets of the match in the extracted text.
A row that names an evkit capture (its legacy_fields' capture_id, FIX-039) is checked against that capture
(raw/manifests/captures.csv) instead of its source's first copy; likewise a row read from a corpus document (its legacy_fields'
corpus_sha256, FIX-082) is checked against that payload (pipeline.corpus.lookup), not the source's first copy, which for a DOI first
fetched earlier is the publisher's landing page. Writes build/quote_checks.csv. "not checkable" means no extractable
text (blocked, paywalled, image-only PDF, no source).

Usage: python -m pipeline.evidence.quote_check [--workers 8]
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import os
import re
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
# The extracted texts are a dependency cache (docs/perf/PERF_LOG.md, attempt 8): each is keyed on the archived file's bytes
# (SHA-256), this module's extractor version and the extracting libraries' versions, so it is a pure function of the raw layer
# (immutable, hash-checked) and the code, and survives a cold `make reproduce` (which removes build/). Deleting .cache/ only
# costs time.
TEXT = ROOT / ".cache" / "source_text"
TEXT_VERSION = 4  # in the cached texts' names: bumped when extract() changes, so that texts cached before are not reused
# (4: D-RS-QC-01, JSON flattened and HTML decoded as evkit reads them; surrogates made encodable)


def _libs() -> str:
    from importlib.metadata import version

    v = "|".join(version(m) for m in ("pypdf", "pdfminer.six", "beautifulsoup4", "lxml"))
    return hashlib.sha256(v.encode()).hexdigest()[:8]


QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-", " ": " ", "　": " "})
ELLIPSIS = re.compile(r"\s*(?:\.\.\.|…|\[\.\.\.\]|\[…\])\s*")


CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff]")
HYPHEN_BREAK = re.compile(r"(\w)-[ \t]*\n\s*(\w)")
MARKED = re.compile(r"^\s*\[[^\]]{1,40}\]")


def norm(s: str) -> str:
    """Text normalised for matching: NFKC, straight quotes, case-folded, single spaces."""
    s = unicodedata.normalize("NFKC", s).translate(QUOTES).casefold()
    return re.sub(r"\s+", " ", s).strip()


def extract(path: Path) -> str:
    """The file's text with every line end as "\n", as a cached text is read back (FIX-006). Surrogate code points (pypdf returns
    them for some fonts) are made encodable, so the text can be cached (D-RS-QC-01): a valid pair becomes the character it encodes,
    a lone surrogate U+FFFD."""
    text = _extract(path).replace("\r\n", "\n").replace("\r", "\n")
    return text.encode("utf-16-le", "surrogatepass").decode("utf-16-le", "replace")


def _extract(path: Path) -> str:
    data = path.read_bytes()
    if data[:2] == b"\x1f\x8b":  # served gzip-encoded and stored as served (FIX-005)
        try:
            data = gzip.decompress(data)
        except (OSError, EOFError):
            pass
    if path.suffix == ".pdf" or data[:5] == b"%PDF-":
        text = ""
        try:
            from pypdf import PdfReader

            text = "\n".join((pg.extract_text() or "") for pg in PdfReader(io.BytesIO(data)).pages)
        except Exception:  # malformed PDFs raise many exception types
            text = ""
        if len(text.strip()) < 200:
            try:
                from pdfminer.high_level import extract_text

                text = extract_text(io.BytesIO(data)) or text
            except Exception:
                pass
        return text
    if data[:8] == OLE2:  # legacy Excel, as evkit's locator reads it: "<sheet>!<cell>: value" lines (D-RS-XLS-01);
        from pipeline.evkit.extract import flatten_xls  # an OLE2 file that is not a workbook (a .doc) falls through to the readers below

        try:
            return "\n\n".join(text for _, text in flatten_xls(data))
        except ValueError:
            pass
    if path.suffix == ".json":  # as evkit's locator reads it: "$.path: value" lines (D-RS-QC-01); not JSON -> read as text
        from pipeline.evkit.extract import flatten_json

        try:
            return flatten_json(data)
        except (ValueError, RecursionError):
            pass
    if path.suffix in (".html", ".htm", ".xml") or b"<html" in data[:2000].lower():
        from bs4 import BeautifulSoup

        if path.suffix == ".xml":
            soup = BeautifulSoup(data, "lxml")
        else:  # decoded by its charset first, as evkit does: lxml returns nothing for Big5 bytes (D-RS-QC-01)
            from pipeline.evkit.extract import decode_html

            soup = BeautifulSoup(decode_html(data), "lxml")
        for t in soup(["script", "style", "noscript"]):
            t.decompose()
        return soup.get_text(" ")
    for enc in ("utf-8", "gb18030", "shift_jis", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return ""


OLE2 = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
XLS_TEXT_VERSION = 1  # in the cached names of OLE2 payloads only (D-RS-XLS-01: .xls read by xlrd), so no other cached text is re-read


def cache_path(p: Path) -> Path:
    """Where the extracted text of the archived file p is cached: keyed by its content, the extractor and the libraries' versions."""
    data = p.read_bytes()
    head = data
    if data[:2] == b"\x1f\x8b":  # as _extract reads it: a gzip-stored payload is tested after decompressing (D-RS-XLS-01b 4)
        try:
            head = gzip.decompress(data)
        except (OSError, EOFError):
            pass
    tag = f"-xls{XLS_TEXT_VERSION}" if head[:8] == OLE2 else ""
    return TEXT / f"{hashlib.sha256(data).hexdigest()[:24]}-v{TEXT_VERSION}{tag}-{_libs()}.txt"


def source_text(source_id: str, archive_path: str) -> str:
    # keyed by the archived file's content: a source whose copy changes (a Wayback copy for a blocked page) is read afresh
    """The extracted text of an archived source, from the cache when present."""
    p = ROOT / archive_path if archive_path else None
    if not (p and p.exists()):
        return ""
    cache = cache_path(p)
    if cache.exists():
        return cache.read_text()
    text = extract(p)
    TEXT.mkdir(parents=True, exist_ok=True)
    tmp = cache.with_suffix(f".{os.getpid()}.tmp")  # written whole, then renamed: two workers on one source never mix
    tmp.write_text(text)
    tmp.replace(cache)
    return text


def find(quote: str, text: str) -> tuple[str, float, int | None, int | None, str]:
    """(status, similarity, start, end, note) for one quote in one text."""
    if not text.strip():
        return "not checkable", float("nan"), None, None, "no extractable text"
    frags = [f for f in ELLIPSIS.split(quote.strip().strip('"').strip("'")) if len(f.strip()) >= 8] or [quote.strip()]
    statuses: list[str] = []
    sims: list[float] = []
    starts: list[int | None] = []
    ends: list[int | None] = []
    ntext = dtext = stext = None
    for f in frags:
        i = text.find(f)
        if i >= 0:
            statuses.append("exact")
            sims.append(1.0)
            starts.append(i)
            ends.append(i + len(f))
            continue
        if ntext is None:
            ntext = norm(text)
        nf = norm(f)
        j = ntext.find(nf)
        if j >= 0:
            statuses.append("normalised")
            sims.append(1.0)
            starts.append(j)
            ends.append(j + len(nf))
            continue
        if dtext is None:
            dtext = norm(HYPHEN_BREAK.sub(r"\1\2", text))
        j = dtext.find(nf)
        if j >= 0:
            statuses.append("normalised")
            sims.append(1.0)
            starts.append(None)
            ends.append(None)
            continue
        if CJK.search(f):
            if stext is None:
                stext = re.sub(r"\s+", "", dtext)
            sf = re.sub(r"\s+", "", nf)
            if sf and stext.find(sf) >= 0:
                statuses.append("normalised")
                sims.append(1.0)
                starts.append(None)
                ends.append(None)
                continue
        from rapidfuzz import fuzz

        al = fuzz.partial_ratio_alignment(nf, ntext, score_cutoff=0)
        sim = (al.score if al else 0.0) / 100
        statuses.append("fuzzy" if sim >= 0.85 else "mismatch")
        sims.append(sim)
        starts.append(al.dest_start if al else None)
        ends.append(al.dest_end if al else None)
    order = ["exact", "normalised", "fuzzy", "mismatch"]
    worst = max(statuses, key=order.index)
    note = "" if worst in ("exact", "normalised") else f"{len(frags)} fragment(s); offsets in the normalised text"
    if worst in ("normalised",):
        note = (
            "offsets in the normalised text (case, whitespace, quote marks folded)"
            if None not in starts
            else "found after joining words hyphenated across line breaks or, in Chinese or Japanese text, removing whitespace (no offsets)"
        )
    return worst, min(sims), starts[0], ends[-1] if ends else None, note


def check(row: dict) -> dict:
    """The quote check of one evidence row against its source's text."""
    quote = row["quote"]
    out = dict(
        evidence_id=row["evidence_id"],
        source_id=row["source_id"],
        text_basis="none",
        status="not checkable",
        similarity=float("nan"),
        char_start=None,
        char_end=None,
        note="",
    )
    if MARKED.match(quote):
        out.update(status="not a verbatim quote", note="the quote field opens with a bracketed note: " + MARKED.match(quote).group(0).strip())  # type: ignore[union-attr]
        return out
    texts = []
    if row.get("archive_path"):
        kind = (
            "evkit capture"
            if "/captures/" in row["archive_path"]
            else "Wayback copy"
            if "wayback" in row["archive_path"]
            else "corpus payload"
            if row["archive_path"].startswith("raw/filings/")
            else "live capture"
        )
        texts.append((f"archived source ({kind})", source_text(row["source_id"], row["archive_path"])))
    if row.get("excerpt"):
        texts.append(("research agent's saved excerpt", (ROOT / row["excerpt"]).read_text(errors="replace")))
    best = None
    for basis, text in texts:
        res = find(quote, text)
        if best is None or ["exact", "normalised", "fuzzy", "mismatch", "not checkable"].index(res[0]) < [
            "exact",
            "normalised",
            "fuzzy",
            "mismatch",
            "not checkable",
        ].index(best[1][0]):
            best = (basis, res)
    if best is None:
        out["note"] = "no archived text for this source" + (f" ({row.get('access_status')})" if row.get("access_status") else "")
        return out
    basis, (status, sim, a, b, note) = best
    out.update(text_basis=basis, status=status, similarity=sim, char_start=a, char_end=b, note=note)
    return out


def main() -> None:
    """Check every evidence quote against its archived source and write build/quote_checks.csv."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    E = pd.read_csv(ROOT / "evidence" / "tables" / "evidence.csv", dtype=str, keep_default_na=False)
    E = E[E.quote.str.strip() != ""]
    man = ROOT / "raw" / "manifests" / "sources.csv"
    A = pd.read_csv(man, dtype=str, keep_default_na=False).set_index("source_id") if man.exists() else pd.DataFrame()
    cman = ROOT / "raw" / "manifests" / "captures.csv"
    C = pd.read_csv(cman, dtype=str, keep_default_na=False).set_index("capture_id") if cman.exists() else pd.DataFrame()
    C = C[~C.index.duplicated()]  # one capture filed under two sources (a URL and its redirect): the same payload, read once
    from pipeline.corpus.lookup import docs

    corpus = docs()
    excerpts: dict[str, str] = {}
    for p in (ROOT / "raw" / "legacy" / "research_excerpts").glob("**/*.txt"):
        excerpts.setdefault(p.stem, str(p.relative_to(ROOT)))
    rows = []
    for r in E.itertuples():
        lf = json.loads(r.legacy_fields)
        cand = lf.get("cand_id", "")
        cid = lf.get("capture_id", "")
        csha = lf.get("corpus_sha256", "")
        if csha and csha in corpus:  # the corpus payload its quote was read from, and only that (FIX-082)
            archive_path, access_status = corpus[csha].path, f"ok (corpus: {corpus[csha].manifest})"
        elif cid:  # the capture its quote was read from, and only that (FIX-039)
            archive_path = C.loc[cid, "archive_path"] if cid in C.index else ""
            access_status = C.loc[cid, "access_status"] if cid in C.index else f"evkit capture {cid} not in raw/manifests/captures.csv"
        else:
            archive_path = A.loc[r.source_id, "archive_path"] if r.source_id in A.index else ""
            access_status = A.loc[r.source_id, "access_status"] if r.source_id in A.index else ""
        rows.append(
            dict(
                evidence_id=r.evidence_id,
                source_id=r.source_id,
                quote=r.quote,
                archive_path=archive_path,
                access_status=access_status,
                excerpt=excerpts.get(cand, "") if cand else "",
            )
        )
    # extract texts once per source in the main process' workers, then match
    with ProcessPoolExecutor(args.workers) as ex:
        res = list(ex.map(check, rows, chunksize=8))
    Q = pd.DataFrame(res)
    (ROOT / "build").mkdir(exist_ok=True)
    Q.to_csv(ROOT / "build" / "quote_checks.csv", index=False)
    print(len(Q), "quotes checked:", Q.status.value_counts().to_dict())
    print(Q.groupby("text_basis").status.value_counts().unstack(fill_value=0).to_string())


if __name__ == "__main__":
    main()
