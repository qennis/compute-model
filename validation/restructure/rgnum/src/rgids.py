"""The rgnum scripts' run-identity wording, derived from artfig/src/packenv.py (the one place for the run identity; PILZ-MERGE
prep, 18 Dec 2026). Defaults reproduce the 9 Dec pack's text (build bb59b233, grid outputs / checkout 57576bbe, run
grid-20261209-bb59b233). Besides packenv's MATCH_* variables, two rgnum-only ones:

  MATCH_RGNUM_OUT   the rgnum chain's output dir (chain.sh OUT; qa3/*.py write there)   default <data_dir>/rgnum_<BUILD>
  MATCH_GRID_NOTE   what the grid run contains, printed after the run id                default cov239 + CUTSTART + LAGFIX-06
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "artfig/src"))
import packenv  # noqa: E402,F401
from packenv import BUILD, GRID_COMMIT, GRID_RUN, OLD_BUILD, QEXPORT, data_dir  # noqa: E402,F401

OLD = BUILD == OLD_BUILD  # the 9 Dec build: old-only provenance sentences are kept verbatim
AT = GRID_COMMIT or BUILD  # the checkout the code was run / counted at (9 Dec: 57576bbe)
GRID_NOTE = os.environ.get("MATCH_GRID_NOTE") or "cov239 + CUTSTART + LAGFIX-06"
RGNUM_OUT = Path(os.environ.get("MATCH_RGNUM_OUT") or data_dir() / f"rgnum_{BUILD}")


def model_checkout(build: str | None = None) -> str:
    """'model code <b> (checkout <c>)' (the rgnum files' wording), or 'model code <b>' when no grid-output commit is known."""
    b = build or BUILD
    c = GRID_COMMIT if b == BUILD else (packenv.OLD_GRID_COMMIT if b == OLD_BUILD else None)
    return f"model code {b} (checkout {c})" if c else f"model code {b}"


def tilde(p) -> str:
    """A path as printed in the pack: the home directory as ~."""
    p, h = str(p), str(Path.home())
    return "~" + p[len(h) :] if p == h or p.startswith(h + "/") else p


QX = tilde(QEXPORT)  # '~/match_data/qexport/grid-20261209-bb59b233' by default


def stock_tag() -> str:
    """The stock definition as a delay unit states it: 'frontier-usable installed' under the 9 Dec (stock_def fu) export,
    else the full definition (stockdef.py; follows the export's manifest, MATCH_STOCK_DEF forces it)."""
    import stockdef  # noqa: PLC0415  (artfig/src, on the path above)

    return f"{stockdef.HEADLINE_SHORT} installed" if stockdef.HEADLINE_DEF == "fu" else stockdef.HEADLINE_LABEL
