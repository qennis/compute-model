"""WF corpus pull (west firms): storage, manifest, polite HTTP, text extraction.

Shared by pipeline/corpus/west*.py only (the China pull has its own module). Rules this file enforces:

* Append-only raw layer. A payload is stored under raw/filings/west/<firm_id>/<source>/ and never overwritten; a re-fetch with
  different bytes is a new file and a new manifest row. sha256 and size are of the bytes as served. HTML/text payloads are stored
  gzip-compressed (path ends .gz, `stored_size` says what is on disk) so the 4 GB budget holds the inline-XBRL filings; PDFs and
  other binaries are stored as served.
* Polite HTTP: one process, one request at a time, a per-host minimum gap (SEC 0.25 s = 4 req/s, EDINET / IR hosts 1.1 s), the
  evkit.toml User-Agent (only that field is read), robots.txt honoured for every non-SEC, non-EDINET host.
* Keys: the EDINET subscription key is read at call time through trade_data.scripts.common.env_key and is never logged; manifest
  URLs are written without it.

httpx/pypdfium2 are imported lazily so the parsing helpers stay importable (and testable) without them.
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import html
import io
import os
import re
import shutil
import time
import tomllib
from collections.abc import Iterable
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "raw" / "filings" / "west"
STATE = RAW / "_state"
TEXT = ROOT / "build" / "corpus_text" / "west"
MANIFEST = ROOT / "raw" / "manifests" / "filings_west.csv"
FAILS = STATE / "failures.csv"

MANIFEST_FIELDS = [
    "path",
    "sha256",
    "size",
    "stored_size",
    "url",
    "final_url",
    "http_status",
    "content_type",
    "retrieved_utc",
    "firm_id",
    "source",
    "doc_class",
    "doc_type",
    "period",
    "filing_date",
    "language",
    "verified_id",
    "doc_key",
    "title",
    "text_path",
    "text_chars",
    "note",
]

DISK_FLOOR_GB = 6.0
BUDGET_BYTES = 4 * 1024**3
LOAD_CEILING = 7.0

TEXTUAL = ("text/html", "application/xhtml", "text/plain", "application/xml", "text/xml", "application/json")


def user_agent() -> str:
    """The `user_agent` field of evkit.toml, nothing else from that file."""
    with open(ROOT / "evkit.toml", "rb") as fh:
        ua = tomllib.load(fh).get("user_agent", "")
    if not ua or "TO-BE-CONFIRMED" in ua:
        raise SystemExit("evkit.toml user_agent is not set")
    return ua


def utcnow() -> str:
    """The current UTC time as an ISO-8601 string (seconds, Z)."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


# --------------------------------------------------------------------------- machine and disk guards
def free_gb() -> float:
    """Free disk space on / in GiB."""
    return shutil.disk_usage("/").free / 1024**3


def bytes_used() -> int:
    """Bytes of payload stored under the west raw folder (state files excluded)."""
    tot = 0
    if RAW.exists():
        for p in RAW.rglob("*"):
            if p.is_file() and "_state" not in p.parts:
                tot += p.stat().st_size
    return tot


class StopPull(RuntimeError):
    """Disk floor or budget reached: stop cleanly (checkpoint is the manifest)."""


def guard_disk(extra: int = 0) -> None:
    """Raise StopPull when free disk is below the floor or the next write would exceed the payload budget."""
    if free_gb() < DISK_FLOOR_GB:
        raise StopPull(f"free disk {free_gb():.1f} GB < {DISK_FLOOR_GB} GB floor")
    if _Budget.used is None:
        _Budget.used = bytes_used()
        # WEST_EXTRA_BUDGET_GB (env): a top-up pull with its own budget on top of what is already stored, instead of the
        # corpus-wide BUDGET_BYTES the first pull already passed.
        if os.environ.get("WEST_EXTRA_BUDGET_GB"):
            _Budget.limit = _Budget.used + int(float(os.environ["WEST_EXTRA_BUDGET_GB"]) * 1024**3)
    if _Budget.used + extra > (_Budget.limit or BUDGET_BYTES):
        raise StopPull(f"payload budget reached ({_Budget.used / 1e9:.2f} GB)")


class _Budget:
    limit: int | None = None
    used: int | None = None


def wait_for_load(ceiling: float = LOAD_CEILING) -> None:
    """Block while the 1-minute load average is above the ceiling."""
    while os.getloadavg()[0] > ceiling:
        time.sleep(20)


# --------------------------------------------------------------------------- manifest
def read_manifest(path: Path = MANIFEST) -> list[dict]:
    """The manifest's rows ([] when there is none)."""
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


class Manifest:
    """Append-only manifest; `seen` lets every fetcher skip what is already stored (the resume checkpoint)."""

    def __init__(self, path: Path = MANIFEST):
        self.path = path
        self.rows = read_manifest(path)
        self.urls = {r["url"] for r in self.rows}
        self.keys = {(r["firm_id"], r["doc_key"]) for r in self.rows if r.get("doc_key")}
        self.hashes = {r["sha256"]: r for r in self.rows}

    def seen(self, url: str = "", firm_id: str = "", doc_key: str = "") -> bool:
        return bool(url and url in self.urls) or bool(doc_key and (firm_id, doc_key) in self.keys)

    def add(self, row: dict) -> None:
        new = not self.path.exists()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=MANIFEST_FIELDS, extrasaction="ignore")
            if new:
                w.writeheader()
            w.writerow({k: row.get(k, "") for k in MANIFEST_FIELDS})
        self.rows.append(row)
        self.urls.add(row["url"])
        if row.get("doc_key"):
            self.keys.add((row["firm_id"], row["doc_key"]))
        self.hashes.setdefault(row["sha256"], row)


def scrub(s: str) -> str:
    """Remove any key-bearing query parameter from a string before it is written anywhere."""
    return re.sub(r"(?i)(subscription-key|api[_-]?key|crtfc_key|appid|token)=[^&\s'\"]+", r"\1=REDACTED", s or "")


def record_failure(firm_id: str, source: str, url: str, reason: str, doc_key: str = "") -> None:
    """Append one row to the failure log."""
    STATE.mkdir(parents=True, exist_ok=True)
    new = not FAILS.exists()
    with open(FAILS, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["retrieved_utc", "firm_id", "source", "doc_key", "url", "reason"])
        w.writerow([utcnow(), firm_id, source, doc_key, scrub(url), scrub(reason)[:300]])


# --------------------------------------------------------------------------- HTTP
class Http:
    """One client, one request at a time, a minimum gap per host, robots.txt for IR hosts."""

    GAPS = {
        "data.sec.gov": 0.25,
        "www.sec.gov": 0.25,
        "efts.sec.gov": 0.25,
        "api.edinet-fsa.go.jp": 1.1,
        "disclosure2dl.edinet-fsa.go.jp": 1.1,
        "www1.hkexnews.hk": 3.5,
        "www.hkexnews.hk": 3.5,
    }
    DEFAULT_GAP = 1.1
    NO_ROBOTS = {"data.sec.gov", "www.sec.gov", "api.edinet-fsa.go.jp", "disclosure2dl.edinet-fsa.go.jp"}

    def __init__(self, timeout: float = 60.0):
        import httpx

        self.ua = user_agent()
        self.client = httpx.Client(headers={"User-Agent": self.ua, "Accept-Encoding": "gzip, deflate"}, timeout=timeout, follow_redirects=True)
        self.last: dict[str, float] = {}
        self.robots: dict[str, list[tuple[str, str]]] = {}

    def _pace(self, host: str) -> None:
        gap = self.GAPS.get(host, self.DEFAULT_GAP)
        wait = self.last.get(host, 0.0) + gap - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        self.last[host] = time.monotonic()

    def allowed(self, url: str) -> bool:
        p = urlparse(url)
        host = p.netloc.lower()
        if host in self.NO_ROBOTS:
            return True
        rules = self.robots.get(host)
        if rules is None:
            try:
                self._pace(host)
                r = self.client.get(f"{p.scheme}://{p.netloc}/robots.txt")
                if 400 <= r.status_code < 500 and r.status_code != 429:
                    # RFC 9309 2.3.1.3: robots.txt "unavailable" (any 4xx, 401/403 included) means no crawl restrictions.
                    # A 403 on the documents themselves is still recorded as a failure, never worked around.
                    rules = []
                elif r.status_code >= 400:
                    rules = [("disallow", "/")]  # 5xx / 429: robots unreachable, treat as complete disallow (RFC 9309)
                else:
                    rules = parse_robots(r.text, self.ua)
            except Exception:
                rules = []
            self.robots[host] = rules
            delay = crawl_delay(rules)
            if delay and delay > self.GAPS.get(host, self.DEFAULT_GAP):
                self.GAPS = {**self.GAPS, host: min(delay, 60.0)}  # a host's stated Crawl-delay only ever slows us
        path = p.path or "/"
        if p.query:
            path += "?" + p.query
        return robots_allows(rules, path)

    def get(self, url: str, *, params: dict | None = None, method: str = "GET", json_body=None, data=None, headers: dict | None = None, retries: int = 3):
        host = urlparse(url).netloc.lower()
        last_exc: Exception | None = None
        for attempt in range(retries):
            self._pace(host)
            try:
                if method == "POST":
                    r = self.client.post(url, params=params, json=json_body, data=data, headers=headers)
                else:
                    r = self.client.get(url, params=params, headers=headers)
            except Exception as exc:  # network errors: back off and retry
                last_exc = exc
                time.sleep(5 * (attempt + 1))
                continue
            if r.status_code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                time.sleep(10 * (attempt + 1))
                continue
            return r
        raise RuntimeError(f"network: {type(last_exc).__name__}: {last_exc}")


def parse_robots(text: str, ua: str) -> list[tuple[str, str]]:
    """Rules of the group that applies to us: our product token if named, else `*`. Wildcards (*, $) kept as written."""
    token = ua.split("/")[0].strip().lower()
    groups: dict[str, list[tuple[str, str]]] = {}
    agents: list[str] = []
    in_rules = False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        field, _, val = line.partition(":")
        field, val = field.strip().lower(), val.strip()
        if field == "user-agent":
            if in_rules:
                agents, in_rules = [], False
            agents.append(val.lower())
        elif field in ("allow", "disallow", "crawl-delay"):
            in_rules = True
            for a in agents:
                groups.setdefault(a, []).append((field, val))
    for a, rules in groups.items():
        if a != "*" and a in token:
            return rules
    return groups.get("*", [])


def crawl_delay(rules: list[tuple[str, str]]) -> float:
    """The Crawl-delay a robots.txt rule set asks for, in seconds (0 when none)."""
    for kind, val in rules:
        if kind == "crawl-delay":
            try:
                return float(val)
            except ValueError:
                return 0.0
    return 0.0


def _rule_regex(path: str) -> re.Pattern[str]:
    rx = re.escape(path).replace(r"\*", ".*")
    if rx.endswith(r"\$"):
        rx = rx[:-2] + "$"
    return re.compile(rx)


def robots_allows(rules: list[tuple[str, str]], path: str) -> bool:
    """Longest-match semantics (RFC 9309): the most specific matching rule wins; Allow wins a tie; empty Disallow allows."""
    best_len, verdict = -1, True
    for kind, val in rules:
        if not val or kind == "crawl-delay":
            continue
        if _rule_regex(val).match(path):
            n = len(val)
            if n > best_len or (n == best_len and kind == "allow"):
                best_len, verdict = n, kind == "allow"
    return verdict


# --------------------------------------------------------------------------- storage
_SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def safe_name(name: str, limit: int = 120) -> str:
    """A file-system-safe version of a name, at most `limit` characters (its tail)."""
    name = _SAFE.sub("_", name).strip("._") or "doc"
    return name[-limit:]


def is_textual(content_type: str, name: str) -> bool:
    """True when the content type or file name says the payload is text (HTML, XML, plain text)."""
    ct = (content_type or "").lower()
    if any(t in ct for t in TEXTUAL):
        return True
    return name.lower().endswith((".htm", ".html", ".txt", ".xml"))


def store_payload(firm_id: str, source: str, name: str, data: bytes, content_type: str, link_from: Path | None = None) -> tuple[Path, str, int]:
    """Write bytes under raw/filings/west/<firm>/<source>/; returns (path, sha256, stored_size). Never overwrites.
    `link_from` (UB): a file already holding exactly these bytes (an evkit payload); a file stored as served is then a hard
    link to it (no second copy on disk; both are read-only by the raw layer's rules), a copy only if linking fails."""
    sha = hashlib.sha256(data).hexdigest()
    d = RAW / firm_id / source
    d.mkdir(parents=True, exist_ok=True)
    base = safe_name(name)
    gz = is_textual(content_type, base)
    fname = f"{sha[:12]}_{base}" + (".gz" if gz else "")
    path = d / fname
    if not path.exists():
        guard_disk(len(data))
        tmp = path.with_suffix(path.suffix + ".part")
        if gz:
            with gzip.open(tmp, "wb", compresslevel=6) as fh:
                fh.write(data)
        elif link_from is not None and _link(link_from, path, sha):
            _Budget.used = (_Budget.used or 0) + path.stat().st_size
            return path, sha, path.stat().st_size
        else:
            tmp.write_bytes(data)
        tmp.rename(path)
        _Budget.used = (_Budget.used or 0) + path.stat().st_size
    return path, sha, path.stat().st_size


def _link(src: Path, dst: Path, sha: str) -> bool:
    try:
        if src.stat().st_size and hashlib.sha256(src.read_bytes()).hexdigest() == sha:
            os.link(src, dst)
            return True
    except OSError:
        pass
    return False


def load_payload(path: Path) -> bytes:
    """A stored payload's bytes, gunzipped when stored as .gz."""
    if path.suffix == ".gz":
        with gzip.open(path, "rb") as fh:
            return fh.read()
    return path.read_bytes()


# --------------------------------------------------------------------------- text extraction
class _HTMLText(HTMLParser):
    SKIP = {"script", "style", "head", "ix:header", "noscript", "svg"}
    BLOCK = {"p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "h5", "h6", "table", "section", "article", "title"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        if t in self.SKIP:
            self.skip += 1
        elif t in self.BLOCK:
            self.out.append("\n")
        elif t in ("td", "th"):
            self.out.append("\t")

    def handle_startendtag(self, tag, attrs):
        if tag.lower() == "br":
            self.out.append("\n")

    def handle_endtag(self, tag):
        t = tag.lower()
        if t in self.SKIP:
            self.skip = max(0, self.skip - 1)
        elif t in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def decode_bytes(data: bytes) -> str:
    """Decode bytes with the declared charset, else the first of UTF-8, cp1252, cp932, EUC-KR that works."""
    head = data[:4000].decode("ascii", errors="ignore").lower()
    m = re.search(r"charset=[\"']?([a-z0-9_-]+)", head)
    encs = ([m.group(1)] if m else []) + ["utf-8", "cp1252", "cp932", "euc-kr"]
    for enc in encs:
        try:
            return data.decode(enc)
        except (LookupError, UnicodeDecodeError):
            continue
    return data.decode("utf-8", errors="replace")


def html_to_text(markup: str) -> str:
    """The visible text of an HTML document (a tag strip when the markup is malformed)."""
    p = _HTMLText()
    try:
        p.feed(markup)
        p.close()
    except Exception:  # malformed markup: fall back to a tag strip
        return _norm(html.unescape(re.sub(r"<[^>]+>", " ", markup)))
    return _norm("".join(p.out))


def _norm(text: str) -> str:
    text = text.replace("\xa0", " ")
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def pdf_to_text(data: bytes, max_pages: int = 600) -> str:
    """The text of a PDF with pypdfium2, up to `max_pages` pages."""
    import pypdfium2 as pdfium

    doc = pdfium.PdfDocument(io.BytesIO(data))
    parts = []
    try:
        for i in range(min(len(doc), max_pages)):
            page = doc[i]
            tp = page.get_textpage()
            parts.append(tp.get_text_range())
            tp.close()
            page.close()
    finally:
        doc.close()
    return _norm("\f".join(parts).replace("\r\n", "\n"))


def extract_text(firm_id: str, sha: str, data: bytes, content_type: str, name: str) -> tuple[str, int]:
    """Write build/corpus_text/west/<firm>/<sha>.txt.gz; returns (relative path, chars). '' when nothing extractable."""
    out = TEXT / firm_id / f"{sha}.txt.gz"
    if out.exists():
        with gzip.open(out, "rt", encoding="utf-8") as fh:
            return str(out.relative_to(ROOT)), len(fh.read())
    ct = (content_type or "").lower()
    low = name.lower()
    try:
        if data[:5] == b"%PDF-" or "pdf" in ct:
            text = pdf_to_text(data)
        elif is_textual(ct, low):
            raw = decode_bytes(data)
            text = html_to_text(raw) if ("<html" in raw[:5000].lower() or "<" in raw[:200]) else _norm(raw)
        else:
            return "", 0
    except Exception as exc:
        record_failure(firm_id, "text", name, f"text extraction: {type(exc).__name__}: {exc}")
        return "", 0
    if not text:
        return "", 0
    out.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(out, "wt", encoding="utf-8", compresslevel=6) as fh:
        fh.write(text)
    return str(out.relative_to(ROOT)), len(text)


def read_text_head(rel_path: str, n: int = 8000) -> str:
    """The first `n` characters of a gzipped extracted-text file ("" when unreadable)."""
    try:
        with gzip.open(ROOT / rel_path, "rt", encoding="utf-8") as fh:
            return fh.read(n)
    except OSError:
        return ""


def fetch_and_store(
    http: Http,
    man: Manifest,
    *,
    url: str,
    firm_id: str,
    source: str,
    doc_class: str,
    doc_type: str,
    period: str = "",
    filing_date: str = "",
    language: str = "en",
    verified_id: str = "",
    doc_key: str = "",
    title: str = "",
    note: str = "",
    name: str | None = None,
    params: dict | None = None,
    log_url: str | None = None,
    max_bytes: int = 60_000_000,
    check_robots: bool = True,
    reclassify=None,
) -> dict | None:
    """GET, store, extract text, append a manifest row. Returns the row, or None (failure recorded)."""
    shown = log_url or url
    if man.seen(shown, firm_id, doc_key):
        return None
    if check_robots and not http.allowed(url):
        record_failure(firm_id, source, shown, "robots.txt disallows", doc_key)
        return None
    try:
        r = http.get(url, params=params)
    except Exception as exc:
        record_failure(firm_id, source, shown, str(exc), doc_key)
        return None
    if r.status_code != 200:
        record_failure(firm_id, source, shown, f"http {r.status_code}", doc_key)
        return None
    data = r.content
    if len(data) > max_bytes:
        record_failure(firm_id, source, shown, f"skipped: {len(data)} bytes > cap {max_bytes}", doc_key)
        return None
    ct = r.headers.get("content-type", "")
    fname = name or (urlparse(str(r.url)).path.rsplit("/", 1)[-1] or "index.html")
    path, sha, stored = store_payload(firm_id, source, fname, data, ct)
    tpath, nchars = extract_text(firm_id, sha, data, ct, fname)
    if reclassify is not None and tpath:
        doc_class = reclassify(read_text_head(tpath), doc_class)
    final = str(r.url)
    if params and log_url:  # never log a query that may carry a key
        final = log_url
    row = {
        "path": str(path.relative_to(ROOT)),
        "sha256": sha,
        "size": len(data),
        "stored_size": stored,
        "url": shown,
        "final_url": final,
        "http_status": r.status_code,
        "content_type": ct.split(";")[0].strip(),
        "retrieved_utc": utcnow(),
        "firm_id": firm_id,
        "source": source,
        "doc_class": doc_class,
        "doc_type": doc_type,
        "period": period,
        "filing_date": filing_date,
        "language": language,
        "verified_id": verified_id,
        "doc_key": doc_key,
        "title": (title or "")[:200],
        "text_path": tpath,
        "text_chars": nchars,
        "note": note,
    }
    man.add(row)
    return row


def firms_west(cfg_path: Path = ROOT / "configs" / "corpus_firms.yaml") -> list[dict]:
    """The firms under `west:` in configs/corpus_firms.yaml, each with its group."""
    import yaml

    cfg = yaml.safe_load(cfg_path.read_text())
    out = []
    for group, firms in (cfg.get("west") or {}).items():
        for f in firms:
            out.append({**f, "group": group})
    return out


def iter_quarters(start: str, end: str) -> Iterable[str]:
    """Calendar quarters ("2024Q1") from the date `start` to the date `end`, inclusive."""
    y, q = int(start[:4]), (int(start[5:7]) - 1) // 3 + 1
    ey, eq = int(end[:4]), (int(end[5:7]) - 1) // 3 + 1
    while (y, q) <= (ey, eq):
        yield f"{y}Q{q}"
        q += 1
        if q == 5:
            y, q = y + 1, 1
