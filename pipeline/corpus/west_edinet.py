"""WF corpus pull: EDINET (Japan FSA) API v2 for the Japanese west firms.

API facts relied on (confirmed live in the OpticalTransceivers project's EDINET client):
* documents.json?date=YYYY-MM-DD&type=2 lists one day's filings; metadata.status "404" in an HTTP 200 body is an empty day.
* documents/{docID}?type=2 is the PDF. Auth is the query parameter Subscription-Key (read through env_key, never logged: the
  manifest URL is the key-free form).
* docTypeCode 120 有価証券報告書 (annual), 140 四半期報告書 (quarterly; abolished for periods from 2024-04-01, the archive stays),
  160 半期報告書 (semi-annual), 030 有価証券届出書 (securities registration: listings in the window, e.g. Kokusai 2023).
* withdrawn filings (withdrawalStatus != 0) and purged rows (legalStatus 0, edinetCode null) are skipped.

The day walk is checkpointed in raw/filings/west/_state/edinet_days.txt and matched filings in edinet_hits.jsonl, so a stopped
run resumes where it was.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from datetime import date, timedelta

from .west_common import STATE, Http, Manifest, StopPull, fetch_and_store, record_failure, wait_for_load

API = "https://api.edinet-fsa.go.jp/api/v2"
DOC_CLASS = {"120": "annual", "140": "quarterly", "160": "semiannual", "030": "prospectus"}
WINDOW_START = date(2019, 1, 1)


def key() -> str:
    """The EDINET API key from the environment; StopPull when it is missing."""
    from trade_data.scripts.common import env_key

    k = env_key("EDINET_API_KEY")
    if not k:
        raise StopPull("EDINET_API_KEY not available: use the IR-site route (recorded)")
    return k


def select(results: Iterable[dict], codes: dict[str, str]) -> list[dict]:
    """Records of our filers with a wanted docTypeCode, not withdrawn, with a docID. `codes` maps edinetCode -> firm_id."""
    out = []
    for r in results:
        if str(r.get("docTypeCode")) not in DOC_CLASS:
            continue
        if (r.get("edinetCode") or "") not in codes:
            continue
        if str(r.get("withdrawalStatus") or "0") != "0" or not r.get("docID"):
            continue
        if str(r.get("docTypeCode")) == "030" and codes[r["edinetCode"]] != "kokusai":
            continue  # registration statements only where the firm listed in the window
        out.append(
            {
                k: r.get(k)
                for k in ("docID", "edinetCode", "docTypeCode", "periodStart", "periodEnd", "submitDateTime", "docDescription", "filerName", "pdfFlag")
            }
            | {"firm_id": codes[r["edinetCode"]]}
        )
    return out


def weekdays(start: date, end: date) -> list[date]:
    """The weekdays from `end` back to `start`, newest first."""
    out, d = [], end
    while d >= start:
        if d.weekday() < 5:
            out.append(d)
        d -= timedelta(days=1)
    return out


def walk(http: Http, codes: dict[str, str], log=print) -> list[dict]:
    """The EDINET document list, day by day (resumable), filtered to the given filer codes."""
    STATE.mkdir(parents=True, exist_ok=True)
    days_f, hits_f = STATE / "edinet_days.txt", STATE / "edinet_hits.jsonl"
    done = set(days_f.read_text().split()) if days_f.exists() else set()
    k = key()
    today = date.today()
    for i, d in enumerate(weekdays(WINDOW_START, today)):
        ds = d.isoformat()
        # the last 7 days are re-walked on every run (late filings appear the same day)
        if ds in done and (today - d).days > 7:
            continue
        if i % 100 == 0:
            wait_for_load()
            log(f"[edinet] walking {ds}")
        try:
            r = http.get(f"{API}/documents.json", params={"date": ds, "type": "2", "Subscription-Key": k})
            doc = r.json()
        except Exception as exc:
            record_failure("edinet", "edinet", f"{API}/documents.json?date={ds}", f"list: {exc}")
            continue
        meta = doc.get("metadata") or {}
        if r.status_code != 200 or str(meta.get("status")) not in ("200", "404"):
            record_failure("edinet", "edinet", f"{API}/documents.json?date={ds}", f"http {r.status_code} status {meta.get('status')} {meta.get('message')}")
            if str(meta.get("status")) == "401" or r.status_code == 401:
                raise StopPull("EDINET rejected the subscription key (401)")
            continue
        hits = select(doc.get("results") or [], codes)
        if hits:
            with open(hits_f, "a", encoding="utf-8") as fh:
                for h in hits:
                    fh.write(json.dumps(h, ensure_ascii=False) + "\n")
        with open(days_f, "a") as fh:
            fh.write(ds + "\n")
    out, seen = [], set()
    if hits_f.exists():
        for line in hits_f.read_text(encoding="utf-8").splitlines():
            h = json.loads(line)
            if h["docID"] not in seen:
                seen.add(h["docID"])
                out.append(h)
    return out


def pull(http: Http, man: Manifest, firms: list[dict], log=print) -> None:
    """Download the matched EDINET filings into the store and manifest."""
    codes = {f["edinet"]: f["id"] for f in firms}
    rank = {f["id"]: i for i, f in enumerate(firms)}
    hits = walk(http, codes, log)
    log(f"[edinet] {len(hits)} filings matched")
    k = key()
    # tier order, newest first within a firm
    hits.sort(key=lambda h: h.get("submitDateTime") or "", reverse=True)
    hits.sort(key=lambda h: rank.get(h["firm_id"], 999))
    for n, h in enumerate(hits):
        if h["firm_id"] not in rank:
            continue
        if n % 25 == 0:
            wait_for_load()
        doc_id = h["docID"]
        url = f"{API}/documents/{doc_id}?type=2"
        if man.seen(url):
            continue
        if str(h.get("pdfFlag") or "1") == "0":
            record_failure(h["firm_id"], "edinet", url, "no PDF rendition (pdfFlag 0)", doc_id)
            continue
        period = f"{h.get('periodStart') or ''}..{h.get('periodEnd') or ''}"
        fetch_and_store(
            http,
            man,
            url=f"{API}/documents/{doc_id}",
            params={"type": "2", "Subscription-Key": k},
            log_url=url,
            firm_id=h["firm_id"],
            source="edinet",
            doc_class=DOC_CLASS[str(h["docTypeCode"])],
            doc_type=f"edinet:{h['docTypeCode']}",
            period=period,
            filing_date=(h.get("submitDateTime") or "")[:10],
            language="ja",
            verified_id=f"{h['edinetCode']} ({h.get('filerName') or ''})",
            doc_key=doc_id,
            title=h.get("docDescription") or "",
            name=f"{doc_id}.pdf",
            check_robots=False,
        )
