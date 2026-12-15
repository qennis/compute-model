"""One magnet pool per country (DECISIONS end-use rule B; S4 design A step 7).

The country's own magnet makers lose g = 1 - prod over el in {Dy, Tb, Gd} of (1 - sh_el), sh_el the shortfall share of the element's
magnet use (rc.enduse.re_<el>.<c>.re_magnets after rationing; no k: a magnet maker short of the element makes fewer magnets). The
pool's shortfall is (1 - imports_supply) x g + imports_supply x import_share x short_magnet, the second term being the imported
magnets' shortfall as a share of all the country's magnets. The pool is rationed over the country's magnet applications
(rc.enduse.<magnet>.<c>.mag_*, Roskill 2019) with Roskill's "other NdFeB" spread pro rata x rc.enduse.magnet.all.other_alloc, and
an application's output falls by min(1, rc.k.magnet x its shortfall share). Each magnet is priced once: the elements' magnet share
reaches industries only through the pool, never with the element's own k.
"""
from __future__ import annotations

import numpy as np

from .stockout import F

ELEMENTS = ("re_dy", "re_tb", "re_gd")


def maker_loss(short_elements: dict[str, np.ndarray], like: np.ndarray) -> np.ndarray:
    """g = 1 - prod(1 - sh_el) over the elements present."""
    keep = np.ones_like(like, dtype=F)
    for sh in short_elements.values():
        keep = keep * (1 - np.clip(sh, 0, 1))
    return (1 - keep).astype(F)


def pool(P, cty: str, short_elements: dict[str, np.ndarray], short_imported: np.ndarray) -> np.ndarray:
    """The pool's shortfall share (draws x weeks). short_imported is the magnet input's shortfall as a share of the country's whole
    magnet supply, i.e. imports_supply x import_share x the shortfall share of the Chinese imports (the stock-out step run with
    china_share = import_share x imports_supply gives exactly that)."""
    name = f"rc.imports_supply.magnet.{cty.lower()}"
    IS = np.asarray(P[name] if name in P else 1.0, dtype=F).reshape(-1, 1)
    g = maker_loss(short_elements, short_imported)
    return np.clip((1 - IS) * g + short_imported, 0, 1).astype(F)
