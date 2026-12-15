"""`replacement_cost`: lost H100e x a price path, a lower bound, per draw (SPEC_v1 section 3a; decisions
D-RS-B2-01 to D-RS-B2-03 in analysis_plan/decisions.yaml).

What it measures. The dollars it would take, at market prices with no shock premium, to make good the compute a shock removes:
- basis "rent" (the grid's line): lost IN-USE H100e in a quarter (h100e line `in_use`) x the price of one H100e for that quarter
  (the rental-equivalent price of an H100e-hour x hours in the quarter). A flow: quarters add up to a year
  (`replacement_cost_year`). A rented H100e-hour is a powered, running hour, so it replaces compute in use; a chip that would have
  sat idle needs no rent, and in_use never exceeds installed, which keeps the line a lower bound (D-RS-B2-01).
- basis "buy" (a reported variant, never added to "rent"): lost INSTALLED H100e (line `installed`) x the purchase price of one H100e
  of new capacity, applied ONCE, to the loss at the horizon (or to the cumulative lost additions), never to each quarter: buying the
  missing capacity once; summing it over quarters would count the same chips again.
Which path prices which capacity (`price_side`): China's capacity inside China (sources domestic, licensed, smuggled, compliant,
stockpile) takes the China-market path; the `rented_abroad` source is a rental outside China and takes the West path.
Lower bound because: the price is the cheapest broad route open to the side (marketplace/neocloud tiers and the cheapest chip per
H100e for the West; China-market server rents for China), it carries no premium from the shock itself (a cut that removes supply
raises the price of what is left), and it leaves out the output lost while the capacity is missing.

Inputs. The price rows are params_econ/replacement_cost.csv (block replacement_cost), generated from evidence/tables/derivations.csv
like every params file; never edited by hand. Anchors: repl.rent.<side>.<YYYY>H<1|2> (USD per H100e-hour, 2024H1-2027H2),
repl.buy.<side>.<YYYY> (USD per H100e, 2024-2027), repl.decline_yr (the yearly fall of both prices after 2027Q4), repl.hours_q.
A quarter takes its half-year's (rent) or year's (buy) anchor; after 2027Q4 the 2027H2 / 2027 anchor falls by repl.decline_yr a year,
compounded by quarter; before 2024Q1 there is no price and the function refuses.

Draws. `draw_prices(n, seed)` draws the rows with the model's own sampler (model.core.sample, family "pert": PERT with its mode at
the central where it is off the midpoint, uniform at the midpoint), with every anchor of one (side, basis) tied to that group's anchor
(D-RS-B2-02: one price level per draw and group, so a draw with dear 2026 rents also has dear 2027 rents; the two sides and the two
bases are drawn independently). A shared draw table (these rows drawn once into draw_parameters.parquet with `tied_rows()`), or
its rows for the draws in hand, can be passed instead as `P`.

Usage:
    P = draw_prices(10_000, seed=1)                              # or the shared draw table: columns named by param
    usd = replacement_cost(lost_h100e, "2027Q2", "china", P)    # lost_h100e: baseline - shocked, one value per draw
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PARAMS = ROOT / "params_econ" / "replacement_cost.csv"
GRADES = ROOT / "evidence" / "tables" / "parameter_grades.csv"
SIDES = ("china", "west")
BASES = ("rent", "buy")
FIRST = (2024, 1)  # the first quarter with a price
LAST = (2027, 4)  # the last quarter inside the evidence; later quarters extrapolate with repl.decline_yr
GROUP_ANCHOR = {"rent": "2026H2", "buy": "2026"}  # the tie anchor of each (side, basis) group: its best-evidenced period
QUARTER = re.compile(r"^(\d{4})\s*-?\s*Q([1-4])$", re.IGNORECASE)
GRADE_ORDER = {"A": 0, "B": 1, "C": 2, "D": 3, "none": 4}


def parse_quarter(q: str) -> tuple[int, int]:
    """'2026Q3' (or '2026-Q3') -> (2026, 3)."""
    m = QUARTER.match(str(q).strip())
    if not m:
        raise ValueError(f"not a calendar quarter: {q!r} (expected e.g. '2026Q3')")
    return int(m.group(1)), int(m.group(2))


CHINA_SOURCES = ("domestic", "licensed", "smuggled", "compliant", "stockpile")


def price_side(side: str, source: str = "") -> str:
    """The price path for a side's lost H100e of one source (D-RS-B2-01): China's `rented_abroad` capacity is replaced at West
    rents; every other China source, and the West, at its own side's prices. Blank source = the side's total."""
    if side not in SIDES:
        raise ValueError(f"side must be one of {SIDES}, not {side!r}")
    if side == "china" and source == "rented_abroad":
        return "west"
    if source and source != "rented_abroad" and (side == "west" or source not in CHINA_SOURCES):
        raise ValueError(f"unknown h100e source {source!r} for side {side!r}")
    return side


def _check(side: str, basis: str) -> None:
    if side not in SIDES:
        raise ValueError(f"side must be one of {SIDES}, not {side!r}")
    if basis not in BASES:
        raise ValueError(f"basis must be one of {BASES}, not {basis!r}")


def anchor(quarter: str, side: str, basis: str = "rent") -> tuple[str, int]:
    """(the param row whose price the quarter takes, quarters past 2027Q4 to extrapolate over; 0 inside the evidence)."""
    _check(side, basis)
    y, q = parse_quarter(quarter)
    if (y, q) < FIRST:
        raise ValueError(f"{quarter}: no price before {FIRST[0]}Q{FIRST[1]} (the evidence starts in 2024)")
    past = max(0, (y - LAST[0]) * 4 + q - LAST[1])
    if past:
        y, q = LAST
    period = f"{y}H{1 if q <= 2 else 2}" if basis == "rent" else str(y)
    return f"repl.{basis}.{side}.{period}", past


@lru_cache(maxsize=4)
def load_table(path: str | Path = PARAMS) -> pd.DataFrame:
    """The price rows as the model's sampler reads them (strings, indexed by param)."""
    from model.core import load_params

    t = load_params([Path(path).parent])
    return t[t.block == "replacement_cost"]


def tied_rows(table: pd.DataFrame | None = None) -> dict[str, str]:
    """{row: anchor} for model.core.sample's `tied`: every anchor of a (side, basis) group takes its group anchor's quantile."""
    table = load_table() if table is None else table
    out = {}
    for name in table.index:
        m = re.match(r"^repl\.(rent|buy)\.(china|west)\.(\w+)$", name)
        if m:
            a = f"repl.{m.group(1)}.{m.group(2)}.{GROUP_ANCHOR[m.group(1)]}"
            if name != a:
                out[name] = a
    return out


def draw_prices(n: int, seed: int, table: pd.DataFrame | None = None) -> dict[str, np.ndarray]:
    """n draws of every price row ({param: array}), with the model's sampler and the ties above."""
    from model.core import sample

    table = load_table() if table is None else table
    names, X = sample(table, n, seed, dist="pert", tied=tied_rows(table))
    return {k: X[:, j] for j, k in enumerate(names)}


def _value(P: Mapping | pd.DataFrame | None, name: str, n: int, table: pd.DataFrame) -> np.ndarray:
    """The row's draws from P, or its fixed central when it has no range (the sampler draws only ranged rows)."""
    if P is not None and name in P:
        v = np.asarray(P[name], dtype=float)
        if v.shape != (n,):
            raise ValueError(f"{name}: {v.shape[0] if v.ndim else 1} draws, expected {n}")
        return v
    if name not in table.index:
        raise KeyError(f"{name} is not a replacement_cost row")
    lo, hi = table.loc[name, "value_low"], table.loc[name, "value_high"]
    if lo != hi and P is not None:
        raise KeyError(f"{name} has a range but is not in the draws given")
    return np.full(n, float(table.loc[name, "value_central"]))


def price_per_h100e(quarter: str, side: str, P: Mapping | pd.DataFrame | None, n: int, basis: str = "rent", table: pd.DataFrame | None = None) -> np.ndarray:
    """USD per H100e per draw: rent = USD per H100e for the whole quarter (hourly price x hours in a quarter); buy = USD per H100e
    of new capacity. P None: every row at its central (a check value, not a draw)."""
    table = load_table() if table is None else table
    if P is None:
        P = {k: np.full(n, float(table.loc[k, "value_central"])) for k in table.index if table.loc[k, "value_central"] != ""}
    name, past = anchor(quarter, side, basis)
    price = _value(P, name, n, table)
    if basis == "rent":
        price = price * _value(P, "repl.hours_q", n, table)
    if past:
        price = price * (1.0 - _value(P, "repl.decline_yr", n, table)) ** (past / 4.0)
    return price


def replacement_cost(
    lost_h100e_per_draw,
    quarter: str,
    side: str,
    P: Mapping | pd.DataFrame | None = None,
    *,
    basis: str = "rent",
    seed: int | None = None,
    table: pd.DataFrame | None = None,
) -> np.ndarray:
    """USD per draw: lost H100e (baseline - shocked, one value per draw, any sign: a gain gives a negative cost) x the price of one
    H100e in `quarter` on `side` ("china" | "west"). basis "rent" (the grid line; quarters add to a year) or "buy" (a variant).
    P: the drawn price rows ({param: array} or a DataFrame with those columns, aligned with the lost draws). Without P, prices are
    drawn here with `seed` (draw_prices), which must then be given."""
    lost = np.asarray(lost_h100e_per_draw, dtype=float)
    if lost.ndim != 1:
        raise ValueError("lost_h100e_per_draw must be one value per draw (a 1-d array)")
    n = lost.shape[0]
    if P is None:
        if seed is None:
            raise ValueError("give the drawn prices P (A0's draw table) or a seed to draw them here")
        P = draw_prices(n, seed, table)
    if not np.isfinite(lost).all():
        raise ValueError("lost_h100e_per_draw has a non-finite value")
    return lost * price_per_h100e(quarter, side, P, n, basis, table)


def replacement_cost_year(
    lost_by_quarter: Mapping[str, np.ndarray],
    year: int,
    side: str,
    P: Mapping | pd.DataFrame | None = None,
    *,
    seed: int | None = None,
    table: pd.DataFrame | None = None,
) -> np.ndarray:
    """The grid's yearly usd cell (basis rent): the sum over the year's four quarters of replacement_cost. lost_by_quarter maps each
    quarter label to its per-draw lost H100e; all four quarters of `year` must be there (a missing quarter is not a zero)."""
    qs = [f"{year}Q{i}" for i in range(1, 5)]
    keyed = {parse_quarter(k): v for k, v in lost_by_quarter.items()}
    missing = [q for q in qs if parse_quarter(q) not in keyed]
    if missing:
        raise ValueError(f"lost H100e missing for {missing}")
    n = len(np.asarray(keyed[parse_quarter(qs[0])]))
    if P is None:
        if seed is None:
            raise ValueError("give the drawn prices P (A0's draw table) or a seed to draw them here")
        P = draw_prices(n, seed, table)
    parts = [replacement_cost(keyed[parse_quarter(q)], q, side, P, basis="rent", table=table) for q in qs]
    return np.sum(parts, axis=0)


def grade(quarter: str, side: str, basis: str = "rent", grades_path: str | Path = GRADES) -> str:
    """The evidence grade of the weakest price row the cell reads (its anchor, plus repl.decline_yr after 2027Q4); the grid's
    `grade` column takes the weaker of this and the h100e input's own grade."""
    g = pd.read_csv(grades_path, dtype=str, keep_default_na=False).set_index("param_id")["grade"]
    name, past = anchor(quarter, side, basis)
    rows = [name] + (["repl.decline_yr"] if past else []) + (["repl.hours_q"] if basis == "rent" else [])
    return max((g[r] for r in rows), key=lambda x: GRADE_ORDER.get(x, 4))
