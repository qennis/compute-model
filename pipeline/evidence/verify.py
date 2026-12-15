"""D-RS-VER-01: the mechanical verifier pass over evidence rows, and its results table.

For one evidence row (D-RS-VER-01 1):
  (a) its copy (the evkit capture it names, else its corpus payload, else its source's archived copy in raw/manifests/sources.csv;
      never a research excerpt) is intact: hashes match the store's index / the manifest, and every sha256 the row itself states;
  (b) its quote is found by evkit's locator in that copy, exact or after normalising (fuzzy fails), on the page / sheet its
      locator states where that is mechanically comparable;
  (c) its value / low / high are numbers written in the quote under one declared scale (value_check's number-exact rule), unless
      the row says its number is derived.
PASS -> 'verified', FAIL / NOT CHECKABLE -> 'unverified', with the reason. Results are appended to
evidence/tables/verification_results.csv (append-only), which pipeline.evidence.inforce.status_in_force reads.

Usage: python -m pipeline.evidence.verify --set fade|cited|ids [--ids A;B] [--store DIR] [--raw-root DIR ...] [--append]
                                          [--out validation/restructure/verifypass/VER_ROWS.csv]
       python -m pipeline.evidence.verify --census [--out ...VER_CENSUS.csv]
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import math
import re
from collections import OrderedDict
from datetime import datetime, UTC
from pathlib import Path

import pandas as pd
from pipeline.paths import main_repo, worktrees_dir

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "evidence" / "tables"
RESULTS = TABLES / "verification_results.csv"
VERIFIER = "pipeline mechanical verifier (D-RS-VER-01, 6 Dec)"
DECISION = "D-RS-VER-01"
DEFAULT_STORE = ROOT / "evidence" / "evkit" / "store"  # D-RS-INT-39: the checkout's own store (payloads hardlinked from ~/MATCH)
DEFAULT_RAW_ROOTS = [ROOT, worktrees_dir() / "integration", main_repo()]  # D-RS-INT-39: ROOT first; D-RS-RELCLEAN-02: pipeline.paths
DIGEST_FIELDS = ("evidence_id", "source_id", "url", "locator", "quote", "value", "low", "high", "unit_text", "legacy_fields")
RESULT_COLUMNS = [
    "evidence_id",
    "row_sha256",
    "result",
    "status",
    "reason",
    "basis",
    "copy_path",
    "copy_sha256",
    "check_a",
    "check_b",
    "quote_status",
    "quote_locator",
    "locator_check",
    "check_c",
    "scale",
    "verifier",
    "decision",
    "checked_at",
]
SHA64 = re.compile(r"\b[0-9a-f]{64}\b")
PAGES = re.compile(r"\b(?:pp?\.|pages?)\s*(\d+[A-Za-z]*(?:\s*[-\u2013]\s*\d+)*)(?![\w])((?:\s*(?:,|and|&)\s*\d{1,4}(?![\w-]))*)", re.I)
MARKED = re.compile(r"^\s*\[[^\]]{1,40}\]")
PASS, FAIL, NOT_CHECKABLE = "PASS", "FAIL", "NOT CHECKABLE"


def row_digest(r) -> str:
    """sha256 of the fields a verification is about (D-RS-VER-01 2); a results line applies only to a row with this digest."""
    get = r.get if hasattr(r, "get") else (lambda k, d="": getattr(r, k, d))
    return hashlib.sha256(json.dumps([str(get(k, "") or "") for k in DIGEST_FIELDS], ensure_ascii=False).encode()).hexdigest()


def stated_pages(locator: str) -> set[str]:
    """The pages a locator states (D-RS-VER-02a 4): a page token ends at a non-word boundary; 'p. 76401Q-5' (article number and
    page) is page 5; 'p.6-1-38' (a section-page number) is the token '6-1-38'; N-M is a range; ', N' adds a page."""
    out: set[str] = set()
    for m in PAGES.finditer(locator or ""):
        tok = re.sub(r"\s+", "", m.group(1)).replace("\u2013", "-")
        if re.fullmatch(r"\d{1,4}", tok):
            out.add(str(int(tok)))
        elif re.fullmatch(r"(\d{1,4})-(\d{1,4})", tok):
            a, b = (int(x) for x in tok.split("-"))
            out.update(str(x) for x in (range(a, b + 1) if a <= b <= a + 200 else (a,)))
        elif re.fullmatch(r"\d+[A-Za-z]+-(\d{1,4})", tok):
            out.add(str(int(tok.rsplit("-", 1)[1])))
        elif re.fullmatch(r"\d+(?:-\d+){2,}", tok):
            out.add(tok)
        out.update(str(int(x)) for x in re.findall(r"\d{1,4}", m.group(2) or ""))
    return out


YEARLIKE = re.compile(r"(?:19|20)\d{2}")


def printed_numbers(text: str) -> set[str]:
    """The page numbers a page prints in its running head or foot (its first or last non-empty line; D-RS-VER-01a 1, -02a 4):
    '- N -', 'Page N', 'N of M' / 'N / M' (N only), a section-page token ('6-1-38'), else a first / last token of 1-4 digits that
    is not year-like."""
    out: set[str] = set()
    lines = [x.strip() for x in text.splitlines() if x.strip()]
    for line in dict.fromkeys(lines[:1] + lines[-1:]):
        m = re.fullmatch(r"[-\u2013]\s*(\d{1,4})\s*[-\u2013]", line)
        if m:
            out.add(str(int(m.group(1))))
            continue
        hit = False
        for rx in (r"\bpage\s+(\d{1,4})\b", r"(?<![\d/])(\d{1,4})\s*(?:of|/)\s*\d{1,4}\b"):
            m = re.search(rx, line, re.I)
            if m:
                out.add(str(int(m.group(1))))
                hit = True
        if hit:
            continue
        toks = line.split()
        for t in (toks[0], toks[-1]):
            if re.fullmatch(r"\d+(?:-\d+){2,}", t):
                out.add(t)
            elif re.fullmatch(r"\d{1,4}", t) and not YEARLIKE.fullmatch(t):
                out.add(str(int(t)))
    return out


def rounded_in_quote(quote: str, vs: list[float], divide: bool = False) -> bool:
    """D-RS-VER-01a 2: every reported number is a quote number under one declared scale, rounded to the reported number's own
    decimals (informational: the row still fails (c))."""
    from pipeline.evkit.locate import DECLARED_SCALES, written_values

    def dec(v: float) -> int:
        t = repr(float(v)).split(".")
        return 0 if len(t) < 2 or t[1] == "0" else len(t[1])

    for s, k in [("none", 1e3), ("none", 1e6), ("none", 1e9)] if divide else [(s, 1.0) for s in DECLARED_SCALES]:
        cand = [x / k for x, _ in written_values(quote, s)]
        if cand and all(any(round(x, dec(v)) == v for x in cand) for v in vs):
            return True
    return False


CJK = re.compile("[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff\uac00-\ud7af]")
SOFT = re.compile("[\u00ad\u200b\u200c\u200d\ufeff]")


def ws_free(s: str) -> str:
    """NFKC, case and quote marks folded, every whitespace and soft hyphen removed (D-RS-VER-02a 3)."""
    import unicodedata
    from pipeline.evidence.quote_check import QUOTES

    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", SOFT.sub("", s)).translate(QUOTES).casefold())


CURRENCY = re.compile(r"\b(?:usd|eur|jpy|rmb|cny|krw|twd|gbp|chf|hkd|dollars?|yen|yuan|won|euros?)\b|[$€¥£]", re.I)


SI = {"k": 1e3, "M": 1e6, "G": 1e9, "T": 1e12}


_CUR_CODE = r"(?:usd|eur|jpy|rmb|cny|krw|twd|gbp|chf|hkd|us\$|nt\$|[$€¥£])"


def _yi_wan(u: str, form: str, chars: str) -> bool:
    lo = u.lower()
    f = r"(?<![\d.,])" + form + r"(?![A-Za-z\d])"
    if not re.search(f, lo):
        return False
    if re.search("[" + chars + "]", u):
        return True
    return bool(re.search(r"(?<![a-z])" + _CUR_CODE + r"\s*" + f, lo) or re.search(f + r"\s*" + _CUR_CODE + r"(?![a-z])", lo))


def unit_scale(unit: str) -> float:
    """The scale the row's unit names (D-RS-VER-02a 6): thousand / k / '000 1e3, million / mn / mln (m beside a currency) 1e6,
    billion / bn 1e9, trillion / tn 1e12, 万 1e4, 亿 1e8, 百万 1e6, 千 1e3; else 1."""
    u = str(unit or "")
    lo = u.lower()
    # D-RS-VR-01a / -01b 1: a currency unit written '100 million' / '100m' is 亿 (1e8), '10k' / '10 thousand' is 万 (1e4), only
    # with a currency code / sign directly beside it ('CNY 100 million', '100m USD') or 亿 (万) written in the unit; the 100 / 10
    # follows no digit, comma or period ('USD 1,100 million', 'USD per 100m tokens', 'USD million; 100 mn cap' are not)
    if _yi_wan(u, r"100\s?(?:millions?|mn|mln|m)", "亿億억"):
        return 1e8
    if _yi_wan(u, r"10\s?(?:thousands?|k)", "万萬만"):
        return 1e4
    if re.search(r"\b(?:trillions?|tn)\b", lo):
        return 1e12
    if re.search(r"\b(?:billions?|bn|bln)\b", lo):
        return 1e9
    if re.search(r"\b(?:millions?|mn|mln|mio)\b", lo) or (re.search(r"\bm\b", lo) and CURRENCY.search(u)) or "百万" in u:
        return 1e6
    if "亿" in u or "億" in u:
        return 1e8
    if "万" in u or "萬" in u:
        return 1e4
    if re.search(r"\b(?:thousands?|k)\b|'000|\b000s\b", lo) or "千" in u:
        return 1e3
    return 1.0


SUFFIX = {"k": 1e3, "K": 1e3, "M": 1e6, "bn": 1e9, "B": 1e9}
_SUF = r"(k|K|M|bn|B)(?![A-Za-z])"  # written on the token, no space ('300 K' is a temperature, not 300k)
_DASH = "-‐‑‒–—−"
_HYPHEN = "-‐‑‒−"  # a hyphen / minus: a range only unspaced or spaced on both sides (D-RS-VER-05 1b)
_ENDASH = "–—"  # an en / em dash: the hyphen's rule too (D-RS-VR-01 1)
SI["P"] = 1e15
# an SI prefix on a unit the row's unit also has (D-RS-VER-05 1d): '2.3 GW' / '2.3GW' read in MW
SI_UNIT = re.compile(r"\s?([kMGTP])(Wh|W|Hz|J|t|g)(?![A-Za-z])")
UNIT_BASE = re.compile(r"(?<![A-Za-z])([kMGTP]?)(Wh|W|Hz|J|t|g)(?![A-Za-z])")
# scale words evkit's SCALE_EN does not know (D-RS-VER-05 1d); 'MM' only in upper case ('mm' is millimetres)
MORE_SCALES = {
    "mio": 1e6,
    "miljoen": 1e6,
    "miljoenen": 1e6,
    "millionen": 1e6,
    "millions": 1e6,
    "miljard": 1e9,
    "miljarden": 1e9,
    "mrd": 1e9,
    "milliarde": 1e9,
    "milliarden": 1e9,
    "milliard": 1e9,
    "milliards": 1e9,
    "billions": 1e9,
    "thousands": 1e3,
    "lakh": 1e5,
    "lakhs": 1e5,
    "crore": 1e7,
    "crores": 1e7,
    "bln": 1e9,
    "trillions": 1e12,
}
MORE_SCALE = re.compile(r"\s?(" + "|".join(sorted(MORE_SCALES, key=len, reverse=True)) + r")\.?(?![A-Za-z])", re.I)
SCALE_WORDS = {"thousand": 1e3, "million": 1e6, "mln": 1e6, "mn": 1e6, "billion": 1e9, "bn": 1e9, "trillion": 1e12, "tn": 1e12, **MORE_SCALES}
_SCALE_ALT = "|".join(sorted(SCALE_WORDS, key=len, reverse=True))
# a range connector (D-RS-VER-05 1b, D-RS-VR-01 1): 'to', '~', any dash unspaced or spaced on both sides
_CONN = r"(?:\s*(?:to|~)\s*|[{d}]|\s+[{d}]\s+)".format(d=_HYPHEN + _ENDASH)
# CJK scales (evkit's SCALE_CJK, Chinese / Japanese; 千 alone is left out: 千克, 千米 ... are units)
CJK_SCALES = {"万亿": 1e12, "千万": 1e7, "百万": 1e6, "亿": 1e8, "億": 1e8, "万": 1e4, "萬": 1e4}
_CJK_ALT = "万亿|千万|百万|亿|億|万|萬"
SHARED = re.compile(
    _CONN + r"[$€£¥]?(?P<b>\d[\d.,]*?)(?:\s?(" + _SCALE_ALT + r")\b\.?|" + _SUF + r"|(MM)(?![A-Za-z])|"
    r"\s?(?P<cjk>" + _CJK_ALT + r"))",
    re.I,
)
REFUSED = "refused"


def _token_at(quote: str, n) -> re.Match | None:
    """The token n (numbers() positions are on its normalised text) in the raw quote, searched near its position."""
    m = re.compile(r"(?<![\d.,])" + re.escape(n.text.lstrip("+-" + _DASH))).search(quote, max(0, n.start - 6))
    return m if m and m.start() <= n.start + 6 else None


_LEFT_NUM = re.compile(r"[\d%](?:k|K|M|bn|B|[kMGT]Wh?|\s?(?:万亿|千万|百万|亿|億|万|萬))?\s*$")


def _signed(quote: str, tok: re.Match, val: float) -> float:
    """The sign of a token written with a dash before it (D-RS-VER-05 1b, D-RS-VR-01 1). After a number (a CJK scale may follow
    it: '130万—140万'), any dash (hyphen, minus, en / em dash) that is unspaced ('5-10', '5–10') is a range: no sign; one spaced
    on the left only ('12.3 -5.2', '12.3 –5.2', '2025 –5%') is the token's sign. Otherwise evkit's reading stands ('5 - 10'
    has no sign; a dash after a word is a sign)."""
    pre = quote[: tok.start()]
    if not pre or pre[-1] not in _DASH:
        return val
    left = pre[:-1]
    if not _LEFT_NUM.search(left):
        return val
    if not left[-1:].isspace():
        return abs(val)
    return -abs(val)


def _num(t: str) -> float | None:
    try:
        return float(t.replace(",", ""))
    except ValueError:
        return None


def _bound_scale(quote: str, tok: re.Match, unit: str, su: float) -> float | str | None:
    """The scale written after a token with no scale word of evkit's (D-RS-VER-05 1d), as a multiple of the row's unit scale
    (the caller divides by su): a suffix on the token (45k, 5bn, 5M); an SI prefix on a unit the row's unit also has, spaced or
    not ('2.3 GW' in MW); a scale word evkit does not know ('5 MM', '5 Mio.', '5 miljard'); a range's scale shared by its first
    end when that end is written below the other ('3 to 5 billion', '3-5bn', 'between 3 and 5 billion'; not 'between 290,000 and
    1.6 million'); an unspaced lower-case 'm' is a million beside a currency, a
    metre when the unit is one, else REFUSED. None: no scale."""
    rest, before = quote[tok.end() :], quote[: tok.start()]
    m = SI_UNIT.match(rest)
    if m:
        um = UNIT_BASE.search(str(unit or ""))
        if um and um.group(2) == m.group(2):
            return SI[m.group(1)] / SI.get(um.group(1), 1.0) * su
    m = re.match(_SUF, rest)
    if m:
        return SUFFIX[m.group(1)]
    m = re.match(r"\s?(MM)(?![A-Za-z])", rest) or MORE_SCALE.match(rest)
    if m:
        return 1e6 if m.group(1) == "MM" else MORE_SCALES[m.group(1).lower()]
    m = re.match(r"\s(" + _CJK_ALT + ")", rest)
    if m:
        return CJK_SCALES[m.group(1)]  # D-RS-VR-01 2b: '120 万' (a space evkit does not read through)
    m = SHARED.match(rest)
    if m is None and re.search(r"\bbetween\s+[$€£¥]?$", before, re.I):
        m = re.compile(r"\s+and\s+" + SHARED.pattern[len(_CONN) :], re.I).match(rest)
    if m and _num(m.group("b")) is not None and _num(tok.group(0)) is not None and _num(tok.group(0)) < _num(m.group("b")):
        if m.group("cjk"):
            return CJK_SCALES[m.group("cjk")]  # D-RS-VR-01 2b: '115–120 万'
        w = m.group(2) or m.group(3) or m.group(4)  # shared only when the first end is written below the second
        if w in SUFFIX:
            return SUFFIX[w]
        return 1e6 if w == "MM" else SCALE_WORDS[w.lower().rstrip(".")]
    if re.match(r"m(?![A-Za-z])", rest):
        if re.search(r"[$€£¥]\s?$", before) or CURRENCY.search(str(unit or "")):
            return 1e6
        if re.search(r"(?<![A-Za-z])m(?![A-Za-z])", str(unit or "")):
            return None  # metres
        return REFUSED
    return None


def quote_readings(quote: str, unit: str) -> list[tuple[float, str]]:
    """(number, how) for every number written in the quote read at the row's declared unit scale (D-RS-VER-02a 6, -04 3-4,
    -05 1): a bare token as written (x1) and, when the unit names a scale, in base units (x 1 / unit_scale); a token with its
    own scale (evkit's scale word; or _bound_scale: a suffix, an SI prefix on the row's unit, a scale word evkit does not know,
    a range's shared scale) ONLY at that scale over the unit's, never also at x1; an ambiguous scale (兆, '5m' without a
    currency) gives no reading; a dash's sign by _signed; a % token also as a fraction; a non-% token <= 1 also x 100 when the
    unit is a percent; spelled-out numbers (number_words); the literal fields of a machine line (machine_fields). No other
    scale is tried."""
    from pipeline.evkit.locate import numbers

    su = unit_scale(unit)
    pct_unit = bool(re.search(r"%|percent|\bpct\b|\bpp\b", str(unit or ""), re.I))
    out = []
    for n in numbers(quote):
        if n.scale_word is not None and n.scale_word != n.scale_word:
            continue  # 兆: mega or trillion, refused (evkit)
        tok = _token_at(quote, n)
        sq = n.scale_word if n.scale_word is not None else 1.0
        val = n.value
        if tok is not None:
            val = _signed(quote, tok, val)
            if sq == 1.0:
                f = _bound_scale(quote, tok, unit, su)
                if f == REFUSED:
                    continue
                if f is not None:
                    sq = f
        scaled = sq != 1.0
        for x in [val] + ([-abs(val)] if n.paren else []):
            for f in [sq / su] if scaled else list(dict.fromkeys([1.0, 1.0 / su])):
                out.append((x * f, f"'{n.text}' x{f:g}"))
            if n.percent:
                out.append((x / 100, f"'{n.text}%' as a fraction"))
            elif pct_unit and abs(x) <= 1:
                out.append((x * 100, f"'{n.text}' as a percent"))
    for v, txt, scaled in number_words(quote):
        for f in [1.0 / su] if scaled else list(dict.fromkeys([1.0, 1.0 / su])):
            out.append((v * f, f"'{txt}' (words) x{f:g}"))
    for x, txt in machine_fields(quote):
        out += [(x, f"'{txt}' literal (machine line)")] + ([(x / su, f"'{txt}' literal x{1 / su:g}")] if su != 1 else [])
    return out


# ---- spelled-out numbers (D-RS-VER-04 3b, -05 1c) ----------------------------------------------------------------------------
FOLD = {
    "twofold": 2,
    "threefold": 3,
    "fourfold": 4,
    "fivefold": 5,
    "sixfold": 6,
    "sevenfold": 7,
    "eightfold": 8,
    "ninefold": 9,
    "tenfold": 10,
    "hundredfold": 100,
    "thousandfold": 1000,
}
FRACTIONS = [
    (r"\bthree[\s-]quarters\b", 0.75),
    (r"\b(?:one|a)[\s-]quarter\b", 0.25),
    (r"\b(?:one|a)[\s-]third\b", 1 / 3),
    (r"\btwo[\s-]thirds\b", 2 / 3),
    (r"\b(?:one|a)[\s-]half\b|\bhalf\b", 0.5),
    # D-RS-VR-01 3a: plurals with a cardinal (always a fraction, the period guards apply)
    (r"\btwo[\s-]fifths\b", 0.4),
    (r"\bthree[\s-]fifths\b", 0.6),
    (r"\bfour[\s-]fifths\b", 0.8),
    (r"\bthree[\s-]fourths\b", 0.75),
] + [(r"\b" + w + r"[\s-]tenths\b", k / 10) for w, k in (("three", 3), ("four", 4), ("five", 5), ("six", 6), ("seven", 7), ("eight", 8), ("nine", 9))]
# D-RS-VR-01 3a: the renderings a third is written at (the table; no other rounding), read only where the fraction is a share:
# before 'of', or at a clause end after a lead word (3b), so 'a third party' gains no reading
ROUNDED = {1 / 3: (0.33, 0.333), 2 / 3: (0.67, 0.667)}
# D-RS-VR-01 3b: singular fractions that are also ordinals ('a fifth generation'): read before 'of', or at a clause end after
# a lead word ('cuts it by only about a fifth,')
ORDINAL_FRACTIONS = [(r"\b(?:one|a)[\s-]fifth\b", 0.2), (r"\b(?:one|a)[\s-]tenth\b", 0.1), (r"\b(?:one|a)[\s-]fourth\b", 0.25)]
FRACTION_LEAD = re.compile(r"\b(?:by|than|about|around|roughly|nearly|almost|approximately|only|over|under|just)\s+$")
# D-RS-VR-01c 3: a month (whole word: full name or 3-letter abbreviation) in a date context: a day, a year or a clause end after it
MONTH_AFTER = re.compile(
    r"[\s-]*of\s+(?:january|february|march|april|may|june|july|august|september|october|november|december|"
    r"jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)\.?(?![\w'’])(?=\s*(?:\d|[.,;:)]|$))"
)
CLAUSE_END = re.compile(r"\s*(?:[.,;:)]|$)")
# D-RS-VR-01 3c: 'a dozen' 12, '<cardinal> dozen' 12 x the cardinal
DOZEN = re.compile(r"\b(a|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)[\s-]+dozen\b")
# D-RS-VR-01 3d: a word range 'one or two <noun>' reads its first end through to the noun
ONE_RANGE = re.compile(r"^\s*(?:or|to)\s+(?:two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)[\s-]+([a-z]+)")
# Dutch cardinals; the unaccented 'een' is also the article 'a' and is not read ('één' is the numeral)
DUTCH = {
    "één": 1,
    "twee": 2,
    "drie": 3,
    "vier": 4,
    "vijf": 5,
    "zes": 6,
    "zeven": 7,
    "acht": 8,
    "negen": 9,
    "tien": 10,
    "elf": 11,
    "twaalf": 12,
    "dertien": 13,
    "veertien": 14,
    "vijftien": 15,
    "zestien": 16,
    "zeventien": 17,
    "achttien": 18,
    "negentien": 19,
    "twintig": 20,
}
# a lone 'one' after these is a pronoun ('no one', 'the one'); a count noun must follow it (D-RS-VER-05 1c)
ONE_BEFORE = re.compile(r"\b(?:no|any|some|every|each|the|this|that|which|such)[\s-]+$")
ONE_AFTER = {"off", "another", "more", "less", "thing", "way"}
# a fraction that names a period, not a share ('first half', 'three quarters of 2025', 'half-year')
PERIOD_BEFORE = re.compile(r"\b(?:first|second|third|fourth|last|latter|former|final|1st|2nd|3rd|4th|h[12]|back|front)[\s-]+$")
PERIOD_AFTER = re.compile(
    r"^[\s-]*(?:of\s+(?:fy\s?|the\s+)?(?:(?:19|20)\d{2}|year|decade|century|quarter|month)|years?\b|"
    r"yearly\b|fy\b|(?:19|20)\d{2}\b)"
)


def number_words(quote: str) -> list[tuple[float, str, bool]]:
    """(value, text, carries a scale word) for each spelled-out number: English cardinal phrases (evkit's locate.words: 'three',
    'twenty-five', 'five hundred thousand'; scaled when a hundred / thousand / million / billion multiplier is part of it),
    'N-fold' and 'twofold'...'tenfold' (N), 'half', 'one third', 'one / a quarter', 'two thirds', 'three quarters', and the
    Dutch cardinals; D-RS-VR-01 3: fifths / tenths / fourths (a singular one only before 'of' or at a clause end after a
    lead word), thirds also at 0.33 / 0.333 / 0.67 / 0.667, 'N dozen', and the first end of 'one or two <noun>'. Each word
    reads only its own value. Guards (D-RS-VER-05 1c): a lone 'one' needs a count noun after it and
    no pronoun word before it ('one of', 'no one'); a cardinal inside a fraction phrase reads only the fraction; a fraction
    after an ordinal or before a period word ('first half', 'three quarters of 2025') gives no value."""
    from pipeline.evkit.locate import CARD, NOT_A_COUNT, TENS, WORDSEQ, pre, words

    t = pre(quote).lower()
    out = []
    frac_spans = []
    for rx, v in FRACTIONS:
        for m in re.finditer(rx, t):
            frac_spans.append((m.start(), m.end()))
            if PERIOD_BEFORE.search(t[: m.start()]) or PERIOD_AFTER.match(t[m.end() :]):
                continue
            out.append((v, m.group(0), False))
            if re.match(r"[\s-]*of\b", t[m.end() :]) or (CLAUSE_END.match(t[m.end() :]) and FRACTION_LEAD.search(t[: m.start()])):
                out += [(x, m.group(0), False) for x in ROUNDED.get(v, ())]
    for rx, v in ORDINAL_FRACTIONS:
        for m in re.finditer(rx, t):
            frac_spans.append((m.start(), m.end()))
            if PERIOD_BEFORE.search(t[: m.start()]) or PERIOD_AFTER.match(t[m.end() :]) or MONTH_AFTER.match(t[m.end() :]):
                continue  # D-RS-VR-01b 3: 'one fourth of July'
            if re.match(r"[\s-]*of\b", t[m.end() :]) or (CLAUSE_END.match(t[m.end() :]) and FRACTION_LEAD.search(t[: m.start()])):
                out.append((v, m.group(0), False))
    for m in DOZEN.finditer(t):
        frac_spans.append((m.start(), m.end()))
        if m.group(1) == "a" and re.search(r"\bhalf[\s-]*$", t[: m.start()]):
            continue  # D-RS-VR-01b 3, -01c 3: half a dozen / half-a-dozen / half  a dozen
        out.append((12.0 * (1 if m.group(1) == "a" else CARD[m.group(1)]), m.group(0), False))
    for m in WORDSEQ.finditer(t):
        a, b = m.start(1), m.end(1)
        if any(a < fe and fs < b for fs, fe in frac_spans):
            continue  # 'three' of 'three quarters': the fraction is the reading
        got = words(t[a:])
        if not got or got[0][1] != m.group(1).strip():
            continue
        v, txt, counted = got[0]
        toks = [w for w in re.split(r"[\s-]+", txt.lower()) if w]
        if not any(w in CARD or w in TENS for w in toks):
            continue  # a bare scale word ('billion') is not a number
        if toks == ["one"]:
            nxt = re.match(r"\s*([a-z]+)", t[b:])
            rng = ONE_RANGE.match(t[b:])
            if rng and rng.group(1) not in NOT_A_COUNT and not ONE_BEFORE.search(t[:a]):
                pass  # D-RS-VR-01 3d: 'one or two times'
            elif not counted or ONE_BEFORE.search(t[:a]) or (nxt and (nxt.group(1) in ONE_AFTER or nxt.group(1) in NOT_A_COUNT)):
                continue
        out.append((float(v), txt, bool(re.search(r"\b(?:thousand|million|billion|trillion)\b", txt))))
    for m in re.finditer(r"\b(\d+(?:\.\d+)?)[\s-]fold\b", t):
        out.append((float(m.group(1)), m.group(0), False))
    for m in re.finditer(r"\b(" + "|".join(FOLD) + r")\b", t):
        out.append((float(FOLD[m.group(1)]), m.group(0), False))
    for m in re.finditer(r"(?<![\w])(" + "|".join(DUTCH) + r")(?![\w])", t):
        out.append((float(DUTCH[m.group(1)]), m.group(0), False))
    return out


# ---- machine lines (D-RS-VER-03a 1c as tightened by -04 4b, -05 1a) -----------------------------------------------------------
MACHINE_ROW = re.compile(r"(?<![\w.])[^\s,()]*\d[^\s,()]*(?:,[^\s,()]*){2,}")


def _grouped_first(text: str) -> str:
    """D-RS-VER-05 1a: every thousands-grouped number ('1,234,567', '1,234,567.89') is read as one number before any delimiter
    reading (its commas dropped), unless a comma joins it to another field with no space ('1,234,567,China', 'x,1,234,567')."""
    from pipeline.evkit.locate import DIGIT_COMMA_RUN, EN_GROUPED

    def fix(m):
        s, a, b = m.group(0), m.start(), m.end()
        if "," not in s or not EN_GROUPED.fullmatch(s):
            return s
        joined = (a > 0 and text[a - 1] == ",") or (b + 1 < len(text) and text[b] == "," and not text[b + 1].isspace())
        return s if joined else s.replace(",", "")

    return DIGIT_COMMA_RUN.sub(fix, text)


def machine_fields(quote: str) -> list[tuple[float, str]]:
    """The literal numeric fields of a real delimited row: three or more comma-joined fields with no space, outside parentheses
    ('186000000000,8000000000000,2.5265,37000.0'); never a parenthetical note ('(notes 2,3)') or a decimal comma ('1.234,56'),
    and never a thousands-grouped number ('1,234,567', '1,234,567.', '$1,234,567.89', '1,234,567, up 5%': read first, as one
    number)."""
    text = _grouped_first(re.sub(r"\([^)]*\)", " ", quote))
    out = []
    for m in MACHINE_ROW.finditer(text):
        fields = m.group(0).split(",")
        if all(re.fullmatch(r"\d{3}", f) for f in fields[1:]):
            continue  # 1,234,567: one number with thousands separators
        for f in fields:
            if re.fullmatch(r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", f):
                out.append((float(f), f))
    return out


# ---- an explicit range in the quote (D-RS-VER-04 4c, -05 1b / 1f) -------------------------------------------------------------
_N = (
    r"(?:[$€£¥]|US\$|USD\s|EUR\s)?\s?[-+]?\d[\d,]*(?:\.\d+)?"
    r"(?:\s?(?:%|(?:" + _SCALE_ALT + r")\b\.?|[kMGT]Wh?\b|k\b|K\b|M\b|B\b|MM\b|" + _CJK_ALT + "))?"
)
_W = r"[a-z]+(?:[\s-][a-z]+)?"
RANGE = re.compile(r"(?:between\s+(?P<a1>{n})\s+and\s+(?P<b1>{n}))|(?:(?P<a2>{n}){c}(?P<b2>{n}))".format(n=_N, c=_CONN), re.I)  # noqa: UP032 (a regex template: f-string braces would collide with its own)
RANGE_W = re.compile(r"(?:between\s+(?P<a1>{w})\s+and\s+(?P<b1>{w}))|(?:(?P<a2>{w})\s+to\s+(?P<b2>{w}))".format(w=_W), re.I)  # noqa: UP032 (a regex template)
CHANGE_VERB = re.compile(
    r"\b(?:up|down|rose|rise[sn]?|rising|fell|fall(?:s|en|ing)?|grew|grow(?:s|n|ing)?|increas(?:e|ed|es|ing)|"
    r"decreas(?:e|ed|es|ing)|declin(?:e|ed|es|ing)|drop(?:s|ped|ping)?|climb(?:s|ed|ing)?|jump(?:s|ed|ing)?|"
    r"surg(?:e|ed|es|ing)|soar(?:s|ed|ing)?|plung(?:e|ed|es|ing)|slid(?:e|es|ing)?|slipp?(?:ed|ing|s)?|"
    r"cut(?:s|ting)?|rais(?:e|ed|es|ing)|lower(?:s|ed|ing)?|reduc(?:e|ed|es|ing)|expand(?:s|ed|ing)?|"
    r"shr(?:ank|unk|ink|inks|inking)|went|go(?:es|ne)?|mov(?:e|ed|es|ing)|chang(?:e|ed|es|ing)|"
    r"doubl(?:e|ed|es|ing)|tripl(?:e|ed|es|ing)|halv(?:e|ed|es|ing)|revis(?:e|ed|es|ing)|"
    r"upgrad(?:e|ed|es|ing)|downgrad(?:e|ed|es|ing))(?:\s+\S+){0,3}\s+from\s*$",
    re.I,
)
LABEL_BEFORE = re.compile(r"\b(?:table|figure|fig\.|page|pp?\.|section|note|chapter|exhibit|appendix)\s*$", re.I)


def explicit_ranges(quote: str) -> list[str]:
    """Spans of the quote that state a range of two numbers: 'X to Y', 'X–Y', 'X-Y', 'X - Y', 'X~Y', 'between X and Y' (digits,
    or spelled-out numbers: 'three to five'). Not a range (D-RS-VER-05 1b / 1f): 'X -Y' (a sign); 'from X to Y' after a change
    verb ('up from 10 to 50'); a span right after a label ('Table 10-50')."""

    def keep(m):
        before = quote[: m.start()]
        return not (CHANGE_VERB.search(before) or LABEL_BEFORE.search(before))

    def scan(rx):  # D-RS-VR-01 1: a range's second end may start the next range
        pos, got = 0, []
        while (m := rx.search(quote, pos)) is not None:
            got.append(m)
            nxt = m.start("b1") if m.group("b1") is not None else m.start("b2")
            pos = nxt if nxt > m.start() else m.end()
        return got

    out = [m.group(0) for m in scan(RANGE) if keep(m)]
    out += [m.group(0) for m in RANGE_W.finditer(quote) if keep(m) and len(number_words(m.group(0))) >= 2]
    return out


def value_reading(quote: str, vs: list[float], unit: str) -> str:
    """'' or how every reported number is a quote number at the row's declared unit scale (exact). A central (vs[0], with low
    and high vs[1:]) may also be the midpoint of a range the quote states explicitly whose ends read as the row's low and high
    (D-RS-VER-03a 1d, -04 4c)."""
    cands = quote_readings(quote, unit)
    same = lambda x, v: x == v or abs(x - v) <= 1e-9 * max(abs(x), abs(v))  # noqa: E731
    hows = []
    for k, v in enumerate(vs):
        h = next((how for x, how in cands if same(x, v)), None)
        if h is None and k == 0 and len(vs) == 3 and vs[1] < vs[2] and same((vs[1] + vs[2]) / 2, v):
            for span in explicit_ranges(quote):
                rs = [x for x, _ in quote_readings(span, unit)]
                if any(same(x, vs[1]) for x in rs) and any(same(x, vs[2]) for x in rs):
                    h = f"midpoint of the quoted range '{span.strip()}'"
                    break
        if h is None and k >= 1 and len(vs) == 3:
            h = declared_band(quote, vs[0], v, "low" if k == 1 else "high", unit)
        if h is None:
            return ""
        hows.append(h)
    return "declared unit scale: " + "; ".join(dict.fromkeys(hows))


BAND = re.compile(
    r"(?P<x>\d[\d,]*(?:\.(?P<dec>\d+))?)\s*(?:%|[a-zA-Z]+)?(?:\s+[a-zA-Z]+)?,?\s*(?:plus\s+or\s+minus|±|\+/-|\+-)\s*"
    r"(?P<p>\d+(?:\.(?P<pdec>\d+))?)\s*%",
    re.I,
)


def declared_band(quote: str, central: float, v: float, end: str, unit: str) -> str | None:
    """D-RS-VER-04a 1, -05 1e: a band the quote declares, 'x, plus or minus p%' ('x ± p%', 'x +/- p%'): the row's low must be
    round(x (1 - p/100), d) and its high round(x (1 + p/100), d), d the larger of the decimals x and p are written with, rounded
    half up in exact decimal arithmetic ('100 ± 2.5%': 97.5 | 102.5), x the quote's number that reads as the row's central at
    the declared scale."""
    from decimal import ROUND_HALF_UP, Decimal

    same = lambda a, b: abs(a - b) <= 1e-9 * max(abs(a), abs(b), 1e-12)  # noqa: E731
    for m in BAND.finditer(quote):
        d = max(len(m.group("dec") or ""), len(m.group("pdec") or ""))
        xs = [x for x, _ in quote_readings(m.group("x"), unit)]
        if not any(same(x, central) for x in xs):
            continue
        xd = Decimal(m.group("x").replace(",", ""))
        f = central / float(xd)
        pd_ = Decimal(m.group("p")) / 100
        end_d = (xd * (1 - pd_ if end == "low" else 1 + pd_)).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
        if same(float(end_d) * f, v):
            return f"declared band '{m.group(0).strip()}' ({end} = round(x(1{'-' if end == 'low' else '+'}p/100), {d}))"
    return None


def _vals(r) -> list[float]:
    out = []
    for k in ("value", "low", "high"):
        try:
            v = float(r[k])
        except (TypeError, ValueError):
            continue
        if not math.isnan(v):
            out.append(v)
    return out


# ---- D-RS-PAP2B-02: the reading-order fallback's trigger ---------------------------------------------------------------------
DOI_LINE = re.compile(r"\b10\.\d{4,9}/\S+|DOI:", re.I)
_TOK = re.compile(r"[a-z0-9]+")
RO_ANCHOR = 2  # the quote's first tokens that anchor a partial match (D-RS-PAP2B-02a)
RO_MIN_TOKENS = 6  # shorter quotes never use the fallback
RO_GAP = 80  # at most this many foreign tokens inside the span


def _tokens(s: str) -> list[str]:
    return _TOK.findall(s.lower())


def margin_tokens(pages: list[str]) -> list[set[str]]:
    """Per page: the tokens of its margin lines (a DOI line, or a line of at least 10 characters that recurs on 2 or more pages)
    that occur in none of the page's other lines (D-RS-PAP2B-02 1(a))."""
    lines = [[" ".join(l.split()) for l in p.splitlines() if l.strip()] for p in pages]
    count: dict[str, int] = {}
    for ls in lines:
        for l in set(ls):
            if len(l) >= 10:
                count[l] = count.get(l, 0) + 1
    out = []
    for ls in lines:
        margin = [l for l in ls if DOI_LINE.search(l) or count.get(l, 0) >= 2]
        body = {t for l in ls if l not in margin for t in _tokens(l)}
        out.append({t for l in margin for t in _tokens(l)} - body)
    return out


def margin_intruders(quote: str, text: str, margin: set[str]) -> list[str]:
    """The margin tokens among the foreign tokens inside evkit's best partial match of the quote in `text`, or [] (the trigger
    does not fire). Best partial match: from every place where the quote's first RO_ANCHOR tokens occur consecutively, the quote's
    tokens matched in order (greedy) within len(quote tokens) + RO_GAP tokens; the complete match with the shortest span
    (D-RS-PAP2B-02 1(b)-(c))."""
    q, t = _tokens(quote), _tokens(text)
    if len(q) < RO_MIN_TOKENS or not margin:
        return []
    best = None
    for a in range(len(t) - RO_ANCHOR + 1):
        if t[a : a + RO_ANCHOR] != q[:RO_ANCHOR]:
            continue
        limit = min(len(t), a + len(q) + RO_GAP)
        used, j, k = list(range(a, a + RO_ANCHOR)), RO_ANCHOR, a + RO_ANCHOR
        while j < len(q) and k < limit:
            if t[k] == q[j]:
                used.append(k)
                j += 1
            k += 1
        if j == len(q) and (best is None or used[-1] - a < best[-1] - best[0]):
            best = used
    if best is None:
        return []
    taken = set(best)
    foreign = [t[i] for i in range(best[0], best[-1] + 1) if i not in taken]
    return [x for x in foreign if x in margin]


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _gunzip(data: bytes) -> bytes:
    if data[:2] == b"\x1f\x8b":
        try:
            return gzip.decompress(data)
        except (OSError, EOFError):
            pass
    return data


class Copies:
    """Resolves and hash-checks a row's copy (check (a)); caches what is read."""

    def __init__(self, store_root: Path, raw_roots: list[Path]):
        from pipeline.evkit.capture import Store

        self.store_root = Path(store_root)
        self.store = Store(self.store_root) if (self.store_root / "index.jsonl").exists() else None
        self.raw_roots = [Path(x) for x in raw_roots]
        self._index: dict[str, str] | None = None
        self._anchor: dict[str, str] | None = None
        self._capok: dict[str, str] = {}
        man = ROOT / "raw" / "manifests"
        self.C = pd.read_csv(man / "captures.csv", dtype=str, keep_default_na=False) if (man / "captures.csv").exists() else pd.DataFrame()
        self.C = self.C[~self.C.capture_id.duplicated()].set_index("capture_id") if len(self.C) else self.C
        self.S = pd.read_csv(man / "sources.csv", dtype=str, keep_default_na=False) if (man / "sources.csv").exists() else pd.DataFrame()
        self.S = self.S[~self.S.source_id.duplicated()].set_index("source_id") if len(self.S) else self.S
        from pipeline.corpus.lookup import docs

        self.corpus = docs()

    def local(self):
        """This worktree's own capture store (new captures and copies, D-RS-VER-02 2), or None when it is the same store."""
        from pipeline.evkit.capture import Store

        root = ROOT / "evidence" / "evkit" / "store"
        if root.resolve() == self.store_root.resolve():
            return None
        if not hasattr(self, "_local"):
            self._local = Store(root)
        return self._local

    def captures_of(self, url: str) -> list[tuple[object, object]]:
        """(store, capture id) of every capture, in either store, whose URL is `url` (normalised), for re-attaching."""
        from pipeline.evidence.normalize import normalize_url

        if not hasattr(self, "_byurl"):
            self._byurl: dict[str, list] = {}
            for st in [x for x in (self.store, self.local()) if x is not None]:
                ip = st.root / "index.jsonl"
                for line in ip.read_text().splitlines() if ip.exists() else []:
                    try:
                        j = json.loads(line)
                    except ValueError:
                        continue
                    if st.has(j["cid"]):
                        self._byurl.setdefault(normalize_url(j.get("url", "")), []).append((st, j["cid"]))
        return list(dict.fromkeys(self._byurl.get(normalize_url(url), [])))

    def captures_by_sha(self, sha: str) -> list[tuple[object, object]]:
        """(store, capture id) of every capture in either store whose payload sha256 is `sha` (D-RS-VER-02a 5)."""
        if not hasattr(self, "_bysha"):
            self._bysha: dict[str, list] = {}
            for st in [x for x in (self.store, self.local()) if x is not None]:
                ip = st.root / "index.jsonl"
                for line in ip.read_text().splitlines() if ip.exists() else []:
                    try:
                        j = json.loads(line)
                    except ValueError:
                        continue
                    if st.has(j["cid"]):
                        self._bysha.setdefault(j["sha"], []).append((st, j["cid"]))
        return list(dict.fromkeys(self._bysha.get(sha, [])))

    def index(self) -> dict[str, str]:
        if self._index is None:
            self._index = self.store.index() if self.store else {}
        return self._index

    def anchor(self) -> dict[str, str]:
        """This worktree's committed copy of the store index (the anchor outside the store), parsed without the chain check."""
        if self._anchor is None:
            self._anchor = {}
            p = ROOT / "evidence" / "evkit" / "store" / "index.jsonl"
            for line in p.read_text().splitlines() if p.exists() else []:
                try:
                    j = json.loads(line)
                except ValueError:
                    continue
                self._anchor[j["cid"]] = j["sha"]
        return self._anchor

    def raw(self, rel: str) -> Path | None:
        for root in self.raw_roots:
            p = root / rel
            if p.exists():
                return p
        return None

    def _capture_problem(self, cap) -> str:
        """Store.verify_problem with the index read once (the same checks, in the same order)."""
        if cap.capture_id in self._capok:
            return self._capok[cap.capture_id]
        from pipeline.evkit.capture import capture_id_for

        d = self.store.dir_for(cap.capture_id).resolve()
        prob = ""
        for rel in (cap.payload_path, cap.warc_path):
            if not (self.store_root / rel).resolve().is_relative_to(d):
                prob = f"path {rel} is outside the capture's directory"
        if not prob:
            sha = _sha(self.store.payload(cap))
            if sha != cap.payload_sha256:
                prob = "payload hash differs from the recorded hash"
            elif capture_id_for(cap.url, sha) != cap.capture_id:
                prob = "capture id does not match url + payload hash (content addressing broken)"
            elif self.index().get(cap.capture_id) != sha:
                prob = "capture not in the store's hash-chained index with this hash"
            elif cap.capture_id in self.anchor() and self.anchor()[cap.capture_id] != sha:
                prob = "the committed index.jsonl lists another hash for this capture"
            else:
                from warcio.archiveiterator import ArchiveIterator
                from pipeline.evkit.capture import normalise_url

                uris = {cap.url, cap.final_url, cap.url_as_given, normalise_url(cap.final_url)}
                prob = "no WARC record for this URL carries the payload"
                with open(self.store_root / cap.warc_path, "rb") as f:
                    for rec in ArchiveIterator(f):
                        if rec.rec_type not in ("response", "resource"):
                            continue
                        uri = rec.rec_headers.get_header("WARC-Target-URI") or ""
                        ok = uri in uris or normalise_url(uri) in uris or uri.startswith("urn:evkit:rendered-dom:")
                        if ok and _sha(rec.content_stream().read()) == sha:
                            prob = ""
                            break
        self._capok[cap.capture_id] = prob
        return prob

    def resolve(self, r) -> dict:
        """{basis, path, data, content_type, url, sha, problems: [...], not_checkable: reason}."""
        from pipeline.evidence.normalize import extract_urls, normalize_url

        lf = json.loads(r["legacy_fields"] or "{}") if str(r["legacy_fields"]).strip().startswith("{") else {}
        cid = lf.get("capture_id", "") or lf.get("capture_id_hand_attached", "")
        csha = lf.get("corpus_sha256", "")
        out = dict(basis="", path="", data=None, content_type="", url="", sha="", problems=[], not_checkable="")
        row_url = next(iter(extract_urls(r["url"])), "")
        if cid:
            local = self.local()
            if (self.store is None or not self.store.has(cid)) and local is not None and local.has(cid):
                # a capture made or copied in this checkout (D-RS-VER-02 2): this worktree's store, checked by its own index
                cap = local.load(cid)
                out.update(
                    basis="evkit capture " + cid + " (this worktree's store)",
                    path=cap.payload_path,
                    content_type=cap.content_type,
                    url=cap.final_url or cap.url,
                )
                prob = local.verify_problem(cap)
                if prob:
                    out["problems"].append(f"capture {cid}: {prob}")
                    return out
                out["data"], out["sha"] = local.payload(cap), cap.payload_sha256
                if cap.http_status is not None and cap.http_status >= 400:
                    out["problems"].append(f"capture {cid} is an error page (HTTP {cap.http_status})")
                urls = {cap.url, cap.url_as_given, cap.final_url, *cap.extra.get("redirects", [])}
                if not row_url or normalize_url(row_url) not in {normalize_url(u) for u in urls if u}:
                    out["problems"].append(f"capture {cid} is not of the row's URL {row_url}")
                return out
            if self.store is not None and self.store.has(cid):
                cap = self.store.load(cid)
                out.update(
                    basis="evkit capture " + cid + (" (hand-attached)" if not lf.get("capture_id") else ""),
                    path=str(Path(cap.payload_path)),
                    content_type=cap.content_type,
                    url=cap.final_url or cap.url,
                )
                prob = self._capture_problem(cap)
                if prob:
                    out["problems"].append(f"capture {cid}: {prob}")
                    return out
                out["data"] = self.store.payload(cap)
                out["sha"] = cap.payload_sha256
                if cap.http_status is not None and cap.http_status >= 400:
                    out["problems"].append(f"capture {cid} is an error page (HTTP {cap.http_status})")
                if not row_url:
                    out["problems"].append(f"the row has no URL to match capture {cid} against")
                else:
                    urls = {cap.url, cap.url_as_given, cap.final_url, *cap.extra.get("redirects", [])}
                    if normalize_url(row_url) not in {normalize_url(u) for u in urls if u}:
                        out["problems"].append(f"capture {cid} is of {cap.final_url or cap.url}, not of the row's URL {row_url}")
                return out
            if len(self.C) and cid in self.C.index:
                m = self.C.loc[cid]
                p = self.raw(m.archive_path)
                out.update(
                    basis=f"raw-layer copy of capture {cid} (raw/manifests/captures.csv)",
                    path=m.archive_path,
                    content_type=m.content_type,
                    url=m.final_url or m.url,
                )
                if p is None:
                    out["not_checkable"] = f"capture {cid}: not in the store, and its raw copy {m.archive_path} is not on disk"
                    return out
                data = p.read_bytes()
                out["data"], out["sha"] = data, _sha(data)
                if out["sha"] != m.sha256:
                    out["problems"].append(f"raw copy of {cid}: sha256 {out['sha'][:12]} differs from the manifest's {m.sha256[:12]}")
                return out
            out["not_checkable"] = f"capture {cid} is neither in the store nor in raw/manifests/captures.csv"
            return out
        if csha:
            from pipeline.corpus.lookup import body_sha256

            d = self.corpus.get(csha)
            if d is None:
                out["not_checkable"] = f"corpus payload {csha[:16]} is not in the corpus manifests"
                return out
            p = self.raw(d.path)
            out.update(basis=f"corpus payload ({d.manifest})", path=d.path, url=d.url)
            if p is None:
                out["not_checkable"] = f"corpus payload {d.path} is not on disk"
                return out
            raw_bytes = p.read_bytes()
            out["data"], out["sha"] = _gunzip(raw_bytes), body_sha256(p)
            if out["sha"] != d.sha256:
                out["problems"].append(f"corpus payload {d.path} does not match its manifest hash")
            if row_url and d.url and normalize_url(row_url) != normalize_url(d.url):
                out["problems"].append(f"the row's URL {row_url} is not the corpus document's ({d.url})")
            return out
        sid = r["source_id"]
        if not len(self.S) or sid not in self.S.index or not self.S.loc[sid, "archive_path"]:
            out["not_checkable"] = "no capture, corpus payload or raw/sources copy for this row's source"
            return out
        m = self.S.loc[sid]
        rel = m.archive_path
        expect = {rel: m.sha256}
        if m.get("live_payload"):
            expect.setdefault(m.live_payload, m.live_sha256)
        if m.get("wayback_path"):
            expect.setdefault(m.wayback_path, m.wayback_sha256)
        p = self.raw(rel)
        out.update(
            basis="source's archived copy (raw/manifests/sources.csv)" + (" [corpus]" if rel.startswith("raw/filings/") else ""),
            path=rel,
            content_type=m.content_type,
            url=m.final_url or m.url,
        )
        if p is None:
            out["not_checkable"] = f"the source's archived copy {rel} is not on disk"
            return out
        raw_bytes = p.read_bytes()
        out["sha"] = _sha(raw_bytes)
        out["data"] = _gunzip(raw_bytes)
        want = expect.get(rel, "")
        if not want:
            out["problems"].append(f"raw/manifests/sources.csv states no sha256 for {rel}")
        elif want != out["sha"]:
            # a corpus-served source records the body hash (gzip decompressed); accept that reading of the same rule
            if _sha(out["data"]) != want:
                out["problems"].append(f"copy {rel}: sha256 {out['sha'][:12]} differs from the manifest's {want[:12]}")
            else:
                out["sha"] = want
        return out


class Verifier:
    """Checks evidence rows against their captures: quote located, value read at the declared scale."""

    def __init__(self, copies: Copies, cache_docs: int = 48, decision: str = DECISION):
        self.copies = copies
        self.decision = decision
        self.layout: OrderedDict[str, list[str]] = OrderedDict()
        self.docs: OrderedDict[str, object] = OrderedDict()
        self.cache_docs = cache_docs

    def doc(self, c: dict):
        from pipeline.evkit.extract import extract

        key = c["sha"] or c["path"]
        if key in self.docs:
            self.docs.move_to_end(key)
            return self.docs[key]
        ct = c["content_type"]
        if not ct and c["path"].endswith((".txt", ".md")):
            ct = "text/plain"
        d = extract(c["data"], ct, c["url"] or c["path"])
        self.docs[key] = d
        if len(self.docs) > self.cache_docs:
            self.docs.popitem(last=False)
        return d

    def check(self, r) -> dict:
        from pipeline.evkit.locate import find_quote, xls_sheets
        from pipeline.evkit.value_check import declared_inputs

        out = {k: "" for k in RESULT_COLUMNS}
        out.update(
            evidence_id=r["evidence_id"],
            row_sha256=row_digest(r),
            verifier=VERIFIER,
            decision=self.decision,
            checked_at=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        )
        fails: list[str] = []
        c = self.copies.resolve(r)
        out.update(basis=c["basis"], copy_path=c["path"], copy_sha256=c["sha"])
        if c["not_checkable"]:
            out.update(result=NOT_CHECKABLE, status="unverified", reason="not checkable: " + c["not_checkable"], check_a="n/c")
            return out
        stated = set(SHA64.findall((r["notes"] or "") + " " + (r["verifier_notes"] or "")))
        if c["sha"] and stated and c["sha"] not in stated:
            c["problems"].append(f"the row states sha256 {', '.join(sorted(x[:12] for x in stated))}, not the copy's {c['sha'][:12]}")
        out["check_a"] = "pass" if not c["problems"] else "FAIL: " + "; ".join(c["problems"])
        if c["problems"]:
            fails.append("(a) " + "; ".join(c["problems"]))
        quote = r["quote"] or ""
        if not quote.strip():
            fails.append("(b) no quote")
            out["check_b"] = "FAIL: no quote"
        elif MARKED.match(quote):
            fails.append("(b) not a verbatim quote (opens with a bracketed note)")
            out["check_b"] = "FAIL: bracketed note"
        elif c["data"] is not None:
            try:
                doc = self.doc(c)
            except Exception as exc:  # an unreadable payload
                doc = None
                out["check_b"] = f"n/c: extract failed ({type(exc).__name__})"
            if doc is None or not doc.segments or not any(s.text.strip() for s in doc.segments):
                if not fails:
                    out.update(
                        result=NOT_CHECKABLE,
                        status="unverified",
                        reason="not checkable: no extractable text in the copy",
                        check_b=out["check_b"] or "n/c: no text",
                    )
                    return out
                out["check_b"] = out["check_b"] or "n/c: no text"
            else:
                qm = find_quote(doc, quote)
                page_text = None
                if qm.status not in ("exact", "normalised"):
                    alt = self._fallback(c, doc, quote)  # D-RS-VER-02a 3 (CJK whitespace-free), D-RS-VER-03 0 (layout)
                    if alt is not None:
                        qm, page_text = alt
                out.update(quote_status=qm.status, quote_locator=qm.locator)
                if qm.status not in ("exact", "normalised") and not qm.status.startswith(("normalised (", "layout", "reading order")):
                    fails.append(f"(b) quote {qm.status}" + (f" ({qm.note})" if qm.note else ""))
                    out["check_b"] = f"FAIL: {qm.status}"
                else:
                    out["check_b"] = "pass"
                    loc = self._locator(r["locator"] or "", doc, qm, xls_sheets, page_text)
                    out["locator_check"] = loc
                    if loc.startswith("FAIL"):
                        fails.append("(b) " + loc)
        vs = _vals(r)
        if not vs:
            out["check_c"] = "n/a (no number)"
        else:
            hit = value_reading(quote, vs, r.get("unit_text", "") if hasattr(r, "get") else "")
            if hit:
                out.update(check_c="pass", scale=hit)
            elif declared_inputs(r):
                out["check_c"] = "exempt (derived)"
            else:
                out["check_c"] = (
                    "FAIL (rounded)"
                    if rounded_in_quote(quote, vs)
                    else "FAIL (rescaled and rounded)"
                    if rounded_in_quote(quote, vs, divide=True)
                    else "FAIL: value not among the quote's numbers"
                )
                fails.append("(c) value " + "/".join(f"{v:g}" for v in vs) + " not among the quote's numbers at the row's declared unit scale")
        if fails:
            out.update(result=FAIL, status="unverified", reason="; ".join(fails))
        else:
            out.update(result=PASS, status="verified", reason="")
        return out

    def layout_pages(self, c: dict) -> list[str]:
        """The copy read with pdftotext -layout, one text per page (form feeds), cached by the copy's sha256 (D-RS-VER-03 0)."""
        import subprocess
        import tempfile

        key = c["sha"] or c["path"]
        if key in self.layout:
            return self.layout[key]
        pages: list[str] = []
        with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
            f.write(c["data"])
            f.flush()
            try:
                p = subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, timeout=300)
                pages = p.stdout.decode("utf-8", "replace").split("\f") if p.returncode == 0 else []
            except (OSError, subprocess.TimeoutExpired):
                pages = []
        self.layout[key] = pages
        if len(self.layout) > 8:
            self.layout.popitem(last=False)
        return pages

    def reading_pages(self, c: dict) -> list[str]:
        """The copy read with pdftotext in its default reading order, one text per page (D-RS-PAP2B-02 1(a), 2)."""
        import subprocess
        import tempfile

        key = "ro:" + (c["sha"] or c["path"])
        if key in self.layout:
            return self.layout[key]
        pages: list[str] = []
        with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
            f.write(c["data"])
            f.flush()
            try:
                p = subprocess.run(["pdftotext", f.name, "-"], capture_output=True, timeout=300)
                pages = p.stdout.decode("utf-8", "replace").split("\f") if p.returncode == 0 else []
            except (OSError, subprocess.TimeoutExpired):
                pages = []
        self.layout[key] = pages
        if len(self.layout) > 8:
            self.layout.popitem(last=False)
        return pages

    def _fallback(self, c: dict, doc, quote: str):
        """(a QuoteMatch-like hit, its page text) or None: the CJK whitespace-free reading of each segment (D-RS-VER-02a 3), then,
        for a PDF, each page of pdftotext -layout read exact / normalised / CJK whitespace-free (D-RS-VER-03 0)."""
        from types import SimpleNamespace
        from pipeline.evidence.quote_check import find

        if CJK.search(quote):
            wq = ws_free(quote)
            for sg in doc.segments:
                if wq and wq in ws_free(sg.text):
                    return SimpleNamespace(status="normalised (whitespace-free, CJK)", locator=sg.locator, page=sg.page, parts=[]), None
        if doc.kind == "pdf" and c["data"] is not None:
            for i, txt in enumerate(self.layout_pages(c)):
                st = find(quote, txt)[0]
                if st in ("exact", "normalised") or (CJK.search(quote) and ws_free(quote) in ws_free(txt)):
                    return SimpleNamespace(
                        status=f"layout ({st if st in ('exact', 'normalised') else 'whitespace-free, CJK'})",
                        locator=f"p.{i + 1} (pdftotext -layout)",
                        page=i + 1,
                        parts=[],
                    ), txt
            # D-RS-PAP2B-02: the reading-order fallback, only where evkit's span of the quote holds margin text
            pages = self.reading_pages(c)
            margins = margin_tokens(pages)
            for sg in doc.segments:
                if sg.page is None or not (1 <= sg.page <= len(pages)):
                    continue
                hit = margin_intruders(quote, sg.text, margins[sg.page - 1])
                if not hit:
                    continue
                txt = pages[sg.page - 1]
                st = find(quote, txt)[0]
                if st in ("exact", "normalised"):
                    # the audit lists only intruders from DOI lines (no licence-stamp text in a results line; D-RS-PAP2B-02a)
                    doi = {t for l in txt.splitlines() if DOI_LINE.search(l) for t in _tokens(l)}
                    shown = [x for x in hit if x in doi][:5]
                    return SimpleNamespace(
                        status=f"reading order ({st})",
                        page=sg.page,
                        parts=[],
                        locator=f"p.{sg.page} (pdftotext reading order; margin text in evkit's span: {' '.join(shown) or 'running header / footer'})",
                    ), txt
        return None

    @staticmethod
    def _locator(locator: str, doc, qm, xls_sheets, page_text: str | None = None) -> str:
        if page_text is not None:  # a layout hit: its physical page and its printed head / foot
            pages = stated_pages(locator)
            if not pages:
                return "n/a (the locator states no page)"
            got = {str(qm.page)} | printed_numbers(page_text)
            return (
                ("pass (page " + "/".join(sorted(got)) + ")")
                if got & pages
                else f"FAIL: quote found at {'/'.join(sorted(got))}, the locator states page(s) {sorted(pages)[:6]}"
            )
        if doc.kind == "pdf" and len(doc.segments) > 1:
            pages = stated_pages(locator)
            if not pages:
                return "n/a (the locator states no page)"
            got: set[str] = set()
            locs = [qm.locator] + [p[0] for p in (qm.parts or [])]
            seg_page = {s.locator: s.page for s in doc.segments}
            seg_text = {s.locator: s.text for s in doc.segments}
            for lc in locs:
                got.add(lc.removeprefix("p."))
                if seg_page.get(lc) is not None:
                    got.add(str(seg_page[lc]))
                got |= printed_numbers(seg_text.get(lc, ""))  # D-RS-VER-01a 1: the running head / foot
            if qm.page is not None:
                got.add(str(qm.page))
            return (
                ("pass (page " + "/".join(sorted(got)) + ")")
                if got & pages
                else f"FAIL: quote found at {'/'.join(sorted(got))}, the locator states page(s) {sorted(pages)[:6]}"
            )
        if doc.kind == "xls":
            named = [s for s in xls_sheets(doc) if len(s) >= 2 and re.search(r"(?<!\w)" + re.escape(s) + r"(?!\w)", locator)]
            if not named:
                return "n/a (the locator names no sheet)"
            sheets = {qm.locator.removeprefix("xls:")} | {p[0].removeprefix("xls:") for p in (qm.parts or [])}
            return "pass (sheet)" if sheets & set(named) else f"FAIL: quote on sheet {sorted(sheets)}, the locator names {named}"
        return f"n/a ({doc.kind}, not paginated)"


# ---- target sets -----------------------------------------------------------------------------------------------------------
TIER_F_BASIS = ["FADE-212-10-c2", "FADE-212-45", "QS-RW-010", "QS-RW-016", "FADE-216-R02", "QS-RW-013"]


def load_evidence() -> pd.DataFrame:
    """The evidence table, as strings."""
    return pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False)


def cited_ids(E: pd.DataFrame) -> set[str]:
    """Every evidence id a derivation cites, with the rows it resolves to in force."""
    from pipeline.evidence.inforce import resolve, steps

    D = pd.read_csv(TABLES / "derivations.csv", dtype=str, keep_default_na=False)
    st = steps(E)
    out: set[str] = set()
    for s in D.evidence_ids:
        for x in s.split(";"):
            x = x.strip()
            if x:
                out.add(x)
                out.update(resolve(x, st))
    return out


def in_force_mask(E: pd.DataFrame) -> pd.Series:
    """True for the evidence rows no later row supersedes."""
    from pipeline.evidence.inforce import steps

    return ~E.evidence_id.isin(set(steps(E)))


def fade_set(E: pd.DataFrame) -> pd.DataFrame:
    """The FADE rows and the rows their tier-F basis names."""
    m = E.collection.str.startswith("FADE") | E.evidence_id.str.startswith("FADE") | E.evidence_id.isin(TIER_F_BASIS)
    return E[m]


def cited_set(E: pd.DataFrame) -> pd.DataFrame:
    """The unverified in-force rows a derivation cites."""
    return E[in_force_mask(E) & (E.verification_status == "unverified") & E.evidence_id.isin(cited_ids(E))]


def prefix(eid: str) -> str:
    """The id's collection prefix (the part before the first '-' or '_')."""
    return re.split(r"[-_]", eid, maxsplit=1)[0]


def load_results(path: Path = RESULTS) -> pd.DataFrame:
    """The verification results table (empty when the file is absent)."""
    return pd.read_csv(path, dtype=str, keep_default_na=False) if path.exists() else pd.DataFrame(columns=RESULT_COLUMNS)


def append_results(rows: list[dict], path: Path = RESULTS) -> None:
    """Append result lines to the verification results table, writing the header when new."""
    new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=RESULT_COLUMNS, quoting=csv.QUOTE_NONNUMERIC, lineterminator="\n")
        if new:
            w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in RESULT_COLUMNS})


def census(E: pd.DataFrame, R: pd.DataFrame) -> pd.DataFrame:
    """VER_CENSUS (D-RS-VER-01 3), counted from the tables by code."""
    from pipeline.evidence.inforce import status_in_force

    inf = in_force_mask(E)
    cited = cited_ids(E)
    st = status_in_force(E, R)
    last = R.drop_duplicates("evidence_id", keep="last").set_index("evidence_id") if len(R) else R
    rows = []
    U = E[inf & (E.verification_status == "unverified")]
    for p, g in U.groupby(U.evidence_id.map(prefix)):
        c = g[g.evidence_id.isin(cited)]
        res = [last.loc[i] for i in c.evidence_id if len(last) and i in last.index]
        fa = [x for x in res if x.result == FAIL]
        rows.append(
            dict(
                prefix=p,
                n_unverified_in_force=len(g),
                n_cited=len(c),
                n_checked=len(res),
                n_pass=sum(x.result == PASS for x in res),
                n_fail=len(fa),
                n_fail_a_copy_hash=sum("(a)" in x.reason for x in fa),
                n_fail_b_quote=sum("(b) quote" in x.reason or "(b) no quote" in x.reason or "(b) not a verbatim" in x.reason for x in fa),
                n_fail_b_locator=sum("(b) FAIL" in x.reason for x in fa),
                n_fail_c_value=sum("(c)" in x.reason for x in fa),
                n_fail_c_rounded=sum(x.check_c == "FAIL (rounded)" for x in fa),
                n_fail_c_rescaled_rounded=sum(x.check_c == "FAIL (rescaled and rounded)" for x in fa),
                n_not_checkable=sum(x.result == NOT_CHECKABLE for x in res),
                n_not_checkable_no_copy=sum(x.result == NOT_CHECKABLE and "no extractable text" not in x.reason for x in res),
                n_not_checkable_no_text=sum(x.result == NOT_CHECKABLE and "no extractable text" in x.reason for x in res),
                n_cited_verified_in_force=sum(st.get(i) == "verified" for i in c.evidence_id),
            )
        )
    out = pd.DataFrame(rows).sort_values("n_cited", ascending=False)
    tot = out.drop(columns="prefix").sum().to_dict()
    return pd.concat([out, pd.DataFrame([dict(prefix="ALL", **tot)])], ignore_index=True)


def main(argv: list[str] | None = None) -> int:
    """Verify a set of evidence rows against their captures and print or append the results."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--set", choices=["fade", "cited", "ids"])
    ap.add_argument("--ids", default="")
    ap.add_argument("--store", default=str(DEFAULT_STORE))
    ap.add_argument("--raw-root", action="append", default=None)
    ap.add_argument("--append", action="store_true", help="append the results to evidence/tables/verification_results.csv")
    ap.add_argument("--skip-done", action="store_true", help="skip rows whose current digest already has a results line")
    ap.add_argument("--census", action="store_true")
    ap.add_argument("--out", default="")
    ap.add_argument("--decision", default=DECISION, help="the decision the lines are written under")
    a = ap.parse_args(argv)
    E = load_evidence()
    if a.census:
        C = census(E, load_results())
        if a.out:
            C.to_csv(a.out, index=False)
        print(C.to_string(index=False))
        return 0
    T = {"fade": fade_set, "cited": cited_set}.get(a.set, lambda e: e[e.evidence_id.isin(a.ids.split(";"))])(E)
    if a.skip_done:
        R = load_results()
        done = set(zip(R.evidence_id, R.row_sha256))
        T = T[[(r.evidence_id, row_digest(r)) not in done for _, r in T.iterrows()]]
    v = Verifier(Copies(Path(a.store), [Path(x) for x in (a.raw_root or DEFAULT_RAW_ROOTS)]), decision=a.decision)
    # group rows by copy so each payload is extracted once
    order = T.assign(_k=T.legacy_fields.str.extract(r'"(?:capture_id|corpus_sha256)": "([^"]+)"', expand=False).fillna("") + T.source_id)
    res = []
    for i, (_, r) in enumerate(order.sort_values("_k").iterrows()):
        res.append(v.check(r))
        if (i + 1) % 250 == 0:
            print(f"  {i + 1}/{len(order)}", flush=True)
    out = pd.DataFrame(res, columns=RESULT_COLUMNS)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        out.to_csv(a.out, index=False)
    if a.append:
        append_results(res)
    print(len(out), "rows:", out.result.value_counts().to_dict())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
