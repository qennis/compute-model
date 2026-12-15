"""Locate: find a claimed quote in a captured Document, and the claimed numbers in the quote.

Two checks, because they fail separately (trial T1: 9.8% of quoted, numeric evidence rows had a value that is not in
the row's own quote, 46 of them grade A):

1. find_quote: the quote is in the archived text, by exact, normalised or fuzzy match. On every path, the "meaning
   tokens" of each fragment must appear, as whole tokens, in the passage it matched:
   - numbers, with their sign and decimal position;
   - letter-digit labels (Q1, H2);
   - scale words (million, 万);
   - number words (five, fifty);
   - negations.

   So "250 units" cannot be cut out of "1,250 units", nor "5%" out of "-5%". Fuzzy matching may forgive spelling and
   spacing, never meaning ("1.2 million" read as "billion", "five" read as "fifty", "Q1" read as "Q3"). Elided quotes
   cannot drop a negation. Fragments must be substantive and close together.
2. value_in_quote: every number the claim reports equals a number written in the quote, exactly, or after the ONE
   scale the packet declares. The scale applies only to numbers it fits: percent->fraction only to numbers written as
   percents; thousands/millions/billions never to years. Number formats are parsed by the packet's
   `number_format`:
   - "en": 1,234.5 (also Indian 1,23,456 and space-grouped 1 234);
   - "eu": 1.234,5.
"""

from __future__ import annotations

import math
import re
import unicodedata
from dataclasses import dataclass, field

from rapidfuzz import fuzz

from .extract import Document, Segment

QUOTES = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u2212": "-",
        "\u3000": " ",
        "\uff0c": ",",
        "\uff1a": ":",
        "\uff08": "(",
        "\uff09": ")",
        "\uff05": "%",
    }
)
GROUP_MARK = "\u2063"  # typeset group spaces are kept as this mark (NFKC would make them plain spaces)
GROUP_SPACE = "\u2063"  # typeset digit-group spaces; a plain space is NOT a group separator (table
# cells "4  210" stay two numbers)
SUP_DIGITS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")
TIMES_TEN = re.compile(r"(\d+(?:\.\d+)?)\s*[×x\*]\s*10([⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+)")  # 1×10⁹ -> 1e9, before footnotes go
SUPERSUB = re.compile("[¹²³⁰-₟]")  # remaining footnote marks: dropped
ELLIPSIS = re.compile(r"\s*(?:\.\.\.|…|\[\.\.\.\]|\[…\])\s*")
CJK = re.compile("[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff\uac00-\ud7af]")  # incl. Hangul
HYPHEN_BREAK = re.compile(r"([A-Za-z])-[ \t]*\n\s*([A-Za-z])")
MIN_FRAGMENT = 12  # each fragment of an elided quote (spec-sheet rows: 'GPU Memory 141GB')
MIN_SINGLE = 12  # a single short quote (a table row label and its number: 'China 29.1%') is allowed, flagged
MAX_GAP = 300
NEGATIONS = re.compile(
    r"\b(not|never|neither|nor|none|without|except|excluding|unless|cannot|can't|won't|"
    r"didn't|doesn't|isn't|aren't|wasn't|weren't|fails?\s+to|no(?!\.\s*\d)(?=\s+[a-z]))\b"
    r"|不是|并非|未能|没有|无法|不会|不得|不再|尚未|未曾|不能|不予|未获|并未|并不|不会|绝不|没能"
    r"|아니|않|없|못"  # Korean negation morphemes
    r"|ない|ません|ず(?=[、。])",
    re.I,
)  # Japanese
NEG_CONTEXT = 150  # for far-apart fragments: a negation this close to either side of a cut still modifies the quote
MAX_PAGE_SPAN = 40  # a cross-page quote's fragments lie at most this many pages apart, first to last (D-HC-23; a cap of 200
# exceeded most captured PDFs, so it never bound); find_quote's max_page_span overrides it


# Invisible format characters (Unicode category Cf: zero-width space/joiners, word joiner, invisible separators and operators,
# directional marks, BOM, soft hyphen). CNKI's overseas pages insert them between the letters and digits of titles and abstracts
# so that copied text differs from what is shown; they carry no meaning. Stripped first, before the typeset group
# spaces are marked (GROUP_MARK is itself a Cf character, added after this step).
_CF = "".join(chr(c) for c in range(0x110000) if unicodedata.category(chr(c)) == "Cf")
CF_CHARS = re.compile("[" + re.escape(_CF) + "]")


def strip_format_chars(s: str) -> str:
    """The text without Unicode format characters (zero-width and similar)."""
    return CF_CHARS.sub("", s)


def pre(s: str) -> str:
    """Normalise a text before matching: format characters, digit-group spaces, x10^n, super/subscripts, NFKC, quote marks."""
    s = CF_CHARS.sub("", s)
    s = re.sub(r"(?<=\d)[\u00a0\u2009\u202f](?=\d{3}(?!\d))", GROUP_MARK, s)
    s = TIMES_TEN.sub(lambda m: f"{m.group(1)}e{m.group(2).translate(SUP_DIGITS)}", s)
    s = SUPERSUB.sub("", s)
    return unicodedata.normalize("NFKC", s).translate(QUOTES)


def norm(s: str) -> str:
    """pre() plus joined line-break hyphens, collapsed whitespace, lower case and no spaces between CJK characters."""
    s = HYPHEN_BREAK.sub(r"\1\2", pre(s))
    s = re.sub(r"\s+", " ", s).strip().lower()
    if CJK.search(s):
        s = re.sub("(?<=[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]) (?=[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af])", "", s)
    return s


# --- tokens that carry meaning ---------------------------------------------------------------------------------------
CURRENCY = {
    "rmb",
    "usd",
    "us",
    "eur",
    "eu",
    "cny",
    "jpy",
    "krw",
    "twd",
    "nt",
    "hkd",
    "hk",
    "gbp",
    "a",
    "c",
    "s",
    "chf",
    "sgd",
    "aud",
    "cad",
    "inr",
    "myr",
    "idr",
    "thb",
    "vnd",
    "brl",
    "sek",
    "nok",
    "dkk",
    "rub",
    "ils",
}
NUM_EN = re.compile(
    r"(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d{1,2}(?:,\d{2})+,\d{3}(?:\.\d+)?|\d{1,3}(?:" + GROUP_SPACE + r"\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?(?:e-?\d+)?|\.\d+)"
)
NUM_EU = re.compile(r"(\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d{1,3}(?:" + GROUP_SPACE + r"\d{3})+(?:,\d+)?|\d+(?:,\d+)?)")
SCALE_EN = {
    "thousand": 1e3,
    "million": 1e6,
    "mln": 1e6,
    "mn": 1e6,
    "billion": 1e9,
    "bn": 1e9,
    "trillion": 1e12,
    "tn": 1e12,
}  # no single letters: "5 m" may be metres, "5 k" anything; use a formula with 1e6 instead
SCALE_CJK = [
    ("万亿", 1e12),
    ("千万", 1e7),
    ("百万", 1e6),
    ("亿", 1e8),
    ("億", 1e8),
    ("万", 1e4),
    ("萬", 1e4),
    ("千", 1e3),
    ("조", 1e12),
    ("억", 1e8),
    ("만", 1e4),
]  # Korean jo / eok / man
CJK_UNIT_AFTER_SCALE = ("千克", "千米", "千瓦", "千帕", "千焦", "千赫", "千兆")  # SI prefixes, not scales
CARD = {
    w: i
    for i, w in enumerate(
        "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
    )
}
TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
MULT = {"hundred": 100, "thousand": 1e3, "million": 1e6, "billion": 1e9, "trillion": 1e12}
WORDSEQ = re.compile(r"(?<![-\w])((?:(?:" + "|".join(list(CARD) + list(TENS) + list(MULT)) + r")(?:[\s-]+(?:and[\s-]+)?|(?=\W|$)))+)", re.I)
NOT_A_COUNT = {
    "of",
    "or",
    "and",
    "to",
    "the",
    "a",
    "in",
    "quarter",
    "half",
    "party",
    "way",
    "another",
    "time",
    "day",
    "hand",
    "side",
    "point",
    "thing",
    "on",
    "at",
    "by",
}


@dataclass
class Num:
    """A number written in a text: its value, the text and span, and how it was written."""

    value: float
    text: str
    start: int
    end: int
    percent: bool = False
    year_like: bool = False
    scale_word: float | None = None  # value of a scale word written right after it (as-written)
    paren: bool = False


def _parse(s: str, fmt: str) -> float:
    s = re.sub(GROUP_SPACE, "", s)
    if fmt == "eu":
        return float(s.replace(".", "").replace(",", "."))
    return float(s.replace(",", ""))


DIGIT_COMMA_RUN = re.compile(r"\d[\d.,]*\d")
EN_GROUPED = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d{1,2}(?:,\d{2})+,\d{3}(?:\.\d+)?")  # NUM_EN's comma-grouped forms


YEAR_FIELD = re.compile(r"(?:19|20)\d{2}")
CJK_SCALE_CHARS = "万亿千百萬億조억만"


def _csv_commas(t: str) -> str:
    """A comma between digits is a thousands separator only when the whole run of digits,
    commas and points it sits in is one grouped number (every group after the first exactly three digits, or the Indian 2-2-3
    form: "1,234,567", "12,34,567.8"). A run that is not one is split into fields (its commas become ";", which no reading treats
    as part of a number; positions unchanged) only where the split cannot invent a number, else nothing is read from it:
    - never when a CJK scale follows ("12,3456万" is 4-digit 万 grouping);
    - never when a field after the first has a leading zero and no point ("45,0001", "1,000,0000");
    - a comma right outside the run (another field: "2024,84862041,China", "China,5,7,0.3", "5,10, and 15"): every comma,
      unless the run is a short field and one of four or more digits that is not a year ("3,14159, then": a decimal comma);
    - a leading year followed by one field or one grouped number ("In 2023,1,234 units", "in 2024,45%"): that first comma only;
    - otherwise only when every field of four or more digits is a year (19xx/20xx), there is one, and no field after the first
      is exactly three digits (which could be a thousands group): "Oct 10,2024", "2023,2024,2025". So decimal commas ("3,14159",
      "1,2345"), malformed groupings ("1,234,5678", "1,234,567,2024") and short runs ("1,23", "12,5,7") read nothing."""

    def fix(m):
        s, a, b = m.group(0), m.start(), m.end()
        if "," not in s or EN_GROUPED.fullmatch(s):
            return s
        fields = s.split(",")
        ints = [f.split(".")[0] for f in fields]
        if t[b : b + 1] and t[b] in CJK_SCALE_CHARS:
            return s
        if any(len(x) > 1 and x.startswith("0") and "." not in f for x, f in zip(ints[1:], fields[1:])):
            return s
        if (a > 0 and t[a - 1] == ",") or (b < len(t) and t[b] == ","):
            decimal_like = len(fields) == 2 and len(ints[0]) <= 3 and "." not in fields[0] and len(ints[1]) >= 4 and not YEAR_FIELD.fullmatch(ints[1])
            return s if decimal_like else s.replace(",", ";")
        rest = s[len(fields[0]) + 1 :]
        if YEAR_FIELD.fullmatch(fields[0]) and ("," not in rest or EN_GROUPED.fullmatch(rest)):
            return fields[0] + ";" + rest
        longs = [x for x in ints if len(x) >= 4]
        if longs and all(YEAR_FIELD.fullmatch(x) for x in longs) and all(len(x) != 3 for x in ints[1:]):
            return s.replace(",", ";")
        return s

    return DIGIT_COMMA_RUN.sub(fix, t)


def numbers(text: str, fmt: str = "en", grouping: bool = True) -> list[Num]:
    """grouping=False reads typeset group spaces as plain spaces: used when comparing a quote with its source, since a
    quote copied by hand has a plain space where the source has a narrow no-break space ("60 000")."""
    t = pre(text)
    if not grouping:
        t = t.replace(GROUP_MARK, " ")
    rx = NUM_EU if fmt == "eu" else NUM_EN
    if fmt != "eu":
        t = _csv_commas(t)
    out = []
    for m in rx.finditer(t):
        a, b = m.start(), m.end()
        before = t[max(0, a - 4) : a]
        if a > 0 and (t[a - 1].isdigit() or t[a - 1] in ".," and a > 1 and t[a - 2].isdigit()):
            continue  # inside a longer number
        letters = re.search(r"([A-Za-z]+)$", before)
        if letters and letters.group(1).lower() not in CURRENCY:
            continue  # a label (Q1, H2, N7): see labels()
        if b < len(t) and (t[b].isdigit() or (t[b] in ".," and b + 1 < len(t) and t[b + 1].isdigit())):
            continue
        try:
            v = _parse(m.group(1), fmt)
        except ValueError:
            continue
        neg = False
        if a > 0 and t[a - 1] in "-+":
            # a sign, unless it is a range dash between two numbers ("5 - 10", "5-10")
            k = a - 2
            while k >= 0 and t[k] == " ":
                k -= 1
            if t[a - 1] == "-" and not (k >= 0 and (t[k].isdigit() or t[k] == "%")):
                neg = True
        if a > 0 and t[a - 1] in "△▲":  # Japanese/Korean filings' negatives
            neg = True
        paren = a > 0 and t[a - 1] == "(" and b < len(t) and t[b] == ")"
        after = t[b : b + 12].lower()
        pct = bool(re.match(r"\s*(%|percent|per cent|pct)", after)) or bool(
            re.match(r"\s*(?:-|to|~|–)\s*\d+(?:\.\d+)?\s*(%|percent|per cent)", t[b : b + 24].lower())
        )  # "5-10%": 5 is a percent
        sw = None
        mw = re.match(r"\s*([a-z]+)\b", after)
        if mw and mw.group(1) in SCALE_EN:
            sw = SCALE_EN[mw.group(1)]
            if mw.group(1) == "thousand" and re.match(r"\s*thousand\s+million", after):
                sw = 1e9
        for word, f in SCALE_CJK:
            if t[b : b + len(word) + 1].startswith(word) and not any(t[b:].startswith(u) for u in CJK_UNIT_AFTER_SCALE):
                sw = f
                break
        if t[b : b + 1] == "兆":
            sw = float("nan")  # 兆 is mega or trillion: refused
        txt = m.group(1)
        year = re.fullmatch(r"(19|20)\d{2}", txt) is not None
        out.append(Num(-v if neg else v, ("-" if neg else "") + txt, a, b, pct, year, sw, paren))
    return out


def words(text: str) -> list[tuple[float, str, bool]]:
    """Compound cardinal phrases: 'twenty-five', 'five hundred thousand', 'one hundred and twenty'. Returns
    (value, text, followed_by_a_count_noun)."""
    t = pre(text).lower()
    out = []
    for m in WORDSEQ.finditer(t):
        toks = [w for w in re.split(r"[\s-]+", m.group(1).strip()) if w and w != "and"]
        if not toks:
            continue
        total, cur, ok = 0.0, 0.0, True
        for w in toks:
            if w in CARD:
                cur += CARD[w]
            elif w in TENS:
                cur += TENS[w]
            elif w == "hundred":
                cur = (cur or 1) * 100
            elif w in MULT:
                total += (cur or 1) * MULT[w]
                cur = 0
            else:
                ok = False
        if not ok:
            continue
        nxt = re.match(r"\s*([a-z]+)", t[m.end() :])
        counted = nxt is not None and nxt.group(1) not in NOT_A_COUNT
        out.append((total + cur, m.group(1).strip(), counted))
    return out


def meaning_tokens(text: str, fmt: str = "en", grouping: bool = False) -> list[str]:
    """What a quote may not change: numbers (sign, digits, decimal position), labels, scale words, number words,
    negations."""
    t = pre(text).lower()
    toks = [f"n:{repr(n.value)}" for n in numbers(text, fmt, grouping=grouping)]
    toks += ["l:" + x.lower() for x in re.findall(r"(?<![A-Za-z])([A-Za-z]{1,3}\d{1,3})(?!\d)", pre(text)) if x.lower().rstrip("0123456789") not in CURRENCY]
    toks += ["s:" + w for w in re.findall(r"\b(thousand|million|billion|trillion|bn|mn|mln)\b", t)]
    toks += ["s:" + w for w, _ in SCALE_CJK for _ in range(t.count(w))]
    toks += [f"w:{v:g}" for v, _, _ in words(text)]
    toks += ["neg:" + (m.group(0).lower().split()[0]) for m in NEGATIONS.finditer(t)]
    return toks


def _covers(frag: str, window: str, fmt: str) -> str:
    """'' if every meaning token of frag is in window (as a multiset), else the first missing one. A quote that groups
    digits with a typeset space must find the same grouping in the source; one that does not is compared with the
    source's typeset groups read as plain spaces (so '3 400' typed into a quote, where the source has 'Line 3
    400 tonnes', is not read as 3,400)."""
    grouped = GROUP_MARK in pre(frag)
    have = meaning_tokens(window, fmt, grouping=grouped)
    for tok in meaning_tokens(frag, fmt, grouping=grouped):
        if tok in have:
            have.remove(tok)
        else:
            return tok
    return ""


@dataclass
class QuoteMatch:
    """Where (and how closely) a quote was found in a document."""

    status: str  # exact | normalised | fuzzy | meaning differs | elision drops a negation | not found | no text | too thin
    locator: str = ""
    page: int | None = None
    similarity: float = 0.0
    start: int = -1
    end: int = -1
    note: str = ""
    elided: bool = False
    # a quote whose fragments sit on different pages: (locator, start, end) of each page's part, offsets in norm(text)
    parts: list[tuple[str, int, int]] = field(default_factory=list)


def _fragments(quote: str) -> list[str]:
    return [f.strip() for f in ELLIPSIS.split(quote.strip().strip('"').strip()) if f.strip()]


JSON_PATH_LINE = re.compile(r"^\$[\w.\[\]-]+: \S")


def _weight(f: str) -> int:
    return len(f) + 2 * len(CJK.findall(f))


def _thin(frags: list[str]) -> str:
    if not frags:
        return "empty quote"
    if len(frags) == 1 and JSON_PATH_LINE.match(frags[0]):
        return ""
    if sum(_weight(f) for f in frags) < MIN_SINGLE:
        return f"quote shorter than {MIN_SINGLE} characters"
    if len(frags) > 1 and any(_weight(f) < MIN_FRAGMENT for f in frags):
        return f"an ellipsis fragment is shorter than {MIN_FRAGMENT} characters"
    for f in frags:
        if numbers(f) and not re.search("[A-Za-z\u00c0-\u024f\u0370-\u03ff\u0400-\u052f\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]{2,}", f):
            return "a fragment is only numbers: include the words that say what they measure"
    return ""


def _window(text: str, a: int, b: int) -> str:
    return text[max(0, a - 16) : b + 16]


def _find_valid(text: str, ff: str, start_at: int, fmt: str) -> tuple[int, str]:
    i, why = text.find(ff, start_at), ""
    while i >= 0:
        miss = _covers(ff, _window(text, i, i + len(ff)), fmt)
        if not miss:
            return i, ""
        why = f"{miss} differs in the source"
        i = text.find(ff, i + 1)
    return -1, why


def _in_order(text: str, frags: list[str], fn, fmt: str) -> tuple[tuple[int, int] | None, str, str]:
    """Each fragment at an occurrence whose meaning tokens are all in place, preferably after the previous fragment.
    Fragments far apart or out of order are allowed but reported (researchers do quote a summary sentence and a table
    row from one document, and rejecting them would refuse legitimate rows); a negation inside a short gap
    between adjacent fragments fails the match."""
    pos, spans, why = 0, [], ""
    for f in frags:
        ff = fn(f)
        i, w = _find_valid(text, ff, pos, fmt)
        if i < 0:
            i, w2 = _find_valid(text, ff, 0, fmt)
            w = w or w2
        if i < 0:
            return None, w or why, ""
        spans.append((i, i + len(ff)))
        pos = i + len(ff)
    notes = []
    for (_a, b), (c, _d) in zip(spans, spans[1:]):
        if c < b:
            notes.append("fragments out of source order")
            gap_text = text[b : b + NEG_CONTEXT] + " " + text[max(0, c - NEG_CONTEXT) : c]
        elif c - b > MAX_GAP:
            notes.append(f"fragments {c - b} characters apart")
            gap_text = text[b : b + NEG_CONTEXT] + " " + text[c - NEG_CONTEXT : c]
        else:
            gap_text = text[b:c]
        if NEGATIONS.search(gap_text):
            return None, "NEG", ""
    return (spans[0][0], spans[-1][1]), "", "; ".join(dict.fromkeys(notes))


def _word_edits(frag: str, span: str) -> str:
    """'' if the fragment differs from the aligned passage only by spelling-level edits (each substituted word at least
    80% similar to its counterpart, no words added or dropped); else a description of the first real word change.
    Review 3: fuzzy matching passed 'exports' for 'imports', 'kilotonnes' for 'tonnes', 'per month' for 'per year',
    "Chile's" for "China's"."""
    import difflib

    wf = re.findall(r"[a-z\u00c0-\u024f]+|[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]", frag)
    ws = re.findall(r"[a-z\u00c0-\u024f]+|[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]", span)
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(a=wf, b=ws, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        x, y = "".join(wf[i1:i2]), "".join(ws[j1:j2])
        if x == y:
            continue  # PDF extraction split or joined a word ("deter mine", "foreignproduced")
        at_edge = i1 == 0 or i2 == len(wf) or j1 == 0 or j2 == len(ws)
        if op == "insert" and (j1 == 0 or j2 == len(ws)):
            continue  # extra source words around the passage (the span is padded on purpose)
        if op == "delete" and at_edge and (i2 - i1) <= 2:
            continue  # alignment slack at the edges (CJK characters, a partial first word)
        if op == "replace" and len(x) >= 4 and difflib.SequenceMatcher(a=x, b=y).ratio() >= 0.8 and abs(len(x) - len(y)) <= 2 and (i2 - i1) <= 2:
            continue  # a typo or OCR error inside one or two words
        return f"word change: {' '.join(wf[i1:i2]) or '(none)'} -> {' '.join(ws[j1:j2]) or '(none)'}"
    return ""


def _fuzzy_one(nf: str, nt: str, start: int, fuzzy_min: float, fmt: str) -> tuple[int, int, float] | None:
    """One fragment by today's per-fragment fuzzy rule (similarity, meaning tokens, spelling-level word edits only),
    in nt from offset start on."""
    if len(nt) - start < len(nf) // 2:
        return None
    al = fuzz.partial_ratio_alignment(nf, nt[start:])
    if al is None or al.score < fuzzy_min:
        return None
    a, b = start + al.dest_start, start + al.dest_end
    if _covers(nf, _window(nt, a, b), fmt) or _word_edits(nf, nt[max(0, a - 24) : b + 24]):
        return None
    return a, b, al.score


def _cut_has_negation(t1: str, b: int, t2: str, c: int, same: bool) -> bool:
    """The text left out at a cut between a fragment ending at b (in t1) and the next starting at c (in t2)."""
    if same and 0 <= c - b <= MAX_GAP:
        return bool(NEGATIONS.search(t1[b:c]))
    return bool(NEGATIONS.search(t1[b : b + NEG_CONTEXT] + " " + t2[max(0, c - NEG_CONTEXT) : c]))


def _across_pages(doc: Document, frags: list[str], fuzzy_min: float, fmt: str, max_page_span: int = MAX_PAGE_SPAN) -> QuoteMatch | None:
    """An elided quote whose fragments sit on different pages of one PDF (a purchases table on one page, an inventory
    table on another; D-HC-18). Each fragment is located as on a single page (normalised, else today's fuzzy rule;
    every meaning token in place), the fragments in document order (page, then position), a negation near any cut
    fails. Reported as normalised or fuzzy, never exact, with each part's page, so the verifier reads every page.
    None if the fragments cannot be placed in order on at least two pages, or lie more than max_page_span pages apart (D-HC-23)."""
    segs = [s for s in doc.segments if s.page is not None and s.text.strip()]
    if len(frags) < 2 or len(segs) < 2:
        return None
    texts = [norm(s.text) for s in segs]
    placed, j, off, fuzzy_sims = [], 0, 0, []  # placed: (segment index, start, end)
    for f in frags:
        nf = norm(f)
        hit = None
        for k in range(j, len(segs)):
            i, _ = _find_valid(texts[k], nf, off if k == j else 0, fmt)
            if i >= 0:
                hit = (k, i, i + len(nf))
                break
        if hit is None:
            for k in range(j, len(segs)):
                fz = _fuzzy_one(nf, texts[k], off if k == j else 0, fuzzy_min, fmt)
                if fz:
                    hit = (k, fz[0], fz[1])
                    fuzzy_sims.append(fz[2])
                    break
        if hit is None:
            return None
        placed.append(hit)
        j, off = hit[0], hit[2]
    if len({k for k, _, _ in placed}) < 2:
        return None  # one page: the single-page search decides, unchanged
    pages = [int(segs[k].page or 0) for k, _, _ in placed]
    if max(pages) - min(pages) > max_page_span:
        return None  # too far apart to be one passage (D-HC-23)
    for (k1, _a, b), (k2, c, _d) in zip(placed, placed[1:]):
        if _cut_has_negation(texts[k1], b, texts[k2], c, k1 == k2):
            return QuoteMatch("elision drops a negation", segs[k1].locator, segs[k1].page, note="the text left out contains a negation")
    parts: list[tuple[str, int, int]] = []
    for k, a, b in placed:
        if parts and parts[-1][0] == segs[k].locator:
            parts[-1] = (parts[-1][0], parts[-1][1], b)
        else:
            parts.append((segs[k].locator, a, b))
    locs = [p[0] for p in parts]
    note = f"fragments on different pages ({', '.join(locs)})"
    first = parts[0]
    return QuoteMatch(
        "fuzzy" if fuzzy_sims else "normalised",
        "; ".join(locs),
        segs[placed[0][0]].page,
        min(fuzzy_sims) if fuzzy_sims else 100.0,
        first[1],
        first[2],
        note,
        True,
        parts,
    )


def find_quote(doc: Document, quote: str, fuzzy_min: float = 90.0, number_format: str = "en", max_page_span: int = MAX_PAGE_SPAN) -> QuoteMatch:
    """The quote's place in the document. An elided quote not found on any single page may be located across pages
    (_across_pages); a single page that states the passage with a different meaning ("meaning differs") decides, and is never
    replaced by a join of fragments from other pages (D-HC-23)."""
    if not doc.segments or not any(s.text.strip() for s in doc.segments):
        return QuoteMatch("no text")
    if doc.kind == "xls":  # the number guard reads cell values only (D-RS-XLS-01b 1a)
        sheets = xls_sheets(doc)
        doc = Document([Segment(xls_mask(s.text, sheets), s.locator, s.page) for s in doc.segments], doc.kind, doc.warnings)
        quote = xls_mask(quote, sheets)
    frags = _fragments(quote)
    thin = _thin(frags)
    if thin:
        return QuoteMatch("too thin", note=thin)
    best = _find_on_one_segment(doc, frags, fuzzy_min, number_format)
    if best.status == "not found" and len(frags) > 1:
        cross = _across_pages(doc, frags, fuzzy_min, number_format, max_page_span)
        if cross is not None:
            return cross
    return best


def _find_on_one_segment(doc: Document, frags: list[str], fuzzy_min: float, number_format: str) -> QuoteMatch:
    elided = len(frags) > 1
    best = QuoteMatch("not found")
    for seg in doc.segments:
        hit, why, far = _in_order(seg.text, frags, lambda x: x, number_format)
        if hit:
            return QuoteMatch("exact", seg.locator, seg.page, 100.0, *hit, note=far, elided=elided)
        if why == "NEG":
            return QuoteMatch("elision drops a negation", seg.locator, seg.page, note="the text left out contains a negation")
        nt = norm(seg.text)
        hit, why2, far = _in_order(nt, frags, norm, number_format)
        if hit:
            if best.status != "normalised":
                best = QuoteMatch("normalised", seg.locator, seg.page, 100.0, *hit, note=far, elided=elided)
            continue
        if why2 == "NEG":
            return QuoteMatch("elision drops a negation", seg.locator, seg.page, note="the text left out contains a negation")
        if best.status == "normalised":
            continue
        if (why or why2) and best.status == "not found":
            best = QuoteMatch("meaning differs", seg.locator, seg.page, note=why or why2)
        sims, spans, miss = [], [], ""
        for f in frags:
            nf = norm(f)
            al = fuzz.partial_ratio_alignment(nf, nt)
            assert al is not None  # None only under a score cutoff, and none is given
            sims.append(al.score)
            spans.append((al.dest_start, al.dest_end))
            miss = miss or _covers(nf, _window(nt, al.dest_start, al.dest_end), number_format)
        if any(
            NEGATIONS.search(nt[a[1] : b[0]] if 0 <= b[0] - a[1] <= MAX_GAP else nt[a[1] : a[1] + NEG_CONTEXT] + " " + nt[max(0, b[0] - NEG_CONTEXT) : b[0]])
            for a, b in zip(spans, spans[1:])
        ):
            continue
        sim = min(sims)
        word_diff = ""
        for f, (a0, a1) in zip(frags, spans):
            # pad the aligned span so a word cut at its edge ("icing" for "servicing") is whole again
            word_diff = word_diff or _word_edits(norm(f), nt[max(0, a0 - 24) : a1 + 24])
        if word_diff and not miss:
            miss = word_diff
        if sim < fuzzy_min:
            continue
        if miss:
            if best.status in ("not found", "meaning differs"):
                best = QuoteMatch("meaning differs", seg.locator, seg.page, sim, spans[0][0], spans[-1][1], f"{miss} is not in the aligned passage")
            continue
        if sim > best.similarity or best.status in ("not found", "meaning differs"):
            best = QuoteMatch("fuzzy", seg.locator, seg.page, sim, spans[0][0], spans[-1][1], elided=elided)
    return best


# --- values in the quote -------------------------------------------------------------------------------------------
DECLARED_SCALES = ("none", "percent->fraction", "fraction->percent", "as-written", "thousands", "millions", "billions")


@dataclass
class ValueMatch:
    """Whether each reported value is written in the quote, directly or at a declared scale."""

    status: str  # direct | scaled | missing
    missing: list[float]
    matched: dict = field(default_factory=dict)


def written_values(quote: str, scale: str, number_format: str = "en") -> list[tuple[float, str]]:
    """(value, as written) for every number in the quote that the declared scale fits."""
    if scale not in DECLARED_SCALES:
        raise ValueError(f"unknown scale {scale!r}; declared scales: {DECLARED_SCALES}")
    out = []
    for n in numbers(quote, number_format):
        vals = [n.value] + ([-abs(n.value)] if n.paren else [])
        for v in vals:
            if scale == "none":
                out.append((v, n.text))
            elif scale == "percent->fraction" and n.percent:
                out.append((v / 100, n.text + "%"))
            elif scale == "fraction->percent" and abs(v) <= 1 and not n.percent:
                out.append((v * 100, n.text))
            elif scale in ("thousands", "millions", "billions") and not n.year_like:
                out.append((v * {"thousands": 1e3, "millions": 1e6, "billions": 1e9}[scale], n.text))
            elif scale == "as-written" and n.scale_word is not None and not math.isnan(n.scale_word):
                out.append((v * n.scale_word, n.text))
    for v, txt, counted in words(quote):
        pct = re.search(re.escape(txt) + r"\s*(percent|per cent)", pre(quote).lower()) is not None
        if scale == "none" and counted and not pct:
            out.append((v, txt))
        elif scale == "percent->fraction" and pct:
            out.append((v / 100, txt))
        elif scale == "as-written" and counted and v >= 1000:
            out.append((v, txt))
    return out


def _equal(a: float, b: float) -> bool:
    return a == b or abs(a - b) <= 1e-9 * max(abs(a), abs(b))


def value_in_quote(quote: str, values: list[float], scale: str = "none", number_format: str = "en") -> ValueMatch:
    """Match each value to a number written in the quote at the given scale and number format."""
    cands = written_values(quote, scale, number_format)
    matched, missing = {}, []
    for v in values:
        if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
            missing.append(v)
            continue
        hit = next((w for x, w in cands if _equal(v, x)), None)
        if hit is None:
            missing.append(v)
        else:
            matched[v] = hit
    status = "missing" if missing else ("direct" if scale == "none" else "scaled")
    return ValueMatch(status, missing, matched)


# the number texts of `text` (older interface; no caller in the repo)
def number_tokens(text: str) -> list[str]:
    """The numbers in a text, as written."""
    return [n.text for n in numbers(text)]


# --- legacy Excel (D-RS-XLS-01b) ------------------------------------------------------------------------------------
XLS_ADDR = r"[A-Z]{1,3}[0-9]{1,7}"


def xls_sheets(doc: Document) -> list[str]:
    """The sheet names of an xls Document (its segments' locators, "xls:<name>")."""
    return [s.locator[4:] for s in doc.segments if s.locator.startswith("xls:")]


def _xls_prefix(sheets: list[str]) -> re.Pattern:
    from .extract import xls_sheet

    names = sorted({xls_sheet(n) for n in sheets}, key=len, reverse=True)
    alt = "|".join(re.escape(n) for n in names) or r"(?!)"
    return re.compile(rf"(?<!\S)({alt})!({XLS_ADDR}): ")


def xls_mask(text: str, sheets: list[str]) -> str:
    """Every "<sheet>!<cell>: " prefix of the flattened form (the document's own sheet names) with its digits replaced by '#',
    offsets kept: the number guard then reads cell values only, never a digit of a sheet name or a cell address."""
    return _xls_prefix(sheets).sub(lambda m: re.sub(r"\d", "#", m.group(0)), text)


def xls_cells(doc: Document) -> dict[tuple[str, str], str]:
    """(sheet name, cell) -> the value as the flattened form writes it."""
    from .extract import xls_sheet

    out: dict[tuple[str, str], str] = {}
    for seg in doc.segments:
        if not seg.locator.startswith("xls:"):
            continue
        name = seg.locator[4:]
        pre = xls_sheet(name) + "!"
        for line in seg.text.split("\n"):
            m = re.match(rf"({XLS_ADDR}): (.*)\Z", line[len(pre) :]) if line.startswith(pre) else None
            if m:
                out[(name, m.group(1))] = m.group(2)
    return out


def xls_quote_problems(doc: Document, quote: str, values: list[str]) -> list[str]:
    """The xls cell check of the ingest's gate (D-RS-XLS-01b 1c). Every "<sheet>!<cell>: value" pair the quote names must be a
    cell of the document with exactly that whole value (after norm), and no text may precede the first pair (a cell's tail);
    each given value (the row's value, low, high) must equal a numeric cell among the quoted pairs that sits under a quantity
    header (QTY_HEADERS; D-RS-XLS-01d), exactly for a whole number. A quote with no pair is
    plain cell text: it is located as any quote, but cannot carry a value."""
    from .extract import xls_sheet

    sheets = xls_sheets(doc)
    by_render = {xls_sheet(n): n for n in sheets}
    cells = xls_cells(doc)
    ms = list(_xls_prefix(sheets).finditer(quote))
    problems, nums = [], []
    if ms and quote[: ms[0].start()].strip():
        problems.append(f"the quote begins inside a cell ({quote[: ms[0].start()].strip()[:40]!r} before the first cell address)")
    for i, m in enumerate(ms):
        sheet, addr = by_render[m.group(1)], m.group(2)
        val = quote[m.end() : ms[i + 1].start() if i + 1 < len(ms) else len(quote)].strip()
        have = cells.get((sheet, addr))
        if have is None:
            problems.append(f"{m.group(1)}!{addr} is not a cell of the capture")
            continue
        if norm(val) != norm(have):
            problems.append(f"{m.group(1)}!{addr}: the quote has {val!r}, the cell is {have!r} (a cell must be quoted whole)")
            continue
        try:
            nums.append((f"{m.group(1)}!{addr}", float(have), _under_quantity_header(cells, sheet, addr)))
        except ValueError:
            pass
    for v in values:
        if not str(v).strip():
            continue
        hit = [(ref, x, q) for ref, x, q in nums if _same(float(v), x)]
        if not hit:
            problems.append(f"the value {v} is not a numeric cell of the quoted range ({[f'{r}: {x:g}' for r, x, _ in nums] or 'no numeric cell quoted'})")
        elif not any(q for _, _, q in hit):
            problems.append(f"the value {v} matches {', '.join(r for r, _, _ in hit)}, which is not under a quantity header ({' / '.join(QTY_HEADERS)})")
    return problems


QTY_HEADERS = ("数量", "数目", "台数", "台套数", "采购数量", "quantity", "qty")


def _same(v: float, x: float) -> bool:
    """Exact when either is a whole number (10.0000000001 is not the cell 10); else within 1e-9 (D-RS-XLS-01d)."""
    if float(v).is_integer() or float(x).is_integer():
        return v == x
    return math.isclose(v, x, rel_tol=0.0, abs_tol=1e-9)


def _col_row(addr: str) -> tuple[str, int]:
    m = re.fullmatch(r"([A-Z]{1,3})([0-9]{1,7})", addr)
    assert m
    return m.group(1), int(m.group(2))


def _under_quantity_header(cells: dict[tuple[str, str], str], sheet: str, addr: str) -> bool:
    """A cell above (sheet, addr) in its column whose text names a quantity (QTY_HEADERS; a leading * ignored)."""
    col, row = _col_row(addr)
    for (sh, a), text in cells.items():
        if sh != sheet:
            continue
        c, r = _col_row(a)
        t = re.sub(r"^[\s*]+", "", text).casefold()
        if c == col and r < row and any(h in t for h in QTY_HEADERS):
            return True
    return False
