"""Submit the cited sources that have no Wayback capture to the Internet Archive's Save Page Now.

Outward-facing: it asks the archive to capture public pages. The owner's phase-7 decision 4 (docs/phase7/READINGS.md) allows it
only once the archive serves this machine again, after the Wayback copy pass, at one request a minute at most, stopping at the
first refusal; the archive refused the copy pass (HTTP 429), so the script was not run then.

Which sources: every raw/sources/<id>/fetch.json whose Wayback lookup found no capture with HTTP status 200 (cdx_lookup "ok, no
capture ...") or whose lookup failed, and that this script has not submitted before. Each submission is a GET of
https://web.archive.org/save/<url>; its outcome is appended to raw/manifests/save_page_now.csv (source id, URL, time, HTTP status,
the capture's address when the archive gives one). HTTP 429 or 403 is a refusal: the script records it and stops. Nothing in
raw/sources is changed; a later `python -m pipeline.raw.wayback_pass` records the new captures.

Usage: python -m pipeline.raw.save_page_now [--dry-run] [--gap 60] [--limit N]
"""
from __future__ import annotations

import argparse
import csv
import json
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ROOT / "raw" / "sources"
LOG = ROOT / "raw" / "manifests" / "save_page_now.csv"
COLUMNS = ["source_id", "url", "submitted_at", "http_status", "capture_url", "note"]
REFUSAL = (403, 429)
MIN_GAP = 60.0           # seconds between requests: decision 4's "one request per minute at most"


def candidates(sources: Path = SOURCES, log: Path = LOG) -> list[tuple[str, str]]:
    """(source id, url) of every source with no Wayback capture on record and no submission logged before."""
    done = set()
    if log.exists():
        with open(log, newline="") as fh:
            done = {r["source_id"] for r in csv.DictReader(fh)}
    out = []
    for f in sorted(sources.glob("*/fetch.json")):
        m = json.loads(f.read_text())
        lookup = str(m.get("cdx_lookup", ""))
        if m.get("wayback_url") or not (lookup.startswith("ok, no capture") or lookup.startswith("failed")):
            continue
        if m.get("source_id", f.parent.name) not in done and m.get("url"):
            out.append((m.get("source_id", f.parent.name), m["url"]))
    return out


def submit(url: str) -> tuple[int, str, str]:
    """One Save Page Now request: (HTTP status, the capture's address if given, a note)."""
    import requests

    from .fetch_sources import UA
    try:
        r = requests.get("https://web.archive.org/save/" + url, headers={"User-Agent": UA}, timeout=120, allow_redirects=False)
    except requests.RequestException as e:
        return 0, "", type(e).__name__
    loc = r.headers.get("Content-Location") or r.headers.get("Location") or ""
    if loc.startswith("/web/"):
        loc = "https://web.archive.org" + loc
    return r.status_code, loc, ""


def run(items: list[tuple[str, str]], gap: float, log: Path = LOG, send: Callable[[str], tuple[int, str, str]] = submit,
        sleep: Callable[[float], Any] = time.sleep) -> dict[str, int]:
    """Submit each (id, URL) to Save Page Now, spaced by at least MIN_GAP seconds, logging each result; return counts by outcome."""
    gap = max(gap, MIN_GAP)
    new = not log.exists()
    counts: dict[str, int] = {}
    with open(log, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        if new:
            w.writeheader()
        for i, (sid, url) in enumerate(items):
            if i:
                sleep(gap)
            status, capture, note = send(url)
            refused = status in REFUSAL
            w.writerow(dict(source_id=sid, url=url, submitted_at=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), http_status=status,
                            capture_url=capture, note=("refused: stopped here" if refused else note)))
            fh.flush()
            counts[str(status)] = counts.get(str(status), 0) + 1
            if refused:
                break
    return counts


def main() -> None:
    """Command line: submit the candidate URLs (or list them with --dry-run)."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="list what would be submitted; send nothing")
    ap.add_argument("--gap", type=float, default=MIN_GAP, help=f"seconds between requests (at least {MIN_GAP:g})")
    ap.add_argument("--limit", type=int, default=0, help="submit at most this many (0: all)")
    a = ap.parse_args()
    items = candidates()
    if a.limit:
        items = items[:a.limit]
    print(f"{len(items)} sources with no Wayback capture and no submission logged")
    if a.dry_run:
        for sid, url in items[:20]:
            print(" ", sid, url)
        return
    print(run(items, a.gap))


if __name__ == "__main__":
    main()
