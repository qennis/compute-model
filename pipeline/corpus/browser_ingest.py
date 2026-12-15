"""File the transcripts a browser session saved (docs/data_requests/TRANSCRIPTS_INSTRUCTIONS.md) into the raw layer.

Reads ~/Projects/MATCH_transcripts/<firm_id>/<fiscal_label>__<source>.<ext> (HTML, PDF, text; audio is left to
pipeline.corpus.transcribe), copies each file unchanged to raw/filings/west/<firm_id>/browser/<file name>, extracts its text
with the West pull's extractor, and writes one row per file to raw/manifests/transcripts_browser.csv (committed): hash, size,
the file's modification time as the retrieval time (the session saved it then), and the session's own record of the source URL,
status and notes from transcripts_pulled_west.csv where it has one. A file modified in the last 5 minutes is skipped (the session
may still be writing it). The source folder is never changed; a file already filed with the same hash is skipped, and a changed
file of the same name is filed again under a name carrying its hash (the raw layer only grows).

Run: PYTHONPATH=. nice -n 15 <a python with the browser-ingest extras> -m pipeline.corpus.browser_ingest
"""

from __future__ import annotations

import csv
import datetime
import hashlib
import os
import shutil
import sys
import time
from pathlib import Path

from pipeline.corpus.transcribe import AUDIO_EXT, INBOX, PULLED_CSV, parse_name
from pipeline.corpus.west_common import extract_text

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "raw" / "filings" / "west"
MANIFEST = ROOT / "raw" / "manifests" / "transcripts_browser.csv"
COLS = [
    "path",
    "sha256",
    "size",
    "retrieved_utc",
    "firm_id",
    "fiscal_label",
    "source_name",
    "content_type",
    "source_url",
    "status",
    "session_notes",
    "text_path",
    "text_chars",
    "inbox_file",
]
CTYPE = {".html": "text/html", ".htm": "text/html", ".pdf": "application/pdf", ".txt": "text/plain", ".md": "text/plain"}
SETTLE_S = 300


def session_record() -> dict[tuple[str, str], dict]:
    """The source-URL records of transcripts_pulled_west.csv, keyed by (firm_id, saved file name)."""
    if not PULLED_CSV.exists():
        return {}
    out = {}
    with open(PULLED_CSV, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            for name in (r.get("saved_as") or "").split(";"):  # a row may list several files, ";"-separated
                if name.strip():
                    out[(r["firm_id"], name.strip().split("/")[-1])] = r
    return out


def main() -> int:
    """File every new saved transcript in the inbox into the raw layer and its manifest; returns 0."""
    rows = []
    if MANIFEST.exists():
        with open(MANIFEST, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    have = {r["sha256"] for r in rows}
    rec = session_record()
    now = time.time()
    added = 0
    for src in sorted(p for p in INBOX.glob("*/*") if p.is_file()):
        ext = src.suffix.lower()
        if ext in AUDIO_EXT or ext == ".csv" or src.name.startswith(".") or now - src.stat().st_mtime < SETTLE_S:
            continue
        data = src.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        if sha in have:
            continue
        firm, label = parse_name(src)
        dst = OUT / firm / "browser" / src.name
        if dst.exists():
            dst = dst.with_name(f"{dst.stem}__{sha[:12]}{dst.suffix}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        ct = CTYPE.get(ext, "application/octet-stream")
        text_path, chars = extract_text(firm, sha, data, ct, src.name)
        r = rec.get((firm, src.name), {})
        rows.append(
            {
                "path": str(dst.relative_to(ROOT)),
                "sha256": sha,
                "size": len(data),
                "retrieved_utc": datetime.datetime.fromtimestamp(src.stat().st_mtime, datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "firm_id": firm,
                "fiscal_label": label,
                "source_name": src.stem.split("__", 1)[1] if "__" in src.stem else "",
                "content_type": ct,
                "source_url": r.get("source_url", ""),
                "status": r.get("status", ""),
                "session_notes": r.get("notes", ""),
                "text_path": text_path,
                "text_chars": chars,
                "inbox_file": str(src),
            }
        )
        have.add(sha)
        added += 1
    tmp = MANIFEST.with_suffix(".csv.part")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS, quoting=csv.QUOTE_ALL, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, MANIFEST)
    print(f"filed {added} new file(s); {len(rows)} in the manifest")
    return 0


if __name__ == "__main__":
    sys.exit(main())
