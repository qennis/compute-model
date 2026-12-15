"""The dollar step's parameter draws (S4 design A).

draw(table, n, seed) draws every ranged row with model.core.sample under configs/toy.yaml's sampling arguments (the same families,
one stream per row keyed by its name, so the draws are common random numbers across cases and adding a row leaves the others alone),
with the step's own ties added to the config's: each .loo_<episode> twin takes its row's quantile, and the three US telecom
optical-module rows (one judgement split by gross output) move together.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from model.core import ranged, sample, sampling_args

ROOT = Path(__file__).resolve().parents[2]
TOY = ROOT / "configs" / "toy.yaml"
LOO = re.compile(r"^(?P<row>.+)\.loo_rb\d$")
TELECOM = ("rc.enduse.optics_module.us.io_517110", "rc.enduse.optics_module.us.io_517210", "rc.enduse.optics_module.us.io_517a00")


@lru_cache(maxsize=1)
def toy_cfg() -> dict:
    return yaml.safe_load(TOY.read_text())


def ties(table: pd.DataFrame) -> dict[str, str]:
    """{row: anchor} of the step: .loo twins to their rows; the second and third US telecom rows to the first."""
    out = {}
    for name in table.index:
        m = LOO.match(name)
        if m and m["row"] in table.index:
            out[name] = m["row"]
    if all(t in table.index for t in TELECOM):
        out |= {TELECOM[1]: TELECOM[0], TELECOM[2]: TELECOM[0]}
    return out


@dataclass
class Draws:
    """n draws of every numeric row: ranged rows as columns of X, fixed rows as scalars. P[name] -> array (n,)."""
    names: list[str]
    X: np.ndarray
    fixed: dict[str, float]
    n: int
    centrals: dict[str, float] = field(default_factory=dict)     # every numeric row's central (row lists, renormalisation)
    notes: dict[str, str] = field(default_factory=dict)

    def __post_init__(self):
        self.col = {k: j for j, k in enumerate(self.names)}

    def __contains__(self, name: str) -> bool:
        return name in self.col or name in self.fixed

    def __getitem__(self, name: str) -> np.ndarray:
        if name in self.col:
            return self.X[:, self.col[name]]
        return np.full(self.n, self.fixed[name])

    def get(self, name: str, default: float | None = None) -> np.ndarray:
        if name in self:
            return self[name]
        if default is None:
            raise KeyError(name)
        return np.full(self.n, float(default))

    def rows(self, start: int, stop: int) -> Draws:
        return Draws(self.names, self.X[start:stop], self.fixed, stop - start, self.centrals, self.notes)

    def starting(self, prefix: str) -> list[str]:
        """The rows whose name starts with prefix, in table order."""
        return [k for k in self.centrals if k.startswith(prefix)]

    def ranged(self, name: str) -> bool:
        return name in self.col


def draw(table: pd.DataFrame, n: int = 1000, seed: int = 1, cfg: dict | None = None) -> Draws:
    cfg = toy_cfg() if cfg is None else cfg
    dist, common, triangular, split, tied, uniform, floor = sampling_args(cfg)
    tied = {**(tied or {}), **ties(table)}
    names, X = sample(table, n, seed, dist=dist, common=common, triangular=triangular, split=split, tied=tied, uniform=uniform,
                      cut_floor=floor)
    r = set(ranged(table))
    cen = _centrals(table)
    fixed = {k: v for k, v in cen.items() if k not in r}
    return Draws(list(names), X, fixed, n, cen, dict(table.note.items()))


def _centrals(table: pd.DataFrame) -> dict[str, float]:
    out = {}
    for name, v in table.value_central.items():
        try:
            out[name] = float(v)
        except ValueError:
            continue
    return out


def swap(P: Draws, mapping: dict[str, str]) -> Draws:
    """A copy of P in which each row `target` reads the draws of `source` ({target: source}; e.g. a .loo twin for its row)."""
    X = P.X.copy()
    fixed = dict(P.fixed)
    names = list(P.names)
    extra = []
    for target, source in mapping.items():
        v = P[source]
        if target in P.col:
            X[:, P.col[target]] = v
        elif P.ranged(source):
            extra.append((target, v))
        else:
            fixed[target] = P.fixed[source]
    if extra:
        X = np.column_stack([X] + [v for _, v in extra])
        names += [t for t, _ in extra]
    cen = dict(P.centrals) | {t: P.centrals[s] for t, s in mapping.items() if s in P.centrals}
    return Draws(names, X, fixed, P.n, cen, P.notes)


def fix(P: Draws, values: dict[str, float]) -> Draws:
    """A copy of P with each named row held at a value in every draw (rows not in P are added)."""
    X = P.X.copy()
    fixed = dict(P.fixed)
    for name, v in values.items():
        if name in P.col:
            X[:, P.col[name]] = v
        else:
            fixed[name] = float(v)
    return Draws(list(P.names), X, fixed, P.n, dict(P.centrals) | {k: float(v) for k, v in values.items() if k not in P.centrals},
                 P.notes)


def scale(P: Draws, pattern: str, f, lo: float = -np.inf, hi: float = np.inf) -> Draws:
    """A copy of P with every row matching the fnmatch pattern set to clip(f(value), lo, hi) (the invariant tests)."""
    import fnmatch
    X = P.X.copy()
    fixed = dict(P.fixed)
    for name in list(P.centrals):
        if fnmatch.fnmatchcase(name, pattern):
            if name in P.col:
                X[:, P.col[name]] = np.clip(f(X[:, P.col[name]]), lo, hi)
            elif name in fixed:
                fixed[name] = float(np.clip(f(np.float64(fixed[name])), lo, hi))
    return Draws(list(P.names), X, fixed, P.n, P.centrals, P.notes)


def central(table: pd.DataFrame) -> Draws:
    """One draw at every row's central value (hand checks and the tests)."""
    cen = _centrals(table)
    return Draws([], np.empty((1, 0)), dict(cen), 1, cen, dict(table.note.items()))
