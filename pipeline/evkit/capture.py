"""Capture: fetch a URL once and keep everything needed to prove later what it said.

Every capture, whatever tier fetched it, produces the same record (Capture) and the same files under
<store>/<capture_id>/:
  capture.warc.gz   request + response records with headers as received (WARC 1.1). Browser captures add a
                    'resource' record for the rendered DOM and one for the screenshot, each with its own digest.
  payload.<ext>     the response body exactly as served (Accept-Encoding: identity), or the rendered DOM for
                    browser tiers where the served body is a JS shell (both are kept; `payload_kind` says which).
  capture.json      the Capture record.
The capture_id is content-addressed: sha256 of (normalised URL + payload sha256)[:16], so the same bytes fetched
twice are one capture, and a changed page is a new capture (the old one is never overwritten: append-only).

Tiers (each caller picks one; there is no automatic fallback between them):
  api       an official API (connectors/*) - structured, stable, preferred
  http      plain GET, polite: robots.txt, per-host spacing, retries with backoff
  browser   headless Chromium via Playwright (JS-rendered pages); the main document's raw bytes are kept as well
  archive   Wayback Machine original bytes (id_ mode) - for dead or blocking pages; provenance says so
  unblock   a commercial unblocker (Zyte API / Bright Data Web Unlocker) - off unless enabled per domain
  manual    a file a person or agent saved by hand (login-walled reports etc.) - hashed and marked 'manual'
Search-engine result pages and snippets are never captured as evidence (every tier refuses them: is_search_page).
"""

from __future__ import annotations

import gzip
import hashlib
import io
import json
import mimetypes
import random
import re
import threading
import time
import urllib.robotparser
import zlib
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import requests
from warcio.statusandheaders import StatusAndHeaders
from warcio.warcwriter import WARCWriter

TIERS = ("api", "http", "browser", "archive", "unblock", "manual", "import")
TRACKING = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "gclid",
    "fbclid",
    "gbraid",
    "wbraid",
    "hsa_acc",
    "hsa_cam",
    "hsa_grp",
    "hsa_ad",
    "hsa_src",
    "hsa_tgt",
    "hsa_kw",
    "hsa_mt",
    "hsa_net",
    "hsa_ver",
    "cq_src",
    "cq_cmp",
    "cq_term",
    "cq_plac",
    "cq_net",
    "cq_plt",
    "kw",
    "cpn",
    "gad_source",
    "gad_campaignid",
}
SEARCH_ENGINES = re.compile(
    r"^(?:[a-z0-9-]+\.)*(?:google\.[a-z.]+|bing\.com|duckduckgo\.com|baidu\.com|sogou\.com|so\.com|"
    r"search\.brave\.com|startpage\.com|yandex\.[a-z.]+|search\.yahoo\.[a-z.]+|naver\.com|ecosia\.org)$"
)
SEARCH_PATH = re.compile(r"(?:^|/)(?:search|s|results?)(?:/|$)|/search[^/]*$", re.I)


def now() -> str:
    """The current UTC time, ISO 8601 to the second."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def normalise_url(url: str) -> str:
    """Lower-case scheme/host, drop fragment and tracking parameters, keep everything else in order."""
    p = urlsplit(url.strip())
    q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if k.lower() not in TRACKING]
    host = p.netloc.lower()
    return urlunsplit((p.scheme.lower(), host, p.path or "/", urlencode(q), ""))


def is_search_page(url: str) -> bool:
    """A search-results page (engine or a site's own search) is a lead, never evidence. Covers Brave, Startpage, Sogou,
    so.com and site searches; query keys match whole ("password=" is not "wd=")."""
    p = urlsplit(url.lower())
    keys = {k for k, _ in parse_qsl(p.query, keep_blank_values=True)}
    if SEARCH_ENGINES.match(p.netloc.split(":")[0]) and (keys & {"q", "wd", "word", "query", "p", "text"} or SEARCH_PATH.search(p.path)):
        return True
    return bool(SEARCH_PATH.search(p.path)) and bool(keys & {"q", "query", "keyword", "keywords", "term", "searchkey"})


@dataclass
class Capture:
    """One stored capture's metadata: what was requested, what was served, how, when, and its hashes."""

    capture_id: str
    url: str  # normalised URL requested
    url_as_given: str
    final_url: str
    tier: str
    tool: str  # e.g. "requests 2.32", "playwright chromium 140", "zyte-api", "wayback id_"
    fetched_at: str
    http_status: int | None
    content_type: str
    payload_kind: str  # "served" | "rendered-dom" | "wayback-original" | "manual"
    payload_path: str
    payload_sha256: str
    payload_bytes: int
    warc_path: str
    robots: str  # "allowed" | "disallowed (overridden: <reason>)" | "unknown" | "n/a"
    extra: dict = field(default_factory=dict)  # tier-specific: wayback timestamp, screenshot digest, DOM digest, ...

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=1)


def capture_id_for(url: str, sha: str) -> str:
    """The capture id: a hash of the normalised URL and the payload's SHA-256."""
    return "C-" + hashlib.sha256((normalise_url(url) + "|" + sha).encode()).hexdigest()[:16]


def ext_for(content_type: str, url: str) -> str:
    """The payload file extension for a content type (or the URL's suffix)."""
    ct = (content_type or "").split(";")[0].strip().lower()
    if ct == "application/pdf" or url.lower().endswith(".pdf"):
        return "pdf"
    if "html" in ct:
        return "html"
    if ct in ("application/json",):
        return "json"
    if "xml" in ct:
        return "xml"
    if ct in ("text/csv",):
        return "csv"
    return (mimetypes.guess_extension(ct) or ".bin").lstrip(".")


# D-RS-PAY-02 3: captures that are not evidence (a bot-challenge page captured as if it were the page) and may never be cited. The
# index is append-only and never edited, so they are listed in a tracked file beside the store instead.
NONEVIDENCE_CAPTURES = Path(__file__).resolve().parents[2] / "evidence" / "evkit" / "NONEVIDENCE_CAPTURES.csv"


def nonevidence(path: Path | None = None) -> dict[str, str]:
    """capture id -> the reason it is not evidence (NONEVIDENCE_CAPTURES.csv: capture_id, reason, decision)."""
    import csv

    p = Path(path or NONEVIDENCE_CAPTURES)
    if not p.exists():
        return {}
    with open(p, newline="", encoding="utf-8") as fh:
        return {r["capture_id"].strip(): r["reason"] for r in csv.DictReader(fh) if r.get("capture_id", "").strip()}


class Politeness:
    """Per-host spacing with jitter, robots.txt cache, and a shared lock per host. Thread-safe."""

    def __init__(self, user_agent: str, default_gap: float = 3.0, host_gaps: dict[str, float] | None = None):
        self.ua = user_agent
        self.default_gap = default_gap
        self.host_gaps = host_gaps or {}
        self._last: dict[str, float] = {}
        self._locks: dict[str, threading.Lock] = {}
        self._g = threading.Lock()
        self._robots: dict[str, urllib.robotparser.RobotFileParser | str | None] = {}

    def wait(self, host: str) -> None:
        with self._g:
            lock = self._locks.setdefault(host, threading.Lock())
        with lock:
            gap = self.host_gaps.get(host, self.default_gap)
            delay = self._last.get(host, 0) + gap * random.uniform(1.0, 1.3) - time.time()
            if delay > 0:
                time.sleep(delay)
            self._last[host] = time.time()

    def robots(self, url: str, session: requests.Session) -> str:
        p = urlsplit(url)
        base = f"{p.scheme}://{p.netloc}"
        if base not in self._robots:
            rp: urllib.robotparser.RobotFileParser | str | None = urllib.robotparser.RobotFileParser()
            try:
                r = session.get(base + "/robots.txt", timeout=15, headers={"User-Agent": self.ua})
                if 400 <= r.status_code < 500:
                    rp = None  # RFC 9309: robots.txt unavailable (4xx) -> crawling allowed
                elif r.status_code >= 500:
                    rp = "unknown"  # RFC 9309: unreachable (5xx) -> assume disallowed
                elif isinstance(rp, urllib.robotparser.RobotFileParser):
                    rp.parse(r.text.splitlines())
            except requests.RequestException:
                rp = "unknown"
            self._robots[base] = rp
        got = self._robots[base]
        if got is None:
            return "allowed"
        if isinstance(got, str):
            return "unknown"
        rp = got
        return "allowed" if rp.can_fetch(self.ua, url) else "disallowed"


class Store:
    """Append-only capture store on disk."""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def dir_for(self, cid: str) -> Path:
        return self.root / cid[2:4] / cid

    def has(self, cid: str) -> bool:
        return (self.dir_for(cid) / "capture.json").exists()

    def load(self, cid: str) -> Capture:
        return Capture(**json.loads((self.dir_for(cid) / "capture.json").read_text()))

    def write(self, cap: Capture, payload: bytes, warc: bytes) -> Capture:
        d = self.dir_for(cap.capture_id)
        if (d / "capture.json").exists():
            return self.load(cap.capture_id)  # identical bytes already captured: keep the first record
        d.mkdir(parents=True, exist_ok=True)
        pp = d / f"payload.{ext_for(cap.content_type, cap.final_url)}"
        pp.write_bytes(payload)
        wp = d / "capture.warc.gz"
        wp.write_bytes(warc)
        cap.payload_path = str(pp.relative_to(self.root))
        cap.warc_path = str(wp.relative_to(self.root))
        (d / "capture.json").write_text(cap.to_json())
        self._index_append(cap)
        return cap

    # Hash-chained, append-only index of (capture id, payload sha256) written at capture time. A later edit of a
    # payload AND its capture.json no longer matches the index; an edit of the index breaks the chain.
    # Commit index.jsonl to git (or copy it off the machine) to anchor it outside the store.
    # Several campaigns capture into one store at once (docs/evkit/DESIGN.md: campaigns in parallel on different blocks): the
    # last line is read and the new one appended under an exclusive lock, so two writers never chain from the same predecessor.
    def _index_append(self, cap: Capture) -> None:
        import fcntl

        ip = self.root / "index.jsonl"
        with open(ip, "a+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            try:
                f.seek(0)
                lines = f.read().splitlines()
                prev = json.loads(lines[-1])["h"] if lines else "0" * 64
                h = hashlib.sha256(f"{prev}|{cap.capture_id}|{cap.payload_sha256}".encode()).hexdigest()
                f.write(json.dumps({"cid": cap.capture_id, "sha": cap.payload_sha256, "url": cap.url, "t": cap.fetched_at, "prev": prev, "h": h}) + "\n")
                f.flush()
            finally:
                fcntl.flock(f, fcntl.LOCK_UN)

    def index(self) -> dict[str, str]:
        ip = self.root / "index.jsonl"
        out, prev = {}, "0" * 64
        for line in ip.read_text().splitlines() if ip.exists() else []:
            r = json.loads(line)
            if r["prev"] != prev or hashlib.sha256(f"{prev}|{r['cid']}|{r['sha']}".encode()).hexdigest() != r["h"]:
                raise ValueError(f"capture index chain broken at {r['cid']}")
            out[r["cid"]] = r["sha"]
            prev = r["h"]
        return out

    def verify_problem(self, cap: Capture) -> str:
        """'' if the capture is intact; else what is wrong."""
        d = self.dir_for(cap.capture_id).resolve()
        for rel in (cap.payload_path, cap.warc_path):
            if not (self.root / rel).resolve().is_relative_to(d):
                return f"path {rel} is outside the capture's directory"
        data = self.payload(cap)
        sha = hashlib.sha256(data).hexdigest()
        if sha != cap.payload_sha256:
            return "payload hash differs from the recorded hash"
        if capture_id_for(cap.url, sha) != cap.capture_id:
            return "capture id does not match url + payload hash (content addressing broken)"
        try:
            idx = self.index()
        except ValueError as exc:
            return str(exc)
        if idx.get(cap.capture_id) != sha:
            return "capture not in the store's hash-chained index with this hash"
        from warcio.archiveiterator import ArchiveIterator

        uris = {cap.url, cap.final_url, cap.url_as_given, normalise_url(cap.final_url)}
        with open(self.root / cap.warc_path, "rb") as f:
            for rec in ArchiveIterator(f):
                if rec.rec_type not in ("response", "resource"):
                    continue
                uri = rec.rec_headers.get_header("WARC-Target-URI") or ""
                target_ok = uri in uris or normalise_url(uri) in uris or uri.startswith("urn:evkit:rendered-dom:")
                if target_ok and hashlib.sha256(rec.content_stream().read()).hexdigest() == sha:
                    return ""
        return "no WARC record for this URL carries the payload"

    def payload(self, cap: Capture) -> bytes:
        return (self.root / cap.payload_path).read_bytes()

    def verify(self, cap: Capture) -> bool:
        return self.verify_problem(cap) == ""


def warc_bytes(
    url: str,
    req_headers: dict,
    status: int,
    reason: str,
    resp_headers: list[tuple[str, str]],
    body: bytes,
    extra_resources: Sequence[tuple[str, str, bytes]] = (),
    warcinfo: dict | None = None,
    raw_wire: bool = False,
) -> bytes:
    """Build a gzipped WARC with warcinfo, request, response and optional resource records (uri, content-type, bytes)."""
    buf = io.BytesIO()
    w = WARCWriter(buf, gzip=True, warc_version="WARC/1.1")
    if warcinfo:
        w.write_record(w.create_warcinfo_record("capture.warc.gz", warcinfo))
    p = urlsplit(url)
    path = (p.path or "/") + ("?" + p.query if p.query else "")
    rq = StatusAndHeaders(f"GET {path} HTTP/1.1", list(req_headers.items()) + [("Host", p.netloc)], is_http_request=True)
    req = w.create_warc_record(url, "request", payload=io.BytesIO(b""), http_headers=rq)
    # raw_wire: `body` is the bytes as sent (Content-Encoding intact), so every header still describes it; only
    # Transfer-Encoding (chunking, undone by the client) is dropped. Otherwise `body` is decoded: drop both.
    drop = ("transfer-encoding",) if raw_wire else ("transfer-encoding", "content-encoding")
    hdrs = [(k, v) for k, v in resp_headers if k.lower() not in drop]
    rs = StatusAndHeaders(f"{status} {reason}", hdrs, protocol="HTTP/1.1")
    resp = w.create_warc_record(url, "response", payload=io.BytesIO(body), http_headers=rs)
    req.rec_headers.add_header("WARC-Concurrent-To", resp.rec_headers.get_header("WARC-Record-ID"))
    w.write_record(req)
    w.write_record(resp)
    for uri, ctype, data in extra_resources:
        w.write_record(w.create_warc_record(uri, "resource", payload=io.BytesIO(data), warc_content_type=ctype))
    return buf.getvalue()


class HttpFetcher:
    """Tier 'http' (also used by API connectors): GET with identity encoding, robots, spacing, retries, WARC.
    `accept_encoding` (host -> Accept-Encoding value, evkit.toml [accept_encoding]): for a host that refuses identity encoding (eCFR's
    versioner answers 406 "This endpoint requires response compression"). The WARC keeps the body as served (compressed), the payload
    is the decoded body, as for any server that compresses unasked."""

    def __init__(
        self,
        store: Store,
        user_agent: str,
        politeness: Politeness | None = None,
        max_bytes: int = 200 * 2**20,
        respect_robots: bool = True,
        session: requests.Session | None = None,
        accept_encoding: dict[str, str] | None = None,
    ):
        self.store = store
        self.accept_encoding = dict(accept_encoding or {})
        self.ua = user_agent
        self.pol = politeness or Politeness(user_agent)
        self.max_bytes = max_bytes
        self.respect_robots = respect_robots
        self.s = session or requests.Session()

    def headers(self, extra: dict | None = None, url: str = "") -> dict:
        h = {
            "User-Agent": self.ua,
            "Accept": "text/html,application/xhtml+xml,application/pdf,application/json,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.6,ja;q=0.5,nl;q=0.4",
            "Accept-Encoding": self.accept_encoding.get(urlsplit(url).netloc, "identity") if url else "identity",
        }
        h.update(extra or {})
        return h

    def _robots_gate(self, url: str, tier: str, override: str) -> str:
        if tier == "api":
            return "n/a"
        r = self.pol.robots(url, self.s)
        if r in ("disallowed", "unknown"):
            if not (self.respect_robots is False or override):
                raise PermissionError(
                    f"robots.txt {'disallows' if r == 'disallowed' else 'could not be read for'} {url}; "
                    f"pass robots_override='<reason>' to proceed (the reason is recorded)"
                )
            return f"{r} (overridden: {override or 'global'})"
        return r

    def fetch(self, url: str, tier: str = "http", extra_headers: dict | None = None, robots_override: str = "", retries: int = 3) -> Capture:
        """GET with redirects followed one hop at a time: each hop is robots-checked and archived in the WARC.
        The WARC keeps the body as it crossed the wire (any Content-Encoding intact); the payload file is the decoded
        body, and verify() checks the two agree through warcio's decoding."""
        if is_search_page(url):
            raise ValueError(f"refusing to capture a search-results page as evidence: {url}")
        nurl = normalise_url(url)
        h = self.headers(extra_headers, url)
        last_exc: Exception | None = None
        for attempt in range(retries):
            try:
                hops, cur, robots_log = [], url, []
                for _ in range(10):
                    robots_log.append(self._robots_gate(normalise_url(cur), tier, robots_override))
                    self.pol.wait(urlsplit(cur).netloc)
                    r = self.s.get(cur, headers=h, timeout=(15, 90), stream=True, allow_redirects=False)
                    raw = r.raw.read(self.max_bytes + 1, decode_content=False)
                    if len(raw) > self.max_bytes:
                        raise OSError("payload too large")
                    hops.append((cur, r, raw))
                    if r.is_redirect and r.headers.get("Location"):
                        cur = requests.compat.urljoin(cur, r.headers["Location"])
                        if is_search_page(cur):
                            raise ValueError(f"redirected to a search-results page: {cur}")
                        continue
                    break
                cur, r, raw = hops[-1]
                if r.status_code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                    ra = r.headers.get("Retry-After")
                    time.sleep(min(float(ra), 120) if ra and ra.isdigit() else 5 * 2**attempt)
                    continue
                enc = (r.headers.get("Content-Encoding") or "identity").lower()
                body, decoded_note = raw, ""
                if enc in ("gzip", "x-gzip"):
                    body, decoded_note = gzip.decompress(raw), "gzip"
                elif enc == "deflate":
                    try:
                        body = zlib.decompress(raw)
                    except zlib.error:
                        body = zlib.decompress(raw, -zlib.MAX_WBITS)
                    decoded_note = "deflate"
                elif enc not in ("identity", ""):
                    raise OSError(f"unsupported Content-Encoding {enc}: install a decoder before capturing this site")
                sha = hashlib.sha256(body).hexdigest()
                ct = r.headers.get("Content-Type", "")
                robots = robots_log[-1] if len(set(robots_log)) == 1 else "; ".join(robots_log)
                cap = Capture(
                    capture_id=capture_id_for(nurl, sha),
                    url=nurl,
                    url_as_given=url,
                    final_url=cur,
                    tier=tier,
                    tool=f"requests {requests.__version__}",
                    fetched_at=now(),
                    http_status=r.status_code,
                    content_type=ct,
                    payload_kind="served",
                    payload_path="",
                    payload_sha256=sha,
                    payload_bytes=len(body),
                    warc_path="",
                    robots=robots,
                    extra={"redirects": [hc for hc, _, _ in hops[:-1]], "content_encoding": decoded_note},
                )
                if r.status_code >= 400:
                    cap.extra["error"] = f"HTTP {r.status_code}"
                buf = io.BytesIO()
                for i, (hu, hr, hraw) in enumerate(hops):
                    buf.write(
                        warc_bytes(
                            hu,
                            h,
                            hr.status_code,
                            hr.reason or "",
                            list(hr.headers.items()),
                            hraw,
                            warcinfo={"software": cap.tool, "tier": tier, "robots": robots} if i == 0 else None,
                            raw_wire=True,
                        )
                    )
                return self.store.write(cap, body, buf.getvalue())
            except PermissionError:
                raise  # robots refusal: never retried
            except (OSError, requests.RequestException) as exc:
                last_exc = exc
                time.sleep(3 * 2**attempt)
        raise ConnectionError(f"{url}: {last_exc}")


def manual_capture(store: Store, path: Path, url: str, note: str) -> Capture:
    """Tier 'manual': a file obtained by hand (e.g. a login-walled PDF downloaded by hand). Hashed and marked as such.
    The URL is CLAIMED, not fetched: the gate flags every manual capture and grade A needs an independent copy."""
    if url and is_search_page(url):
        raise ValueError(f"refusing a search-results page as evidence: {url}")
    body = Path(path).read_bytes()
    sha = hashlib.sha256(body).hexdigest()
    nurl = normalise_url(url) if url else f"manual:{Path(path).name}"
    ct = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
    cap = Capture(
        capture_id=capture_id_for(nurl, sha),
        url=nurl,
        url_as_given=url,
        final_url=url,
        tier="manual",
        tool="manual",
        fetched_at=now(),
        http_status=None,
        content_type=ct,
        payload_kind="manual",
        payload_path="",
        payload_sha256=sha,
        payload_bytes=len(body),
        warc_path="",
        robots="n/a",
        extra={"note": note, "original_filename": Path(path).name},
    )
    buf = io.BytesIO()
    w = WARCWriter(buf, gzip=True, warc_version="WARC/1.1")
    w.write_record(w.create_warc_record(nurl, "resource", payload=io.BytesIO(body), warc_content_type=ct))
    return store.write(cap, body, buf.getvalue())


def external_capture(
    store: Store,
    path: Path,
    url: str,
    sha256: str,
    retrieved: str,
    method: str,
    note: str = "",
    content_type: str = "",
    http_status: int | None = None,
    extra: dict | None = None,
) -> Capture:
    """Tier 'import' (D-RS-STG-01): a file someone else captured (curl, a browser, archive.ph, a person's own browser), imported
    with its ORIGINAL hash and retrieval time; nothing is re-fetched. The file's bytes must hash to `sha256` (the capturer's
    manifest), else it is refused; an empty file or an HTTP error is refused too (a failed capture is never imported). Like a
    manual capture the URL is claimed, not observed by evkit, so the gate flags it (tier import)."""
    if not url:
        raise ValueError("an external capture needs the URL it was captured from")
    if is_search_page(url):
        raise ValueError(f"refusing a search-results page as evidence: {url}")
    body = Path(path).read_bytes()
    want = (sha256 or "").strip().lower()
    if not re.fullmatch(r"[0-9a-f]{64}", want):
        raise ValueError(f"{path}: the manifest's sha256 is missing or malformed ({sha256!r})")
    sha = hashlib.sha256(body).hexdigest()
    if sha != want:
        raise ValueError(f"{path}: sha256 {sha} differs from the manifest's {want}")
    if not body:
        raise ValueError(f"{path}: empty payload (a failed capture is never imported)")
    if http_status is not None and http_status >= 400:
        raise ValueError(f"{path}: HTTP {http_status} (an error page is never imported)")
    if not (retrieved or "").strip():
        raise ValueError(f"{path}: no retrieval time")
    nurl = normalise_url(url)
    ct = content_type or mimetypes.guess_type(str(path))[0] or ("application/pdf" if body[:5] == b"%PDF-" else "application/octet-stream")
    cap = Capture(
        capture_id=capture_id_for(nurl, sha),
        url=nurl,
        url_as_given=url,
        final_url=url,
        tier="import",
        tool=f"external capture ({method})",
        fetched_at=retrieved.strip(),
        http_status=http_status,
        content_type=ct,
        payload_kind="external",
        payload_path="",
        payload_sha256=sha,
        payload_bytes=len(body),
        warc_path="",
        robots="n/a",
        extra={"note": note, "original_filename": Path(path).name, "imported_at": now(), **(extra or {})},
    )
    buf = io.BytesIO()
    w = WARCWriter(buf, gzip=True, warc_version="WARC/1.1")
    w.write_record(w.create_warc_record(nurl, "resource", payload=io.BytesIO(body), warc_content_type=ct))
    return store.write(cap, body, buf.getvalue())


def captures_from_warc(store: Store, warc_path: Path, tier: str, tool: str, robots: str = "unknown", only_urls: set[str] | None = None) -> list[Capture]:
    """Split a crawl WARC (warcprox, browsertrix, Scrapy-through-warcprox) into one evkit Capture per response record.

    Each Capture's WARC is a byte-for-byte copy of the original gzip members (the request record, when present, and
    the response record), so the archived evidence is exactly what crossed the wire, not a re-serialisation.
    """
    from warcio.archiveiterator import ArchiveIterator

    index = []  # (type, uri, offset, length, record-id, concurrent-to)
    with open(warc_path, "rb") as f:
        it = ArchiveIterator(f)
        for rec in it:
            rtype = rec.rec_type
            uri = rec.rec_headers.get_header("WARC-Target-URI")
            rid = rec.rec_headers.get_header("WARC-Record-ID")
            conc = rec.rec_headers.get_header("WARC-Concurrent-To")
            rec.content_stream().read()
            index.append((rtype, uri, it.get_record_offset(), it.get_record_length(), rid, conc))
    raw = Path(warc_path).read_bytes()
    req_by_conc = {c: (o, n) for t, u, o, n, r, c in index if t == "request" and c}
    req_by_uri = {u: (o, n) for t, u, o, n, r, c in index if t == "request"}
    out = []
    for rtype, uri, off, length, rid, _ in index:
        if rtype != "response" or (only_urls and uri not in only_urls) or is_search_page(uri):
            continue
        member = raw[off : off + length]
        rec = next(iter(ArchiveIterator(io.BytesIO(member))))
        status = int(rec.http_headers.get_statuscode()) if rec.http_headers else None
        ct = rec.http_headers.get_header("Content-Type", "") if rec.http_headers else ""
        date = rec.rec_headers.get_header("WARC-Date", now())
        body = rec.content_stream().read()
        sha = hashlib.sha256(body).hexdigest()
        req = req_by_conc.get(rid) or req_by_uri.get(uri)
        warc = (raw[req[0] : req[0] + req[1]] if req else b"") + member
        nurl = normalise_url(uri)
        cap = Capture(
            capture_id=capture_id_for(nurl, sha),
            url=nurl,
            url_as_given=uri,
            final_url=uri,
            tier=tier,
            tool=tool,
            fetched_at=date,
            http_status=status,
            content_type=ct,
            payload_kind="served",
            payload_path="",
            payload_sha256=sha,
            payload_bytes=len(body),
            warc_path="",
            robots=robots,
            extra={"source_warc": str(warc_path), "source_offset": off, "warc_record_id": rid},
        )
        out.append(store.write(cap, body, warc))
    return out
