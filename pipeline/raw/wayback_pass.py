"""Second Wayback pass over the archived sources, using the CDX API (the availability API misses most URLs with a query string).

For every source whose fetch.json has no Wayback snapshot: ask CDX for the latest capture with HTTP status 200 and record its URL.
For every source whose live fetch failed (blocked, not found, unreachable, paywalled, HTTP error) and that has no Wayback copy yet:
also archive that capture's original bytes (`id_` mode) as wayback.<ext> with a WARC, and mark the source "archived copy from the
Wayback Machine". Payloads already stored are never touched; fetch.json gains the new fields (written atomically). Nothing is
submitted to the archive. A source whose CDX lookup already succeeded is not looked up again; a failed lookup is retried, and so is a
failed copy (straight from the capture already found; the reason it failed is kept in fetch.json as wayback_copy). A lookup refused
with HTTP 429 or 503 backs off (1, 2, 4 minutes) and retries; HTTP 429 on a copy, or on a lookup's last try, stops the pass (the
archive answers 429 when it has flagged the address as a robot, and asking again prolongs the block). Sources not yet reached are
left as they were for a later run.
--shard K/N takes every N-th source from the K-th, so that N processes can share the work (each with its own request gap).

Usage: python -m pipeline.raw.wayback_pass [--workers 1] [--gap 6] [--copy-gap 6] [--shard 0/3]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests

from .fetch_sources import UA, WAYBACK_GAP, _ext, _get, _now, _throttle, _warc

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "raw" / "sources"


GAP = {"cdx": WAYBACK_GAP, "copy": WAYBACK_GAP}
STOP = threading.Event()        # set when the archive keeps answering HTTP 429


def cdx_latest(url: str) -> dict:
    """Latest capture with status 200; on a refused connection or HTTP 429 back off (1, 2, 4 minutes) and retry."""
    for attempt in range(4):
        _throttle("cdx.archive.org", GAP["cdx"])
        try:
            r = requests.get("https://web.archive.org/cdx/search/cdx", params={"url": url, "output": "json", "filter": "statuscode:200", "limit": "-1",
                                                                              "fl": "timestamp,original,mimetype"}, headers={"User-Agent": UA}, timeout=60)
            if r.status_code in (429, 503):
                raise requests.ConnectionError(f"HTTP {r.status_code}")
            rows = r.json() if r.status_code == 200 and r.text.strip() else []
            break
        except (requests.RequestException, ValueError) as e:
            if attempt == 3:
                if str(e) == "HTTP 429":
                    STOP.set()
                return {"cdx_lookup": f"failed: {e if str(e).startswith('HTTP') else type(e).__name__}"}
            time.sleep(60 * 2 ** attempt)
    if len(rows) < 2:
        return {"cdx_lookup": "ok, no capture with status 200"}
    ts, original, mime = rows[-1]
    return {"cdx_lookup": "ok", "wayback_url": f"http://web.archive.org/web/{ts}/{original}", "wayback_timestamp": ts, "wayback_mime": mime}


def _write(meta_path: Path, m: dict) -> None:
    tmp = meta_path.with_name(meta_path.name + ".tmp")
    tmp.write_text(json.dumps(m, indent=1, ensure_ascii=False))
    os.replace(tmp, meta_path)


def copy_capture(m: dict, d: Path) -> str:
    """Archive the capture's original bytes (`id_` mode). A refused connection, HTTP 503 or a dropped transfer is retried once after two
    minutes; HTTP 429 stops the pass."""
    ts = m["wayback_timestamp"]
    snap = m["wayback_url"].replace(f"/web/{ts}/", f"/web/{ts}id_/")
    for attempt in range(2):
        _throttle("web.archive.org", GAP["copy"])
        wr, body, err = _get(snap)
        if wr is not None and wr.status_code == 200 and body and not err:
            name = "wayback" + _ext(wr.headers.get("Content-Type", ""), m["url"])
            (d / name).write_bytes(body)
            _warc(d / "wayback.warc.gz", wr, body)
            m.update(wayback_payload=f"raw/sources/{m['source_id']}/{name}", wayback_sha256=hashlib.sha256(body).hexdigest(), wayback_bytes=len(body),
                     wayback_retrieved_at=_now(), wayback_copy="ok", access_status=f"archived copy from the Wayback Machine (live: {m['access_status']})")
            return "copy archived"
        why = err or (f"HTTP {wr.status_code}" if wr is not None else "no response")
        if wr is not None and wr.status_code == 429:
            STOP.set()
            break
        if not (wr is None or wr.status_code == 503 or err.startswith("stream-error")):
            break
        if attempt == 0:
            time.sleep(120)
    m["wayback_copy"] = f"failed: {why}"
    return f"snapshot recorded; copy failed ({why})"


def one(meta_path: Path) -> str:
    """Look up (and if needed request) an archived copy for one source's fetch record; return what happened."""
    if STOP.is_set():
        return "not reached (the archive answered HTTP 429)"
    m = json.loads(meta_path.read_text())
    live_ok = str(m.get("access_status", "")).startswith("ok")
    if m.get("wayback_url") and (live_ok or m.get("wayback_payload")):
        return "unchanged"
    if str(m.get("cdx_lookup", "")).startswith("ok") and not m.get("wayback_url"):
        return "unchanged"                      # looked up before: no capture with status 200
    if not (m.get("wayback_url") and (m.get("cdx_lookup") == "ok" or str(m.get("wayback_status")) == "200")):
        found = cdx_latest(m["url"])            # not looked up yet, the lookup failed, or the capture found before is not a 200
        if found.get("wayback_url") and m.get("wayback_url") and found["wayback_url"] != m["wayback_url"]:
            m["wayback_url_replaced"] = m["wayback_url"]
        m.update(found)
        if not found.get("wayback_url"):
            _write(meta_path, m)
            return "no capture" if found["cdx_lookup"].startswith("ok") else found["cdx_lookup"]
    outcome = "snapshot recorded"
    if not live_ok and not m.get("wayback_payload"):
        outcome = copy_capture(m, meta_path.parent)
    _write(meta_path, m)
    return outcome


def main() -> None:
    """Run the Wayback pass over one shard of the sources, in parallel, with the request gaps given."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--gap", type=float, default=WAYBACK_GAP, help="seconds between CDX requests")
    ap.add_argument("--copy-gap", type=float, default=WAYBACK_GAP, help="seconds between copy requests")
    ap.add_argument("--shard", default="0/1", help="K/N: every N-th source from the K-th")
    args = ap.parse_args()
    GAP["cdx"], GAP["copy"] = args.gap, args.copy_gap
    first, every = (int(x) for x in args.shard.split("/"))
    metas = sorted(RAW.glob("*/fetch.json"))[first::every]
    counts: dict[str, int] = {}
    with ThreadPoolExecutor(args.workers) as ex:
        futs = [ex.submit(one, p) for p in metas]
        for i, f in enumerate(as_completed(futs), 1):
            try:
                k = f.result().split(";")[0]
            except Exception as e:      # keep going; a crash is counted and the source left as it was
                k = f"crashed: {type(e).__name__}"
            counts[k] = counts.get(k, 0) + 1
            if i % 100 == 0:
                print(f"{_now()} {i}/{len(metas)} {counts}", flush=True)
    print(f"{_now()} finished {counts}", flush=True)


if __name__ == "__main__":
    main()
