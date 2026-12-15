"""WF corpus pull: company IR sites, driven entirely by configs/corpus_ir_west.yaml (`ir:` block).

No URL is constructed at run time: listing pages, JSON list endpoints and the Q4 feed host all come from the configuration, which
was established once from each firm's own domain. A listing page's links are filtered, classified and stored; nothing that is not
linked from a configured page (or listed by a configured feed) is fetched.

Source kinds per firm (any combination):
* pages:     listing pages; every <a href> whose href/anchor/nearby heading matches `include` (default: a PDF or a configured
             `follow` prefix) and not `exclude`, dated 2019 or later, is a document. `subpages` (regex) lists links on a page that
             are themselves listing pages (one level: year archives, per-quarter pages).
* xj:        an XJ Storage company code (Japanese IR CMS); the list endpoint is the one the IR page's own loader script names.
* q4:        a Q4 Inc. IR page: the event feed /Services/EventService.svc/GetEventList on the issuer's host, its view parameters
             read from the page. Webcast links are recorded, never fetched.
* json:      a configured JSON list endpoint with `items`/`url`/`title`/`date` paths (sites that render lists from an API).
"""

from __future__ import annotations

import html as htmlmod
import json
import re
from collections.abc import Iterable
from urllib.parse import urljoin, urlparse

from .west_common import STATE, Http, Manifest, fetch_and_store, record_failure

YEAR_MIN, YEAR_MAX = 2019, 2026

DEFAULT_EXCLUDE = (
    r"sustainab|\besg\b|\bcsr\b|corporate[\s_-]*responsibility|governance|articles[\s_-]*of|remuneration|"
    r"proxy|notice[\s_-]*of|convocation|招集|定款|esef|xbrl|\.zip\b|\.xlsx?\b|\.mp[34]\b|privacy|cookie|"
    r"code[\s_-]*of[\s_-]*conduct|policy|ethic|tax[\s_-]*strategy|human[\s_-]*rights|modern[\s_-]*slavery|"
    r"英文|訂正|correction|stock[\s_-]*option|新株予約権|自己株式|treasury|buyback|share[\s_-]*repurchase|"
    r"dividend[\s_-]*notice|配当|株主総会|voting|議決権|general[\s_-]*meeting|\bagm\b|poll[\s_-]*result|circular|"
    r"proxy|annual[\s_-]*meeting|shareholders?[\s_-]*meeting|招集通知|사외이사|社外取締役"
)

CLASSES = [
    ("call_transcript", r"transcript|prepared[\s_-]*remarks|script|書き起こし|全文|conference[\s_-]*call[\s_-]*text|발표[\s_-]*스크립트"),
    ("qa_summary", r"q\s*&\s*a|q\s*and\s*a|questions?[\s_-]*(?:&|and)[\s_-]*answers?|質疑|qa要旨|主な質問|faq|_qa[_.]|-qa[-.]"),
    (
        "investor_day",
        r"investor[\s_-]*day|capital[\s_-]*markets?[\s_-]*day|analyst[\s_-]*day|\bcmd\b|ir[\s_-]*day|strategy[\s_-]*day|"
        r"事業説明会|中期経営計画|medium[\s_-]*term[\s_-]*(?:management[\s_-]*)?plan|technology[\s_-]*day|investor[\s_-]*meeting",
    ),
    (
        "annual_report",
        r"annual[\s_-]*report|integrated[\s_-]*report|統合報告書|有価証券報告書|アニュアルレポート|annual[\s_-]*financial|"
        r"form[\s_-]*20-?f|사업보고서|annual[\s_-]*review|jahresbericht|document[\s_-]*d.enregistrement|universal[\s_-]*registration",
    ),
    (
        "interim_report",
        r"interim[\s_-]*report|half[\s_-]*year|half-?yearly|semi-?annual|半期報告|中間|반기|h1[\s_-]*report|"
        r"interim[\s_-]*results|appendix[\s_-]*4d|4d[\s_-]",
    ),
    (
        "quarterly_report",
        r"md&a|\bmda\b|[_-]mda[_.-]|management.s[\s_-]*discussion|quarterly[\s_-]*report|四半期報告書|분기보고서|quarterly[\s_-]*statement|management[\s_-]*report|"
        r"quarterly[\s_-]*activities|appendix[\s_-]*4c|quarterly[\s_-]*update",
    ),
    ("tanshin", r"決算短信|tanshin|kessan|financial[\s_-]*(?:results|statements)[\s_-]*summary|consolidated[\s_-]*financial[\s_-]*results"),
    ("earnings_slides", r"presentation|slides?|deck|説明会資料|決算説明|説明資料|발표자료|ir[\s_-]*material|briefing|fact[\s_-]*sheet"),
    (
        "earnings_release",
        r"press[\s_-]*release|results|earnings|reports?[\s_-]*(?:q\d|first|second|third|fourth|full)|"
        r"quarter|announces|ergebnis|resultats|실적|業績|financial[\s_-]*(?:highlights|information|data)|q[1-4]",
    ),
]
_CLASS_RE = [(c, re.compile(p, re.I)) for c, p in CLASSES]

_A = re.compile(r"<a\b([^>]*?)href\s*=\s*[\"']([^\"'#]+)[\"']([^>]*)>(.*?)</a\s*>", re.S | re.I)
_H = re.compile(r"<(h[1-6]|dt|th|caption|strong|p|td|li|span|div)\b[^>]*>([^<]{2,160})<", re.S | re.I)
_TAG = re.compile(r"<[^>]+>")


def clean(s: str) -> str:
    """Text with tags stripped, entities unescaped and whitespace collapsed."""
    return re.sub(r"\s+", " ", htmlmod.unescape(_TAG.sub(" ", s or ""))).strip()


def classify(text: str) -> str:
    """The IR document class a title or link text matches ("ir_other" when none)."""
    for cls, rx in _CLASS_RE:
        if rx.search(text):
            return cls
    return "ir_other"


_YEAR = re.compile(r"(?<!\d)(20[0-3]\d)(?!\d)")
_FY2 = re.compile(r"(?:fy|q[1-4]|[1-4]q|h[12]|[12]h)[\s_'-]*(\d{2})(?!\d)", re.I)
_WAREKI = re.compile(r"(令和|平成)\s*(\d{1,2}|元)\s*年")


def years_in(text: str) -> list[int]:
    """The years a text names: four-digit years, FYxx, and Japanese era years."""
    ys = [int(y) for y in _YEAR.findall(text)]
    ys += [2000 + int(y) for y in _FY2.findall(text) if 15 <= int(y) <= 30]
    for era, n in _WAREKI.findall(text):
        n = 1 if n == "元" else int(n)
        ys.append(2018 + n if era == "令和" else 1988 + n)
    return [y for y in ys if 2000 <= y <= 2035]


_PERIOD_PATTERNS = [
    # TEL-style fiscal labels fy27q1 / FY2025Q3, and Japanese "FY2027/3 1Q" / "2027-3_1q" (fiscal year ending March 2027, Q1)
    re.compile(r"fy[\s_-]*((?:20)?\d{2})[\s_-]*(q[1-4])(?!\d)", re.I),
    re.compile(r"(20\d{2})[/_-](?:0?[1-9]|1[0-2])[\s_-]+([1-4]q)(?![a-z0-9])", re.I),
    re.compile(r"(?<![a-z])(q[1-4])[\s_'-]*(?:fy)?[\s_'-]*((?:20)?\d{2})(?!\d)", re.I),
    re.compile(r"((?:20)\d{2})[\s_'-]*(q[1-4]|h[12]|[1-4]q|[12]h)(?![a-z0-9])", re.I),
    re.compile(r"(?<![a-z0-9])([1-4]q)[\s_'-]*(?:fy)?((?:20)?\d{2})(?!\d)", re.I),
    re.compile(r"(first|second|third|fourth)[\s_-]*quarter[\s_-]*(?:of[\s_-]*)?(?:fiscal[\s_-]*)?(?:year[\s_-]*)?(20\d{2})", re.I),
    re.compile(r"(fy|h[12])[\s_'-]*((?:20)?\d{2})(?!\d)", re.I),
]
_ORD = {"first": "Q1", "second": "Q2", "third": "Q3", "fourth": "Q4"}
_MDY = re.compile(r"(?<!\d)(0[1-9]|1[0-2])[._-](0[1-9]|[12]\d|3[01])[._-](20\d{2})(?!\d)")


def period_of(text: str) -> str:
    """Best-effort period label from a link's href/anchor ('2024Q1', '2023H1', 'FY2024', '2024'); '' if none."""
    m = _MDY.search(text)
    if m and m.group(1) in ("03", "06", "09", "12") and m.group(2) in ("30", "31"):
        return f"{m.group(3)}Q{int(m.group(1)) // 3}"
    for i, rx in enumerate(_PERIOD_PATTERNS):
        m = rx.search(text)
        if not m:
            continue
        a, b = m.group(1), m.group(2)
        if i in (0, 1):
            y = a if len(a) == 4 else "20" + a
            tag = b.upper() if b[0].lower() == "q" else "Q" + b[0]
            if YEAR_MIN - 2 <= int(y) <= YEAR_MAX + 1:
                return f"{y}{tag}"
            continue
        i -= 2
        if i == 1:
            y, tag = a, b.upper()
            if tag[0].isdigit():
                tag = tag[1] + tag[0]
        elif i == 3:
            y, tag = b, _ORD[a.lower()]
        else:
            y, tag = b, a.upper()
        if len(y) == 2:
            y = "20" + y
        if i == 2:
            tag = "Q" + tag[0]
        if not (YEAR_MIN - 2 <= int(y) <= YEAR_MAX + 1):
            continue
        return f"FY{y}" if tag == "FY" else f"{y}{tag}"
    ys = years_in(text)
    return str(max(ys)) if ys else ""


def page_links(markup: str, base_url: str) -> list[dict]:
    """Every anchor on a page: absolute url, anchor text, and the nearest preceding heading-ish text (labels for 'View' links)."""
    heads = [(m.start(), clean(m.group(2))) for m in _H.finditer(markup)]
    out, hi, last = [], 0, ""
    for m in _A.finditer(markup):
        while hi < len(heads) and heads[hi][0] < m.start():
            if heads[hi][1]:
                last = heads[hi][1]
            hi += 1
        attrs = m.group(1) + " " + m.group(3)
        title = re.search(r"(?:title|aria-label|data-title)\s*=\s*[\"']([^\"']+)", attrs, re.I)
        text = clean(m.group(4)) or (title.group(1) if title else "")
        href = htmlmod.unescape(m.group(2)).strip()
        if href.startswith(("javascript:", "mailto:", "tel:")):
            continue
        out.append({"url": urljoin(base_url, href), "text": text, "context": last[:160]})
    return out


_JUNK_WORDS = re.compile(r"view|download|pdf|here|more|open|file|en|cn|jp|kb|mb|詳細|ダウンロード|-->|[\d.,()\[\]|/:-]", re.I)


def junk_label(text: str) -> bool:
    """'View', 'PDF EN', '--> 1.2 MB': anchors that do not name the document."""
    return len(_JUNK_WORDS.sub("", text or "").strip()) < 4


def rule_class(text: str, src: dict) -> str | None:
    """Per-firm classification overrides from the config: a list of [regex, class], first match wins."""
    for rx, cls in src.get("class_rules") or []:
        if re.search(rx, text, re.I):
            return cls
    return None


_RAW = re.compile(r"[\"']((?:https?:)?/[^\"'\s<>]+?\.pdf)[\"']", re.I)
_NAME = re.compile(r"[\"']name[\"']\s*:\s*[\"']([^\"']{3,200})[\"']")


def raw_links(markup: str, base_url: str) -> list[dict]:
    """PDF paths quoted anywhere in the page (JSON-LD, data attributes): for pages that do not use <a href> for documents.
    The label is the nearest preceding JSON "name" within 400 characters, when there is one."""
    out = []
    for m in _RAW.finditer(markup):
        names = _NAME.findall(markup[max(0, m.start() - 400) : m.start()])
        out.append({"url": urljoin(base_url, htmlmod.unescape(m.group(1))), "text": names[-1] if names else "", "context": ""})
    return out


def rule_period(url: str, src: dict) -> str:
    """Per-firm period overrides from the config: [regex, template] on the URL; the template formats the match groups
    (e.g. ["/(\\d{2})_([1-4])qf", "20{0}Q{1}"]: Nikon's 26_1qf_c_j.pdf is fiscal 2026 Q1)."""
    for rx, tmpl in src.get("period_rules") or []:
        m = re.search(rx, url, re.I)
        if m:
            return tmpl.format(*m.groups())
    return ""


def select_links(links: Iterable[dict], src: dict) -> list[dict]:
    """The links on an IR page that the source's include/exclude rules, hosts and year window keep."""
    include = re.compile(src.get("include") or r"\.pdf(?:$|\?)", re.I)
    exclude = re.compile(src.get("exclude") or DEFAULT_EXCLUDE, re.I)
    extra_ex = re.compile(src["exclude_more"], re.I) if src.get("exclude_more") else None
    follow = tuple(src.get("follow") or ())
    allow_hosts = set(src.get("hosts") or [])
    out, seen = [], set()
    for ln in links:
        u = ln["url"]
        host = urlparse(u).netloc.lower()
        path = urlparse(u).path
        hay = f"{u} {ln['text']} {ln['context']}"
        is_doc = bool(include.search(u) or include.search(ln["text"])) or (follow and any(p in u for p in follow))
        if not is_doc:
            continue
        if allow_hosts and host not in allow_hosts and not any(host.endswith(h) for h in allow_hosts):
            continue
        if exclude.search(f"{path} {ln['text']}") or (extra_ex and extra_ex.search(hay)):
            continue
        ys = years_in(urlparse(u).path) or years_in(ln["text"]) or years_in(ln["context"])
        if ys and max(ys) < YEAR_MIN:
            continue
        if not ys and not src.get("undated_ok", True):
            continue
        if u in seen:
            continue
        seen.add(u)
        label = ln["text"] if not junk_label(ln["text"]) else ln["context"]
        cls = src.get("force_class") or rule_class(f"{u} {label}", src) or classify(f"{label} {path.rsplit('/', 1)[-1]}")
        cd = re.fullmatch(r"\s*(20\d{2})[/.-](\d{1,2})[/.-](\d{1,2})\s*", ln["context"] or "")
        date = rule_period(u, {"period_rules": src.get("date_rules")}) or (f"{cd.group(1)}-{int(cd.group(2)):02d}-{int(cd.group(3)):02d}" if cd else "")
        out.append(
            {
                "url": u,
                "title": label,
                "doc_class": cls,
                "date": date,
                "period": rule_period(u, src) or period_of(f"{path.rsplit('/', 1)[-1]} {label} {ln['context']}") or period_of(path),
            }
        )
    return out


def _fetch_listing(http: Http, fid: str, url: str) -> str | None:
    if not http.allowed(url):
        record_failure(fid, "ir", url, "robots.txt disallows the listing page")
        return None
    try:
        r = http.get(url)
    except Exception as exc:
        record_failure(fid, "ir", url, f"listing: {exc}")
        return None
    if r.status_code != 200:
        record_failure(fid, "ir", url, f"listing http {r.status_code}")
        return None
    return r.text


# --------------------------------------------------------------------------- XJ Storage (Japanese IR CMS)
XJ_LIST = "https://www.xj-storage.jp/public-list/GetList2.aspx?company={code}&len=10000&output=json"


def xj_docs(items: Iterable[dict]) -> list[dict]:
    """Document links from an IR-platform JSON feed's items (title, date, file URL)."""
    out = []
    for it in items:
        title = str(it.get("title") or "")
        date = str(it.get("publishDate") or it.get("date") or "")
        for f in it.get("files") or []:
            u = str(f.get("url") or "")
            if u.lower().endswith(".pdf"):
                out.append({"url": u, "title": title, "date": date, "context": str(it.get("disclosureName") or "")})
                break
    return out


# --------------------------------------------------------------------------- Q4 Inc. event feed
_VIEW = {
    "ViewType": "GetViewType",
    "ViewDate": "GetViewDate",
    "RevisionNumber": "GetRevisionNumber",
    "Signature": "GetSignature",
    "LanguageId": "GetLanguageId",
}


def q4_view(markup: str) -> dict:
    """The view parameters a Q4-hosted IR page embeds in its scripts."""
    out = {}
    for k, fn in _VIEW.items():
        m = re.search(rf"function\s+{fn}\s*\(\s*\)\s*\{{\s*return\s*['\"]([^'\"]*)['\"]", markup or "")
        if m:
            out[k] = m.group(1)
    return out


def q4_body(view: dict, kind: str = "events") -> dict:
    """The JSON request body for a Q4 IR-platform API call of the given kind."""
    dto = {
        "ViewType": view.get("ViewType", ""),
        "ViewDate": view.get("ViewDate", ""),
        "RevisionNumber": view.get("RevisionNumber", ""),
        "LanguageId": view.get("LanguageId", "1"),
        "Signature": view.get("Signature", ""),
        "ItemCount": -1,
        "StartIndex": 0,
        "TagList": [],
        "IncludeTags": True,
    }
    if kind == "events":
        return {
            "serviceDto": dto,
            "eventSelection": 0,
            "eventDateFilter": 0,
            "includeFinancialReports": True,
            "includePresentations": True,
            "includePressReleases": True,
            "sortOperator": 1,
            "excludeSelection": 1,
            "year": -1,
        }
    return {"serviceDto": dto, "reportTypes": "", "year": -1}


def q4_docs(result: list[dict]) -> list[dict]:
    """Attachments of Q4 events (and their linked financial reports / presentations / press releases)."""
    out = []
    for ev in result or []:
        title = str(ev.get("Title") or ev.get("ReportTitle") or "")
        date = str(ev.get("StartDate") or ev.get("ReportDate") or "")
        lists = [ev.get("Attachments") or [], ev.get("Documents") or []]
        for pres in ev.get("EventPresentation") or []:
            lists.append([{"Title": pres.get("Title"), "Url": pres.get("DocumentPath")}])
        for fr in ev.get("EventFinancialReport") or []:
            lists.append(fr.get("Documents") or [])
        for pr in ev.get("EventPressRelease") or []:
            lists.append([{"Title": pr.get("Headline"), "Url": pr.get("DocumentPath") or pr.get("LinkToDetailPage")}])
        for lst in lists:
            for a in lst:
                u = str(a.get("Url") or a.get("DocumentPath") or a.get("Location") or "")
                if not u or not re.search(r"\.(pdf|htm|html|txt)(\?|$)", u, re.I):
                    continue
                out.append({"url": u, "title": f"{title} | {a.get('Title') or a.get('DocumentTitle') or ''}", "date": date, "context": title})
    return out


def _mmddyyyy_year(date: str) -> int | None:
    m = re.search(r"(20\d{2})", date or "")
    return int(m.group(1)) if m else None


def feed_select(docs: list[dict], src: dict) -> list[dict]:
    """The feed documents inside the year window and not excluded, without duplicates."""
    exclude = re.compile(src.get("exclude") or DEFAULT_EXCLUDE, re.I)
    out, seen = [], set()
    for d in docs:
        y = _mmddyyyy_year(d.get("date", "")) or (max(years_in(d["title"] + " " + d["url"])) if years_in(d["title"] + " " + d["url"]) else None)
        if y is not None and y < YEAR_MIN:
            continue
        if exclude.search(d["title"] + " " + urlparse(d["url"]).path):
            continue
        if d["url"] in seen:
            continue
        seen.add(d["url"])
        cls = rule_class(d["url"] + " " + d["title"], src) or classify(d["title"] + " " + d["url"].rsplit("/", 1)[-1])
        out.append(
            {
                "url": d["url"],
                "title": d["title"],
                "doc_class": cls,
                "period": rule_period(d["url"], src) or period_of(d["title"] + " " + d["url"].rsplit("/", 1)[-1]),
                "date": d.get("date", ""),
            }
        )
    return out


# --------------------------------------------------------------------------- driver
def pull_firm(http: Http, man: Manifest, firm: dict, src: dict, log=print) -> dict:
    """Pull one firm's documents from its configured IR pages and feeds; returns counts."""
    fid = firm["id"]
    lang = src.get("lang", "en")
    cands: list[dict] = []
    for p in src.get("pages") or []:
        page = p if isinstance(p, dict) else {"url": p}
        conf = {**src, **page}
        markup = _fetch_listing(http, fid, page["url"])
        if markup is None:
            continue
        links = page_links(markup, page["url"])
        if conf.get("raw_urls"):
            links += raw_links(markup, page["url"])
        if conf.get("js_includes"):
            links += _js_include_links(http, fid, markup, page["url"], conf["js_includes"])
        cands += [{**c, "lang": page.get("lang", lang)} for c in select_links(links, conf)]
        if conf.get("subpages"):
            sub_rx = re.compile(conf["subpages"], re.I)
            visited = {page["url"].split("#")[0]}
            frontier = links
            for _depth in range(int(conf.get("subpage_depth", 1))):
                subs = sorted({ln["url"].split("#")[0] for ln in frontier if sub_rx.search(ln["url"])} - visited)
                frontier = []
                for su in subs[: int(conf.get("max_subpages", 60))]:
                    visited.add(su)
                    sm = _fetch_listing(http, fid, su)
                    if sm is None:
                        continue
                    sl = page_links(sm, su)
                    frontier += sl
                    cands += [{**c, "lang": page.get("lang", lang)} for c in select_links(sl, conf)]
    if src.get("xj"):
        url = XJ_LIST.format(code=src["xj"])
        try:
            r = http.get(url)
            items = r.json().get("items") or [] if r.status_code == 200 else []
            if r.status_code != 200:
                record_failure(fid, "ir", url, f"xj list http {r.status_code}")
        except Exception as exc:
            items = []
            record_failure(fid, "ir", url, f"xj list: {exc}")
        cands += [{**c, "lang": src.get("xj_lang", "ja")} for c in feed_select(xj_docs(items), src)]
    if src.get("q4"):
        cands += [{**c, "lang": lang} for c in _q4(http, fid, src["q4"], src)]
    for j in src.get("json") or []:
        cands += [{**c, "lang": j.get("lang", lang)} for c in _json_list(http, fid, j, src)]
    if src.get("include_classes"):
        keep = set(src["include_classes"])
        cands = [c for c in cands if c["doc_class"] in keep]
    elif not src.get("keep_other"):
        cands = [c for c in cands if c["doc_class"] != "ir_other"]  # unclassified links (report sections, notices) are not pulled
    # newest first, then the cap
    cands.sort(key=lambda c: c.get("period") or c.get("date") or "", reverse=True)
    cap = int(src.get("max_docs", 400))
    stats = {"candidates": len(cands), "stored": 0}
    STATE.mkdir(parents=True, exist_ok=True)
    (STATE / f"ir_{fid}_candidates.json").write_text(json.dumps(cands, ensure_ascii=False, indent=0))
    resolve = re.compile(src["resolve"]) if src.get("resolve") else None
    for c in cands[:cap]:
        if resolve is not None and not man.seen(c["url"]):
            # an interstitial page names the real document (e.g. ASX's terms page carries pdfURL); read it, then fetch that
            interstitial = _fetch_listing(http, fid, c["url"])
            m = resolve.search(interstitial or "")
            if not m:
                record_failure(fid, "ir", c["url"], "interstitial: no document URL found")
                continue
            c = {**c, "url": htmlmod.unescape(m.group(1))}
        got = fetch_and_store(
            http,
            man,
            url=c["url"],
            firm_id=fid,
            source="ir",
            doc_class=c["doc_class"],
            doc_type=f"ir:{c['doc_class']}",
            period=c.get("period", ""),
            filing_date=c.get("date", "")[:10],
            language=c.get("lang", lang),
            verified_id=src.get("verified_id", urlparse(c["url"]).netloc),
            title=c.get("title", ""),
            max_bytes=int(src.get("max_bytes", 40_000_000)),
        )
        stats["stored"] += bool(got)
    if len(cands) > cap:
        record_failure(fid, "ir", "", f"cap: {len(cands) - cap} candidates beyond max_docs={cap} not fetched")
    log(f"[ir] {fid}: {stats}")
    return stats


def js_include_urls(markup: str, page_url: str, pattern: str) -> list[str]:
    """Script URLs a page writes in with document.write (IR-CMS loaders such as ircms.irstreet.com/contents/export.php).
    The loader appends `escape(window.location.href)`; that is reproduced with the page's own URL."""
    from urllib.parse import quote

    out = []
    for m in re.finditer(pattern, markup):
        u = m.group(0)
        if u.endswith("url="):
            u += quote(page_url, safe="/:")
        u = "https:" + u if u.startswith("//") else u
        if u not in out:
            out.append(u)
    return out


def js_unwrap(js: str) -> str:
    """The HTML inside document.write('...') calls, with the JS string escapes undone."""
    parts = re.findall(r"document\.write\s*\(\s*'((?:[^'\\]|\\.)*)'\s*\)", js, re.S)
    return "".join(p.replace("\\'", "'").replace("\\/", "/").replace('\\"', '"') for p in parts) or js


def _js_include_links(http: Http, fid: str, markup: str, page_url: str, pattern: str) -> list[dict]:
    links: list[dict] = []
    for u in js_include_urls(markup, page_url, pattern):
        body = _fetch_listing(http, fid, u)
        if body:
            links += page_links(js_unwrap(body), page_url)
    return links


def _q4(http: Http, fid: str, page_url: str, src: dict) -> list[dict]:
    markup = _fetch_listing(http, fid, page_url)
    if markup is None:
        return []
    view = q4_view(markup)
    if "ViewType" not in view:
        record_failure(fid, "ir", page_url, "q4: page defines no view parameters; feed not queried")
        return []
    p = urlparse(page_url)
    out: list[dict] = []
    for path, kind, field in (
        ("/Services/EventService.svc/GetEventList", "events", "GetEventListResult"),
        ("/Services/FinancialReportService.svc/GetFinancialReportList", "reports", "GetFinancialReportListResult"),
    ):
        url = f"{p.scheme}://{p.netloc}{path}"
        try:
            r = http.get(url, method="POST", json_body=q4_body(view, kind), headers={"Content-Type": "application/json"})
            data = r.json().get(field) if r.status_code == 200 else None
        except Exception as exc:
            record_failure(fid, "ir", url, f"q4 {kind}: {exc}")
            continue
        if data is None:
            record_failure(fid, "ir", url, f"q4 {kind}: http {r.status_code}")
            continue
        if kind == "events":
            out += feed_select(q4_docs(data), src)
            webcasts = [{"title": e.get("Title"), "date": e.get("StartDate"), "webcast": e.get("WebCastLink")} for e in data]
            (STATE / f"ir_{fid}_q4_events.json").write_text(json.dumps(webcasts, ensure_ascii=False, indent=0))
        else:
            docs = []
            for rep in data:
                for d in rep.get("Documents") or []:
                    docs.append(
                        {
                            "url": d.get("DocumentPath") or "",
                            "title": f"{rep.get('ReportTitle')} | {d.get('DocumentTitle')}",
                            "date": rep.get("ReportDate") or "",
                            "context": rep.get("ReportSubType") or "",
                        }
                    )
            out += feed_select(docs, src)
    return out


def _dig(obj, path: str):
    for part in [x for x in path.split(".") if x]:
        if isinstance(obj, list):
            obj = obj[int(part)] if part.isdigit() and int(part) < len(obj) else None
        elif isinstance(obj, dict):
            obj = obj.get(part)
        else:
            return None
    return obj


def _json_list(http: Http, fid: str, j: dict, src: dict) -> list[dict]:
    try:
        r = http.get(j["url"])
        data = r.json() if r.status_code == 200 else None
    except Exception as exc:
        record_failure(fid, "ir", j["url"], f"json list: {exc}")
        return []
    if data is None:
        record_failure(fid, "ir", j["url"], f"json list http {r.status_code}")
        return []
    docs = []
    for it in _dig(data, j.get("items", "")) or []:
        u = _dig(it, j["url_path"])
        if not u:
            continue
        docs.append(
            {
                "url": urljoin(j.get("base", j["url"]), str(u)),
                "title": str(_dig(it, j.get("title_path", "title")) or ""),
                "date": str(_dig(it, j.get("date_path", "date")) or ""),
                "context": "",
            }
        )
    return feed_select(docs, src)
