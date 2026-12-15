"""evkit's live smoke test: every tier against real targets that matter to the project.

It repairs nothing: it captures into evkit's store (evkit.toml) and writes what it found to docs/evkit/smoke_results.json, from
which docs/evkit/SMOKE.md is written.

  python -m pipeline.evkit.live_smoke [--browser] [--warcprox]

Rules: the User-Agent is evkit.toml's (refused while it is the placeholder); requests to one host are spaced by
evkit's politeness gaps, connectors included; a host that refuses an automated client (HTTP 403 or 429) gets no further request in the
run (one try per URL: no retries of a refusal); the Wayback Machine gets CDX lookups only, never a submission; nothing is signed in to.

Targets:
 1. SEC: the 7 filings whose only archived copy is a truncated Wayback copy, direct from sec.gov (completeness checked).
 2. Federal Register: BIS documents on semiconductor manufacturing equipment; the newest full text captured.
 3. eCFR: 15 CFR 744.6 at two dates (before and after the 2023 SME rule).
 4. e-Gov Japan: the Foreign Exchange and Foreign Trade Act; the resident limit (居住者) of Art 25(6) located as a gate test.
 5. Wayback CDX: the snapshots of one page (a lookup).
 6. --browser: Playwright on a Federal Register page, after a real robots check.
 7. --warcprox: Playwright through the recording proxy (`make warcprox`, started and stopped here) on the ASML investor site, the WARC
    records counted and the page checked for a bot challenge.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import time
from pathlib import Path
from urllib.parse import urlsplit

from .capture import HttpFetcher, Politeness, Store
from .cli import live_user_agent, load_config
from .connectors.official import ECFR, EGovJapan, FederalRegister, Wayback
from .extract import extract
from .locate import find_quote

ROOT = Path(__file__).resolve().parents[2]
TRUNCATED_SEC = [
    "https://www.sec.gov/Archives/edgar/data/820313/000110465926013549/aph-20251231x10k.htm",
    "https://www.sec.gov/Archives/edgar/data/937966/000093796622000013/asml-20211231.htm",
    "https://www.sec.gov/Archives/edgar/data/6951/000162828025056742/amat-20251026.htm",
    "https://www.sec.gov/Archives/edgar/data/1801368/000180136826000008/mp-20251231.htm",
    "https://www.sec.gov/Archives/edgar/data/1680062/000162828026013231/acmr-20251231.htm",
    "https://www.sec.gov/Archives/edgar/data/937966/000093796619000007/a2018integratedreportbased.htm",
    "https://www.sec.gov/Archives/edgar/data/1045810/000104581025000082/nvda-20250409.htm",
]
FR_PAGE = "https://www.federalregister.gov/documents/2025/09/16/2025-17893/additions-and-revisions-to-the-entity-list"
ASML_PAGE = "https://www.asml.com/en/investors"
CHALLENGE = re.compile(r"(?i)(captcha|cf-chl|challenge-platform|access denied|are you a robot|verify you are human|akamai|incapsula)")
REFUSALS = (403, 429)


class Run:
    """The run's record, and the hosts that refused (no further request to them)."""

    def __init__(self, ua: str, gaps: Politeness):
        self.ua, self.pol = ua, gaps
        self.refused: set[str] = set()
        self.rows: list[dict] = []

    def blocked(self, url: str) -> bool:
        return urlsplit(url).netloc in self.refused

    def note(self, target: str, url: str, **kw) -> None:
        row = dict(target=target, url=url, **kw)
        if row.get("http_status") in REFUSALS:
            self.refused.add(urlsplit(url).netloc)
            row["note"] = (row.get("note", "") + " refused: no further request to this host in this run").strip()
        self.rows.append(row)
        print(f"  [{target}] {row.get('http_status', '')} {row.get('bytes', '')} {row.get('note', '')}".rstrip())

    def connector(self, url: str):
        """Space a connector's request as the fetcher spaces its own (the connectors call requests directly)."""
        self.pol.wait(urlsplit(url).netloc)


def complete(store: Store, cap) -> tuple[bool, list[str]]:
    """Whether a capture's payload looks complete (HTML closes, no extraction warnings), with the warnings."""
    data = store.payload(cap)
    d = extract(data, cap.content_type, cap.final_url)
    closes = b"</html>" in data[-4096:].lower() if "html" in (cap.content_type or "").lower() else True
    return closes and not d.warnings, d.warnings


def fetch(run: Run, f: HttpFetcher, store: Store, target: str, url: str, tier: str = "http"):
    """Fetch one URL into the store and record the outcome; None when not requested or refused."""
    if run.blocked(url):
        run.note(target, url, note="not requested: the host refused earlier in this run")
        return None
    try:
        cap = f.fetch(url, tier=tier, retries=1)
    except Exception as exc:  # noqa: BLE001
        status = getattr(getattr(exc, "response", None), "status_code", None)
        run.note(target, url, http_status=status, note=f"failed: {type(exc).__name__}: {str(exc)[:160]}")
        return None
    ok, warnings = complete(store, cap)
    run.note(target, url, http_status=cap.http_status, bytes=cap.payload_bytes, capture_id=cap.capture_id, complete=ok, warnings=warnings)
    return cap


def main() -> None:
    """Run the live smoke test and write its results."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default=str(ROOT / "evkit.toml"))
    ap.add_argument("--browser", action="store_true")
    ap.add_argument("--warcprox", action="store_true")
    ap.add_argument("--out", default=str(ROOT / "docs" / "evkit" / "smoke_results.json"))
    a = ap.parse_args()
    cfg = load_config(a.config)
    ua = live_user_agent(cfg)
    store = Store(Path(cfg["store"]))
    pol = Politeness(ua, float(cfg.get("default_gap_s", 3.0)), dict(cfg.get("host_gaps", {})))
    f = HttpFetcher(store, ua, pol, accept_encoding=dict(cfg.get("accept_encoding", {})))
    run = Run(ua, pol)
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    print("1. SEC: direct re-capture of the truncated Wayback copies")
    for u in TRUNCATED_SEC:
        fetch(run, f, store, "sec", u)

    print("2. Federal Register")
    try:
        run.connector("https://www.federalregister.gov/")
        hits = FederalRegister(ua).search("semiconductor manufacturing equipment", per_page=3)
        run.note(
            "federal register search",
            "https://www.federalregister.gov/api/v1/documents.json",
            http_status=200,
            note=f"{len(hits)} hits: " + "; ".join(f"{h.date} {h.ident}" for h in hits),
        )
        if hits:
            fetch(run, f, store, "federal register document", hits[0].url, tier="api")
    except Exception as exc:  # noqa: BLE001
        run.note("federal register search", "https://www.federalregister.gov/api/v1/documents.json", note=f"failed: {exc}"[:200])

    print("3. eCFR: 15 CFR 744.6 at two dates")
    try:
        run.connector("https://www.ecfr.gov/")
        dates = sorted(v["date"] for v in ECFR(ua).versions(15, "744", "744.6"))
        run.note(
            "ecfr versions",
            "https://www.ecfr.gov/api/versioner/v1/versions/title-15.json",
            http_status=200,
            note=f"{len(dates)} versions, {dates[0]} to {dates[-1]}",
        )
        for d in (max(x for x in dates if x < "2023-10-25"), dates[-1]):
            fetch(run, f, store, f"ecfr 744.6 at {d}", ECFR.url_for(15, d, "744", "744.6"), tier="api")
    except Exception as exc:  # noqa: BLE001
        run.note("ecfr versions", "https://www.ecfr.gov/api/versioner/v1/", note=f"failed: {exc}"[:200])

    print("4. e-Gov: the Foreign Exchange and Foreign Trade Act")
    try:
        run.connector("https://laws.e-gov.go.jp/")
        laws = [h for h in EGovJapan(ua).find("外国為替及び外国貿易法") if h.ident == "324AC0000000228"]
        run.note("e-gov search", "https://laws.e-gov.go.jp/api/2/laws", http_status=200, note=f"{len(laws)} match(es) for 324AC0000000228")
        if laws:
            cap = fetch(run, f, store, "e-gov FEFTA", laws[0].url, tier="api")
            if cap is not None:
                qm = find_quote(extract(store.payload(cap), cap.content_type, cap.final_url), "居住者")
                run.rows[-1]["locate_居住者"] = qm.status
                print(f"  locate 居住者: {qm.status}")
    except Exception as exc:  # noqa: BLE001
        run.note("e-gov search", "https://laws.e-gov.go.jp/api/2/laws", note=f"failed: {exc}"[:200])

    print("5. Wayback CDX (a lookup only)")
    try:
        run.connector("https://web.archive.org/")
        snaps = Wayback(ua).snapshots("investor.asml.com/financial-results", limit=3)
        run.note("wayback cdx", "https://web.archive.org/cdx/search/cdx", http_status=200, note=f"{len(snaps)} snapshots: " + "; ".join(h.date for h in snaps))
    except Exception as exc:  # noqa: BLE001
        run.note("wayback cdx", "https://web.archive.org/cdx/search/cdx", note=f"failed: {exc}"[:200])

    if a.browser:
        print("6. the browser tier")
        browser(run, store, f, FR_PAGE, "browser (federal register)", proxy=None)

    if a.warcprox:
        print("7. warcprox + Playwright on the ASML investor site")
        day = time.strftime("%Y-%m-%d", time.gmtime())
        crawl = ROOT / "raw" / "crawl" / day
        before = set(crawl.glob("*.warc*")) if crawl.exists() else set()
        proxy = subprocess.Popen(["make", "-s", "warcprox"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
        try:
            time.sleep(6)
            browser(run, store, f, ASML_PAGE, "warcprox (asml investors)", proxy=cfg.get("warcprox"))
            time.sleep(4)
        finally:
            proxy.terminate()
            proxy.wait(30)
        records = 0
        from warcio.archiveiterator import ArchiveIterator

        for w in sorted(set(crawl.glob("*.warc*")) - before):
            with open(w, "rb") as fh:
                records += sum(1 for r in ArchiveIterator(fh) if r.rec_type == "response")
        run.rows[-1]["warc_response_records"] = records
        print(f"  WARC response records: {records}")

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(dict(started=started, user_agent_set=True, refused_hosts=sorted(run.refused), results=run.rows), ensure_ascii=False, indent=1) + "\n"
    )
    print(f"-> {out}")


def browser(run: Run, store: Store, f: HttpFetcher, url: str, target: str, proxy: str | None) -> None:
    """Capture one URL with the browser tier (robots.txt permitting) and record the outcome."""
    if run.blocked(url):
        run.note(target, url, note="not requested: the host refused earlier in this run")
        return
    robots = f.pol.robots(url, f.s)
    if robots in ("disallowed", "unknown"):
        run.note(target, url, note=f"not requested: robots.txt {robots}")
        return
    from .browser import browser_capture

    try:
        cap = browser_capture(store, url, run.ua, robots, proxy=proxy)
    except Exception as exc:  # noqa: BLE001
        run.note(target, url, note=f"failed: {type(exc).__name__}: {str(exc)[:160]}")
        return
    text = store.payload(cap)[:400_000].decode("utf-8", "replace")
    challenged = bool(CHALLENGE.search(text))
    run.note(
        target,
        url,
        http_status=cap.http_status,
        bytes=cap.payload_bytes,
        capture_id=cap.capture_id,
        robots=robots,
        bot_challenge=challenged,
        note=("a bot challenge in the page" if challenged else "rendered"),
    )


if __name__ == "__main__":
    main()
