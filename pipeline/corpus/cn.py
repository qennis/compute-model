"""CN corpus pull: every firm under `china:` in configs/corpus_firms.yaml, 2019-01-01 to today.

Sources (each verified live on 2026-10-26 before use; evidence/provenance/hillclimb/readings/CN.md):
- cninfo announcement search (POST /new/hisAnnouncement/query): periodic reports by category, IR records (tabName=relation, the
  SZSE 投资者关系信息 feed), and title searches (业绩说明会, 投资者关系活动记录表, 招股说明书, 问询函). orgId from cninfo's own
  search API (POST /new/information/topSearch/query), never guessed.
- SZSE 互动易 (irm.cninfo.com.cn /newircs/company/question): investor Q&A of SZSE firms.
- SSE e互动 (sns.sseinfo.com /ajax/userfeeds.do): investor Q&A of SSE firms (the public feed shows about the last month only).
- SSE STAR review site (query.sse.com.cn SH_XM_LB / GP_GPZCZ_SHXXPL): prospectus drafts, inquiry letters and replies.
- SZSE review site (listing.szse.cn /api/ras/projectrends): the same for SZSE filings.
- SSE 上证路演中心 (roadshow.sseinfo.com public JSON API, form-encoded POSTs found in the site's own JS bundle): every
  results briefing (业绩说明会) an SSE firm held there, with the answers given (and the questions they answer) as JSON.
- HKEX title search (www1.hkexnews.hk/search/titleSearchServlet.do): annual / interim reports, results announcements, listing docs.
- huawei.com: Huawei annual reports.

Run: nice -n 15 <python> -m pipeline.corpus.cn pull [--firms a,b] [--tier 1]; ... extract; ... coverage.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

import yaml

from pipeline.corpus import cn_net
from pipeline.corpus.cn_net import ROOT, FetchError, Http, Store

WINDOW_START = "2019-01-01"
TODAY = date.today().isoformat()
BUDGET_BYTES = 4 * 1024**3
MIN_FREE_GB = 6.0
STATE = cn_net.RAW_DIR / "_state.json"
CST = timezone(timedelta(hours=8))

CNINFO_QUERY = "http://www.cninfo.com.cn/new/hisAnnouncement/query"
CNINFO_SEARCH = "http://www.cninfo.com.cn/new/information/topSearch/query"
CNINFO_STATIC = "http://static.cninfo.com.cn/"
PERIODIC_CATS = {
    "annual_report": "category_ndbg_szsh",
    "half_year_report": "category_bndbg_szsh",
    "q1_report": "category_yjdbg_szsh",
    "q3_report": "category_sjdbg_szsh",
}
IRM = "https://irm.cninfo.com.cn"
SNS = "https://sns.sseinfo.com"
SSE_QUERY = "https://query.sse.com.cn"
SSE_STATIC = "https://static.sse.com.cn"
SZSE_LISTING = "https://listing.szse.cn"
SZSE_STATIC = "https://reportdocs.static.szse.cn"
HKEX = "https://www1.hkexnews.hk"
ROADSHOW = "https://roadshow.sseinfo.com/base-service/api/pub/v1"

# Review-site search keywords (a substring of the issuer's full name on the SSE / SZSE review lists). Firms that listed or filed
# for an A-share IPO under the registration system (2019 on). The list is matched by name and the match is checked by eye in
# the reading; a wrong match is visible in the manifest's verified_id (the review project number and full name).
REVIEW_KEYWORDS = {
    "smic": ("sse", "中芯国际"),
    "huahong": ("sse", "华虹半导体"),
    "nexchip": ("sse", "晶合集成"),
    "cambricon": ("sse", "寒武纪"),
    "hygon": ("sse", "海光信息"),
    "moorethreads": ("sse", "摩尔线程"),
    "metax": ("sse", "沐曦"),
    "amec": ("sse", "中微半导体"),
    "piotech": ("sse", "拓荆科技"),
    "acm_sh": ("sse", "盛美半导体"),
    "hwatsing": ("sse", "华海清科"),
    "kingsemi": ("sse", "芯源微"),
    "skyverse": ("sse", "中科飞测"),
    "fortune_precision": ("sse", "富创精密"),
    "anji": ("sse", "安集微电子"),
    "cxmt": ("sse", "长鑫"),
    "xmc": ("sse", "武汉新芯"),
    "ymtc": ("sse", "长江存储"),
    "sien": ("sse", "芯恩"),
    "smee": ("sse", "上海微电子"),
    "cansemi": ("szse", "粤芯"),
}
# also tried on the other exchange for the unlisted firms (a filing could be on either)
UNLISTED_ALSO = {
    "cxmt": ("szse", "长鑫"),
    "xmc": ("szse", "新芯"),
    "ymtc": ("szse", "长江存储"),
    "sien": ("szse", "芯恩"),
    "smee": ("szse", "上海微电子"),
    "cansemi": ("sse", "粤芯"),
}
# cninfo names for the unlisted firms (a listing since the yaml was written would show up here)
CNINFO_NAME_PROBE = {"cxmt": "长鑫", "xmc": "新芯", "cansemi": "粤芯", "ymtc": "长江存储", "sien": "芯恩", "smee": "上海微电子"}

# SSE review site file types kept (prospectus drafts, inquiry letters, replies); others (audit reports, sponsor letters) skipped
SSE_FILE_TYPES = {30: "prospectus", 5: "inquiry_letter", 6: "inquiry_reply", 35: "review_decision", 38: "review_decision"}


# ----------------------------------------------------------------------------------------------------------------------------
# firms
# ----------------------------------------------------------------------------------------------------------------------------
def load_firms(path: Path = ROOT / "configs" / "corpus_firms.yaml") -> list[dict]:
    """The firms under `china:` in configs/corpus_firms.yaml, each with its group and its A-share and HK tickers."""
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    out = []
    for group, firms in (doc.get("china") or {}).items():
        for f in firms:
            a = [t for t in f.get("tickers", []) if t.endswith((".SH", ".SZ"))]
            hk = [t for t in f.get("tickers", []) if t.endswith(".HK")]
            out.append({**f, "group": group, "a_tickers": a, "hk_tickers": hk})
    return out


TIER1_ORDER = [
    "smic",
    "huahong",
    "cxmt",
    "ymtc",
    "xmc",
    "cansemi",
    "cambricon",
    "hygon",
    "huawei",
    "tongfu",
    "naura",
    "amec",
    "piotech",
    "acm_sh",
    "hwatsing",
    "kingsemi",
    "skyverse",
    "smee",
    "fortune_precision",
    "yingjie",
    "jlmag",
    "northern_re",
]


def ordered(firms: list[dict]) -> list[dict]:
    """Firms in pull order: by tier, then tier 1's set order."""
    rank = {f: i for i, f in enumerate(TIER1_ORDER)}
    return sorted(firms, key=lambda f: (f["tier"], rank.get(f["id"], 999)))


# ----------------------------------------------------------------------------------------------------------------------------
# pure helpers (tested offline)
# ----------------------------------------------------------------------------------------------------------------------------
def fw2ascii(s: str) -> str:
    """Full-width ASCII characters mapped to their half-width forms."""
    return "".join(chr(ord(c) - 0xFEE0) if 0xFF01 <= ord(c) <= 0xFF5E else c for c in (s or ""))


def epoch_ms_date(v) -> str | None:
    """A millisecond epoch timestamp as a China Standard Time date (YYYY-MM-DD), or None."""
    if v in (None, "", 0, "0"):
        return None
    try:
        return datetime.fromtimestamp(int(str(v)) / 1000.0, CST).strftime("%Y-%m-%d")
    except (TypeError, ValueError, OverflowError, OSError):
        return None


PERIODIC_SKIP = ("摘要", "英文", "取消", "提示性", "港股公告", "H股公告", "关于", "披露", "说明", "致歉", "延期", "问询", "审核意见", "补充公告", "更正公告")


def classify_periodic(title: str) -> tuple[str, str] | None:
    """A cninfo periodic-report title -> (doc_type, period) for the FULL text, or None (summary, English, notices...)."""
    t = fw2ascii(title or "").replace(" ", "")
    if any(k in t for k in PERIODIC_SKIP):
        return None
    m = re.search(r"(20\d{2})年", t)
    if not m:
        return None
    y = m.group(1)
    if "半年度报告" in t or "半年报" in t or "中期报告" in t:
        return "half_year_report", f"H1-{y}"
    if re.search(r"(第一|一)季度报告", t):
        return "q1_report", f"Q1-{y}"
    if re.search(r"(第三|三)季度报告", t):
        return "q3_report", f"Q3-{y}"
    if "年度报告" in t or "年报" in t:
        return "annual_report", f"FY{y}"
    return None


IR_RECORD_RE = re.compile(r"投资者关系活动记录表|调研活动信息|投资者关系管理信息|路演活动信息|投资者关系活动记录|接待调研|调研记录")
BRIEFING_RECORD_RE = re.compile(r"业绩说明会.*(召开情况|记录|纪要|问答|实录|情况的公告)|(记录|纪要|实录).*业绩说明会")
NOTICE_RE = re.compile(r"关于(举行|举办|召开|参加).*(说明会|交流会).*公告$|预告|邀请函")
POLICY_RE = re.compile(r"制度")


def classify_ir(title: str, relation_feed: bool = False) -> str | None:
    """IR record vs results-briefing record vs notice/policy (None)."""
    t = fw2ascii(title or "")
    if POLICY_RE.search(t):
        return None
    if BRIEFING_RECORD_RE.search(t):
        return "results_briefing"
    if relation_feed:  # everything on the SZSE relation feed is an IR record (业绩说明会、路演活动信息 is one too)
        return "results_briefing" if re.search(r"业绩.{0,4}说明会", t) and not IR_RECORD_RE.search(t) else "ir_activity_record"
    if NOTICE_RE.search(t):  # the notice THAT a briefing will be held: kept (small) as proof the event happened
        return "briefing_notice" if re.search(r"说明会|交流会", t) else None
    if IR_RECORD_RE.search(t):
        return "ir_activity_record"
    return None


def classify_ipo_title(title: str) -> str | None:
    """cninfo title -> prospectus / inquiry_reply / inquiry_letter, or None."""
    t = fw2ascii(title or "")
    if any(k in t for k in ("摘要", "提示性公告", "英文", "附录", "更正公告", "取消")):
        return None
    if re.search(r"招股(说明书|意向书)", t) and "关于" not in t:
        return "prospectus"
    if re.search(r"问询函", t) and re.search(r"回复|答复", t):
        return "inquiry_reply"
    if re.search(r"问询函$", t):
        return "inquiry_letter"
    return None


def year_of(d: str | None) -> str:
    """The year (first four characters) of a date string, or ""."""
    return (d or "")[:4]


def hk_classify(long_text: str, title: str) -> str | None:
    """HKEX headline category + title -> doc_type (annual / interim report, results announcement, listing document)."""
    lt = html.unescape(long_text or "")
    tt = html.unescape(title or "")
    if "[Annual Report" in lt:  # also "[Annual Report / Environmental, Social and Governance Information/Report]"
        return "hk_annual_report"
    if "[Interim/Half-Year Report" in lt:
        return "hk_interim_report"
    if "[Quarterly Report" in lt:
        return "hk_quarterly_report"
    if re.search(r"\[(Final|Interim|Quarterly) Results", lt):
        return "hk_results"
    if "Listing Documents" in lt and re.search(r"Offering|Prospectus|Listing Document", lt + tt, re.I):
        return "hk_prospectus"
    return None


def hk_period(doc_type: str, title: str, pub: str) -> str:
    """The period label of an HKEX document from its type, title and publication date."""
    t = html.unescape(title or "")
    y = re.search(r"(20\d{2})", t)
    pub_y, pub_m = int(pub[:4]), int(pub[5:7])
    if doc_type == "hk_annual_report":
        return f"FY{y.group(1) if y else pub_y - 1}"
    if doc_type == "hk_interim_report":
        return f"H1-{y.group(1) if y else pub_y}"
    if doc_type == "hk_prospectus":
        return pub[:4]
    low = t.lower()
    m3 = re.search(r"three months ended\s+(?:\d{1,2}\s+)?(march|june|september|december)", low)
    if m3:
        q = {"march": "Q1", "june": "Q2", "september": "Q3", "december": "Q4"}[m3.group(1)]
        yy = re.search(r"(20\d{2})", low[m3.end() :])
        return f"{q}-{yy.group(1) if yy else (pub_y - 1 if q == 'Q4' and pub_m <= 4 else pub_y)}"
    if "first quarter" in low or "three months ended 31 march" in low:
        return f"Q1-{pub_y}"
    if "third quarter" in low or "nine months" in low or "30 september" in low:
        return f"Q3-{pub_y}"
    if "second quarter" in low:
        return f"Q2-{pub_y}"
    if "fourth quarter" in low:
        return f"Q4-{pub_y - 1 if pub_m <= 4 else pub_y}"
    if "interim" in low or "six months" in low or "30 june" in low:
        return f"H1-{pub_y}"
    if "annual" in low or "year ended" in low or "31 december" in low:
        return f"FY{pub_y - 1 if pub_m <= 6 else pub_y}"
    # by publication month
    return {
        1: f"FY{pub_y - 1}",
        2: f"FY{pub_y - 1}",
        3: f"FY{pub_y - 1}",
        4: f"FY{pub_y - 1}",
        5: f"Q1-{pub_y}",
        6: f"Q1-{pub_y}",
        7: f"H1-{pub_y}",
        8: f"H1-{pub_y}",
        9: f"H1-{pub_y}",
        10: f"Q3-{pub_y}",
        11: f"Q3-{pub_y}",
        12: f"Q3-{pub_y}",
    }[pub_m]


def sns_page_items(page_html: str) -> list[dict]:
    """SSE e互动 feed HTML -> [{question, answer, date}] (best effort; the raw page is what is stored)."""
    items = []
    for block in re.split(r'<div class="m_feed_item m_question"', page_html)[1:]:
        txt = [
            re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", m))).strip() for m in re.findall(r'<div class="m_feed_txt"[^>]*>(.*?)</div>', block, re.S)
        ]
        dates = re.findall(r"(20\d{2}年\d{1,2}月\d{1,2}日)", block)
        items.append({"question": txt[0] if txt else "", "answer": txt[1] if len(txt) > 1 else "", "date": dates[-1] if dates else ""})
    return items


def roadshow_activity_date(act: dict) -> str:
    """The roadshow API's startDate ('2025-10-30 00:00:00'); startTime carries only the clock time (date 1970-01-01)."""
    return (act.get("startDate") or "")[:10]


# ----------------------------------------------------------------------------------------------------------------------------
# state / guards
# ----------------------------------------------------------------------------------------------------------------------------
def load_state() -> dict:
    """The pull's resumable state (STATE), or {} when there is none."""
    return json.loads(STATE.read_text()) if STATE.exists() else {}


def mark(state: dict, key: str, info: dict) -> None:
    """Record a step as done in the pull state and write the state file atomically."""
    state[key] = {**info, "when": cn_net.now_utc()}
    STATE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=1))
    tmp.replace(STATE)


def free_gb() -> float:
    """Free disk space on / in GiB."""
    return shutil.disk_usage("/").free / 1024**3


def memory_state() -> tuple[float, float]:
    """(swap used in GB, system-wide free-memory percentage) from `sysctl vm.swapusage` and `memory_pressure` (macOS)."""
    import subprocess

    try:
        sw = subprocess.run(["sysctl", "-n", "vm.swapusage"], capture_output=True, text=True, timeout=30).stdout
        mp = subprocess.run(["memory_pressure"], capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        return 0.0, 100.0
    return parse_memory_state(sw, mp)


def parse_memory_state(swapusage: str, memory_pressure: str) -> tuple[float, float]:
    """(swap used in GiB, free memory percentage) from the outputs of sysctl vm.swapusage and memory_pressure."""
    m = re.search(r"used\s*=\s*([\d.]+)([MG])", swapusage)
    used = float(m.group(1)) / (1024 if m.group(2) == "M" else 1) if m else 0.0
    f = re.search(r"free percentage:\s*(\d+)%", memory_pressure)
    return used, float(f.group(1)) if f else 100.0


def wait_for_load(limit: float = 7.0) -> None:
    """The load gate before each batch (CORPUS_COMMON.md): 1-min load <= limit, free memory >= 25%, swap not gated; polls each 60 s."""
    waited = 0
    while True:
        load = os.getloadavg()[0]
        swap, free = memory_state()
        if load <= limit and free >= 25:  # swap is logged only (macOS keeps it high long after memory frees)
            return
        if waited % 600 == 0:
            log(f"gate: load {load:.1f} (max {limit}), swap {swap:.1f} GB (not gated), free mem {free:.0f}% (min 25): waiting")
        time.sleep(60)
        waited += 60


def log(msg: str) -> None:
    """Print a timestamped progress line."""
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


class Stop(Exception):
    """Raised to end a pull pass early (time, disk or memory limit)."""

    pass


# ----------------------------------------------------------------------------------------------------------------------------
# the puller
# ----------------------------------------------------------------------------------------------------------------------------
class Puller:
    """The CN pull: per firm, exchange periodic and IR filings, Q&A platforms, HKEX and review records, resumable through the state file."""

    def __init__(self, http: Http, store: Store, state: dict, skip_steps: tuple = (), periodic_types: tuple = (), periodic_since: int = 0):
        self.http, self.store, self.state = http, store, state
        self.periodic_since = periodic_since  # tier 2: only report periods from this year on in this pass (0: all)
        self.skip_steps = skip_steps  # step names (the part before the first ':') not run in this pass
        self.periodic_types = periodic_types  # tier 2: only these periodic classes in this pass (empty: all)

    # ---- download one document ------------------------------------------------------------------------------------------------
    def fetch_doc(
        self,
        firm: dict,
        url: str,
        doc_type: str,
        period: str,
        *,
        title: str,
        pub_date: str | None,
        source: str,
        verified_id: str,
        language: str = "zh",
        est_bytes: int = 0,
        headers: dict | None = None,
        alt_urls: tuple[str, ...] = (),
    ) -> bool:
        if self.store.has_url(url) or any(self.store.has_url(u) for u in alt_urls):
            return True
        if self.store.bytes_used() + est_bytes > BUDGET_BYTES:
            self.store.fail(firm["id"], doc_type, period, url, source, "skipped: CN disk budget (4 GB) reached")
            return False
        if free_gb() < MIN_FREE_GB:
            raise Stop(f"free disk {free_gb():.1f} GB < {MIN_FREE_GB}")
        try:
            try:
                tmp, status, ctype, final, size = self.http.download(url, cn_net.RAW_DIR / firm["id"], headers=headers or {})
            except FetchError as exc:
                if exc.status != 404 or not alt_urls:
                    raise
                url, alt_urls = alt_urls[0], alt_urls[1:]  # the old path layout (e.g. SSE's /stock prefix before ~2021)
                return self.fetch_doc(
                    firm,
                    url,
                    doc_type,
                    period,
                    title=title,
                    pub_date=pub_date,
                    source=source,
                    verified_id=verified_id,
                    language=language,
                    est_bytes=est_bytes,
                    headers=headers,
                    alt_urls=alt_urls,
                )
        except FetchError as exc:
            self.store.fail(firm["id"], doc_type, period, url, source, f"fetch failed: {exc}")
            log(f"  FAIL {doc_type} {period} {url}: {exc}")
            return False
        head = open(tmp, "rb").read(512)
        if size < 200 or (url.lower().endswith(".pdf") and not head.startswith(b"%PDF")):
            tmp.unlink()
            self.store.fail(firm["id"], doc_type, period, url, source, f"not a document (size {size}, head {head[:40]!r})")
            log(f"  BAD {doc_type} {period} {url}")
            return False
        self.store.put_file(
            tmp,
            {
                "url": url,
                "final_url": final,
                "http_status": status,
                "content_type": ctype,
                "firm_id": firm["id"],
                "doc_type": doc_type,
                "period": period,
                "language": language,
                "verified_id": verified_id,
                "source": source,
                "title": title,
                "pub_date": pub_date or "",
            },
        )
        log(f"  ok {doc_type} {period} {size / 1e6:.1f}MB {title[:50]}")
        return True

    def store_listing(
        self,
        firm: dict,
        doc_type: str,
        period: str,
        url: str,
        content: bytes,
        *,
        title: str,
        source: str,
        verified_id: str,
        doc_key: str,
        ctype: str = "application/json",
        pub_date: str = "",
    ) -> None:
        if self.store.has_key(doc_key):
            return
        self.store.put_bytes(
            content,
            {
                "url": url,
                "final_url": url,
                "http_status": 200,
                "content_type": ctype,
                "firm_id": firm["id"],
                "doc_type": doc_type,
                "period": period,
                "language": "zh",
                "verified_id": verified_id,
                "source": source,
                "title": title,
                "pub_date": pub_date or TODAY,
                "doc_key": doc_key,
            },
        )

    # ---- cninfo -----------------------------------------------------------------------------------------------------------
    def org_id(self, code: str) -> tuple[str, str]:
        key = f"orgid:{code}"
        if key in self.state:
            return self.state[key]["org_id"], self.state[key]["name"]
        rows = self.http.json("POST", CNINFO_SEARCH, data={"keyWord": code, "maxNum": 10})
        hit = [r for r in rows if r.get("code") == code and r.get("category") == "A股"]
        if not hit:
            raise FetchError(f"cninfo topSearch has no A-share row for {code}")
        mark(self.state, key, {"org_id": hit[0]["orgId"], "name": hit[0]["zwjc"]})
        return hit[0]["orgId"], hit[0]["zwjc"]

    def cninfo_query(
        self, code: str, org: str, *, category: str = "", searchkey: str = "", tab: str = "fulltext", since: str = WINDOW_START, until: str = TODAY
    ) -> list[dict]:
        out: list[dict] = []
        page = 1
        while page <= 40:
            body = {
                "column": "szse",
                "tabName": tab,
                "pageSize": 30,
                "pageNum": page,
                "stock": f"{code},{org}",
                "seDate": f"{since}~{until}",
                "category": category,
                "searchkey": searchkey,
                "plate": "",
                "secid": "",
                "sortName": "",
                "sortType": "",
                "isHLtitle": "true",
            }
            doc = self.http.json("POST", CNINFO_QUERY, data=body)
            anns = doc.get("announcements") or []
            out.extend(a for a in anns if a.get("secCode") == code)
            if not anns or not doc.get("hasMore"):
                break
            page += 1
        return out

    @staticmethod
    def clean_title(a: dict) -> str:
        return re.sub(r"<[^>]+>", "", a.get("announcementTitle") or "")

    def cn_periodic(self, firm: dict, code: str, org: str, types: tuple = (), since: int = 0) -> None:
        seen = 0
        for doc_type, cat in PERIODIC_CATS.items():
            if types and doc_type not in types:
                continue
            if firm["tier"] == 2 and doc_type in ("q1_report", "q3_report") and self.store.bytes_used() > 0.85 * BUDGET_BYTES:
                self.store.fail(firm["id"], doc_type, "*", "", "cninfo", "skipped: tier 2 quarterly reports dropped to stay in budget")
                continue
            anns = self.cninfo_query(code, org, category=cat)
            picks: dict[tuple[str, str], tuple] = {}
            for a in anns:
                title = self.clean_title(a)
                c = classify_periodic(title)
                if not c or not a.get("adjunctUrl"):
                    continue
                dt, period = c
                if dt != doc_type or (since and int(re.sub(r"\D", "", period)[-4:]) < since):
                    continue
                pub = epoch_ms_date(a.get("announcementTime"))
                # keep every full-text version (a corrected report is a second file), newest first
                picks.setdefault((period, a["adjunctUrl"]), (pub, title, a))
            for (period, rel), (pub, title, a) in sorted(picks.items(), key=lambda kv: kv[1][0] or "", reverse=True):
                seen += 1
                self.fetch_doc(
                    firm,
                    CNINFO_STATIC + rel,
                    doc_type,
                    period,
                    title=title,
                    pub_date=pub,
                    source="cninfo",
                    verified_id=f"cninfo:{code}:{org}",
                    est_bytes=int(a.get("adjunctSize") or 0) * 1024,
                )
        log(f"  periodic {code}: {seen} candidates")

    def cn_ir(self, firm: dict, code: str, org: str) -> None:
        cands: dict[str, tuple] = {}
        if code.startswith(("0", "3")):
            for a in self.cninfo_query(code, org, tab="relation"):
                dt = classify_ir(self.clean_title(a), relation_feed=True)
                if dt:
                    cands[a["adjunctUrl"]] = (dt, a)
        for key in ("投资者关系活动记录表", "业绩说明会", "调研活动", "投资者关系"):
            for a in self.cninfo_query(code, org, searchkey=key):
                dt = classify_ir(self.clean_title(a))
                if dt and a.get("adjunctUrl"):
                    cands.setdefault(a["adjunctUrl"], (dt, a))
        rows = sorted(cands.items(), key=lambda kv: kv[1][1].get("announcementTime") or 0, reverse=True)
        for rel, (dt, a) in rows:
            pub = epoch_ms_date(a.get("announcementTime"))
            self.fetch_doc(
                firm,
                CNINFO_STATIC + rel,
                dt,
                year_of(pub),
                title=self.clean_title(a),
                pub_date=pub,
                source="cninfo",
                verified_id=f"cninfo:{code}:{org}",
                est_bytes=int(a.get("adjunctSize") or 0) * 1024,
            )
        log(f"  IR {code}: {len(rows)} candidates")

    def cn_ipo_titles(self, firm: dict, code: str, org: str) -> None:
        cands: dict[str, tuple] = {}
        for key in ("招股说明书", "招股意向书", "问询函"):
            for a in self.cninfo_query(code, org, searchkey=key):
                dt = classify_ipo_title(self.clean_title(a))
                if dt and a.get("adjunctUrl"):
                    cands.setdefault(a["adjunctUrl"], (dt, a))
        for rel, (dt, a) in sorted(cands.items(), key=lambda kv: kv[1][1].get("announcementTime") or 0, reverse=True):
            pub = epoch_ms_date(a.get("announcementTime"))
            self.fetch_doc(
                firm,
                CNINFO_STATIC + rel,
                dt,
                year_of(pub),
                title=self.clean_title(a),
                pub_date=pub,
                source="cninfo",
                verified_id=f"cninfo:{code}:{org}",
                est_bytes=int(a.get("adjunctSize") or 0) * 1024,
            )
        log(f"  prospectus/inquiry titles {code}: {len(cands)} candidates")

    # ---- investor Q&A ---------------------------------------------------------------------------------------------------
    def irm_qa(self, firm: dict, code: str, org: str) -> None:
        ref = f"{IRM}/ssessgs/S{code}/index"
        self.http.get(ref)  # session cookie
        hdr = {"Content-Type": "application/json;charset=utf-8", "X-Requested-With": "XMLHttpRequest", "Referer": ref, "Origin": IRM}
        page, n, snap = 1, 0, TODAY
        while page <= 200:
            url = f"{IRM}/newircs/company/question?stockcode={code}&orgId={org}&pageSize=50&pageNum={page}&keyWord=&startDay={WINDOW_START}&endDay={TODAY}"
            res = self.http.request("POST", url, headers=hdr)
            doc = res.json()
            rows = doc.get("rows") or []
            if not rows:
                break
            dates = sorted(d for d in (epoch_ms_date(r.get("pubDate")) for r in rows) if d) or [TODAY]
            self.store_listing(
                firm,
                "investor_qa",
                f"{dates[0]}..{dates[-1]}",
                url,
                res.content,
                title=f"互动易 问董秘 {code} page {page} (snapshot {snap}, total {doc.get('total')})",
                source="irm.cninfo.com.cn",
                verified_id=f"irm:{org}_{code}",
                doc_key=f"irm:{code}:{snap}:p{page}",
                pub_date=dates[-1],
            )
            n += len(rows)
            if page >= int(doc.get("totalPage") or 0):
                break
            page += 1
        log(f"  irm Q&A {code}: {n} records")

    def sns_qa(self, firm: dict, code: str) -> None:
        uid = self.http.request("POST", f"{SNS}/ajax/getCompany.do", data={"data": code}).text.strip()
        if not uid.isdigit():
            self.store.fail(firm["id"], "investor_qa", "", f"{SNS}/ajax/getCompany.do", "sns.sseinfo.com", f"no uid ({uid[:40]})")
            return
        n, snap = 0, TODAY
        for ftype, label in ((11, "最新回复"), (10, "最新提问")):
            page = 1
            while page <= 100:
                url = f"{SNS}/ajax/userfeeds.do?typeCode=company&type={ftype}&pageSize=10&uid={uid}&page={page}"
                res = self.http.get(url)
                items = sns_page_items(res.text)
                if not items:
                    break
                self.store_listing(
                    firm,
                    "investor_qa",
                    f"last-month-{snap}",
                    url,
                    res.content,
                    ctype="text/html",
                    title=f"上证e互动 {label} {code} page {page} (snapshot {snap})",
                    source="sns.sseinfo.com",
                    verified_id=f"sns:uid={uid}",
                    doc_key=f"sns:{code}:{snap}:t{ftype}:p{page}",
                )
                n += len(items)
                page += 1
        log(f"  e互动 Q&A {code}: {n} items (public feed covers about the last month)")

    def roadshow(self, firm: dict, code: str) -> int:
        """SSE 上证路演中心: every briefing the firm held there in the window; the activity list pages and, per activity, the
        answer pages (answers with the question each one answers) and the question pages are stored as JSON."""
        hdr = {"Referer": "https://roadshow.sseinfo.com/"}
        comp = self.http.json("POST", f"{ROADSHOW}/company/select_company_list", headers=hdr, data={"pageNo": 1, "pageSize": 10, "stockCode": code})
        hit = [c for c in comp["datas"][0]["records"] if c.get("stockCode") == code]
        if not hit:
            self.store.fail(
                firm["id"], "results_briefing", "", f"{ROADSHOW}/company/select_company_list", "roadshow.sseinfo.com", f"no roadshow company for {code}"
            )
            return 0
        cid = hit[0]["companyId"]
        acts: list[dict] = []
        page = 1
        while page <= 60:
            url = f"{ROADSHOW}/activity/select_company_activity_list"
            res = self.http.request("POST", url, headers=hdr, data={"companyId": cid, "pageNo": page, "pageSize": 50})
            d = res.json()["datas"][0]
            recs = d.get("records") or []
            acts.extend(recs)
            if not recs or page >= int(d.get("pages") or 0):
                break
            page += 1
        n = 0
        for a in acts:
            day = roadshow_activity_date(a)
            if not day or day < WINDOW_START:
                continue
            aid = a["id"]
            vid = f"roadshow:company={cid}:{code}:activity={aid}"
            for kind, url, body in (
                ("a", f"{ROADSHOW}/question_answer/answer_question_page", {"questionTypeList": [2, 3, 4], "askTypes": [1]}),
                ("q", f"{ROADSHOW}/question_answer/page_question_answer", {"questionType": 1}),
            ):
                page = 1
                while page <= 50:
                    key = f"roadshow:{aid}:{cid}:{kind}:p{page}"
                    if self.store.has_key(key):
                        page += 1
                        continue
                    res = self.http.request("POST", url, headers=hdr, data={**body, "pageNo": page, "pageSize": 100, "activityId": aid, "companyId": cid})
                    if res.status_code != 200:
                        raise FetchError(f"HTTP {res.status_code} from {url}", res.status_code)
                    d = res.json()["datas"][0]
                    recs = d.get("records") or []
                    if not recs and page > 1:
                        break
                    # the stored body is the API's JSON plus the activity record it belongs to (title, date, type)
                    payload = json.dumps({"activity": a, "kind": "answers" if kind == "a" else "questions", "response": res.json()}, ensure_ascii=False).encode(
                        "utf-8"
                    )
                    self.store_listing(
                        firm,
                        "results_briefing",
                        day[:4],
                        f"{url}?activityId={aid}&companyId={cid}&kind={kind}&pageNo={page}",
                        payload,
                        title=f"上证路演中心 {a.get('title')} {day} ({'答' if kind == 'a' else '问'} page {page}, total {d.get('total')})",
                        source="roadshow.sseinfo.com",
                        verified_id=vid,
                        doc_key=key,
                        pub_date=day,
                    )
                    n += 1
                    if page >= int(d.get("pages") or 0):
                        break
                    page += 1
        log(f"  roadshow {code}: {len(acts)} activities, {n} pages stored")
        return n

    # ---- exchange review sites ----------------------------------------------------------------------------------------------
    def sse_review(self, firm: dict, kw: str) -> int:
        hdr = {"Referer": "https://kcb.sse.com.cn/"}
        url = f"{SSE_QUERY}/statusAction.do?isPagination=true&sqlId=SH_XM_LB&pageHelp.pageSize=50&keyword={quote(kw)}"
        doc = self.http.json("GET", url, headers=hdr)
        projects = doc.get("result") or []
        n = 0
        for p in projects:
            num, name = p.get("stockAuditNum"), p.get("stockAuditName")
            files = (
                self.http.json("GET", f"{SSE_QUERY}/commonSoaQuery.do?isPagination=false&sqlId=GP_GPZCZ_SHXXPL&stockAuditNum={num}", headers=hdr).get("result")
                or []
            )
            log(f"  SSE review {kw}: project {num} {name}: {len(files)} files")
            for f in sorted(files, key=lambda f: f.get("fileUpdateTime") or "", reverse=True):
                dt = SSE_FILE_TYPES.get(int(f.get("fileType") or 0))
                if not dt or "法律意见书" in (f.get("fileTitle") or ""):  # lawyers' opinions: legal form only, skipped
                    continue
                pub = (f.get("fileUpdateTime") or "")[:8]
                pub = f"{pub[:4]}-{pub[4:6]}-{pub[6:8]}" if len(pub) == 8 else ""
                n += self.fetch_doc(
                    firm,
                    SSE_STATIC + f["filePath"],
                    dt,
                    year_of(pub),
                    title=f.get("fileTitle") or "",
                    pub_date=pub,
                    source="kcb.sse.com.cn",
                    verified_id=f"sse_review:{num}:{name}",
                    est_bytes=int(f.get("fileSize") or 0),
                    headers=hdr,
                    alt_urls=(SSE_STATIC + "/stock" + f["filePath"],),
                )
        return len(projects)

    def szse_review(self, firm: dict, kw: str) -> int:
        hdr = {"Referer": f"{SZSE_LISTING}/projectdynamic/ipo/index.html"}
        doc = self.http.json("GET", f"{SZSE_LISTING}/api/ras/projectrends/query?bizType=1&keywords={quote(kw)}&pageIndex=0&pageSize=20", headers=hdr)
        projects = doc.get("data") or []
        for p in projects:
            pid, name = p["prjid"], p["cmpnm"]
            d = self.http.json("GET", f"{SZSE_LISTING}/api/ras/projectrends/details?id={pid}", headers=hdr).get("data") or {}
            groups = [("disclosureMaterials", None), ("enquiryResponseAttachment", "inquiry_reply")]
            n = 0
            for g, forced in groups:
                for f in d.get(g) or []:
                    if forced:
                        dt = forced
                    elif (f.get("matnm") or "") == "招股说明书":
                        dt = "prospectus"
                    else:
                        continue
                    title = f"{f.get('dfnm')} {f.get('dftitle') or ''}".strip()
                    n += self.fetch_doc(
                        firm,
                        SZSE_STATIC + f["dfpth"],
                        dt,
                        year_of(f.get("ddt")),
                        title=title,
                        pub_date=f.get("ddt"),
                        source="listing.szse.cn",
                        verified_id=f"szse_review:{pid}:{name}",
                        headers=hdr,
                    )
            log(f"  SZSE review {kw}: project {pid} {name}: {n} files")
        return len(projects)

    # ---- HKEX -------------------------------------------------------------------------------------------------------------
    def hkex(self, firm: dict, hk_ticker: str) -> None:
        code5 = hk_ticker.split(".")[0].zfill(5)
        txt = self.http.get(f"{HKEX}/search/prefix.do?&callback=callback&lang=EN&type=A&name={code5}&market=SEHK").text
        info = json.loads(txt[txt.index("(") + 1 : txt.rindex(")")])
        hit = [s for s in info.get("stockInfo", []) if s.get("code") == code5]
        if not hit:
            self.store.fail(firm["id"], "hk_annual_report", "", "", "hkexnews", f"no HKEX stockId for {code5}")
            return
        sid = hit[0]["stockId"]
        for t1, t2g in (("40000", "-2"), ("10000", "3"), ("30000", "-2")):
            url = (
                f"{HKEX}/search/titleSearchServlet.do?sortDir=0&sortByOptions=DateTime&category=0&market=SEHK"
                f"&stockId={sid}&documentType=-1&fromDate={WINDOW_START.replace('-', '')}&toDate={TODAY.replace('-', '')}"
                f"&title=&searchType=1&t1code={t1}&t2Gcode={t2g}&t2code=-2&rowRange=500&lang=E"
            )
            doc = self.http.json("GET", url)
            rows = json.loads(doc.get("result") or "[]")
            for r in rows:
                dt = hk_classify(r.get("LONG_TEXT"), r.get("TITLE"))
                if not dt:
                    continue
                d, m, y = r["DATE_TIME"][:10].split("/")
                pub = f"{y}-{m}-{d}"
                title = html.unescape(r.get("TITLE") or "")
                if dt == "hk_prospectus" and not re.search(r"prospectus|global offering|listing document", title, re.I):
                    continue
                size = r.get("FILE_INFO") or ""
                est = int(float(re.sub(r"[^\d.]", "", size) or 0) * (1e6 if "MB" in size else 1e3))
                self.fetch_doc(
                    firm,
                    HKEX + r["FILE_LINK"],
                    dt,
                    hk_period(dt, title, pub),
                    title=title,
                    pub_date=pub,
                    source="hkexnews",
                    verified_id=f"hkex:{code5}:stockId={sid}",
                    language="en",
                    est_bytes=est,
                )
        log(f"  HKEX {code5} done")

    # ---- Huawei ------------------------------------------------------------------------------------------------------------
    def huawei(self, firm: dict) -> None:
        """Year pages (/en|cn/annual-report/<year>) carry one asset link (www-file.huawei.com/dam/asset/view/<id>.pdf); years
        without their own page redirect to the index, where each link follows its 'Annual Report <year>' caption."""
        dam = r"(?:https:)?//www-file\.huawei\.com/dam/asset/view/[0-9a-f]+\.pdf"
        for lang in ("en", "cn"):
            idx = self.http.get(f"https://www.huawei.com/{lang}/annual-report")
            index_map: dict[int, str] = {}
            if idx.status_code == 200:
                for m in re.finditer(dam, idx.text):
                    cap = re.sub(r"<[^>]+>", " ", idx.text[max(0, m.start() - 300) : m.start()])
                    ys = re.findall(r"(?:Annual Report|年报|年度报告)\s*(20\d{2})|(20\d{2})\s*年?(?:年度报告|年报)", cap)
                    if ys:
                        y = int([v for v in ys[-1] if v][0])
                        index_map.setdefault(y, m.group(0))
            for y in range(int(TODAY[:4]) - 1, 2017, -1):
                page = f"https://www.huawei.com/{lang}/annual-report/{y}"
                res = self.http.get(page)
                link = None
                if res.status_code == 200 and str(res.url).rstrip("/").endswith(str(y)):
                    links = list(dict.fromkeys(re.findall(dam, res.text)))
                    link = links[0] if links else None
                link = link or index_map.get(y)
                if not link:
                    self.store.fail(firm["id"], "annual_report", f"FY{y}", page, "huawei.com", f"no annual-report PDF link located ({lang})")
                    continue
                link = "https:" + link if link.startswith("//") else link
                self.fetch_doc(
                    firm,
                    link,
                    "annual_report",
                    f"FY{y}",
                    title=f"Huawei {y} annual report ({lang})",
                    pub_date="",
                    source="huawei.com",
                    verified_id=f"huawei.com:{page}",
                    language="en" if lang == "en" else "zh",
                )

    def huawei_pattern(self, firm: dict) -> int:
        """Years whose huawei.com page carries no PDF link: the file name pattern of the reports found
        (www-file.huawei.com/minisite/media/annual_report/annual_report_<year>_<lang>.pdf) is tried, English only (disk
        budget). A 404 is recorded as a failure; a hit is checked to be a PDF by fetch_doc."""
        have = {r["period"] for r in self.store.rows if r["firm_id"] == "huawei" and r["doc_type"] == "annual_report"}
        n = 0
        for y in range(int(TODAY[:4]) - 1, 2017, -1):
            if f"FY{y}" in have:
                continue
            url = f"https://www-file.huawei.com/minisite/media/annual_report/annual_report_{y}_en.pdf"
            n += self.fetch_doc(
                firm,
                url,
                "annual_report",
                f"FY{y}",
                title=f"Huawei {y} annual report (en)",
                pub_date="",
                source="huawei.com",
                verified_id=f"huawei.com:file-pattern:{y}",
                language="en",
            )
        return n

    # ---- per firm --------------------------------------------------------------------------------------------------------
    def run_step(self, firm: dict, step: str, fn, *args) -> None:
        key = f"{firm['id']}:{step}"
        if step.split(":")[0] in self.skip_steps:
            return
        prev = self.state.get(key) or {}
        if prev.get("ok") or prev.get("attempts", 0) >= 2:  # done, or failed twice: not retried again
            return
        wait_for_load()
        if free_gb() < MIN_FREE_GB:
            raise Stop(f"free disk {free_gb():.1f} GB < {MIN_FREE_GB}")
        try:
            res = fn(*args)
            mark(self.state, key, {"ok": True, "result": res if isinstance(res, (int, str)) else None})
        except (FetchError, ValueError, KeyError) as exc:
            log(f"  step {key} failed: {exc}")
            self.store.fail(firm["id"], step, "", "", step, f"step failed: {type(exc).__name__}: {exc}")
            mark(self.state, key, {"ok": False, "attempts": prev.get("attempts", 0) + 1, "error": f"{type(exc).__name__}: {exc}"[:300]})

    def firm(self, firm: dict) -> None:
        log(f"== {firm['id']} ({firm['name']}) tier {firm['tier']}; used {self.store.bytes_used() / 1e9:.2f} GB; free {free_gb():.1f} GB")
        for t in firm["a_tickers"]:
            code = t.split(".")[0]
            try:
                org, name = self.org_id(code)
            except FetchError as exc:
                self.store.fail(firm["id"], "orgid", "", CNINFO_SEARCH, "cninfo", str(exc))
                continue
            # IR records and Q&A first (small, and the main source of numbers), then filings, then periodic reports
            # (the bulk of the bytes: the disk budget, if it runs out, cuts the periodic reports of the last firms)
            self.run_step(firm, f"ir:{code}", self.cn_ir, firm, code, org)
            if code.startswith(("0", "3")):
                self.run_step(firm, f"irm:{code}", self.irm_qa, firm, code, org)
            else:
                self.run_step(firm, f"sns:{code}", self.sns_qa, firm, code)
                self.run_step(firm, f"roadshow:{code}", self.roadshow, firm, code)
            self.run_step(firm, f"ipo_titles:{code}", self.cn_ipo_titles, firm, code, org)
            if firm["tier"] == 1:
                self.run_step(firm, f"periodic:{code}", self.cn_periodic, firm, code, org)
            else:  # tier 2: one step per class, so a pass can take every firm's annual reports before any quarterly one
                for dt in PERIODIC_CATS:
                    if not self.periodic_types or dt in self.periodic_types:
                        sfx = f":since{self.periodic_since}" if self.periodic_since else ""
                        self.run_step(firm, f"periodic:{code}:{dt}{sfx}", self.cn_periodic, firm, code, org, (dt,), self.periodic_since)
        if not firm["a_tickers"] and firm["id"] in CNINFO_NAME_PROBE:
            self.run_step(firm, "cninfo_name_probe", self.name_probe, firm)
            probe = str((self.state.get(f"{firm['id']}:cninfo_name_probe") or {}).get("result") or "")
            if probe.startswith("listed:6"):  # listed on SSE since the yaml was written (steps added after the probe ran)
                code = probe.split(":")[1]
                self.run_step(firm, f"roadshow:{code}", self.roadshow, firm, code)
        for t in firm["hk_tickers"]:
            self.run_step(firm, f"hkex:{t}", self.hkex, firm, t)
        if firm["id"] in REVIEW_KEYWORDS:
            ex, kw = REVIEW_KEYWORDS[firm["id"]]
            self.run_step(firm, f"review:{ex}", self.sse_review if ex == "sse" else self.szse_review, firm, kw)
        if firm["id"] in UNLISTED_ALSO:
            ex, kw = UNLISTED_ALSO[firm["id"]]
            self.run_step(firm, f"review:{ex}", self.sse_review if ex == "sse" else self.szse_review, firm, kw)
        if firm["id"] == "huawei":
            self.run_step(firm, "huawei_ar", self.huawei, firm)
            self.run_step(firm, "huawei_ar_pattern", self.huawei_pattern, firm)

    def name_probe(self, firm: dict) -> str:
        """An unlisted firm (per the yaml) that has since listed shows up in cninfo's search by name: then pull it as listed."""
        rows = self.http.json("POST", CNINFO_SEARCH, data={"keyWord": CNINFO_NAME_PROBE[firm["id"]], "maxNum": 10})
        a = [r for r in rows if r.get("category") == "A股"]
        if not a:
            return "no A-share listing on cninfo"
        r = a[0]
        log(f"  {firm['id']} is listed now: {r['code']} {r['zwjc']} orgId {r['orgId']}")
        mark(self.state, f"orgid:{r['code']}", {"org_id": r["orgId"], "name": r["zwjc"]})
        self.run_step(firm, f"periodic:{r['code']}", self.cn_periodic, firm, r["code"], r["orgId"])
        self.run_step(firm, f"ir:{r['code']}", self.cn_ir, firm, r["code"], r["orgId"])
        self.run_step(firm, f"ipo_titles:{r['code']}", self.cn_ipo_titles, firm, r["code"], r["orgId"])
        if r["code"].startswith(("0", "3")):
            self.run_step(firm, f"irm:{r['code']}", self.irm_qa, firm, r["code"], r["orgId"])
        else:
            self.run_step(firm, f"sns:{r['code']}", self.sns_qa, firm, r["code"])
            self.run_step(firm, f"roadshow:{r['code']}", self.roadshow, firm, r["code"])
        return f"listed:{r['code']}:{r['orgId']}:{r['zwjc']}"


def main(argv: list[str] | None = None) -> int:
    """Command line for the CN corpus pull."""
    ap = argparse.ArgumentParser(prog="pipeline.corpus.cn")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pull")
    p.add_argument("--firms", default="")
    p.add_argument("--tier", type=int, default=0)
    p.add_argument("--max-minutes", type=float, default=0)
    p.add_argument("--skip-steps", default="", help="comma list of step names not run in this pass (e.g. periodic)")
    p.add_argument("--periodic-types", default="", help="tier 2: comma list of periodic classes for this pass")
    p.add_argument("--periodic-since", type=int, default=0, help="tier 2: only periods from this year on in this pass")
    ex = sub.add_parser("extract")
    ex.add_argument("--firms", default="")
    ex.add_argument("--types", default="", help="comma list of doc_types (default: all)")
    sub.add_parser("coverage")
    sub.add_parser("retry")
    a = ap.parse_args(argv)
    if a.cmd == "extract":
        from pipeline.corpus import cn_text

        return cn_text.main([a.firms, a.types])
    if a.cmd == "coverage":
        from pipeline.corpus import cn_coverage

        return cn_coverage.main()
    if a.cmd == "retry":
        return retry_timeouts()
    firms = ordered(load_firms())
    if a.firms:
        want = set(a.firms.split(","))
        firms = [f for f in firms if f["id"] in want]
    if a.tier:
        firms = [f for f in firms if f["tier"] == a.tier]
    store, state = Store(), load_state()
    http = Http()
    t0 = time.time()
    try:
        pull = Puller(http, store, state, tuple(filter(None, a.skip_steps.split(","))), tuple(filter(None, a.periodic_types.split(","))), a.periodic_since)
        for f in firms:
            if a.max_minutes and (time.time() - t0) / 60 > a.max_minutes:
                log("time limit reached; stopping (resumable)")
                break
            pull.firm(f)
    except Stop as exc:
        log(f"STOP: {exc}")
    except KeyboardInterrupt:
        log("interrupted (resumable)")
    finally:
        http.close()
        log(f"requests {http.n_requests}; stored {store.bytes_used() / 1e9:.2f} GB in {len(store.rows)} manifest rows")
    return 0


def retry_timeouts() -> int:
    """Re-fetch documents whose download timed out (a stalled transfer is recorded, then retried here once). The SSE review
    site's file path carries the publication date (..._YYYYMMDD_XXXX.pdf); the title is not in the failure log."""
    import csv as _csv

    store, state, http = Store(), load_state(), Http()
    firms = {f["id"]: f for f in load_firms()}
    try:
        pull = Puller(http, store, state)
        with open(cn_net.FAILURES, newline="", encoding="utf-8") as fh:
            rows = [r for r in _csv.DictReader(fh) if "Timeout" in r["reason"] and r["url"] and not store.has_url(r["url"])]
        for r in {r["url"]: r for r in rows}.values():
            wait_for_load()
            m = re.search(r"_(20\d{2})(\d{2})(\d{2})_", r["url"])
            pub = f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else ""
            ok = pull.fetch_doc(
                firms[r["firm_id"]],
                r["url"],
                r["doc_type"],
                r["period"],
                title=f"(retry) {r['url'].rsplit('/', 1)[-1]}",
                pub_date=pub,
                source=r["source"],
                verified_id=f"retry-of-failure:{r['when_utc']}",
                headers={"Referer": "https://kcb.sse.com.cn/"} if "sse.com.cn" in r["url"] else None,
                alt_urls=(r["url"].replace("sse.com.cn/disclosure/", "sse.com.cn/stock/disclosure/"),) if "sse.com.cn/disclosure/" in r["url"] else (),
            )
            log(f"retry {r['firm_id']} {r['url']}: {'ok' if ok else 'failed again'}")
    finally:
        http.close()
    return 0


def relabel_manifest() -> int:
    """Recompute doc_type / period of the HKEX rows from their titles with the current classifier (metadata only: payloads and
    paths are not touched): an interim *results* announcement labelled an interim *report* becomes hk_results, and periods
    are re-read by hk_period (e.g. 'three months ended <Month>' titles as quarters)."""
    import csv as _csv

    rows = list(_csv.DictReader(open(cn_net.MANIFEST, newline="", encoding="utf-8")))
    n = 0
    for r in rows:
        if r["source"] != "hkexnews":
            continue
        title = r["title"]
        dt = r["doc_type"]
        if dt == "hk_interim_report" and re.search(r"results", title, re.I):
            dt = "hk_results"
        per = hk_period(dt, title, r["pub_date"])
        if (dt, per) != (r["doc_type"], r["period"]):
            r["doc_type"], r["period"] = dt, per
            n += 1
    tmp = cn_net.MANIFEST.with_suffix(".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        w = _csv.DictWriter(fh, fieldnames=cn_net.MANIFEST_COLS, quoting=_csv.QUOTE_ALL)
        w.writeheader()
        w.writerows(rows)
    tmp.replace(cn_net.MANIFEST)
    return n


if __name__ == "__main__":
    sys.exit(main())
