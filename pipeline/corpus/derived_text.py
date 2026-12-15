"""Derived text of corpus PDFs whose embedded text pypdf cannot read: a plain-text payload made from the stored PDF by a
named tool, kept beside it in the gitignored raw layer and listed in raw/manifests/derived_text.csv, so a claim can quote it by its
own `corpus_sha256` (pipeline.evidence.ingest; the quote check reads a .txt payload as text), as a Whisper transcript is quoted
instead of its audio (pipeline.corpus.transcribe).

Methods:
- `pdftotext-layout`: poppler's pdftotext -layout. For PDFs whose text layer is sound but which pypdf extracts as scrambled columns.
- `vision-ocr`: OCR by macOS's Vision framework (pipeline/corpus/ocr_vision.swift; accurate, language correction off, the page
  rendered at 3x). For PDFs whose font map is broken (pypdf and pdftotext return shifted code points) but which render correctly.
  OCR errors are kept as recognised: a quote is the derived text's, and the claim's notes must say it is OCR.

The derived payload is raw/filings/<kind>/derived/<source stem>__<method>__<source sha16>.txt (form feeds between pages); its row
records the source's path and SHA-256 (the source is never changed), the method and tool version, and the payload's SHA-256. The
same text, gzipped, goes to build/corpus_text/derived/<sha256>.txt.gz for the corpus index.

Run:  PYTHONPATH=. nice -n 10 <py> -m pipeline.corpus.derived_text [--only <source stem>]
"""

from __future__ import annotations

import argparse
import csv
import gzip
import platform
import subprocess
import sys
from datetime import UTC, datetime

from pipeline.corpus.lookup import ROOT, file_sha256

MANIFEST = ROOT / "raw" / "manifests" / "derived_text.csv"
TEXT = ROOT / "build" / "corpus_text" / "derived"
OCR = ROOT / "pipeline" / "corpus" / "ocr_vision.swift"
FIELDS = [
    "path",
    "sha256",
    "size",
    "source_path",
    "source_sha256",
    "source_manifest",
    "method",
    "tool",
    "languages",
    "pages",
    "title",
    "doc_type",
    "language",
    "year",
    "chars",
    "made_utc",
    "note",
]
# The PDFs pypdf cannot read (raw/manifests/papers.csv and theses.csv text_quality; evidence/provenance/hillclimb/readings/
# PAP.md, PAP2.md).
TARGETS = [
    dict(
        source_path="raw/filings/papers/10.1117_12.2087112.pdf",
        source_manifest="papers",
        method="pdftotext-layout",
        languages="",
        title="Immersion & dry scanner extensions for sub-10nm production nodes (Weichselbaum et al., ASML; SPIE; doi:10.1117/12.2087112)",
        doc_type="paper",
        language="en",
        note="pypdf extracts scrambled two-column fragments (PAP.md); pdftotext -layout reads the text layer in order.",
    ),
    dict(
        source_path="raw/filings/theses/sjtu2011_zhou_shanhong_spares_inventory.pdf",
        source_manifest="theses",
        method="vision-ocr",
        languages="zh-Hans,en-US",
        title="周善洪, SJTU 2011 (MEng), spares inventory at 'A公司' (THS.md)",
        doc_type="thesis",
        language="zh",
        note="Broken font map in pypdf and pdftotext (THS.md); OCR of the rendered pages, recognition errors kept.",
    ),
    dict(
        source_path="raw/filings/theses/seu2024_xu_enhao_ion_etcher_prognostics.pdf",
        source_manifest="theses",
        method="pdftotext-layout",
        languages="",
        title="胥恩浩, SEU 2024, ion-etcher prognostics (THS.md)",
        doc_type="thesis",
        language="zh",
        note="pypdf returns garbled text (font map); pdftotext reads it (THS.md). No fab data: provenance only.",
    ),
]


def _tool(method: str) -> str:
    if method == "pdftotext-layout":
        r = subprocess.run(["pdftotext", "-v"], capture_output=True, text=True)
        return (r.stderr or r.stdout).splitlines()[0].strip()
    return f"Vision (macOS {platform.mac_ver()[0]}), {OCR.relative_to(ROOT)}"


def derive(t: dict) -> str:
    """The derived text of one target: pdftotext -layout, or the OCR script for scanned PDFs."""
    src = ROOT / t["source_path"]
    if t["method"] == "pdftotext-layout":
        r = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(src), "-"], capture_output=True, text=True, check=True)
        return r.stdout
    r = subprocess.run(["swift", str(OCR), str(src), t["languages"], "3"], capture_output=True, text=True, check=True)
    return r.stdout


def _rows() -> list[dict]:
    if not MANIFEST.exists():
        return []
    with open(MANIFEST, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main(argv: list[str] | None = None) -> int:
    """Make the derived-text payloads for TARGETS that do not have one yet."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--only", default="", help="a source file stem")
    a = ap.parse_args(argv)
    rows = {r["source_sha256"] + r["method"]: r for r in _rows()}
    for t in TARGETS:
        src = ROOT / t["source_path"]
        if a.only and src.stem != a.only:
            continue
        if not src.exists():
            print("missing source:", t["source_path"], file=sys.stderr)
            continue
        ssha = file_sha256(src)
        if ssha + t["method"] in rows:
            print("have", src.name)
            continue
        text = derive(t)
        out = src.parent / "derived" / f"{src.stem}__{t['method']}__{ssha[:16]}.txt"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        sha = file_sha256(out)
        TEXT.mkdir(parents=True, exist_ok=True)
        with gzip.open(TEXT / f"{sha}.txt.gz", "wt", encoding="utf-8") as f:
            f.write(text)
        rows[ssha + t["method"]] = dict(
            path=str(out.relative_to(ROOT)),
            sha256=sha,
            size=out.stat().st_size,
            source_path=t["source_path"],
            source_sha256=ssha,
            source_manifest=t["source_manifest"],
            method=t["method"],
            tool=_tool(t["method"]),
            languages=t["languages"],
            pages=text.count("\f") + 1,
            title=t["title"],
            doc_type=t["doc_type"],
            language=t["language"],
            year=next((r.get("year", "") for r in _manifest(t["source_manifest"]) if r["sha256"] == ssha), ""),
            chars=len(text),
            made_utc=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            note=t["note"],
        )
        print("derived", out.name, len(text), "chars")
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    with open(MANIFEST, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(sorted(rows.values(), key=lambda r: r["path"]))
    return 0


def _manifest(name: str) -> list[dict]:
    p = ROOT / "raw" / "manifests" / f"{name}.csv"
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


if __name__ == "__main__":
    sys.exit(main())
