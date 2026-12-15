"""D-RS-VER-06: a guard over the residual false-PASS classes of review round 4 (FB-VER4-02 / -03 / -05), post-freeze items.

The verifier's readings are not changed. This test re-runs the value reading over every in-force row the verifier currently
passes and fails if any row's PASS rests only on a residual reading:
(a) a non-hyphen dash read as a range or a dropped sign;
(b) a shared or bare reading of the first number of '<X> <connector> <Y> <scale>' where the scale is MM / SI-prefixed, or X is the
    larger end (and too small at x1), or a change verb precedes;
(c) a number word that does not directly modify a unit, percent or counted noun, or a period noun read as a fraction.
The reviewer's synthetic probes are positive controls: the detector must flag each one.
"""

from __future__ import annotations

import re

import pytest

from pipeline.evidence.verify import CHANGE_VERB, CLAUSE_END, FRACTION_LEAD, quote_readings, value_reading

SAME = lambda x, v: x == v or abs(x - v) <= 1e-9 * max(abs(x), abs(v))  # noqa: E731
OTHER_DASH = re.compile("[–—]")

# ---- (b) a pair whose first number's scale is ambiguous ---------------------------------------------------------------------
_NUM = r"\d[\d,]*(?:\.\d+)?"
_SCALE_WORD = (
    r"thousand|million|billion|trillion|mln|mn|bn|tn|mio|miljoen(?:en)?|miljard(?:en)?|mrd|millionen|"
    r"milliarde?n?|milliards?|millions|billions|thousands|lakhs?|crores?|bln"
)
PAIR = re.compile(
    r"(?<![\w.,])(?P<x>" + _NUM + r")(?P<conn>\s*(?:to|~|and|or)\s*|\s*,\s*|\s*[-‐‑‒−–—]\s*)"
    r"[$€£¥]?(?P<y>" + _NUM + r")(?P<s>\s?(?:(?P<mm>MM)|(?P<si>[kMGTP](?:Wh|W|Hz|J|t|g))|(?P<w>" + _SCALE_WORD + r"))\b|(?P<suf>k|K|M|bn|B)(?![A-Za-z]))",
    re.I,
)
SCALES = {
    "thousand": 1e3,
    "thousands": 1e3,
    "million": 1e6,
    "millions": 1e6,
    "mln": 1e6,
    "mn": 1e6,
    "mio": 1e6,
    "miljoen": 1e6,
    "miljoenen": 1e6,
    "millionen": 1e6,
    "billion": 1e9,
    "billions": 1e9,
    "bn": 1e9,
    "bln": 1e9,
    "miljard": 1e9,
    "miljarden": 1e9,
    "mrd": 1e9,
    "milliard": 1e9,
    "milliards": 1e9,
    "milliarde": 1e9,
    "milliarden": 1e9,
    "trillion": 1e12,
    "tn": 1e12,
    "lakh": 1e5,
    "lakhs": 1e5,
    "crore": 1e7,
    "crores": 1e7,
    "k": 1e3,
    "m": 1e6,
    "b": 1e9,
}


def _f(t: str) -> float:
    return float(t.replace(",", ""))


UNIT_SI = re.compile(r"(?<![A-Za-z])([kMGTP]?)(Wh|W|Hz|J|t|g)(?![A-Za-z])")
SI = {"": 1.0, "k": 1e3, "M": 1e6, "G": 1e9, "T": 1e12, "P": 1e15}


def suspect_pair_tokens(quote: str, unit: str = "") -> set[str]:
    """The first numbers X (as written) of pairs whose shared scale is a residual case (D-RS-VER-06 3b). A pair whose scale
    is the row's own unit scale is not ambiguous: sharing it and reading X at x1 give the same value ('grew from 116 to 122
    GW' for a row in GW; '3 to 5 billion' for a row in USD billion)."""
    from pipeline.evidence.verify import unit_scale

    su = unit_scale(unit)
    out = set()
    for m in PAIR.finditer(quote):
        x, y = _f(m.group("x")), _f(m.group("y"))
        si = m.group("si") or ""
        if m.group("mm") == "MM" or (si[:1] in tuple("kMGTP") and si[1:] in ("Wh", "W", "Hz", "J", "t", "g")):
            um = UNIT_SI.search(str(unit or ""))
            if not (si and um and um.group(2) == si[1:] and SI[si[0]] == SI[um.group(1)]):
                out.add(m.group("x"))
            continue
        s = (m.group("w") or m.group("suf") or "").lower()
        scale = SCALES.get(s, 1.0)
        if scale == su:
            continue
        if x >= y and x < y * scale / 1000:
            out.add(m.group("x"))
            continue
        if CHANGE_VERB.search(quote[: m.start()]):
            out.add(m.group("x"))
    return out


# ---- (c) number words ---------------------------------------------------------------------------------------------------------
FUNCTION = {
    "can",
    "could",
    "must",
    "would",
    "should",
    "will",
    "may",
    "might",
    "shall",
    "is",
    "was",
    "are",
    "were",
    "be",
    "been",
    "has",
    "have",
    "had",
    "does",
    "do",
    "did",
    "that",
    "who",
    "whom",
    "which",
    "whose",
    "where",
    "when",
    "if",
    "than",
    "as",
    "for",
    "from",
    "with",
    "per",
    "ago",
    "later",
    "earlier",
    "ended",
    "ending",
    "after",
    "before",
    "but",
    "not",
}
ONE_BEFORE = re.compile(r"\b(?:no|any|some|every|each|the|this|that|which|such|number|phase|on\s+the)\s+$", re.I)
PERIOD = {"quarter", "quarters", "half", "halves", "year", "years", "month", "months", "week", "weeks", "day", "days"}
DETERMINERS = {"the", "its", "their", "our", "these", "those", "his", "her", "all"}
WORDNUM = re.compile(
    r"^(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|"
    r"sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|"
    r"thousand|million|billion|\d[\d.,]*)$"
)


def _word_ok(raw: str, low: str, a: int, b: int, txt: str) -> bool:
    """Whether the number-word occurrence low[a:b] (txt) directly modifies a unit, percent or counted noun (D-RS-VER-06 3c)."""
    from pipeline.evkit.locate import NOT_A_COUNT

    if re.search(r"fold\b", txt):
        return True  # a multiplier is its own unit
    rest = low[b:]
    toks = re.findall(r"[a-zÀ-ɏ%]+|\d[\d.,]*|-", rest[:120])
    if re.search(r"\b(?:quarters?|half|halves|thirds?|fourths?|fifths?|tenths?)\b", txt):
        # a fraction counts only with 'of' and a non-period, non-year word after it, or as one end of a range of two
        # fractions ('between half and three-quarters', 'half to two-thirds'); a period noun otherwise is a period
        if re.match(r"\s*(?:and|to|or|-)\s*(?:(?:one|two|three|a)[\s-])?(?:quarters?|half|thirds?)\b", rest) or re.search(
            r"\b(?:(?:one|two|three|a)[\s-])?(?:quarters?|half|thirds?)\s*(?:and|to|or|-)\s*$", low[:a]
        ):
            return True
        if FRACTION_LEAD.search(low[:a]) and CLAUSE_END.match(rest):
            return True  # D-RS-VR-01 3b / 3e: 'by only about a fifth,', 'to less than one third'

        k = 0
        while k < len(toks) and toks[k] == "-":
            k += 1
        if k < len(toks) and toks[k] == "of":
            k += 1
            while k < len(toks) and toks[k] in DETERMINERS:
                k += 1
            nxt = toks[k] if k < len(toks) else ""
            return bool(nxt) and nxt not in PERIOD and not re.fullmatch(r"(?:19|20)\d{2}|\d[\d.,]*", nxt) and nxt != "fy"
        return False
    single_one = txt.strip() == "one"
    if single_one:
        if ONE_BEFORE.search(low[:a]) or (rest[:1] == "-"):
            return False
        word_raw = raw[a:b] if raw[a:b].lower() == low[a:b] else ""
        nxt_raw = re.match(r"\s+(\S+)", raw[b:]) if word_raw else None
        if word_raw[:1].isupper() and nxt_raw and nxt_raw.group(1)[:1].isupper() and not nxt_raw.group(1).isupper():
            return False  # 'One Belt One Road': a name
    k = 0
    # a word range 'three to five years' reads through to the noun after its second end
    if len(toks) >= 2 and toks[0] in ("to", "-", "and", "or") and WORDNUM.match(toks[1]):
        k = 2
    if k < len(toks) and toks[k] == "-":
        if single_one:
            return False  # 'one-stop', 'one-off'
        k += 1
    nxt = toks[k] if k < len(toks) else ""
    if not nxt:
        return False
    if nxt == "of" and not single_one:
        k += 1
        while k < len(toks) and toks[k] in DETERMINERS:
            k += 1
        nxt = toks[k] if k < len(toks) else ""
        return bool(nxt) and nxt not in NOT_A_COUNT and nxt not in FUNCTION
    return nxt not in NOT_A_COUNT and nxt not in FUNCTION and nxt != "%" or nxt in ("percent", "%")


def _word_reading_ok(quote: str, txt: str) -> bool:
    from pipeline.evkit.locate import pre

    low = pre(quote).lower()
    raw = pre(quote)
    for m in re.finditer(r"(?<![\w-])" + re.escape(txt) + r"(?![\w])", low):
        if _word_ok(raw, low, m.start(), m.end(), txt):
            return True
    return False


# ---- the detector -------------------------------------------------------------------------------------------------------------
def residual_hits(quote: str, vs: list[float], unit: str) -> list[str]:
    """The residual classes a PASS of (quote, vs, unit) rests on (D-RS-VER-06 3): [] when the PASS stands without them."""
    if not value_reading(quote, vs, unit):
        return []
    hits = []
    if OTHER_DASH.search(quote) and not value_reading(OTHER_DASH.sub("-", quote), vs, unit):
        hits.append("a: non-hyphen dash read as a range / sign dropped")
    cands = quote_readings(quote, unit)
    bad_x = suspect_pair_tokens(quote, unit)
    for v in vs:
        sup = [how for x, how in cands if SAME(x, v)]
        if not sup:
            continue  # a midpoint / band: its ends are checked as values

        def clean(how: str) -> bool:
            m = re.match(r"'(.+?)%?'(?: \(words\))? ", how)
            tok = m.group(1) if m else ""
            if "(words)" in how:
                return _word_reading_ok(quote, tok)
            return tok not in bad_x

        if not any(clean(h) for h in sup):
            kinds = {"c: number word" if "(words)" in h else "b: shared / ambiguous scale" for h in sup}
            hits += sorted(kinds - set(hits))
    return hits


# ---- positive controls: the review's round-4 probes (each must be flagged) ----------------------------------------------------
PROBES = [
    # FB-VER4-03
    ("3 to 5 MM", [3], "x"),
    ("3-5 MM", [3], "x"),
    ("3 to 5 GW", [3], "MW"),
    ("3-5 GW", [3], "MW"),
    ("3–5GW", [3], "MW"),
    ("between 3 and 5 GW", [3], "MW"),
    ("5 to 3 billion", [5], "USD"),
    ("fell from 5 to 3 billion", [5], "USD"),
    ("10 to 9.5 million", [10], "x"),
    ("3 to 3 billion", [3], "USD"),
    ("rose from 3 to 5 billion", [3e9], "USD"),
    # FB-VER4-05
    ("one can argue", [1], "x"),
    ("one must note", [1], "x"),
    ("one would expect growth", [1], "x"),
    ("One is tempted", [1], "x"),
    ("one that ships", [1], "x"),
    ("one who knows", [1], "x"),
    ("number one supplier", [1], "x"),
    ("Phase one begins", [1], "x"),
    ("one-stop shop", [1], "x"),
    ("One Belt One Road", [1], "x"),
    ("half a year", [0.5], "x"),
    ("for the half ended 30 June", [0.5], "x"),
    ("fiscal half ended June", [0.5], "x"),
    ("2H 2025 half results", [0.5], "x"),
    ("half-life", [0.5], "x"),
    ("a third party", [1 / 3], "x"),
    ("a third-party supplier", [1 / 3], "x"),
    ("one quarter later", [0.25], "x"),
    ("in one quarter", [0.25], "x"),
    ("three quarters ago", [0.75], "x"),
    ("over the past three quarters", [0.75], "x"),
]

# FB-VER4-02, closed by D-RS-VR-01 1 (an en / em dash follows the hyphen's rule): each probe must now FAIL the value reading
CLOSED = [
    ("Operating income 12.3 –5.2 8.1", [5.2], "USD"),
    ("12.3 —5.2 8.1", [5.2], "USD"),
    ("2025 –5%", [0.05], "fraction"),
    ("Q1 5.2 –12.3", [8.75, 5.2, 12.3], "x"),
]

# readings that must NOT be flagged (the detector is not a blanket refusal)
NEGATIVES = [
    ("so these chips use 1.13M (780k–1.50M) units", [1130000, 780000, 1500000], "B300e"),
    ("5–10", [10], "x"),
    ("between 290,000 and 1.6 million", [290000, 1.6e6], "x"),
    ("agreements grew from 116 to 122 GW", [122, 116], "GW"),
    ("rose from 3 to 5 billion", [3, 5], "USD billion"),
    ("3 to 5 billion", [3e9], "USD"),
    ("$3 billion", [3e9], "USD"),
    ("the 950DT contains four HBM stacks", [4], "HBM stacks per package"),
    ("in three to five years", [4, 3, 5], "year"),
    ("eenmalig negen vergunningen", [9], "licence applications"),
    ("risen more than tenfold", [10], "dimensionless"),
    ("only two of the listed entities were Malaysian companies", [2], "companies"),
    ("two reticle-limited dies", [2], "dies"),
    ("half of its revenue", [0.5], "share"),
    # D-RS-VR-01 3b / 3e: a fraction at a clause end after a lead word
    ("cuts it by only about a fifth, because", [0.2], "fraction"),
    ("whittled that down to less than one third", [0.33], "share"),
    ("of which between half and three-quarters are imported", [0.625, 0.5, 0.75], "share"),
    ("one supplier", [1], "x"),
    ("module life of one year cycle", [1], "year"),
]


@pytest.mark.parametrize("quote,vs,unit", PROBES)
def test_detector_flags_each_fable_probe(quote, vs, unit):
    assert value_reading(quote, vs, unit), "the probe no longer passes: the residual is closed; drop it from PROBES"
    assert residual_hits(quote, vs, unit), (quote, vs, unit)


@pytest.mark.parametrize("quote,vs,unit", CLOSED)
def test_closed_probes_now_fail(quote, vs, unit):
    assert value_reading(quote, vs, unit) == "", (quote, vs, unit)


@pytest.mark.parametrize("quote,vs,unit", NEGATIVES)
def test_detector_leaves_sound_readings(quote, vs, unit):
    assert value_reading(quote, vs, unit), (quote, vs, unit)
    assert residual_hits(quote, vs, unit) == [], (quote, vs, unit)


def test_no_in_force_pass_rests_on_a_residual_reading():
    from pipeline.evidence.inforce import status_in_force, steps
    from pipeline.evidence.verify import _vals, load_evidence, load_results

    E = load_evidence()
    st = status_in_force(E, load_results())
    sup = steps(E)
    checked, hits = 0, []
    for r in E.itertuples():
        if st.get(r.evidence_id) != "verified" or sup.get(r.evidence_id):
            continue
        vs = _vals(r._asdict())
        if not vs or not value_reading(r.quote or "", vs, r.unit_text or ""):
            continue
        checked += 1
        h = residual_hits(r.quote or "", vs, r.unit_text or "")
        if h:
            hits.append((r.evidence_id, h, (r.quote or "")[:120]))
    assert checked > 500
    assert not hits, hits
