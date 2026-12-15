"""Archive every cited source into the raw layer.

For each URL source in evidence/tables/sources.csv:
- fetch it once (GET, redirects followed, `Accept-Encoding: identity` so the stored bytes are the payload as served);
- store the payload as received in raw/sources/<source_id>/payload.<ext> and a WARC file (request and response records,
  headers as received) in raw/sources/<source_id>/capture.warc.gz;
- record URL, final URL, HTTP status, content type, size, SHA-256 and the UTC retrieval time in raw/sources/<source_id>/fetch.json;
- look up the closest existing Wayback Machine snapshot (availability API) and record its URL. Where the live fetch fails and
  a snapshot exists, archive the snapshot's original bytes (`id_` mode) instead, marked as a Wayback copy.

Nothing is submitted to the Wayback Machine (no Save Page Now): that would publish a capture (pipeline.raw.save_page_now, run
only by the owner's decision).
Paywalled, blocked or dead pages are recorded as such. The raw layer is append-only: an existing fetch.json is never
overwritten unless --retry-failed is given for a source whose previous attempt failed.

Usage: python -m pipeline.raw.fetch_sources [--workers 8] [--limit N] [--retry-failed]
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import mimetypes
import random
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import quote, urlsplit

import pandas as pd
import requests
from warcio.statusandheaders import StatusAndHeaders
from warcio.warcwriter import WARCWriter

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "raw" / "sources"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0 Safari/537.36"
HEADERS = {"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,application/pdf,application/xml;q=0.9,*/*;q=0.8",
           "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.6,ja;q=0.5", "Accept-Encoding": "identity"}
MAX_BYTES = 150 * 1024 * 1024
DOMAIN_GAP = 3.0           # seconds between requests to one host
WAYBACK_GAP = 1.5
_locks: dict[str, threading.Lock] = {}
_last: dict[str, float] = {}
_glock = threading.Lock()


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _throttle(host: str, gap: float) -> None:
    with _glock:
        lock = _locks.setdefault(host, threading.Lock())
    with lock:
        wait = _last.get(host, 0) + gap - time.time()
        if wait > 0:
            time.sleep(wait)
        _last[host] = time.time()


def _ext(content_type: str, url: str) -> str:
    ct = (content_type or "").split(";")[0].strip().lower()
    if ct == "application/pdf" or url.lower().split("?")[0].endswith(".pdf"):
        return ".pdf"
    if ct in ("text/html", "application/xhtml+xml"):
        return ".html"
    guess = mimetypes.guess_extension(ct) if ct else None
    return guess or ".bin"


def _get(url: str) -> tuple[requests.Response | None, bytes, str]:
    """GET with the payload read as served (no decoding), capped at MAX_BYTES. Returns (response, bytes, error)."""
    try:
        r = requests.get(url, headers=HEADERS, timeout=(20, 90), stream=True, allow_redirects=True)
    except requests.RequestException as e:
        return None, b"", type(e).__name__
    buf = io.BytesIO()
    try:
        for chunk in r.raw.stream(1 << 16, decode_content=False):
            buf.write(chunk)
            if buf.tell() > MAX_BYTES:
                r.close()
                return r, b"", "too-large"
    except Exception as e:      # urllib3 raises several types mid-stream
        return r, buf.getvalue(), f"stream-error: {type(e).__name__}"
    return r, buf.getvalue(), ""


def _warc(path: Path, r: requests.Response, body: bytes) -> None:
    with open(path, "wb") as fh:
        w = WARCWriter(fh, gzip=True)
        req = r.request
        req_headers = StatusAndHeaders(f"{req.method} {req.path_url} HTTP/1.1", list(req.headers.items()), is_http_request=True)
        w.write_record(w.create_warc_record(r.url, "request", http_headers=req_headers))
        reason = r.reason or ""
        resp_headers = StatusAndHeaders(f"{r.status_code} {reason}", list(r.raw.headers.items()), protocol="HTTP/1.1")
        w.write_record(w.create_warc_record(r.url, "response", payload=io.BytesIO(body), http_headers=resp_headers))


def wayback(url: str, as_of: str = "") -> dict:
    """The Wayback Machine's closest snapshot of a URL (optionally near a timestamp), as manifest fields."""
    _throttle("archive.org", WAYBACK_GAP)
    api = f"https://archive.org/wayback/available?url={quote(url, safe=':/')}" + (f"&timestamp={as_of}" if as_of else "")
    for attempt in range(3):
        try:
            j = requests.get(api, headers={"User-Agent": UA}, timeout=30).json()
            snap = (j.get("archived_snapshots") or {}).get("closest") or {}
            return {"wayback_url": snap.get("url", ""), "wayback_timestamp": snap.get("timestamp", ""), "wayback_status": snap.get("status", ""),
                    "wayback_lookup": "ok"}
        except Exception as e:      # network errors and bad JSON alike
            err = type(e).__name__
            time.sleep(3 * (attempt + 1))
    return {"wayback_url": "", "wayback_timestamp": "", "wayback_status": "", "wayback_lookup": f"failed: {err}"}


def classify(status: int | None, error: str, body: bytes, ctype: str) -> str:
    """A plain access status for one fetch from its HTTP status, error, body and content type."""
    if error == "too-large":
        return "too large (over 150 MB, not stored)"
    if error.startswith("stream-error"):
        return "incomplete (connection dropped mid-transfer)"
    if error:
        return f"unreachable ({error})"
    if status is None:
        return "unreachable"
    if status in (401, 402):
        return f"paywalled or login required (HTTP {status})"
    if status in (403, 429, 451):
        return f"blocked (HTTP {status})"
    if status == 404 or status == 410:
        return f"not found (HTTP {status})"
    if status >= 400:
        return f"HTTP error {status}"
    head = body[:4000].lower()
    if len(body) < 2000 and (b"captcha" in head or b"access denied" in head or b"enable javascript" in head):
        return "blocked (challenge page)"
    return "ok"


def fetch_one(row: dict, retry_failed: bool) -> dict:
    """Fetch one source (live, else an archived copy) into raw/sources/<id>/ and return its fetch record."""
    sid, url = row["source_id"], row["url_as_cited"] or row["url"]
    d = RAW / sid
    meta_path = d / "fetch.json"
    if meta_path.exists():
        old = json.loads(meta_path.read_text())
        if not retry_failed or old.get("access_status", "").startswith(("ok", "archived copy")):
            return old
    d.mkdir(parents=True, exist_ok=True)
    host = urlsplit(url).hostname or "?"
    _throttle(host, DOMAIN_GAP)
    started = _now()
    r, body, err = _get(url)
    status = r.status_code if r is not None else None
    ctype = r.headers.get("Content-Type", "") if r is not None else ""
    access = classify(status, err, body, ctype)
    meta = dict(source_id=sid, url=url, url_normalized=row["url"], retrieved_at=started, method="requests GET (identity encoding) + warcio",
                http_status=status, final_url=r.url if r is not None else "", redirects=[h.url for h in r.history] if r is not None else [],
                content_type=ctype, bytes=len(body), sha256=hashlib.sha256(body).hexdigest() if body else "", payload="", warc="",
                access_status=access, error=err)
    if body and r is not None and status is not None and status < 400:
        name = "payload" + _ext(ctype, r.url)
        (d / name).write_bytes(body)
        _warc(d / "capture.warc.gz", r, body)
        meta["payload"], meta["warc"] = f"raw/sources/{sid}/{name}", f"raw/sources/{sid}/capture.warc.gz"
    meta.update(wayback(url))
    if not access.startswith("ok") and meta["wayback_url"]:
        snap = meta["wayback_url"].replace(f"/web/{meta['wayback_timestamp']}/", f"/web/{meta['wayback_timestamp']}id_/")
        _throttle("web.archive.org", WAYBACK_GAP)
        wr, wbody, werr = _get(snap)
        if wr is not None and wr.status_code == 200 and wbody:
            name = "wayback" + _ext(wr.headers.get("Content-Type", ""), url)
            (d / name).write_bytes(wbody)
            _warc(d / "wayback.warc.gz", wr, wbody)
            meta.update(wayback_payload=f"raw/sources/{sid}/{name}", wayback_sha256=hashlib.sha256(wbody).hexdigest(), wayback_bytes=len(wbody),
                        wayback_retrieved_at=_now(), access_status=f"archived copy from the Wayback Machine (live: {access})")
    meta_path.write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    return meta


def main() -> None:
    """Fetch every URL source in evidence/tables/sources.csv, in parallel, and write the fetch records."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--retry-failed", action="store_true")
    args = ap.parse_args()
    S = pd.read_csv(ROOT / "evidence" / "tables" / "sources.csv", dtype=str, keep_default_na=False)
    rows = S[S.kind == "url"].to_dict("records")
    random.Random(1).shuffle(rows)          # spread hosts so the per-host gap rarely binds
    if args.limit:
        rows = rows[: args.limit]
    RAW.mkdir(parents=True, exist_ok=True)
    done = 0
    counts: dict[str, int] = {}
    with ThreadPoolExecutor(args.workers) as ex:
        futs = {ex.submit(fetch_one, r, args.retry_failed): r["source_id"] for r in rows}
        for fut in as_completed(futs):
            try:
                m = fut.result()
                key = m["access_status"].split(" (")[0]
            except Exception as e:          # keep going; the source is retried on the next run
                key = f"crashed: {type(e).__name__}"
            counts[key] = counts.get(key, 0) + 1
            done += 1
            if done % 50 == 0:
                print(f"{_now()} {done}/{len(rows)} {counts}", flush=True)
    print(f"{_now()} finished {done}/{len(rows)} {counts}", flush=True)


if __name__ == "__main__":
    main()
