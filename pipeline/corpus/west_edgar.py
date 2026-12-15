"""WF corpus pull: SEC EDGAR (submissions API + archives) for the west firms that file with the SEC.

What is kept (window 2019-01-01 onward, by filing date):
* 10-K / 20-F (annual), 10-Q (quarterly), 10-KT: the primary document only (no XBRL, no exhibit bulk).
* 8-K with Item 2.02 (results of operations): every EX-99.* exhibit (press release, CFO commentary, prepared remarks, slides).
* 8-K with Item 7.01 (Reg FD) whose EX-99 description reads like an investor/analyst day or capital-markets presentation.
* 6-K (foreign private issuers: ASML, TSMC, Nova, Camtek, ...): the primary document and its EX-99.* exhibits; classified by the
  exhibit description and title (results release, management report, presentation, transcript, other).
Amendments (/A) are not pulled; their count is recorded in the coverage notes.

The CIK is established from SEC's own company_tickers.json and stored in configs/corpus_ir_west.yaml (never guessed); the
submissions API's entity name is recorded as the verified id.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable

from .west_common import STATE, Http, Manifest, fetch_and_store, record_failure, wait_for_load

WINDOW_START = "2019-01-01"
ARCHIVES = "https://www.sec.gov/Archives/edgar/data"
SUBMISSIONS = "https://data.sec.gov/submissions"

PRIMARY_FORMS = {
    "10-K": "annual",
    "20-F": "annual",
    "10-KT": "annual",
    "40-F": "annual",
    "10-Q": "quarterly",
    # listing documents for firms listed in the window (SK hynix ADR 2026, GE Vernova spin 2024)
    "F-1": "prospectus",
    "424B4": "prospectus",
    "10-12B": "prospectus",
}
EXHIBIT_FORMS = {"8-K", "6-K"}
_INVESTOR_DAY = re.compile(r"(investor|analyst|capital\s+markets?)\s+(day|meeting|event|update)|strategy\s+day", re.I)


def submissions_rows(sub: dict) -> list[dict]:
    """Flatten the column-oriented `filings.recent` block of a submissions JSON (or one of its `files` pages)."""
    block = sub.get("filings", {}).get("recent", sub) if "filings" in sub else sub
    keys = [k for k, v in block.items() if isinstance(v, list)]
    n = len(block.get("accessionNumber", []))
    return [{k: block[k][i] for k in keys} for i in range(n)]


def wanted(row: dict, start: str = WINDOW_START) -> str | None:
    """The pull reason for one filing row, or None: 'primary', 'earnings', 'regfd', 'sixk'."""
    form = row.get("form", "")
    if (row.get("filingDate") or "") < start:
        return None
    if form in PRIMARY_FORMS:
        return "primary"
    if form == "8-K":
        items = str(row.get("items") or "")
        if "2.02" in items:
            return "earnings"
        if "7.01" in items:
            return "regfd"
        return None
    if form == "6-K":
        return "sixk"
    return None


_ROW = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S | re.I)
_CELL = re.compile(r"<td[^>]*>(.*?)</td>", re.S | re.I)
_HREF = re.compile(r'href="([^"]+)"', re.I)
_TAG = re.compile(r"<[^>]+>")


def parse_index(html_text: str) -> list[dict]:
    """Rows of an EDGAR -index.htm 'Document Format Files' table: seq, description, href, name, type, size."""
    out = []
    for m in _ROW.finditer(html_text):
        cells = _CELL.findall(m.group(1))
        if len(cells) < 4:
            continue
        href = _HREF.search(m.group(1))
        if not href:
            continue
        clean = [re.sub(r"\s+", " ", _TAG.sub(" ", c)).strip() for c in cells]
        link = href.group(1)
        if link.startswith("/ix?doc="):
            link = link[len("/ix?doc=") :]
        name = link.rsplit("/", 1)[-1]
        out.append(
            {
                "seq": clean[0],
                "description": clean[1],
                "href": link,
                "name": name,
                "type": clean[3] if len(clean) > 3 else "",
                "size": clean[4] if len(clean) > 4 else "",
            }
        )
    return out


def classify_exhibit(form: str, ex_type: str, description: str, name: str) -> str:
    """The document type of an EDGAR exhibit from its form, type, description and file name."""
    t = f"{description} {name}".lower()
    if re.search(r"transcript|prepared\s+remarks|commentary|script|shareholder\s+letter|letter\s+to\s+shareholders", t):
        return "call_remarks"
    if re.search(r"presentation|slides|deck", t):
        return "earnings_slides"
    if form == "6-K":
        if re.search(r"management\s+report|quarterly\s+report|interim|half[- ]year|annual\s+report", t):
            return "interim_report"
        if re.search(r"result|earnings|revenue|sales|financial", t):
            return "earnings_release"
        return "sixk_other"
    if ex_type.upper().startswith("EX-99.1"):
        return "earnings_release"
    return "earnings_exhibit"


_HEAD_RULES = [
    ("call_remarks", r"transcript|prepared\s+remarks|cfo\s+commentary|commentary\s+on|letter\s+to\s+(our\s+)?shareholders|shareholder\s+letter"),
    (
        "monthly_revenue",
        r"monthly\s+revenue|revenue\s+report\s+for\s+\w+\s+20\d\d|net\s+revenue\s+for\s+(january|february|march|april|may|june|july|august|september|october|november|december)",
    ),
    ("interim_report", r"statutory\s+interim\s+report|half[- ]year(ly)?\s+report|interim\s+report"),
    ("quarterly_report", r"management\s+report"),
    ("annual_report", r"statutory\s+annual\s+report|annual\s+report\s+20\d\d"),
    (
        "earnings_release",
        r"(reports?|announces?)\s+(the\s+)?(q[1-4]|first|second|third|fourth|full[- ]year|20\d\d)[\w\s,-]{0,40}results|"
        r"(quarter|q[1-4]|annual|full[- ]year)[\w\s,-]{0,30}(financial\s+)?results|earnings\s+release|"
        r"results\s+of\s+operations",
    ),
    ("investor_day", r"investor\s+day|capital\s+markets\s+day|analyst\s+day"),
    ("sixk_other", r"share\s+buy-?back|repurchase|transactions?\s+in\s+own\s+shares|general\s+meeting|agm\b|board\s+of\s+directors\s+(approved|meeting)"),
]
_HEAD_RE = [(c, re.compile(p, re.I)) for c, p in _HEAD_RULES]


def classify_by_text(head: str, current: str) -> str:
    """Re-read an exhibit's class from the first lines of its own text, for exhibits whose index description is a bare
    'EX-99.1' (ASML, TSMC, Nova, Camtek 6-Ks). Slides keep their class (decks have little leading text)."""
    if current in ("earnings_slides", "call_remarks"):
        return current
    h = re.sub(r"\s+", " ", head or "")
    cover = h[:5000].rfind("Form 40-F")  # skip a 6-K cover page (its check-box boilerplate mentions annual reports)
    h = h[cover + 9 :] if cover >= 0 else h
    h = h[:1500]
    for cls, rx in _HEAD_RE:
        if rx.search(h):
            return cls
    return current


def keep_exhibit(ex: dict) -> bool:
    """True for the exhibits the pull stores (EX-99 and 6-K documents in HTML, text or PDF)."""
    typ = ex["type"].upper()
    name = ex["name"].lower()
    if not name.endswith((".htm", ".html", ".txt", ".pdf")):
        return False
    return typ.startswith("EX-99") or typ in ("6-K", "6-K/A")


def _sub_pages(http: Http, cik: int, sub: dict) -> Iterable[dict]:
    yield from submissions_rows(sub)
    for f in sub.get("filings", {}).get("files", []):
        if (f.get("filingTo") or "9999") < WINDOW_START:
            continue
        r = http.get(f"{SUBMISSIONS}/{f['name']}")
        if r.status_code == 200:
            yield from submissions_rows(r.json())


def pull_firm(http: Http, man: Manifest, firm: dict, cik: int, log=print) -> dict:
    """Pull one firm's filings and kept exhibits from EDGAR; returns counts."""
    fid = firm["id"]
    stats = {"filings": 0, "docs": 0, "amendments_skipped": 0}
    r = http.get(f"{SUBMISSIONS}/CIK{cik:010d}.json")
    if r.status_code != 200:
        record_failure(fid, "edgar", f"{SUBMISSIONS}/CIK{cik:010d}.json", f"http {r.status_code}")
        return stats
    sub = r.json()
    entity = sub.get("name", "")
    verified = f"CIK {cik} ({entity})"
    STATE.mkdir(parents=True, exist_ok=True)
    rows = list(_sub_pages(http, cik, sub))
    (STATE / f"edgar_{fid}_filings.json").write_text(
        json.dumps(
            [
                {k: x.get(k) for k in ("accessionNumber", "form", "filingDate", "reportDate", "items", "primaryDocument", "primaryDocDescription")}
                for x in rows
                if (x.get("filingDate") or "") >= WINDOW_START
            ]
        )
    )
    stats["amendments_skipped"] = sum(
        1
        for x in rows
        if x.get("form", "").endswith("/A") and x["form"][:-2] in (set(PRIMARY_FORMS) | EXHIBIT_FORMS) and (x.get("filingDate") or "") >= WINDOW_START
    )
    # newest first; the manifest is the checkpoint
    rows.sort(key=lambda x: x.get("filingDate", ""), reverse=True)
    for i, row in enumerate(rows):
        why = wanted(row)
        if not why:
            continue
        if i % 50 == 0:
            wait_for_load()
        acc = row["accessionNumber"]
        nodash = acc.replace("-", "")
        base = f"{ARCHIVES}/{cik}/{nodash}"
        form, fdate, rdate = row["form"], row["filingDate"], row.get("reportDate") or ""
        stats["filings"] += 1
        if why == "primary":
            doc = row.get("primaryDocument") or ""
            if not doc:
                record_failure(fid, "edgar", base, "no primaryDocument", acc)
                continue
            got = fetch_and_store(
                http,
                man,
                url=f"{base}/{doc}",
                firm_id=fid,
                source="edgar",
                doc_class=PRIMARY_FORMS[form],
                doc_type=form,
                period=rdate,
                filing_date=fdate,
                verified_id=verified,
                doc_key=f"{acc}:{doc}",
                title=row.get("primaryDocDescription", ""),
                check_robots=False,
            )
            stats["docs"] += bool(got)
            continue
        # exhibit-bearing forms: read the filing index once (state cache), then the exhibits
        if man.seen(firm_id=fid, doc_key=f"{acc}:done"):
            continue
        idx_url = f"{base}/{acc}-index.htm"
        ir = http.get(idx_url)
        if ir.status_code != 200:
            record_failure(fid, "edgar", idx_url, f"index http {ir.status_code}", acc)
            continue
        exhibits = [e for e in parse_index(ir.text) if keep_exhibit(e)]
        if why == "regfd":
            exhibits = [e for e in exhibits if _INVESTOR_DAY.search(e["description"] + " " + e["name"])]
        for e in exhibits:
            if why == "regfd":
                cls = "investor_day"
            else:
                cls = classify_exhibit(form, e["type"], e["description"], e["name"])
            url = e["href"] if e["href"].startswith("http") else f"https://www.sec.gov{e['href']}"
            generic = re.fullmatch(r"(EX-99[\.\d]*|6-K|)", e["description"].strip(), re.I) is not None
            got = fetch_and_store(
                http,
                man,
                url=url,
                firm_id=fid,
                source="edgar",
                doc_class=cls,
                doc_type=f"{form}:{e['type']}",
                period=rdate,
                filing_date=fdate,
                verified_id=verified,
                doc_key=f"{acc}:{e['name']}",
                title=e["description"],
                check_robots=False,
                reclassify=classify_by_text if (form == "6-K" or generic) and why != "regfd" else None,
            )
            stats["docs"] += bool(got)
        # mark the filing handled even when it had no wanted exhibit, so a resume does not re-read its index
        _mark_done(man, fid, acc, form, fdate, rdate, verified, len(exhibits), base)
    log(f"[edgar] {fid}: {stats}")
    return stats


def _mark_done(man: Manifest, fid: str, acc: str, form: str, fdate: str, rdate: str, verified: str, n: int, base: str) -> None:
    """Index-only checkpoint: kept in the state folder, not the manifest (the manifest is one row per stored file)."""
    p = STATE / "edgar_done.csv"
    new = not p.exists()
    with open(p, "a", encoding="utf-8") as fh:
        if new:
            fh.write("firm_id,accession,form,filing_date,report_date,n_exhibits\n")
        fh.write(f"{fid},{acc},{form},{fdate},{rdate},{n}\n")
    man.keys.add((fid, f"{acc}:done"))


def load_done(man: Manifest) -> None:
    """Mark the filings already pulled (edgar_done.csv) as done in the manifest's keys."""
    p = STATE / "edgar_done.csv"
    if p.exists():
        for line in p.read_text().splitlines()[1:]:
            parts = line.split(",")
            if len(parts) >= 2:
                man.keys.add((parts[0], f"{parts[1]}:done"))
