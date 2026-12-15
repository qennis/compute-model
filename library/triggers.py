"""The trigger evaluator (SPEC_v1 section 1, `triggers`; D-RS-A2-04): which paired entries fire on which draws.

A trigger is {entry, when, at_q?, u?} on the triggering entry (library/schema.py checks its form):
    when: always              fires on every draw
    when: "p=<row|number>"    fires on draw d where u[d] < p[d] (strict, as the model's own events: phase2.series' info["fold"] is
                              p["fold.u"] < p["fold.prob"]); u names a uniform params row. A literal p of 0 or 1 needs no u (never /
                              always); any other p needs u (an event without its uniform cannot be drawn per draw).
    at_q: <row or a+b>        the quarter the paired entry starts, per draw (a sum of rows, as china's `val`; a sourced literal)
p must lie in [0, 1] on every draw (a literal or a row outside it is refused, D-RS-INT-03).

at_q on a chain (D-RS-INT-03): NOT cumulative. A trigger's at_q is measured on the same clock as the triggering policy's cut
(quarters since the run's cut start), never added to the parent's at_q; a trigger without at_q leaves the paired entry on its own
timing (at_q None), whatever its parent's. Diamonds (a -> b -> d and a -> c -> d): expand returns d once, its mask the OR of its
paths' masks; where both paths fire on a draw, d starts at the earlier of their at_q (a paired shock starts once). Paths that give d
an at_q on one branch and its own timing on another are refused (no entry does this).
Rows are read from `P`: a mapping row -> per-draw array (e.g. draws.read(...)'s DataFrame, or one built from it). A caller whose
model derives rows before reading them (model.core.derived: fold.prob and fold.q under fold_ceiling / fold_timing) passes the
derived values in P; the evaluator never derives.

Triggers chain: an entry's triggered entries' own triggers are evaluated too (expand), each firing only where every trigger on its
path fired. A cycle is an error. The pairing itself (how a module combines an entry with what it triggers) belongs to the module:
the months model runs the triggered retaliation beside the policy (phase2.run_pairs' pairs); econ.west_econ sums the paired state's
per-draw loss (D438-z9a).

API:
    fires(trigger, P, n=None) -> bool array (n,)
    at_q(trigger, P, n=None) -> float array (n,) or None
    expand(lib, entry_id, P, n=None) -> [Fired(entry, mask, at_q, path)]    the entry itself first (mask all True), then its triggers
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .loader import Library, unwrap
from .schema import NUMERIC_STR


@dataclass
class Fired:
    """One entry in a draw-wise combination: where it fires, when it starts, and the chain that led to it."""

    entry: str
    mask: np.ndarray  # (n,) bool: the draws on which this entry is in the combination
    at_q: np.ndarray | None  # (n,) float: the quarter it starts, where a trigger gives one (None: the entry's own timing)
    path: tuple  # the chain of entries that led here, the entry last


def _n(P, n):
    if n is not None:
        return int(n)
    for v in P.values() if isinstance(P, dict) else (P[c] for c in P.columns):
        return len(np.asarray(v))
    raise ValueError("no draws: pass n")


def _row(P, name: str) -> np.ndarray:
    try:
        return np.asarray(P[name], dtype=float)
    except KeyError:
        raise KeyError(f"trigger reads row {name!r}, not in the draws given") from None


def _expr(P, s, n: int) -> np.ndarray:
    """A value: a sourced literal, a number, a row, or a sum of rows (a+b)."""
    s = unwrap(s)
    if isinstance(s, (int, float)) and not isinstance(s, bool):
        return np.full(n, float(s))
    if isinstance(s, str):
        if NUMERIC_STR.match(s.strip()):
            return np.full(n, float(s))
        return sum((_row(P, a.strip()) for a in s.split("+")), np.zeros(n))
    raise ValueError(f"unsupported trigger value {s!r}")


def fires(trigger: dict, P, n: int | None = None) -> np.ndarray:
    """The draws (bool mask) on which a trigger fires."""
    n = _n(P, n)
    w = trigger.get("when")
    if w == "always":
        return np.ones(n, dtype=bool)
    if not (isinstance(w, str) and w.startswith("p=")):
        raise ValueError(f"trigger when {w!r}: 'always' or 'p=<row or number>'")
    x = w[2:].strip()
    p = _expr(P, x, n)
    if np.any((p < 0) | (p > 1)):
        raise ValueError(f"trigger {trigger}: p outside [0, 1] (min {p.min()}, max {p.max()})")
    if trigger.get("u") is None:
        if NUMERIC_STR.match(x) and float(x) in (0.0, 1.0):
            return np.full(n, float(x) == 1.0)
        raise ValueError(f"trigger {trigger}: p={x} needs a uniform row u to be drawn per draw")
    if len(p) != n:
        raise ValueError(f"trigger {trigger}: p has {len(p)} draws, expected {n}")
    if np.any((p < 0) | (p > 1)):
        raise ValueError(f"trigger {trigger}: p outside [0, 1] on {int(np.sum((p < 0) | (p > 1)))} draws (min {p.min()}, max {p.max()})")
    return _row(P, trigger["u"]) < p


def at_q(trigger: dict, P, n: int | None = None) -> np.ndarray | None:
    """The per-draw start quarter a trigger gives, or None for the entry's own timing."""
    if trigger.get("at_q") is None:
        return None
    return _expr(P, trigger["at_q"], _n(P, n))


def expand(lib: Library, entry_id: str, P=None, n: int | None = None) -> list[Fired]:
    """The entry and every entry its triggers pull in (transitively), each with the draws on which it is in the combination.
    P may be None when every trigger on the chain is `always` (n is then required)."""
    if P is None:
        if n is None:
            raise ValueError("pass P (the draws) or n (only for triggers that are all `always`)")
        P = {}
    n = _n(P, n)
    out: list[Fired] = []

    def walk(eid: str, mask: np.ndarray, q, path: tuple):
        if eid in path:
            raise ValueError(f"trigger cycle {' -> '.join(path + (eid,))}")
        path = path + (eid,)
        out.append(Fired(eid, mask, q, path))
        for t in lib.get(eid).get("triggers") or []:
            if t.get("when") == "always" and t.get("at_q") is None:
                f, tq = np.ones(n, dtype=bool), None
            else:
                f, tq = fires(t, P, n), at_q(t, P, n)
            walk(t["entry"], mask & f, tq, path)

    walk(entry_id, np.ones(n, dtype=bool), None, ())
    return _merge(out)


def _merge(out: list[Fired]) -> list[Fired]:
    """One Fired per entry (diamonds, D-RS-INT-03): mask = OR of the paths' masks; at_q = per draw the earliest at_q among the paths
    firing there (None if every path leaves the entry on its own timing); path = the first path found. Order: first appearance."""
    by: dict[str, list[Fired]] = {}
    for f in out:
        by.setdefault(f.entry, []).append(f)
    merged = []
    for eid, fs in by.items():
        if len(fs) == 1:
            merged.append(fs[0])
            continue
        mask = np.logical_or.reduce([f.mask for f in fs])
        qs = [f.at_q for f in fs]
        if all(q is None for q in qs):
            q = None
        elif any(q is None for q in qs):
            raise ValueError(f"trigger diamond on {eid!r}: one path gives an at_q, another leaves its own timing ({[f.path for f in fs]})")
        else:
            arrs = [np.asarray(f.at_q, dtype=float) for f in fs]
            stack = np.stack([np.where(f.mask, a, np.inf) for f, a in zip(fs, arrs)])
            q = np.min(stack, axis=0)
            q = np.where(np.isfinite(q), q, arrs[0])
        merged.append(Fired(eid, mask, q, fs[0].path))
    return merged
