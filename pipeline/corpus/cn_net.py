"""CN corpus pull: polite HTTP, the append-only payload store and the manifest.

Rules this module enforces (evidence/provenance/hillclimb/briefs/CORPUS_COMMON.md):
- one request at a time; per-host spacing (cninfo / SSE / SZSE / HKEX: one request every 3.5 s; anything else 1 s);
- the User-Agent is evkit.toml's `user_agent` field (that one field is read, nothing else);
- payloads are written once under raw/filings/cn/<firm_id>/ and never overwritten; a re-fetch with different bytes is a new file;
- every stored file gets one manifest row (raw/manifests/filings_cn.csv), appended and flushed immediately (resumable).
"""

from __future__ import annotations

import csv
import hashlib
import os
import re
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "raw" / "filings" / "cn"
MANIFEST = ROOT / "raw" / "manifests" / "filings_cn.csv"
FAILURES = ROOT / "docs" / "corpus" / "failures_cn.csv"

MANIFEST_COLS = [
    "path",
    "sha256",
    "size",
    "url",
    "final_url",
    "http_status",
    "content_type",
    "retrieved_utc",
    "firm_id",
    "doc_type",
    "period",
    "language",
    "verified_id",
    "source",
    "title",
    "pub_date",
    "doc_key",
]
FAILURE_COLS = ["firm_id", "doc_type", "period", "url", "source", "reason", "when_utc"]

SLOW_HOSTS = ("cninfo.com.cn", "sse.com.cn", "sseinfo.com", "szse.cn", "hkexnews.hk", "hkex.com.hk")
SLOW_GAP_S = 3.5
DEFAULT_GAP_S = 1.0


def user_agent() -> str:
    """The `user_agent` line of evkit.toml, read alone (no other field of that file is looked at)."""
    for line in (ROOT / "evkit.toml").read_text(encoding="utf-8").splitlines():
        m = re.match(r'\s*user_agent\s*=\s*"([^"]+)"', line)
        if m:
            return m.group(1)
    raise RuntimeError("evkit.toml has no user_agent")


def gap_for(url: str) -> float:
    """Minimum spacing in seconds between requests to the URL's host."""
    host = (urlparse(url).hostname or "").lower()
    return SLOW_GAP_S if any(host == h or host.endswith("." + h) for h in SLOW_HOSTS) else DEFAULT_GAP_S


def now_utc() -> str:
    """The current UTC time as an ISO-8601 string (seconds, Z)."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


class _Deadline:
    """A hard wall-clock limit on one request (SIGALRM, main thread). httpx's own timeouts did not fire on a connect that
    sat in SYN_SENT for 15 minutes (seen on a static.sse.com.cn CDN node)."""

    def __init__(self, seconds: int):
        self.seconds = seconds

    def _fire(self, *_):
        raise TimeoutError(f"hard deadline {self.seconds}s exceeded")

    def __enter__(self):
        import signal

        self._old = signal.signal(signal.SIGALRM, self._fire)
        signal.alarm(self.seconds)
        return self

    def __exit__(self, *exc):
        import signal

        signal.alarm(0)
        signal.signal(signal.SIGALRM, self._old)
        return False


class FetchError(RuntimeError):
    """A failed fetch, with the HTTP status when there was one."""

    def __init__(self, msg: str, status: int | None = None):
        super().__init__(msg)
        self.status = status


class Http:
    """One httpx client (its cookie jar carries session cookies), serial requests, per-host spacing, bounded retries."""

    def __init__(self, timeout: float = 60.0):
        import httpx  # lazy: tests import this module without httpx

        self._httpx = httpx
        self.client = httpx.Client(
            headers={"User-Agent": user_agent(), "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"},
            timeout=httpx.Timeout(timeout, connect=20.0),
            follow_redirects=True,
        )
        self._last: dict[str, float] = {}
        self.n_requests = 0

    def _wait(self, url: str) -> None:
        host = (urlparse(url).hostname or "").lower()
        gap = gap_for(url)
        dt = time.monotonic() - self._last.get(host, -1e9)
        if dt < gap:
            time.sleep(gap - dt)
        self._last[host] = time.monotonic()

    def request(self, method: str, url: str, *, attempts: int = 3, **kw):
        last_exc: Exception | None = None
        for i in range(attempts):
            self._wait(url)
            self.n_requests += 1
            try:
                with _Deadline(180):
                    res = self.client.request(method, url, **kw)
            except (self._httpx.HTTPError, TimeoutError) as exc:  # network trouble: back off and retry
                last_exc = exc
                time.sleep(10 * (i + 1))
                continue
            if res.status_code in (429, 500, 502, 503, 504):
                last_exc = FetchError(f"HTTP {res.status_code}", res.status_code)
                time.sleep(20 * (i + 1))
                continue
            return res
        if isinstance(last_exc, FetchError):
            raise last_exc
        raise FetchError(f"{type(last_exc).__name__}: {last_exc}")

    def get(self, url: str, **kw):
        return self.request("GET", url, **kw)

    def post(self, url: str, **kw):
        return self.request("POST", url, **kw)

    def json(self, method: str, url: str, **kw):
        res = self.request(method, url, **kw)
        if res.status_code != 200:
            raise FetchError(f"HTTP {res.status_code} from {url}", res.status_code)
        try:
            return res.json()
        except ValueError as exc:
            raise FetchError(f"non-JSON body from {url}: {res.content[:80]!r}", res.status_code) from exc

    def download(self, url: str, dest_dir: Path, **kw) -> tuple[Path, int, str, str, int]:
        """Stream to a temporary file; return (tmp_path, http_status, content_type, final_url, size)."""
        dest_dir.mkdir(parents=True, exist_ok=True)
        tmp = dest_dir / f".part-{os.getpid()}"
        for i in range(3):
            self._wait(url)
            self.n_requests += 1
            try:
                with _Deadline(240):
                    # Redirects are followed by hand: a redirect to a "/404" page is a not-found (static.sse.com.cn answers a
                    # moved file with 302 -> /404, and that page can hang).
                    hop_url = url
                    for _hop in range(5):
                        res = self.client.send(self.client.build_request("GET", hop_url, **kw), stream=True, follow_redirects=False)
                        if not res.is_redirect:
                            break
                        loc = str(res.next_request.url) if res.next_request else ""
                        res.close()
                        if not loc or re.search(r"/404(?:\.html?)?$", loc):
                            raise FetchError("HTTP 404 (redirect to a 404 page)", 404)
                        hop_url = loc
                        self._wait(hop_url)
                        self.n_requests += 1
                    else:
                        raise FetchError("too many redirects")
                    try:
                        if res.status_code != 200:
                            if res.status_code in (429, 500, 502, 503, 504) and i < 2:
                                time.sleep(20 * (i + 1))
                                continue
                            raise FetchError(f"HTTP {res.status_code}", res.status_code)
                        size = 0
                        with open(tmp, "wb") as fh:
                            for chunk in res.iter_bytes(1 << 16):
                                fh.write(chunk)
                                size += len(chunk)
                        return tmp, res.status_code, res.headers.get("content-type", ""), str(res.url), size
                    finally:
                        res.close()
            except (self._httpx.HTTPError, TimeoutError) as exc:
                if i == 2 or isinstance(exc, TimeoutError):  # a stalled transfer is recorded and retried in a later pass
                    raise FetchError(f"{type(exc).__name__}: {exc}") from exc
                time.sleep(10 * (i + 1))
        raise FetchError("download retries exhausted")

    def close(self) -> None:
        self.client.close()


def one_line(v):
    """A string with its line breaks folded to single spaces (other values unchanged), for CSV cells."""
    return re.sub(r"\s*[\r\n]+\s*", " ", v) if isinstance(v, str) else v


def sha256_file(path: Path) -> str:
    """SHA-256 hex digest of a file, read in 1 MiB chunks."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sniff_ext(path: Path, url: str, content_type: str) -> str:
    """The file extension a downloaded payload should carry, from its magic bytes, URL and content type."""
    head = path.read_bytes()[:8] if path.stat().st_size < 64 else open(path, "rb").read(8)
    if head.startswith(b"%PDF"):
        return "pdf"
    if head.startswith(b"PK"):
        low = url.lower()
        return "docx" if ".doc" in low or "word" in content_type else "zip"
    if head.startswith(b"\xd0\xcf\x11\xe0"):
        return "doc"
    if "json" in content_type:
        return "json"
    if "html" in content_type:
        return "html"
    m = re.search(r"\.([a-z0-9]{2,5})(?:$|\?)", url.lower())
    return m.group(1) if m else "bin"


class Store:
    """Append-only payload store plus the manifest. Resumable: `has_url` / `has_key` say what is already on disk."""

    def __init__(self, manifest: Path = MANIFEST, raw_dir: Path = RAW_DIR, failures: Path = FAILURES):
        self.manifest, self.raw_dir, self.failures = manifest, raw_dir, failures
        self.rows: list[dict] = []
        if manifest.exists():
            with open(manifest, newline="", encoding="utf-8") as fh:
                self.rows = list(csv.DictReader(fh))
        self.urls = {r["url"] for r in self.rows}
        self.keys = {r["doc_key"] for r in self.rows if r.get("doc_key")}
        self.by_sha = {r["sha256"]: r["path"] for r in self.rows}

    def has_url(self, url: str) -> bool:
        return url in self.urls

    def has_key(self, key: str) -> bool:
        return key in self.keys

    def bytes_used(self) -> int:
        seen, total = set(), 0
        for r in self.rows:
            if r["sha256"] not in seen:
                seen.add(r["sha256"])
                total += int(r["size"] or 0)
        return total

    def _append(self, path: Path, cols: list[str], row: dict) -> None:
        new = not path.exists()
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", newline="", encoding="utf-8") as fh:
            # every field quoted (titles carry commas) and no line breaks inside a field (one row per line)
            w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore", quoting=csv.QUOTE_ALL)
            if new:
                w.writeheader()
            w.writerow({k: one_line(v) for k, v in row.items()})
            fh.flush()
            os.fsync(fh.fileno())

    def fail(self, firm_id: str, doc_type: str, period: str, url: str, source: str, reason: str) -> None:
        self._append(
            self.failures,
            FAILURE_COLS,
            {"firm_id": firm_id, "doc_type": doc_type, "period": period, "url": url, "source": source, "reason": reason[:300], "when_utc": now_utc()},
        )

    def put_file(self, tmp: Path, meta: dict) -> dict:
        """Move a downloaded temp file into the store under its hash; append its manifest row."""
        sha = sha256_file(tmp)
        size = tmp.stat().st_size
        ext = sniff_ext(tmp, meta["url"], meta.get("content_type", ""))
        if sha in self.by_sha:  # identical bytes already stored (e.g. the same PDF under a second URL): no second copy
            tmp.unlink()
            rel = self.by_sha[sha]
        else:
            d = self.raw_dir / meta["firm_id"] / meta["doc_type"]
            d.mkdir(parents=True, exist_ok=True)
            dest = d / f"{meta.get('pub_date') or 'nodate'}_{sha[:16]}.{ext}"
            if dest.exists():
                tmp.unlink()
            else:
                tmp.replace(dest)
            rel = str(dest.relative_to(ROOT)) if dest.is_relative_to(ROOT) else str(dest)
        row = {**meta, "path": rel, "sha256": sha, "size": size, "retrieved_utc": now_utc()}
        self._append(self.manifest, MANIFEST_COLS, row)
        self.rows.append(row)
        self.urls.add(meta["url"])
        if meta.get("doc_key"):
            self.keys.add(meta["doc_key"])
        self.by_sha[sha] = rel
        return row

    def put_bytes(self, content: bytes, meta: dict) -> dict:
        d = self.raw_dir / meta["firm_id"] / meta["doc_type"]
        d.mkdir(parents=True, exist_ok=True)
        tmp = d / f".part-{os.getpid()}"
        tmp.write_bytes(content)
        return self.put_file(tmp, meta)
