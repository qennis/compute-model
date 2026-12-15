"""The results grid (SPEC_v1 section 3): grid/GRID.csv, long format, one row per cell, summarised from per-draw arrays.

Columns (exactly, in this order): COLUMNS. Rules the writer enforces (validate_grid):
  * side in china | west | relative; axis in months | compute_pct | h100e | gw | usd; level in baseline | shocked | diff.
  * months and compute_pct are diffs by construction (level diff). h100e and gw report baseline, shocked and diff: a built cell has
    all three. usd lines are diffs (dollars lost) and are never summed across lines. relative exists for months, compute_pct, h100e.
  * line: LINES[(side, axis)] (China gw: installed_power_derived; usd: USD_LINES, each on its side; relative h100e: <line>_ratio = China / West, <line>_gap = China - West).
  * horizon: q<k> (k = 4, 8, 12, 16, 28 only) or a calendar quarter YYYYQn for months, compute_pct, h100e and gw; a year YYYY for usd.
    q<k> on China months / compute_pct = k quarters after the cut starts (index cut + k); on every level cell (h100e, gw) and the
    West's months = the END of quarter cut + k, one quarter later (D-RS-GRID-36, D-RS-GRID-43 AN-01; grid/README.md, Horizon).
  * status ok | provisional | not_built: never blank. A built cell (ok, provisional) has p05, p50, p95 and mean from its per-draw
    array, a grade A-E, a run_id and a module_sha. A not_built cell is written explicitly, with every number empty, never zero.
  * share_over_1m / share_over_3m: the share of draws above 1 / 3 months (ties within TIE_TOL not counting, model.ties); months
    cells only, empty on every other axis.
  * one row per key (KEY); the combo starts with the entry ('match_s4281+retal_tc+realloc_none').
Differences, ratios and shares are computed per draw, then summarised (add_levels, add_relative).
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable, Sequence
from pathlib import Path

import numpy as np
import pandas as pd

COLUMNS = [
    "entry",
    "combo",
    "side",
    "axis",
    "level",
    "line",
    "country",
    "sector",
    "firm",
    "horizon",
    "p05",
    "p50",
    "p95",
    "mean",
    "share_over_1m",
    "share_over_3m",
    "grade",
    "status",
    "run_id",
    "module_sha",
]
# D-RS-GRID-38: optional trailing columns, required in the build's GRID.csv: does the cell's computation path run through
# a parameter whose CTS-independence status is cts_only_no_primary_found (grid/cts_dep.py)
# D-RS-GRID-42: the share columns dropped; kinds aligned with params; the own-central swing beside the range-type swing
CTS_COLUMNS = [
    "cts_dependent",
    "cts_dependent_params",
    "cts_dependent_kinds",
    "cts_dependent_swing",
    "cts_swing_param",
    "cts_swing_reason",
    "cts_own_central_swing",
    "cts_own_central_param",
    "cts_own_central_reason",
]
# D-RS-GRID-39: the pin probe's swing (largest |high-pin minus low-pin p50| among the cell's tagged params)
CTS_SWING_REASONS = ("", "probe_not_covering_combo", "probe_not_covering_metric", "no_range", "not_dependent", "not_built")
CTS_OWN_REASONS = CTS_SWING_REASONS + ("no_own_central",)
CTS_KIND = re.compile(r"^(cts_only|cts_sets_(low|central|high|interpretation)(\+(central|high|interpretation))*)$")
KEY = ["entry", "combo", "side", "axis", "level", "line", "country", "sector", "firm", "horizon"]
STATS = ["p05", "p50", "p95", "mean", "share_over_1m", "share_over_3m"]
SIDES = ("china", "west", "relative")
AXES = ("months", "compute_pct", "h100e", "gw", "usd")
LEVELS = ("baseline", "shocked", "diff")
STATUSES = ("ok", "provisional", "not_built")
GRADES = ("A", "B", "C", "D", "E")
Q_HORIZONS = (4, 8, 12, 16, 28)
TIE_TOL = 1.0e-9  # configs/toy.yaml model.share_tie_tol

MONTHS_LINES = ("delay_installed", "delay_in_use_trend", "delay_in_use_flat")
H100E_LINES = ("installed", "in_use", "added_q")
# The West core is the per-draw minimum of a power path and a supply path (D-RS-C2-09): both paths, and the share of draws in
# which power binds
WEST_PATH_LINES = ("power_capacity", "supply_capacity")
# the West core's compute: min(installed, power_capacity) per draw and quarter, the powered H100e (D-RS-C2-09; D-RS-GRID-17). `installed`
# is the supply path: chips installed, powered or not
WEST_CORE_LINES = ("powered",)
SHARE_LINES = ("binding_power_share",)
# entry ids the grid accepts before the library has them (validate_grid(library_ids=...)): the C2 chain cuts, until the library
# has chain-cut policies
PROVISIONAL_ENTRIES = frozenset({"chain_cowos30", "chain_cowos60"})
H100E_CHINA_SOURCES = ("domestic", "licensed", "smuggled", "compliant", "stockpile", "rented_abroad")
# SPEC_v1 section 3a: usd line -> (side(s), module, status)
USD_LINES = {
    "replacement_cost": (("china", "west"), "B2", "not_built"),
    "output_va": (("west",), "west_econ", "ok"),
    "gross_output": (("west",), "west_econ", "ok"),
    "supplier_va": (("west",), "west_econ", "ok"),
    "delayed_capex": (("west",), "west_econ", "ok"),
    "firm_loss": (("west",), "west_econ", "ok"),
    "toolmaker_revenue": (("west",), "west_econ + B3", "provisional"),
    "realloc_cost": (("china",), "china_econ", "ok"),
    "fade_loss": (("china",), "china_econ", "ok"),
    "idle_stockpile_cost": (("china",), "B4", "not_built"),
    "export_revenue": (("china",), "B5", "not_built"),
    "downstream_va": (("china",), "B5", "not_built"),
}
LINES: dict[tuple[str, str], tuple[str, ...]] = {
    ("china", "months"): MONTHS_LINES,
    ("west", "months"): MONTHS_LINES,
    ("relative", "months"): MONTHS_LINES,
    ("china", "compute_pct"): ("installed_pct",),
    ("west", "compute_pct"): ("installed_pct",),
    ("relative", "compute_pct"): ("installed_pct",),
    ("china", "h100e"): H100E_LINES + H100E_CHINA_SOURCES,
    ("west", "h100e"): H100E_LINES + WEST_CORE_LINES + WEST_PATH_LINES + SHARE_LINES,
    ("relative", "h100e"): tuple(f"{x}_{k}" for x in H100E_LINES for k in ("ratio", "gap")),
    # China gw is derived (h100e x facility W per H100e, SPEC 3), so its line says so
    ("china", "gw"): ("installed_power_derived",),
    ("west", "gw"): ("installed_power", "power_short"),
    ("china", "usd"): tuple(k for k, v in USD_LINES.items() if "china" in v[0]),
    ("west", "usd"): tuple(k for k, v in USD_LINES.items() if "west" in v[0]),
}
DIFF_ONLY = ("months", "compute_pct", "usd")
THREE_LEVELS = ("h100e", "gw")
Q_RE = re.compile(r"^q\d+$")
CAL_RE = re.compile(r"^\d{4}Q[1-4]$")
YEAR_RE = re.compile(r"^\d{4}$")


def weakest(*grades: str) -> str:
    """The weakest of the grades on a cell's path (A strongest, E weakest)."""
    g = [x for x in grades if x]
    if not (g and all(x in GRADES for x in g)):  # raised, not asserted (python -O; D-RS-RELCLEAN-02)
        raise ValueError(f"grades {grades}")
    return max(g)


def horizon_q(k: int) -> str:
    """A quarter horizon as its grid label (8 -> 'q8')."""
    return f"q{int(k)}"


def summarise(values, months: bool = False, tie_tol: float = TIE_TOL) -> dict:
    """p05, p50, p95, mean (and on a months cell the share of draws over 1 and 3 months) of a per-draw array."""
    v = np.asarray(values, dtype=float).ravel()
    if v.size == 0 or not np.all(np.isfinite(v)):
        raise ValueError(f"a cell needs a non-empty, finite per-draw array (size {v.size}, {int((~np.isfinite(v)).sum())} not finite)")
    q = np.quantile(v, [0.05, 0.5, 0.95])
    out = {"p05": float(q[0]), "p50": float(q[1]), "p95": float(q[2]), "mean": float(v.mean()), "share_over_1m": math.nan, "share_over_3m": math.nan}
    if months:
        out["share_over_1m"] = float(np.mean(v > 1.0 + tie_tol))
        out["share_over_3m"] = float(np.mean(v > 3.0 + tie_tol))
    return out


class GridWriter:
    """Collects grid rows from per-draw arrays. run_id and module_sha are the provenance of every built row; n_draws (optional)
    is checked against every array (the draw index's length, e.g. len(draws.draw_ids()))."""

    def __init__(self, run_id: str, module_sha: str, n_draws: int | None = None, tie_tol: float = TIE_TOL):
        assert run_id and module_sha, "run_id and module_sha are required"
        self.run_id, self.module_sha, self.n_draws, self.tie_tol = run_id, module_sha, n_draws, tie_tol
        self.rows: list[dict] = []

    def _check_n(self, values) -> np.ndarray:
        v = np.asarray(values, dtype=float).ravel()
        if self.n_draws is not None and v.size != self.n_draws:
            raise ValueError(f"per-draw array of {v.size} draws, the index has {self.n_draws}")
        return v

    def add(
        self,
        entry: str,
        combo: str,
        side: str,
        axis: str,
        line: str,
        horizon: str,
        values,
        level: str = "diff",
        grade: str = "",
        status: str = "ok",
        country: str = "",
        sector: str = "",
        firm: str = "",
    ) -> dict:
        """One built cell from its per-draw array."""
        if status not in ("ok", "provisional"):
            raise ValueError("a built cell is ok or provisional; use not_built() for the rest")
        if isinstance(horizon, int):
            horizon = str(horizon) if axis == "usd" else horizon_q(horizon)  # 8 -> 'q8'; a usd year 2027 -> '2027'
        row = dict(
            entry=entry,
            combo=combo,
            side=side,
            axis=axis,
            level=level,
            line=line,
            country=country,
            sector=sector,
            firm=firm,
            horizon=str(horizon),
            **summarise(self._check_n(values), months=axis == "months", tie_tol=self.tie_tol),
            grade=grade,
            status=status,
            run_id=self.run_id,
            module_sha=self.module_sha,
        )
        self.rows.append(row)
        return row

    def add_levels(
        self,
        entry: str,
        combo: str,
        side: str,
        axis: str,
        line: str,
        horizon: str,
        baseline,
        shocked,
        grade: str = "",
        status: str = "ok",
        country: str = "",
        sector: str = "",
        firm: str = "",
    ) -> None:
        """baseline, shocked and diff (shocked - baseline, per draw) of an absolute-level cell (h100e, gw)."""
        b, s = self._check_n(baseline), self._check_n(shocked)
        for level, v in (("baseline", b), ("shocked", s), ("diff", s - b)):
            self.add(entry, combo, side, axis, line, horizon, v, level, grade, status, country, sector, firm)

    def add_share(self, entry: str, combo: str, side: str, axis: str, line: str, horizon: str, baseline, shocked, grade: str = "", status: str = "ok") -> None:
        """A share-of-draws line (binding_power_share): per-draw 0/1 indicators at baseline and shocked. Writes baseline, shocked
        and diff (shocked - baseline per draw) with only `mean` filled (the share; the diff's mean is the change in the share);
        p05, p50, p95 and share_over_* stay empty."""
        assert line in SHARE_LINES, f"{line!r} is not a share line {SHARE_LINES}"
        b, s = self._check_n(baseline), self._check_n(shocked)
        if not (np.isin(b, (0.0, 1.0)).all() and np.isin(s, (0.0, 1.0)).all()):
            raise ValueError("a share line takes per-draw 0/1 indicators")
        if isinstance(horizon, int):
            horizon = horizon_q(horizon)
        for level, v in (("baseline", b), ("shocked", s), ("diff", s - b)):
            self.rows.append(
                dict(
                    entry=entry,
                    combo=combo,
                    side=side,
                    axis=axis,
                    level=level,
                    line=line,
                    country="",
                    sector="",
                    firm="",
                    horizon=str(horizon),
                    p05=math.nan,
                    p50=math.nan,
                    p95=math.nan,
                    mean=float(v.mean()),
                    share_over_1m=math.nan,
                    share_over_3m=math.nan,
                    grade=grade,
                    status=status,
                    run_id=self.run_id,
                    module_sha=self.module_sha,
                )
            )

    def add_relative(self, entry: str, combo: str, axis: str, line: str, horizon: str, china, west, grade: str = "", status: str = "ok") -> None:
        """The relative side, per draw. months: china and west are each side's months array; the cell is china - west.
        compute_pct: china and west are (baseline, shocked) compute; the cell is 100 (1 - (C_china^S / C_china^0) / (C_west^S / C_west^0))
        (model.phase2.REL_COMPUTE's definition). h100e: china and west are (baseline, shocked) H100e; the lines <line>_ratio
        (China / West) and <line>_gap (China - West) at baseline, shocked and diff."""
        if axis == "months":
            self.add(entry, combo, "relative", axis, line, horizon, self._check_n(china) - self._check_n(west), "diff", grade, status)
            return
        (cb, cs), (wb, ws) = ([self._check_n(x) for x in pair] for pair in (china, west))
        if axis == "compute_pct":
            self.add(entry, combo, "relative", axis, line, horizon, 100.0 * (1.0 - (cs / cb) / (ws / wb)), "diff", grade, status)
        elif axis == "h100e":
            self.add_levels(entry, combo, "relative", axis, f"{line}_ratio", horizon, cb / wb, cs / ws, grade, status)
            self.add_levels(entry, combo, "relative", axis, f"{line}_gap", horizon, cb - wb, cs - ws, grade, status)
        else:
            raise ValueError(f"no relative side for axis {axis!r} (months, compute_pct, h100e)")

    def not_built(
        self, entry: str, combo: str, side: str, axis: str, line: str, horizon: str, level: str = "diff", country: str = "", sector: str = "", firm: str = ""
    ) -> dict:
        """An explicit not_built cell: every number empty (never zero)."""
        row = dict(
            entry=entry,
            combo=combo,
            side=side,
            axis=axis,
            level=level,
            line=line,
            country=country,
            sector=sector,
            firm=firm,
            horizon=str(horizon),
            **{k: math.nan for k in STATS},
            grade="",
            status="not_built",
            run_id=self.run_id,
            module_sha="",
        )
        self.rows.append(row)
        return row

    def fill_not_built(
        self,
        entry: str,
        combo: str,
        horizons: Iterable[int | str] = Q_HORIZONS,
        years: Iterable[int] = (),
        sides: Sequence[str] = SIDES,
        axes: Sequence[str] = AXES,
    ) -> int:
        """A not_built row for every catalogue cell (LINES x levels x horizons; usd x years) of this combo with no row yet, at the
        total (blank country, sector, firm). Returns the count added."""
        have = {
            tuple(r[k] for k in ("side", "axis", "level", "line", "horizon"))
            for r in self.rows
            if r["entry"] == entry and r["combo"] == combo and not (r["country"] or r["sector"] or r["firm"])
        }
        added = 0
        for (side, axis), lines in LINES.items():
            if side not in sides or axis not in axes:
                continue
            hs = [str(y) for y in years] if axis == "usd" else [h if isinstance(h, str) else horizon_q(h) for h in horizons]
            levels = LEVELS if axis in THREE_LEVELS else ("diff",)
            for line in lines:
                for h in hs:
                    for level in levels:
                        if (side, axis, level, line, h) not in have:
                            self.not_built(entry, combo, side, axis, line, h, level)
                            added += 1
        return added

    def frame(self) -> pd.DataFrame:
        df = to_frame(self.rows)
        errors = validate_grid(df)
        if errors:
            raise ValueError("grid rows fail validation:\n" + "\n".join(errors[:50]))
        return df

    def write(self, path: str | Path) -> Path:
        return write_grid(self.frame(), path)


def to_frame(rows: list[dict]) -> pd.DataFrame:
    """Rows (dicts) as a grid frame with the grid's columns, non-stat columns as strings."""
    df = pd.DataFrame(rows, columns=COLUMNS)
    for c in COLUMNS:
        if c not in STATS:
            df[c] = df[c].fillna("").astype(str)
    return df


def validate_grid(df: pd.DataFrame, library_ids: Iterable[str] | None = None) -> list[str]:
    """Every rule of the module docstring; [] when the grid is valid. library_ids (optional, e.g. load_library().ids()): every
    entry and every part of a combo is a library id or one of PROVISIONAL_ENTRIES."""
    errs: list[str] = []
    if list(df.columns) not in (COLUMNS, COLUMNS + CTS_COLUMNS):
        return [f"columns {list(df.columns)} != {COLUMNS} (optionally + {CTS_COLUMNS})"]
    if "cts_dependent" in df.columns:
        errs += validate_cts(df)
    if library_ids is not None:
        known = set(library_ids) | PROVISIONAL_ENTRIES
        bad = sorted({x for c in df.combo.astype(str) for x in c.split("+") if x not in known} | set(df.entry.astype(str)) - known)
        if bad:
            errs.append(f"entry ids not in the library (nor provisional {sorted(PROVISIONAL_ENTRIES)}): {bad[:20]}")
    for n, r in enumerate(df.to_dict("records")):
        where = f"row {n} ({r['combo']}|{r['side']}|{r['axis']}|{r['level']}|{r['line']}|{r['horizon']})"
        e = []
        if not r["entry"] or not r["combo"] or r["combo"].split("+")[0] != r["entry"]:
            e.append("combo must start with its entry")
        if r["side"] not in SIDES:
            e.append(f"side {r['side']!r}")
        if r["axis"] not in AXES:
            e.append(f"axis {r['axis']!r}")
        if r["level"] not in LEVELS:
            e.append(f"level {r['level']!r}")
        elif r["axis"] in DIFF_ONLY and r["level"] != "diff":
            e.append(f"{r['axis']} is a diff by construction")
        lines = LINES.get((r["side"], r["axis"]))
        if lines is None:
            e.append(f"no {r['axis']} on side {r['side']}")
        elif r["line"] not in lines:
            e.append(f"line {r['line']!r} not in {lines}")
        h = r["horizon"]
        if r["axis"] == "usd":
            if not YEAR_RE.match(h):
                e.append(f"usd horizon is a year, got {h!r}")
        elif not (Q_RE.match(h) or CAL_RE.match(h)):
            e.append(f"horizon is q<k> or YYYYQn, got {h!r}")
        elif Q_RE.match(h) and int(h[1:]) not in Q_HORIZONS:
            e.append(f"q<k> horizons are {Q_HORIZONS}, got {h!r}")
        if r["axis"] != "usd" and (r["country"] or r["sector"] or r["firm"]):
            e.append("country, sector and firm are usd dimensions")
        st = r["status"]
        nums = [r[k] for k in STATS]
        if st not in STATUSES:
            e.append(f"status {st!r} (never blank)")
        elif st == "not_built":
            if any(not _na(x) for x in nums):
                e.append("a not_built cell has no numbers (empty, never zero)")
            if r["grade"]:
                e.append("a not_built cell has no grade")
        else:
            if r["line"] in SHARE_LINES:
                # a share of draws (each draw 0 or 1; diff -1, 0 or 1): mean is the share and is required; p05, p50, p95 are
                # meaningless and left empty by the writer (add_share); if present they must be quantiles of the 0/1 indicator
                lo = -1.0 if r["level"] == "diff" else 0.0
                if _na(r["mean"]) or not lo <= r["mean"] <= 1.0:
                    e.append(f"a share cell has mean = the share, in [{lo:g}, 1]")
                q = [r[k] for k in ("p05", "p50", "p95")]
                if not (all(_na(x) for x in q) or all(not _na(x) and x in (lo, 0.0, 1.0) for x in q)):
                    e.append("a share cell leaves p05, p50, p95 empty (or gives the 0/1 indicator's quantiles)")
            elif any(_na(r[k]) for k in ("p05", "p50", "p95", "mean")):
                e.append("a built cell has p05, p50, p95, mean")
            if r["axis"] == "months" and any(_na(r[k]) for k in ("share_over_1m", "share_over_3m")):
                e.append("a built months cell has share_over_1m and share_over_3m")
            if r["axis"] != "months" and not all(_na(r[k]) for k in ("share_over_1m", "share_over_3m")):
                e.append("share_over_* are for months cells only")
            if r["grade"] not in GRADES:
                e.append(f"grade {r['grade']!r} not in A-E")
            if not r["run_id"] or not r["module_sha"]:
                e.append("a built cell has run_id and module_sha")
            if not _na(r["p05"]) and not (r["p05"] <= r["p50"] <= r["p95"]):
                e.append("p05 <= p50 <= p95")
        errs += [f"{where}: {x}" for x in e]
    dup = df[df.duplicated(KEY, keep=False)]
    if len(dup):
        errs.append(f"{len(dup)} rows share a key, e.g. {dup.iloc[0][KEY].tolist()}")
    built = df[df.status.isin(["ok", "provisional"]) & df.axis.isin(THREE_LEVELS)]
    if len(built):
        k = [c for c in KEY if c != "level"]
        for key, g in built.groupby(k):
            if set(g.level) != set(LEVELS):
                errs.append(f"{dict(zip(k, key))}: a built {g.iloc[0]['axis']} cell has baseline, shocked and diff (has {sorted(set(g.level))})")
    return errs


def _na(x) -> bool:
    return x is None or (isinstance(x, float) and math.isnan(x)) or x == ""


def validate_cts(df: pd.DataFrame) -> list[str]:
    """The cts_dependent columns (D-RS-GRID-38, -39, -42): cts_dependent a bool; cts_dependent_params non-empty iff true (';'-joined,
    sorted, no blanks); cts_dependent_kinds one kind per param (cts_only or cts_sets_<ends>); not_built cells are not dependent; each
    swing (range-type and own-central) is given with its param (one of the cell's) and no reason, or NA with a reason and no param."""
    errs: list[str] = []
    dep = df["cts_dependent"]
    if not dep.map(lambda x: isinstance(x, (bool, np.bool_))).all():
        return ["cts_dependent must be a bool on every row"]
    dep = dep.astype(bool)
    par = df["cts_dependent_params"].fillna("").astype(str)
    kin = df["cts_dependent_kinds"].fillna("").astype(str)
    nb = df["status"] == "not_built"
    checks = [
        (dep & (par == ""), "a cts_dependent cell names its tagged params"),
        (~dep & (par != ""), "cts_dependent_params is empty when cts_dependent is false"),
        (par.map(lambda x: x != "" and (x.split(";") != sorted(x.split(";")) or "" in x.split(";"))), "cts_dependent_params ';'-joined, sorted"),
        (
            pd.Series([(len(p_.split(";")) != len(k_.split(";"))) if p_ else k_ != "" for p_, k_ in zip(par, kin)], index=df.index),
            "cts_dependent_kinds aligned one to one with cts_dependent_params",
        ),
        (kin.map(lambda x: x != "" and not all(CTS_KIND.match(k) for k in x.split(";"))), "cts_dependent_kinds: cts_only or cts_sets_<ends>"),
        (nb & dep, "a not_built cell is not dependent"),
    ]
    for col, pcol, rcol, codes in (
        ("cts_dependent_swing", "cts_swing_param", "cts_swing_reason", CTS_SWING_REASONS),
        ("cts_own_central_swing", "cts_own_central_param", "cts_own_central_reason", CTS_OWN_REASONS),
    ):
        sw = pd.to_numeric(df[col], errors="coerce")
        sp = df[pcol].fillna("").astype(str)
        sr = df[rcol].fillna("").astype(str)
        checks += [
            (~sr.isin(codes), f"{rcol} in {codes}"),
            (sw.notna() & ((sr != "") | (sp == "") | ~dep), f"a given {col} names its param, on a dependent cell, with no reason"),
            (sw.isna() & ((sr == "") | (sp != "")), f"an NA {col} has a reason and no param"),
            (sw.notna() & ~pd.Series([p_ in q_.split(";") for p_, q_ in zip(sp, par)], index=df.index), f"{pcol} is one of the cell's params"),
            (nb & (sr != "not_built"), f"a not_built cell's {rcol} is not_built"),
            (~nb & ~dep & (sr != "not_dependent"), f"a built, not dependent cell's {rcol} is not_dependent"),
        ]
    for bad, msg in checks:
        if bad.any():
            i = int(np.flatnonzero(bad.to_numpy())[0])
            errs.append(f"{int(bad.sum())} rows: {msg} (e.g. row {i}: {df.iloc[i][KEY].tolist()})")
    return errs


def write_grid(df: pd.DataFrame, path: str | Path) -> Path:
    """Validate a grid frame and write it to CSV (float64 round-trip exact); raises on any validation error."""
    errors = validate_grid(df)
    if errors:
        raise ValueError("grid fails validation:\n" + "\n".join(errors[:50]))
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, float_format="%.17g")  # round-trips a float64 exactly
    return path


def read_grid(path: str | Path) -> pd.DataFrame:
    """A grid file with text columns as text (blank = '') and numbers as floats (empty = NaN)."""
    txt = ["cts_dependent_params", "cts_dependent_kinds", "cts_swing_param", "cts_swing_reason", "cts_own_central_param", "cts_own_central_reason"]
    num = ["cts_dependent_swing", "cts_own_central_swing"]
    df = pd.read_csv(
        path,
        dtype={c: str for c in COLUMNS + txt if c not in STATS},
        keep_default_na=False,
        na_values={c: [""] for c in STATS + num},
        float_precision="round_trip",
    )
    for c in STATS:
        df[c] = df[c].astype(float)
    if "cts_dependent" in df.columns:  # D-RS-GRID-38
        df["cts_dependent"] = df["cts_dependent"].astype(str).map({"True": True, "False": False})
        for c in num:
            df[c] = df[c].astype(float)
        return df[COLUMNS + CTS_COLUMNS]
    return df[COLUMNS]


def merge_grids(frames: Iterable[pd.DataFrame], library_ids: Iterable[str] | None = None) -> pd.DataFrame:
    """Lanes' partial grids as one; a key in two of them is an error (a cell has one producer)."""
    df = pd.concat(list(frames), ignore_index=True)[COLUMNS]
    errors = validate_grid(df, library_ids)
    if errors:
        raise ValueError("merged grid fails validation:\n" + "\n".join(errors[:50]))
    return df
