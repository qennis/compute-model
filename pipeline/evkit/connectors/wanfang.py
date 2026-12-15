"""Wanfang (万方数据) thesis search: 学位论文 only, through the owner's logged-in profile.

Written from the s.wanfangdata.com.cn / d.wanfangdata.com.cn layout, NOT checked against live pages (run
`evkit theses run --probe` first). The search page is a JavaScript application, so the parser does not depend on class names: a hit is
a link to a thesis detail page (/thesis/<id>), and its fields are read from the text of the list item around it; the
detail page is read by its field labels (作者, 学位授予单位, 授予学位, 学科专业, 导师姓名, 学位年度, 摘要, 关键词), which
have been stable on Wanfang for years. Anything not recognised halts the run with the page saved.

  search   https://s.wanfangdata.com.cn/thesis?q=<terms>
  full text the detail page's '下载' control (Wanfang serves theses as PDF)
"""

from __future__ import annotations

import re
from urllib.parse import quote, urljoin

from bs4 import BeautifulSoup

from .theses import ResultsPage, ThesisHit

SEARCH = "https://s.wanfangdata.com.cn"
DETAIL_RX = re.compile(r"(?:d\.wanfangdata\.com\.cn)?/thesis/[A-Za-z0-9_%\-]+|/details/detail\.do\?_type=degree", re.I)
TOTAL_RX = [re.compile(r"找到\s*([\d,，]+)\s*条"), re.compile(r"共\s*([\d,，]+)\s*条"), re.compile(r"([\d,，]+)\s*条结果")]
ZERO_RX = re.compile(r"未找到|没有找到|暂无(?:数据|结果)|找到\s*0\s*条|共\s*0\s*条")
INSTITUTION_RX = re.compile(r"[一-鿿]{2,20}(?:大学|学院|研究院|研究所|科学院|研究生院)")
LABELS = ["作者", "学位授予单位", "授予学位", "学科专业", "导师姓名", "学位年度", "语种", "分类号", "关键词", "摘要", "在线出版日期"]


def _txt(el) -> str:
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip() if el is not None else ""


def _attr(el, name: str) -> str:
    v = el.get(name) if el is not None else None
    return " ".join(v) if isinstance(v, list) else (v or "")


def degree_of(s: str) -> str:
    """博士 or 硕士 from a degree label, else ""."""
    return "博士" if "博士" in s else "硕士" if "硕士" in s else ""


class WanfangSite:
    """Wanfang's page selectors and parsers for the thesis connector."""

    name = "wanfang"
    results_ready = ".normal-list, .result-list, .search-result, .no-data, .empty, .noData"
    detail_ready = ".detailTitle, .detail-title, .summary, .abstract"
    thesis_tab_selectors: list[str] = []  # the /thesis search is the 学位 database already
    next_selectors = ["span.next", "a.next", ".pager-next", "a:has-text('下一页')", "span:has-text('下一页')"]
    pdf_selectors = ["a.download", ".download a", "a:has-text('下载')", "span:has-text('下载')"]
    caj_selectors: list[str] = []

    def __init__(self, base: str = SEARCH, search_url_template: str = ""):
        self.base = base.rstrip("/")
        self.home = "https://www.wanfangdata.com.cn/"
        self.template = search_url_template

    def search_url(self, text: str) -> str:
        if self.template:
            return self.template.replace("{kw}", quote(text))
        return f"{self.base}/thesis?q={quote(text)}"

    def parse_results(self, html: str, page_url: str, text: str = "") -> ResultsPage:
        soup = BeautifulSoup(html, "lxml")
        vis = text or _txt(soup.body or soup)
        total = None
        for rx in TOTAL_RX:
            m = rx.search(vis)
            if m:
                total = int(re.sub(r"[,，]", "", m.group(1)))
                break
        zero = bool(ZERO_RX.search(vis)) or total == 0
        rows: list[ThesisHit] = []
        seen: set[str] = set()
        for a in soup.find_all("a", href=True):
            href = _attr(a, "href")
            if not DETAIL_RX.search(href):
                continue
            url = urljoin(page_url, href)
            title = _txt(a)
            if not title or url in seen or len(title) < 4:
                continue
            seen.add(url)
            item = a
            for _ in range(6):  # climb to the list item: the first ancestor that also names the degree
                if item.parent is None:
                    break
                item = item.parent
                if re.search(r"硕士|博士|学位论文", _txt(item)):
                    break
            itxt = _txt(item)
            auth = item.select_one(".authors a, .author a, .authors, .author")
            author = _txt(auth).split(" ")[0] if auth is not None else ""
            inst_el = item.select_one(".organization, .unit, .school, .degree-unit")
            inst = _txt(inst_el) if inst_el is not None else ""
            if not inst:
                m = INSTITUTION_RX.search(itxt.replace(title, ""))
                inst = m.group(0) if m else ""
            ym = re.findall(r"(?<!\d)((?:19|20)\d{2})(?!\d)", itxt.replace(title, ""))
            rows.append(
                ThesisHit(
                    site=self.name, title=title, url=url, author=author, institution=inst, degree=degree_of(itxt), year=ym[0] if ym else "", db="学位论文"
                )
            )
        recognised = bool(rows) or zero
        nxt = soup.select_one("span.next, a.next, .pager-next") or next((x for x in soup.find_all(["a", "span"]) if _txt(x) == "下一页"), None)
        has_next = nxt is not None and not re.search(r"disabled|forbid", _attr(nxt, "class"))
        return ResultsPage(total, zero and not rows, rows, has_next=has_next, recognised=recognised)

    def parse_detail(self, html: str, url: str, text: str = "") -> dict:
        soup = BeautifulSoup(html, "lxml")
        vis = text or soup.get_text("\n", strip=True)
        tel = soup.select_one(".detailTitleCN, .detail-title, .title-zh, h1")
        title = _txt(tel)
        found: dict[str, str] = {}
        lines = [x.strip() for x in vis.splitlines() if x.strip()]
        for i, line in enumerate(lines):
            for lab in LABELS:
                m = re.match(rf"^{lab}\s*[：:]\s*(.*)$", line)
                if m and lab not in found:
                    val = m.group(1).strip() or (lines[i + 1] if i + 1 < len(lines) else "")
                    found[lab] = val
        abstract = _txt(soup.select_one(".summary .text-overflow, .summary, .abstract")) or found.get("摘要", "")
        abstract = re.sub(r"^摘要\s*[：:]\s*", "", abstract)
        kw = [_txt(a) for a in soup.select(".keyword a, .keywords a")] or [x for x in re.split(r"[；;，,\s]+", found.get("关键词", "")) if x]
        ym = re.search(r"(?:19|20)\d{2}", found.get("学位年度", ""))
        pdf = any("下载" in _txt(a) for a in soup.find_all(["a", "span"])) or soup.select_one("a.download") is not None
        return {
            "title": title,
            "author": found.get("作者", "").split(" ")[0],
            "institution": found.get("学位授予单位", ""),
            "abstract": abstract,
            "keywords": kw,
            "supervisor": found.get("导师姓名", ""),
            "major": found.get("学科专业", ""),
            "classification": found.get("分类号", ""),
            "degree": degree_of(found.get("授予学位", "")),
            "year": ym.group(0) if ym else "",
            "pdf": pdf,
            "caj": False,
        }
