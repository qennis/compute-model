"""CNKI (中国知网) thesis search: 硕博 only (CMFD 硕士 / CDFD 博士), through the owner's logged-in profile.

Written from the KNS8S layout, without a check against live mainland pages (only the overseas portal was seen live): every
selector has a text- or header-based fallback, the results page is checked against what a thesis page must show (rows marked
硕士 or 博士), and anything the parser does not recognise halts the run with the page saved (theses.Halt 'parser-mismatch').
`evkit theses run --probe` (one query and one abstract) checks the parsers live before a full run.

  search   {base}/kns8s/defaultresult/index?classid=LSTPFY1C&korder=SU&kw=<terms>   (主题 search in 学位论文; if the
           page lands elsewhere the runner clicks the 学位论文 tab once, then requires 硕士/博士 rows)
  results  the result table, columns found by their header text (题名, 作者, 学位授予单位/来源, 数据库, 年度/时间)
  abstract kcms2 detail page: title, author, institution, 导师, 学科专业, 摘要, 关键词, degree and year, and whether
           PDF / CAJ download controls exist
  full text the 'PDF下载' control first, then 'CAJ下载' / '整本下载'
The base can be a library proxy's rewritten host (EZproxy and similar): --base, or a full --search-url-template.
"""

from __future__ import annotations

import re
from urllib.parse import quote, urljoin

from bs4 import BeautifulSoup

from ..extract import strip_watermarks
from ..locate import strip_format_chars
from .theses import ResultsPage, ThesisHit

BASE = "https://kns.cnki.net"
THESIS_CLASSID = "LSTPFY1C"  # 学位论文 in KNS8S's 总库 class ids; checked on every page (rows must be 硕士/博士)
# The overseas portal (oversea.cnki.net) mirrors the KNS8S paths in English; its 'Theses & Dissertations' class id differs
# (B7ZYGRCM, children HNXQ58ZR and RJS22WAT; seen live).
OVERSEA_BASE = "https://oversea.cnki.net"
OVERSEA_THESIS_CLASSID = "B7ZYGRCM"


def clean_html(html: str) -> str:
    """CNKI's obfuscation removed BEFORE parsing (overseas portal): the '知网' watermark spliced into words as
    <span class="hrc">知网</span>, and invisible format characters (Unicode Cf: zero-width spaces, invisible separators,
    directional marks) between letters. The raw capture is never changed; the gate (evkit.locate.pre, evkit.extract) applies
    the same normalisation, so quotes taken from the cleaned text match the capture."""
    return strip_format_chars(strip_watermarks(html or ""))


def clean_text(text: str) -> str:
    """Rendered text: invisible characters removed; a watermark token (知网, 版权) spliced inside a word (between two Latin
    letters or digits) removed. (The rendered page hides the watermark span; any that show are spliced into a word.)"""
    t = strip_format_chars(text or "")
    return re.sub(r"(?<=[A-Za-z0-9])(?:知网|版权)(?=[A-Za-z0-9])", "", t)


HEADER_MAP = [  # Chinese (kns.cnki.net) and English (oversea.cnki.net) header texts
    (re.compile(r"题名|篇名|标题|^\s*Title", re.I), "title"),
    (re.compile(r"作者|^\s*Authors?\b", re.I), "author"),
    (re.compile(r"学位授予单位|授予单位|单位|来源|Institution|Source", re.I), "institution"),
    (re.compile(r"年度|时间|日期|年份|\bYear\b|\bDate\b", re.I), "year"),  # before db: '学位授予年度' is a year, not the database
    (re.compile(r"数据库|类型|学位|Database|\bType\b", re.I), "db"),
]
TOTAL_RX = [
    re.compile(r"共找到\s*([\d,，]+)\s*条"),
    re.compile(r"找到\s*([\d,，]+)\s*条(?:结果)?"),
    re.compile(r"共\s*([\d,，]+)\s*条(?:结果|记录)"),
    re.compile(r"\bTotal\s*:?\s*([\d,]+)\s*(?:articles|results|records)?", re.I),
    re.compile(r"\b([\d,]+)\s+results?\b", re.I),
]
ZERO_RX = re.compile(
    r"暂无数据|抱歉，?暂无|没有找到(?:相关|符合)|未找到(?:相关|符合)|找到\s*0\s*条|共找到\s*0\s*条|"
    r"\bTotal\s*:?\s*0\s*(?:articles|results)|No (?:relevant |matching )?(?:results|data|records|articles) (?:found|available)|"
    r"Sorry,? no",
    re.I,
)


def _txt(el) -> str:
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip() if el is not None else ""


def _attr(el, name: str) -> str:
    v = el.get(name) if el is not None else None
    return " ".join(v) if isinstance(v, list) else (v or "")


def degree_of(s: str) -> str:
    """博士 or 硕士 from a degree label (Chinese or English), else ""."""
    if re.search(r"博士|Doctor(?:al|ate)?|Ph\.?\s?D|Dissertation", s, re.I):
        return "博士"
    if re.search(r"硕士|Master", s, re.I):
        return "硕士"
    return ""


class CnkiSite:
    """CNKI's page selectors and parsers for the thesis connector."""

    name = "cnki"
    results_ready = "table.result-table-list, .result-table-list, #gridTable table, .no-content, .nodata, #countPageMark"
    detail_ready = ".wx-tit, #ChDivSummary, .doc-top"
    thesis_tab_selectors = ["a:has-text('学位论文')", "li:has-text('学位论文') a", "text=学位论文"]
    next_selectors = [
        "#PageNext",
        "a#PageNext",
        "a.pagesnums:has-text('下一页')",
        "a:has-text('下一页')",
        "a.pagesnums:has-text('Next')",
        "a:text-is('Next')",
        "a:text-is('Next Page')",
    ]
    pdf_selectors = ["#pdfDown", "a#pdfDown", ".btn-dlpdf a", "a:has-text('PDF下载')"]
    caj_selectors = ["#cajDown", "a#cajDown", ".btn-dlcaj a", "a:has-text('CAJ下载')", "a:has-text('整本下载')"]

    def __init__(self, base: str = BASE, search_url_template: str = ""):
        self.base = base.rstrip("/")
        self.home = self.base + "/kns8s/"
        # Outside mainland China kns.cnki.net serves a mismatched CDN certificate and www.cnki.net redirects to the overseas portal,
        # through which overseas library subscriptions are reached: log in there unless a library link is given.
        self.login_home = "https://oversea.cnki.net/" if self.base == BASE else self.home
        self.template = search_url_template

    def search_url(self, text: str) -> str:
        if self.template:
            return self.template.replace("{kw}", quote(text))
        cid = OVERSEA_THESIS_CLASSID if "oversea.cnki" in self.base else THESIS_CLASSID
        return f"{self.base}/kns8s/defaultresult/index?classid={cid}&korder=SU&kw={quote(text)}"

    # ---- results
    def parse_results(self, html: str, page_url: str, text: str = "") -> ResultsPage:
        soup = BeautifulSoup(clean_html(html), "lxml")
        vis = clean_text(text) or _txt(soup.body or soup)
        total = None
        for rx in TOTAL_RX:
            m = rx.search(vis) or rx.search(_txt(soup))
            if m:
                total = int(re.sub(r"[,，]", "", m.group(1)))
                break
        cm = soup.select_one("#countPageMark")
        if total is None and _attr(cm, "data-count").isdigit():
            total = int(_attr(cm, "data-count"))
        tc = soup.select_one("input#totalCnt")  # the overseas portal's hidden total
        if total is None and _attr(tc, "value").isdigit():
            total = int(_attr(tc, "value"))
        zero = bool(ZERO_RX.search(vis)) or total == 0
        table = soup.select_one("table.result-table-list")
        if table is None:
            table = next((t for t in soup.find_all("table") if re.search(r"题名|篇名|\bTitle\b", _txt(t.find("tr")))), None)
        if table is None:
            return ResultsPage(total, zero, [], recognised=zero)
        first = table.find("tr")
        htr = table.select_one("thead tr") or first  # every header cell counts (the overseas table opens with an empty td)
        heads = [_txt(c) for c in htr.find_all(["th", "td"])] if htr is not None else []
        col: dict[str, int] = {}
        for i, h in enumerate(heads):
            for rx, key in HEADER_MAP:
                if key not in col and rx.search(h):
                    col[key] = i
                    break
        body_rows = table.select("tbody tr") or table.find_all("tr")[1:]
        rows: list[ThesisHit] = []
        for tr in body_rows:
            cells = tr.find_all("td")
            if not cells:
                continue

            def cell(key: str, *classes: str, tr=tr, cells=cells):
                for cls in classes:
                    c = tr.select_one(f"td.{cls}")
                    if c is not None:
                        return c
                i = col.get(key)
                return cells[i] if i is not None and i < len(cells) else None

            tcell = cell("title", "name")
            a = (tcell.select_one("a.fz14") or tcell.find("a")) if tcell is not None else None
            if a is None:
                continue
            title = re.sub(r"\s+", " ", a.get_text("")).strip()  # no separator: highlight tags split words
            href = _attr(a, "href")
            url = urljoin(page_url, href)
            db = _txt(cell("db", "data"))
            year_txt = _txt(cell("year", "date"))
            ym = re.search(r"(?:19|20)\d{2}", year_txt)
            rows.append(
                ThesisHit(
                    site=self.name,
                    title=title,
                    url=url,
                    author=_txt(cell("author", "author")),
                    institution=_txt(cell("institution", "source", "unit")),
                    degree=degree_of(db),
                    year=ym.group(0) if ym else "",
                    db=db,
                )
            )
        nxt = soup.select_one("#PageNext") or next((x for x in soup.find_all("a") if _txt(x) in ("下一页", "Next", "Next Page")), None)
        has_next = nxt is not None and "disabled" not in _attr(nxt, "class")
        return ResultsPage(total, zero and not rows, rows, has_next=has_next, recognised=True)

    # ---- abstract page
    def parse_detail(self, html: str, url: str, text: str = "") -> dict:
        soup = BeautifulSoup(clean_html(html), "lxml")
        vis = clean_text(text) or soup.get_text("\n", strip=True)
        h1 = soup.select_one(".wx-tit h1") or soup.select_one("h1")
        title = _txt(h1)
        title = re.sub(r"\s*(附视频|网络首发|附件)$", "", title)
        h3s = soup.select(".wx-tit h3")
        author = _txt(soup.select_one("#authorpart")) or (_txt(h3s[0]) if h3s else "")
        institution = _txt(h3s[1]) if len(h3s) > 1 else ""
        abstract = _txt(soup.select_one("#ChDivSummary")) or _txt(soup.select_one(".abstract-text"))
        labels: dict[str, str] = {}
        for row in soup.select(".row, .rowtit, li, p"):
            t = row.select_one(".rowtit") if row.name != "span" else row
            if t is None:
                continue
            label = _txt(t).rstrip("：:").strip()
            val = _txt(row).replace(_txt(t), "", 1).strip(" ：:;；")
            if label and label not in labels and val:
                labels[label] = val

        def lab(*names: str) -> str:
            for n in names:
                if labels.get(n):
                    return labels[n]
                m = re.search(rf"{n}[：:]\s*([^\n]+)", vis)
                if m:
                    return m.group(1).strip()
            return ""

        if not abstract:
            abstract = lab("摘要")
        kw = [_txt(a).strip("；;，, ") for a in soup.select("p.keywords a, .keywords a")]
        if not kw and lab("关键词"):
            kw = [x for x in re.split(r"[；;，,]\s*", lab("关键词")) if x]
        top = _txt(soup.select_one(".top-tip")) or vis[:400]
        degree = degree_of(top) or degree_of(lab("学位", "学位类型"))
        ym = re.search(r"(?:19|20)\d{2}", lab("学位年度", "年度", "学位授予年度") or top)
        anchors = soup.find_all("a")
        pdf = soup.select_one("#pdfDown") is not None or any("PDF下载" in _txt(a) for a in anchors)
        caj = soup.select_one("#cajDown") is not None or any(re.search(r"CAJ下载|整本下载", _txt(a)) for a in anchors)
        return {
            "title": title,
            "author": author,
            "institution": institution,
            "abstract": abstract,
            "keywords": kw,
            "supervisor": lab("导师", "指导教师"),
            "major": lab("学科专业", "专业"),
            "classification": lab("分类号"),
            "degree": degree,
            "year": ym.group(0) if ym else "",
            "pdf": pdf,
            "caj": caj,
        }
