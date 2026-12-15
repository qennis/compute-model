"""Aggregate the per-source fetch records (raw/sources/<id>/fetch.json) into raw/manifests/sources.csv (committed).

One row per URL source: the live fetch (status, final URL, content type, size, SHA-256, payload and WARC paths, UTC time), the
closest Wayback snapshot, and, where the live page could not be archived, the Wayback copy that was archived instead.
`archive_path`/`sha256` point at what the quote check reads (the live payload, else the Wayback copy).
Sources never attempted (title-only, local) are not listed here; their status is in the sources table.

Later captures of a source (evkit, FIX-039: raw/sources/<id>/captures/<C-id>/, the first capture untouched) are listed in
raw/manifests/captures.csv, one row per capture with the SHA-256 of its payload and of its WARC. That manifest is merged, not
rebuilt: rows for captures present here are recomputed from their files, rows for captures not present here are kept.

Usage: python -m pipeline.raw.manifest
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COLUMNS = ["source_id", "url", "retrieved_at", "http_status", "final_url", "content_type", "bytes", "sha256", "archive_path", "warc_path",
           "archive_url", "access_status", "live_payload", "live_sha256", "wayback_path", "wayback_sha256", "wayback_retrieved_at", "error"]


def write_captures(root: Path = ROOT) -> list[dict]:
    """Merge the captures in root/raw/sources/*/captures/ into root/raw/manifests/captures.csv (sorted by source and capture id)."""
    from pipeline.evkit.project import CAPTURE_COLUMNS, manifest_row
    out = root / "raw" / "manifests" / "captures.csv"
    rows: dict[tuple[str, str], dict] = {}
    if out.exists():
        with open(out, newline="") as fh:
            rows = {(r["source_id"], r["capture_id"]): r for r in csv.DictReader(fh)}
    for d in sorted((root / "raw" / "sources").glob("*/captures/C-*")):
        if (d / "capture.json").exists():
            rows[(d.parent.parent.name, d.name)] = manifest_row(root, d.parent.parent.name, d.name)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=CAPTURE_COLUMNS)
        w.writeheader()
        w.writerows(rows[k] for k in sorted(rows))
    return list(rows.values())


def main() -> None:
    """Write the raw sources' manifest from every raw/sources/*/fetch.json."""
    rows = []
    for f in sorted((ROOT / "raw" / "sources").glob("*/fetch.json")):
        m = json.loads(f.read_text())
        live, wb = m.get("payload", ""), m.get("wayback_payload", "")
        rows.append(dict(source_id=m["source_id"], url=m["url"], retrieved_at=m["retrieved_at"], http_status=m.get("http_status") or "",
                         final_url=m.get("final_url", ""), content_type=m.get("content_type", ""),
                         bytes=m.get("bytes", 0) if live else m.get("wayback_bytes", 0) if wb else 0,
                         sha256=m.get("sha256", "") if live else m.get("wayback_sha256", "") if wb else "",
                         archive_path=live or wb, warc_path=m.get("warc", "") or (str(Path(wb).with_name("wayback.warc.gz")) if wb else ""),
                         archive_url=m.get("wayback_url", ""), access_status=m.get("access_status", ""), live_payload=live,
                         live_sha256=m.get("sha256", "") if live else "", wayback_path=wb, wayback_sha256=m.get("wayback_sha256", ""),
                         wayback_retrieved_at=m.get("wayback_retrieved_at", ""), error=m.get("error", "")))
    out = ROOT / "raw" / "manifests" / "sources.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    from collections import Counter
    print(len(rows), "sources ->", out.relative_to(ROOT), Counter(r["access_status"].split(" (")[0] for r in rows))
    print(len(write_captures()), "later captures -> raw/manifests/captures.csv")


if __name__ == "__main__":
    main()
