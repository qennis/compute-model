"""UB corpus pull: the gaps the WF pull left in the west corpus (evidence/provenance/hillclimb/readings/WF.md), filled through evkit.

evkit's unblock tier (Bright Data Web Unlocker) is used only for a fixed list of hosts (UNBLOCK_HOSTS), within a hard budget of
UNBLOCK_BUDGET requests, counted as new lines of evidence/evkit/store/unblock_usage.jsonl since UB started (evkit logs every
request there before it is sent). Otherwise the rules of evidence/provenance/hillclimb/briefs/CORPUS_COMMON.md apply: robots.txt
obeyed (evkit's gate) except under the recorded ROBOTS_OVERRIDE, no sign-in, no paywall, one request at a time.

Tiers, cheapest first:
* plain   WF's Http (west_common.Http): CDN document URLs are often served even when the IR page refuses.
* browser evkit's browser tier for client-side lists (`Evkit.browser`: one page per call, the browser closed after each page),
  only after the memory gate.
* unblock evkit's unblock tier, only for UNBLOCK_HOSTS and only after a plain refusal (or for an index page known to refuse).
  Binary documents are requested in evkit's raw mode (the JSON envelope corrupts non-UTF-8 bytes).

Every stored file: raw/filings/west/<firm>/<source>/ with WF's naming (west_common.store_payload), a row in
raw/manifests/filings_west.csv (source "ir-unblock" / "ir" / "logmi" / "hkex" / "dart", note naming the evkit capture id and
tier), text under build/corpus_text/west/<firm>/ (west_common.extract_text).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urlparse

from . import west_common as wc
from .west_common import ROOT, STATE, Http, Manifest, extract_text, record_failure, store_payload, utcnow

UNBLOCK_HOSTS = {
    "investor.asml.com",
    "www.asml.com",
    "ir.appliedmaterials.com",
    "investor.mks.com",
    "hanmisemi.com",
    "www.hanmisemi.com",
    "www.disco.co.jp",
    # hosts covered by ROBOTS_OVERRIDE (fallback after a plain refusal only)
    "www.besi.com",
    "contents.xj-storage.jp",
    "ssl4.eir-parts.net",
    "dart.fss.or.kr",
    # browser-tier hosts (unblock only after the browser tier is refused)
    "www.skhynix.com",
    "homeapi.skhynix.com",
    "www.infineon.com",
    "www.kokusai-electric.com",
    "www.se.com",
}
UNBLOCK_HOST_RX = re.compile(r"^s\d+\.q4cdn\.com$")
UNBLOCK_BUDGET = 800
# the owner's authorisation to fetch robots.txt-disallowed public IR sources; every such file's manifest note quotes it
ROBOTS_OVERRIDE = "Quinn authorised 2026-10-26: corpus pull of public IR filings"
USAGE = ROOT / "evidence" / "evkit" / "store" / "unblock_usage.jsonl"
START_FILE = STATE / "ub_unblock_start.json"
PAYLOAD_BUDGET = int(2.5 * 1024**3)  # bytes UB's own manifest rows may add
TEXT_MAX_BYTES = 30 * 1024**2  # CORPUS_COMMON: a file over 30 MB is not parsed inline (done one per process, text_big)
BINARY_EXT = (".pdf", ".zip", ".xlsx", ".xls", ".pptx", ".docx")


class BudgetSpent(RuntimeError):
    """The unblock request budget (or the payload budget) is reached: stop."""


def usage_lines(path: Path = USAGE) -> int:
    """Number of non-empty lines in the unblocker usage log."""
    return sum(1 for ln in path.read_text().splitlines() if ln.strip()) if path.exists() else 0


def unblock_start() -> int:
    """The usage-log line count when UB started (fixed once, kept in raw/filings/west/_state)."""
    if START_FILE.exists():
        return int(json.loads(START_FILE.read_text())["lines"])
    STATE.mkdir(parents=True, exist_ok=True)
    n = usage_lines()
    START_FILE.write_text(json.dumps({"lines": n, "t": utcnow()}))
    return n


def unblock_used() -> int:
    """Unblocker requests made since this pull started."""
    return usage_lines() - unblock_start()


def host_allowed(url: str) -> bool:
    """True when the URL's host may be fetched through the unblocker."""
    host = urlparse(url).netloc.lower()
    return host in UNBLOCK_HOSTS or bool(UNBLOCK_HOST_RX.match(host))


def looks_binary(url: str, hint: str = "") -> bool:
    """True when the URL (or hint) points at a binary document such as a PDF."""
    return urlparse(url).path.lower().endswith(BINARY_EXT) or bool(re.search(r"\.pdf\b|/static-files/", f"{url} {hint}", re.I))


def ub_bytes() -> int:
    """Bytes stored by UB: the stored size of the manifest rows UB wrote (other pulls also write under raw/filings/west,
    e.g. the browser transcripts' <firm>/browser/ folders, so the folder total is not UB's)."""
    sizes = {r["path"]: int(r.get("stored_size") or 0) for r in wc.read_manifest() if str(r.get("note", "")).startswith("UB")}
    return sum(sizes.values())  # by path: two URLs serving the same bytes share one stored file


def set_payload_budget() -> None:
    """WF's 4 GB budget is spent; UB may add PAYLOAD_BUDGET of its own rows on top of whatever the folder holds now."""
    wc.BUDGET_BYTES = wc.bytes_used() + max(0, PAYLOAD_BUDGET - ub_bytes())
    wc._Budget.used = None


def payload_added() -> int:
    """Bytes of payload this pull has stored."""
    return ub_bytes()


class Evkit:
    """evkit's own capture API, built exactly as the `evkit capture` command builds it (pipeline/evkit/cli.py)."""

    def __init__(self):
        from pipeline.evkit.capture import HttpFetcher, Politeness, Store
        from pipeline.evkit.cli import live_user_agent, load_config

        self.cfg = load_config(str(ROOT / "evkit.toml"))
        self.store = Store(Path(self.cfg["store"]))
        self.ua = live_user_agent(self.cfg)
        self.f = HttpFetcher(
            self.store, self.ua, Politeness(self.ua, self.cfg["default_gap_s"], self.cfg["host_gaps"]), accept_encoding=self.cfg.get("accept_encoding")
        )

    def unblock(self, url: str, raw: bool = False, robots_override: str = ""):
        from pipeline.evkit.unblock import unblock_capture

        if not host_allowed(url):
            raise PermissionError(f"unblock not authorised for {urlparse(url).netloc}")
        if unblock_used() >= UNBLOCK_BUDGET:
            raise BudgetSpent(f"unblock budget {UNBLOCK_BUDGET} reached")
        import requests

        try:
            return unblock_capture(self.f, self.cfg, url, robots_override, raw=raw)
        except (requests.exceptions.ChunkedEncodingError, requests.exceptions.ConnectionError):
            # the vendor's relay cut a large body short (seen about 1 in 30): one more request, counted like any other
            if unblock_used() >= UNBLOCK_BUDGET:
                raise BudgetSpent(f"unblock budget {UNBLOCK_BUDGET} reached") from None
            return unblock_capture(self.f, self.cfg, url, robots_override, raw=raw)

    def plain(self, url: str, robots_override: str = "", referer: str = ""):
        """evkit's http tier (robots gate with the recorded override, WARC), one attempt."""
        return self.f.fetch(url, robots_override=robots_override, retries=1, extra_headers={"Referer": referer} if referer else None)

    def browser(self, url: str, robots_override: str = "", wait_for_selector: str | None = None, wait_until: str = "networkidle"):
        """evkit's browser tier (Playwright, headless Chromium), one page: the browser is launched and closed inside the call
        (CORPUS_COMMON: one browser at a time, closed after each page). Not routed through warcprox (the recording proxy is a
        separate long-running process): the WARC is evkit's record of the rendered document, as for any non-proxied capture."""
        from pipeline.evkit.browser import browser_capture

        robots = self.f._robots_gate(url, "browser", robots_override)
        return browser_capture(self.store, url, self.ua, robots, wait_for_selector=wait_for_selector, proxy=None, wait_until=wait_until)  # type: ignore[arg-type]

    def payload(self, cap) -> bytes:
        return self.store.payload(cap)


def store_capture(
    ev: Evkit,
    man: Manifest,
    cap,
    *,
    firm_id: str,
    source: str,
    doc_class: str,
    period: str = "",
    filing_date: str = "",
    language: str = "en",
    title: str = "",
    name: str | None = None,
    url: str = "",
    verified_id: str = "",
    note_extra: str = "",
) -> dict | None:
    """Copy an evkit capture into the raw layer (WF's naming), extract its text, append a manifest row."""
    shown = url or cap.url_as_given or cap.url
    if man.seen(shown):
        return None
    data = ev.payload(cap)
    status = int(cap.http_status or 0)
    if status != 200 or not data:
        record_failure(firm_id, source, shown, f"{cap.tier}: http {status} (evkit {cap.capture_id})")
        return None
    if looks_binary(shown, title) and data[:5] != b"%PDF-" and b"\xef\xbf\xbd" in data[:4000] and "html" not in cap.content_type:
        record_failure(firm_id, source, shown, f"{cap.tier}: binary body corrupted by the relay (evkit {cap.capture_id})")
        return None
    ct = cap.content_type or ""
    fname = name or (urlparse(cap.final_url or shown).path.rsplit("/", 1)[-1] or "index.html")
    if "pdf" in ct.lower() and not fname.lower().endswith(".pdf"):
        fname += ".pdf"
    path, sha, stored = store_payload(firm_id, source, fname, data, ct, link_from=ev.store.root / cap.payload_path)
    tpath, nchars = text_now(firm_id, sha, data, ct, fname)
    row = {
        "path": str(path.relative_to(ROOT)),
        "sha256": sha,
        "size": len(data),
        "stored_size": stored,
        "url": shown,
        "final_url": cap.final_url or shown,
        "http_status": status,
        "content_type": ct.split(";")[0].strip(),
        "retrieved_utc": cap.fetched_at,
        "firm_id": firm_id,
        "source": source,
        "doc_class": doc_class,
        "doc_type": f"ir:{doc_class}",
        "period": period,
        "filing_date": filing_date,
        "language": language,
        "verified_id": verified_id or urlparse(shown).netloc,
        "doc_key": "",
        "title": (title or "")[:200],
        "text_path": tpath,
        "text_chars": nchars,
        "note": f"UB evkit {cap.capture_id} tier {cap.tier}{note_extra}",
    }
    man.add(row)
    return row


def fetch_doc(
    http: Http,
    ev: Evkit,
    man: Manifest,
    *,
    url: str,
    firm_id: str,
    doc_class: str,
    period: str = "",
    filing_date: str = "",
    language: str = "en",
    title: str = "",
    name: str | None = None,
    max_bytes: int = 60_000_000,
    robots_override: str = "",
    source: str = "ir",
    log=print,
) -> dict | None:
    """Plain fetch first; on a refusal (401/403/429 or a bot challenge) and an authorised host, the unblock tier (raw mode for
    binary documents). With `robots_override` the plain fetch goes through evkit's http tier, whose robots gate records the
    override, and the manifest note names it."""
    if man.seen(url):
        return None
    wc.guard_disk()
    ov = f"; robots override: {robots_override}" if robots_override else ""
    st: int | str  # HTTP status, or "network <error>" when nothing was served
    if robots_override:
        try:
            cap = ev.plain(url, robots_override)
            st = int(cap.http_status or 0)
            body = ev.payload(cap) if st == 200 else b""
        except Exception as exc:
            cap, st, body = None, f"network {type(exc).__name__}", b""
        if cap is not None and st == 200 and not _challenge(body):
            if len(body) > max_bytes:
                record_failure(firm_id, source, url, f"skipped: {len(body)} bytes > cap {max_bytes}")
                return None
            return store_capture(
                ev,
                man,
                cap,
                firm_id=firm_id,
                source=source,
                doc_class=doc_class,
                period=period,
                filing_date=filing_date,
                language=language,
                title=title,
                name=name,
                url=url,
                note_extra=ov,
            )
        refused = st in (401, 403, 429) or (st == 200 and _challenge(body))
    else:
        if not http.allowed(url):
            record_failure(firm_id, source, url, "robots.txt disallows")
            return None
        try:
            r = http.get(url)
            st = r.status_code
        except Exception as exc:  # network: treat as not served
            r, st = None, f"network {type(exc).__name__}"
        if r is not None and st == 200 and not _challenge(r.content):
            if len(r.content) > max_bytes:
                record_failure(firm_id, source, url, f"skipped: {len(r.content)} bytes > cap {max_bytes}")
                return None
            return _store_plain(
                man,
                r,
                url=url,
                firm_id=firm_id,
                doc_class=doc_class,
                period=period,
                filing_date=filing_date,
                language=language,
                title=title,
                name=name,
                source=source,
            )
        refused = st in (401, 403, 429) or (r is not None and st == 200 and _challenge(r.content))
    if not refused or not host_allowed(url):
        record_failure(firm_id, source, url, f"http {st}{ov}")
        return None
    cap = ev.unblock(url, raw=looks_binary(url, title), robots_override=robots_override)
    log(f"  unblock {url} -> {cap.http_status} {cap.payload_bytes} B ({cap.capture_id}); used {unblock_used()}")
    return store_capture(
        ev,
        man,
        cap,
        firm_id=firm_id,
        source="ir-unblock",
        doc_class=doc_class,
        period=period,
        filing_date=filing_date,
        language=language,
        title=title,
        name=name,
        url=url,
        note_extra=ov,
    )


def _store_plain(
    man: Manifest, r, *, url: str, firm_id: str, doc_class: str, period: str, filing_date: str, language: str, title: str, name: str | None, source: str = "ir"
) -> dict:
    ct = r.headers.get("content-type", "")
    fname = name or (urlparse(str(r.url)).path.rsplit("/", 1)[-1] or "index.html")
    if "pdf" in ct.lower() and not fname.lower().endswith(".pdf"):
        fname += ".pdf"
    path, sha, stored = store_payload(firm_id, source, fname, r.content, ct)
    tpath, nchars = text_now(firm_id, sha, r.content, ct, fname)
    row = {
        "path": str(path.relative_to(ROOT)),
        "sha256": sha,
        "size": len(r.content),
        "stored_size": stored,
        "url": url,
        "final_url": str(r.url),
        "http_status": 200,
        "content_type": ct.split(";")[0].strip(),
        "retrieved_utc": utcnow(),
        "firm_id": firm_id,
        "source": source,
        "doc_class": doc_class,
        "doc_type": f"{source}:{doc_class}",
        "period": period,
        "filing_date": filing_date,
        "language": language,
        "verified_id": urlparse(url).netloc,
        "doc_key": "",
        "title": (title or "")[:200],
        "text_path": tpath,
        "text_chars": nchars,
        "note": "UB plain fetch",
    }
    man.add(row)
    return row


_CHALLENGE = re.compile(rb"captcha|cf-chl|challenge-platform|Access Denied|Request unsuccessful|Incapsula|_Incapsula_", re.I)


def _challenge(body: bytes) -> bool:
    return len(body) < 60_000 and body[:5] != b"%PDF-" and bool(_CHALLENGE.search(body[:60_000]))


# --------------------------------------------------------------------------- text
def _have_pdfium() -> bool:
    try:
        import pypdfium2  # noqa: F401
    except ImportError:
        return False
    return True


def text_now(firm_id: str, sha: str, data: bytes, ct: str, fname: str) -> tuple[str, int]:
    """Text as WF extracts it. evkit's interpreter (.venv-uv) has no pypdfium2: a PDF's text is then left for `ub text`, which
    runs under the interpreter WF used and fills text_path / text_chars of UB's rows."""
    if len(data) > TEXT_MAX_BYTES:
        return "", 0
    if (data[:5] == b"%PDF-" or "pdf" in (ct or "").lower()) and not _have_pdfium():
        return "", 0
    return extract_text(firm_id, sha, data, ct, fname)


def fill_text(only_path: str = "", log=print) -> int:
    """Extract text for UB's manifest rows that have none (serial), rewriting only those rows' text_path / text_chars.
    Files over 30 MB are skipped here and done one per process (`text_big`, CORPUS_COMMON); `only_path` does one row."""
    import csv

    from .west_common import MANIFEST, MANIFEST_FIELDS, load_payload, read_manifest

    rows = read_manifest()
    n = 0
    for r in rows:
        if r.get("text_path") or not str(r.get("note", "")).startswith("UB"):
            continue
        if only_path and r["path"] != only_path:
            continue
        if not only_path and int(r.get("size") or 0) > TEXT_MAX_BYTES:
            continue
        wc.wait_for_load()
        data = load_payload(ROOT / r["path"])
        tpath, nchars = extract_text(r["firm_id"], r["sha256"], data, r["content_type"], r["path"].rsplit("/", 1)[-1])
        r["text_path"], r["text_chars"] = tpath, nchars
        n += bool(tpath)
        del data
    tmp = MANIFEST.with_suffix(".csv.tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=MANIFEST_FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in MANIFEST_FIELDS})
    tmp.replace(MANIFEST)
    log(f"[ub text] {n} files given text")
    return n


def text_big(log=print) -> int:
    """UB rows over 30 MB without text: each extracted in a process of its own (one at a time)."""
    import subprocess
    import sys

    paths = [
        r["path"] for r in wc.read_manifest() if str(r.get("note", "")).startswith("UB") and not r.get("text_path") and int(r.get("size") or 0) > TEXT_MAX_BYTES
    ]
    for pth in dict.fromkeys(paths):
        wc.wait_for_load()
        subprocess.run(["nice", "-n", "15", sys.executable, "-m", "pipeline.corpus.west_ub", "text", "--pages", pth], cwd=ROOT, check=False)
    log(f"[ub text] {len(paths)} large files processed one per process")
    return len(paths)


# --------------------------------------------------------------------------- ASML (investor.asml.com, Notified CMS)
ASML_INDEX = "https://www.asml.com/en/investors/financial-results"  # redirects to investor.asml.com/quarterly-results
ASML_FILES = "https://investor.asml.com"
_ASML_A = re.compile(r"<a\b[^>]*href=\"(/static-files/[0-9a-f-]{36})\"([^>]*)>(.*?)</a\s*>", re.S | re.I)
ASML_CLASSES = [
    (r"transcript[\s_-]*investor[\s_-]*call", "call_transcript"),
    (r"prepared[\s_-]*remarks|investor[\s_-]*call[\s_-]*script", "call_remarks"),
    (r"video[\s_-]*transcript|transcript[\s_-]*video|results[\s_-]*video[\s_-]*transcript|transcript", "call_remarks"),
    (r"press[\s_-]*conference", "earnings_slides"),
    (r"presentation", "earnings_slides"),
    (r"press[\s_-]*release", "earnings_release"),
    (r"financial[\s_-]*statements?[\s_-]*us[\s_-]*gaap", "quarterly_report"),
    (r"statutory[\s_-]*interim|interim[\s_-]*report", "interim_report"),
    (r"annual[\s_-]*report", "annual_report"),
]


def _next_q(p: str) -> str:
    y, q = int(p[:4]), int(p[-1])
    return f"{y + (q == 4)}Q{q % 4 + 1}"


def asml_docs(markup: str) -> list[dict]:
    """The quarterly-results page: one block per quarter, each opened by its 'Entire Results Package' ZIP. A document's
    period comes from its file title (title attribute), else from the other documents of its block; the page's first (featured)
    block carries no titles and is the quarter after the next block's."""
    from .west_ir import clean, period_of

    blocks: list[list[dict]] = []
    for m in _ASML_A.finditer(markup):
        attrs, text = m.group(2), clean(m.group(3))
        t = re.search(r"title=\"([^\"]+)\"", attrs)
        title = htmlmod_unescape(t.group(1)) if t else ""
        if re.search(r"entire[\s_-]*results[\s_-]*package", text, re.I) or not blocks:
            blocks.append([])
        blocks[-1].append({"url": ASML_FILES + m.group(1), "title": title, "text": text})
    out, seen = [], set()
    periods = []
    for b in blocks:
        ps = [p for p in (period_of(d["title"]) for d in b if d["title"]) if re.fullmatch(r"20\d\dQ[1-4]", p)]
        periods.append(max(set(ps), key=ps.count) if ps else "")
    for i, b in enumerate(blocks):
        if not periods[i] and i + 1 < len(periods) and periods[i + 1]:
            periods[i] = _next_q(periods[i + 1])
        for d in b:
            label = f"{d['title']} {d['text']}"
            if re.search(r"\b(zip|excel)\b|\.xlsx?\b|\.zip\b", label, re.I) or d["url"] in seen:
                continue
            cls = next((c for rx, c in ASML_CLASSES if re.search(rx, label, re.I)), "")
            if not cls:
                continue
            p = period_of(d["title"]) if d["title"] else ""
            if not re.fullmatch(r"20\d\dQ[1-4]", p or ""):
                p = periods[i]
            if cls == "interim_report" and p:
                p = p[:4] + "H1"
            date = ""
            dm = re.match(r"(20\d\d)[_-]?(\d\d)[_-]?(\d\d)", d["title"])
            if dm:
                date = f"{dm.group(1)}-{dm.group(2)}-{dm.group(3)}"
            seen.add(d["url"])
            out.append({"url": d["url"], "title": d["title"] or d["text"], "doc_class": cls, "period": p, "date": date})
    return out


def htmlmod_unescape(s: str) -> str:
    """HTML entities in a string unescaped."""
    import html

    return html.unescape(s)


# --------------------------------------------------------------------------- Notified-CMS IR sites (AMAT, MKS): /static-files/<uuid>
_NOTIFIED_A = re.compile(r"<a\b[^>]*href=\"((?:https://[a-z0-9.-]+)?/static-files/[0-9a-f-]{36})\"([^>]*)>(.*?)</a\s*>", re.S | re.I)
NOTIFIED_CLASSES = [
    (r"transcript", "call_transcript"),
    (r"published[\s_-]*script|prepared[\s_-]*remarks|call[\s_-]*script|cfo[\s_-]*commentary", "call_remarks"),
    (r"investor[\s_-]*day|analyst[\s_-]*day|investor[\s_-]*meeting", "investor_day"),
    (
        r"earnings[\s_-]*presentation|results[\s_-]*presentation|earnings[\s_-]*slides|conference[\s_-]*call[\s_-]*slides|"
        r"q[1-4][\s_-]*\d{2,4}[\s_-]*(?:earnings[\s_-]*)?presentation|presentation",
        "earnings_slides",
    ),
]


def notified_docs(markup: str, base: str) -> list[dict]:
    """Documents a Notified IR page links as /static-files/<uuid>, labelled by the file title (title attribute) and anchor;
    only call text, slides and investor-day files (releases and filings are WF's EDGAR route)."""
    from .west_ir import clean, period_of

    out, seen = [], set()
    for m in _NOTIFIED_A.finditer(markup):
        url = m.group(1) if m.group(1).startswith("http") else base.rstrip("/") + m.group(1)
        t = re.search(r"title=\"([^\"]+)\"", m.group(2))
        title = htmlmod_unescape(t.group(1)) if t else ""
        label = f"{title} {clean(m.group(3))}"
        if url in seen or re.search(r"\.(xlsx?|zip)\b|reconciliation|snapshot|10-[kq]|proxy|esg|sustainab", label, re.I):
            continue
        cls = next((c for rx, c in NOTIFIED_CLASSES if re.search(rx, label, re.I)), "")
        if not cls:
            continue
        per = period_of(label)
        if not re.fullmatch(r"20\d\d(Q[1-4]|H[12])|FY20\d\d|20\d\d", per or "") or (per[:4].isdigit() and int(per[:4]) < 2019):
            continue
        seen.add(url)
        out.append({"url": url, "title": title or clean(m.group(3)), "doc_class": cls, "period": per, "date": ""})
    return out


# --------------------------------------------------------------------------- driver
def index_capture(ev: Evkit, url: str, *, tier: str = "unblock", reuse: bool = True, today_only: bool = True):
    """An index page, captured once: a capture of the same URL and tier already in evkit's store (from today, unless
    today_only is False) is reused (no new request)."""
    from pipeline.evkit.capture import normalise_url

    if reuse:
        nurl = normalise_url(url)
        for line in reversed((ev.store.root / "index.jsonl").read_text().splitlines()):
            j = json.loads(line)
            if j.get("url") == nurl and (not today_only or str(j.get("t", "")).startswith(utcnow()[:10])) and ev.store.has(j["cid"]):
                cap = ev.store.load(j["cid"])
                if cap.http_status == 200 and cap.tier == tier:
                    return cap
    if tier == "unblock":
        return ev.unblock(url)
    if tier == "browser":
        return ev.browser(url)
    return ev.plain(url)


def run_docs(
    firm_id: str,
    docs: list[dict],
    *,
    classes: set[str] | None = None,
    language: str = "en",
    robots_override: str = "",
    max_bytes: int = 60_000_000,
    source: str = "ir",
    log=print,
) -> dict:
    """Capture and store a firm's listed documents (optionally only some classes); returns counts."""
    http, ev, man = Http(), Evkit(), Manifest()
    stats = {"candidates": len(docs), "stored": 0}
    for i, d in enumerate(docs):
        if classes and d["doc_class"] not in classes:
            continue
        if i % 10 == 0:
            wc.wait_for_load()
        try:
            got = fetch_doc(
                http,
                ev,
                man,
                url=d["url"],
                firm_id=firm_id,
                doc_class=d["doc_class"],
                period=d.get("period", ""),
                filing_date=d.get("date", "")[:10],
                language=d.get("lang", language),
                title=d.get("title", ""),
                name=d.get("name"),
                robots_override=robots_override,
                max_bytes=max_bytes,
                source=source,
                log=log,
            )
        except (BudgetSpent, wc.StopPull) as exc:
            log(f"[ub] {firm_id}: stop: {exc}")
            break
        except Exception as exc:  # one document's failure does not stop the firm
            record_failure(firm_id, source, d["url"], f"UB: {type(exc).__name__}: {exc}"[:300])
            continue
        stats["stored"] += bool(got)
    log(f"[ub] {firm_id}: {stats}; unblock used {unblock_used()}")
    return stats


def asml(classes: set[str] | None = None, limit: int | None = None, log=print) -> dict:
    """ASML's IR documents from its results index; returns counts."""
    ev = Evkit()
    cap = index_capture(ev, ASML_INDEX)
    docs = asml_docs(ev.payload(cap).decode("utf-8", "replace"))
    docs = [{**d, "name": safe_title(d["title"])} for d in docs]
    if limit:
        docs = [d for d in docs if not classes or d["doc_class"] in classes][:limit]
    return run_docs("asml", docs, classes=classes, log=log)


def robots_rows(firm_id: str) -> list[str]:
    """URLs WF recorded as 'robots.txt disallows' for a firm and did not store later (failures_west.csv)."""
    import csv

    man = {r["url"] for r in wc.read_manifest()}
    with open(ROOT / "docs" / "corpus" / "failures_west.csv", newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["firm_id"] == firm_id and "robots" in r["reason"] and r["url"]]
    return list(dict.fromkeys(r["url"] for r in rows if r["url"] not in man))


def robots_candidates(firm_id: str, log=print) -> dict:
    """WF's candidates for a firm (raw/filings/west/_state/ir_<firm>_candidates.json: class, period, date as WF read them) that
    robots.txt kept WF from fetching, fetched under ROBOTS_OVERRIDE."""
    want = robots_rows(firm_id)
    cands = {c["url"]: c for c in json.loads((STATE / f"ir_{firm_id}_candidates.json").read_text())}
    docs = []
    for u in want:
        c = cands.get(u, {"url": u, "title": "", "doc_class": "ir_other", "period": "", "date": ""})
        date = str(c.get("date") or "")
        dm = re.match(r"(20\d\d)[/.-](\d\d)[/.-](\d\d)", date)
        docs.append({**c, "date": f"{dm.group(1)}-{dm.group(2)}-{dm.group(3)}" if dm else ""})
    log(f"[ub] {firm_id}: {len(docs)} robots-disallowed URLs to fetch")
    return run_docs(firm_id, docs, robots_override=ROBOTS_OVERRIDE, log=log)


TRANSCRIPTS = ROOT / "docs" / "data_requests" / "transcripts_to_pull_west.csv"


def ub_call_text_by_period(firms: list[dict], manifest: list[dict]) -> dict[tuple[str, str], list[dict]]:
    """UB's call-text manifest rows placed on their firm's period end exactly as the coverage record places them."""
    from datetime import date

    from .west_coverage import CLASS_GROUP, WINDOW, _before, _parse_date, _snap, doc_period_end, expected_rows, url_date

    out: dict[tuple[str, str], list[dict]] = {}
    fmap = {f["id"]: f for f in firms}
    for r in manifest:
        note = str(r.get("note", ""))
        if not (note.startswith("UB") or "UB reclass" in note) or CLASS_GROUP.get(r.get("doc_class", "")) != "call_text":
            continue
        f = fmap.get(r["firm_id"])
        if not f:
            continue
        fye = int(f.get("fye", 12))
        ends = sorted({e["period_end"] for e in expected_rows(f, WINDOW[1]) if e["period_end"]})
        pe = doc_period_end(r, fye)
        snapped = _snap(pe, ends) if pe else None
        if snapped is None:
            fd = _parse_date(r.get("filing_date", "")) or url_date(r.get("url", ""))
            snapped = _before(fd, ends) if isinstance(fd, date) else None
        if snapped:
            out.setdefault((r["firm_id"], snapped.isoformat()), []).append(r)
    return out


def update_transcript_list(firms: list[dict], log=print) -> int:
    """Rows of docs/data_requests/transcripts_to_pull_west.csv that UB filled: status pulled_by_UB, saved_as the raw path(s).
    No row is deleted; rows UB did not fill are left as they are."""
    import csv

    placed = ub_call_text_by_period(firms, wc.read_manifest())
    with open(TRANSCRIPTS, newline="", encoding="utf-8") as fh:
        rd = csv.DictReader(fh)
        fields, rows = rd.fieldnames, list(rd)
    if fields is None:
        raise ValueError(f"{TRANSCRIPTS}: no header row")
    n = 0
    for r in rows:
        docs = placed.get((r["firm_id"], r["period_end"]))
        if not docs:
            continue
        r["status"] = "pulled_by_UB"
        r["saved_as"] = ";".join(d["path"] for d in docs)
        r["source_url"] = r.get("source_url") or docs[0]["url"]
        n += 1
    with open(TRANSCRIPTS, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, quoting=csv.QUOTE_ALL, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    log(f"[ub] transcript list: {n} rows pulled_by_UB")
    return n


NOTIFIED_SITES = {"amat": "https://ir.appliedmaterials.com/", "mks": "https://investor.mks.com/events-and-presentations"}


def notified(firm_id: str, pages: list[str] | None = None, log=print) -> dict:
    """A firm's documents from its IR pages (NOTIFIED_SITES); returns counts."""
    ev = Evkit()
    docs: list[dict] = []
    for page in pages or [NOTIFIED_SITES[firm_id]]:
        cap = index_capture(ev, page)
        p = urlparse(page)
        docs += notified_docs(ev.payload(cap).decode("utf-8", "replace"), f"{p.scheme}://{p.netloc}")
    docs = list({d["url"]: {**d, "name": safe_title(d["title"])} for d in docs}.values())
    log(f"[ub] {firm_id}: {len(docs)} documents listed")
    return run_docs(firm_id, docs, log=log)


def safe_title(title: str) -> str | None:
    """A file name from a document title ('.../static-files/<uuid>' URLs carry none)."""
    t = re.sub(r"\.pdf$", "", (title or "").strip(), flags=re.I)
    return (wc.safe_name(t, 100) + ".pdf") if t else None


def main(argv: list[str] | None = None) -> None:
    """Command line for the UB pull."""
    import argparse

    ap = argparse.ArgumentParser(prog="west_ub")
    ap.add_argument("cmd")
    ap.add_argument("--classes", default="")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--firms", default="")
    ap.add_argument("--pages", default="")
    a = ap.parse_args(argv)
    set_payload_budget()
    unblock_start()
    classes = set(a.classes.split(",")) if a.classes else None
    if a.cmd == "asml":
        asml(classes, a.limit or None)
    elif a.cmd == "notified":
        for fid in a.firms.split(","):
            notified(fid, [u for u in a.pages.split(",") if u] or None)
    elif a.cmd == "robots":
        for fid in a.firms.split(","):
            robots_candidates(fid)
    elif a.cmd == "transcripts":
        from .west import load_cfg, ordered_firms

        update_transcript_list(ordered_firms(load_cfg(), None))
    elif a.cmd == "asml_annual":
        asml_annual([int(y) for y in (a.pages or "2019,2020,2021,2022,2023,2024").split(",")])
    elif a.cmd == "hkex":
        hkex("asmpt", "00522")
    elif a.cmd == "logmi":
        for fid in a.firms.split(","):
            logmi(fid)
    elif a.cmd == "dart":
        for fid in a.firms.split(","):
            dart(fid, tuple(a.classes.split(",")) if a.classes else ("A001", "A002", "A003"))
    elif a.cmd == "skhynix":
        skhynix()
    elif a.cmd == "infineon":
        infineon()
    elif a.cmd == "kokusai":
        kokusai()
    elif a.cmd == "schneider":
        schneider()
    elif a.cmd == "disco":
        disco()
    elif a.cmd == "big":
        big_files()
    elif a.cmd == "reclass_qa":
        reclass_accretech_qa()
    elif a.cmd == "text":
        fill_text(a.pages)
    elif a.cmd == "text_big":
        text_big()
    elif a.cmd == "status":
        print(json.dumps({"unblock_used": unblock_used(), "payload_added": payload_added(), "free_gb": round(wc.free_gb(), 1)}))
    else:
        raise SystemExit(f"unknown command {a.cmd}")


# --------------------------------------------------------------------------- ASML annual reports (accordion years load by AJAX)
ASML_ANNUAL = "https://investor.asml.com/annual-reports"
ASML_ANNUAL_AJAX = "https://investor.asml.com/ajax-annual-report-{year}"
ASML_ANNUAL_KEEP = [
    (r"(?:annual|integrated)\s+report\s+based\s+on\s+us\s*gaap", "annual_report", "usgaap"),
    (r"(?:annual|integrated)\s+report\s+based\s+on\s+ifrs", "annual_report", "ifrs"),
    (r"statutory\s+interim\s+report", "interim_report", "interim"),
]


def asml_annual_docs(markup: str) -> list[dict]:
    """The annual-reports page (and each year's AJAX fragment): the US GAAP and IFRS annual reports and the statutory interim
    report of each year, labelled by the anchor text ('2025 Annual Report based on IFRS')."""
    from .west_ir import clean

    out, seen = [], set()
    for m in re.finditer(r"<a\b[^>]*href=\"((?:https://investor\.asml\.com)?/static-files/[0-9a-f-]{36})\"[^>]*>(.*?)</a\s*>", markup, re.S | re.I):
        url = m.group(1) if m.group(1).startswith("http") else ASML_FILES + m.group(1)
        label = clean(m.group(2))
        y = re.search(r"\b(20\d\d)\b", label)
        hit = next(((c, k) for rx, c, k in ASML_ANNUAL_KEEP if re.search(rx, label, re.I)), None)
        if not y or not hit or url in seen or int(y.group(1)) < 2018:
            continue
        seen.add(url)
        cls, kind = hit
        per = f"{y.group(1)}H1" if cls == "interim_report" else f"FY{y.group(1)}"
        out.append(
            {
                "url": url,
                "title": label,
                "doc_class": cls,
                "period": per,
                "date": "",
                "name": f"ASML_{y.group(1)}_{kind}_{'interim_report' if kind == 'interim' else 'annual_report'}.pdf",
            }
        )
    return out


def asml_annual(years: list[int], log=print) -> dict:
    """ASML's annual reports for the given years; returns counts."""
    ev = Evkit()
    docs = asml_annual_docs(ev.payload(index_capture(ev, ASML_ANNUAL, today_only=False)).decode("utf-8", "replace"))
    for y in years:
        cap = index_capture(ev, ASML_ANNUAL_AJAX.format(year=y), today_only=False)
        if cap.http_status == 200:
            docs += asml_annual_docs(ev.payload(cap).decode("utf-8", "replace"))
        else:
            record_failure("asml", "ir", cap.url, f"annual-report AJAX: http {cap.http_status}")
    docs = list({d["url"]: d for d in docs}.values())
    log(f"[ub] asml annual: {len(docs)} documents listed")
    return run_docs("asml", docs, log=log)


# --------------------------------------------------------------------------- Japanese fiscal labels (Logmi titles)
_ZEN = str.maketrans("０１２３４５６７８９", "0123456789")
_JP_KI = re.compile(r"(20\d\d)年(\d{1,2})月期")
_JP_Q = re.compile(r"第\s*([1-4])\s*四半期|([1-4])Q|Q([1-4])", re.I)


def jp_period(title: str) -> str:
    """'2025年3月期 第3四半期決算説明会' -> '2025Q3' (fiscal year named by its end, as the coverage record counts it);
    '2025年3月期 決算説明会' / '通期' -> '2025Q4'; '中間' / '上期' -> '2025Q2'; '' when the title names no fiscal year."""
    t = (title or "").translate(_ZEN)
    m = _JP_KI.search(t)
    if not m:
        return ""
    q = _JP_Q.search(t[m.end() :] or t)
    if q:
        return f"{m.group(1)}Q{next(g for g in q.groups() if g)}"
    if re.search(r"中間|上期|上半期", t):
        return f"{m.group(1)}Q2"
    return f"{m.group(1)}Q4"


# --------------------------------------------------------------------------- HKEX (ASMPT annual / interim reports)
HKEX = "https://www1.hkexnews.hk"
HKEX_T2 = {"40100": "annual_report", "40200": "interim_report"}


def hkex_items(payload: str) -> list[dict]:
    """titleSearchServlet's answer: {"result": "<JSON list as a string>"} with FILE_LINK, TITLE, DATE_TIME (dd/mm/yyyy hh:mm)."""
    j = json.loads(payload)
    res = j.get("result") or "[]"
    items = json.loads(res) if isinstance(res, str) else res
    out = []
    for it in items or []:
        d = re.match(r"(\d\d)/(\d\d)/(20\d\d)", it.get("DATE_TIME", ""))
        out.append(
            {
                "url": HKEX + it["FILE_LINK"],
                "title": htmlmod_unescape(re.sub(r"<[^>]+>", " ", it.get("TITLE", ""))).strip(),
                "date": f"{d.group(3)}-{d.group(2)}-{d.group(1)}" if d else "",
                "code": it.get("STOCK_CODE", ""),
            }
        )
    return out


def hkex_report_period(cls: str, title: str, date: str) -> str:
    """'Annual Report 2018' -> FY2018; 'Interim Report 2019' -> 2019H1; else from the release date (an annual report is
    released in the following spring, an interim report in the same year's second half)."""
    y = re.search(r"\b(20\d\d)\b", title)
    year = int(y.group(1)) if y else (int(date[:4]) - (cls == "annual_report") if date else 0)
    if not year:
        return ""
    return f"FY{year}" if cls == "annual_report" else f"{year}H1"


def hkex(firm_id: str, code: str, frm: str = "20190101", log=print) -> dict:
    """The firm's HKEX annual and interim reports (English), 1 request / 3.5 s (Http's HKEX gap). Listing JSON is kept in
    raw/filings/west/_state; documents already in the manifest for the same class and period are not fetched again."""
    from datetime import UTC, datetime

    http = Http()
    r = http.get(f"{HKEX}/search/prefix.do", params={"callback": "callback", "lang": "EN", "type": "A", "name": code, "market": "SEHK"})
    m = re.search(r"\"stockId\"\s*:\s*(\d+)\s*,\s*\"code\"\s*:\s*\"0*" + code.lstrip("0") + '"', r.text)
    if not m:
        raise RuntimeError(f"HKEX stockId for {code} not found")
    sid = m.group(1)
    have = {(x["doc_class"], re.sub(r"^FY|H1$", "", x["period"])) for x in wc.read_manifest() if x["firm_id"] == firm_id}
    docs = []
    for t2, cls in HKEX_T2.items():
        r = http.get(
            f"{HKEX}/search/titleSearchServlet.do",
            params={
                "sortDir": "0",
                "sortByOptions": "DateTime",
                "category": "0",
                "market": "SEHK",
                "stockId": sid,
                "documentType": "-1",
                "fromDate": frm,
                "toDate": datetime.now(UTC).strftime("%Y%m%d"),
                "title": "",
                "searchType": "1",
                "t1code": "40000",
                "t2Gcode": "-2",
                "t2code": t2,
                "rowRange": "100",
                "lang": "E",
            },
        )
        (STATE / f"hkex_{firm_id}_{t2}.json").write_text(r.text)
        for it in hkex_items(r.text):
            if not it["url"].lower().endswith(".pdf"):
                continue
            per = hkex_report_period(cls, it["title"], it["date"])
            # only the gaps: a class/period the IR pull already holds is skipped
            if (cls, re.sub(r"^FY|H1$", "", per)) in have:
                continue
            docs.append({"url": it["url"], "title": it["title"], "doc_class": cls, "period": per, "date": it["date"]})
    log(f"[ub] {firm_id} hkex: {len(docs)} reports not yet held")
    return run_docs(firm_id, docs, source="hkex", max_bytes=200_000_000, log=log)


# --------------------------------------------------------------------------- Logmi Finance (Japanese results-briefing write-ups)
# Company ids are looked up, never derived from the ticker; each is checked against the securities code printed on its page.
LOGMI = "https://finance.logmi.jp"
LOGMI_IDS = {"disco": ("656", "6146"), "kokusai": ("4214", "6525")}
_LOGMI_QA = re.compile(r"質疑応答|Q&A")
_LOGMI_BRIEF = re.compile(r"決算説明会|説明会|書き起こし|決算|業績|IR")
_LOGMI_EXCL = re.compile(r"広告|PR記事|セミナー告知")


def logmi_links(markup: str) -> list[dict]:
    """Articles linked from a Logmi company page (anchors as served; ids are never enumerated)."""
    from .west_ir import clean

    out, seen = [], set()
    for m in re.finditer(r"<a\b[^>]*href=\"((?:https://finance\.logmi\.jp)?/articles/(\d+))\"[^>]*>(.*?)</a\s*>", markup, re.S | re.I):
        url = LOGMI + "/articles/" + m.group(2)
        title = clean(m.group(3))
        if url in seen or not title or _LOGMI_EXCL.search(title):
            continue
        seen.add(url)
        cls = "qa_summary" if _LOGMI_QA.search(title) else ("call_transcript" if _LOGMI_BRIEF.search(title) else "")
        out.append({"url": url, "title": title, "doc_class": cls, "period": jp_period(title)})
    return out


def logmi_article_date(markup: str) -> str:
    """An article's publication date (YYYY-MM-DD) from its markup, or ""."""
    m = re.search(r"\"datePublished\"\s*:\s*\"(20\d\d-\d\d-\d\d)", markup) or re.search(r"(20\d\d)[./年](\d{1,2})[./月](\d{1,2})", markup)
    if not m:
        return ""
    if m.lastindex == 1:
        return m.group(1)
    return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"


# --------------------------------------------------------------------------- the five files WF skipped over its 40 MB cap
BIG_FILES = [
    {
        "firm": "asmi",
        "url": "https://www.asm.com/media/3skhiimk/asm-2025-annual-report.pdf",
        "doc_class": "annual_report",
        "period": "FY2025",
        "title": "ASM 2025 annual report",
    },
    {
        "firm": "asmi",
        "url": "https://www.asm.com/downloads/232221-annual-interim-reports/annual-report-2025",
        "doc_class": "annual_report",
        "period": "FY2025",
        "title": "Annual report 2025 (downloads page link)",
    },
    {
        "firm": "ferrotec",
        "url": "https://www.ferrotec.co.jp/php/download.php?f=en/5fdaf4a48400c.pdf",
        "doc_class": "earnings_slides",
        "period": "2021Q2",
        "date": "2020-12-17",
        "title": "Business Strategy for the Second Quarter of FY3/21",
    },
    # keynotes, not results material: kept under their own class (not counted as results slides)
    {
        "firm": "nvidia",
        "url": "https://s201.q4cdn.com/141608511/files/doc_events/2026/Jun/01/JHH-Computex-2026-Keynote.pdf",
        "doc_class": "keynote_slides",
        "period": "2026",
        "date": "2026-05-31",
        "title": "GTC Taipei 2026 Keynote",
    },
    {
        "firm": "nvidia",
        "url": "https://s201.q4cdn.com/141608511/files/doc_presentations/2024/June/NVIDIA-Computex-2024-Keynote.pdf",
        "doc_class": "keynote_slides",
        "period": "2024",
        "date": "2024-06-02",
        "title": "Computex 2024 Keynote",
    },
]


def dart(firm_id: str, types: tuple[str, ...] = ("A001", "A002", "A003"), log=print) -> dict:
    """The firm's periodic reports on DART (사업 / 반기 / 분기보고서, 2019 on), as the PDF DART renders: the report list (not
    robots-disallowed), then per report the viewer page (for the document number), the download page (for the PDF link) and
    the PDF, all three under the robots override. Reports whose class and period the manifest already holds are skipped."""
    from datetime import UTC, datetime

    http, ev, man = Http(), Evkit(), Manifest()
    Http.GAPS = {**Http.GAPS, "dart.fss.or.kr": 3.1}
    name = DART_FIRMS[firm_id]
    url = f"{DART}/dsab007/detailSearch.ax"
    if not http.allowed(url):
        record_failure(firm_id, "dart", url, "robots.txt disallows the report list")
        return {"candidates": 0, "stored": 0}
    rows: list[dict] = []
    for page in range(1, 6):
        form = {
            "currentPage": str(page),
            "maxResults": "100",
            "maxLinks": "10",
            "sort": "date",
            "series": "desc",
            "option": "corp",
            "textCrpNm": name,
            "startDate": "20190101",
            "endDate": datetime.now(UTC).strftime("%Y%m%d"),
            "publicType": list(types),
        }
        r = http.get(url, method="POST", data=form)
        (STATE / f"dart_{firm_id}_p{page}.html").write_bytes(r.content)
        got = dart_list(r.text)
        rows += got
        if len(got) < 100:
            break
    rows = [x for x in rows if not x["corp_name"] or x["corp_name"].replace(" ", "") == name.replace(" ", "")]
    have = {(x["doc_class"], x["period"]) for x in wc.read_manifest() if x["firm_id"] == firm_id}
    stats = {"candidates": 0, "stored": 0}
    for x in rows:
        cls, per = dart_period(x["name"])
        if not cls or (cls, per) in have:
            continue
        stats["candidates"] += 1
        wc.wait_for_load()
        try:
            v = ev.plain(f"{DART}/dsaf001/main.do?rcpNo={x['rcp_no']}", ROBOTS_OVERRIDE)
            dcm = dart_dcm_no(ev.payload(v).decode("utf-8", "replace")) if v.http_status == 200 else ""
            if not dcm:
                record_failure(firm_id, "dart", v.url, f"viewer: http {v.http_status}, no document number")
                continue
            d = ev.plain(f"{DART}/pdf/download/main.do?rcp_no={x['rcp_no']}&dcm_no={dcm}", ROBOTS_OVERRIDE)
            pdf = dart_pdf_link(ev.payload(d).decode("utf-8", "replace")) if d.http_status == 200 else ""
            if not pdf:
                record_failure(firm_id, "dart", d.url, f"download page: http {d.http_status}, no PDF link")
                continue
            # DART serves the PDF only to a request that comes from its download page (empty 200 otherwise)
            wc.guard_disk(20_000_000)
            cap = ev.plain(pdf, ROBOTS_OVERRIDE, referer=d.url)
            stored = store_capture(
                ev,
                man,
                cap,
                firm_id=firm_id,
                source="dart",
                doc_class=cls,
                period=per,
                filing_date=x["date"],
                language="ko",
                title=f"{x['name']} (DART {x['rcp_no']})",
                name=f"{firm_id}_{per}_{cls}.pdf",
                url=pdf,
                verified_id=f"dart:{x['corp_code']}",
                note_extra="; robots override: " + ROBOTS_OVERRIDE,
            )
        except (BudgetSpent, wc.StopPull) as exc:
            log(f"[ub] {firm_id} dart: stop: {exc}")
            break
        except Exception as exc:
            record_failure(firm_id, "dart", x["rcp_no"], f"UB: {type(exc).__name__}: {exc}"[:300])
            continue
        if stored:
            have.add((cls, per))
            stats["stored"] += 1
    log(f"[ub] {firm_id} dart: {stats}; listed {len(rows)}")
    return stats


# --------------------------------------------------------------------------- SK hynix IR (homeapi.skhynix.com board API)
# skhynix.com's IR pages are a Nuxt app (the HTML holds no list; the site answers 403 to a headless browser); the app reads
# https://homeapi.skhynix.com/board/list (bcode 105 = 실적발표, earnings release), which answers a plain request, and the
# files sit on the board's CDN (cdnUrl + fileUrlN). Audio files (.mp3) are out of scope.
SKH_API = "https://homeapi.skhynix.com/board/list"
_SKH_DATE = re.compile(r"([A-Z][a-z]{2})\s+(\d{1,2}),\s*(20\d\d)")
_MON = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}


def skhynix_docs(board: dict, since: str = "2019-01-01") -> list[dict]:
    """Earnings-release board items: presentation PDFs (earnings_slides), press-release PDFs (earnings_release) and the
    newsroom result article linked as prLink (earnings_release), for events on or after `since`."""
    out = []
    cdn = (board.get("cdnUrl") or "").rstrip("/")
    for it in board.get("list") or []:
        m = _SKH_DATE.search(it.get("eventDate") or "")
        date = f"{m.group(3)}-{_MON[m.group(1)]:02d}-{int(m.group(2)):02d}" if m else ""
        fy = re.search(r"FY\s*(20\d\d)", it.get("title") or "")
        if not date or date < since or not fy or not it.get("quarter"):
            continue
        per = f"{fy.group(1)}Q{it['quarter']}"
        for i in range(1, 6):
            name, url = it.get(f"fileName{i}"), it.get(f"fileUrl{i}")
            if not name or not url or not name.lower().endswith(".pdf"):
                continue
            cls = "earnings_release" if re.search(r"press[\s_]*release", name, re.I) else "earnings_slides"
            out.append({"url": cdn + url, "title": name, "doc_class": cls, "period": per, "date": date, "name": safe_title(name)})
        if it.get("prLink"):
            out.append(
                {
                    "url": it["prLink"],
                    "title": f"{it.get('title')} (newsroom)",
                    "doc_class": "earnings_release",
                    "period": per,
                    "date": date,
                    "name": f"skhynix_{per}_newsroom.html",
                }
            )
    return out


def skhynix(log=print) -> dict:
    """SK hynix's IR documents from its board API; returns counts."""
    http = Http()
    if not http.allowed(SKH_API):
        record_failure("skhynix", "ir", SKH_API, "robots.txt disallows")
        return {"candidates": 0, "stored": 0}
    r = http.get(
        SKH_API,
        params={"bcode": "105", "lang": "ENG", "page": "1", "pageSize": "200"},
        headers={"Origin": "https://www.skhynix.com", "Referer": "https://www.skhynix.com/ir/UI-FR-IR06"},
    )
    (STATE / "skhynix_board105.json").write_bytes(r.content)
    docs = skhynix_docs(r.json())
    log(f"[ub] skhynix: {len(docs)} documents listed")
    return run_docs("skhynix", docs, log=log)


# --------------------------------------------------------------------------- Infineon financial results (rendered list)
IFX_RESULTS = "https://www.infineon.com/about/investor/reports-presentations/financial-results"


def ifx_fq(month: int, year: int) -> str:
    """A results release month -> the fiscal quarter it reports (fiscal year to September: Nov Y -> Y Q4, Feb Y -> Y Q1)."""
    return f"{year}Q{ {1: 1, 2: 1, 3: 1, 4: 2, 5: 2, 6: 2, 7: 3, 8: 3, 9: 3, 10: 4, 11: 4, 12: 4}[month] }"


def infineon_docs(markup: str, since_fy: int = 2019) -> list[dict]:
    """Documents of the rendered financial-results page, classed and dated by file name: infxx/infpr<YYYYMM> results
    releases, q<N>-fy<YY> investor presentations, analyst-call decks and introductory statements, half-year reports."""
    out, seen = [], set()
    for href in re.findall(r"href=\"([^\"]*\.pdf)\"", markup):
        url = href if href.startswith("http") else "https://www.infineon.com" + href
        name = url.rsplit("/", 1)[-1].lower()
        if url in seen:
            continue
        date = ""
        dm = re.match(r"(20\d\d)-(\d\d)-(\d\d)-", name)
        if dm:
            date = f"{dm.group(1)}-{dm.group(2)}-{dm.group(3)}"
        q = re.search(r"-q([1-4])-fy(\d\d)-", name)
        m = re.match(r"inf(?:xx|pr)(20\d\d)(\d\d)-", name)
        if m:
            cls, per = "earnings_release", ifx_fq(int(m.group(2)), int(m.group(1)))
        elif q and "intro-statement" in name:
            cls, per = "call_remarks", f"20{q.group(2)}Q{q.group(1)}"
        elif q and "analyst-call" in name:
            cls, per = "earnings_slides", f"20{q.group(2)}Q{q.group(1)}"
        elif q and "investor-presentation" in name:
            cls, per = "earnings_slides", f"20{q.group(2)}Q{q.group(1)}"
        elif "half-year-financial-report" in name:
            y = re.search(r"(20\d\d)", name)
            assert y is not None, f"half-year report without a year: {name}"
            cls, per = "interim_report", f"{y.group(1)}H1"
        else:
            continue
        if int(per[:4]) < since_fy:
            continue
        seen.add(url)
        out.append({"url": url, "title": name, "doc_class": cls, "period": per, "date": date, "name": name})
    return out


def infineon(log=print) -> dict:
    """The financial-results list is drawn client-side: evkit's browser tier renders it once (the capture is reused the same
    day); documents are then fetched plain."""
    ev = Evkit()
    cap = index_capture(ev, IFX_RESULTS, tier="browser")
    docs = infineon_docs(ev.payload(cap).decode("utf-8", "replace"))
    log(f"[ub] infineon: {len(docs)} documents listed")
    return run_docs("infineon", docs, log=log)


# --------------------------------------------------------------------------- Kokusai IR library (eir-parts data file)
# The library page (kokusai-electric.com/en/ir/library/result) is drawn by eir-parts' script from a JSONP data file on
# ssl4.eir-parts.net (robots-disallowed; fetched under ROBOTS_OVERRIDE, which covers Kokusai's eir-parts documents).
KOKUSAI_LIB = "https://www.kokusai-electric.com/en/ir/library/result"
KOKUSAI_DATA = "https://ssl4.eir-parts.net/V4Public/eir/6525/en/announcement/announcement_1.js"
_ORDQ = {"first": 1, "second": 2, "third": 3, "fourth": 4}


def kokusai_period(title: str, fiscal_ym: str = "", quarter: str = "") -> str:
    """fiscal_ym 202603 + quarter 3 -> 2026Q3 (quarter 0 = full year -> Q4); else from the title: 'First Quarter of the
    Fiscal Year Ending March 2027' -> 2027Q1, 'Fiscal Year Ended March 2026' -> 2026Q4."""
    if re.fullmatch(r"20\d\d03", fiscal_ym or "") and quarter in ("0", "1", "2", "3", "4"):
        return f"{fiscal_ym[:4]}Q{quarter if quarter != '0' else 4}"
    m = re.search(
        r"(?:(first|second|secound|third|fourth)\s+quarter\s+of\s+the\s+)?fiscal\s+year\s+end(?:ing|ed)\s+"
        r"(?:march\s+(?:31,\s*)?)?(20\d\d)",
        title or "",
        re.I,
    )
    if not m:
        return ""
    q = _ORDQ.get((m.group(1) or "fourth").lower().replace("secound", "second"), 4)
    return f"{m.group(2)}Q{q}"


def kokusai_docs(payload: str) -> list[dict]:
    """Kokusai Electric's documents from its JSONP announcement feed."""
    s = payload.lstrip("\ufeff")
    j = json.loads(s[s.index("(") + 1 : s.rindex(")")])
    out, seen = [], set()
    for it in j.get("item") or []:
        url, title = it.get("link") or "", " ".join((it.get("title") or "").split())
        if not url.lower().endswith(".pdf") or url in seen:
            continue
        if title.startswith("[Presentation Text]"):
            cls = "call_transcript"
        elif title.startswith("[Q&A Text]"):
            cls = "qa_summary"
        elif title.startswith("Financial Briefings for"):
            cls = "earnings_slides"
        elif re.match(r"(\[Summary\] )?(Summary of )?Consolidated Financial Results for", title):
            cls = "tanshin"
        else:
            continue
        per = kokusai_period(title, it.get("fiscal_ym", ""), str(it.get("quarter", "")))
        dm = re.match(r"(20\d\d)\.(\d\d)\.(\d\d)", it.get("format_date") or "")
        seen.add(url)
        out.append(
            {
                "url": url,
                "title": title,
                "doc_class": cls,
                "period": per,
                "date": f"{dm.group(1)}-{dm.group(2)}-{dm.group(3)}" if dm else "",
                "name": url.split("/doc/6525/", 1)[-1].replace("/", "_"),
            }
        )
    return out


def kokusai(log=print) -> dict:
    """Kokusai Electric's IR documents; returns counts."""
    ev = Evkit()
    index_capture(ev, KOKUSAI_LIB, tier="browser")  # the rendered page, kept as the record of what it lists
    cap = ev.plain(KOKUSAI_DATA, ROBOTS_OVERRIDE)
    (STATE / "kokusai_announcement_1.js").write_bytes(ev.payload(cap))
    docs = kokusai_docs(ev.payload(cap).decode("utf-8", "replace"))
    log(f"[ub] kokusai: {len(docs)} documents listed")
    return run_docs("kokusai", docs, robots_override=ROBOTS_OVERRIDE, log=log)


# --------------------------------------------------------------------------- Schneider Electric financial results
# se.com's results page is a client app whose state (embedded in the served and rendered HTML) lists every results file as
# https://se.com/ww/en/assets/564/document/<id>/<name>.pdf; class and period come from the file name.
SE_RESULTS = "https://www.se.com/ww/en/about-us/investor-relations/financial-results/"
_SE_PART = [
    (r"first quarter|\bq1\b|first quarterly", "Q1"),
    (r"half year|\bhy\b|first semester|\bq2\b|\bh1\b", "Q2"),
    (r"third quarter|\bq3\b", "Q3"),
    (r"full year|\bfy\b|annual|\bq4\b", "Q4"),
]  # matched on the name, dashes as spaces


def schneider_docs(markup: str, since: int = 2018) -> list[dict]:
    """Schneider Electric's results PDFs listed in its page markup, from `since` on."""
    out, seen = [], set()
    for m in re.finditer(r"(?:https?://(?:www\.)?se\.com)?(/ww/en/assets/564/document/\d+/([^?\"\\\s]+?\.pdf))", markup):
        url, name = "https://www.se.com" + m.group(1), m.group(2).lower()
        if url in seen or "sustainability" in name or "historical" in name:
            continue
        words = re.sub(r"[-_.]", " ", name)
        if "transcript" in name:
            cls = "call_transcript"
        elif re.match(r"(\d+ )?(release|revenues)\b", words):
            cls = "earnings_release"
        elif re.match(r"(\d+ )?presentation\b", words):
            cls = "earnings_slides"
        elif re.match(r"(\d+ )?accounts\b", words):
            cls = "interim_report" if re.search(r"half year|\bhy\b", words) else "annual_report"
        else:
            continue
        y = [int(x) for x in re.findall(r"(?<!\d)(20\d\d)(?!\d)", words)]
        part = next((q for rx, q in _SE_PART if re.search(rx, words)), "")
        if not y or not part or max(y) < since:
            continue
        year = max(y)
        per = f"FY{year}" if cls == "annual_report" else (f"{year}H1" if cls == "interim_report" else f"{year}{part}")
        seen.add(url)
        out.append({"url": url, "title": name, "doc_class": cls, "period": per, "date": "", "name": name})
    return out


def schneider(log=print) -> dict:
    """Schneider Electric's results documents; returns counts."""
    ev = Evkit()
    cap = index_capture(ev, SE_RESULTS, tier="browser", today_only=False)
    docs = schneider_docs(ev.payload(cap).decode("utf-8", "replace"))
    log(f"[ub] schneider: {len(docs)} documents listed")
    return run_docs("schneider", docs, log=log)


# --------------------------------------------------------------------------- DISCO results presentations (rendered list)
DISCO_PRES = "https://www.disco.co.jp/eg/ir/library/presentation.html"


def disco_docs(markup: str, since: str = "2019-01-01") -> list[dict]:
    """'Presentation for FY2026 2Q Financial Results' (DISCO names a fiscal year by its April start: FY2026 ends March
    2027 -> coverage label 2027Q2); '(with notes)' -> call_remarks, else earnings_slides; date from doc/film/<yyyymmdd>."""
    from .west_ir import clean

    out, seen = [], set()
    for m in re.finditer(r"<a\b[^>]*href=\"([^\"]*doc/film/(\d{8})[^\"]*\.pdf)\"[^>]*>(.*?)</a\s*>", markup, re.S | re.I):
        url = m.group(1) if m.group(1).startswith("http") else "https://www.disco.co.jp/eg/ir/library/" + m.group(1).lstrip("./")
        title, d = clean(m.group(3)), m.group(2)
        date = f"{d[:4]}-{d[4:6]}-{d[6:]}"
        fy = re.search(r"FY\s*(20\d\d)\s*(?:([1-4])Q)?", title)
        if url in seen or not fy or date < since:
            continue
        seen.add(url)
        cls = "call_remarks" if re.search(r"with notes|_note\.pdf", f"{title} {url}", re.I) else "earnings_slides"
        out.append(
            {"url": url, "title": title, "doc_class": cls, "period": f"{int(fy.group(1)) + 1}Q{fy.group(2) or 4}", "date": date, "name": url.rsplit("/", 1)[-1]}
        )
    return out


def disco(log=print) -> dict:
    """DISCO's presentation documents; returns counts."""
    ev = Evkit()
    cap = index_capture(ev, DISCO_PRES, tier="browser", today_only=False)
    docs = disco_docs(ev.payload(cap).decode("utf-8", "replace"))
    log(f"[ub] disco: {len(docs)} documents listed")
    return run_docs("disco", docs, log=log)


def big_files(log=print) -> int:
    """Stored as served; text extraction is left to `ub text` (each file over 30 MB in a process of its own). evkit's http
    tier with the robots override (the q4cdn rows were robots rows in WF's first pass); a capture already in the store is
    reused rather than fetched again."""
    ev, man = Evkit(), Manifest()
    n = 0
    for d in BIG_FILES:
        if man.seen(d["url"]):
            continue
        wc.guard_disk(120_000_000)
        cap = index_capture(ev, d["url"], tier="http", today_only=False) if "q4cdn" in d["url"] else None
        if cap is None:
            cap = ev.plain(d["url"], ROBOTS_OVERRIDE if "q4cdn" in d["url"] else "")
        row = store_capture(
            ev,
            man,
            cap,
            firm_id=d["firm"],
            source="ir",
            doc_class=d["doc_class"],
            period=d["period"],
            filing_date=d.get("date", ""),
            title=d["title"],
            url=d["url"],
            name=safe_title(d["title"]),
            note_extra=("; robots override: " + ROBOTS_OVERRIDE) if "q4cdn" in d["url"] else "",
        )
        log(f"[ub] big file {d['url']} -> {cap.http_status} {cap.payload_bytes} B stored={bool(row)}")
        n += bool(row)
    return n


# --------------------------------------------------------------------------- DART (Korea): periodic reports, robots override
# dart.fss.or.kr's robots.txt disallows /dsaf001/ (the report viewer), /report/ and /pdf/download/; they are fetched under
# ROBOTS_OVERRIDE for SK hynix, Samsung and Hanmi. The report list (/dsab007/detailSearch.ax) is not disallowed. 1 request / 3.1 s.
DART = "https://dart.fss.or.kr"
DART_FIRMS = {"skhynix": "SK하이닉스", "samsung": "삼성전자", "hanmi": "한미반도체"}
DART_TYPES = {"A001": "annual_report", "A002": "interim_report", "A003": "quarterly_report"}
_DART_ROW = re.compile(r"rcpNo=(\d{14})[^>]*>(.*?)</a>", re.S)


def dart_list(markup: str) -> list[dict]:
    """Rows of a detailSearch.ax result page: receipt number, report name ('사업보고서 (2023.12)'), corp code, date."""
    from .west_ir import clean

    out, seen = [], set()
    for tr in re.findall(r"<tr\b.*?</tr>", markup, re.S | re.I):
        m = _DART_ROW.search(tr)
        if not m or m.group(1) in seen:
            continue
        name = clean(m.group(2))
        corp = re.search(r"openCorpInfoNew\('(\d{8})'", tr)
        cname = re.search(r"openCorpInfoNew\([^)]*\)[^>]*>(.*?)</a>", tr, re.S)
        date = re.search(r"(20\d\d)\.(\d\d)\.(\d\d)", clean(tr.split(m.group(0))[-1]) or "")
        seen.add(m.group(1))
        out.append(
            {
                "rcp_no": m.group(1),
                "name": name,
                "corp_code": corp.group(1) if corp else "",
                "corp_name": clean(cname.group(1)) if cname else "",
                "date": f"{date.group(1)}-{date.group(2)}-{date.group(3)}" if date else "",
            }
        )
    return out


def dart_period(name: str) -> tuple[str, str]:
    """('사업보고서 (2023.12)') -> ('annual_report', 'FY2023'); 반기 (2024.06) -> ('interim_report', '2024H1');
    분기 (2024.03 / 2024.09) -> ('quarterly_report', '2024Q1' / '2024Q3'). Amended reports ([기재정정]) are skipped ('', '')."""
    if re.search(r"정정|첨부", name):
        return "", ""
    m = re.search(r"\((20\d\d)\.(\d\d)\)", name)
    if not m:
        return "", ""
    y, mo = m.group(1), int(m.group(2))
    if "사업보고서" in name:
        return "annual_report", f"FY{y}"
    if "반기보고서" in name:
        return "interim_report", f"{y}H1"
    if "분기보고서" in name:
        return "quarterly_report", f"{y}Q{(mo + 2) // 3}"
    return "", ""


def dart_dcm_no(markup: str) -> str:
    """The DART document number in a filing viewer page, or ""."""
    m = re.search(r"openPdfDownload\('\d{14}',\s*'(\d+)'\)", markup) or re.search(r"dcmNo['\"]?\]?\s*[=:]\s*['\"](\d+)", markup)
    return m.group(1) if m else ""


def dart_pdf_link(markup: str) -> str:
    """The absolute PDF download link in a DART page, or ""."""
    m = re.search(r"href=\"(/pdf/download/pdf\.do\?[^\"]+)\"", markup)
    return DART + htmlmod_unescape(m.group(1)) if m else ""


# --------------------------------------------------------------------------- Accretech Q&A summaries WF filed as slides
def accretech_qa_period(head: str) -> str:
    """'Earnings Conference for FY2023/3 1st Quarter Q&A Summary' -> '2023Q1'; '... FY2020/3 Interim ...' -> '2020Q2';
    '... for the FY2026/3 Q&A Summary' (full year) -> '2026Q4' (the fiscal year named by its March end, as coverage counts)."""
    m = re.search(r"FY\s*(20\d\d)\s*/\s*3\b(.{0,40})", head or "", re.S)
    if not m:
        return ""
    tail = m.group(2)
    q = re.search(r"\b([1-4])(?:st|nd|rd|th)\s+Quarter", tail, re.I)
    if q:
        return f"{m.group(1)}Q{q.group(1)}"
    if re.search(r"interim|half", tail, re.I):
        return f"{m.group(1)}Q2"
    return f"{m.group(1)}Q4"


def reclass_accretech_qa(log=print) -> int:
    """WF's Accretech rows whose file is a Q&A summary (QA_*.pdf) were classed as slides: class qa_summary, period read from
    the document's own first line. Only those rows' doc_class / period / note change."""
    import csv

    from .west_common import MANIFEST, MANIFEST_FIELDS, read_manifest, read_text_head

    rows, n = read_manifest(), 0
    for r in rows:
        if r["firm_id"] != "accretech" or not re.search(r"/QA_[^/]*\.pdf$", r["url"], re.I) or not r.get("text_path"):
            continue
        per = accretech_qa_period(read_text_head(r["text_path"], 600))
        if not per or (r["doc_class"] == "qa_summary" and r["period"] == per):
            continue
        r["note"] = (r.get("note") or "") + f"; UB reclass: Q&A summary (was {r['doc_class']} {r['period']})"
        r["doc_class"], r["doc_type"], r["period"] = "qa_summary", "ir:qa_summary", per
        n += 1
    tmp = MANIFEST.with_suffix(".csv.tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=MANIFEST_FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in MANIFEST_FIELDS})
    tmp.replace(MANIFEST)
    log(f"[ub] accretech: {n} Q&A rows reclassed")
    return n


def logmi(firm_id: str, log=print) -> dict:
    """One Logmi company page (its id checked against the securities code it prints), then each listed briefing article,
    plain (finance.logmi.jp's robots.txt has no group for us; each URL still checked)."""
    cid, code = LOGMI_IDS[firm_id]
    http = Http()
    url = f"{LOGMI}/companies/{cid}"
    if not http.allowed(url):
        record_failure(firm_id, "logmi", url, "robots.txt disallows")
        return {"candidates": 0, "stored": 0}
    r = http.get(url)
    (STATE / f"logmi_{firm_id}.html").write_bytes(r.content)
    if r.status_code != 200 or f'"value":"{code}"' not in r.text.replace(" ", ""):
        raise RuntimeError(f"Logmi company {cid}: http {r.status_code} or securities code {code} not on the page")
    docs = []
    for d in logmi_links(r.text):
        if not d["doc_class"]:
            continue
        dm = re.search(r"(20\d\d)\.(\d\d)\.(\d\d)", d["title"])
        docs.append(
            {**d, "date": f"{dm.group(1)}-{dm.group(2)}-{dm.group(3)}" if dm else "", "lang": "ja", "name": f"logmi_{d['url'].rsplit('/', 1)[-1]}.html"}
        )
    log(f"[ub] {firm_id} logmi: {len(docs)} briefing articles listed")
    return run_docs(firm_id, docs, source="logmi", language="ja", log=log)


if __name__ == "__main__":
    main()
