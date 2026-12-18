"""artfig2's door to the pack's run identity (artfig/src/packenv.py) and its one headline stock definition (artfig/src/stockdef.py),
PILZ-MERGE prep 18 Dec 2026. The artfig2 scripts import these two through here, so the path handling lives in one place.

artfig/src is APPENDED to sys.path: artfig2/src's own artstyle.py and fill_a2.py (same names as artfig/src's) stay first.
"""

from __future__ import annotations

import sys
from pathlib import Path

_ARTFIG = Path(__file__).resolve().parents[2] / "artfig" / "src"
if str(_ARTFIG) not in sys.path:
    sys.path.append(str(_ARTFIG))
import packenv  # noqa: E402
import stockdef  # noqa: E402

BUILD, GRID_RUN, NDAA_TEXT = packenv.BUILD, packenv.GRID_RUN, packenv.NDAA_TEXT
dated, build_words, with_tail = packenv.dated, packenv.build_words, packenv.with_tail


def stock_def(qexport=None) -> str:
    """The headline stock definition ('all' or 'fu'): the given export's (its manifest), else the pack's (stockdef.HEADLINE_DEF)."""
    return stockdef.headline_def(Path(qexport).expanduser()) if qexport else stockdef.HEADLINE_DEF


def stock_words(fu: str = "{short} installed compute", other: str = "{label}", qexport=None) -> str:
    """The stock-basis words of a caption, unit or footnote. Under a frontier-usable (fu) export the template `fu` (the 9 Dec wording,
    e.g. '{short} installed compute' = 'frontier-usable installed compute'); under any other definition the template `other`, by
    default stockdef's label, which states the definition ('installed AI chips (H100-equivalents), all cluster sizes'). Both templates
    take {short}, {label} and {unit} (stockdef.SHORT / label / UNIT of that definition)."""
    d = stock_def(qexport)
    label = stockdef.HEADLINE_LABEL if d == stockdef.HEADLINE_DEF else stockdef.LABELS[d]
    return (fu if d == "fu" else other).format(short=stockdef.SHORT[d], label=label, unit=stockdef.UNIT[d])
