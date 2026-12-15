"""Restate a quote as the capture's own text where it differs from it only in whitespace.

Many quotes of tables were copied from a rendering that ran the cells together ("Year ended December 31 (in FTE)201920202021Customer
Support5,953 ..."), and some join passages with " | " or carry the copier's notes in square brackets ("[2023]"). The text the quote
was read from has the same characters with spaces between the cells, so evkit's locator (which forgives no changed number) cannot
place it. `restate` finds each fragment of the quote (split at ellipses and " | ", square-bracketed notes left out) in the capture's
text by comparing the two with every whitespace character removed (after NFKC normalisation and case folding), and returns the
capture's own text of each fragment, joined by " ... ". A fragment is found only if every other character, digits included, is
the same and in the same order: nothing but whitespace can differ, so no number, word or sign changes. A fragment that is not found
makes the whole restatement fail (None), and the row is left for a person to read.
"""

from __future__ import annotations

import bisect
import re
import unicodedata

ELLIPSIS = re.compile(r"\s*(?:\.\.\.|…|\[\.\.\.\]|\[…\])\s*")
NOTE = re.compile(r"\[[^\]]{0,80}\]")
BAR = re.compile(r"\s+\|\s+")


def squeeze(text: str) -> tuple[str, list[int]]:
    """(the text NFKC-normalised, case-folded and without whitespace or zero-width characters (U+200B and the like, which SEC
    filings put in table cells), the index in `text` of each of its characters)."""
    out, idx = [], []
    for i, ch in enumerate(text):
        for c in unicodedata.normalize("NFKC", ch).casefold():
            if not c.isspace() and unicodedata.category(c) != "Cf":  # whitespace and zero-width characters
                out.append(c)
                idx.append(i)
    return "".join(out), idx


def fragments(quote: str) -> list[str]:
    """A quote's fragments: split at ellipses and bars, editorial notes removed, whitespace collapsed."""
    q = quote.strip().strip('"').strip()
    parts = [p for e in ELLIPSIS.split(q) for p in BAR.split(e)]
    strip = " ;,'\"‘’“”"
    return [re.sub(r"\s+", " ", NOTE.sub(" ", p)).strip(strip) for p in parts if NOTE.sub("", p).strip(strip)]


def locate(fragment: str, text: str, sq: tuple[str, list[int]] | None = None, start: int = 0) -> tuple[int, int] | None:
    """(start, end) in `text` of the fragment, ignoring whitespace only; the first match at or after `start`."""
    s, idx = sq or squeeze(text)
    f = squeeze(fragment)[0]
    if not f:
        return None
    lo = bisect.bisect_left(idx, start)
    j = s.find(f, lo)
    if j < 0:
        return None
    return idx[j], idx[j + len(f) - 1] + 1


def restate(quote: str, text: str, contiguous: int = 0, sq: tuple[str, list[int]] | None = None) -> str | None:
    """The quote as the text's own words (fragments joined by ' ... '), or None if a fragment differs in more than whitespace.
    With `contiguous` > 0, the text's whole passage from the first fragment to the last, if they are in order and the passage is
    at most that many characters long (for a quote whose elisions are too short for the locator, or leave out a negation)."""
    sq = sq or squeeze(text)
    spans = []
    start = 0
    for f in fragments(quote):
        hit = locate(f, text, sq, start if contiguous else 0)
        if hit is None:
            return None
        spans.append(hit)
        start = hit[1]
    if not spans:
        return None
    if contiguous:
        a, b = spans[0][0], spans[-1][1]
        return clean(text[a:b]) if b - a <= contiguous else None
    return " ... ".join(clean(text[a:b]) for a, b in spans)


def clean(s: str) -> str:
    """A passage of the text as a quote: zero-width characters left out, each run of whitespace one space."""
    return re.sub(r"\s+", " ", "".join(ch for ch in s if unicodedata.category(ch) != "Cf")).strip()
