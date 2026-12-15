"""The corpus's documents by payload hash: one record per raw file, from the committed corpus manifests.

The corpus pull (evidence/provenance/hillclimb/briefs/CORPUS_COMMON.md) stores firm filings, call transcripts and IR records under
raw/filings/ with a row per file in raw/manifests/{filings_west,filings_cn,transcripts_browser,transcripts_audio}.csv; licensed
papers the owner supplied (IEEE/SPIE PDFs) are under raw/filings/papers/, listed in raw/manifests/papers.csv (doc_type "paper");
Chinese master's theses fetched by hand (CNKI/Wanfang) under raw/filings/theses/, listed in raw/manifests/theses.csv (doc_type
"thesis", pipeline.corpus.theses); text derived from PDFs pypdf cannot read, raw/manifests/derived_text.csv
(pipeline.corpus.derived_text); pages saved as text during research, where no evkit capture exists (raw/filings/saved_pages/,
listed in raw/manifests/saved_pages.csv; `capture_kind` records honestly what the file is: a helper's text extract of the page as
served, a re-tabulated API response, or a WebFetch summary / WebSearch snippet, which is not the page's text and caps its claims).
This module reads those rows into one shape, keyed by the payload's SHA-256, for the corpus index (pipeline.corpus.index) and for evidence
ingest's corpus mode (pipeline.evidence.ingest, `corpus_sha256`): a claim read from a corpus document cites the stored payload by
its hash instead of fetching the URL again.

For a machine transcript (transcripts_audio) the payload is the transcript JSON (raw/filings/west/<firm>/transcribed/...), since
the audio is deleted once the transcript passes its checks; its record says so (kind "machine transcript").
"""

from __future__ import annotations

import csv
import hashlib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAN = ROOT / "raw" / "manifests"
CN_TEXT = ROOT / "build" / "corpus_text" / "cn"


@dataclass(frozen=True)
class Doc:
    """One corpus document: its payload, source and where its extracted text is."""

    sha256: str
    path: str  # the stored payload, relative to the repo root
    url: str
    firm_id: str
    doc_type: str
    period: str  # as the source labels it (fiscal label, period string or date)
    date: str  # filing / publication / retrieval date, best available
    language: str
    title: str
    text_path: str  # extracted text (build/corpus_text/..., gzip), "" if none
    manifest: str
    kind: str  # "filing", "browser transcript", "machine transcript"


def _rows(name: str) -> list[dict]:
    p = MAN / f"{name}.csv"
    if not p.exists():
        return []
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _cn_text(firm: str, sha: str) -> str:
    p = CN_TEXT / firm / f"{sha}.txt.gz"
    return str(p.relative_to(ROOT)) if p.exists() else ""


def docs() -> dict[str, Doc]:
    """Every corpus document by payload SHA-256, from the committed manifests."""
    out: dict[str, Doc] = {}
    for r in _rows("filings_west"):
        out.setdefault(
            r["sha256"],
            Doc(
                r["sha256"],
                r["path"],
                r.get("final_url") or r["url"],
                r["firm_id"],
                r.get("doc_class") or r.get("doc_type", ""),
                r.get("period", ""),
                r.get("filing_date") or r.get("retrieved_utc", "")[:10],
                r.get("language", ""),
                r.get("title", ""),
                r.get("text_path", ""),
                "filings_west",
                "filing",
            ),
        )
    for r in _rows("filings_cn"):
        out.setdefault(
            r["sha256"],
            Doc(
                r["sha256"],
                r["path"],
                r.get("final_url") or r["url"],
                r["firm_id"],
                r.get("doc_type", ""),
                r.get("period", ""),
                r.get("pub_date") or r.get("retrieved_utc", "")[:10],
                r.get("language", "zh"),
                r.get("title", ""),
                _cn_text(r["firm_id"], r["sha256"]),
                "filings_cn",
                "filing",
            ),
        )
    for r in _rows("transcripts_browser"):
        out.setdefault(
            r["sha256"],
            Doc(
                r["sha256"],
                r["path"],
                r.get("source_url", ""),
                r["firm_id"],
                f"call ({r.get('status') or 'browser'})",
                r.get("fiscal_label", ""),
                r.get("retrieved_utc", "")[:10],
                "",
                r.get("source_name", ""),
                r.get("text_path", ""),
                "transcripts_browser",
                "browser transcript",
            ),
        )
    for r in _rows("transcripts_audio"):
        if not r.get("transcript_path"):
            continue
        sha = r["transcript_sha256"]
        text = ROOT / "build" / "corpus_text" / "west" / r["firm_id"] / f"{r['audio_sha256'][:16]}.txt.gz"
        out.setdefault(
            sha,
            Doc(
                sha,
                r["transcript_path"],
                r.get("source_url", ""),
                r["firm_id"],
                "call (machine transcript)",
                r.get("fiscal_label", ""),
                r.get("transcribed_at", "")[:10],
                r.get("language", ""),
                f"Whisper transcript of {Path(r['audio_path']).name}",
                str(text.relative_to(ROOT)) if text.exists() else "",
                "transcripts_audio",
                "machine transcript",
            ),
        )
    for r in _rows("papers"):  # licensed papers the owner supplied (pipeline.corpus.papers)
        out.setdefault(
            r["sha256"],
            Doc(
                r["sha256"],
                r["path"],
                r.get("url", ""),
                r.get("firm_id") or "papers",
                "paper",
                r.get("year", ""),
                r.get("year", ""),
                "en",
                f"{r.get('title', '')} ({r.get('venue', '')}, {r.get('year', '')}; doi:{r.get('doi', '')}; {r.get('companies', '')})",
                r.get("text_path", ""),
                "papers",
                "paper",
            ),
        )
    for r in _rows("theses"):  # Chinese master's theses fetched by hand (pipeline.corpus.theses)
        out.setdefault(
            r["sha256"],
            Doc(
                r["sha256"],
                r["path"],
                r.get("url", ""),
                "theses",
                "thesis",
                r.get("year", ""),
                r.get("year", ""),
                "zh",
                f"{r.get('title', '')} ({r.get('author', '')}, {r.get('school', '')} {r.get('year', '')}, "
                f"{r.get('degree', '')}; about: {r.get('subject_firm_as_stated', '')})",
                r.get("text_path", ""),
                "theses",
                "thesis",
            ),
        )
    for r in _rows("derived_text"):  # text derived from a PDF pypdf cannot read (pipeline.corpus.derived_text)
        text = ROOT / "build" / "corpus_text" / "derived" / f"{r['sha256']}.txt.gz"
        out.setdefault(
            r["sha256"],
            Doc(
                r["sha256"],
                r["path"],
                "",
                r.get("source_manifest", ""),
                f"{r['doc_type']} ({r['method']})",
                r.get("year", ""),
                r.get("year", ""),
                r.get("language", ""),
                f"{r['title']}; derived by {r['method']} from {r['source_path']} (sha256 {r['source_sha256'][:16]})",
                str(text.relative_to(ROOT)) if text.exists() else "",
                "derived_text",
                "derived text",
            ),
        )
    for r in _rows("saved_pages"):  # pages saved as text during research; `capture_kind` says how
        out.setdefault(
            r["sha256"],
            Doc(
                r["sha256"],
                r["path"],
                r.get("url", ""),
                r.get("collection", "saved_pages"),
                f"saved page ({r['capture_kind']})",
                "",
                r.get("fetched", "")[:10],
                r.get("language", ""),
                r.get("title", ""),
                "",
                "saved_pages",
                r["capture_kind"],
            ),
        )
    return out


def file_sha256(path: Path) -> str:
    """SHA-256 hex digest of a file, read in 1 MiB chunks."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def body_sha256(path: Path) -> str:
    """The hash the corpus manifests record: of the payload as served. The West pull stores large bodies gzip-compressed
    (`.gz`, its manifest's stored_size), so a gzip file is hashed decompressed; anything else as stored."""
    if path.suffix == ".gz":
        import gzip

        h = hashlib.sha256()
        with gzip.open(path, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""):
                h.update(b)
        return h.hexdigest()
    return file_sha256(path)
