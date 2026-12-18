"""Numbers as they appear in caption / footnote text, and their alignment between an old and a new version of a paragraph.

A 'number group' is a value with its printed range, e.g. "1.8 (0.4-5.4)", "$0.3-6.0bn", "45.5x", "513M", "<0.1", "24-25%".
Not counted: years (1990-2040 standing alone), quarter labels (2027Q3), section / law numbers (Sec. 10321, No. 58, H.R. 11244,
1758A), footnote ids (A3.2), dates (9 Dec 2026), hashes and run ids (bb59b233, grid-2026...), paths."""

from __future__ import annotations

import difflib
import re

VAL = r"[<>~≈]?\$?\d+(?:,\d{3})*(?:\.\d+)?(?:\s?(?:bn|M|k|x|%|pp))?"
GROUP = re.compile(
    rf"(?<![\w./\-#])(?:{VAL})(?:\s?[-–]\s?(?:{VAL}))?(?:\s?\((?:5th-95th percentile also |range |5th-95th )?(?:{VAL})(?:\s?[-–]\s?(?:{VAL}))?\))?(?![\w/])"
)
MONTHS = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*"
SKIP_BEFORE = re.compile(r"(?:Sec\.|Secs\.|No\.|Nos\.|H\.R\.|§|sha256|seq|para\.|p\.|pp\.|Table|line|lines|row|rows|step|seed|seeds|FY)\s?$", re.I)
FIRST = re.compile(r"[\d.,]+")


def is_skippable(text: str, m: re.Match) -> bool:
    g = m.group(0)
    s, e = m.start(), m.end()
    before = text[max(0, s - 12) : s]
    after = text[e : e + 12]
    core = FIRST.search(g).group(0).replace(",", "")
    if SKIP_BEFORE.search(before):
        return True
    if re.match(r"\s?" + MONTHS, after) or re.search(MONTHS + r"\s$", before):  # 9 Dec 2026, Dec 2026
        return True
    if re.match(r"Q[1-4]", after):  # 2027Q3
        return True
    try:
        v = float(core)
    except ValueError:
        return True
    if g == core and "." not in core and 1990 <= v <= 2040:  # a bare year
        return True
    if g == core and re.match(r"\d{5,}$", core) and "," not in g:  # long ids (10321, sha prefixes)
        return True
    if re.fullmatch(r"20\d\d\s?[-–]\s?(?:20)?\d\d", g):  # year spans (2027-30, 2023-2026)
        return True
    if g in ("5-95%", "5-95", "5th-95th"):  # the percentile label itself
        return True
    return False


def groups(text: str):
    """[(group string, start, end)] in reading order."""
    return [(m.group(0), m.start(), m.end()) for m in GROUP.finditer(text) if not is_skippable(text, m)]


def central(g: str) -> float | None:
    """The first value of a group (its central, or the low end of a bare range) as a float; '<0.1' -> 0.1."""
    m = FIRST.search(g)
    try:
        return float(m.group(0).replace(",", "").rstrip("."))
    except (AttributeError, ValueError):
        return None


def skeleton(text: str):
    """Word tokens with every number group replaced by '#'."""
    out, last = [], 0
    for g, s, e in groups(text):
        out += re.findall(r"\S+", text[last:s])
        out.append("#")
        last = e
    out += re.findall(r"\S+", text[last:])
    return [re.sub(r"\d", "0", t) for t in out]


def context(text: str, s: int, e: int, width: int = 70) -> str:
    a = text.rfind(". ", 0, s)
    a = max(a + 2 if a >= 0 else 0, s - width)
    return text[a : min(len(text), e + 25)].replace("\n", " ")


def align(old: str, new: str):
    """Pairs (old group or None, new group or None) of a paragraph, aligned on the surrounding words."""
    og, ng = groups(old), groups(new)
    os_, ns_ = skeleton(old), skeleton(new)
    oi = [i for i, t in enumerate(os_) if t == "#"]
    ni = [i for i, t in enumerate(ns_) if t == "#"]
    opos = {tok: k for k, tok in enumerate(oi)}
    npos = {tok: k for k, tok in enumerate(ni)}
    sm = difflib.SequenceMatcher(a=os_, b=ns_, autojunk=False)
    pairs, used_o, used_n = [], set(), set()
    for tag, a0, a1, b0, b1 in sm.get_opcodes():
        oo = [opos[i] for i in range(a0, a1) if i in opos]
        nn = [npos[i] for i in range(b0, b1) if i in npos]
        if tag == "equal" or (tag == "replace" and len(oo) == len(nn)):
            for x, y in zip(oo, nn):
                pairs.append((og[x], ng[y]))
                used_o.add(x)
                used_n.add(y)
        elif tag == "replace":
            for x, y in zip(oo, nn):  # unequal counts: pair in order, the rest unpaired
                pairs.append((og[x], ng[y]))
                used_o.add(x)
                used_n.add(y)
    for x in range(len(og)):
        if x not in used_o:
            pairs.append((og[x], None))
    for y in range(len(ng)):
        if y not in used_n:
            pairs.append((None, ng[y]))
    pairs.sort(key=lambda p: (p[0][1] if p[0] else 10**9, p[1][1] if p[1] else 10**9))
    return pairs


CAP_ID = re.compile(r"^(A\d+[a-z]?)\. ")
FN_ID = re.compile(r"^(A\d+[a-z]?\.\d+[a-z]?)\s")
# packs3: footnotes also start with 'A5/A6/A16.1 ', 'A10 (keys only). ' and 'rental_leaky (' (each its own paragraph)
FN_ID2 = re.compile(r"^(A\d+[a-z]?(?:/A\d+[a-z]?)+\.\d+[a-z]?|A\d+[a-z]? \(keys only\)|rental_leaky)[\s.]")


def paragraphs(text: str, kind: str, raw: bool = False):
    """{id: paragraph} of a captions.txt (kind 'cap') or footnotes.txt (kind 'fn'); continuation lines stay with their id.
    raw=True (packs3): footnote ids also as FN_ID2, and the paragraph is the file's text verbatim (blank lines inside kept, trailing
    blank lines dropped), so it can be found in the file as it stands."""
    out, cur = {}, None
    rx = CAP_ID if kind == "cap" else FN_ID
    for ln in text.splitlines():
        m = rx.match(ln) or (FN_ID2.match(ln) if raw and kind == "fn" else None)
        if m:
            cur = m.group(1)
            out[cur] = ln
        elif cur and ln.strip():
            out[cur] += "\n" + ln
        elif cur and raw and kind == "fn":
            out[cur] += "\n"
        elif not ln.strip() and kind == "cap":
            cur = None
    if raw:
        out = {k: v.rstrip("\n") for k, v in out.items()}
    return out
