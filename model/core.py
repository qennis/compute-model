"""Shared pieces: parameter loading, the time grid, Weibull cohort maths, the headline."""

import copy
import fnmatch
import math
import re
import zlib
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import beta as BETA
from scipy.stats import norm as NORMAL

from . import reach as svc_reach

PARAM_COLUMNS = ["param", "block", "value_low", "value_central", "value_high", "unit", "placeholder", "ledger_id", "note"]
EPS = 1e-9


def load_params(params_dir):
    """All params/*.csv as one table indexed by param name (values kept as strings)."""
    dirs = [params_dir] if isinstance(params_dir, (str, Path)) else params_dir
    files = sorted(f for d in dirs for f in Path(d).glob("*.csv"))
    df = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in files], ignore_index=True)
    if list(df.columns) != PARAM_COLUMNS:  # raised, not asserted: python -O would strip an assert (D-RS-RELCLEAN-02)
        raise ValueError(f"unexpected columns: {list(df.columns)}")
    dupes = df.param[df.param.duplicated()].tolist()
    if dupes:
        raise ValueError(f"duplicate params: {dupes}")
    return df.set_index("param")


def apply_overrides(table, overrides):
    """Fix parameters at a config's `overrides` values (and drop their ranges)."""
    table = table.copy()
    for name, value in (overrides or {}).items():
        # a list [low, central, high] sets the range instead (the SMIC backtest draws its inflow)
        table.loc[name, ["value_low", "value_central", "value_high"]] = [str(v) for v in value] if isinstance(value, list) else ["", str(value), ""]
    return table


def _parse(x):
    try:
        return float(x)
    except ValueError:
        return x


def ranged(table):
    """Parameters with a numeric range: name -> (low, central, high). A missing bound = central."""
    out = {}
    for name, row in table.iterrows():
        try:
            mid = float(row.value_central)
        except ValueError:
            continue
        lo = float(row.value_low) if row.value_low != "" else mid
        hi = float(row.value_high) if row.value_high != "" else mid
        if lo < hi:
            out[name] = (lo, mid, hi)
    return out


EVENT_DRAW = re.compile(r"(^|\.)(u|\w+_u)$")  # uniform draws compared with a probability (fold.u, ...): always uniform
OFF_CENTRE = 1e-6  # a central further than this share of the width from the midpoint is off-centre


def off_centre(lo, mid, hi):
    """Whether a range's central lies off its midpoint (by more than OFF_CENTRE of the width)."""
    return abs(mid - (lo + hi) / 2) > OFF_CENTRE * (hi - lo)


def pert(u, lo, mid, hi):
    """Beta-PERT (lambda 4: alpha = 1 + 4 (mid - lo) / (hi - lo), beta = 1 + 4 (hi - mid) / (hi - lo)) with its mode at mid, by its
    inverse CDF: the draw for a range whose central is not its midpoint."""
    a, b = 1 + 4 * (mid - lo) / (hi - lo), 1 + 4 * (hi - mid) / (hi - lo)
    return lo + (hi - lo) * BETA.ppf(u, a, b)


def wide_positive(lo, mid, hi):
    """A ratio-scale row spanning more than an order of magnitude (low > 0, high / low > 10, high > 1: counts, lags, multipliers, not
    shares): drawn log-PERT under model.wide_scale log (block MT2)."""
    return lo > 0 and hi / lo > 10 and hi > 1


def judged(dist, name, lo, mid, hi):
    """The family of a judged row (one no pattern names) under `dist` (sampling_args): pert: PERT with its mode at
    the central where the central is off the midpoint, uniform at the midpoint (an event draw always uniform). Options after "+"
    (block MT2; variants draws_midpoint_pert, draws_log_wide): mid, PERT at the midpoint too (one family for every judged
    row); log, log-PERT for a wide positive row (wide_positive)."""
    if not dist.startswith("pert"):
        return dist
    opts = dist.split("+")[1:]
    if EVENT_DRAW.search(name):
        return "uniform"
    if not off_centre(lo, mid, hi) and "mid" not in opts:
        return "uniform"
    return "logpert" if "log" in opts and wide_positive(lo, mid, hi) else "pert"


def _from_quantile(u, lo, mid, hi, dist):
    if dist == "uniform":
        return lo + (hi - lo) * u
    if dist == "pert":
        return pert(u, lo, mid, hi)
    if dist == "logpert":  # PERT on the log scale, mode at log(central) (block MT2)
        return np.exp(pert(u, np.log(lo), np.log(mid), np.log(hi)))
    if dist == "split":  # split triangular: mode and median at central, half the mass on each side
        return np.where(u < 0.5, lo + (mid - lo) * np.sqrt(2 * u), hi - (hi - mid) * np.sqrt(2 * (1 - u)))
    cut = (mid - lo) / (hi - lo)  # triangular with the mode at central, by its inverse CDF
    return np.where(u <= cut, lo + np.sqrt(u * (hi - lo) * (mid - lo)), hi - np.sqrt((1 - u) * (hi - lo) * (hi - mid)))


def _cdf(x, lo, mid, hi, dist):
    """The inverse of _from_quantile: the quantile of x in its row's family (the drift copula reads a drawn row back as a quantile)."""
    x = np.clip(np.asarray(x, dtype=float), lo, hi)
    w = hi - lo
    if dist == "uniform":
        return (x - lo) / w
    if dist == "pert":
        return BETA.cdf((x - lo) / w, 1 + 4 * (mid - lo) / w, 1 + 4 * (hi - mid) / w)
    if dist == "logpert":
        a, b, c = np.log(lo), np.log(mid), np.log(hi)
        return BETA.cdf((np.log(x) - a) / (c - a), 1 + 4 * (b - a) / (c - a), 1 + 4 * (c - b) / (c - a))
    left = np.where(x <= mid, (x - lo) / max(mid - lo, EPS), 1.0)
    right = np.where(x > mid, (hi - x) / max(hi - mid, EPS), 1.0)
    if dist == "split":
        return np.where(x <= mid, 0.5 * left**2, 1 - 0.5 * right**2)
    cut = (mid - lo) / w  # triangular with the mode at mid
    return np.where(x <= mid, cut * left**2, 1 - (1 - cut) * right**2)


def row_family(cfg, name, lo, mid, hi):
    """The family `sample` draws a row from under a config, from its range alone (no table): split, triangular, pert or uniform."""
    dist, triangular, split, uniform = _families(cfg)
    has = lambda pats: any(fnmatch.fnmatchcase(name, pat) for pat in pats or ())
    if has(uniform):
        return "uniform"
    if has(split):
        return "split"
    if has(triangular):
        return "triangular"
    return judged(dist, name, lo, mid, hi)


# model.drift_draws copula (block MT2). Each drift row keeps its own marginal (its triangular on Q1's range, as
# drawn under drift_independent) and the rows of a mechanism move together through a one-factor Gaussian copula whose factor is the
# quantile of the mechanism's severity row (svc.severity.<china.severity[table]>) and whose correlation is model.drift_corr (a number,
# or the name of a parameter row). corr 0 reads each row exactly as drift_independent does; corr 1 is comonotone.
DRIFT_CORR = 0.5


def drift_corr(p, cfg):
    """The drift copula's correlation: model.drift_corr as a number, or the value of the parameter row it names."""
    c = (cfg.get("model") or {}).get("drift_corr", DRIFT_CORR)
    return float(p[c]) if isinstance(c, str) else float(c)


def drift_copula(p, cfg, table, sub):
    """The row svc.<table>.<sub>.drift_q under model.drift_draws copula: its own draw's quantile coupled with its mechanism's
    severity quantile at drift_corr, mapped back through its own range and family. Works on one draw or a batch."""
    name, sev = f"svc.{table}.{sub}.drift_q", f"svc.severity.{cfg['china']['severity'][table]}"
    lo, mid, hi = p["_rows"][name]
    if not lo < hi:
        return p[name]
    slo, smid, shi = p["_rows"][sev]
    u = _cdf(p[name], lo, mid, hi, row_family(cfg, name, lo, mid, hi))
    g = _cdf(p[sev], slo, smid, shi, row_family(cfg, sev, slo, smid, shi)) if slo < shi else 0.5
    return _from_quantile(couple(u, 1, g, drift_corr(p, cfg)), lo, mid, hi, row_family(cfg, name, lo, mid, hi))


def common_groups(table, common):
    """Ranged parameters that share a common factor: name -> (group, +1 if a higher value softens a cut, else -1).

    `common` is the config's stochastic.common: per group, name patterns `up` and `down` and the rows
    holding the factor (`factor`, a quantile) and the correlation (`corr`). The first matching group wins."""
    return {name: g for name in ranged(table) if (g := _group(name, common))}


def _group(name, common):
    """(group, sign) of a row's first matching copula group, or None."""
    for group, spec in (common or {}).items():
        sign = next((s for s, key in ((1, "up"), (-1, "down")) if any(fnmatch.fnmatchcase(name, pat) for pat in spec.get(key, []))), 0)
        if sign:
            return group, sign
    return None


def couple(u, sign, factor, corr):
    """Quantile u moved with its group's common factor (a quantile too): a one-factor Gaussian copula.
    corr 0 leaves u alone; corr 1 puts every member of the group at the factor's quantile."""
    z, g = (NORMAL.ppf(np.clip(x, 1e-9, 1 - 1e-9)) for x in (u, factor))
    return NORMAL.cdf(np.sqrt(corr) * sign * g + np.sqrt(1 - corr) * z)


def sample(table, n, seed, dist="uniform", common=None, triangular=(), split=(), tied=None, uniform=(), cut_floor=None, rows=None):
    """n joint draws of every ranged parameter: (names, n x k array). Uniform over [low, high], or
    triangular with the mode at central. Reusing a seed gives common random numbers across variants.
    With `common` (see common_groups) the members of a group move together; each keeps its own range.
    `triangular`: name patterns drawn triangular with the mode at central whatever `dist` is (the drift severity factors
    and each drift row's own deviation). `split`: patterns drawn split triangular (mode and median at central; wins over
    `triangular`): the severity factors.
    `tied` {row: anchor} (FIX-051; tied_rows): the row takes its anchor's quantile, after the anchor's coupling, and maps it through
    its own range and family, so the two are comonotonic. Where the anchor is held (an override) the row takes the quantile the
    anchor's draw would have had, so the draws the row is read on do not depend on whether the anchor is held.
    `rows` (start, stop): only those draws of the n, the same values as sample(...)[1][start:stop] (each stream is advanced past the
    draws before start, a float a step, and every step after it works draw by draw), so a block of a large sample can be drawn where
    it is used without the whole (bseries.relative_settings; docs/perf/PERF_LOG.md).
    `cut_floor` (D-RS-CUTSTART-01; sampling_args' seventh item): "statutory" moves the drawn scenario.cut_start_q column onto the
    run's statutory floor (cut_start_floored), after every family, copula and tie, with no new uniform from any stream; None (the
    variant cut_start_legacy, and a caller without sampling_args) leaves it as drawn."""
    r = ranged(table)
    u = {}
    start, stop = (0, n) if rows is None else rows
    assert 0 <= start <= stop <= n, f"sample: rows {rows} outside 0..{n}"
    n = stop - start

    def stream(name):
        g = np.random.default_rng([seed, zlib.crc32(name.encode())])
        if start:
            g.bit_generator.advance(start)
        return g.random(n)

    for name in r:  # one stream per parameter, keyed by its name, so adding or
        u[name] = stream(name)  # removing a row leaves the others' draws alone
    # A factor row is a quantile: its own draw when it has a range, its value when it is fixed (an override), as in scenarios.sobol.
    factor = lambda row: u[row] if row in r else float(table.value_central[row]) if row in table.index else 0.5
    has = lambda name, pats: any(fnmatch.fnmatchcase(name, pat) for pat in pats or ())
    # dist "pert": a range is drawn PERT with its mode at its central where the central is not the midpoint (an event draw stays
    # uniform); one at its midpoint stays uniform. Triangular and split rows keep their own families.
    plain = lambda name: judged(dist, name, *r[name])  # block MT2: the judged rows' family, one function (`judged`)
    tri = lambda name: (
        "uniform" if has(name, uniform) else "split" if has(name, split) else "triangular" if has(name, triangular) else plain(name)
    )  # uniform (FIX-079): patterns drawn uniform whatever the family
    # a group's correlation row is read as it is drawn (its own family; under the old uniform default the same as before)
    at = lambda row: _from_quantile(u[row], *r[row], tri(row)) if row in r else np.full(n, float(table.value_central[row]))
    for name, (group, sign) in common_groups(table, common).items():
        if common[group]["corr"] not in table.index:  # a group whose copula rows the table lacks (not yet derived) couples nothing
            continue
        u[name] = couple(u[name], sign, factor(common[group]["factor"]), at(common[group]["corr"]))
    for name, anchor in (tied or {}).items():
        if name not in r:
            continue
        if anchor not in r:  # a held anchor (an override): the quantile its draw would have had, so holding it
            g = _group(anchor, common)  # moves nothing else (model.depthslices' common random numbers)
            u[anchor] = stream(anchor) if g is None else couple(stream(anchor), g[1], factor(common[g[0]]["factor"]), at(common[g[0]]["corr"]))
        u[name] = u[anchor]
    # Each column through its family (np.column_stack of them, the same values): the inverse CDFs (scipy's, PERT's incomplete beta
    # mostly) are nearly all of sample's time (2.3 s at 1,000 draws, ~160 s at 100,000), elementwise and free of the GIL, so the
    # columns run on threads (sample_threads; the same numbers on any count), each filled into X as it is done and its quantiles let go
    # (the whole sample is held once, not twice: 0.86 GB at 100,000 draws; docs/perf/PERF_LOG.md).
    X = np.empty((n, len(r)))

    def column(j, name, lo, mid, hi):
        X[:, j] = _from_quantile(u.pop(name), lo, mid, hi, tri(name))

    jobs = [(j, name, lo, mid, hi) for j, (name, (lo, mid, hi)) in enumerate(r.items())]
    k = sample_threads()
    if k > 1 and n >= 1000:
        from concurrent.futures import ThreadPoolExecutor

        with ThreadPoolExecutor(k) as ex:
            list(ex.map(lambda a: column(*a), jobs))
    else:
        for a in jobs:
            column(*a)
    if cut_floor == "statutory" and CUT_ROW in r:
        j = list(r).index(CUT_ROW)
        enact = statute_enact(table, list(r), X, seed, start, n, dist)
        X[:, j] = cut_start_floored(X[:, j], enact + statute_after_q(table), *r[CUT_ROW], tri(CUT_ROW))
    return list(r), X


# D-RS-CUTSTART-01: no lever starts before the run's enactment draw + 150 days (the statutory controls date, FY27 NDAA
# Sec. 10323(b)(2), (c)(1)). The enactment row and the 150-day row are the A1 module rows (library/params/a1_policies.csv, module a1_policies on the draw index, D-RS-P1NDAA-01); a table that carries a row itself is read first.
CUT_ROW = "scenario.cut_start_q"
STATUTE_ENACT = "ndaa10323.enact_q"  # quarters after 2027Q1
STATUTE_AFTER = "ndaa10323.rule_q"  # quarters after enactment (150 days at 91.3125 days a quarter)
STATUTE_MODULE = "a1_policies"
STATUTE_FILE = Path(__file__).resolve().parents[1] / "library" / "params" / "a1_policies.csv"
_STATUTE: dict = {}


def statute_table():
    """The module's rows (params/ format, indexed by param), read once per process."""
    if "t" not in _STATUTE:
        _STATUTE["t"] = pd.read_csv(STATUTE_FILE, dtype=str, keep_default_na=False).set_index("param")
    return _STATUTE["t"]


def statute_after_q(table) -> float:
    """Quarters from enactment to the statutory controls date (the table's own row, else the module's)."""
    t = table if STATUTE_AFTER in table.index else statute_table()
    return float(t.value_central[STATUTE_AFTER])


def statute_enact(table, names, X, seed, start, n, dist):
    """Each draw's enactment (quarters after 2027Q1): the table's own column where it draws the row, its value where it holds it,
    else the draw index's module stream for the row at draws start..start+n-1 of seed (draws.index.module_matrix, streams "module":
    default_rng([seed, crc32(module), crc32(row)]) through the row's family), the value grid.build's batch_P joins for the run."""
    if STATUTE_ENACT in names:
        return X[:, names.index(STATUTE_ENACT)].copy()
    if STATUTE_ENACT in table.index:
        return np.full(n, float(table.value_central[STATUTE_ENACT]))
    mt = statute_table()
    rr = ranged(mt)
    if STATUTE_ENACT not in rr:
        return np.full(n, float(mt.value_central[STATUTE_ENACT]))
    lo, mid, hi = rr[STATUTE_ENACT]
    g = np.random.default_rng([int(seed), zlib.crc32(STATUTE_MODULE.encode()), zlib.crc32(STATUTE_ENACT.encode())])
    if start:
        g.bit_generator.advance(start)
    return _from_quantile(g.random(n), lo, mid, hi, judged(dist, STATUTE_ENACT, lo, mid, hi))


def statutory_floor_q(date_q):
    """The first whole quarter (after 2027Q1) whose first day is on or after the date: a quarter that starts before the statutory
    date, the partial quarter that contains it included, never carries a lever (D-RS-CUTSTART-01 (1))."""
    return np.ceil(np.asarray(date_q, dtype=float) - 1e-9)


def cut_start_floored(x, date_q, lo, mid, hi, fam):
    """The drawn cut start conditioned on the run's floor (D-RS-CUTSTART-01 (2)): x keeps its quantile u in the row's family and
    is mapped to F^-1(F(L) + u (1 - F(L))), L = floor - 0.49 (the row's half-quarter convention), so rounding gives every permitted
    quarter the weight the row gives it, the high is unchanged and the map is monotone (rank for rank). Unchanged where L is at or
    below the row's low; the floor itself where it is above the row's rounded high."""
    x = np.asarray(x, dtype=float)
    floor = statutory_floor_q(date_q)
    L = np.broadcast_to(floor - 0.49, x.shape)
    move = L > lo
    if not move.any():
        return x
    FL = _cdf(np.minimum(L, hi), lo, mid, hi, fam)
    u = _cdf(x, lo, mid, hi, fam)
    y = _from_quantile(FL + u * (1 - FL), lo, mid, hi, fam)
    y = np.where(np.broadcast_to(floor, x.shape) > np.rint(hi), floor, np.maximum(y, L))
    return np.where(move, y, x)


def sample_threads() -> int:
    """sample's threads: the cores the process may use (MATCH_WORKERS, else every core) in a main process; one in a pool's worker
    (its siblings use the other cores)."""
    import multiprocessing as mp
    import os

    if mp.parent_process() is not None:
        return 1
    v = os.environ.get("MATCH_WORKERS", "").strip()
    return int(v) if v.isdigit() and int(v) > 0 else (os.cpu_count() or 1)


def family(table, cfg, name, r=None):
    """The family a ranged row is drawn from under a config: split triangular, triangular, PERT or uniform (as `sample` draws it).
    `r`: ranged(table), if the caller has it (it reads the whole table)."""
    r = ranged(table) if r is None else r
    dist, _, triangular, split, _, uniform, _ = sampling_args(cfg)
    has = lambda pats: any(fnmatch.fnmatchcase(name, pat) for pat in pats or ())
    if has(uniform):
        return "uniform"
    if has(split):
        return "split triangular"
    if has(triangular):
        return "triangular"
    return {"pert": "PERT", "logpert": "log-PERT"}.get(f := judged(dist, name, *r[name]), f)


def _families(cfg):
    """(distribution, triangular, split, uniform): the family settings of sampling_args, without the tied rows (row_family reads these
    alone, so the West block's re-ranging of the v2 rows, D323, does not reach tied_rows)."""
    st = cfg["stochastic"]
    m = cfg.get("model") or {}
    dist = st.get("distribution", "uniform")
    if m.get("draws") == "uniform" and dist == "pert":
        dist = "uniform"
    if dist == "pert":  # block MT2: variants draws_midpoint_pert and draws_log_wide (defaults: uniform, linear)
        dist += "+mid" * (m.get("midpoint", "uniform") == "pert") + "+log" * (m.get("wide_scale", "linear") == "log")
    uniform = tuple(st.get("uniform", ())) if m.get("cut_start_draw", "pert") == "uniform" else ()
    return dist, st.get("triangular", ()), st.get("split", ()), uniform


def sampling_args(cfg):
    """(distribution, common, triangular, split, tied, uniform, cut_floor) for `sample` under a config: stochastic's, except that model.draws:
    uniform (the variant draws_uniform) draws uniform what the default draws PERT; `tied` is tied_rows(cfg);
    `uniform`, the patterns drawn uniform whatever the family (stochastic.uniform), read under model.cut_start_draw uniform (FIX-079,
    block MT2: scenario.cut_start_q, whose note gives every start quarter equal weight); empty under pert (variant cut_start_pert)."""
    st = cfg["stochastic"]
    m = cfg.get("model") or {}
    dist = st.get("distribution", "uniform")
    if m.get("draws") == "uniform" and dist == "pert":
        dist = "uniform"
    if dist == "pert":  # block MT2: variants draws_midpoint_pert and draws_log_wide (defaults: uniform, linear)
        dist += "+mid" * (m.get("midpoint", "uniform") == "pert") + "+log" * (m.get("wide_scale", "linear") == "log")
    uniform = tuple(st.get("uniform", ())) if m.get("cut_start_draw", "pert") == "uniform" else ()
    return dist, st.get("common"), st.get("triangular", ()), st.get("split", ()), tied_rows(cfg), uniform, cut_floor(cfg)


def cut_floor(cfg):
    """sampling_args' seventh item (D-RS-CUTSTART-01): "statutory" under model.cut_start_floor statutory (the default), None under
    none (the variant cut_start_legacy, the draw before) and in a config without the key."""
    return "statutory" if (cfg.get("model") or {}).get("cut_start_floor", "none") == "statutory" else None


# model.tc_cells own gives the finished-cell input (battery) its own truce-collapse depth row,
# TC_CELLS_ROW, as a group of tc_depth_groups (read under tc_depth split, tied to retal.TC.depth under tc_depth_draw comonotonic).
# shared (default, the rule before): the cells read the shared depth.
TC_CELLS_ROW = "retal.TC.depth.cells"


def _tc_groups(cfg):
    """tc_depth_groups.groups, with the cells' own row under model.tc_cells own."""
    groups = dict((cfg.get("tc_depth_groups") or {}).get("groups") or {})
    if (cfg.get("model") or {}).get("tc_cells", "shared") == "own":
        groups.setdefault(TC_CELLS_ROW, ["battery"])
    return groups


# D-RS-P2NDAA-01a iii: the FY27 NDAA 1758A(e) threshold states, each a reach row nonfab.rented.reach.NDAA10321e<state>
# tied to nonfab.rented.rule_reach (tied_rows): "" same threshold (i 0.1, central), ".lower" lower threshold (i 0.25)
NDAA10321E_STATES = ("", ".lower")
MIRROR_YEARS = (2024, 2025, 2026, 2027, 2028, 2029, 2030)  # west_core.MIRROR_YEARS (D-PILZ-MERGE-MIRROR-01)
STOCK0_ANCHOR = "conv.N_Z0_quarters"
STOCK0_TIED = (
    "conv.fu.N_Z0_quarters.T1k",
    "conv.fu.N_Z0_quarters.T2k",
    "conv.fu.N_Z0_quarters.T10k",
    "conv.N_Z0_quarters.in_china",
    "conv.fu.N_Z0_quarters.T2k.in_china",
)


def tied_rows(cfg):
    """{row: anchor}: rows drawn comonotonic with an anchor row (`sample`'s `tied`). FIX-051: under
    model.tc_depth_draw comonotonic (the default) the truce collapse's group depth rows (configs/toy.yaml tc_depth_groups.groups,
    retal.TC.depth.metals and .ree) share retal.TC.depth's quantile, moved with the fold factor as the single depth was, each mapped
    through its own range: one depth quantile, three ranges. fold (variant tc_depth_fold, block TS's rule; also a config with no key):
    each group row has its own stream, coupled to the others only through the copula group `fold`."""
    # v3 change 3 (D-HC-63): each .derisk twin shares its row's quantile under every setting (unread where its row is read itself), so
    # the draws, and the de-risking conditions' pairs against the default, are the same draw for draw
    twins = {f"{r}.derisk": r for rows in DERISK_ROWS.values() for r in rows}
    # v3 allies proposal 4 (D-HC-64; model/reach.py): the compliance row shares the phase-2 imposed denial row's quantile under every
    # setting (one of the two is unread under each, unread_rows), so imposed_service_row compliance reads the same numbers as denial
    twins["scenario.service_compliance.imposed"] = "scenario.service_denial.imposed"
    # v4 West channels (core.v4_ties): each .v4 / .fcc twin shares its row's quantile whatever channels the v4 flag lists
    twins |= v4_ties(cfg)
    # retaliation build S4 change 3: the narrow list's named share is drawn from the named list's
    # quantile (one uniform, comonotone), so a narrower list never names more in any draw (its range lies below: 0.3 | 0.5 | 0.7 against
    # 0.6 | 0.8 | 0.95)
    twins["west.named_share.narrow"] = "west.named_share"
    # D-PILZ-WAFER-02 (model.chip_gain_form factors, china.split_gain): the baseline's AI-share factor and the scenarios' AI-subfleet
    # growth share one quantile (comonotone), so the AI share the output grows by and the one the scenarios' subfleet follows move together
    twins["split.ai_share.g_near"] = "fleet.logic.ai_use_growth_q"
    # D-PILZ-MERGE-MIRROR-01 (model.us_stock_mirror; west_core.mirror_share): the US large-cluster share is one uncertainty, every
    # year's row at the 2026 row's quantile (comonotone), each through its own range
    for y in MIRROR_YEARS:
        if y != 2026:
            twins[f"west_core.us_fu_share.T2k.{y}"] = "west_core.us_fu_share.T2k.2026"
    # block LU (model/cert.py, model.leak_rows): each .leak_units twin shares its value row's quantile (one uniform, comonotone), so the
    # variant's per-draw differences are at a common quantile and the units row never exceeds the value row where its range lies below
    twins["ally.leakage_ca.NL.leak_units"] = "ally.leakage_ca.NL"
    twins["ally.leak_floor_cb.NL.leak_units"] = "ally.leak_floor_cb.NL"
    # D-RS-P2NDAA-01 item 4, -01a iii: each FY27 NDAA 1758A(e) reach row is a = i + (1 - i) x rule_reach on the same
    # draw (its range is that affine map of rule_reach's, so the same PERT): the scenario's max(a, b) never counts the 19 Nov rule twice
    for state in NDAA10321E_STATES:
        twins[f"nonfab.rented.reach.NDAA10321e{state}"] = "nonfab.rented.rule_reach"
    # D-RS-FIX237-05: the FY27 NDAA package's smuggled reach (Chip Security Act + the Sec. 10322(a) penalty) at the CSA
    # row's quantile: comonotone, rank for rank (not dominant: the midpoint package row draws uniform, the CSA row PERT; -05a)
    twins["nonfab.smuggled.reach.ndaa_fy27_pkg"] = "nonfab.smuggled.reach.csa10301"
    # D-RS-ADD237-07: FY27 NDAA Sec. 10323's (c)(2)(A) servicing reach cells (model.bill_text NDAA10323) are SA 6691's
    # direct-jurisdiction cells, carried over: each at its SA 6691 cell's quantile, with the same range, so the same number in every draw
    for cat in ("us_firm", "ally_home", "ally_china_sub", "third_party"):
        twins[f"reach.cb.{cat}.NDAA10323"] = f"reach.cb.{cat}.SA6691"
    # D-RS-BF-01 item 4: under model.stock0_draw comonotone (the default in configs/toy.yaml;
    # apart, the variant stock0_apart and a config without the key, the rule before) China's starting stock is one uncertainty: each
    # starting-stock row is drawn at conv.N_Z0_quarters' quantile, through its own range and family. Each subset's quantile function
    # lies below its whole's at every quantile (tests/test_bugfix_bf01.py), so the frontier-usable stock never exceeds the all-chips
    # stock it is part of, and the in-China stocks keep the same order, on any draw.
    if (cfg.get("model") or {}).get("stock0_draw", "apart") == "comonotone":
        twins.update(dict.fromkeys(STOCK0_TIED, STOCK0_ANCHOR))
    g = cfg.get("tc_depth_groups")
    if not g or (cfg.get("model") or {}).get("tc_depth_draw", "fold") != "comonotonic":
        return twins
    # The cells' row is tied under either model.tc_cells setting (unread under shared), so the tie set, and with it the draws, is the
    # same for tc_cells own and its variant tc_cells_shared: the robustness step reads every spec on the base's draws (FIX-051). The
    # v4 channels' group rows (retal.TC.depth.parts) likewise, whatever channels the v4 flag lists.
    return {**{row: g["shared"] for row in {**_tc_groups(cfg), TC_CELLS_ROW: None, **dict.fromkeys(v4_group_rows(cfg))}}, **twins}


def tie(col, r, tied):
    """The Sobol designs' twin of `sample`'s `tied` (their columns are uniform over each range): col {name: values} with each tied
    row at its anchor's quantile in its own range, where the anchor has a column and both are ranged. Changes col in place.
    Read only under morris.design range (the variant, the rule before D249; scenarios.sobol, phase2.sobol and screen_columns), where
    every column, tied or not, is uniform and linear on its range, so the linear map is that design's own rule: the anchor's quantile
    there is (x - low) / (high - low). The default quantile design maps a tied row through its own family instead
    (quantile_columns), as `sample` does (D-RS-BF-01 item 5e)."""
    for name, anchor in tied.items():
        if name in r and anchor in r and anchor in col:
            (lo, _, hi), (alo, _, ahi) = r[name], r[anchor]
            col[name] = lo + (hi - lo) * (col[anchor] - alo) / (ahi - alo)


# D323 (S6 wiring): the rows whose ranges values() carries in p["_v2_ranges"]: the West rows configs/toy.yaml west.retal_v2 maps (their own
# ranges, for reading a draw back as a quantile) and the two v2 rows whose values they take. tests/test_west_retal.py checks it against the
# config (core.retal_mapped).
RETAL_V2_RANGES = frozenset(
    [f"west.{j}.stock_months" for j in ("backend", "legacy_chips", "memory", "neon", "wf6", "fabtool")]
    + [f"west.{j}.reroute" for j in ("backend", "legacy_chips", "neon", "wf6", "fabtool")]
    + ["west.v2.reroute.level", "west.v2.stock_months.default"]
)


def values(table, overrides=None, rng=None):
    """Parameter dict at central values.

    `overrides` replaces single values (sensitivity runs, tests). With `rng`, every row
    with a range is drawn from triangular(low, central, high) (stochastic mode).
    """
    p = {name: _parse(v) for name, v in table.value_central.items()}
    if rng is not None:
        for name, row in table.iterrows():
            if isinstance(p[name], float):
                lo = float(row.value_low) if row.value_low != "" else p[name]  # a missing bound = central
                hi = float(row.value_high) if row.value_high != "" else p[name]
                if lo < hi:
                    p[name] = rng.triangular(lo, p[name], hi)
    p.update(overrides or {})
    # model.drift_draws common: the drift rows are read at their table central and bounds, scaled by a drawn severity
    # factor and the row's own deviation (china.drift_rate), so the table's values travel with the draw. With model.bis_response
    # (model/reach.py): the 3(c)(3) reach cells too, whose draws a BIS response maps onto the low or high end of their range.
    rows = table.index.str.endswith(".drift_q") | table.index.str.startswith("reach.cb.") | table.index.str.startswith("svc.severity.")
    # D-RS-FADE-06a: the parts-supply states read these two rows at their row low (model.parts_supply stocked / dry; read nowhere else)
    rows = rows | table.index.isin(("stock.cover_months", "scenario.cut_effectiveness.part"))
    p["_rows"] = {
        name: tuple(float(row[k]) if row[k] != "" else float(row.value_central) for k in ("value_low", "value_central", "value_high"))
        for name, row in table[rows].iterrows()
    }
    # D323 (S6 wiring): the ranges variant retal_v2 needs (RETAL_V2_RANGES: the 11 mapped rows and the 2 v2 rows), only where the
    # tables have a v2 row, so a parameter set without them, or with other rows added, is as before
    v2 = table.index.isin(RETAL_V2_RANGES)
    if table.index.str.startswith("west.v2.").any():
        p["_v2_ranges"] = {
            name: tuple(float(row[k]) if row[k] != "" else float(row.value_central) for k in ("value_low", "value_central", "value_high"))
            for name, row in table[v2].iterrows()
        }
    return p


# D-RS-ADD237-07: a text whose fold-ceiling rows have names of their own (not <row>.<TEXT>): model.bill_text NDAA10323 (FY27 NDAA Sec.
# 10323, the final House text) reads FIX237-04's rows. Such a text replaces only the rows it maps (concession.relief_* and fold.prob stay
# the generic rows); every other text reads <row>.<TEXT> as before.
TEXT_ROWS = {
    "NDAA10323": {
        "fold.relief_goods": "ndaa10323.fold_relief_goods",
        "fold.relief_service": "ndaa10323.fold_relief_service",
        "fold.cert_extra_q": "ndaa10323.fold_cert_extra_q",
    }
}
FOLD_TEXT_REQUIRED = ("fold.relief_goods", "fold.relief_service", "concession.relief_goods")
FOLD_TEXT_OPTIONAL = ("fold.cert_extra_q", "concession.relief_service", "fold.prob")


def fold_text_rows(text, has):
    """[(row, the row read in its place)] under fold_ceiling text, in the order derived reads them: a TEXT_ROWS text its mapped rows;
    any other text <row>.<text> for the three required rows, then for the optional ones that exist (has(name))."""
    if text in TEXT_ROWS:
        own = TEXT_ROWS[text]
        return [(r, own[r]) for r in FOLD_TEXT_REQUIRED + FOLD_TEXT_OPTIONAL if r in own]
    return [(r, f"{r}.{text}") for r in FOLD_TEXT_REQUIRED] + [(r, f"{r}.{text}") for r in FOLD_TEXT_OPTIONAL if has(f"{r}.{text}")]


def derived(p, cfg):
    """Block Q5 (research/Q5/model_handoff.md): the fold's rows as the new structure gives them. Called at the top of
    china.simulate and west.simulate (and of phase2.series, for its record of which events happened), so every reader of a row, in
    every scenario of either block, gets the same value. Returns p with those rows replaced (a copy of the same type: p itself is
    never changed), or p itself when no flag asks for a replacement (every flag at its old value). A text's rows are <row>.<TEXT>,
    the text being model.bill_text (S4281 | SA6691 | HR8170 | HSUB: the text of the bill the scenarios are written for).
    - fold_timing mixture: fold.q is fold.q_fast where fold.q_fast_u < fold.q_fast_share.<TEXT>, else fold.q_slow. single: fold.q.
    - fold_ceiling text: fold.relief_goods, fold.relief_service and concession.relief_goods are the text's rows (the handoff's
      depths, capped by the legal ceiling), and so are fold.cert_extra_q, concession.relief_service and fold.prob where the text has
      a row of its own (S. 4281's fold.prob is the row itself). none: the single rows.
    - nl_joint sensitivity: allyfold.NL.solo_prob_fold is allyfold.NL.solo_prob_fold.sens. as_drawn: the row itself.
    A setting missing from the config is its old value (the backtest configs carry their own model block). Idempotent: no row it
    reads is one it replaces."""
    m = cfg["model"]
    text = m.get("bill_text", "S4281")
    new = {}
    if m.get("fold_timing", "single") == "mixture":
        new["fold.q"] = p["fold.q_fast"] if p["fold.q_fast_u"] < p[f"fold.q_fast_share.{text}"] else p["fold.q_slow"]
    if m.get("fold_ceiling", "none") == "text":
        for row, name in fold_text_rows(text, lambda k: k in p):
            new[row] = p[name]
    if m.get("nl_joint", "as_drawn") == "sensitivity":
        new["allyfold.NL.solo_prob_fold"] = p["allyfold.NL.solo_prob_fold.sens"]
    if not new:
        return p
    out = copy.copy(p)  # the same type, so a dict that records its reads (tests/test_model.py) goes on recording them
    out.update(new)
    return out


@dataclass
class Grid:
    """The time grid: a quarter label per step and the steps per quarter."""

    labels: list  # quarter label of every step, e.g. "2027Q1"
    spq: int  # steps per quarter

    @property
    def n(self):
        """Number of steps."""
        return len(self.labels)

    @property
    def dt_q(self):
        """Step length in quarters."""
        return 1.0 / self.spq

    @property
    def dt_yr(self):
        """Step length in years."""
        return 0.25 / self.spq

    @property
    def year(self):
        """Decimal year at the start of each step."""
        y0, q0 = _split(self.labels[0])
        return y0 + (q0 - 1) / 4 + np.arange(self.n) * self.dt_yr

    @property
    def quarter_steps(self):
        """Index of the first step of each quarter."""
        return np.arange(0, self.n, self.spq)

    def steps(self, quarters):
        """Whole steps in `quarters` quarters (rounded)."""
        return int(round(quarters * self.spq))

    def cut_step(self, p):
        """First step at which scenario cuts apply (scenario.cut_start_q, whole quarters)."""
        return int(round(p["scenario.cut_start_q"])) * self.spq


def _split(label):
    y, q = label.split("Q")
    return int(y), int(q)


def make_grid(horizon):
    """The Grid from a config's horizon block (start, end, steps_per_quarter)."""
    (y, q), end = _split(horizon["start"]), _split(horizon["end"])
    spq = int(horizon.get("steps_per_quarter", 1))
    quarters = []
    while (y, q) <= end:
        quarters.append(f"{y}Q{q}")
        y, q = (y, q + 1) if q < 4 else (y + 1, 1)
    labels = [lab for lab in quarters for _ in range(spq)]
    return Grid(labels, spq)


def cut_window(grid, p, cfg, sunset=None):
    """(first step, end step) of the cuts. With model.sunset the controls lapse scenario.sunset_q quarters
    after they begin (H.R. 8170 sec. 3(h)), and retaliation with them; otherwise they run to the end.
    `sunset` (a scenario's own setting: each text of the bill has or lacks one) overrides the model flag."""
    start = grid.cut_step(p)
    lapses = cfg["model"].get("sunset") if sunset is None else sunset
    return start, (start + grid.steps(p["scenario.sunset_q"]) if lapses else grid.n)


def depth_rows(cfg, c_Z):
    """A retaliation text's depth rows under model.tc_depth (D-HC-12's split; deviation D217). split: an input
    listed under a group row in configs/toy.yaml tc_depth_groups whose value in the text is the shared row (tc_depth_groups.shared,
    retal.TC.depth) reads its group's row instead (gallium and germanium retal.TC.depth.metals; dy_magnet, nd_magnet and faraday
    retal.TC.depth.ree); every other input and key is as written. shared (variant tc_depth_shared, the rule before): as written.
    west._retaliation and bwest._retaliation both call it, so the per-draw and batch blocks read the same rows."""
    if cfg["model"].get("tc_depth", "shared") != "split":
        return c_Z
    g = cfg["tc_depth_groups"]
    row = {j: r for r, inputs in _tc_groups(cfg).items() for j in inputs}
    return {j: row[j] if isinstance(v, str) and v == g["shared"] and j in row else v for j, v in c_Z.items()}


# The inputs whose china_share may be drawn as exposure x origin_share, each with its own setting: model.nd_magnet_share (D219)
# and model.dy_magnet_share (D221).
SPLIT_SHARES = {"nd_magnet": "nd_magnet_share", "dy_magnet": "dy_magnet_share", "gallium": "gallium_share"}  # gallium: block MT2


def share_rows(p, cfg):
    """A West input's Chinese share under model.<j>_share (deviations D219, D221). split: west.<j>.china_share
    for j in SPLIT_SHARES is west.<j>.exposure (the share of sites whose equipment needs the input) x west.<j>.origin_share (the
    Chinese share of its supply, measured), the product the row stood for. joint (variants nd_magnet_joint, dy_magnet_joint, the rule
    before): the row as drawn. Each input reads its own setting. Returns p with the rows replaced (a copy of the same type) or p itself
    when no input is split (a setting missing from the config is joint). Works on one draw or a batch (numbers or arrays):
    west.simulate and bwest.simulate both call it after `derived`."""
    split = [j for j, key in SPLIT_SHARES.items() if cfg["model"].get(key, "joint") == "split"]
    if not split:
        return p
    out = copy.copy(p)
    for j in split:
        out[f"west.{j}.china_share"] = p[f"west.{j}.exposure"] * p[f"west.{j}.origin_share"]
    return out


# west_derisk (flag; v3 model change 3, D-HC-63): a policy condition, "if the US funds
# and fills its supply-chain programmes", never the default and never averaged with it. Each row below has a twin <row>.derisk, read in
# its place under the matching setting: invest (variant west_derisk_invest) the recovery limits of plain NdFeB magnets and gallium
# (the announced magnet and gallium plants with US money, at B11's ratios of achieved to announced capacity); stock (variant
# west_derisk_stock) the stock rows of the magnets, gallium, germanium and tungsten (Project Vault's civilian stockpile, a judged share
# of it); both (variant west_derisk). No retal.* row changes: what Beijing withholds is its choice; investment changes what the West does
# without. none (default): the rows themselves. The twins are drawn comonotonic with their rows (tied_rows), so a pair is paired.
DERISK_ROWS = {
    "invest": ("west.nd_magnet.soften_full_q", "west.gallium.soften_full_q"),
    "stock": (
        "west.nd_magnet.stock_months",
        "west.dy_magnet.stock_months",
        "west.gallium.stock_months",
        "west.germanium.stock_months",
        "west.tungsten.stock_months",
    ),
}
DERISK_MODES = ("none", "invest", "stock", "both")


def derisk_set(cfg) -> tuple:
    """The rows model.west_derisk replaces by their .derisk twins (none: no row; a config without the key is none)."""
    mode = (cfg.get("model") or {}).get("west_derisk", "none")
    assert mode in DERISK_MODES, f"model.west_derisk: {mode!r} is not one of {DERISK_MODES}"
    return tuple(r for k, rows in DERISK_ROWS.items() if mode in (k, "both") for r in rows)


def derisk_rows(p, cfg):
    """v3 change 3 (model.west_derisk): p with each row of derisk_set(cfg) replaced by its .derisk twin (a copy of the same type), or p
    itself under none. Works on one draw or a batch: west.simulate and bwest.simulate both call it after subtier_rows."""
    rows = derisk_set(cfg)
    if not rows:
        return p
    out = copy.copy(p)
    for r in rows:
        out[r] = p[f"{r}.derisk"]
    return out


# --- v4 West channels (MOD-W; D-HC-66, D284). model.west_v4: [] (default, the rule before) or a list of channel names from configs/toy.yaml
# west.v4. Each channel may give: `sites` (list additions to west.sites and west.sites_p3, by dotted key: in_gate, outbid_upstream,
# soften_delayed, hardware.<layer>), `west` (additions to top-level west lists such as effective_shares), `model` (settings it turns
# on, e.g. west_gas_inputs), `tc_depth_groups` (rows and inputs added to tc_depth_groups.groups), `retaliation` (rules {when: {key:
# value}, add: {key: value}}: a text that has every `when` key at that value gets the `add` keys; core.v4_text) and `twins` (rows
# read from their <row>.v4 twin in place of the row; core.v4_rows). model.west_fcc: draft reads the FCC_ROWS from their .fcc twins
# (no named variant while the twins are not in the tables, BUG-04). v4_cfg and v4_text run inside west.simulate and bwest.simulate (west._retaliation,
# bwest._retaliation), never at config load: robust_draws asserts that a variant changes only the model block and keeps the base's
# retaliation texts (bseries.robust_variants), and both hold. With west_v4 [] and west_fcc off every function here returns its
# argument itself, so the default is the rule before bit for bit (tests/test_west_v4.py).
FCC_ROWS = ("west.optics_module.pre_cut",)


def v4_spec(cfg) -> dict:
    """configs/toy.yaml west.v4: {channel: its additions} ({} where the config has none), with the retaliation build S4's channels
    (west.v4_retal: tai_chips), kept in a block of their own so that west.v4 stays the MOD-W channels (tests/test_west_v4.py)."""
    w = cfg.get("west") or {}
    return dict(w.get("v4") or {}) | dict(w.get("v4_retal") or {})


def v4_channels(cfg) -> list:
    """The channels model.west_v4 lists ([]: the rule before; a config without the key is [])."""
    ch = list((cfg.get("model") or {}).get("west_v4") or [])
    spec = v4_spec(cfg)
    assert all(c in spec for c in ch), f"model.west_v4: {ch} names a channel not in west.v4 ({sorted(spec)})"
    # a channel that attaches only by case (S4: tai_chips) would build inputs no text cuts without model.west_v4_by_case
    by_case = (cfg.get("model") or {}).get("west_v4_by_case", False)
    lone = [c for c in ch if (spec[c] or {}).get("cases") and not (spec[c] or {}).get("retaliation") and not by_case]
    assert not lone, f"model.west_v4: {lone} attach(es) only by case; set model.west_v4_by_case true"
    return ch


def _extend(xs, add):
    """xs with the items of add it lacks appended, in order (a new list)."""
    return list(xs) + [x for x in add if x not in xs]


def v4_cfg(cfg, text=None):
    """cfg with each channel of model.west_v4 merged in (lists extended, model settings set, tc_depth_groups rows extended), or cfg
    itself under []. The sites additions go to west.sites and west.sites_p3 alike (the one the configuration reads takes them).
    `text` (a scenario run's retaliation text; None or empty for a baseline run or a reader of the whole configuration): a channel with a `scope`
    (a list of cases; S4: tai_chips, scope [TAI]) acts only on a scenario text whose `case` is in it,
    under model.west_v4_by_case; for any other scenario text it is left out of the list and of the lists it extends, so a text outside
    its scope runs exactly as without the channel, and one that names an input (or case key) only that channel brings is refused. A
    baseline (and a reader of the whole configuration, text None) leaves scoped channels out too, so it is the baseline without them;
    a scoped text builds its own baseline with the channel for what it replays (west._sites, bwest._sites: `own_base`)."""
    ch = v4_channels(cfg)
    if not ch:
        return cfg
    spec = v4_spec(cfg)
    if any("scope" in (spec[c] or {}) for c in ch):
        text = text or {}
        case = text.get("case") if (cfg.get("model") or {}).get("west_v4_by_case", False) else None
        keep = [c for c in ch if "scope" not in (spec[c] or {}) or case in (spec[c] or {})["scope"]]
        if keep != ch:
            for c in set(ch) - set(keep):  # a text outside the scope must not name what only the channel brings (it would cut nothing)
                own = set(v4_inputs(cfg, [c])) | {k for e in ((spec[c] or {}).get("cases") or {}).values() for k in e}
                named = sorted(k for k in own & set(text) if text[k])
                assert not named, f"model.west_v4: {named} belong to channel {c}, scoped to {spec[c]['scope']}; the text needs case: {spec[c]['scope'][0]}"
            return v4_cfg(dict(cfg, model=dict(cfg["model"], west_v4=keep)))
    west = dict(cfg["west"])
    model = dict(cfg["model"])
    groups = dict((cfg.get("tc_depth_groups") or {}).get("groups") or {})
    for c in ch:
        d = spec[c] or {}
        for k in ("sites", "sites_p3"):
            if k not in west:
                continue
            s = dict(west[k])
            for path, add in (d.get("sites") or {}).items():
                head, _, sub = path.partition(".")
                if sub:
                    inner = dict(s.get(head) or {})
                    inner[sub] = _extend(inner.get(sub, []), add)
                    s[head] = inner
                else:
                    s[head] = _extend(s.get(head, []), add)
            west[k] = s
        for k, add in (d.get("west") or {}).items():
            west[k] = _extend(west.get(k, []), add)
        model.update(d.get("model") or {})
        for row, add in (d.get("tc_depth_groups") or {}).items():
            groups[row] = _extend(groups.get(row, []), add)
    out = dict(cfg, west=west, model=model)
    if groups:
        out["tc_depth_groups"] = dict(cfg.get("tc_depth_groups") or {}, groups=groups)
    return out


def v4_text(cfg, c_Z):
    """A retaliation text with the `add` keys of every rule of the listed channels whose `when` keys it has at those values (the
    first rule to add a key wins), or c_Z itself when no rule matches. Texts reach the West block by value, not by name, so a rule
    names the text by what it cuts: R4 (and texts based on it) by {optics_module: 1.0, ...}, the truce collapse's family by
    {inp: retal.TC.depth}.
    model.west_v4_by_case (flag, retaliation build S4 change 1; default false): a text with a `case` key (TCB, TAI, TAI-n; configs/toy.yaml
    phase6.retaliation) instead takes the channel's `cases: {<case>: {<key>: <value>}}` entries for its case (a key the text already has
    is kept as written); its value rules are not read for it. A text without a `case` key (TC, R4, ...) is matched by value as before.
    false (variant west_v4_by_value, the rule before): every text is matched by value."""
    add = {}
    case = c_Z.get("case") if (cfg.get("model") or {}).get("west_v4_by_case", False) else None
    for c in v4_channels(cfg):
        d = v4_spec(cfg)[c] or {}
        if case is not None:
            add.update({k: v for k, v in ((d.get("cases") or {}).get(case) or {}).items() if k not in add and k not in c_Z})
            continue
        for rule in d.get("retaliation") or []:
            if all(k in c_Z and c_Z[k] == v for k, v in rule["when"].items()):
                add.update({k: v for k, v in rule["add"].items() if k not in add and k not in c_Z})
    return {**c_Z, **add} if add else c_Z


def retal_rows(p, cfg):
    """p with the West mirrors of the frozen v2 spec's s6_mapping re-ranged to their v2 rows' values under model.retal_rows v2 (D323,
    S6 wiring; configs/toy.yaml west.retal_v2: {<row kind>: {row: <v2 row>, inputs: [...]}}), or p itself under v1 (the default, or no
    key). Independent draws per row, as in v1 (the dollar step's backtest.v2_substitute): each mapped row keeps its
    own draw's quantile in its own family (common random numbers with v1) and reads it through the v2 row's low | central | high, as
    `sample` would draw the row from a table carrying the v2 values; a row at its central (a central run) reads the v2 central. The
    ranges come from p["_v2_ranges"] (values). An input's row the configuration does not have is left alone. One draw or a batch (west.simulate
    and bwest.simulate both call it after v4_rows)."""
    if (cfg.get("model") or {}).get("retal_rows", "v1") != "v2":
        return p
    rng = p["_v2_ranges"]
    out = copy.copy(p)
    for kind, d in ((cfg.get("west") or {}).get("retal_v2") or {}).items():
        vlo, vmid, vhi = rng[d["row"]]
        for j in d["inputs"]:
            row = f"west.{j}.{kind}"
            if row not in p:
                continue
            lo, mid, hi = rng[row]
            x = np.asarray(p[row], dtype=float)
            if lo < hi and vlo < vhi:
                u = _cdf(x, lo, mid, hi, row_family(cfg, row, lo, mid, hi))
                y = np.where(x == mid, vmid, _from_quantile(u, vlo, vmid, vhi, row_family(cfg, row, vlo, vmid, vhi)))
            else:
                y = np.full(x.shape, vmid)
            out[row] = y if isinstance(p[row], np.ndarray) else float(y)
    return out


def retal_mapped(cfg) -> dict:
    """{West row: the v2 row it reads under model.retal_rows v2} (west.retal_v2), whatever the setting."""
    return {f"west.{j}.{kind}": d["row"] for kind, d in ((cfg.get("west") or {}).get("retal_v2") or {}).items() for j in d["inputs"]}


CASE_TEXTS = ("C1", "C2")  # D333: the cases model.west_case_texts reads (with target dc and stacked depths)


def case_texts_on(cfg, c_Z):
    """D333: whether a text uses what model.west_case_texts gates (case C1 or C2, target dc, a stacked depth: a list), and if so that the
    setting is on (an assertion otherwise). West and batch blocks alike."""
    uses = c_Z.get("case") in CASE_TEXTS or c_Z.get("target") == "dc" or any(isinstance(v, list) for v in c_Z.values())
    on = (cfg.get("model") or {}).get("west_case_texts", "off") in ("on", True)
    assert not uses or on, "a text with case C1 or C2, target dc or a stacked depth (D333) needs model.west_case_texts: on"
    return uses


def stacked(val, x):
    """D333: a depth written as a list stacks its layers, 1 - (1 - d1)(1 - d2)...; a number or row name is its own value. `val` reads one
    layer (a number, a row, or a product of rows: a float or a batch array). The same order of operations in both blocks."""
    if not isinstance(x, list):
        return val(x)
    r = 1 - val(x[0])
    for d in x[1:]:
        r = r * (1 - val(d))
    return 1 - r


def named_scope(cfg, c_Z):
    """A named case's text (`target`: TAI-n, TAI-n-narrow) without the cuts of the West inputs out of its scope (configs/toy.yaml
    west.named_out: the inputs the dollar spec's TAI inputs with no rc.named row map to; D317): the case does not cut them (TAI, untargeted, still does). Applied after the case keys are attached (v4_text), so
    a key a channel attaches (fabtool) goes too. Any other text is returned as it is."""
    if c_Z.get("target") not in ("named", "named_narrow"):  # D333: target dc (the AI build-out's buyers) has no named-row scope
        return c_Z
    out = set((cfg.get("west") or {}).get("named_out") or [])
    return {k: v for k, v in c_Z.items() if k not in out}


def v4_twin_set(cfg) -> tuple:
    """The rows read from a twin under the configuration: ((row, twin), ...) for the listed channels' twins (<row>.v4) and, under
    model.west_fcc draft, FCC_ROWS (<row>.fcc). () under west_v4 [] and west_fcc off (a config without the keys)."""
    spec = v4_spec(cfg)
    out = [(r, f"{r}.v4") for c in v4_channels(cfg) for r in (spec[c] or {}).get("twins") or []]
    fcc = (cfg.get("model") or {}).get("west_fcc", False)
    assert fcc in (False, None, "draft"), f"model.west_fcc: {fcc!r} is not false or draft"
    if fcc == "draft":
        out += [(r, f"{r}.fcc") for r in FCC_ROWS]
    return tuple(dict(out).items())


def v4_inputs(cfg, channels=None) -> list:
    """The inputs the channels (default: those model.west_v4 lists) bring: their sites.hardware.*, site, sources.* and
    source_inputs.* additions."""
    spec = v4_spec(cfg)
    return list(
        dict.fromkeys(
            j
            for c in (v4_channels(cfg) if channels is None else channels)
            for path, add in ((spec[c] or {}).get("sites") or {}).items()
            if path.startswith(("hardware.", "source_inputs.", "sources.")) or path == "site"
            for j in add
        )
    )


def v4_rows(p, cfg):
    """p with each row of v4_twin_set(cfg) set to its twin (added where the row did not exist, so core.own_supply then finds a
    supply_own row), or p itself when there is none. Works on one draw or a batch: west.simulate and bwest.simulate both call it
    after derisk_rows. A listed channel whose twin row is missing is an error, not a silent fallback."""
    for j in v4_inputs(cfg):  # MOD-W2: an input a listed channel brings must have its rows (ROWS2's params/west_v4.csv)
        assert f"west.{j}.china_share" in p, f"model.west_v4: the rows of input {j} (west.{j}.*) are not in the parameter tables"
    rows = v4_twin_set(cfg)
    if not rows:
        return p
    out = copy.copy(p)
    for r, t in rows:
        assert t in p, f"model.west_v4 / west_fcc: the twin row {t} is not in the parameter tables (tonight/rows_needed_W.md)"
        out[r] = p[t]
    return out


def v4_ties(cfg) -> dict:
    """{twin: row} for every channel's twins and the .fcc twins ({group row: retal.TC.depth} is added by tied_rows): the ties hold
    whatever channels the v4 flag lists (this function and those it calls name no model setting, so tied_rows, which the China side's
    sampler reaches, names none: model.sides)."""
    out = {f"{r}.v4": r for d in v4_spec(cfg).values() for r in (d or {}).get("twins") or []}
    if v4_spec(cfg):
        out |= {f"{r}.fcc": r for r in FCC_ROWS}
    return out


def v4_group_rows(cfg) -> list:
    """The tc_depth_groups rows the v4 channels add that the config's own groups lack (retal.TC.depth.parts)."""
    own = _tc_groups(cfg)
    return list(dict.fromkeys(r for d in v4_spec(cfg).values() for r in ((d or {}).get("tc_depth_groups") or {}) if r not in own))


# --- the chip margin's path (MOD-W2; row CM1-D05) ---------------------------------------------------------------------------------
# model.west_margin_path: constant (default, the rule before): west.chip_margin at every date (the callers keep their own scalar
# arithmetic, so the default is bit for bit the rule before). drift (variant west_margin_drift): the margin is
# west.chip_margin + west.chip_margin_drift x years since 2027Q1 (the horizon's start), clamped to MARGIN_CLAMP (the verifier's
# condition (i)). The verifier prefers a reversion form, drift = -k x start with k ~ U(0, 0.3) a year, since two independent rows give
# paths that move away from zero in about a quarter of draws; that form is not built (one line here if adopted).
MARGIN_CLAMP = (-0.40, 0.25)
MARGIN_T0 = 2027.0


def margin_path(m0, drift, cfg, grid):
    """None under model.west_margin_path constant (the caller uses 1 + west.chip_margin as before); under drift, 1 + the clamped
    margin by step: shape (T,) for one draw (m0, drift numbers) or (T, N) for a batch (m0, drift arrays of N). `drift` is a callable
    returning the west.chip_margin_drift value(s), so the row is read only under drift."""
    form = (cfg.get("model") or {}).get("west_margin_path", "constant")
    assert form in ("constant", "drift"), f"model.west_margin_path: {form!r} is not constant or drift"
    if form == "constant":
        return None
    yrs = np.maximum(grid.year - MARGIN_T0, 0.0)
    return 1 + np.clip(np.multiply.outer(yrs, np.asarray(drift(), dtype=float)) + np.asarray(m0, dtype=float), *MARGIN_CLAMP)


def subtier_rows(p, cfg):
    """model.subtier_shares (block MT2). The inputs in west.effective_shares have a
    china_share defined as the effective share, sub-tier included; under west_nodes (west_mode sites, where the nodes are read) the
    allied nodes' Chinese feed of the same input would be cut again on the complement. net (the fix): the effective share E is split
    into the direct share D and the nodes' feed k = sum_n node.<n>.<j>.share x upstream, so that D + (1 - D) k = E: D = (E - k) /
    (1 - k), and where k > E, D = 0 and each node's upstream is scaled by E / k. A cascading cut then removes E, as the row states;
    one without cascade only D. additive (variant subtier_additive, the rule before; a config with no key): the rows as drawn.
    Returns p with the rows replaced (a copy of the same type) or p itself. Works on one draw or a batch (numbers or arrays):
    west.simulate and bwest.simulate both call it after share_rows."""
    m = cfg.get("model") or {}
    eff = (cfg.get("west") or {}).get("effective_shares") or []
    if m.get("subtier_shares", "additive") != "net" or not eff or not m.get("west_nodes") or m.get("west_mode", "segments") != "sites":
        return p
    nodes = list(cfg["west"].get("nodes", []))
    out = copy.copy(p)
    for j in eff:
        up = {n: p.get(f"node.{n}.{j}.upstream", p.get(f"node.{n}.upstream", 0.0)) for n in nodes if f"node.{n}.{j}.share" in p}
        if not up:
            continue
        k = sum(p[f"node.{n}.{j}.share"] * u for n, u in up.items())
        e = p[f"west.{j}.china_share"]
        out[f"west.{j}.china_share"] = np.maximum(0.0, (e - k) / np.maximum(1 - k, EPS))
        scale = np.where(k > e, e / np.maximum(k, EPS), 1.0)
        for n, u in up.items():
            out[f"node.{n}.{j}.upstream"] = u * scale
        if np.ndim(e) == 0:
            out[f"west.{j}.china_share"] = float(out[f"west.{j}.china_share"])
            for n in up:
                out[f"node.{n}.{j}.upstream"] = float(out[f"node.{n}.{j}.upstream"])
    return out


def cover_months(p, cfg, prefix, cover_scale):
    """A part's shared pool at t=0 in months of its own gross failures (D226). model.consumable_cover own (the
    default): a part with a row <prefix>.cover_months reads it directly, the stock an expert or a record can state; scaled (variant
    consumable_cover_scaled, the rule before), and any part without that row: stock.cover_months x its cover_scale. A setting missing
    from the config is scaled. Works on one draw or a batch (numbers or arrays): china._parts and bchina._part_static both call it."""
    ps = (cfg.get("model") or {}).get("parts_supply", "drawn")
    if ps not in ("drawn", "leak_all") and prefix in (cfg.get("china") or {}).get("parts_supply", {}).get("cover", ()):
        # model.parts_supply (D-RS-FADE-06a, 06e): a named parts-supply state sets the scanner spare parts' pool.
        # stocked: the drawn pool times parts.stocked.scale.<part> (the NL-trade-implied stockpile; the sub-leg of the leakage pin, 06k);
        # dry: stock.cover_months at its row low x cover_scale. Never drawn or blended.
        if ps == "stocked":
            own = f"{prefix}.cover_months"
            base = p[own] if (cfg.get("model") or {}).get("consumable_cover", "scaled") == "own" and own in p else p["stock.cover_months"] * cover_scale
            return base * p[f"parts.stocked.scale.{prefix.rsplit('.', 1)[-1]}"]
        if ps == "dry":
            return p["_rows"]["stock.cover_months"][0] * cover_scale
        raise ValueError(f"model.parts_supply: {ps!r} not in ('drawn', 'stocked', 'dry', 'leak_all')")
    own = f"{prefix}.cover_months"
    if (cfg.get("model") or {}).get("consumable_cover", "scaled") == "own" and own in p:
        return p[own]
    return p["stock.cover_months"] * cover_scale


# The chain-wide headroom rows whose binding product has a row of its own: model.hbm_headroom (D231).
# {scale row read under common: own row read under binding}.
BINDING_HEADROOM = {"hbm.headroom": "hbm.backend_headroom"}


def hbm_cap_on(cfg_model):
    """model.hbm_cap (D-RS-HBM-01): on (default, also when absent) the HBM groups enter the chain's bottleneck; off (export runs only,
    grid.build --set-model hbm_cap=off) they do not, so the HBM chain no longer caps China's AI-chip output, in the loop only: the t=0
    calibration keeps the capped basis (D-RS-HBM-01a). YAML reads on / off as True / False; any other value raises."""
    v = (cfg_model or {}).get("hbm_cap", "on")
    if v is True or v == "on":
        return True
    if v is False or v == "off":
        return False
    raise ValueError(f"model.hbm_cap must be on or off, got {v!r}")


def headroom_scale(p, cfg, gc):
    """The multiplier on a group's own headroom from its chain (the group's `headroom_scale` row; 1 without one). model.hbm_headroom
    binding (the default; D231): a chain whose scale row has an own binding row (BINDING_HEADROOM: the HBM chain,
    hbm.backend_headroom, B) is scaled so its tightest step's capacity at t=0 is B: B / the smallest <step>.headroom over the groups
    sharing the scale row, so each step's capacity is B x its multiplier / the smallest multiplier (the multipliers give only the
    steps' slack over the tightest). common (variant hbm_headroom_common, the rule before), and a config without the key: the scale
    row itself (hbm.headroom), each step at hbm.headroom x <step>.headroom. Works on one draw or a batch (numbers or arrays):
    china._groups and bchina._group_static both call it."""
    row = gc.get("headroom_scale")
    if row is None:
        return 1.0
    own = BINDING_HEADROOM.get(row)
    if (cfg.get("model") or {}).get("hbm_headroom", "common") == "binding" and own in p:
        steps = [p[f"{c.get('params', n)}.headroom"] for n, c in cfg["china"]["groups"].items() if c.get("headroom_scale") == row]
        lo = steps[0]
        for s in steps[1:]:
            lo = np.minimum(lo, s)
        return p[own] / lo
    return p[row]


# The inputs whose west.<j>.supply_own row is read only under a setting of their own: model.nd_magnet_supply
# (D224). Every other input with a supply_own row reads it under any west_supply other than common, as before.
OWN_SUPPLY = {"nd_magnet": "nd_magnet_supply"}


def own_supply(p, cfg, inputs):
    """The inputs whose own supply ratio (west.<j>.supply_own) west._sites and bwest._sites read in place of west.supply_slack x
    west.<j>.supply_ratio0 (under model.west_supply own, own_net or own_gate): those with a row, except an input of OWN_SUPPLY whose
    setting is not own (common, the rule before; a setting missing from the config is common). Works on one draw or a batch."""
    return [j for j in inputs if f"west.{j}.supply_own" in p and (j not in OWN_SUPPLY or cfg["model"].get(OWN_SUPPLY[j], "common") == "own")]


def _unread_curves(cfg: dict, params: Iterable[str]) -> dict[str, str]:
    """{curve.* row: why it is unread} (block TIDY): the yield-curve rows no segment of the configuration
    reads, mirroring china._curve and the scanner fade's kept() (china.py and bchina.py). The curves are read only under yield_map curves
    and service_fade subsystems, for the curved channels (overlay, focus, cd; split feeds overlay and focus) of the subsystem tables the
    groups use (the scanner table by model.scanner_table). Segments: ref, SMIC N+2 at the defect-limited operating point, always; logic,
    model.curve_ai (n2 | n3) at model.smic_op; hbm, model.curve_hbm (g4 | ai, the logic curve) under front_end_split pooled only
    (china.hbm_curve_share); rest, model.curve_rest (n28 | n16) under fleet_split. Overlay reads the columns of model.overlay_mode
    (overlay_rss | overlay_lin), and the N+2 and N+3 overlay D50 the operating point's (_defect | _litho)."""
    m = cfg.get("model") or {}
    rows = [p for p in params if p.startswith("curve.")]
    if not rows:
        return {}
    if m.get("yield_map", "node_x") != "curves":
        return {p: "model.yield_map: node_x reads every scanner channel as one exponent, on no yield curve" for p in rows}
    if m.get("service_fade", "single") != "subsystems":
        return {p: "model.service_fade: single reads no subsystem table, so no curved channel" for p in rows}
    ch = cfg.get("china") or {}
    channels: set[str] = set()
    for gc in (ch.get("groups") or {}).values():
        tabs = gc.get("subsystems")
        tab = tabs.get(m.get("scanner_table", "q1")) if isinstance(tabs, dict) else tabs
        for entry in (ch.get("subsystems") or {}).get(tab, []) if tab else []:
            channels |= {"split": {"overlay", "focus"}}.get(entry[1], {entry[1]}) & {"overlay", "focus", "cd"}
    if not channels:
        return {p: f"model.scanner_table: {m.get('scanner_table', 'q1')} reads a table with no curved channel (overlay, focus, cd)" for p in rows}
    ai, op = m.get("curve_ai", "n2"), m.get("smic_op", "defect")
    segs = [("n2", "defect"), (ai, op)]
    if m.get("front_end_split", "pooled") != "split":
        hbm = m.get("curve_hbm", "g4")
        segs.append((ai if hbm == "ai" else hbm, op))
    if m.get("fleet_split"):
        segs.append((m.get("curve_rest", "n28"), op))
    ov = "overlay_lin" if m.get("overlay_mode", "rss") == "linear" else "overlay_rss"
    read: set[str] = set()
    for node, o in segs:
        for c in channels:
            c = ov if c == "overlay" else c
            read |= {f"curve.{node}.{c}_{o}.d50" if node in ("n2", "n3") and c == ov else f"curve.{node}.{c}.d50", f"curve.{node}.{c}.beta"}
    nodes = {n for n, _ in segs}
    out: dict[str, str] = {}
    for p in rows:
        if p in read:
            continue
        node, rest = p.split(".", 2)[1:]
        if node not in nodes:
            out[p] = {
                "g4": (
                    "model.front_end_split: split reads no scanner on the HBM curve"
                    if m.get("front_end_split", "pooled") == "split"
                    else "model.curve_hbm: ai reads CXMT's share on the AI logic curve, not CXMT G4"
                ),
                "n28": "model.curve_rest: n16 reads the rest of the fleet on the 16/14nm curve"
                if m.get("fleet_split")
                else "model.fleet_split: false has no rest segment, so no mature-node curve",
                "n16": "model.curve_rest: n28 reads the rest of the fleet on the 28nm curve"
                if m.get("fleet_split")
                else "model.fleet_split: false has no rest segment, so no mature-node curve",
            }.get(node, f"model.curve_ai: {ai} reads the AI logic lines on curve.{ai}.* (SMIC N+2 is the reference curve)")
        elif rest.split(".")[0].split("_")[0] not in channels:
            out[p] = f"model.scanner_table: {m.get('scanner_table', 'q1')} reads no {rest.split('.')[0]} channel"
        elif rest.startswith("overlay_") and not rest.startswith(ov):
            out[p] = f"model.overlay_mode: {m.get('overlay_mode', 'rss')} reads the {ov} columns"
        else:
            out[p] = f"model.smic_op: {op} reads SMIC's overlay D50 at the {op} operating point (the reference curve at defect)"
    return out


# D-RS-AL-01b: the label of a row that sets a reported line but not compute or months (it stays out of the screens, which score
# those); unread_rows's reason carries it, and screened / the decision brief print it in place of "unread"
PARTLY_READ = "not read by compute or months"


def unread_label(why: str) -> str:
    """'not read by compute or months' for a row PARTLY_READ (D-RS-AL-01b), else 'unread'."""
    return PARTLY_READ if PARTLY_READ in why else "unread"


def unread_rows(cfg: dict, params: Iterable[str]) -> dict[str, str]:
    """{row: why the configuration does not read it}, for the rows in `params` (the parameter tables' names). The rules, setting by
    setting, are in pipeline.reports.unread (which re-exports this function)."""
    params = set(params)
    m = cfg.get("model") or {}
    out: dict[str, str] = {}
    for j, key in SPLIT_SHARES.items():
        if m.get(key, "joint") == "split":
            out[f"west.{j}.china_share"] = f"model.{key}: split draws west.{j}.exposure x west.{j}.origin_share in its place"
        else:
            out[f"west.{j}.exposure"] = f"model.{key}: joint reads west.{j}.china_share as one judgement"
    for j, key in OWN_SUPPLY.items():
        if m.get(key, "common") == "own" and m.get("west_supply", "common") != "common":
            out[f"west.{j}.supply_ratio0"] = f"model.{key}: own reads west.{j}.supply_own (its own supply ratio) in its place"
        else:
            out[f"west.{j}.supply_own"] = f"model.{key}: common reads west.supply_slack x west.{j}.supply_ratio0"
    if m.get("west_supply", "common") == "common":  # FX4: the common pool reads no input's own rows
        for p in params:
            hit = re.fullmatch(r"west\.(\w+)\.(supply_own|spare_china)", p)
            if hit and p not in out:
                out[p] = f"model.west_supply: common reads west.supply_slack x west.{hit[1]}.supply_ratio0 and west.spare_china_share"
    own = m.get("import_rate", "relative") == "own"
    for p in params:
        if p.endswith(".rate_q"):
            g = p[: -len(".rate_q")]
            if own:
                out[f"{g}.M0_rel"] = f"model.import_rate: own reads {g}.rate_q (the group's own import rate) in its place"
            else:
                out[p] = f"model.import_rate: relative reads {g}.M0_rel"
    # block HIP (china.buildout_on, the same test): under hbm_import_pace buildout an HBM group's imports follow its chain's capacity
    # path (<chain>.growth_q) x <g>.build_rel, so M0_rel is unread; under flat (the rule before, no key or no growth path) build_rel
    # is unread
    buildout = m.get("hbm_import_pace", "flat") == "buildout" and m.get("baseline_growth") in (True, "chain")
    for name, gc in ((cfg.get("china") or {}).get("groups") or {}).items():
        g = gc.get("params", name)
        if gc.get("chain") != "hbm" or f"{g}.M0" in params or f"{g}.A_rel_start" not in params:
            continue
        if buildout and "growth" in gc:
            out[f"{g}.M0_rel"] = f"model.hbm_import_pace: buildout reads {gc['growth']}.growth_q's path x {g}.build_rel (the HBM line's build-out) in its place"
        else:
            out[f"{g}.build_rel"] = "model.hbm_import_pace: flat reads the group's M0_rel x lithography's import rate, not the HBM build-out"
    # block HBC (china.hbm_beta_read, the same test): under hbm_beta none an HBM group's kappa does not read the logic shortfall, so
    # its <group>.beta row is unread; under logic (the rule before, or no key) every group reads its beta
    if m.get("hbm_beta", "logic") != "logic":
        for name, gc in ((cfg.get("china") or {}).get("groups") or {}).items():
            g = gc.get("params", name)
            if gc.get("chain") == "hbm" and f"{g}.beta" in params:
                out[f"{g}.beta"] = "model.hbm_beta: none: the HBM group's kappa does not read the logic scanners' shortfall (beta x down = 0)"
    # block RFP (china.dom_pace_on): under rf_ramp pace a part with a <part>.dom_pace row moves at that pace, so its dom_end_yr is
    # unread; under endpoints (the rule before, or no key) the pace rows are unread
    pace = m.get("rf_ramp", "endpoints") == "pace"
    for p in params:
        if p.endswith(".dom_pace"):
            part = p[: -len(".dom_pace")]
            if pace:
                out[f"{part}.dom_end_yr"] = f"model.rf_ramp: pace reads {part}.dom_pace (the share's pace a year) in its place"
            else:
                out[p] = f"model.rf_ramp: endpoints reads {part}.dom_end_yr (the ramp's end year), not a pace"
    if m.get("tc_depth", "shared") != "split":
        for row in _tc_groups(cfg):
            out[row] = "model.tc_depth: shared reads retal.TC.depth for every input"
    if m.get("tc_cells", "shared") != "own":  # MT2 (AR8b M2): under tc_depth split the cells read the shared depth unless own
        out[TC_CELLS_ROW] = "model.tc_cells: shared reads retal.TC.depth for the cells (battery)"
    # MT2 (AR8b M2), block CGH: conv.chip_growth_tool_share is read only by the roadmap slip (chip_growth_cut) and chip_growth_hbm logic
    # (the default since block CGH; china.simulate applies it under bottleneck_mode min only)
    if m.get("chip_growth_cut", "none") == "none" and (m.get("chip_growth_hbm", "all") != "logic" or m.get("bottleneck_mode", "min") != "min"):
        out["conv.chip_growth_tool_share"] = (
            "model.chip_growth_cut: none and chip_growth_hbm: all (or logic outside bottleneck_mode min) read no tool share of chip growth"
        )
    # chip_gain_form (lane wafer pilz-5; china.split_gain): the factor rows are read only under factors, which reads neither the lumped
    # rate nor its tool share
    if m.get("chip_gain_form", "lumped") == "factors":
        for row in ("conv.chip_growth_q", "conv.chip_growth_tool_share"):
            out[row] = "model.chip_gain_form: factors reads compute per chip made from its factor rows (china.split_gain), not the lumped rate"
    else:
        for row in params:
            if row.startswith("split.") and row.split(".")[1] in ("ai_share", "die_yield", "pkg_yield", "per_area"):
                out[row] = "model.chip_gain_form: lumped reads compute per chip made from conv.chip_growth_q, not the factor rows"
    # D-PILZ-CHIPGAIN-01 / -02: the chip-series rates are read only under chip_growth_basis series (which reads them in place of
    # conv.chip_growth_q); the four-die packaging rows only under pkg_penalty four_die
    if m.get("chip_growth_basis", "flat") == "series":
        out["conv.chip_growth_q"] = "model.chip_growth_basis: series reads conv.chipser.near_q and conv.chipser.late_q in its place"
    else:
        for row in ("conv.chipser.near_q", "conv.chipser.late_q"):
            out[row] = "model.chip_growth_basis: flat reads conv.chip_growth_q"
    if m.get("pkg_penalty", "none") != "four_die":
        for row in ("conv.pkg4.loss", "conv.pkg4.start_yr", "conv.pkg4.ramp_q", "conv.pkg4.huawei_share"):
            out[row] = "model.pkg_penalty: none applies no packaging-yield penalty"
    # block DR: the demand response's rows are read only under demand_response on, the compliant cards' starting stock only under
    # compliant_stock0 in
    if m.get("demand_response", "off") not in ("on", True):
        for row in ("nonfab.licensed.kappa", "nonfab.response.lag_q", "nonfab.smuggled.e_short"):
            out[row] = "model.demand_response: off has no demand-side response to the cut"
    if m.get("compliant_stock0", "none") != "in":
        out["conv.compliant_stock0"] = "model.compliant_stock0: none leaves the 2025-26 compliant cards out of the starting stock"
    # block SPL: under front_end_split split no scanner is read on the HBM curve (china.hbm_curve_share), so the CXMT share is unread,
    # unless the logic chain's near pool reads it (block TIDY: near_split split under fleet_split, china.near_cxmt_share)
    if m.get("front_end_split", "pooled") == "split" and not (m.get("near_split", "pooled") == "split" and m.get("fleet_split")):
        out["fleet.logic.ai_hbm_share"] = (
            "model.front_end_split: split reads the AI subfleet's scanners on the AI logic curve alone "
            "(CXMT's DRAM share drops out), and near_split pooled (or no fleet split) keeps the whole near pool"
        )
    # block MEMT: under memory_tiers with mem_value share the inference value is read from the prefill share and the decode value
    # (china._alt_value), so mem.alt_inference_value is unread; otherwise (constant, the rule before, or no memory tiers) those two are unread
    if m.get("memory_tiers") and m.get("mem_value", "constant") == "share":
        out["mem.alt_inference_value"] = (
            "model.mem_value: share reads a capacity-tier chip's inference value from mem.alt_prefill_share "
            "and mem.alt_decode_value (by the tier's share of the chips), not one constant"
        )
    else:
        for row in ("mem.alt_prefill_share", "mem.alt_decode_value"):
            out[row] = "model.mem_value: constant (or no memory tiers) reads one constant inference value, mem.alt_inference_value"
    # FX13 (AR13 F3(b)): the bound on the leased share of the FU starting stock is read only under stock_def fu with rent_fu_bound record,
    # at the configuration's threshold
    tier = m.get("fu_threshold", "T2k")
    for t in ("T1k", "T2k", "T10k"):
        if m.get("stock_def", "all") not in ("fu", "fu_pen") or m.get("rent_fu_bound", "one") != "record":
            out[f"conv.fu.rent_share_max.{t}"] = "model.rent_fu_bound: one (or stock_def all) bounds the leased share of the starting stock at 1"
        elif t != tier:
            out[f"conv.fu.rent_share_max.{t}"] = f"model.fu_threshold: {tier} reads conv.fu.rent_share_max.{tier}"
    # D-PILZ-ALLCOMPUTE-02: the small-cluster discount is read only under stock_def fu_pen (china.stock_pen)
    if m.get("stock_def", "all") != "fu_pen":
        out["conv.small_cluster_value"] = "model.stock_def: fu and all read no discount on the chips outside the frontier-usable stock"
    # D-PILZ-MERGE-ALLCOMPUTE-01: under fu_pen, model.small_cluster_d picks the row (row) or a conditional scenario's rows (s1..s3)
    from .china import SCV_ROWS
    sd, scd = m.get("stock_def", "all"), m.get("small_cluster_d", "row")
    read = set(SCV_ROWS.get(scd, ())) if sd == "fu_pen" else set()
    for r in sorted(set().union(*SCV_ROWS.values()) - read):
        out.setdefault(r, f"model.stock_def: {sd} reads no small-cluster value" if sd != "fu_pen" else
                       f"model.small_cluster_d: {scd} does not read this row (s1..s3 read their conv.scv rows, row conv.small_cluster_value)")
    # D-PILZ-MERGE-MIRROR-01: the US large-cluster share rows are read only under model.us_stock_mirror on with stock_def fu or fu_pen
    # (west_core.mirror_factor); under fu_pen the comparisons read the same d rows China reads (conv.small_cluster_value under
    # small_cluster_d row, the scenario's conv.scv rows under s1..s3: west_core.mirror_d, D-PILZ-MERGE-INTEG-01)
    if m.get("us_stock_mirror", "off") not in ("on", True) or m.get("stock_def", "all") not in ("fu", "fu_pen") or m.get("fu_threshold", "T2k") != "T2k":
        for y in MIRROR_YEARS:
            out[f"west_core.us_fu_share.T2k.{y}"] = "model.us_stock_mirror: off (or stock_def all, or a threshold other than T2k, which west_core.mirror_factor refuses) reads no US large-cluster share"
    # v3 change 1 (D-HC-61; china.runoff_table): the rented run-off's rows are read only under model.rented_runoff other than none (the
    # rule before, or no key); grandfather reads no wind-down, wind no contract term, and neither the branch's draw
    ro = m.get("rented_runoff", "none")
    ro_rows = {
        "nonfab.rented.runoff_now": ("none",),
        "nonfab.rented.runoff_gf_prob": ("none", "grandfather", "wind"),
        "nonfab.rented.runoff_gf_u": ("none", "grandfather", "wind"),
        "nonfab.rented.wind_q": ("none", "grandfather"),
        "nonfab.rented.contract_term_q": ("none", "wind"),
    }
    for row, modes in ro_rows.items():
        if ro in modes and row in params:
            out[row] = f"model.rented_runoff: {ro} " + (
                "removes the covered leased pool at once"
                if ro == "none"
                else "forces the branch"
                if row.endswith(("_prob", "_u"))
                else "reads the other branch's run-off"
            )
    # D-RS-USS-01 (model/us_migration.py): the US-site migration's rows are read only under rented_us_migration share, and
    # then only the named state of m that model.rented_us_migr_m selects
    usm_mode, usm_state = m.get("rented_us_migration", "none"), m.get("rented_us_migr_m", "quarter")
    for st in ("zero", "quarter", "half", "cts", "drawn"):  # model.us_migration.STATES (drawn: D-PILZ-MERGE-REMOTE-01)
        row = f"nonfab.rented.us_migr.m_{st}"
        if row in params and (usm_mode != "share" or st != usm_state):
            out[row] = (
                f"model.rented_us_migration: {usm_mode} has no US-site migration"
                if usm_mode != "share"
                else f"model.rented_us_migr_m: {usm_state} reads nonfab.rented.us_migr.m_{usm_state}"
            )
    for row in ("nonfab.rented.us_migr.lag_q", "nonfab.rented.us_migr.ramp_q"):
        if row in params and usm_mode != "share":
            out[row] = f"model.rented_us_migration: {usm_mode} has no US-site migration"
    # v3 change 3 (D-HC-63; derisk_rows): under west_derisk none the .derisk twins are unread; under invest, stock or both the rows they
    # replace are read in their twins' place, and the other twins stay unread
    dset = derisk_set(cfg)
    for rows in DERISK_ROWS.values():
        for row in rows:
            if row in dset:
                out[row] = f"model.west_derisk: {m.get('west_derisk', 'none')} reads {row}.derisk (the de-risking twin) in its place"
            elif f"{row}.derisk" in params:
                out[f"{row}.derisk"] = f"model.west_derisk: {m.get('west_derisk', 'none')} reads {row} itself, not its de-risking twin"
    # v4 West channels (core.v4_rows, v4_cfg): a twin is unread unless its channel is listed, and then its row is unread in its place;
    # the rows of an input only a channel brings (west.<j>.* for j in its sites.hardware, site, sources or source_inputs lists; a reason
    # set earlier, e.g. west_supply common's, is kept) and the group rows only a channel adds
    # (retal.TC.depth.parts) are unread unless it is listed (the group rows also need tc_depth split)
    on, v4 = set(v4_channels(cfg)), v4_spec(cfg)
    read_twins = dict(v4_twin_set(cfg))
    listed = f"model.west_v4: {'+'.join(sorted(on)) or 'none'}"  # one word after the colon (core.screened reads it)
    for c, d in v4.items():
        d = d or {}
        for row in d.get("twins") or []:
            if row in read_twins:
                out[row] = f"{listed} reads {row}.v4 (channel {c}'s twin) in its place"
            elif f"{row}.v4" in params:
                out[f"{row}.v4"] = f"{listed} does not list {c}: reads {row} itself, not its v4 twin"
        if c in on:
            continue
        new = set(v4_inputs(cfg, [c]))
        for p in params:
            hit = re.fullmatch(r"west\.(\w+)\.\w+", p)
            if hit and hit[1] in new:
                out.setdefault(p, f"{listed} does not list {c}, the only channel that makes {hit[1]} an input")
    grows = v4_group_rows(cfg)
    merged = _tc_groups(v4_cfg(cfg))
    for row in grows:
        if row not in merged:
            out[row] = f"{listed} lists no channel with the group row {row}"
        elif m.get("tc_depth", "shared") != "split":
            out[row] = "model.tc_depth: shared reads retal.TC.depth for every input"
    # retaliation build S4 (west._sites): the tool gate's rows (change 2b) are read only under west_tool_gate on, the named buyers'
    # shares (change 3) only under west_buyer_target on (channel tai_chips' input rows follow the v4 rule above)
    # The tool gate's rows also need a listed channel that attaches `fabtool` by case; the S4 cases' depth rows (retal.TCB.*,
    # retal.TAI.depth) are read only by a registered text naming them or a listed channel's case entry under west_v4_by_case for a
    # case some registered text carries
    by_case = m.get("west_v4_by_case", False)
    entries = {c: ((v4[c] or {}).get("cases") or {}) for c in on if by_case}
    attach_tool = any("fabtool" in e for es in entries.values() for e in es.values())
    texts = [
        t for b in cfg.values() if isinstance(b, dict) and isinstance(b.get("retaliation"), dict) for t in b["retaliation"].values() if isinstance(t, dict)
    ]
    flat = lambda v: v if isinstance(v, list) else [v]  # noqa: E731  (D333: a stacked depth is a list)
    named_rows = {x for t in texts for v in t.values() for x in flat(v) if isinstance(x, str)}
    cases_on = {t.get("case") for t in texts} - {None}
    named_rows |= {x for es in entries.values() for k, e in es.items() if k in cases_on for v in e.values() for x in flat(v) if isinstance(x, str)}
    for p in params:
        if p.startswith("west.fabtool.") and (m.get("west_tool_gate", "off") not in ("on", True) or not attach_tool):
            out[p] = "model.west_tool_gate: off, or no listed channel attaches fabtool by case: no tool gate on the chips layer"
        if re.match(r"retal\.(TCB|TAI|C1)\.", p) and p not in named_rows:  # C1: D333's art. 4 row
            out[p] = f"{listed} reads no S4 case row unless a registered retaliation text (or a listed channel's case entry) names it"
        if re.fullmatch(r"west\.(\w+\.)?named_share(\.narrow)?", p) and m.get("west_buyer_target", "off") not in ("on", True):
            out[p] = "model.west_buyer_target: off names no buyers (a text with target is refused)"
    # D323 (S6 wiring): no run reads a v2 row's own draw. Under v1 the West mirrors read as registered; under v2 each
    # mapped row is still drawn on its own stream (still read), re-ranged to the v2 row's low | central | high, so the v2 row lends its
    # range only
    v2 = m.get("retal_rows", "v1") == "v2"
    for v2row in set(retal_mapped(cfg).values()):
        if v2row in params:
            out[v2row] = (
                "model.retal_rows: v2 reads its range only (each mapped row keeps its own draw)"
                if v2
                else "model.retal_rows: v1 reads the West mirrors as registered, not the v2 rows"
            )
    for row in FCC_ROWS:
        if row in read_twins:
            out[row] = f"model.west_fcc: draft reads {row}.fcc in its place"
        elif f"{row}.fcc" in params:
            out[f"{row}.fcc"] = "model.west_fcc: false reads no FCC-draft twin"
    # v3 allies proposals 4 and 5 (D-HC-64; model/reach.py own_service_row, cb_compliance): under service_reach q8 with a reach table
    # and imposed_service_row compliance (the default) the phase-2 imposed servicing is read from scenario.service_compliance.imposed,
    # so scenario.service_denial.imposed is unread; otherwise (denial, the rule before; broad; no reach table) the compliance row is
    # unread unless cb_service_compliance drawn reads it on the C-B route
    reach_on = m.get("service_reach", "broad") == "q8" and m.get("bill_text", "S4281") in svc_reach.TEXTS  # as reach.on
    if reach_on and m.get("imposed_service_row", "denial") == "compliance":
        if "scenario.service_denial.imposed" in params:
            out["scenario.service_denial.imposed"] = (
                "model.imposed_service_row: compliance reads scenario.service_compliance.imposed in its place under service_reach q8"
            )
    elif not (reach_on and m.get("cb_service_compliance", "full") == "drawn") and "scenario.service_compliance.imposed" in params:
        out["scenario.service_compliance.imposed"] = (
            "model.imposed_service_row: denial (or service_reach broad, or no reach table) "
            "reads scenario.service_denial.imposed, and cb_service_compliance full reads no "
            "compliance row"
        )
    # QV (AR13 F2(c)): the record's floor on the scanners' uptime is read only under litho_uptime_floor record
    if m.get("litho_uptime_floor", "off") != "record":
        for row in ("litho.uptime_floor", "litho.uptime_floor_q"):
            out[row] = "model.litho_uptime_floor: off puts no floor on the scanners' uptime"
    out.update(_unread_curves(cfg, params))  # block TIDY: every yield-curve row the configuration's segments do not read
    # MT2 (AR8b M2, M3): the chucks follow their vendors only where the etch group is split by vendor (tool_vendors other than lever)
    if m.get("esc_follow_vendors") and m.get("tool_vendors", "lever") != "lever":
        out["etch.esc.lever"] = "model.esc_follow_vendors: true reads each chuck's vendor lever (tool_vendors share), not etch.esc.lever"
    own_cover = m.get("consumable_cover", "scaled") == "own"
    for p in params:
        if p.endswith(".cover_months") and p != "stock.cover_months":
            part = p[: -len(".cover_months")]
            if own_cover:
                out[f"{part}.cover_scale"] = f"model.consumable_cover: own reads {p} (the part's own stock cover) in its place"
            else:
                out[p] = f"model.consumable_cover: scaled reads stock.cover_months x {part}.cover_scale"
    for row, own in BINDING_HEADROOM.items():
        if m.get("hbm_headroom", "common") == "binding" and own in params:
            out[row] = f"model.hbm_headroom: binding reads {own} (the chain's capacity at its tightest step) in its place"
        else:
            out[own] = f"model.hbm_headroom: common reads {row} x each step's headroom"
    # The service fade's two forms and the drift rows' two draws read different rows.
    groups = (cfg.get("china") or {}).get("groups") or {}
    if m.get("service_fade", "single") == "subsystems":
        tabled = [gc.get("params", g) for g, gc in groups.items() if gc.get("subsystems")]
        heads = tabled + (["default.group"] if groups and len(tabled) == len(groups) else [])
        for g in heads:
            for k in ("service_loss", "service_tau_q", "service_recover", "service_learn_q"):
                out[f"{g}.{k}"] = "model.service_fade: subsystems reads the subsystem table (svc.*), not the single multiplier's rows"
        if m.get("drift_draws", "uniform_indep") == "common":
            for p in params:
                if p.startswith("svc.") and p.endswith(".drift_q"):
                    out[p] = "model.drift_draws: common reads the row's table values x svc.<table>.<sub>.dev x svc.severity.*, not its draw"
        elif m.get("drift_draws") == "copula":
            for p in params:
                if p.startswith("svc.") and p.endswith(".dev"):
                    out[p] = "model.drift_draws: copula reads each svc.*.drift_q's own draw, coupled through svc.severity.* (no deviation row)"
        else:
            for p in params:
                if p.startswith("svc.severity.") or (p.startswith("svc.") and p.endswith(".dev")):
                    out[p] = "model.drift_draws: independent reads each svc.*.drift_q as drawn (no severity factor or deviation)"
        for gc in groups.values():  # a group whose subsystems name a table per model.scanner_table reads only the chosen one
            tabs = gc.get("subsystems")
            if isinstance(tabs, dict):
                chosen = tabs.get(m.get("scanner_table", "q1"))
                for other in set(tabs.values()) - {chosen}:
                    for p in params:
                        if p.startswith(f"svc.{other}.") and p.endswith((".drift_q", ".dev")):
                            out[p] = f"model.scanner_table: {m.get('scanner_table', 'q1')} reads svc.{chosen}.*, not this table's drift"
        cs = (cfg.get("china") or {}).get("setup") or {}
        if m.get("setup_mode", "recal") == "event" and cs:
            for sub in (cs.get("yield"), cs.get("uptime")):
                for k in ("drift_q", "dev"):  # MT2 (AR8b M2): the rows' deviation too (read only under drift_draws common)
                    out[f"svc.{cs['table']}.{sub}.{k}"] = "model.setup_mode: event reads lambda x per-event loss x p in its place"
        if m.get("fade_floor", "none") != "row":
            for p in params:
                if p.startswith("svc.") and p.endswith(".floor"):
                    out[p] = "model.fade_floor: none (no floor on an unserviced tool's output)"
    elif groups:
        for p in params:
            if p.startswith("svc."):
                out[p] = "model.service_fade: single reads <group>.service_loss and service_tau_q, not the subsystem tables"
    if m.get("leaky_cuts"):  # model.leak_scope reads one row for goods (goods, all) or one per class
        if m.get("leak_scope", "all") == "class":
            out["scenario.cut_effectiveness"] = "model.leak_scope: class reads scenario.cut_effectiveness.tool / .part / .service in its place"
        else:
            for k in ("tool", "part", "service"):
                out[f"scenario.cut_effectiveness.{k}"] = f"model.leak_scope: {m.get('leak_scope', 'all')} reads the one row scenario.cut_effectiveness"
    for p in params:  # rows no model code reads under any setting
        if re.fullmatch(r"west\.\w+\.japan_share", p):
            out[p] = "model.west_nodes: true reads node.JP.* (the Japanese plants' upstream); no model code reads west.<j>.japan_share since phase 3"
    if m.get("leak_runoff", "exponential") == "step":
        out["ally.leakage.decay_q"] = "model.leak_runoff: step reads ally.leakage.window_q (the grandfather window) in its place"
    else:
        out["ally.leakage.window_q"] = "model.leak_runoff: exponential reads ally.leakage.decay_q"
    # OWN: the owned-offshore shares are read only by the in-memory OWNER variant of the runners (owner_runner.py);
    # under model.west_owner origin (the default, and the only value the model knows) no run draws on them
    if m.get("west_owner", "origin") == "origin":
        for p in params:
            if re.fullmatch(r"west\.\w+\.owned_offshore_share(\.all)?", p):
                out[p] = "model.west_owner: origin reads no owned_offshore_share row (OWNER is the runners' in-memory variant)"
    # block LU (model/cert.py): the 1980i record's rows on the value basis (default) or as <row>.leak_units under model.leak_rows units;
    # the C-B floor rows are read only under model.imposed_leak_floor on (NL's and its twin; JP's only under scope all)
    units = m.get("leak_rows", "value") == "units"
    floor = m.get("imposed_leak_floor", "off") not in ("off", False)
    for row in ("ally.leakage_ca.NL", "ally.leak_floor_cb.NL"):
        if units:
            out[row] = f"model.leak_rows: units reads {row}.leak_units in its place"
        else:
            out[f"{row}.leak_units"] = f"model.leak_rows: value reads {row} (the value basis of the 1980i record)"
    if not floor:
        for row in ("ally.leak_floor_cb.NL", "ally.leak_floor_cb.NL.leak_units", "ally.leak_floor_cb.JP"):
            out[row] = "model.imposed_leak_floor: off sets no floor after the window on the C-B route"
    elif m.get("imposed_leak_floor_scope", "all") == "NL":
        out["ally.leak_floor_cb.JP"] = "model.imposed_leak_floor_scope: NL floors the Dutch lever only"
    # D360 (W2-10; west.reroute_clock): the rerouting clock's rows are read only under model.west_reroute clock (the default; instant,
    # the rule before, or no key, reroutes at once), and not for an input whose reroute row is read from a v4 twin (1 - reach)
    clock = m.get("west_reroute", "instant") == "clock"
    twins = {r for r, _ in v4_twin_set(cfg)} if clock else set()
    for p in params:
        hit = re.fullmatch(r"west\.(\w+)\.reroute(_lag)?_q", p)
        if hit and hit[1] == "fabtool":  # the toolmakers' parts clock (tool_weekly) is its own, read under either
            continue
        if hit and not clock:
            out[p] = "model.west_reroute: instant gives the full rerouted share from the cut's first step (no clock)"
        elif hit and f"west.{hit[1]}.reroute" in twins:
            out[p] = f"model.west_v4: west.{hit[1]}.reroute is read from its v4 twin (1 - reach: supply never interrupted), which takes no clock"
    # D-RS-B1-05: the v2 twins and the West power scale are read by pipeline.restructure.b1_run only (the v2
    # states' West runs), never by a model run
    for p in params:
        if p.startswith("west.v2s.") or p == "west.P_W0_gw":
            out[p] = "model.b1_rows: pipeline reads them in the v2 states' West runs (pipeline.restructure.b1_run), no model run does"
    # D-RS-C2-14: the West core's rows (params/west_core.csv) are read only under model.west_core stockflow (the default); under
    # buildout (variant west_core_buildout) none is; under west_core_power margin the end-2026 power row is not
    core_on = m.get("west_core", "buildout") == "stockflow"
    # D-RS-AL-01, -01b: under anchored k = (1 + west.chip_margin) x GW0 / rated need, so GW and every cohort's kW scale together:
    # gw0.us and kW per chip cancel, exact to rounding (<= 3e-14 relative), from compute, months and binding (the power path's end-2026
    # scale is west.chip_margin); gw0.us still sets the reported GW lines (installed_power, power_short), so it is labelled "not read
    # by compute or months" (PARTLY_READ), not unread; kW reaches only the diagnostics (kw_scale, need_gw_end2026_rated): unread.
    # margin (GW0 = rated need / (1 + margin)): gw0.us unread, kW not read by compute or months. evidence reads both. Rows no grid
    # output reads under any power setting: b300e_per_wafer.* (the wafers diagnostic) and, under west_core_scope west,
    # us_flow_ratio.* (the US region only). The screens score compute and months, so they leave all of these out.
    power = m.get("west_core_power", "anchored")
    us_scope = m.get("west_core_scope", "west") == "us"
    for p in params:
        if p.startswith("west_core.") and not core_on:
            out[p] = "model.west_core: buildout reads none of the West core's rows (the build-out block alone)"
        elif not core_on:
            continue
        elif p == "west_core.gw0.us" and power == "margin":
            out[p] = "model.west_core_power: margin sets GW0 from the stock's rated need, not from the row"
        elif p == "west_core.gw0.us" and power == "anchored":
            out[p] = (
                f"model.west_core_power: anchored: {PARTLY_READ}; it sets only the reported GW lines (installed_power, "
                "power_short): compute, months and binding take their end-2026 power scale from west.chip_margin"
            )
        elif p.startswith("west_core.kw_per_") and power == "anchored":
            out[p] = (
                "model.west_core_power: anchored rescales every cohort's kW to (1 + west.chip_margin) x GW0, so the row "
                "cancels from every output (read only by the diagnostics kw_scale, need_gw_end2026_rated)"
            )
        elif p.startswith("west_core.kw_per_") and power == "margin":
            out[p] = f"model.west_core_power: margin: {PARTLY_READ}; it sets only the reported GW lines (GW0 = rated need / (1 + margin))"
        elif p.startswith("west_core.b300e_per_wafer."):
            out[p] = "model.west_core: stockflow reads it for the wafers diagnostic only (implied TSMC logic wafers), no grid output"
        elif p.startswith("west_core.us_flow_ratio.") and not us_scope:
            out[p] = (
                "model.west_core_scope: west reads the West region's share (us_share + allies_share); the US flow ratio "
                "moves only the US region (scope us, the CTS comparison)"
            )
    # FIX-085 (review ADJ-52): sorted by row name; `params` is a set, so the insertion order above follows the hash seed
    return {k: out[k] for k in sorted(out) if k in params}


def screen_ties(cfg, r):
    """{row: anchor}: the ties a screen applies (tied_rows), both rows in `r` (ranged(table)) and both read by the configuration. A tie
    whose row is unread moves nothing (the row stays out of the design); a tie whose anchor is unread leaves the row a factor of its
    own (v3 night checks, D-HC-63/64): the anchor is no factor, so the row would otherwise never move. Under the defaults that is
    scenario.service_compliance.imposed (its anchor scenario.service_denial.imposed unread under imposed_service_row compliance), and
    under west_derisk invest, stock or both each read .derisk twin (its row unread)."""
    un = unread_rows(cfg, r)
    return {k: a for k, a in tied_rows(cfg).items() if k in r and a in r and k not in un and a not in un}


def screened(cfg, r):
    """{row: why it is not a factor} for the sensitivity screens (Morris, Sobol), over the
    rows of `r` (ranged(table)): a row the configuration does not read (unread_rows) is no factor ("unread under <setting>"; "not
    read by compute or months under <setting>" for a row that sets a reported line only, D-RS-AL-01b); a row drawn at a read
    anchor's quantile (screen_ties) is no factor of its own ("tied to <anchor>"): it moves with its anchor, as the model draws it
    (screen_columns)."""
    out = {k: f"{unread_label(why)} under " + re.match(r"model\.\w+: \w+", why)[0] for k, why in unread_rows(cfg, r).items()}
    out.update({k: f"tied to {a}" for k, a in screen_ties(cfg, r).items()})
    return out


def screen_columns(cfg, r, names, X):
    """(names, X) with every tied row of `screened` appended as a column at its anchor's quantile in its own range (`tie`), where
    the anchor is among `names`: the design a screen runs the model on. A tied row whose anchor is not a factor, and an unread row,
    stay at their centrals (values)."""
    col = {k: X[:, j] for j, k in enumerate(names)}
    tied = {k: a for k, a in screen_ties(cfg, r).items() if a in col and k not in col}
    tie(col, r, tied)
    extra = [k for k in tied if k in col]
    if not extra:
        return list(names), X
    return list(names) + extra, np.column_stack([X] + [col[k] for k in extra])


FAMILY_CODE = {"PERT": "pert", "log-PERT": "logpert", "uniform": "uniform", "triangular": "triangular", "split triangular": "split"}


def screen_design(cfg):
    """How the sensitivity screens (Morris, Sobol) set each factor (morris.design; block MT2). quantile (default): the
    designs run on the unit cube and each column is mapped through its row's own family (`family`, as `sample` draws it), so the
    screens see the ensemble's input distributions; Morris's effects are per unit of quantile. range (variant, the rule before):
    uniform over [low, high]."""
    return (cfg.get("morris") or {}).get("design", "range")


def quantile_columns(table, cfg, r, names, U, coupled=False):
    """{name: values} for a screen's design U (n x k quantiles, columns `names`) under the quantile design: with `coupled` the
    members of stochastic.common move with their group's factor (a quantile column, or its central) at its correlation (the corr
    row's value), as `sample` does; every column is then mapped through its row's family; each tied row (tied_rows) whose anchor is
    a column takes the anchor's quantile in its own range and family."""
    u = {k: np.clip(U[:, j], 1e-9, 1 - 1e-9) for j, k in enumerate(names)}
    fam = lambda k: FAMILY_CODE[family(table, cfg, k, r)]
    val = lambda k: _from_quantile(u[k], *r[k], fam(k)) if k in u else np.full(len(U), float(table.value_central[k]))
    if coupled:
        common = cfg["stochastic"].get("common") or {}
        factor = lambda k: u[k] if k in u else float(table.value_central[k]) if k in table.index else 0.5
        for k, (group, sign) in common_groups(table, common).items():
            if k in u and common[group]["corr"] in table.index:  # as sample: a group without its copula rows couples nothing
                u[k] = couple(u[k], sign, factor(common[group]["factor"]), val(common[group]["corr"]))
    for k, a in screen_ties(cfg, r).items():
        if a in u and k not in u:
            u[k] = u[a]
    return {k: _from_quantile(x, *r[k], fam(k)) for k, x in u.items()}


def screened_rows(scr, **keys):
    """The rows a screen lists for what it did not vary (`screened`): one per row, with `keys` (the output or scenario and metric)
    and the reason in screened_out; the measures (mu_star, ST, ...) left empty by the concat."""
    return pd.DataFrame(dict(**keys, param=list(scr), screened_out=list(scr.values())))


def ramp(x, x0, x1, v0, v1):
    """Linear from v0 at x0 to v1 at x1, flat outside. A ramp of zero length (x1 <= x0, e.g. a draw whose dom_end_yr falls at or
    before its dom_start_yr) is a step at x0: v0 before x0, v1 from x0 on. That is the line's limit as x1 falls to x0 (at every x
    but x0 itself, where the line still gives v0), so the path does not jump between nearby draws, and the end value is never reached
    before the start: two independent end-point draws that cross read as "the whole change at the start year". Block HBC (PRT's
    finding 4): kept as is, no caller needs otherwise; bchina._ramp and bwest._ramp do the same per draw."""
    if x1 <= x0:
        return np.where(np.asarray(x) >= x0, v1, v0) * 1.0
    return v0 + (v1 - v0) * np.clip((np.asarray(x) - x0) / (x1 - x0), 0.0, 1.0)


def lagged(x, steps):
    """x delayed by a number of steps, zero before."""
    return np.concatenate([np.zeros(steps), x])[: len(x)]


def weibull_bins(k, mean_yr, dt_yr, max_bins):
    """Age bins for a Weibull(k) part with the given mean life.

    Bin i holds parts aged (i + 0.5) steps at the start of a step: a part installed
    during a step is on average half a step old when the next one starts. Returns
    q[i], the probability of failing during the step, and w[i], the stationary
    (renewal) age distribution used for the installed base at t=0. The last bin absorbs.
    """
    lam = mean_yr / math.gamma(1.0 + 1.0 / k)
    n = int(min(max_bins, math.ceil(lam * 18.0 ** (1.0 / k) / dt_yr) + 1))  # survival < 2e-8 beyond this
    age = (np.arange(n + 1) + 0.5) * dt_yr
    cum = (age / lam) ** k  # cumulative hazard
    q = 1.0 - np.exp(-(cum[1:] - cum[:-1]))  # exact integral of h(age) over the step
    q[0] = 1.0 - np.exp(-cum[1])  # a part installed mid-step has been exposed since age 0
    w = np.concatenate(([1.0], np.cumprod(1.0 - q)[:-1]))
    return q, w / w.sum()


def initial_ages(w, tool_ages_yr, tool_weights, dt_yr):
    """Age distribution of installed parts at t=0, given the import-year profile of their tools.

    A part is as old as min(tool age, a draw from the stationary distribution w): it has
    either been replaced on its usual cycle or is the original the tool arrived with.
    """
    out = np.zeros_like(w)
    for age, weight in zip(tool_ages_yr, np.asarray(tool_weights) / np.sum(tool_weights)):
        b = min(len(w) - 1, int(round(age / dt_yr - 0.5)))
        out[:b] += weight * w[:b]
        out[b] += weight * w[b:].sum()
    return out


def floor_tools(x, integer):
    """Whole tools (floored, with EPS slack) when `integer`, else x as it is."""
    return np.floor(x + EPS) if integer else x


def used(c, c0, use, usable, spare=None):
    """used_compute (flag): compute in use, given installed compute `c` and the baseline's `c0`.

    The baseline uses the share `use` of what is installed, and demand follows that path (use x c0) in every
    scenario. Of a scenario's installed compute the same share is in use and the share `usable` of the idle rest
    can stand in for what a cut removed (the remainder is too old, too scattered or in the wrong place), so
    used = min(demand, (use + usable x (1 - use)) x c). Never above the baseline's use; usable 0 gives the installed
    ratio; use 1 means nothing is idle and demand is not below supply, so used is installed.
    `spare` (stock_def fu): compute outside the counted fleet that can stand in too (the scattered pool's usable idle part),
    so used = min(demand, (use + usable x (1 - use)) x c + spare); None is the rule before."""
    if spare is None and np.all(np.asarray(use) >= 1):
        return c.copy()
    have = (use + usable * (1 - use)) * c
    return np.minimum(use * c0, have if spare is None else have + spare)  # `use` may be a path by step (use_trend)


def delta(cz, cz0, cw, cw0):
    """Headline and its two sides: Delta = ln(C_Z^S/C_Z^0) - ln(C_W^S/C_W^0)."""
    floor = 1e-9  # compute can reach zero (a short chip lifetime and no output); keep the logs finite
    china = np.log(np.maximum(cz, floor * cz0) / cz0)
    west = np.log(np.maximum(cw, floor * cw0) / cw0)
    return china - west, china, west
