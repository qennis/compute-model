"""Extract: payload -> Document, a list of text segments that each carry a locator.

A locator is what a reader needs to find the words again in the archived copy:
  PDF   page number (1-based, as the PDF numbers it) + character offsets within that page's text
  HTML  "main" (the article text trafilatura isolates) or "full" (all visible text) + character offsets
  JSON/XML/CSV  the JSON path or row number where the text sits (flattened "path: value" lines)
  XLS   the sheet ("xls:<sheet>"), one "<sheet>!<cell>: value" line per non-empty cell (D-RS-XLS-01)
Two HTML views are kept because main-text extraction sometimes drops tables and captions where numbers live.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field


@dataclass
class Segment:
    """A piece of extracted text and where it came from (page, HTML part, ...)."""

    text: str
    locator: str  # "p.12", "html:main", "html:full", "json", "csv"
    page: int | None = None


@dataclass
class Document:
    """A document's extracted text segments, its kind and any extraction warnings."""

    segments: list[Segment]
    kind: str
    warnings: list[str] = field(default_factory=list)

    def full_text(self) -> str:
        return "\n\n".join(s.text for s in self.segments)


GUTTER_NUMBER = re.compile(r"\d{1,2}")
GUTTER_MIN = 8  # a gutter is a column of at least this many consecutive line numbers on one page
GUTTER_PAGES = 0.8  # ... on at least this share of a document's pages with text (or a GPO print, marked "VerDate")


def gutter_rects(page) -> list:
    """The bounding boxes of a legislative line-number gutter on a PDF page, or [] if it has none.

    Bills and committee prints (congress.gov, docs.house.gov, GPO) number each line 1-25 in the left margin. Text extraction
    puts those numbers inside the text ("the covered agen- 3 cy heads ... 9 equipment"), where the locator reads them as
    numbers the quote does not contain (the main cause of bill quotes the project's check accepts as fuzzy and evkit
    refuses). A gutter is a column of whole numbers (1-2 digits), each the leftmost word of its line
    with body text to its right, whose values read top to bottom are consecutive (n, n+1, n+2, ...) and start at 1-3; at
    least GUTTER_MIN of them. Numbered lists and tables fail one of these (not consecutive, not leftmost, or too short).
    The column is found by a shared right edge (numbers set flush right, as GPO sets them) or a shared left edge.

    A page test alone also takes the row-number column (序号) of a table in a Chinese filing for a gutter: of the project's
    223 archived PDFs, 61 have such a page, and one is a bill. So _pdf strips gutters only in a document that has them on
    at least GUTTER_PAGES of its pages with text (two pages or more), or that is a GPO print (its "VerDate" footer)."""
    words = page.get_text("words")
    nums = [w for w in words if GUTTER_NUMBER.fullmatch(w[4])]
    cols: dict[tuple[str, int], list] = {}
    for w in nums:  # right-aligned (the usual typesetting) or left-aligned numbers
        cols.setdefault(("right", round(w[2] / 3)), []).append(w)
        cols.setdefault(("left", round(w[0] / 3)), []).append(w)
    best: list = []
    for col in cols.values():
        col.sort(key=lambda w: w[1])
        if len(col) < GUTTER_MIN:
            continue
        vals = [int(w[4]) for w in col]
        if vals[0] > 3 or any(b != a + 1 for a, b in zip(vals, vals[1:])):
            continue
        ok = True
        for g in col:
            line = [w for w in words if w is not g and min(w[3], g[3]) - max(w[1], g[1]) > 0.5 * (g[3] - g[1])]
            if any(w[0] < g[0] for w in line) or not any(w[0] > g[2] for w in line):
                ok = False
                break
        if ok and len(col) > len(best):
            best = col
    import pymupdf

    return [pymupdf.Rect(w[:4]) for w in best]


def _pdf(data: bytes) -> Document:
    import pymupdf

    segs, warn, stripped = [], [], 0
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        gutters = [gutter_rects(page) for page in doc]
        texty = sum(1 for page in doc if page.get_text("text").strip())
        gpo = any("VerDate" in page.get_text("text") for page in doc)
        if not (gpo or (len(doc) >= 2 and sum(1 for g in gutters if g) >= GUTTER_PAGES * max(texty, 1))):
            gutters = [[] for _ in gutters]
        for i, page in enumerate(doc):
            rects = gutters[i]
            if rects:  # the document is an in-memory copy: redaction changes nothing on disk
                for r in rects:
                    page.add_redact_annot(r)
                page.apply_redactions(images=0, graphics=0)  # PDF_REDACT_IMAGE_NONE, PDF_REDACT_LINE_ART_NONE: text only
                stripped += 1
            t = page.get_text("text", sort=True)
            label = page.get_label() or str(i + 1)
            segs.append(Segment(t, f"p.{label}", i + 1))
        if sum(len(s.text.strip()) for s in segs) < 50 * max(1, len(segs)) * 0.2:
            warn.append("little or no text layer: likely a scanned PDF; OCR needed (quotes cannot be located mechanically)")
    if stripped:
        warn.append(f"line-number gutter removed on {stripped} page(s) (a bill or committee print)")
    return Document(segs, "pdf", warn)


# GPO's statute and public-law text (govinfo PLAW/STATUTE .htm) prints its marginal notes inline as "<<NOTE: Courts.>>" and
# its Statutes at Large page breaks as "[[Page 137 STAT. 1234]]": editorial apparatus, not the law's words, cut into the
# middle of sentences a quote copies.
STATUTE_NOTE = re.compile(r"[ \t]*(?:<<NOTE:[^>]{0,400}>>|\[\[Page \d+ STAT\. \d+\]\])")


# CNKI's pages (the overseas portal) splice a watermark token into titles and abstracts as <span class="hrc">知网</span>
# (the token varies: 知网, 版权) between the letters of a word (and insert invisible format characters, which locate.pre strips).
# The span is markup, not the author's words: it is removed before the text is read, as a contiguous edit, so the halves of the
# word join again. Only a short, tag-free span of that class is removed.
WATERMARK_SPAN = re.compile(r"<span\b[^>]*\bclass=[\"'][^\"']*\bhrc\b[^\"']*[\"'][^>]*>[^<]{0,8}</span>", re.I)


def strip_watermarks(html: str) -> str:
    """The HTML without watermark spans."""
    return WATERMARK_SPAN.sub("", html)


def decode_html(data: bytes, content_type: str = "") -> str:
    """An HTML payload's text: decoded by the HTTP header's charset, else the page's own (meta) charset, else UTF-8 (gb2312 and gbk
    read as gb18030), errors replaced; CNKI's watermark spans removed. quote_check decodes with this too (D-RS-QC-01): lxml given the
    bytes of a page in a charset it cannot decode (MOPS's Big5) returns an empty document."""
    html = data.decode("utf-8", errors="replace")
    hm = re.search(r'charset=["\']?([\w-]+)', content_type or "", re.I)
    m = re.search(rb'charset=["\']?([\w-]+)', data[:4000])
    if hm:
        enc = {"gb2312": "gb18030", "gbk": "gb18030"}.get(hm.group(1).lower(), hm.group(1))
        try:
            html = data.decode(enc, errors="replace")
            m = None
        except LookupError:
            pass
    if m:
        try:
            enc = m.group(1).decode()
            html = data.decode({"gb2312": "gb18030", "gbk": "gb18030"}.get(enc.lower(), enc), errors="replace")
        except LookupError:
            pass
    return strip_watermarks(html)


def _html(data: bytes, content_type: str = "") -> Document:
    import trafilatura
    from bs4 import BeautifulSoup

    html = decode_html(data, content_type)
    main = trafilatura.extract(html, include_tables=True, include_comments=False, favor_recall=True) or ""
    soup = BeautifulSoup(html, "lxml")
    for t in soup(["script", "style", "noscript", "template"]):
        t.decompose()
    full = re.sub(r"[ \t\r\f\v]+", " ", soup.get_text("\n"))
    main, full = STATUTE_NOTE.sub("", main), STATUTE_NOTE.sub("", full)
    full = re.sub(r"\n\s*\n+", "\n", full)
    segs = [Segment(main, "html:main"), Segment(full, "html:full")]
    warn = [] if len(full) > 200 else ["very little visible text: may be a JS shell (try the browser tier) or a block page"]
    low = full.lower()
    if (
        any(
            k in low
            for k in ("verify you are human", "access denied", "captcha", "enable javascript and cookies", "request unsuccessful", "attention required")
        )
        and len(full) < 5000
    ):
        warn.append("looks like a bot-challenge or block page")
    return Document(segs, "html", warn)


def flatten_json(data: bytes) -> str:
    """A JSON payload as evkit's locator reads it: one "$.path: value" line per leaf, in document order. Raises ValueError if the
    payload is not JSON. quote_check reads JSON captures through this too (D-RS-QC-01)."""
    obj = json.loads(data.decode("utf-8", errors="replace"))
    lines = []

    def walk(o, path):
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, f"{path}.{k}")
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f"{path}[{i}]")
        else:
            lines.append(f"{path}: {o}")

    walk(obj, "$")
    return "\n".join(lines)


def _json(data: bytes) -> Document:
    return Document([Segment(flatten_json(data), "json")], "json")


OLE2 = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"  # the compound-file signature: legacy Excel (.xls), Word (.doc), ...


def _xls_value(book, cell) -> str:
    import xlrd

    t, v = cell.ctype, cell.value
    if t == xlrd.XL_CELL_NUMBER:
        return str(int(v)) if float(v).is_integer() and abs(v) < 1e15 else repr(v)
    if t == xlrd.XL_CELL_DATE:
        try:
            return xlrd.xldate_as_datetime(v, book.datemode).isoformat()
        except (ValueError, OverflowError, xlrd.xldate.XLDateError):
            return repr(v)
    if t == xlrd.XL_CELL_BOOLEAN:
        return "TRUE" if v else "FALSE"
    if t == xlrd.XL_CELL_ERROR:
        return xlrd.error_text_from_code.get(v, f"#ERR{v}")
    return str(v)


SHEET_QUOTE = re.compile(r"[!:'\\\n\r\t]|^\s|\s$")


def xls_sheet(name: str) -> str:
    """A sheet name as the flattened form writes it before "!" (D-RS-XLS-01b, 01d): as is, unless it is empty, contains ! : ' a
    backslash, a line break or a tab, or starts or ends with whitespace; then in single quotes, as Excel writes 'S!x'!A1, with '
    doubled and backslash, line feed, carriage return and tab written \\\\ \\n \\r \\t, so the name stays on its line."""
    if name and not SHEET_QUOTE.search(name):
        return name
    return "'" + xls_escape(name).replace("\t", "\\t").replace("'", "''") + "'"


def xls_escape(value: str) -> str:
    """A cell value as the flattened form writes it (D-RS-XLS-01b): backslash, line feed and carriage return as \\\\, \\n, \\r, so
    one line is always one cell."""
    return value.replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r")


def flatten_xls(data: bytes) -> list[tuple[str, str]]:
    """A legacy Excel (.xls) payload as evkit's locator reads it (D-RS-XLS-01): (sheet name, text) per sheet, the text one
    "<sheet>!<cell>: value" line per non-empty cell in row-major order (as flatten_json writes "$.path: value"; the sheet name as
    xls_sheet writes it, the value escaped by xls_escape, so a line is always one cell). Numbers print as
    integers when whole, else repr; dates ISO; booleans TRUE/FALSE; errors as Excel shows them. Raises ValueError if xlrd cannot
    open the payload as a workbook (an OLE2 file that is not one, e.g. a .doc), or if xlrd is not installed."""
    try:
        import xlrd
    except ImportError as e:
        raise ValueError("xlrd is not installed") from e
    try:
        import io

        book = xlrd.open_workbook(file_contents=data, logfile=io.StringIO())  # xlrd's warnings go nowhere, not to stdout
    except Exception as e:  # xlrd raises XLRDError, CompDocError, struct errors... for what is not a workbook
        raise ValueError(f"not an .xls workbook: {e}") from e
    out = []
    for sh in book.sheets():
        lines = []
        for r in range(sh.nrows):
            for c in range(sh.ncols):
                cell = sh.cell(r, c)
                if cell.ctype in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK):
                    continue
                v = _xls_value(book, cell)
                if v == "":
                    continue
                lines.append(f"{xls_sheet(sh.name)}!{xlrd.cellname(r, c)}: {xls_escape(v)}")
        out.append((sh.name, "\n".join(lines)))
    return out


def _xls(data: bytes) -> Document:
    return Document([Segment(text, f"xls:{name}") for name, text in flatten_xls(data)], "xls")


def completeness(data: bytes, content_type: str = "") -> list[str]:
    """Signs that a payload is not the whole document: a PDF with no %%EOF, HTML that ends without </body> or </html>, a
    payload of exactly a common capture-cap size (e.g. the Wayback Machine's 5 MiB), and a non-data payload under 1 KB.
    All occur in the raw layer (truncated Wayback copies of SEC filings, pages cut mid-transfer, stubs filed 'ok')."""
    warn = []
    tail = data[-4096:].lower()
    ct = (content_type or "").lower()
    if data[:5] == b"%PDF-":
        if b"%%eof" not in tail:
            warn.append("incomplete: PDF has no %%EOF marker (truncated download)")
    elif "html" in ct or data[:200].lstrip().lower().startswith((b"<!doctype html", b"<html")):
        if b"</html" not in tail and b"</body" not in tail:
            warn.append("incomplete: HTML ends without </body> or </html> (truncated download or capture cap)")
    if len(data) in (2**20, 5 * 2**20, 10 * 2**20, 2**21, 2**22, 2**23, 2**24):
        warn.append(f"incomplete: payload is exactly {len(data)} bytes, a common capture cap")
    if len(data) < 1024 and "json" not in ct and "csv" not in ct:
        warn.append("tiny payload (<1 KB): likely a redirect stub, block page or empty response")
    return warn


def extract(data: bytes, content_type: str = "", url: str = "") -> Document:
    """Extract a payload's text, with completeness warnings first."""
    d = _extract(data, content_type, url)
    d.warnings = completeness(data, content_type) + d.warnings
    return d


def _extract(data: bytes, content_type: str = "", url: str = "") -> Document:
    ct = (content_type or "").lower()
    if data[:5] == b"%PDF-" or "pdf" in ct:
        return _pdf(data)
    if data[:8] == OLE2:  # legacy Excel; an OLE2 file that is not a workbook takes the path it always took
        try:
            return _xls(data)
        except ValueError:
            pass
    if "json" in ct:
        try:
            return _json(data)
        except ValueError:
            pass
    if "csv" in ct or url.lower().endswith(".csv"):
        return Document([Segment(data.decode("utf-8", errors="replace"), "csv")], "csv")
    if "xml" in ct and "html" not in ct:
        from bs4 import BeautifulSoup

        return Document([Segment(BeautifulSoup(data, "lxml-xml").get_text("\n"), "xml")], "xml")
    return _html(data, content_type)
