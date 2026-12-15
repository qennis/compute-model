"""Values at 2025 prices (D295; S4 design A steps 9-12). Amounts are in the table's currency, millions, until to_2025.

Route A (headline): the country's own deflator in national currency, then the 2025 average exchange rate (H.10):
  US (BEA 2017, USD):  x * defl.us
  JP (MIC 2020, JPY):  x * defl.jp / fx2025.jp
  NL, KR, TW (ICIO 2019, USD): x * fx_table.<c> * defl.<c> / fx2025.<c>  (back to national currency first; delta audit D-E4)
defl is rc.price.go_defl for gross output and capital goods, rc.price.va_defl for value added (the VA deflator chain).
Route B (sensitivity): x / fx_table.<c> (USD at the table year's rate; 1 for the US) * rc.price.routeb_us_defl.y<table year>.
No real growth from the table year (a low-side bias, stated).
"""
from __future__ import annotations

import numpy as np

TABLE_YEAR = {"US": 2017, "JP": 2020, "NL": 2019, "KR": 2019, "TW": 2019}
KIND = {"go": "go_defl", "va": "va_defl", "capital": "go_defl"}


def factor(P, cty: str, kind: str, route: str = "A") -> np.ndarray:
    """The multiplier from table-currency millions to USD millions at 2025 prices, by draw."""
    c = cty.lower()
    if route == "A":
        defl = P[f"rc.price.{KIND[kind]}.{c}"]
        if cty == "US":
            return defl
        if cty == "JP":
            return defl / P["rc.price.fx2025.jp"]
        return P[f"rc.price.fx_table.{c}"] * defl / P[f"rc.price.fx2025.{c}"]
    if route == "B":
        fx = 1.0 if cty in ("US", "NL", "KR", "TW") else P[f"rc.price.fx_table.{c}"]   # ICIO is in USD already
        return P[f"rc.price.routeb_us_defl.y{TABLE_YEAR[cty]}"] / fx
    raise ValueError(f"route {route!r}")


def to_2025(x, P, cty: str, kind: str, route: str = "A") -> np.ndarray:
    f = factor(P, cty, kind, route)
    x = np.asarray(x, dtype=np.float64)
    return x * (f.reshape((-1,) + (1,) * (x.ndim - 1)) if x.ndim else f)


def _per_draw(x) -> np.ndarray:
    a = np.asarray(x, dtype=np.float64)
    return a.reshape(-1, 1) if a.ndim == 1 else a


def go_lost(GO, f: np.ndarray) -> np.ndarray:
    """Lost gross output by week: GO_j / 52 x f_j(w) (table currency, millions). GO a number or one value per draw."""
    return (_per_draw(GO) / 52.0) * np.asarray(f, dtype=np.float64)


def va_lost(go: np.ndarray, vago: float) -> np.ndarray:
    return go * vago


def upstream(go: np.ndarray, upva: float) -> np.ndarray:
    """Supplier-chain value added lost (its own line, never added): lost GO x upstream VA per unit of GO."""
    return go * upva


def capital(short: np.ndarray, level) -> np.ndarray:
    """Delayed investment by week: the good's shortfall share x the year's investment in it / 52 (table currency, millions)."""
    return np.asarray(short, dtype=np.float64) * (_per_draw(level) / 52.0)


def toolmakers(revenue_usd: np.ndarray, k: np.ndarray, short: np.ndarray) -> np.ndarray:
    """A toolmaker's lost output by week (USD millions, 2025): revenue / 52 x min(1, k x the tool-parts shortfall it faces)."""
    k = np.asarray(k, dtype=np.float64).reshape(-1, 1)
    return (np.asarray(revenue_usd, dtype=np.float64).reshape(-1, 1) / 52.0) * np.minimum(1.0, k * short)
