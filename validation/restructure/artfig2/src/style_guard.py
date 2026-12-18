"""Internal ids that must not reach a reader (PILZ-MERGE prep, 18 Dec 2026): library entry / combo / key names (retal_*, realloc_*,
ndaa_fy27*, match_*, *_tc / *_tcf, stock_def) and the word "draft" (any case), in the pack's captions and rendered figure text.

Matches are whole identifiers: 'retal_' etc. must start an identifier (not preceded by a letter, digit or '_'), '_tc' must end one
('retal_tc', 'x+retal_tcf'; not 'foo_tcx'), 'draft' is a whole word start ('Draft', 'draft-', 'drafted'; not 'redraft'). A hit inside a
URL (a token with '://' or starting with a domain such as github.com/...) is not counted. Repo paths are counted: a caption that names
library/policies/ndaa_fy27_final.yaml still shows an internal id.

Used by tests/test_pack_style_guard.py and compliance_final.py. No dependencies.
"""

from __future__ import annotations

import html
import re
from pathlib import Path

PATTERNS = {
    "retal_": re.compile(r"(?<![A-Za-z0-9_])retal_\w*"),
    "realloc_": re.compile(r"(?<![A-Za-z0-9_])realloc_\w*"),
    "ndaa_fy27": re.compile(r"(?<![A-Za-z0-9_])ndaa_fy27\w*"),
    "match_": re.compile(r"(?<![A-Za-z0-9_])match_\w+"),
    "_tc": re.compile(r"(?<=[A-Za-z0-9])_tcf?(?![A-Za-z0-9_])"),
    "stock_def": re.compile(r"(?<![A-Za-z0-9_])stock_def(?![A-Za-z0-9_])"),
    "draft": re.compile(r"(?<![A-Za-z0-9_])draft\w*", re.IGNORECASE),
}
_URL = re.compile(r"^[(\[<\"']*(?:[a-z]+://|(?:www\.)?[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|org|net|io|gov|edu)/)", re.IGNORECASE)


def _in_url(text: str, start: int) -> bool:
    """True when the hit at `start` sits in a whitespace-delimited token that is a URL."""
    a = text.rfind(" ", 0, start) + 1
    a = max(a, text.rfind("\n", 0, start) + 1)
    b = len(text)
    for sep in (" ", "\n"):
        j = text.find(sep, start)
        if j != -1:
            b = min(b, j)
    return bool(_URL.match(text[a:b]))


def internal_ids(text: str) -> list[tuple[str, str]]:
    """(rule, matched text) for every internal id in `text` outside URLs."""
    hits = []
    for rule, rx in PATTERNS.items():
        for m in rx.finditer(text):
            if not _in_url(text, m.start()):
                hits.append((rule, m.group(0)))
    return hits


def svg_texts(svg: Path) -> list[str]:
    """Every text a matplotlib SVG draws (title, subtitle, labels, ticks, source line): matplotlib writes each as an XML comment
    before its glyph group."""
    return [html.unescape(t) for t in re.findall(r"<!-- (.*?) -->", svg.read_text(), flags=re.DOTALL)]


def pack_texts(pack: Path) -> dict[str, list[str]]:
    """The reader-facing strings of a pack dir: each caption block of captions*.txt (blank-line separated) and each figure's text from
    figures/*.svg (top level only: figures/_v1 etc. are superseded copies). Footnotes are not included (see the test's docstring)."""
    out: dict[str, list[str]] = {}
    for f in sorted(pack.glob("captions*.txt")):
        out[f.name] = [b for b in f.read_text().split("\n\n") if b.strip()]
    for f in sorted((pack / "figures").glob("*.svg")):
        out[f"figures/{f.name}"] = svg_texts(f)
    return out


def scan(pack: Path) -> list[tuple[str, str, str, str]]:
    """(source, rule, match, context) for every internal id in a pack dir's captions and figure text."""
    hits = []
    for src, texts in pack_texts(Path(pack)).items():
        for t in texts:
            for rule, m in internal_ids(t):
                i = t.find(m)
                hits.append((src, rule, m, t[max(0, i - 50) : i + len(m) + 30].replace("\n", " ")))
    return hits
