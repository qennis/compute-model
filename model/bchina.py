"""Batch twin of the China block: china.simulate on N draws at once (docs/prompts/PERF_HILLCLIMB.md; model/batch.py).

`simulate(P, cfg, grid, c_A, base)` runs every draw of a batch parameter set P (model.batch.values_batch) in one call. Draw i of the
result equals china.simulate(batch.draw(P, i), cfg, grid, c_A, base_i) leaf by leaf, bit for bit (tests/test_batch_china.py), where
base_i is draw i of the batch baseline: the same formulas in the same order of operations, every per-draw quantity an array whose
first axis is the draw. The per-draw code is the reference; this module copies its rules, its order of operations and its quirks.
`supports(cfg, c_A)` says whether a config runs here; `canonical(cfg)` lists every config and scenario the canonical run uses.

How the per-draw structure that varies across draws is carried (no order of operations had to change; there is no tolerance):
- the cut's start, lags, pipelines, omega (`first`, `grid.steps(x)`, `lagged`, `_pipeline`): per-draw integer arrays, applied as
  masks and per-row gathers;
- the list of parts (part_specs: a vendor lever whose drawn share is 0 is dropped, an `_other` part added where the shares sum below
  1): the union over draws, a part's share exactly 0 in the draws where the per-draw code leaves it out. Such a part's pools, stocks,
  failures, arrivals and can_run are exactly 0, it adds exactly 0.0 to every sum it enters, and its slot is always the slot of a part
  that is there (the alternatives of a part share its slot); test_zero_share_part_changes_nothing checks it;
- age bins (weibull_bins: their number depends on the drawn mean life and shape): every cohort part's bins of every draw in one flat
  array, each draw's bins after a zero cell, so np.add.reduceat over [zero, bins] is 0 + the pairwise sum np.sum gives the per-draw
  array (numpy's reduceat adds a segment's first element to the pairwise sum of the rest); processed in pieces that stay in cache;
- the chip stock by age (retire_mode lifetime and split: `life`, `built_over`, the kept pool depend on draws): padded arrays with a
  leading zero column, summed the same way (_Padded);
- branches on drawn values (concessions, ally easing, the brick, the licensed state, the rented rule, the early returns of the
  reallocation): both sides computed, selected with np.where;
- Python min/max become np.minimum/np.maximum (the same value, first-wins on ties); min(dict, key=...) becomes np.argmin over the
  values stacked in the same key order; sequential sums stay sequential;
- Python's builtin sum over Python floats is not a plain sum: from CPython 3.12 it adds floats with Neumaier compensation, and
  numpy scalars (drawn parameters) without. The per-draw code sums vendor and part shares that way (vendors, part_specs, the slots'
  shares), so the result depends on which shares are fixed parameters (Python floats) and which are drawn: _pysum replicates it;
- np.interp (_best_first, eta_mode cohort) is called row by row: numpy's interpolation rounds through an FMA on this platform, which
  numpy arithmetic on arrays does not reproduce.

The step loop runs as one compiled kernel (model/bchina_jit.run_loop, numba) where numba is installed: blocks of draws, each through
every step (the cohort parts' age bins, the slots and flow parts, the reallocation, the chain's output, wear, the chip stock by age,
non-fab compute), plus kernels for the failures before the first step, the power budget by cohort and per-row shifts. They do the
same operations in the same order as the numpy code beside them, which stays as the reference path (MATCH_NUMBA=0, or numba
missing): tests/test_batch_china.py checks the two paths against each other and both against the per-draw code.

Results that depend only on P and the config (a group's imports, growth, fleet shares, service drift and fade by start step, the
service cut's reach by lever (rest_of), the parts' pools and age bins, the run's stacked structure, the chip stock's survival at the
economic life) are computed once and shared by the calls on the same P (the baseline and its
scenarios): _pmemo keys them on P's identity and its arrays' identities (held, so they stay unique) and on the config; P's arrays
must not be changed in place between calls. The age bins are also cached on their inputs' values (_bins).

Outputs kept (full=False; full=True keeps every key of the per-draw output, for the tests):
- read by phase2.series and its info dict: C, C_used, C_used_trend, C_used_flat, power_bound, bind, mem_fitted, chip_rate, made,
  inflow, nonfab, licensed_fill, rest, rest_even, fade (ai, rest), realloc (short, moved, near_used);
- read by a scenario from its baseline (base=): exog (m0, a), litho_need, realloc (raw_ai, raw_rest), N_Z, rented, chip_rate, P_Z, C;
- cheap series kept for diagnostics: eta, litho_raw, W_L, H, slip, mem_drawn.
Left out (nothing downstream of the model run reads them; run.py's central run is per-draw): U, N, util, chips, limit, A, the parts'
Q, S, a, m, installed and slots, C_scattered, realloc.raw_rest_even. Shapes: a series by step (N, T); a number (N,); a bool (N,)
bool; bind (N, T) str. At N = 1,000 a baseline's output is about 34 MB, a scenario's about 20 MB (exog is the baseline's).

Not supported (supports() is False, simulate raises; the caller runs the per-draw code): rng (random part failures), eta_mode
vintage, old_power cost, a brick scenario on a group whose service is split by vendor. None of them is in the canonical run.
"""

from __future__ import annotations

import hashlib
import math
from collections import OrderedDict

import numpy as np

HELD_LOG = None  # scarce_life_held (D-RS-FIX2-03a), diagnostics only: a list gets, at each removal step of the numpy path, how many draws lost chips

from . import bchina_jit as jit
from . import cert
from . import us_migration
from . import reach as svc_reach
from .china import nonhbm_capc as china_nonhbm_capc, nonhbm_rate0 as china_nonhbm_rate0  # noqa: E402
from .china import (  # noqa: F401
    licensed_stock_flow,
    smuggled_response,
    HK_STOCK_LAND_Q,
    hk_stock_q,
    licensed_hk_stock,
    COMPLIANT,
    covered_rows_guard,
    row_terms,
    row_value,
    _bu_calib,
    ETA_BINS,
    KR_SG,
    LN2,
    NONFAB,
    REACH_LEVELS,
    _curve,
    active,
    ageing_rows,
    ageing_use,
    ally_leak_class,
    brick_clock,
    chip_gain_form,
    split_gain,
    buildout_on,
    buildout_pace,
    combine_rows,
    covered_share,
    covered_tier_share,
    dom_kit,
    dom_n0_share,
    dom_pace_on,
    dom_pace_share,
    drift_weight,
    fade_floor,
    first_on,
    hbm_beta_read,
    hbm_curve_share,
    import_pace,
    kr_sg,
    licensed_cap_mode,
    near_cxmt_share,
    nonfab_keys,
    pen_w,
    stock_pen,
    nonfab_unit,
    per_tool_gain,
    pre_cut_ai,
    clock_terms,
    reach_for,
    reach_repair,
    repair_items,
    reach_s_brick_guard,
    reach_rate,
    reach_spec,
    realloc_coverage_lost,
    realloc_derate,
    realloc_policy,
    repair_rest,
    unserviced_ratio,
    runoff_classes,
    runoff_mode,
    runoff_table,
    runoff_weights,
    service_cover,
    setup_yield_rate,
    smuggled_anchor,
    smuggled_world_stream,
    split_cover,
    with_measures,
)
from .core import EPS, cover_months, drift_copula, fold_text_rows, hbm_cap_on, headroom_scale

# --- support ----------------------------------------------------------------------------------------------------------------------


def supports(cfg, c_A=None) -> bool:
    """True when the batch twin runs this config and scenario (otherwise the caller falls back to china.simulate)."""
    m = cfg["model"]
    if m.get("eta_mode", "stock") == "vintage":
        return False
    if m.get("old_power", "par") == "cost":
        return False
    if (c_A or {}).get("brick"):
        cfga = active(cfg)
        for gc in cfga["china"]["groups"].values():
            if gc.get("brick") and (
                ("service_levers" in gc and m.get("service_vendors", "lever") == "share") or gc.get("vendors") or gc.get("vendors_hbm") or gc.get("vendors_b21")
            ):
                return False
    return True


# --- small helpers ----------------------------------------------------------------------------------------------------------------


def _demand_setup(p, cfg, grid, policy, fill, capped, c_A, risen, N, T):
    """china.demand_setup per draw ((N,) and (N, T) arrays): None when off or in the baseline."""
    if policy or cfg["model"].get("demand_response", "off") not in ("on", True):
        return None
    n1 = lambda x: _n1(x, N)  # noqa: E731
    col = lambda x: np.broadcast_to(np.asarray(x), (N, 1))[:, 0]  # noqa: E731  (a bool or step count per draw as (N,))
    sw = (cfg["model"].get("licensed_state", "uniform") == "mixed") & ~col(np.asarray(fill, bool))
    dr = dict(
        lag=np.maximum(1, col(_isteps(grid, p["nonfab.response.lag_q"]))).astype(np.int64),
        kappa=n1(p["nonfab.licensed.kappa"]),
        e_s=n1(p["nonfab.smuggled.e_short"]),
        sw=np.ascontiguousarray(sw),
        u=n1(p["nonfab.licensed.u"]),
        fp=n1(p["nonfab.licensed.fill_prob"]),
        cum=np.zeros(N),
        rcap=capped and licensed_cap_mode(cfg) == "all",
        latch=cfg["model"].get("licensed_lift", "quarterly") == "latch",
        lifted=np.zeros(N, bool),
        held=cfg["model"].get("response_cap", "step") == "held",
        repl=smuggled_response(cfg) == "replace",
        alt=np.zeros((N, T)),
        cap=np.full((N, T), np.inf),
    )
    if np.any(sw):
        q = np.arange(T) * grid.dt_q
        sf = n1(p["nonfab.licensed.share_fill"])[:, None]
        alt = sf * (np.ones(T) if capped else (1 + n1(p.get("nonfab.licensed.growth_q", 0.0))[:, None]) ** q)
        risen_n = _nt(risen, N, T)
        if "licensed_add" in c_A:
            add = n1(p[f"{c_A['licensed_add']}_fill"] if isinstance(c_A["licensed_add"], str) else c_A["licensed_add"])[:, None]
            alt = alt * (1 + add * risen_n / sf)
        scale, cap_unit = nonfab_unit(p, cfg)  # china.demand_setup (D-RS-F1R-01): the fill flow and the cap in the model's unit
        dr["alt"] = _nt(alt * n1(scale)[:, None], N, T)
        if capped:
            cap = _nt(n1(p["nonfab.licensed.cap"] / cap_unit)[:, None], N, T)
            if cfg["model"].get("licensed_cap_rise", "none") == "concession" and np.any(risen_n):
                cap = np.where(risen_n.any(axis=1, keepdims=True), cap * (1 + n1(p["concession.cap_rise"])[:, None] * risen_n), cap)
            dr["cap"] = np.ascontiguousarray(cap)
    return dr


def _arr(x):
    return isinstance(x, np.ndarray)


def _where(c, a, b):
    """a if c else b, per draw (c may be a bool or an array)."""
    if not _arr(c) and not isinstance(c, np.bool_):
        return a if c else b
    return np.where(c, a, b)


def _max(a, b):
    return np.maximum(a, b) if _arr(a) or _arr(b) else max(a, b)


def _min(a, b):
    return np.minimum(a, b) if _arr(a) or _arr(b) else min(a, b)


def _isteps(grid, x):
    """grid.steps(x) per draw: int(round(x * spq)) (round half to even, as np.rint)."""
    if _arr(x):
        return np.rint(x * grid.spq).astype(int)
    return int(round(x * grid.spq))


def _surge_multiple(p, cfg, kind):
    """china.surge_multiple per draw."""
    tool = _min(p["surge.multiple"], p["surge.delivery_cap"])
    if kind == "part" and cfg["model"].get("surge_parts", "tool") == "own":
        return p["surge.parts.multiple"]
    return tool


def _surge_share(lost, m0, cfg, N):
    """china.surge_share per draw, as (N, 1)."""
    if cfg["model"].get("surge_scope", "all") == "all":
        return 1.0
    r = np.asarray(lost, dtype=float) / np.maximum(_nt(m0, N, np.asarray(lost).shape[1]), 1e-300)
    return np.clip(np.max(r, axis=1), 0.0, 1.0)[:, None]


def _surge_at(lost, first, p, cfg, grid, N):
    """china.surge_at per draw: (step index per draw, window in quarters per draw) of a group's or part's surge."""
    fi = np.broadcast_to(np.asarray(first), (N, 1))[:, 0].astype(int)
    how = cfg["model"].get("surge_window", "cut")
    if how == "cut":
        return fi, p["surge.window_q"]
    if how == "us_rule":
        return fi, p["t.us_rule"]
    at = np.maximum(np.argmax(np.asarray(lost) > 0, axis=1), fi)
    return at, p["t.us_rule"] + ((at - fi) * grid.dt_q)[:, None]  # per-draw numbers are (N, 1)


def _nt(x, N, T):
    """x as a full (N, T) float array."""
    return np.ascontiguousarray(np.broadcast_to(np.asarray(x, dtype=float), (N, T)))


def _cw(x):
    """x as a C-contiguous, writeable float array (a copy only where it is not): the kernels' array arguments, so that each kernel
    compiles once (numba types read-only and non-contiguous arrays apart)."""
    return np.require(x, dtype=float, requirements=["C", "W"])


def _n1(x, N):
    """A per-draw number (float or (N, 1)) as (N,)."""
    return np.ascontiguousarray(np.broadcast_to(np.asarray(x, dtype=float), (N, 1))[:, 0])


_SHIFT_IDX: OrderedDict = OrderedDict()


def _shift(x, k, fill, N, T):
    """Each row of x moved k steps later (k per row, >= 0), `fill` before (china.lagged: fill 0; _pipeline: the t=0 rate)."""
    x = _nt(x, N, T)
    if not _arr(k) or np.all(k == np.ravel(k)[0]):
        k0 = int(np.ravel(k)[0]) if _arr(k) else int(k)
        out = np.empty((N, T))
        k0 = min(max(k0, 0), T)
        out[:, k0:] = x[:, : T - k0]
        out[:, :k0] = np.broadcast_to(fill, (N, 1)) if _arr(fill) else fill
        return out
    k = np.broadcast_to(np.asarray(k), (N, 1))
    if jit.ON:
        out = np.empty((N, T))
        jit.shift_rows(
            x, np.ascontiguousarray(k[:, 0], dtype=np.int64), np.ascontiguousarray(np.broadcast_to(np.asarray(fill, dtype=float), (N, 1))[:, 0]), out
        )
        return out
    key = (N, T, k.tobytes())
    if key not in _SHIFT_IDX:
        idx = np.arange(T)[None, :] - k
        _SHIFT_IDX[key] = ((np.arange(N)[:, None] * T + np.clip(idx, 0, T - 1)).ravel(), idx >= 0)
        while len(_SHIFT_IDX) > 32:
            _SHIFT_IDX.popitem(last=False)
    else:
        _SHIFT_IDX.move_to_end(key)
    flat, ok = _SHIFT_IDX[key]
    got = x.ravel()[flat].reshape(N, T)
    return np.where(ok, got, np.broadcast_to(fill, (N, 1)) if _arr(fill) else fill)


def _lagged(x, k, N, T):
    return _shift(x, k, 0.0, N, T)


def _pipeline(x, fill, steps, share, N, T):
    """china._pipeline per draw."""
    if not _arr(steps) and steps <= 0:
        return x
    lag = _shift(x, np.minimum(np.maximum(steps, 0), T), fill, N, T)
    if not _arr(share) and share == 1.0:
        out = lag
    else:
        out = _where(np.asarray(share) == 1.0, lag, (1 - share) * _nt(x, N, T) + share * lag)
    return np.where(np.asarray(steps) <= 0, x, out) if _arr(steps) else out


def _ramp(x, x0, x1, v0, v1):
    """core.ramp per draw: linear from v0 at x0 to v1 at x1, flat outside (x1 <= x0: a step at x0)."""
    if not any(_arr(v) for v in (x0, x1)):
        if x1 <= x0:
            return np.where(np.asarray(x) >= x0, v1, v0) * 1.0
        return v0 + (v1 - v0) * np.clip((np.asarray(x) - x0) / (x1 - x0), 0.0, 1.0)
    with np.errstate(divide="ignore", invalid="ignore"):
        step = np.where(np.asarray(x) >= x0, v1, v0) * 1.0
        line = v0 + (v1 - v0) * np.clip((np.asarray(x) - x0) / (x1 - x0), 0.0, 1.0)
    return np.where(x1 <= x0, step, line)


def _segsum(A, start, length):
    """np.sum(A[i, start_i:start_i + length_i]) for every row i, exactly as numpy sums each slice (pairwise): the slices are laid out
    after a zero cell, and np.add.reduceat adds a segment's first element (the zero) to the pairwise sum of the rest."""
    A = np.asarray(A, dtype=float)
    n = A.shape[0]
    start = np.broadcast_to(np.asarray(start, dtype=np.intp), (n,))
    length = np.broadcast_to(np.asarray(length, dtype=np.intp), (n,))
    wd = int(length.max(initial=0)) + 2
    j = np.arange(wd - 1)[None, :]
    idx = start[:, None] + j
    valid = j < length[:, None]
    G = np.zeros((n, wd))
    if A.shape[1]:
        G[:, 1:] = np.where(valid, np.take_along_axis(A, np.clip(idx, 0, A.shape[1] - 1), axis=1), 0.0)
    ind = np.empty(2 * n, dtype=np.intp)
    ind[0::2] = np.arange(n) * wd
    ind[1::2] = np.arange(n) * wd + 1 + length
    return np.add.reduceat(G.ravel(), ind)[0::2]


def _suffix(w, b0, n):
    """np.sum(w[i, b_i:n_i]) with b_i = min(n_i - 1, b0) for every row i (w zero beyond n_i), exactly as numpy sums each slice."""
    N, W = w.shape
    b0c = min(max(b0, 0), W)
    G = np.zeros((N, W - b0c + 2))
    G[:, 1 : W - b0c + 1] = w[:, b0c:]
    length = np.maximum(n - b0c, 0)
    wd = G.shape[1]
    ind = np.empty(2 * N, dtype=np.intp)
    ind[0::2] = np.arange(N) * wd
    ind[1::2] = np.arange(N) * wd + 1 + length
    out = np.add.reduceat(G.ravel(), ind)[0::2]
    rows = np.arange(N)
    return np.where(n - 1 < b0, w[rows, np.maximum(n - 1, 0)], out)


class _Padded:
    """Per-draw vectors of different lengths (n_i) in an (N, W) array: column 0 is a zero cell, the values sit in columns 1..n_i,
    zeros after. sum() is each row's np.sum over its n_i values, exactly."""

    def __init__(self, lengths, N, width=None):
        self.n = np.broadcast_to(np.asarray(lengths, dtype=np.intp), (N,)).copy()
        self.W = int(width if width is not None else self.n.max(initial=0) + 2)
        self.N = N
        self.ind = np.empty(2 * N, dtype=np.intp)
        self.ind[0::2] = np.arange(N) * self.W
        self.ind[1::2] = np.arange(N) * self.W + 1 + self.n
        self.valid = np.arange(self.W)[None, :] - 1 < self.n[:, None]
        self.valid[:, 0] = False
        self.rows = np.arange(N)

    def zeros(self):
        return np.zeros((self.N, self.W))

    def sum(self, A):
        return np.add.reduceat(A.ravel(), self.ind)[0::2]

    def shift(self, A, first):
        """concat(([first], A[:-1])) per row: the oldest value leaves."""
        out = np.zeros_like(A)
        out[:, 2:] = A[:, 1:-1]
        out[:, 1] = first
        out[self.rows, np.minimum(self.n + 1, self.W - 1)] = 0.0
        out[self.n == 0, 1] = 0.0
        return out


def _us_migrate_b(out, p, m, grid, N, T, rented_nr, rent_init, w_rented, retire, drain, surv0, PB, rho_dt, rule_step):
    """china._us_migrate on a batch of draws (D-RS-USS-01): the leased pool with no rule in the loop's own layout and operators
    (padded age columns under lifetime and split), what the rule removed, and the migrated share added to rented and N_Z (N, T)."""
    dt = grid.dt_q
    mu, lag, ramp_q = us_migration.rows(p, m)
    start = out["chip_rate"][:, 0]
    adds = np.broadcast_to(np.asarray(w_rented, dtype=float).reshape(-1), (N,))[:, None] * (_nt(rented_nr, N, T) * start[:, None]) * dt
    if retire == "split":
        step, total = (lambda P, a: PB.shift(P * surv0, a)), PB.sum
    elif retire == "lifetime":
        step, total = (lambda P, a: PB.shift(P, a)), PB.sum
    else:
        step, total = (lambda P, a: rho_dt * P + a), (lambda P: P)
    R_nr = us_migration.counterfactual(rent_init, adds, T, drain, step, total)
    vec = lambda x: np.broadcast_to(np.asarray(x, dtype=float).reshape(-1), (N,))  # the batch's (N, 1) columns and scalars as (N,)
    mig = us_migration.migrated(
        out["rented"], R_nr, T, rule_step, vec(lag), vec(ramp_q), dt, vec(mu), us_migration.clock(m)
    )  # D-RS-USS-02: rented_us_migr_clock step | increment
    out["rented"] = out["rented"] + mig
    out["N_Z"] = out["N_Z"] + mig
    out["rented_us"] = mig


def _runoff_read_b(t, rent, pre_b, pre_a, ro, rs, rb, ms, policy, b_rented, rent_cut, PB):
    """china._runoff_read on a batch of draws: rent (N, W) under age columns (column c holds the cohort that entered at step t - c, of
    age c; PB its padding) or (N,) under retire_mode constant; rs, rb and ms's terms per draw."""
    rs_c, rb_c = rs.reshape(-1, 1), np.asarray(rb).reshape(-1, 1)
    ms_c = None if ms is None else (ms[0].reshape(-1, 1), ms[1].reshape(-1, 1), ms[2].reshape(-1, 1), ms[3])
    if PB is not None:
        age = np.arange(rent.shape[1])[None, :]
        Hb, Hs = runoff_weights(t, t - age, age, ro, rs_c, rb_c, ms_c)
        if policy:
            return PB.sum(rent * Hb)
        num, den = PB.sum(rent * Hs), PB.sum(rent * Hb)
    else:
        if policy:
            Hb, _ = runoff_weights(t, -1, 0, ro, rs_c, rb_c)
            return np.where(t < rs, rent, (rent - pre_b) + pre_b * Hb[:, 0])
        num, den = runoff_classes(t, rent[:, None], pre_b[:, None], pre_a[:, None], ro, rs_c, rb_c, ms_c)
        num, den = num[:, 0], den[:, 0]
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(den > 0, b_rented * (num / den), b_rented * (1 - rent_cut))


# --- the parameter set ------------------------------------------------------------------------------------------------------------


def _columns(P):
    """The batch parameter set with every per-draw array as a column (N, 1), so that it broadcasts against series by step (T,)."""
    N = int(P.get("_N", 1))
    return {k: (v.reshape(N, 1) if isinstance(v, np.ndarray) and v.ndim == 1 else v) for k, v in P.items() if k != "_N"}, N


def _derived(p, cfg):
    """core.derived per draw (the fold's rows as the new structure gives them)."""
    m = cfg["model"]
    text = m.get("bill_text", "S4281")
    new = {}
    if m.get("fold_timing", "single") == "mixture":
        new["fold.q"] = _where(p["fold.q_fast_u"] < p[f"fold.q_fast_share.{text}"], p["fold.q_fast"], p["fold.q_slow"])
    if m.get("fold_ceiling", "none") == "text":
        for row, name in fold_text_rows(text, lambda k: k in p):  # D-RS-ADD237-07: core.fold_text_rows
            new[row] = p[name]
    if m.get("nl_joint", "as_drawn") == "sensitivity":
        new["allyfold.NL.solo_prob_fold"] = p["allyfold.NL.solo_prob_fold.sens"]
    if not new:
        return p
    return {**p, **new}


def _get(p, prefix, key, kind):
    name = f"{prefix}.{key}"
    return p[name] if name in p else p[f"default.{kind}.{key}"]


def _fleet_share(p, spec):
    if isinstance(spec, str):
        return 1.0 - p[spec[2:]] if spec.startswith("1-") else p[spec]
    return spec if _arr(spec) else float(spec)


def _grown(p, cfg, grid, rate, quarters):
    """china._grown per draw."""
    gain = (1 + rate) ** quarters
    if cfg["model"].get("growth_phase", "constant") == "two":
        late = np.maximum(0.0, quarters - _max(0.0, p["conv.growth_break_yr"] - grid.year[0]) * grid.dt_q / grid.dt_yr)
        gain = gain * ((1 + rate * p["conv.growth_late_share"]) / (1 + rate)) ** late
    return gain


def _chip_grown(p, cfg, grid, quarters):
    """china._chip_grown per draw (chip_growth_basis flat: _grown on conv.chip_growth_q; series: conv.chipser.near_q / late_q)."""
    if cfg["model"].get("chip_growth_basis", "flat") != "series":
        return _grown(p, cfg, grid, p["conv.chip_growth_q"], quarters)
    near = p["conv.chipser.near_q"]
    gain = (1 + near) ** quarters
    if cfg["model"].get("growth_phase", "constant") == "two":
        late = np.maximum(0.0, quarters - _max(0.0, p["conv.growth_break_yr"] - grid.year[0]) * grid.dt_q / grid.dt_yr)
        gain = gain * ((1 + p["conv.chipser.late_q"]) / (1 + near)) ** late
    return gain


def pkg_mult(p, cfg, grid, N, T):
    """china.pkg_mult per draw, (N, T): 1 under pkg_penalty none."""
    if cfg["model"].get("pkg_penalty", "none") != "four_die":
        return np.ones((N, T))
    yrs = np.asarray(grid.year[:T], dtype=float)
    ramp = np.maximum(np.asarray(p["conv.pkg4.ramp_q"], dtype=float) / 4.0, 1e-9)
    share = np.clip((yrs - p["conv.pkg4.start_yr"]) / ramp, 0.0, 1.0)
    return _nt(1.0 - p["conv.pkg4.loss"] * share * p["conv.pkg4.huawei_share"], N, T)


def _pysum(items):
    """Python's builtin sum(start=0) of per-draw numbers, as CPython 3.12 computes it: items are (value, exact, present); `exact` says
    the per-draw value is a Python float (not a numpy scalar), `present` that the per-draw sequence has the item at all. From the
    first Python float on, CPython adds floats with Neumaier compensation, and at the first numpy scalar it adds the compensation
    in and goes on with plain additions (numpy's), so the result depends on the items' types. Returns (value, result is a float)."""
    shape = np.broadcast_shapes(*[np.shape(v) for v, _, _ in items], *[np.shape(e) for _, e, _ in items], *[np.shape(q) for _, _, q in items]) if items else ()
    z = lambda: np.zeros(shape)
    mode, f, c, res = np.zeros(shape, int), z(), z(), z()
    for x, e, pr in items:
        x = np.broadcast_to(np.asarray(x, dtype=float), shape)
        e = np.broadcast_to(np.asarray(e, dtype=bool), shape)
        pr = np.broadcast_to(np.asarray(pr, dtype=bool), shape)
        m0, m1, m2 = pr & (mode == 0), pr & (mode == 1), pr & (mode == 2)
        t = f + x
        cc = np.where(np.abs(f) >= np.abs(x), (f - t) + x, (x - t) + f)
        fc = np.where((c != 0) & np.isfinite(c), f + c, f)
        new_f = np.where(m0 & e, 0 + x, np.where(m1 & e, t, f))
        new_c = np.where(m0, 0.0, np.where(m1 & e, c + cc, c))
        new_res = np.where(m0 & ~e, 0 + x, np.where(m1 & ~e, fc + x, np.where(m2, res + x, res)))
        new_mode = np.where(m0, np.where(e, 1, 2), np.where(m1 & ~e, 2, mode))
        f, c, res, mode = new_f, new_c, new_res, new_mode
    out = np.where(mode == 1, np.where((c != 0) & np.isfinite(c), f + c, f), np.where(mode == 2, res, 0.0))
    exact = mode != 2
    if shape == ():
        return float(out), bool(exact)
    return out, exact


def _exact(x):
    """Whether a per-draw value read from p is a Python float there (a fixed parameter) rather than a numpy scalar (a drawn one)."""
    return not _arr(x)


def _vendors(p, cfg, name):
    """china.vendors per draw: (lever -> share, lever -> present, any present, lever -> share is a Python float). A lever whose share
    is not positive is at 0 and not present (the per-draw code drops it). None where the config has no split."""
    gc, mode = cfg["china"]["groups"][name], cfg["model"].get("tool_vendors", "lever")
    spec = gc.get("vendors") if mode != "lever" else None
    spec = spec or (gc.get("vendors_hbm") if mode == "share_hbm" else None)
    if "vendors_b21" in gc and cfg["model"].get("hbm_vendors", "lever") == "b21":
        spec = gc["vendors_b21"]
        if kr_sg(cfg) and "vendors_kr_sg" in gc:
            spec = {**spec, **gc["vendors_kr_sg"]}
    if not spec:
        return None
    raw = {lever: _fleet_share(p, x) for lever, x in spec.items()}
    pos = {lever: share > 0 for lever, share in raw.items()}
    out = {lever: _where(pos[lever], raw[lever], 0.0) for lever in raw}
    total, total_exact = _pysum([(out[lv], _exact(raw[lv]), pos[lv]) for lv in raw])
    renorm = total > 1
    with np.errstate(divide="ignore", invalid="ignore"):
        out = {lever: _where(renorm, share / total, share) for lever, share in out.items()}
    exact = {
        lever: _exact(raw[lever]) & (~renorm | total_exact) if _arr(renorm) or _arr(total_exact) else _exact(raw[lever]) and (not renorm or total_exact)
        for lever in raw
    }
    any_ = False
    for x in pos.values():
        any_ = any_ | x
    return out, pos, any_, exact


def _part_specs(p, cfg):
    """china.part_specs per draw, as the union over draws: (pc, name, lever, share, present, exact); share is 0 where the part is
    absent; exact: the per-draw share is a Python float (_parts reads a split part's share through float())."""
    out = []
    for pc in active(cfg)["china"]["parts"]:

        def base_share(pc=pc):
            x = _fleet_share(p, pc.get("fleet_share", 1.0))
            return x, (_exact(x) if isinstance(pc.get("fleet_share", 1.0), str) else True)

        if pc.get("follow_kr_sg") and kr_sg(cfg):
            follow = KR_SG if cfg["model"].get("bond_head_vendors", "kr_sg") == "kr_sg" else None
            v = _vendors(p, cfg, pc["group"])
            levers, shares, pos, ex, nonempty = [], {}, {}, {}, False
            if v is not None:
                for lever, share in v[0].items():
                    if follow is None or lever in follow:
                        levers.append(lever)
                        shares[lever], pos[lever], ex[lever] = share, v[1][lever], v[3][lever]
                        nonempty = nonempty | v[1][lever]
            total, _ = _pysum([(shares[lv], ex[lv], pos[lv]) for lv in levers])
            for lever in levers:
                out.append((pc, f"{pc['name']}_{lever.lower()}", lever, _where(pos[lever], shares[lever], 0.0), pos[lever], True))
            empty = ~nonempty if _arr(nonempty) else not nonempty
            bs, be = base_share()
            out.append((pc, pc["name"], "OTHER", _where(empty, bs, 0.0), empty, be))
            oth = nonempty & (total < 1 - 1e-9)
            out.append((pc, f"{pc['name']}_other", "OTHER", _where(oth, 1 - total, 0.0), oth, True))
            continue
        v = _vendors(p, cfg, pc["group"]) if pc.get("follow_vendors") else None
        own = p[pc.get("lever", f"{pc['params']}.lever")]
        # china._parts: a part the config puts on a lever of its own (lever_name: configs/ymtc.yaml's esc_us, esc_jp) is cut on it
        named = pc.get("lever_name", own)
        bs, be = base_share()
        if v is None:
            out.append((pc, pc["name"], named, bs, True, be))
            continue
        shares, pos, nonempty, ex = v
        count = 0
        for x in pos.values():
            count = count + (np.asarray(x).astype(int) if _arr(x) else int(x))
        single_own = (count == 1) & (pos[own] if own in pos else False)
        whole = (~nonempty if _arr(nonempty) else not nonempty) | single_own
        out.append((pc, pc["name"], named, _where(whole, bs, 0.0), whole, be))
        split = ~whole if _arr(whole) else not whole
        total, _ = _pysum([(shares[lv], ex[lv], pos[lv]) for lv in shares])
        for lever, share in shares.items():
            here = split & pos[lever]
            out.append((pc, f"{pc['name']}_{lever.lower()}", lever, _where(here, share, 0.0), here, True))
        oth = split & (total < 1 - 1e-9)
        out.append((pc, f"{pc['name']}_other", "OTHER", _where(oth, 1 - total, 0.0), oth, True))
    # a part absent in every draw is dropped (it adds nothing anywhere)
    return [x for x in out if (np.any(x[4]) if _arr(x[4]) else x[4])]


def _near_split(sp, p, cfg, chain, N):
    """china.near_cxmt_share by draw (near_split, block TIDY): the logic chain's near pool less CXMT's share, near x (1 - h), the whole
    pool kept as near_svc for the service channel (FX11); unchanged (the same dict) where the share is None."""
    h = near_cxmt_share(p, cfg, chain)
    if h is None:
        return sp
    h = np.asarray(h, dtype=float)
    out = dict(sp, near=_nt(sp["near"] * (1.0 - (h.reshape(-1, 1) if h.ndim else h)), N, sp["near"].shape[1]), near_svc=sp["near"])  # FX11
    if cfg["model"].get("near_need", "pool") == "logic":  # near_need (FIX-086, D301): the AI side on the CXMT-free base, s x (1 - h)
        out["s_ai"] = _nt(np.clip(sp["s"] * (1.0 - (h.reshape(-1, 1) if h.ndim else h)), 1e-6, None), N, sp["s"].shape[1])
    return out


def _fleet_shares(p, grid, name, chain, cfg_model, N):
    get = lambda key: p.get(f"fleet.{name}.{key}", p[f"fleet.{chain}.{key}"])
    quarters = np.arange(grid.n) * grid.dt_q
    fab = get("ai_fab_share")
    fab_t = fab * np.ones(grid.n)
    if (cfg_model or {}).get("ai_inflow", "fleet") == "own" and f"fleet.{chain}.ai_inflow_share" in p:
        r = p["litho.M0"] / p["litho.N_W0"]
        fab_t = np.clip((fab + (get("ai_inflow_share") * r + get("ai_divert_q") / p["litho.N_W0"]) * quarters) / (1 + r * quarters), 0.0, 1.0)
    s = fab_t * np.minimum(1.0, get("ai_use_share") * (1 + get("ai_use_growth_q")) ** quarters)
    s = np.clip(s, 1e-6, 1 - 1e-6)
    T = grid.n
    return dict(fab=_nt(fab_t, N, T), s=_nt(s, N, T), near=_nt(np.maximum(0.0, fab_t - s), N, T), far=_nt(np.maximum(0.0, 1.0 - fab_t), N, T))


def _drift_rate(p, cfg, table, sub):
    name = f"svc.{table}.{sub}.drift_q"
    if cfg["model"].get("drift_draws") == "copula":  # china.drift_rate's twin
        return drift_copula(p, cfg, table, sub) * 1.0
    if cfg["model"].get("drift_draws", "uniform_indep") != "common":
        return p[name]
    lo, c, hi = p["_rows"][name]
    s = p[f"svc.severity.{cfg['china']['severity'][table]}"]
    return np.clip(s * c * p[f"svc.{table}.{sub}.dev"], lo, hi) * 1.0


def _on_curve(p, cfg, seg, ch, D):
    d_ai, b_ai = _curve(p, cfg, "ref", ch)
    d_s, b_s = _curve(p, cfg, seg, ch)
    delta = d_ai * (np.maximum(D, 0.0) / LN2) ** (1.0 / b_ai)
    return np.exp(-LN2 * (delta / d_s) ** b_s)


def _reached(lag, ramp, k, dt):
    """china._reached per draw and step: k may be an array."""
    return np.where(k >= 0, np.clip((k + dt - lag) / _max(ramp, dt), 0.0, 1.0), 0.0)


def _import_backlog(n_acq, fill, steps, share, T, dt):
    """china.import_backlog per draw (FIX-046): (the working fleet at t=0, the pipeline's t=0 rate). `steps` and the result may be
    per-draw columns (N, 1); a draw with no lag (steps 0) has no backlog."""
    from .china import BACKLOG_CAP

    backlog = share * fill * dt * np.minimum(np.maximum(steps, 0), T)
    cap = BACKLOG_CAP * n_acq
    over = backlog > cap
    if np.any(over):
        with np.errstate(divide="ignore", invalid="ignore"):
            fill = np.where(over, fill * (cap / backlog), fill)
        backlog = np.where(over, cap, backlog)
    return n_acq - backlog, fill


def _ai_import_share(p, name, chain, cfg_model):
    if (cfg_model or {}).get("import_qual_scope", "all") != "ai":
        return 1.0
    get = lambda key: p.get(f"fleet.{name}.{key}", p.get(f"fleet.{chain}.{key}"))
    if (cfg_model or {}).get("ai_inflow", "fleet") == "own" and get("ai_inflow_share") is not None:
        x = get("ai_inflow_share")
        return x if _arr(x) else float(x)
    x = get("ai_fab_share")
    return 1.0 if x is None else x if _arr(x) else float(x)


# --- Weibull cohorts --------------------------------------------------------------------------------------------------------------

_BINS_CACHE: OrderedDict = OrderedDict()
_CHUNK = 1 << 16  # cells of the cohort parts' bins processed at a time (they stay in cache)
_BLOCK = 32  # draws the step-loop kernel runs together through every step (bchina_jit.run_loop)
_PROFILE = False  # profiling hook: True adds each section's CPU time to _TIMES (set _LAST[0] = time.process_time() first)
_TIMES: dict = {}
_LAST = [0.0]


def _tick(name):
    if _PROFILE:
        import time

        now = time.process_time()
        _TIMES[name] = _TIMES.get(name, 0.0) + now - _LAST[0]
        _LAST[0] = now


def _key(*xs):
    h = hashlib.blake2b(digest_size=16)
    for x in xs:
        if _arr(x):
            h.update(str(x.shape).encode())
            h.update(np.ascontiguousarray(x, dtype=float).tobytes())
        else:
            h.update(repr(x).encode())
        h.update(b"|")
    return h.digest()


def _bins(k, mean, dt_yr, max_bins, tool_ages, tool_weights, N, wkey=None):
    """core.weibull_bins and core.initial_ages for every draw, in the flat layout of the cohort parts: (n (N,), q, profile), q and
    the starting age profile of every draw one after the other, each draw's n bins after a zero cell. Cached on the inputs' values
    (the baseline and every scenario on one P share them); `wkey` is the key of tool_ages and tool_weights when the caller has it."""
    key = _key(k, mean, dt_yr, max_bins, N, wkey if wkey is not None else _key(tuple(tool_ages), *tool_weights))
    if key in _BINS_CACHE:
        _BINS_CACHE.move_to_end(key)
        return _BINS_CACHE[key]
    k1, m1 = _n1(k, N), _n1(mean, N)
    g = np.array([math.gamma(x) for x in (1.0 + 1.0 / k1).tolist()])
    lam = m1 / g
    n = np.minimum(max_bins, np.ceil(lam * 18.0 ** (1.0 / k1) / dt_yr) + 1).astype(int)
    nmax = int(n.max())
    age = (np.arange(nmax + 1) + 0.5) * dt_yr
    with np.errstate(over="ignore"):
        # draw by draw, with draw i's numbers as the per-draw code has them (FIX-044): an array of exponents takes numpy's general pow,
        # a number its fast paths (an exponent of 2, 0.5, 1, -1 or 0), which round differently
        cum = np.vstack([(age / lam_i) ** k_i for lam_i, k_i in zip(lam, k1)]) if N else np.zeros((0, nmax + 1))
        q = 1.0 - np.exp(-(cum[:, 1:] - cum[:, :-1]))
        q[:, 0] = 1.0 - np.exp(-cum[:, 1])
        w = np.concatenate((np.ones((N, 1)), np.cumprod(1.0 - q, axis=1)[:, :-1]), axis=1)
    col = np.arange(nmax)[None, :]
    inside = col < n[:, None]
    q = np.where(inside, q, 0.0)
    w = np.where(inside, w, 0.0)
    w = w / _segsum(w, 0, n)[:, None]
    # initial_ages
    W = np.column_stack([_n1(x, N) for x in tool_weights]) if tool_weights else np.zeros((N, 0))
    weights = W / W.sum(axis=1)[:, None]
    out = np.zeros((N, nmax))
    rows = np.arange(N)
    for y, age_y in enumerate(tool_ages):
        b0 = int(round(age_y / dt_yr - 0.5))
        b = np.minimum(n - 1, b0)
        weight = weights[:, y][:, None]
        B = int(b.max())  # out[:b] += weight * w[:b]: only the first B columns move
        out[:, :B] = np.where(col[:, :B] < b[:, None], out[:, :B] + weight * w[:, :B], out[:, :B])
        out[rows, b] += weights[:, y] * _suffix(w, b0, n)
    mask = np.zeros((N, nmax + 1), bool)
    mask[:, 0] = True
    mask[:, 1:] = inside
    qa, pa = np.zeros((N, nmax + 1)), np.zeros((N, nmax + 1))
    qa[:, 1:], pa[:, 1:] = q, out
    res = (n, qa[mask], pa[mask])
    _BINS_CACHE[key] = res
    while len(_BINS_CACHE) > 32:
        _BINS_CACHE.popitem(last=False)
    return res


# --- the scenario: cuts ------------------------------------------------------------------------------------------------------------


class _Cuts:
    """The cut machinery of china.simulate (win, bite, cut, relief, easing, new), per draw."""

    def __init__(self, p, cfg, grid, c_A, N):
        self.p, self.cfg, self.grid, self.c_A, self.N = p, cfg, grid, c_A, N
        T = self.T = grid.n
        self.dt = grid.dt_q
        self.steps_ = np.arange(T)
        start = (
            np.rint(p["scenario.cut_start_q"]).astype(int) * grid.spq if _arr(p["scenario.cut_start_q"]) else int(round(p["scenario.cut_start_q"])) * grid.spq
        )
        lapses = cfg["model"].get("sunset") if c_A.get("sunset") is None else c_A.get("sunset")
        self.first = start
        self.end = start + _isteps(grid, p["scenario.sunset_q"]) if lapses else T
        self.started = (self.steps_ >= self.first) & (self.steps_ < self.end)
        self.late_mode = cfg["model"].get("late_cert", "none")
        self.late = self.late_mode in ("imposed", "deadline")
        if "concession_q" not in c_A:
            self.concedes = False
        elif "concession_u" not in c_A:
            self.concedes = True
        else:
            self.concedes = p[c_A["concession_u"]] < self.val(c_A["concession_prob"])
        always = cfg["model"].get("fold_cert", "fold") == "always"
        self.cert_extra = (
            {k.split(":", 1)[1]: (self.val(v) if always else _where(self.concedes, self.val(v), 0.0)) for k, v in c_A.items() if k.startswith("cert_extra:")}
            if (always or np.any(self.concedes))
            else {}
        )
        if "concession_q" in c_A:
            self.eased = (self.steps_ >= self.first + _isteps(grid, self.val(c_A["concession_q"]))) & self.concedes
        else:
            self.eased = np.zeros(T, bool)
        self.eased = np.broadcast_to(self.eased, (N, T))
        self.any_eased = self.eased.any(axis=1, keepdims=True)
        self.relief = {k: 1 - self.eased * self.val(c_A.get(f"relief:{k}")) for k in ("goods", "service")}
        self.us_levers = c_A["relief_levers"].split(",") if "relief_levers" in c_A else None
        self.ease = {}
        self.scope = cfg["model"].get("leak_scope", "all") if cfg["model"].get("leaky_cuts") else None
        self.bent = {"linear": (), "service": ("service",), "convex": ("service", "tool")}[cfg["model"].get("partial_cut", "linear")]
        self.vendors_mode = cfg["model"].get("tool_vendors", "lever") != "lever"
        self.pre_kinds = {"none": (), "service": ("service",), "installed": ("service", "part"), "all": ("service", "part", "tool")}[
            cfg["model"].get("china_pre_cut", "none")
        ]
        self._memo = {}
        self.part_info = {pc["name"]: pc for pc in cfg["china"]["parts"]}  # covered_tier (D-RS-K8A237-03)

    def val(self, x, d=0.0):
        if x is None:
            return d
        if isinstance(x, str):
            total = 0
            for sg, k in row_terms(x):  # china.simulate's val ('-' terms: D-RS-FIX237-06)
                total = total + (row_value(self.p, k) if sg else -row_value(self.p, k))
            return total
        return x

    def at(self, q):
        """steps_ >= first + grid.steps(q), per draw."""
        return self.steps_ >= self.first + _isteps(self.grid, q)

    def certified(self, lever):
        return self.at(self.val(self.c_A.get(f"lag:{lever}")) + self.cert_extra.get(lever, 0.0))

    def win(self, lever):
        key = ("win", lever)
        if key not in self._memo:
            on = self.certified(lever)
            c_A = self.c_A
            k = f"deadline_q:{lever}" if self.late_mode == "deadline" and f"deadline_q:{lever}" in c_A else f"impose_q:{lever}"
            if self.late and k in c_A:
                on = on | self.at(self.val(c_A[k]))
            self._memo[key] = np.broadcast_to(self.started & on, (self.N, self.T))
        return self._memo[key]

    def ally_ease(self, lever):
        if lever in self.ease:
            return self.ease[lever]
        c_A, T = self.c_A, self.T
        none = np.zeros((self.N, T), bool)
        if f"ease_q:{lever}" not in c_A:
            self.ease[lever] = (none, none)
            return self.ease[lever]
        jkey = f"ease_joint_prob:{lever}" in c_A
        joint = self.any_eased if jkey else False
        if f"ease_u:{lever}" in c_A:
            prob = (
                _where(joint, self.val(c_A.get(f"ease_joint_prob:{lever}")), self.val(c_A[f"ease_prob:{lever}"]))
                if jkey
                else self.val(c_A[f"ease_prob:{lever}"])
            )
            ok = self.p[c_A[f"ease_u:{lever}"]] < prob
        else:
            ok = True  # phase 8b (C-B-partial): an easing without ease_u is not drawn: it happens in every draw
        if c_A.get(f"ease_after_us:{lever}"):
            ok = ok & self.any_eased
        q = _where(joint, self.val(c_A.get(f"ease_joint_q:{lever}")), self.val(c_A[f"ease_q:{lever}"])) if jkey else self.val(c_A[f"ease_q:{lever}"])
        e = np.broadcast_to(ok & self.at(q), (self.N, T))
        r = none
        if f"reimpose_q:{lever}" in c_A:
            re = self.p[c_A[f"reimpose_u:{lever}"]] < self.val(c_A[f"reimpose_prob:{lever}"])
            r = np.broadcast_to(e & re & self.at(q + self.val(c_A[f"reimpose_q:{lever}"])), (self.N, T))
        self.ease[lever] = (e, r)
        return self.ease[lever]

    def relief_of(self, kind, lever):
        k = "service" if kind == "service" else "goods"
        us = self.relief[k] if self.us_levers is None or lever in self.us_levers else 1.0
        e, r = self.ally_ease(lever)
        return us * (1 - (e & ~r) * self.val(self.c_A.get(f"ease_{k}:{lever}")))

    def tier_bite(self, kind, lever, pinned=False):
        """china.simulate's tier_bite (covered_tier prohibit, D-RS-K8A237-03): the goods bite without the licence leakage."""
        c_A = self.c_A
        if f"leak:{lever}" in c_A:
            how = ally_leak_class(self.cfg, c_A, kind, lever)
            return 1.0 if how in (None, "none") else self.bite0(kind, pinned)
        own = c_A.get(f"eff:{lever}")
        return self.val(own) if own is not None and self.scope is not None else self.bite0(kind, pinned)

    def bite0(self, kind, pinned=False, moved=False):
        p = self.p
        if kind == "service" and self.cfg["model"].get("service_text", "introduced") == "substitute":
            return 1.0 if moved else p["scenario.service_denial"]  # china.bite0 moved (D-RS-COV239-01c)
        if self.scope is None or (self.scope == "goods" and kind == "service"):
            return 1.0
        if kind == "part" and self.scope == "class" and (pinned or self.cfg["model"].get("parts_supply", "drawn") == "leak_all"):
            # parts_supply (D-RS-FADE-06a, 06m): leakage at its row's high; stocked: on china.parts_supply.items only (cut passes
            # pinned), leak_all: on every part (the all-parts leakage pin, a parts-cut sensitivity)
            return p["_rows"]["scenario.cut_effectiveness.part"][0]
        return p[f"scenario.cut_effectiveness.{kind}"] if self.scope == "class" else p["scenario.cut_effectiveness"]

    def reach_of(self, kind, lever):
        """china.simulate's service_reach (model/reach.py): the lever's reach factors, or None."""
        if kind != "service":
            return None
        key = ("reach", lever)
        if key not in self._memo:
            self._memo[key] = svc_reach.factors(self.p, self.cfg, lever)
        return self._memo[key]

    def floor_on(self, kind, lever):
        """china.simulate's floor_on: model.imposed_leak_floor (block LU) reaches this kind of this lever."""
        return f"leak_floor:{lever}" in self.c_A and (kind == "tool" or self.c_A.get(f"leak_floor_cover:{lever}") == "all")

    def floored(self, through, lever, imposed, run):
        """china.simulate's floored: what gets through is at least the floor row x (1 - run) in the imposed steps."""
        return np.maximum(through, np.where(imposed, self.val(self.c_A[f"leak_floor:{lever}"]) * (1.0 - run), 0.0))

    def bite(self, kind, lever=None, pinned=False, moved=False):
        key = ("bite", kind, lever) + (("pinned",) if pinned else ()) + (("moved",) if moved else ())  # china.bite moved (D-RS-COV239-01c)
        if key in self._memo:
            return self._memo[key]
        c_A, N, T, dt = self.c_A, self.N, self.T, self.dt
        if f"leak:{lever}" in c_A:
            lm = self.val(c_A[f"leak:{lever}"])
            li = lm + self.val(c_A.get(f"leak_extra:{lever}")) * (1 - lm)
            on = self.win(lever)
            imp = np.full(T, bool(c_A.get(f"imposed:{lever}"))) | (on & ~self.certified(lever))
            _, r = self.ally_ease(lever)
            r = np.broadcast_to(r, (N, T))
            since = np.where(r, np.maximum(0, np.cumsum(r, axis=1) - 1), np.maximum(0, np.cumsum(on, axis=1) - 1)) * dt
            leak = np.where(imp | r, li, lm)
            how = ally_leak_class(self.cfg, c_A, kind, lever)
            step = self.cfg["model"].get("leak_runoff", "exponential") == "step"

            def run():  # china.simulate's run: the window's share of the step, or the exponential run-off
                if step:
                    dw = c_A[f"leak_window_q:{lever}"] if f"leak_window_q:{lever}" in c_A else c_A.get("leak_window_q")
                    return np.clip((self.val(dw, np.inf) - since) / dt, 0.0, 1.0)
                dq = c_A[f"leak_decay_q:{lever}"] if f"leak_decay_q:{lever}" in c_A else c_A.get("leak_decay_q")
                return np.exp(-since / _max(self.val(dq, 1e9), EPS))

            if how is not None:  # china.simulate's ally_leak_scope (MT2)
                res = (1.0 if how == "none" else self.bite0(kind, pinned, moved)) * np.ones((N, T)) * self.relief_of(kind, lever)
                if self.floor_on(kind, lever):  # imposed_leak_floor_cover all (block LU): from the lever's start, no window
                    res = (
                        1 - self.floored(1 - (1.0 if how == "none" else self.bite0(kind, pinned, moved)) * np.ones((N, T)), lever, imp | r, 0.0)
                    ) * self.relief_of(kind, lever)
            elif self.floor_on(kind, lever):  # model.imposed_leak_floor (block LU)
                ru = run()
                res = (1 - self.floored(leak * ru, lever, imp | r, ru)) * self.relief_of(kind, lever)
            elif step:  # china.simulate's leak_runoff (D-HC-13)
                dw = c_A[f"leak_window_q:{lever}"] if f"leak_window_q:{lever}" in c_A else c_A.get("leak_window_q")  # None: no run-off
                res = (1 - leak * np.clip((self.val(dw, np.inf) - since) / dt, 0.0, 1.0)) * self.relief_of(kind, lever)
            else:
                dq = c_A[f"leak_decay_q:{lever}"] if f"leak_decay_q:{lever}" in c_A else c_A.get("leak_decay_q")  # None: no run-off
                res = (1 - leak * np.exp(-since / _max(self.val(dq, 1e9), EPS))) * self.relief_of(kind, lever)
            f = self.reach_of(kind, lever) if not moved else None
            if f is not None:  # china.simulate's service_reach: the imposed window reads 3(c)(3), the certified one the ally's law
                res = res * (f["us"] if "us" in f else np.where(imp | r, f["cb"], f["ca"]))
                if how == "none" and "us" not in f and svc_reach.cb_compliance(self.cfg):  # china.simulate's cb_service_compliance
                    res = res * np.where(imp | r, self.p[svc_reach.COMPLIANCE_ROW], 1.0)
            if kind == "service" and f"service_cbc:{lever}" in c_A and not moved:  # china.simulate's service_cbc (D-RS-FIX237-02)
                res = res * self.val(c_A[f"service_cbc:{lever}"])
        else:
            own = c_A.get(f"service:{lever}" if kind == "service" else f"eff:{lever}")
            if own is not None and (kind == "service" or self.scope is not None):
                # china.simulate's imposed_service_row (D-HC-64)
                res = self.val(svc_reach.own_service_row(self.cfg, own) if kind == "service" else own) * self.relief_of(kind, lever)
            else:
                res = self.bite0(kind, pinned, moved) * self.relief_of(kind, lever)
            f = self.reach_of(kind, lever) if not moved else None
            if f is not None:
                res = res * (f["us"] if "us" in f else f["cb"] if svc_reach.imposed_service(c_A, lever) else f["ca"])
        self._memo[key] = res
        return res

    def frac(self, key):
        c_A = self.c_A
        return self.p[c_A[key]] if isinstance(c_A.get(key), str) else c_A.get(key, 0.0)

    def whole(self, lever, item):
        w = _max(self.frac(lever), self.frac(item))
        if self.vendors_mode:
            w = _max(w, self.frac(item.rsplit(":", 1)[0]) if item.count(":") == 2 else 0.0)
        return w

    def partial(self, c, kind):
        return c ** self.p["scenario.partial_exponent"] if kind in self.bent else c

    def legal(self, lever, item):
        """china.simulate's legal: the legal cut on a part, without leakage (D-RS-FADE-07d item 4, the litho parts clock), after
        the ally's own easing and the US fold's relief (D-RS-FADE-07i, FB-FD-01)."""
        c_A = self.c_A
        if c_A.get(f"off:{item}") or (item.count(":") == 2 and c_A.get(f"off:{item.rsplit(':', 1)[0]}")):
            return np.zeros((self.N, self.T))
        return _nt(self.win(lever) * self.relief_of("part", lever) * self.partial(self.whole(lever, item), "part"), self.N, self.T)

    def cut(self, lever, item, kind=None):
        kind = kind or item.split(":")[0]
        key = ("cut", lever, item, kind)
        if key in self._memo:
            return self._memo[key]
        c_A = self.c_A
        if c_A.get(f"off:{item}") or (item.count(":") == 2 and c_A.get(f"off:{item.rsplit(':', 1)[0]}")):
            res = np.zeros((self.N, self.T))
        elif kind == "moved":  # china.cut moved (D-RS-COV239-01c): the window, relief and leakage, no licence factor
            res = _nt(self.win(lever) * self.bite("service", lever, moved=True) * self.whole(lever, item), self.N, self.T)
        elif kind == "part" and self.cfg["model"].get("parts_supply", "drawn") == "dry" and item in self.cfg["china"].get("parts_supply", {}).get("items", ()):
            # parts_supply dry (D-RS-FADE-06a, 06m; china.cut): no leakage on the litho group's scanner parts (bite 1)
            res = _nt(self.win(lever) * self.partial(self.whole(lever, item), kind), self.N, self.T)
        elif (
            kind == "part"
            and self.cfg["model"].get("parts_supply", "drawn") == "stocked"
            and item in self.cfg["china"].get("parts_supply", {}).get("items", ())
        ):
            # parts_supply stocked (D-RS-FADE-06m; china.cut): leakage at its row's high on the litho group's scanner parts only
            res = _nt(self.win(lever) * self.bite(kind, lever, pinned=True) * self.partial(self.whole(lever, item), kind), self.N, self.T)
        else:
            w = self.whole(lever, item)
            # items whose share is the same number get the same path: computed once (the same operations on the same values)
            vkey = None if _arr(w) else ("cutv", lever, kind, type(w).__name__, repr(w))
            if vkey is not None and vkey in self._memo:
                res = self._memo[vkey]
            else:
                res = self.win(lever) * self.bite(kind, lever) * self.partial(w, kind)
                res = _nt(res, self.N, self.T)
                if vkey is not None:
                    self._memo[vkey] = res
        if (
            c_A.get("covered_tier") == "prohibit"
            and kind in ("tool", "part")
            and not (c_A.get(f"off:{item}") or (item.count(":") == 2 and c_A.get(f"off:{item.rsplit(':', 1)[0]}")))
        ):
            # china.cut's covered_tier prohibit (D-RS-K8A237-03): the covered share's goods cut without licence leakage or ally easing
            c = covered_tier_share(self.p, self.cfg, item, lever, self.part_info, self.pre_kinds)
            c = np.asarray(c, dtype=float)[:, None] if np.ndim(c) == 1 else c
            ps = self.cfg["china"].get("parts_supply", {}).get("items", ())
            dry = kind == "part" and self.cfg["model"].get("parts_supply", "drawn") == "dry" and item in ps
            stocked = kind == "part" and self.cfg["model"].get("parts_supply", "drawn") == "stocked" and item in ps
            b0 = 1.0 if dry else self.tier_bite(kind, lever, stocked)
            us = self.relief["goods"] if self.us_levers is None or lever in self.us_levers else 1.0
            res = c * _nt(self.win(lever) * b0 * us * self.partial(self.whole(lever, item), kind), self.N, self.T) + (1 - c) * res
        self._memo[key] = res
        return res

    def new(self, chain, lever, kind):
        return 1.0 - self.p.get(f"{chain}.pre_cut.{lever}", 0.0) if kind in self.pre_kinds else 1.0


# --- groups -----------------------------------------------------------------------------------------------------------------------


def _group_static(p, cfg, grid, name, gc, N, first):
    """The parts of china._groups that do not depend on the scenario (shared by the baseline and its scenarios on one P)."""
    T = grid.n
    quarters = np.arange(T) * grid.dt_q
    lg = cfg["china"]["litho_group"]
    g = gc.get("params", name)
    get = lambda key: _get(p, g, key, "group")
    n_acq = p[f"{g}.N_W0"]
    unit = p["conv.cap0"] * (p["conv.d"] * p["conv.y_L"] * p["conv.h"] / p["conv.y_H"] if gc["chain"] == "hbm" else 1.0)
    headroom = get("headroom") * headroom_scale(p, cfg, gc)  # model.hbm_headroom (block HB, D231; core.headroom_scale)
    if "slack" in gc and cfg["model"].get("scanner_slack", True):
        headroom = headroom * p[gc["slack"]]
    qual = _isteps(grid, p["fleet.import_qual_lag_q"]) if cfg["model"].get("import_qual", "arrival") == "pipeline" else 0
    q_share = _ai_import_share(p, name, gc["chain"], cfg["model"]) if (np.any(qual) if _arr(qual) else qual) else 1.0
    buildout = buildout_on(p, cfg["model"], gc, g)
    if buildout:  # hbm_import_pace buildout (block HIP; china.buildout_pace): the HBM line's build-out, no pullforward
        a_rel = _nt(_ramp(quarters, 0.0, get("A_ramp_q"), p[f"{g}.A_rel_start"], p[f"{g}.A_rel_end"]) * get("A_scale"), N, T)
        once = (np.any(qual) if _arr(qual) else qual) and cfg["model"].get("import_backlog", "once") == "once"
        pipe_q = q_share * grid.dt_q * np.minimum(np.maximum(qual, 0), T) if once else 0.0
        G = lambda q: _nt(_grown(p, cfg, grid, p[f"{gc['growth']}.growth_q"], q), N, T)  # noqa: E731
        m0 = buildout_pace(p, get, n_acq, (G(quarters + grid.dt_q) - G(quarters)) / grid.dt_q, a_rel, a_rel[:, :1], pipe_q)
    else:
        m0 = import_pace(p, cfg["model"], g, lg, n_acq, get) * np.ones(T)  # import_rate (flag, block GR; china.import_pace)
    if cfg["model"].get("pullforward") and not buildout:
        m0 = m0 * (1 - p["import.pullforward_share"] * np.clip(quarters / _max(p["import.pullforward_decay_q"], grid.dt_q), 0.0, 1.0))
    m0 = _nt(m0, N, T)
    n0, fill = n_acq, m0[:, :1]  # import_backlog (FIX-046; china._groups): the working fleet at t=0 and the pipeline's t=0 rate
    if (np.any(qual) if _arr(qual) else qual) and cfg["model"].get("import_backlog", "once") == "once":
        n0, fill = _import_backlog(n_acq, fill, qual, q_share, T, grid.dt_q)
    tau_w = headroom * unit * get("kappa0") / n0
    if f"{g}.A_start" in p:
        a0 = _ramp(quarters, 0.0, get("A_ramp_q"), p[f"{g}.A_start"], p[f"{g}.A_end"])
    else:
        a0 = m0 * _ramp(quarters, 0.0, get("A_ramp_q"), p[f"{g}.A_rel_start"], p[f"{g}.A_rel_end"])
    a0 = a0 * get("A_scale")
    gain = np.ones(T)
    if cfg["model"].get("baseline_growth") in (True, "chain") and "growth" in gc:
        gain = _grown(p, cfg, grid, p[f"{gc['growth']}.growth_q"], quarters)
        if cfg["model"].get("growth_basis", "total") == "total":  # FIX-050 (china._groups, china.fleet_growth)
            m_in = _nt(_pipeline(m0, fill, qual, q_share, N, T), N, T)
            a_q = _lagged(a0, _isteps(grid, get("qual_lag_q")), N, T)
            fleet = 1.0 + _lagged((np.cumsum(m_in, axis=1) + get("tau_D_rel") * np.cumsum(a_q, axis=1)) * grid.dt_q, 1, N, T) / n0
            gain = per_tool_gain(gain, fleet, floor=not buildout)  # unfloored on a build-out pace (FX17; D277)
    vint = gc["vintage"] + ("_cn" if cfg["model"].get("foreign_fix") and any(k.startswith(f"{gc['vintage']}_cn.vintage.") for k in p) else "")
    years = sorted(y for k in p if k.startswith(f"{vint}.vintage.") if (y := int(k.rsplit(".", 1)[1])) + 0.5 <= grid.year[0])
    split_on = bool(cfg["model"].get("fleet_split"))
    k_cut = _nt((np.arange(T) - np.asarray(first)) * grid.dt_q, N, T)
    # dom_n0 (flag, D339; china.dom_n0_share, china._groups): the domestic share of t=0 capacity starts in vintage D; tau_w and the
    # growth base above stay on the whole fleet, n0 is from here the Western fleet.
    n0_D = 0.0
    if cfg["model"].get("dom_n0", "none") == "share":
        d_n0 = dom_n0_share(p, cfg, g)
        if np.ndim(n0) == 2:
            d_n0 = np.reshape(d_n0, (-1, 1)) if np.ndim(d_n0) == 1 else d_n0
            td = get("tau_D_rel")
            td = np.reshape(td, (-1, 1)) if np.ndim(td) == 1 else td
        else:
            td = get("tau_D_rel")
        n0_D, n0 = d_n0 * n0 / td, (1.0 - d_n0) * n0
    return dict(
        n0=n0,
        n0_D=n0_D,
        fill=fill,
        tau_w=tau_w,
        m0=m0,
        qual=qual,
        q_share=q_share,
        gain=_nt(gain, N, T),
        a0=a0,
        k_cut=k_cut,
        sp=_near_split(_fleet_shares(p, grid, name, gc["chain"], cfg["model"], N), p, cfg, gc["chain"], N) if split_on else None,
        tool_ages=[grid.year[0] - (y + 0.5) for y in years],
        tool_weights=[p[f"{vint}.vintage.{y}"] for y in years],
    )


_PCACHE: OrderedDict = OrderedDict()
# model keys no shared result reads (only _run's chain output does, each call): configs that differ in them share the results, so a
# robustness task's bottleneck modes on one P compute the static parts once
_UNSHARED_KEYS = ("bottleneck_mode",)


def _pmemo(P, cfg):
    """A dict for the results that depend only on P and the config, shared by the calls on one P (the baseline and its scenarios).
    Keyed on P's identity and the identities of its arrays (the entry holds P, so they stay unique while it lives) and on the
    config's model block (less _UNSHARED_KEYS) and China block. P's arrays must not be changed in place between calls."""
    fp = tuple(id(v) for v in P.values() if isinstance(v, np.ndarray))
    ck = (repr(sorted((k, repr(v)) for k, v in cfg["model"].items() if k not in _UNSHARED_KEYS)), id(cfg["china"]))
    e = _PCACHE.get(id(P))
    if e is None or e[0] is not P or e[1] != fp:
        e = (P, fp, {})
        _PCACHE[id(P)] = e
        while len(_PCACHE) > 1:
            _PCACHE.popitem(last=False)
    else:
        _PCACHE.move_to_end(id(P))
    by_cfg = e[2]
    if ck not in by_cfg:
        by_cfg[ck] = {"_china": cfg["china"]}  # held, so its id stays unique
        while len(by_cfg) > 2:
            by_cfg.pop(next(iter(by_cfg)))
    return by_cfg[ck]


def _stackT(xs, N, T):
    """Series by step (N, T) of K items as one (T, K, N) array (a step's values contiguous): the numpy path's layout."""
    out = np.empty((T, len(xs), N))
    for k, x in enumerate(xs):
        out[:, k, :] = np.broadcast_to(x, (N, T)).T
    return out


def _stackK(xs, N, T):
    """Series by step (N, T) of K items as one (K, N, T) array (a draw's steps contiguous): the kernel's layout."""
    out = np.empty((len(xs), N, T))
    for k, x in enumerate(xs):
        out[k] = x
    return out


def _memo(memo, key, fn):
    if memo is None:
        return fn()
    if key not in memo:
        memo[key] = fn()
    return memo[key]


# --- the discrete fade form (D-RS-E2-1) and the fleet takeover response (D-RS-E2-2) ----------------------------------------------
# Both are off by default (model.fade_form not discrete (reach since D-RS-FADE-07), model.fleet_takeover false) and then read nothing and change nothing. Their
# rows are in params_resp/, which is read only when a flag asks for it (add it to params_dir). The batch engine only (china.simulate
# refuses the flags).


def _e2_check(p, cfg):
    """Fail early, saying what to do, when an E2 flag is on and its rows are not in the parameter table."""
    m = cfg["model"]
    rt = cfg["china"].get("reach", {}).get("table")
    need = (
        (["fade.discrete.scanner.runway_q"] if m.get("fade_form", "continuous") == "discrete" else [])
        + (["takeover.p_ban"] if m.get("fleet_takeover") else [])
        + (
            [f"svc.{rt}.reach_{t}.{lv}" for t in ("F", "O") for lv in REACH_LEVELS] + [f"svc.{rt}.repair_down"]
            if m.get("fade_form", "continuous") == "reach"
            else []
        )
    )
    missing = [r for r in need if r not in p]
    if missing:
        raise KeyError(
            f"bchina: {missing} not in the parameter table: model.fade_form reach reads params/fade_reach.csv (D-RS-FADE-07); "
            "model.fade_form discrete and model.fleet_takeover read params_resp/ (put it in params_dir beside params/)"
        )


def _ramp_q(x, lag, ramp):
    """0 until `lag` quarters, then a straight line to 1 over `ramp` quarters (x in quarters; per draw, broadcast)."""
    return np.clip((x - lag) / np.maximum(ramp, EPS), 0.0, 1.0)


def _takeover(p, cfg, X, c_A, comps, grid, N, T):
    """model.fleet_takeover (D-RS-E2-2): the takeover per draw. It is triggered by the litho group's service cut (`comps`, the fade's
    [(cut share (N, T), lever)]: with certainty, from the first step it is cut, 192-note #5) or by a scenario marked takeover_ban (a full
    immersion sales ban: where takeover.u < takeover.p_ban, from the scenario's start). None when it is triggered in no draw. Returns
    fired (N,), b (N,) its step (T where not fired), on (N, T) the steps since it, off (N, 1) quarters from the cut's start to it, the
    reverse-engineered shares re_spares and re_optics (N, T), and a tag for the memo keys."""
    dt = grid.dt_q
    tot = np.zeros((N, T))
    for c, _ in comps:
        tot = tot + _nt(c, N, T)
    pos = tot > 0
    fired = pos.any(axis=1)
    b = np.where(fired, np.argmax(pos, axis=1), T)
    f0 = _n1(X.first, N).astype(np.int64)
    if c_A.get("takeover_ban"):
        ban = _n1(p["takeover.u"] < p["takeover.p_ban"], N) > 0
        b = np.where(ban, np.minimum(b, f0), b)
        fired = fired | ban
    if not np.any(fired):
        return None
    tau = (np.arange(T)[None, :] - b[:, None]) * dt
    on = fired[:, None] & (tau >= 0)

    legs = cfg["model"].get("takeover_legs", "all")  # all | unlock (no cover, no reverse engineering): a decomposition
    if legs not in ("all", "unlock", "no_unlock"):  # no_unlock: the spec takeover_no_unlock (D-RS-INT-TAKEOVER, -ALPHA, -GATE)
        raise ValueError(f"model.takeover_legs: {legs}")

    def re(kind):
        if legs == "unlock":
            return np.zeros((N, T))
        return np.where(on, p[f"takeover.re_{kind}_max"] * _ramp_q(tau, p[f"takeover.re_{kind}_lag_q"], p[f"takeover.re_{kind}_ramp_q"]), 0.0)

    return dict(
        fired=fired,
        b=b,
        on=on,
        off=np.where(fired, (b - f0) * dt, 0.0)[:, None],
        re_spares=re("spares"),
        re_optics=re("optics"),
        cover=legs in ("all", "no_unlock"),
        legs=legs,
        tag=fired.tobytes() + b.astype(np.int64).tobytes(),
    )


def _takeover_policy(p, cfg, pol, tk):
    """model.fleet_takeover: the reallocation a takeover unlocks (D-RS-E2-2, rule made explicit in D-RS-E2-3). In each draw where the
    takeover fired the effective policy is the STRONGER of the combo's own policy (its `realloc`) and the unlocked policy
    (model.takeover_realloc, default drawn: realloc.intensity, every channel): where either moves nothing the other one; else their join,
    channel by channel: the larger intensity, the far channels open if either opens them, the lower floor on the rest's output among
    the sides that open far channels (a side without far channels, mix, does not lift the other's floor). The join is monotone (a stronger combo policy never gives less reallocation), so under the takeover the
    cells order none <= mix <= floor <= full in reallocation; mix and floor, which already move at intensity 1, join the drawn
    policy's far channels and so become full. Where the takeover did not fire the combo's policy stands. The lags of the channels a
    draw has only because of the takeover (combo intensity 0) run from the takeover (`off_q`, read in _run and the service channel);
    the rest keep the cut's clock. The intensity, floor and lag offset are per draw; `far` is one flag for the batch, so a batch with
    a draw whose takeover did not fire, whose combo moves near channels only, and a join that opens the far ones is refused."""
    if pol is None or tk is None:
        return pol
    if tk.get("legs") == "no_unlock":  # D-RS-INT-TAKEOVER-GATE: the takeover acts through its cover and parts legs only; the
        return pol  # combo's own reallocation policy and its floor stand (nothing is unlocked)
    un = realloc_policy(p, {"realloc": cfg["model"].get("takeover_realloc", "drawn")})
    N = tk["fired"].shape[0]
    fired = tk["fired"][:, None]
    col = lambda x: np.broadcast_to(np.asarray(x, dtype=float).reshape(-1, 1) if np.ndim(x) else np.asarray(x, dtype=float), (N, 1))
    la, lb, fa, fb = col(pol["lam"]), col(un["lam"]), col(pol["floor"]), col(un["floor"])
    a0, b0 = la <= 0, lb <= 0
    join = fired & ~a0 & ~b0
    lam = np.where(fired, np.where(a0, lb, np.where(b0, la, np.maximum(la, lb))), la)
    # the floor binds the far channels only: a side without them (mix, none) does not lift the other's floor
    fa_far = fa if pol["far"] else np.full((N, 1), np.inf)
    fb_far = fb if un["far"] else np.full((N, 1), np.inf)
    both_floor = np.minimum(fa_far, fb_far)
    both_floor = np.where(np.isinf(both_floor), 0.0, both_floor)
    floor = np.where(fired, np.where(a0, fb, np.where(b0, fa, both_floor)), fa)
    uses_b = fired & ~b0
    far = bool(pol["far"]) or (bool(un["far"]) and bool(np.any(uses_b)))
    if far and not pol["far"] and np.any(~fired & ~a0):
        raise NotImplementedError(
            "bchina: fleet_takeover joins far channels in some draws while a draw without the takeover reallocates near channels only (one far flag per batch)"
        )
    off_q = np.where(fired & a0 & ~b0, tk["off"], 0.0)
    return dict(name=f"{pol['name']}+takeover:{un['name']}", lam=lam, far=far, floor=floor if np.any(floor > 0) else 0.0, off_q=off_q, joined=join)


def _discrete_gone(p, cfg, table, has, b, tk, re_on, N, T, dt):
    """model.fade_form discrete (D-RS-E2-1): the share of an unserviced tool's output lost, per draw and step, for the tools whose
    service is cut from step b (has: the draws where it is cut). PM is in-house, so nothing drifts; the loss is three terms, each from
    the fade.discrete.<class> rows (class by china.severity: scanner, process):
      - hard-downs at hard_down_yr a tool: while the runway lasts the fab fixes the share fix_inhouse (down repair_q quarters each, a
        steady share hard_down x fix x repair_q of the fleet); the rest, and after the runway all but the share fix_inhouse x the
        reverse-engineered stage and optics share (fleet_takeover), are lost for good (a cumulative hazard);
      - stockouts: after runway_q, the share stockout_max of the tools is down for want of an OEM spare, reached over cliff_q quarters
        (a cliff when short), less the reverse-engineered spares share (fleet_takeover);
      - combined as independent: 1 - (1 - lost)(1 - in repair)(1 - stocked out)."""
    cls = cfg["china"].get("severity", {}).get(table, "process") if table else "process"
    g = lambda k: p[f"fade.discrete.{cls}.{k}"]
    since = (np.arange(T)[None, :] - np.asarray(b).reshape(N, 1)) * dt
    act = has[:, None] & (since >= 0)
    runway, lam_q = g("runway_q"), g("hard_down_yr") / 4.0
    re_sp = tk["re_spares"] if (tk is not None and re_on) else 0.0
    re_op = tk["re_optics"] if (tk is not None and re_on) else 0.0
    fix = g("fix_inhouse") * np.where(since < runway, 1.0, re_op)
    lost = 1.0 - np.exp(-np.cumsum(np.where(act, lam_q * (1.0 - fix) * dt, 0.0), axis=1))
    repair = np.where(act, np.minimum(1.0, lam_q * fix * g("repair_q")), 0.0)
    stock = np.where(act, g("stockout_max") * _ramp_q(since, runway, g("cliff_q")) * (1.0 - re_sp), 0.0)
    return 1.0 - (1.0 - lost) * (1.0 - repair) * (1.0 - stock)


def _groups(p, cfg, grid, X, c_A, N, memo=None):
    """china._groups per draw (X: the cut machinery; memo: the results shared by the calls on one P)."""
    T = grid.n
    cut, new, first = X.cut, X.new, X.first
    out = {}
    reach_s_brick_guard(cfg, (c_A or {}).get("brick"))  # china.reach_s_brick_guard (D-RS-FADE-07c)
    e2_tk = bool(cfg["model"].get("fleet_takeover"))  # model.fleet_takeover (D-RS-E2-2)
    e2_discrete = cfg["model"].get("fade_form", "continuous") == "discrete"  # model.fade_form (D-RS-E2-1)
    if e2_tk or e2_discrete or cfg["model"].get("fade_form", "continuous") == "reach":  # reach: D-RS-FADE-06
        _e2_check(p, cfg)
        if e2_tk and (next(iter(cfg["china"]["groups"])) != cfg["china"]["litho_group"] or cfg["model"].get("service_mode") != "decay"):
            raise NotImplementedError("bchina: fleet_takeover needs the litho group first in china.groups and service_mode decay")
        if e2_tk and cfg["model"].get("takeover_legs", "all") == "no_unlock" and cfg["model"].get("service_local"):
            raise ValueError(
                "bchina: takeover_no_unlock refuses service_local (and mechanisms_all, which sets it): both add a local cover "
                "to the same clipped service cover (D-RS-INT-TAKEOVER item 2)"
            )
    tk = None
    for name, gc in cfg["china"]["groups"].items():
        g = gc.get("params", name)
        get = lambda key, g=g: _get(p, g, key, "group")
        if cfg["model"].get("hbm_backend_pre_cut", "chain") == "none" and name in cfg["china"].get("uncut_today", ()):
            new_g = lambda chain, lever, kind: 1.0
        else:
            new_g = new
        st = _memo(memo, ("group", name), lambda name=name, gc=gc: _group_static(p, cfg, grid, name, gc, N, first))
        n0, fill, tau_w, m0, qual, q_share, gain, a0 = (st[k] for k in ("n0", "fill", "tau_w", "m0", "qual", "q_share", "gain", "a0"))
        n0_D = st.get("n0_D", 0.0)  # dom_n0 (D339)
        tool_lever, ch = gc.get("tool_lever", p[f"{g}.tool_lever"]), gc["chain"]
        lost = m0 * cut(tool_lever, f"tool:{name}") * new_g(ch, tool_lever, "tool")
        v = _vendors(p, cfg, name)
        split = v[0] if v is not None else None
        nonempty = v[2] if v is not None else False
        split_pos = v[1] if v is not None else None
        split_ex = v[3] if v is not None else None
        m_by = None
        if split:
            lost_s = 0
            for lever, share in split.items():
                lost_s = lost_s + share * cut(lever, f"tool:{name}:{lever}") * new_g(ch, lever, "tool")
            lost = _where(nonempty, m0 * lost_s, lost)
            m_by = {lever: m0 * share * (1 - cut(lever, f"tool:{name}:{lever}") * new_g(ch, lever, "tool")) for lever, share in split.items()}
        lost = _nt(lost, N, T)
        if cfg["model"].get("surge"):  # china._groups (surge_window, D-HC-49: china.surge_at)
            anypos = np.any(lost > 0, axis=1, keepdims=True)
            fi, window = _surge_at(lost, first, p, cfg, grid, N)
            surge = (_surge_multiple(p, cfg, "tool") - 1.0) * window * _surge_share(lost, m0, cfg, N)
            idx = np.maximum(fi - 1, 0)
            mod = lost.copy()
            rows = np.arange(N)
            mod[rows, idx] -= _n1(surge, N) * m0[rows, fi] / grid.dt_q
            lost = np.where(anypos, mod, lost)
        brick_group = bool((c_A or {}).get("brick")) and bool(gc.get("brick"))
        bricked = brick_group & (p["brick.u"] < p["brick.possible"]) if brick_group else False
        teardown = None
        if np.any(bricked):
            open_ = 1.0 - p["brick.teardown.already_captured"]
            teardown = (bricked, 1.0 + (p["brick.teardown.rate_mult"] - 1.0) * open_, p["brick.teardown.lag_cut_q"] * open_)
        # teardown (flag; china._groups): denial also tears down a fade scenario's service-cut scanners, scaled per draw by k.
        # J-01 (D-RS-BF-01a): chosen by draw, as china._groups does: a bricked draw takes the brick teardown above, every other draw the
        # denial teardown (was: none for the whole batch once any draw was bricked).
        if (teardown is None or not np.all(bricked)) and cfg["model"].get("teardown", "brick") == "denial" and gc.get("brick"):
            k = np.clip(np.max(_nt(X.cut(tool_lever, f"tool:{name}", "service"), N, T), axis=1), 0.0, 1.0)
            k = k.reshape(np.shape(p["brick.teardown.already_captured"])) if np.size(p["brick.teardown.already_captured"]) == N else k
            if np.any((k > 0) & ~np.asarray(bricked, dtype=bool)):
                open_ = (1.0 - p["brick.teardown.already_captured"]) * k
                den = (k > 0, 1.0 + (p["brick.teardown.rate_mult"] - 1.0) * open_, p["brick.teardown.lag_cut_q"] * open_)
                teardown = (
                    den if teardown is None else (teardown[0] | den[0], _where(teardown[0], teardown[1], den[1]), _where(teardown[0], teardown[2], den[2]))
                )
        a_tool, d_tool = p[f"{g}.alpha_tool"], p[f"{g}.delta_tool_q"]
        if teardown:
            a_tool = _where(teardown[0], _min(1.0, a_tool * teardown[1]), a_tool)
            d_tool = _where(teardown[0], _max(0.0, d_tool - teardown[2]), d_tool)
        deliveries = a0 + a_tool * _lagged(np.maximum(lost, 0.0), _isteps(grid, d_tool), N, T)
        # china's dom_tool_parts (MT2); FIX-100: each lever's own start
        # FIX-103 (D351; china._groups): the new part of a lever's cut only (china_pre_cut: new_g)
        deliveries = deliveries * dom_kit(
            p,
            cfg,
            g,
            lambda L: cut(L, f"part:dom_{name}:{L}", "part") * new_g(ch, L, "part"),  # noqa: B023
            np.arange(T) * grid.dt_q,
            np.asarray(first) * grid.dt_q,
            lambda L: first_on(X.win(L), grid.dt_q),
        )
        fade = np.ones(T)
        covered = service_cover(p, cfg, g, gc)  # china._groups (service_scope)

        def rest(lever, covered=covered, ch=ch, new=new_g):
            with np.errstate(divide="ignore", invalid="ignore"):
                return (
                    _where(np.asarray(covered) > 0, _max(0.0, 1.0 - (1.0 - new(ch, lever, "service")) / covered), 1.0)
                    if _arr(covered)
                    else (_max(0.0, 1.0 - (1.0 - new(ch, lever, "service")) / covered) if covered > 0 else 1.0)
                )

        split_on = bool(cfg["model"].get("fleet_split"))
        sp = st["sp"]
        pol = realloc_policy(p, c_A or {}) if split_on else None
        if e2_tk:
            pol = _takeover_policy(p, cfg, pol, tk)
        svc_cover = split_cover(covered, sp["s"][:, :1]) if split_on else {"ai": covered, "rest": covered, "fleet": covered}  # FIX-081

        def rest_of(lever, which, svc_cover=svc_cover, ch=ch, new=new_g, sp=sp, rest=rest, split_on=split_on):
            if not split_on:
                return rest(lever)
            pre = 1.0 - new(ch, lever, "service")
            fab0, s0 = sp["fab"][:, :1], sp["s"][:, :1]
            with np.errstate(divide="ignore", invalid="ignore"):
                pre_ai = np.minimum(1.0, pre * (1 - p["fleet.pre_cut_conc"]) + p["fleet.pre_cut_conc"] * np.minimum(1.0, pre / fab0))
                pre_ai = pre_cut_ai(p, cfg, ch, lever, pre_ai)  # china.simulate's pre_cut_ai (MT2)
                pre_x = pre_ai if which == "ai" else np.clip((pre - s0 * pre_ai) / (1 - s0), 0.0, 1.0)
                return _where(np.asarray(svc_cover[which]) > 0, np.maximum(0.0, 1.0 - pre_x / svc_cover[which]), 1.0)

        svc = {"ai": np.ones((N, T)), "rest": np.ones((N, T))}
        svc_un = None  # china._groups (D-RS-COV239-01 (2b)): a moved (unserviced) tool's multiplier on the AI lines
        brick = np.ones(T)
        if cfg["model"].get("service_mode") == "decay":
            comps = [(cut(tool_lever, f"tool:{name}", "service"), tool_lever)]
            if cfg["model"].get("service_vendors", "lever") == "share" and "service_levers" in gc:
                comps = [(_fleet_share(p, share) * cut(lever, f"tool:{name}", "service"), lever) for lever, share in gc["service_levers"].items()]
            if split and cfg["model"].get("service_vendors", "lever") == "share":

                def fleet_of(m, share, fill=fill, n0=n0, qual=qual, q_share=q_share):
                    return n0 * share + _lagged(np.cumsum(_nt(_pipeline(m, fill * share, qual, q_share, N, T), N, T), axis=1) * grid.dt_q, 1, N, T)

                fleet = {}
                for lever, share in split.items():
                    if np.any(cut(lever, f"tool:{name}:{lever}")):
                        fleet[lever] = fleet_of(m_by[lever], share)
                    else:  # no cut on this lever (every value +-0): the fleet is the uncut one, which reads P only
                        fleet[lever] = _memo(
                            memo,
                            ("fleet0", name, lever),
                            lambda lever=lever, share=share, fleet_of=fleet_of, m0=m0, new_g=new_g, ch=ch: fleet_of(
                                m0 * share * (1 - np.zeros((N, T)) * new_g(ch, lever, "tool")), share
                            ),
                        )

                def others(m0=m0, fill=fill, n0=n0, qual=qual, q_share=q_share, split=split, split_ex=split_ex, split_pos=split_pos):
                    total, _ = _pysum([(split[lv], split_ex[lv], split_pos[lv]) for lv in split])
                    other = _max(0.0, 1.0 - total)
                    return other * (n0 + _lagged(np.cumsum(_nt(_pipeline(m0, fill, qual, q_share, N, T), N, T), axis=1) * grid.dt_q, 1, N, T))

                whole = 0
                for x in fleet.values():
                    whole = whole + x
                whole = whole + _memo(memo, ("fleet_other", name), others)  # P only
                comps_s = [(fleet[lever] / whole * cut(lever, f"tool:{name}:{lever}", "service"), lever) for lever in split]
                if _arr(nonempty) and not np.all(nonempty):
                    # a draw whose split is empty keeps the group's own levers (comps above): both lists, each zero where it is not used
                    comps = [(np.where(nonempty, 0.0, c), lv) for c, lv in comps] + [(np.where(nonempty, c, 0.0), lv) for c, lv in comps_s]
                elif np.all(nonempty):
                    comps = comps_s
            if e2_tk and name == cfg["china"]["litho_group"]:
                tk = _takeover(p, cfg, X, c_A or {}, comps, grid, N, T)
                pol = _takeover_policy(p, cfg, pol, tk)
            tk_tag = tk["tag"] if tk is not None else None
            table = gc.get("subsystems") if cfg["model"].get("service_fade", "single") == "subsystems" else None
            if isinstance(table, dict):
                table = table[cfg["model"].get("scanner_table", "q1")]
            k_cut = st["k_cut"]
            if table:

                def coverage(table=table, k_cut=k_cut, pol=pol, split_on=split_on, sp=sp, gc=gc, tk=tk, k0=k_cut):
                    """The recalibration coverage (ai, rest): read only by drift, whose results are shared by the calls on one P."""
                    cv = f"service.{gc.get('cover', table)}"
                    cover = np.minimum(p[f"{cv}.cover"] + p[f"{cv}.cover_growth_q"] * np.maximum(k_cut, 0.0), _max(p[f"{cv}.cover_max"], p[f"{cv}.cover"]))
                    dom = np.clip(cover, 0.0, 1.0)  # china._groups (D-RS-COV239-01 (3)): before the OEMs' local staff
                    if cfg["model"].get("service_local"):
                        cover = cover + p["service.local_cover"] * (k_cut >= p["service.local_lag_q"])
                    if tk is not None and tk["cover"]:  # model.fleet_takeover: the local vendor's cover, takeover.local_lag_q after the takeover
                        cover = cover + p["takeover.local_cover"] * (
                            tk["on"] & (k0 >= tk["off"] + p["takeover.local_lag_q"])
                        )  # the scenario's clock (tk["off"] is on it)
                    cover = np.clip(cover, 0.0, 1.0)
                    cov = {"ai": cover, "rest": cover}
                    lam_on = pol is not None and (np.any(pol["lam"] > 0) if _arr(pol["lam"]) else pol["lam"] > 0)
                    if split_on and lam_on:
                        donors = (1 - sp["s"]) if pol["far"] else sp.get("near_svc", sp["near"])  # china.simulate (FX11): the whole near pool
                        lag_s = p["realloc.service.lag_q"] + (pol["off_q"] if "off_q" in pol else 0.0)
                        open_ = _reached(lag_s, p["realloc.service.ramp_q"], k_cut, grid.dt_q) * pol["lam"] * p["realloc.service.reach"]
                        if pol["far"] and cfg["model"].get("service_local") and realloc_coverage_lost(cfg):
                            # china._groups (D-RS-COV239-01 (3)): the OEMs' local staff move from the near pool only
                            oem = cover - np.minimum(dom, cover)
                            want = np.minimum(1.0, cover + open_ * ((cover - oem) * donors + oem * sp.get("near_svc", sp["near"])) / sp["s"])
                        else:
                            want = np.minimum(1.0, cover * (1 + open_ * donors / sp["s"]))
                        if np.any(np.asarray(pol["floor"]) > 0):
                            want = np.where(np.asarray(pol["floor"]) > 0, np.minimum(want, cover + (1 - pol["floor"]) * cover * (1 - sp["s"]) / sp["s"]), want)
                        c_ai, c_rest = want, np.maximum(0.0, (cover * (1 - sp["s"]) - (want - cover) * sp["s"]) / (1 - sp["s"]))
                        if _arr(pol["lam"]):
                            c_ai, c_rest = np.where(pol["lam"] > 0, c_ai, cover), np.where(pol["lam"] > 0, c_rest, cover)
                        cov = {"ai": c_ai, "rest": c_rest}
                    return cov

                gate = (
                    cfg["china"].get("gate", {})
                    if cfg["model"].get("scanner_gate", "holds") == "fails" and table == cfg["china"].get("gate", {}).get("table")
                    else {}
                )
                cs = cfg["china"].get("setup", {})
                ev = {}
                if cfg["model"].get("setup_mode", "recal") == "event" and table == cs.get("table"):
                    pv, lam_ = p[f"svc.{table}.setup.p_{cfg['model'].get('setup_p', 'central')}"], p[f"svc.{table}.setup.lambda_q"]
                    ev = {
                        cs["yield"]: lam_ * setup_yield_rate(p, cfg, table, pv),
                        cs["uptime"]: lam_ * p[f"svc.{table}.setup.hours"] / p[f"svc.{table}.setup.hours_q"] * pv,
                    }
                cc = cfg["china"].get("coupling", {})

                def loop_of(k_cut, table=table, cc=cc):
                    """The coupling loop terms on a clock k_cut (model.cut_clock, D-RS-FADE-06f; china._groups)."""
                    loop = {}
                    if cfg["model"].get("coupling") and table == cc.get("table"):
                        loop = {s: p["_rows"][f"svc.{table}.{s}.drift_q"][1] for s in cc["rows"]}
                        tot = sum(loop.values())
                        loop = {s: p[f"svc.{table}.coupling.U"] * c / tot * p[f"svc.{table}.coupling.r"] * np.maximum(k_cut, 0.0) for s, c in loop.items()}
                    return loop

                loop = loop_of(k_cut)
                curves = cfg["model"].get("yield_map", "node_x") == "curves"
                same = cfg["model"].get("process_node_x", "rows") == "q7" and table in cfg["china"].get("same_process", ())

                wc = drift_weight(p, cfg)  # china._groups (drift_combine, block LB)
                rs = reach_spec(p, cfg, table)  # china._groups (fade_form reach, D-RS-FADE-06); None otherwise
                rtag = rs["tag"] if rs is not None else ()

                def drift(
                    which,
                    table=table,
                    ev=ev,
                    gate=gate,
                    loop=loop,
                    curves=curves,
                    same=same,
                    cov=None,
                    k_cut=k_cut,
                    split_on=split_on,
                    wc=wc,
                    rs=rs,
                    k_age=None,
                ):
                    rate, rows, aged, per = {}, [], ageing_rows(cfg, table), {}
                    for entry in cfg["china"]["subsystems"][table]:
                        sub, channel = entry[0], entry[1]
                        alias = f"svc.{entry[2]}" if len(entry) > 2 else f"svc.{table}.{sub}"
                        curved = curves and channel in ("overlay", "focus", "cd", "split")
                        held = rs is not None and sub in rs["held"]
                        if held and sub not in loop:
                            continue  # fade_form reach: a held row is not read (skipped, never zeroed: the coupling split reads _rows)
                        if sub in ev:
                            r = ev[sub] * np.ones((N, T))
                        else:
                            slow = (
                                p.get(f"svc.{table}.{sub}.node_x", p.get(f"{alias}.node_x"))
                                if channel != "uptime" and not curved and which == "rest" and split_on and not same
                                else 1.0
                            )
                            recal = 0.0 if sub in gate.get("no_recal", ()) else p[f"{alias}.recal"]
                            grow = 1 + p["svc.gate.coupling_q"] * np.maximum(k_cut, 0.0) if sub in gate.get("coupled", ()) else 1.0
                            if rs is None:
                                r = (_drift_rate(p, cfg, table, sub) * grow + loop.get(sub, 0.0)) / slow * (1 - recal * cov[which])
                            else:
                                d = 0.0 if held else _drift_rate(p, cfg, table, sub) * grow
                                r = reach_rate(reach_for(rs, which, channel), sub, d, loop.get(sub, 0.0), slow, recal, cov[which])
                        rows.append((sub, channel, curved, r))
                    if aged:  # china._groups (ageing_basis pulses, D259)
                        use = ageing_use(sum(r for _, ch_, _, r in rows if ch_ == "uptime") + np.zeros((N, T)), k_cut if k_age is None else k_age, grid.dt_q)
                        rows = [(sub, ch_, cv, r * use if sub in aged else r) for sub, ch_, cv, r in rows]
                    for _sub, channel, curved, r in rows:
                        share = p[f"svc.{table}.overlay_share"] if channel == "split" else 1.0
                        for ch_, w in (("overlay", share), ("focus", 1 - share)) if channel == "split" else ((channel, 1.0),):
                            ch_ = ch_ if curved or ch_ == "uptime" else "yield"
                            rate[ch_] = rate.get(ch_, 0.0) + r * w
                            if curved and wc is not None:
                                per.setdefault(ch_, []).append(r * w)
                    out_ = {ch_: np.cumsum(_nt(x * grid.dt_q, N, T), axis=1) for ch_, x in rate.items()}
                    if per:
                        out_["_rows"] = {ch_: [np.cumsum(_nt(x * grid.dt_q, N, T), axis=1) for x in xs] for ch_, xs in per.items()}
                    return out_

                cum = _memo(
                    memo,
                    ("cum", name, table, pol["name"] if pol else None) + ((tk_tag,) if tk_tag is not None else ()) + rtag,
                    lambda drift=drift, svc=svc, coverage=coverage: (lambda cov: {which: drift(which, cov=cov) for which in svc})(coverage()),
                )

                lever_clock = cfg["model"].get("cut_clock", "scenario") == "lever"

                def cum_for(
                    b,
                    cum=cum,
                    drift=drift,
                    svc=svc,
                    coverage=coverage,
                    loop_of=loop_of,
                    lever_clock=lever_clock,
                    k0=k_cut,
                    key=("cum", name, table, pol["name"] if pol else None) + ((tk_tag,) if tk_tag is not None else ()) + rtag,
                ):
                    """model.cut_clock (D-RS-FADE-06f; china._groups): scenario (default) reads cum, every rate on the clock of the scenario's
                    first cut; lever: drift, coupling and cover growth on the clock of this lever's own first cut, step b by draw."""
                    if not lever_clock:
                        return cum
                    k = _nt((np.arange(T)[None, :] - np.asarray(b).reshape(N, 1)) * grid.dt_q, N, T)
                    terms = clock_terms(cfg)

                    def build():
                        cov = coverage(k_cut=k) if "cover" in terms else coverage()
                        lp = loop_of(k) if "loop" in terms else loop_of(k0)
                        return {
                            which: drift(which, cov=cov, k_cut=k if "grow" in terms else k0, loop=lp, k_age=k if "ageing" in terms else k0) for which in svc
                        }

                    return _memo(memo, key + ("lever", terms, np.asarray(b).tobytes()), build)

                def kept(which, b, rs=rs, **kw):
                    """_kept0 (repair_down is a parts term since D-RS-FADE-07d: china.reach_repair, on the litho parts clock)."""
                    return _kept0(which, b, **kw)

                def _kept0(which, b, cum_for=cum_for, split_on=split_on, wc=wc):
                    rows = np.arange(N)
                    cum = cum_for(b)
                    inc = {ch_: np.maximum(0.0, x - x[rows, b][:, None]) for ch_, x in cum[which].items() if ch_ != "_rows"}
                    tot = 0
                    for ch_, x in inc.items():
                        if ch_ in ("uptime", "yield"):
                            tot = tot + x
                    plain = np.exp(-tot)
                    on = {ch_: x for ch_, x in inc.items() if ch_ in ("overlay", "focus", "cd")}
                    if not on:
                        return plain
                    per = cum[which].get("_rows", {})  # china._groups' kept (drift_combine drawn, block LB)
                    on = {
                        ch_: combine_rows(p, cfg, ch_, x, [np.maximum(0.0, r - r[rows, b][:, None]) for r in per[ch_]], wc) if ch_ in per else x
                        for ch_, x in on.items()
                    }
                    if which == "rest" and split_on:
                        return plain * np.prod([_on_curve(p, cfg, "rest", ch_, x) for ch_, x in on.items()], axis=0)
                    h = hbm_curve_share(p, cfg)  # front_end_split (block SPL): None, the logic curve alone
                    y = lambda seg: np.prod([_on_curve(p, cfg, seg, ch_, x) for ch_, x in on.items()], axis=0)
                    return plain * (y("logic") if h is None else (1 - h) * y("logic") + h * y("hbm"))

            if np.any(bricked):
                bk = brick_clock(comps, p["brick.exposed_share"], p["brick.delay_q"], grid.dt_q)  # china.brick_clock (F2, D-RS-BF-01)
                brick = np.where(bricked, bk, 1.0)
            repair_clock = None
            if table and rs is not None:
                # the litho parts clock (china._groups, D-RS-FADE-07d item 4): the legal cut on the ASML-origin parts
                ri = repair_items(p, cfg)
                repair_clock = np.clip(np.max([_nt(X.legal(lv, it) * new_g(gc["chain"], lv, "part"), N, T) for lv, it in ri], axis=0), 0.0, 1.0) if ri else None
            for which in svc if not brick_group else ():
                loss = 0.0
                for c, lever in comps:
                    # rest_of reads P and the config only (new is the pre-cut share): shared by the calls on one P
                    ro = _memo(memo, ("rest_of", name, lever, which), lambda lever=lever, which=which, rest_of=rest_of: rest_of(lever, which))
                    c = c * ro * svc_cover[which]
                    c = _nt(c, N, T)
                    if table:
                        if not np.any(c):  # every value +-0: the term is +-0 (gone is 0 where nothing is cut), and loss + 0 is loss
                            continue
                        pos = c > 0
                        has = pos.any(axis=1)
                        b = np.argmax(pos, axis=1)
                        if e2_discrete:  # model.fade_form discrete (D-RS-E2-1): stockouts and hard-downs, no drift
                            gone = _discrete_gone(p, cfg, table, has, b, tk, name in cfg["china"].get("takeover", {}).get("re_groups", ()), N, T, grid.dt_q)
                            loss = loss + c * gone
                            continue
                        kb = _memo(
                            memo,
                            ("kept", name, table, pol["name"] if pol else None, which, b.tobytes())
                            + ((tk_tag,) if tk_tag is not None else ())
                            + rtag
                            + (("lever", clock_terms(cfg)) if lever_clock else ()),
                            lambda kept=kept, which=which, b=b: kept(which, b),
                        )
                        gone = np.where(has[:, None], 1 - kb, 0.0)
                        if cfg["model"].get("fade_floor", "none") == "row":  # china.fade_floor (block MT)
                            gone = (1 - fade_floor(p, cfg, table)) * gone
                        loss = loss + c * gone
                        continue
                    if e2_discrete:  # model.fade_form discrete under service_fade single: the same terms, class process
                        pos = c > 0
                        loss = loss + c * _discrete_gone(
                            p,
                            cfg,
                            None,
                            pos.any(axis=1),
                            np.argmax(pos, axis=1),
                            tk,
                            name in cfg["china"].get("takeover", {}).get("re_groups", ()),
                            N,
                            T,
                            grid.dt_q,
                        )
                        continue
                    since = np.maximum(0.0, np.cumsum(c > 0, axis=1) - 1) * grid.dt_q
                    left = 1.0
                    if cfg["model"].get("service_shape", "plateau") == "recover":
                        left = 1 - get("service_recover") * (1 - np.exp(-since / get("service_learn_q")))
                    loss = loss + c * (1 - np.exp(-since / get("service_tau_q"))) * left * get("service_loss")
                svc[which] = _nt(1 - loss, N, T)
                if table and rs is not None:  # repair_down on the litho parts clock (china.reach_repair, D-RS-FADE-07d item 4)
                    svc[which] = svc[which] * reach_repair(rs, repair_clock)
            if split_on and pol["far"] and realloc_coverage_lost(cfg) and not brick_group:
                # china._groups (D-RS-COV239-01b (1)-(2)): each service lever's term at its cut share, on the AI side's own clock;
                # fade_form discrete (batch only, -01b (4)): the AI loop's discrete term on the same share
                re_on = name in cfg["china"].get("takeover", {}).get("re_groups", ())
                loss_u = 0.0
                for c, lever in comps:
                    # china._groups (D-RS-COV239-01c): the lever's moved-tool share on the comps' fleet weights
                    cs, cm = _nt(cut(lever, f"tool:{name}", "service"), N, T), _nt(cut(lever, f"tool:{name}", "moved"), N, T)
                    with np.errstate(divide="ignore", invalid="ignore"):
                        c = np.where(cs > 0, c * (cm / np.where(cs > 0, cs, 1.0)), cm)
                    c = _nt(c, N, T)
                    if table:
                        if not np.any(c):
                            continue
                        pos = c > 0
                        has = pos.any(axis=1)
                        b = np.argmax(pos, axis=1)
                        if e2_discrete:
                            loss_u = loss_u + c * _discrete_gone(p, cfg, table, has, b, tk, re_on, N, T, grid.dt_q)
                            continue
                        kb = _memo(
                            memo,
                            ("kept", name, table, pol["name"] if pol else None, "ai", b.tobytes())
                            + ((tk_tag,) if tk_tag is not None else ())
                            + rtag
                            + (("lever", clock_terms(cfg)) if lever_clock else ()),
                            lambda kept=kept, b=b: kept("ai", b),
                        )
                        gone = np.where(has[:, None], 1 - kb, 0.0)
                        if cfg["model"].get("fade_floor", "none") == "row":
                            gone = (1 - fade_floor(p, cfg, table)) * gone
                        loss_u = loss_u + c * gone
                        continue
                    if e2_discrete:
                        pos = c > 0
                        loss_u = loss_u + c * _discrete_gone(p, cfg, None, pos.any(axis=1), np.argmax(pos, axis=1), tk, re_on, N, T, grid.dt_q)
                        continue
                    since = np.maximum(0.0, np.cumsum(c > 0, axis=1) - 1) * grid.dt_q
                    left = 1.0
                    if cfg["model"].get("service_shape", "plateau") == "recover":
                        left = 1 - get("service_recover") * (1 - np.exp(-since / get("service_learn_q")))
                    loss_u = loss_u + c * (1 - np.exp(-since / get("service_tau_q"))) * left * get("service_loss")
                svc_un = _nt(np.clip(np.ones((N, T)) - loss_u, 0.0, 1.0), N, T)  # china._groups (D-RS-COV239-01d)
                if table and rs is not None:
                    svc_un = svc_un * reach_repair(rs, repair_clock)
            fade = svc["ai"] * brick
        out[name] = dict(
            chain=gc["chain"],
            n0=n0,
            n0_D=n0_D,
            covered=svc_cover["fleet"],
            rest=rest,
            new=new_g,
            tau={"W": tau_w, "D": tau_w * get("tau_D_rel")},
            fade=_nt(fade, N, T),
            gain=gain,
            split=sp,
            svc=svc,
            svc_un=svc_un,
            brick=_nt(brick, N, T),
            # model.hbm_beta none (china.hbm_beta_read): an HBM group's kappa does not read the logic shortfall
            teardown=teardown,
            kappa0=get("kappa0"),
            beta=get("beta") if hbm_beta_read(cfg["model"], gc) else 0.0,
            A0=a0,
            A=_nt(deliveries, N, T),
            M=_nt(_pipeline(m0 - lost, fill, qual, q_share, N, T), N, T),
            A_qualified=_lagged(deliveries, _isteps(grid, get("qual_lag_q")), N, T),
            tool_ages=st["tool_ages"],
            tool_weights=st["tool_weights"],
        )
        if e2_tk and name == cfg["china"]["litho_group"]:
            out[name]["takeover"] = tk
    return out


# --- parts ------------------------------------------------------------------------------------------------------------------------


def _part_static(p, cfg, grid, groups, spec, N, wkeys):
    """The parts of china._parts that do not depend on the scenario (shared by the baseline and its scenarios on one P)."""
    mc = cfg["model"]
    pc, name, lever, share, present, exact = spec
    pre, gs = pc["params"], groups[pc["group"]]
    g = lambda key: _get(p, pre, key, "part")
    slots0 = g("n") * share * (gs["n0"] if pc["vintage"] == "W" else gs.get("n0_D", 0.0))  # dom_n0 (D339): the D stock
    flow_d = g("mean_yr") < mc["consumable_threshold_yr"]
    if _arr(flow_d):
        if not (np.all(flow_d) or not np.any(flow_d)):
            raise ValueError(f"bchina: part {name} is a consumable in some draws and an age cohort in others; run china.simulate")
        flow = bool(flow_d.ravel()[0])
    else:
        flow = bool(flow_d)
    s = dict(
        name=name,
        group=pc["group"],
        vintage=pc["vintage"],
        slot=pc["slot"],
        lever=lever,
        share=share,
        present=present,
        exact=exact,
        n=g("n"),
        pi=g("pi"),
        r=g("r"),
        omega=_max(_isteps(grid, g("omega_q")), 1 if flow else 0),
        flow=flow,
        rate=grid.dt_yr / g("mean_yr"),
        dom_share=(
            dom_pace_share(grid.year, g("dom_start_yr"), g("dom_share0"), g("dom_share_end"), g("dom_pace"))
            if dom_pace_on(p, mc, pre)
            # rf_ramp (flag, block RFP; china.dom_pace_on): pace, the slope drawn
            else _ramp(grid.year, g("dom_start_yr"), g("dom_end_yr"), g("dom_share0"), g("dom_share_end"))
        ),
    )
    per_slot_yr = 1.0 / g("mean_yr")
    s["pool_per_slot"] = cover_months(p, cfg, pre, g("cover_scale")) / 12.0 * per_slot_yr  # model.consumable_cover (D226)
    s["S"] = s["pool_per_slot"] * slots0
    s["ded_per_slot"] = p["stock.dedicated_months"] / 12.0 * (1 - s["pi"]) * per_slot_yr
    s["D"] = s["ded_per_slot"] * slots0
    if flow:
        s["S"] = s["S"] + s["D"]
        s["D"] = 0.0
        s["tools"] = share * (gs["n0"] if pc["vintage"] == "W" else gs.get("n0_D", 0.0))
    else:
        if pc["group"] not in wkeys:
            wkeys[pc["group"]] = _key(tuple(gs["tool_ages"]), *gs["tool_weights"])
        nb, q, prof = _bins(g("k"), g("mean_yr"), grid.dt_yr, mc["max_age_bins"], gs["tool_ages"], gs["tool_weights"], N, wkeys[pc["group"]])
        s["nbins"], s["q_flat"], s["prof_flat"], s["slots0"] = nb, q, prof, _n1(slots0, N)
    return s


def _parts(p, cfg, grid, groups, X, base, N, memo=None):
    """china._parts per draw, over the union of the draws' part lists."""
    mc = cfg["model"]
    T = grid.n
    cut, first = X.cut, X.first
    out = []
    wkeys = {}
    for spec in _memo(memo, "part_specs", lambda: _part_specs(p, cfg)):
        pc, name, lever = spec[:3]
        gs = groups[pc["group"]]
        g = lambda key, pre=pc["params"]: _get(p, pre, key, "part")
        s = dict(_memo(memo, ("part", name), lambda spec=spec: _part_static(p, cfg, grid, groups, spec, N, wkeys)))
        lost_repair = cut(lever, f"part:{name}", "service") * (1 - g("r_keep")) if mc.get("repair_mode") == "cut_dependent" else 0.0
        lost_repair = lost_repair * repair_rest(gs, lever)  # china._parts (F3, D-RS-BF-01): on svc_cover["fleet"]
        if mc.get("service_scope", "fleet") != "fleet":
            lost_repair = lost_repair * gs["covered"]
        s["r_path"] = _nt(s["r"] * (1 - lost_repair) * np.ones(T), N, T)
        if base is not None:
            m0 = base["exog"]["m0"][name] if name in base["exog"]["m0"] else np.zeros((N, T))
            shortfall = m0 * cut(lever, f"part:{name}") * gs.get("new", X.new)(gs["chain"], lever, "part")
            tk = groups[cfg["china"]["litho_group"]].get("takeover") if mc.get("fleet_takeover") else None
            re_alpha = None
            if tk is not None:  # model.fleet_takeover (D-RS-E2-2): reverse-engineered spares, then stage and optics parts
                tkc = cfg["china"].get("takeover", {})
                kind = "spares" if pc["name"] in tkc.get("spares", ()) else "optics" if pc["name"] in tkc.get("optics", ()) else None
                if kind == "spares" and tk.get("legs") == "no_unlock":
                    re_alpha = tk["re_spares"]  # D-RS-INT-TAKEOVER-ALPHA: max(re-engineered share, alpha) below, not their product
                elif kind is not None:
                    shortfall = shortfall * (1.0 - tk[f"re_{kind}"])
            if mc.get("resist_reach", "fleet") == "facility" and pc.get("reach") == "covered":  # china._parts (resist_reach)
                shortfall = shortfall * covered_share(p, cfg, pc["group"])
            s["m_path"] = _nt(m0 - shortfall, N, T)
            a_part, d_part = g("alpha"), g("delta_q")
            if gs.get("teardown"):
                bricked, tm, tl = gs["teardown"]
                a_part, d_part = _where(bricked, _min(1.0, a_part * tm), a_part), _where(bricked, _max(0.0, d_part - tl), d_part)
            if re_alpha is not None:  # D-RS-INT-TAKEOVER-ALPHA: one share of Chinese-made spares, the larger of the two (re_alpha is 0
                a_part = np.maximum(re_alpha, _nt(_n1(a_part, N)[:, None], N, T))  # outside takeover draws and before its lag: alpha)
            s["a_path"] = _nt(base["exog"]["a"][name] if name in base["exog"]["a"] else 0.0, N, T) + a_part * _lagged(shortfall, _isteps(grid, d_part), N, T)
            s["a_path"] = _nt(s["a_path"], N, T)
            if mc.get("surge"):
                sf = _nt(shortfall, N, T)
                anypos = np.any(sf > 0, axis=1, keepdims=True)
                fi, window = _surge_at(sf, first, p, cfg, grid, N)
                rows = np.arange(N)
                mod = s["m_path"].copy()
                mod[rows, np.maximum(fi - 1, 0)] += (
                    _n1((_surge_multiple(p, cfg, "part") - 1.0) * window * _surge_share(sf, m0, cfg, N), N) * m0[rows, fi] / grid.dt_q
                )
                s["m_path"] = np.where(anypos, mod, s["m_path"])
        out.append(s)
    return out


# --- the run ----------------------------------------------------------------------------------------------------------------------


def _wear_util(util, bu, raw_rest, base_rest, s_, moved, chain_g):
    """model.fleet_wear by_group (D-RS-B4W-01): the utilisation a tool group's part pool wears at, (G, N), at one step of a scenario.

    The AI side (its share s of the fleet, plus the tools the top-ups take out of the rest's running output, moved x (1 - s)) wears
    at the AI chain's util; the rest at its own utilisation: the baseline's util at the step (bu) times the rest's own bottleneck, the
    minimum over its chain's groups of raw_rest / the baseline's raw_rest over the group's own such ratio (out["rest"]'s rule), at
    most 1. bchina_jit._wear_util_block is the same, operation for operation."""
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.where(base_rest > EPS, raw_rest / np.maximum(base_rest, EPS), 1.0)
        rc = r.copy()
        for c in np.unique(chain_g):
            ix = np.flatnonzero(chain_g == c)
            lo = r[ix[0]]
            for j in ix[1:]:
                lo = np.minimum(lo, r[j])
            rc[ix] = lo
        ratio = np.where(r > EPS, rc / r, 1.0)
    u_rest = np.minimum(1.0, bu * ratio)
    a = np.minimum(1.0, np.maximum(0.0, s_ + moved * (1.0 - s_)))
    return a * util + (1.0 - a) * u_rest


def _wear_anchored(util, bu, raw_rest, base_rest, s_, moved, chain_g):
    """model.fleet_wear anchored (D-RS-B4A-01): the utilisation a tool group's part pool wears at, (G, N), at one step of a scenario.

    The AI side (s + moved x (1 - s)) at the AI chain's util, as by_group; the rest anchored on its own baseline balance: each group's
    capacity in units of the rest's baseline output is r / bu (r = raw_rest / the baseline's raw_rest, bu the baseline's util at the
    step), the rest's output against its baseline F = min over the chain of r / bu over min over the chain of 1 / bu, and each group
    runs at F x bu / r, at most 1 (bu where r <= EPS). bchina_jit._wear_anch_block and china.simulate's wear step are the same,
    operation for operation."""
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.where(base_rest > EPS, raw_rest / np.maximum(base_rest, EPS), 1.0)
        bf = np.maximum(bu, EPS)
        q, q0 = r / bf, 1.0 / bf
        F = np.empty_like(r)
        for c in np.unique(chain_g):
            ix = np.flatnonzero(chain_g == c)
            lo, lo0 = q[ix[0]], q0[ix[0]]
            for j in ix[1:]:
                lo, lo0 = np.minimum(lo, q[j]), np.minimum(lo0, q0[j])
            F[ix] = lo / lo0
        u_rest = np.minimum(1.0, np.where(r > EPS, F * bu / r, bu))
    a = np.minimum(1.0, np.maximum(0.0, s_ + moved * (1.0 - s_)))
    return u_rest + a * (util - u_rest)  # this order: exactly u_rest where util equals it (D-RS-B4A-02)


def _bu_k(u, chain_g, ustar):
    """model.bu_calib reported (D-RS-BU-01): each group's factor k, the shape of u ((G, N) or (T, G, N), groups on axis -2), that puts
    its chain's most-utilised group at u* = 1 / (1 + h): k = u* / the max of u over the chain's groups (1 where that max is <= 1e-9).
    china._bu_k and bchina_jit._bu_cal_block are the same, operation for operation."""
    k = np.empty_like(u)
    for c in np.unique(chain_g):
        ix = np.flatnonzero(chain_g == c)
        mx = u[..., ix[0], :]
        for j in ix[1:]:
            mx = np.maximum(mx, u[..., j, :])
        with np.errstate(divide="ignore", invalid="ignore"):
            kc = np.where(mx > 1e-9, ustar / mx, 1.0)
        for j in ix:
            k[..., j, :] = kc
    return k


def _wear_consistent(util, bu, raw_rest, base_rest, s_, moved, chain_g, room, cap):
    """model.fleet_wear consistent (D-RS-B4A-04): the utilisation a tool group's part pool wears at, (G, N), at one step of a scenario.

    One rest output per run with the uniform slack h (room = 1 + h; cap: model.rest_headroom on): per chain c, x_c = min over c's
    groups of r (r = raw_rest / the baseline's raw_rest, 1 where that is <= EPS) and R_c = min(1, room x x_c) (x_c without the cap);
    R_logic is out["rest"]. Each rest group runs at R_c x bu / r, at most 1 (bu where r <= EPS); the AI side as anchored.
    bchina_jit._wear_cons_block and china.simulate's _wear_consistent are the same, operation for operation."""
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.where(base_rest > EPS, raw_rest / np.maximum(base_rest, EPS), 1.0)
        Rc = np.empty_like(r)
        for c in np.unique(chain_g):
            ix = np.flatnonzero(chain_g == c)
            lo = r[ix[0]]
            for j in ix[1:]:
                lo = np.minimum(lo, r[j])
            Rc[ix] = np.minimum(1.0, room * lo) if cap else lo
        u_rest = np.minimum(1.0, np.where(r > EPS, Rc * bu / r, bu))
    a = np.minimum(1.0, np.maximum(0.0, s_ + moved * (1.0 - s_)))
    return u_rest + a * (util - u_rest)


def _wear_balanced(util, bu, raw_rest, base_rest, s_, moved, chain_g):
    """model.fleet_wear balanced (D-RS-B4A-03a, a measurement variant; numpy path only): the rest's output per chain from the
    baseline balance, R_c = min(1, min over the chain of r / bu), and each rest group at R_c x bu / r, at most 1 (bu where r <= EPS);
    the AI side as anchored. out["rest"] under this variant is min(R_logic, R_hbm) (_rest_balanced)."""
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.where(base_rest > EPS, raw_rest / np.maximum(base_rest, EPS), 1.0)
        q = r / np.maximum(bu, EPS)
        Rc = np.empty_like(r)
        for c in np.unique(chain_g):
            ix = np.flatnonzero(chain_g == c)
            Rc[ix] = np.minimum(1.0, q[ix].min(axis=0))
        u_rest = np.minimum(1.0, np.where(r > EPS, Rc * bu / r, bu))
    a = np.minimum(1.0, np.maximum(0.0, s_ + moved * (1.0 - s_)))
    return u_rest + a * (util - u_rest)


def _rest_balanced(raw, base_raw, bu, chain_g):
    """out["rest"] under model.fleet_wear balanced (D-RS-B4A-03a): (N, T), min over the logic and HBM chains of R_c = min(1, min over
    the chain of r / bu). raw, base_raw: {group: (N, T)} in GN order; bu: (T, G, N), the baseline's util by step."""
    with np.errstate(divide="ignore", invalid="ignore"):
        Rc = {}
        for gi, (g, x) in enumerate(raw.items()):
            b = base_raw[g]
            r = np.where(b > EPS, x / np.maximum(b, EPS), 1.0)
            q = r / np.maximum(bu[:, gi, :].T, EPS)
            c = chain_g[gi]
            Rc[c] = q if c not in Rc else np.minimum(Rc[c], q)
    Rc = {c: np.minimum(1.0, v) for c, v in Rc.items()}
    return np.minimum(Rc[0], Rc[1]) if 1 in Rc else Rc[0], Rc


def simulate(P, cfg, grid, c_A=None, base=None, full=False):
    """china.simulate on every draw of the batch parameter set P. `base` is the batch baseline (this function's output without c_A).
    full=True keeps every output key of the per-draw code (U, N, util, chips, limit and the parts' series: for the tests)."""
    if not supports(cfg, c_A):
        raise ValueError("bchina: configuration not supported (supports() is False); run china.simulate")
    c_A = dict(with_measures(c_A or {}, cfg))  # model.measures (D261; china.with_measures)
    covered_rows_guard(cfg, c_A)  # china.simulate's guard (D-RS-FIX237-04)
    memo = _pmemo(P, cfg)
    p, N = _columns(P)
    p = _derived(p, cfg)
    if c_A.get("hbm_kr_sg") and not kr_sg(cfg):
        c_A = {k: v for k, v in c_A.items() if k.rsplit(":", 1)[-1] not in KR_SG}
    elif c_A.get("hbm_kr_sg") and cfg["model"].get("kr_sg_scenarios", "mirror") == "mirror":
        if c_A["hbm_kr_sg"] == "extend":
            c_A = {k: v for k, v in c_A.items() if k.rsplit(":", 1)[-1] not in KR_SG and k != "hbm_kr_sg"}
        else:
            c_A = {k: v for k, v in c_A.items() if not (k.startswith("cert_extra:") and k.split(":", 1)[1] in KR_SG)}
        if "relief_levers" in c_A:
            c_A["relief_levers"] = ",".join(x for x in c_A["relief_levers"].split(",") if x not in KR_SG)
    c_A = cert.apply(c_A, cfg)
    cfg = active(cfg)
    policy = base is None
    T, dt = grid.n, grid.dt_q
    X = _Cuts(p, cfg, grid, c_A, N)
    _tick("pre")
    groups = _groups(p, cfg, grid, X, c_A, N, memo)
    _tick("groups")
    parts = _parts(p, cfg, grid, groups, X, base, N, memo)
    _tick("parts")
    return _run(p, cfg, grid, c_A, base, X, groups, parts, N, T, dt, policy, full, memo)


_REALLOC = (
    "spS",
    "lagq",
    "rampq",
    "idle_on",
    "idle",
    "mix_yield",
    "reach",
    "ceil_mix",
    "ceil_pc",
    "derate",
    "ceil_tools",
    "pyield",
    "ppy",
    "wsl",
    "wsl_g",
    "has_up",
    "gw",
    "seg_w",
    "reach_w",
    "lag_w",
    "ramp_w",
    "factor_w",
    "derate_row",
)
_STATIC = (
    "lg",
    "GN",
    "G",
    "gi",
    "lgi",
    "chain_of",
    "hbm_i",
    "logic_i",
    "nonhbm_i",
    "tauW",
    "tauD",
    "kappa0",
    "beta",
    "gainT",
    "per_chip",
    "Pn",
    "coh",
    "flo",
    "pgv",
    "pg",
    "n_p",
    "share_p",
    "nshare_p",
    "domPc",
    "domPf",
    "omega",
    "pi_p",
    "pps_p",
    "dps_p",
    "rate_p",
    "S_p",
    "D_p",
    "tools_p",
    "whole_p",
    "C_",
    "F_",
    "Pc",
    "SL",
    "sli",
    "p_sl",
    "sl_gv",
    "coef",
    "lay_c",
    "lay_f",
    "gv_all",
    "seg_all",
    "gv_slots",
    "coh_sl_by",
    "gv_coh",
    "seg_coh",
    "flat",
)


def _run_static(p, cfg, grid, groups, PU, N, T, by_draw=False):
    """The run's structure and the stacked arrays that do not depend on the scenario (shared by the calls on one P); by_draw: the
    series stacked in the kernel's layout (K, N, T), else the numpy path's (T, K, N)."""
    m = cfg["model"]
    integer = m["integer_tools"]
    whole_tools = {g: integer and (gc["chain"] != "hbm" or m.get("hbm_whole_tools", True)) for g, gc in cfg["china"]["groups"].items()}
    n1 = lambda x: _n1(x, N)
    stackT = (lambda xs: _stackK(xs, N, T)) if by_draw else (lambda xs: _stackT(xs, N, T))
    lg = cfg["china"]["litho_group"]
    GN = list(groups)
    G = len(GN)
    gi = {g: i for i, g in enumerate(GN)}
    lgi = gi[lg]
    chain_of = [groups[g]["chain"] for g in GN]
    hbm_i = [i for i, c in enumerate(chain_of) if c == "hbm"]
    logic_i = [i for i, c in enumerate(chain_of) if c == "logic"]
    nonhbm_i = [i for i, c in enumerate(chain_of) if c != "hbm"]
    tauW = np.stack([n1(groups[g]["tau"]["W"]) for g in GN])
    tauD = np.stack([n1(groups[g]["tau"]["D"]) for g in GN])
    kappa0 = np.stack([n1(groups[g]["kappa0"]) for g in GN])
    beta = np.stack([n1(groups[g]["beta"]) for g in GN])
    gainT = stackT([groups[g]["gain"] for g in GN])
    per_chip = np.stack([n1(p["conv.h"] / p["conv.y_H"] if c == "hbm" else 1.0 / (p["conv.d"] * p["conv.y_L"])) for c in chain_of])
    Pn = len(PU)
    coh = [j for j, s in enumerate(PU) if not s["flow"]]
    flo = [j for j, s in enumerate(PU) if s["flow"]]
    gv_of = lambda s: 2 * gi[s["group"]] + (0 if s["vintage"] == "W" else 1)
    pgv = np.array([gv_of(s) for s in PU], dtype=int)
    pg = np.array([gi[s["group"]] for s in PU], dtype=int)
    st = lambda key, js: np.stack([n1(PU[j][key]) for j in js]) if js else np.zeros((0, N))
    n_p, share_p = st("n", range(Pn)), st("share", range(Pn))
    nshare_p = n_p * share_p
    domPc, domPf = stackT([PU[j]["dom_share"] for j in coh]), stackT([PU[j]["dom_share"] for j in flo])
    omega = np.stack([np.broadcast_to(np.asarray(s["omega"], dtype=int), (N, 1))[:, 0] for s in PU]) if Pn else np.zeros((0, N), int)
    pi_p, pps_p, dps_p, rate_p = st("pi", range(Pn)), st("pool_per_slot", range(Pn)), st("ded_per_slot", range(Pn)), st("rate", range(Pn))
    S_p, D_p = st("S", range(Pn)), st("D", range(Pn))
    tools_p = np.stack([n1(PU[j]["tools"]) if PU[j]["flow"] else np.zeros(N) for j in range(Pn)]) if Pn else np.zeros((0, N))
    whole_p = np.array([whole_tools[s["group"]] for s in PU], dtype=bool)
    C_ = np.array(coh, dtype=int)
    F_ = np.array(flo, dtype=int)
    Pc = len(coh)
    flat = None
    if Pc:  # the cohort parts' bins in one flat array, each draw's bins after a zero cell
        nb = np.stack([PU[j]["nbins"] for j in coh])  # (Pc, N)
        seg = (nb + 1).ravel()
        starts = np.concatenate(([0], np.cumsum(seg)[:-1]))
        L = int(seg.sum())
        segid = np.repeat(np.arange(Pc * N), seg)  # the (part, draw) of each cell
        chunks, s0, S = [], 0, Pc * N
        while s0 < S:
            s1 = min(S, max(s0 + 1, int(np.searchsorted(starts, starts[s0] + _CHUNK, side="left"))))
            c0, c1 = int(starts[s0]), int(starts[s1]) if s1 < S else L
            chunks.append((c0, c1, s0, s1, starts[s0:s1] - c0, seg[s0:s1]))
            s0 = s1
        inst0 = np.concatenate([PU[j]["prof_flat"] for j in coh]) * np.stack([PU[j]["slots0"] for j in coh]).ravel()[segid]  # initial_ages(...) * slots0
        # the failure rates once per distinct set (parts on the same parameters, e.g. a part's vendor splits, share theirs: _bins
        # caches them), for the kernel: each segment's q at qstart (the numpy path builds qflat, every part's own copy, when it runs)
        qoff, qparts, at = {}, [], 0
        for j in coh:
            if id(PU[j]["q_flat"]) not in qoff:
                qoff[id(PU[j]["q_flat"])] = at
                qparts.append(PU[j]["q_flat"])
                at += len(PU[j]["q_flat"])
        qstart = (np.repeat([qoff[id(PU[j]["q_flat"])] for j in coh], N) + starts - np.repeat(starts[::N], N)).astype(np.int64)
        flat = dict(
            seg=seg, starts=starts, L=L, firstbin=starts + 1, lastbin=starts + seg - 1, chunks=chunks, inst0=inst0, qu=np.concatenate(qparts), qstart=qstart
        )
    # slots: per group and vintage, in the order the per-draw dict holds them (the set's iteration order)
    gv_slots = {}
    for gv in range(2 * G):
        mine = [s for s in PU if gv_of(s) == gv]
        if mine:
            gv_slots[gv] = list({s["slot"] for s in mine})
    SL = [(gv, sl) for gv in sorted(gv_slots) for sl in gv_slots[gv]]
    sli = {x: i for i, x in enumerate(SL)}
    p_sl = np.array([sli[gv_of(s), s["slot"]] for s in PU], dtype=int)
    sl_gv = np.array([gv for gv, _ in SL], dtype=int)
    coef = []
    for gv, sl in SL:  # max(0, 1 - sum of the slot's shares): Python's sum, so the shares' per-draw types matter (_pysum)
        tot, _ = _pysum(
            [(n1(s["share"]), s["exact"], np.broadcast_to(np.asarray(s["present"]), (N, 1))[:, 0]) for s in PU if gv_of(s) == gv and s["slot"] == sl]
        )
        coef.append(np.maximum(0.0, 1.0 - tot))
    coef = np.stack(coef) if SL else np.zeros((0, N))

    def layers(js):
        out, seen = [], {}
        for j in js:
            k = seen.get(p_sl[j], 0)
            seen[p_sl[j]] = k + 1
            while len(out) <= k:
                out.append(([], []))
            out[k][0].append(p_sl[j])
            out[k][1].append(j)
        return [(np.array(a), np.array(b)) for a, b in out]

    pos_c = {j: c for c, j in enumerate(coh)}
    pos_f = {j: c for c, j in enumerate(flo)}
    lay_c = [(a, np.array([pos_c[j] for j in b])) for a, b in layers(coh)]
    lay_f = [(a, np.array([pos_f[j] for j in b])) for a, b in layers(flo)]
    # per group and vintage: the slots (all, and those of cohort parts) as contiguous runs of SL
    gv_all = sorted(gv_slots)
    seg_all = np.array([sli[gv, gv_slots[gv][0]] for gv in gv_all], dtype=int)
    coh_sl = sorted({int(p_sl[j]) for j in coh})
    gv_coh = sorted({int(sl_gv[x]) for x in coh_sl})
    coh_sl_by = [x for gv in gv_coh for x in coh_sl if sl_gv[x] == gv]
    seg_coh = np.array([coh_sl_by.index(next(x for x in coh_sl_by if sl_gv[x] == gv)) for gv in gv_coh], dtype=int)
    loc = locals()
    return {k: loc[k] for k in _STATIC}


def _run(p, cfg, grid, c_A, base, X, groups, parts, N, T, dt, policy, full, memo=None):  # noqa: C901
    m = cfg["model"]
    first, steps_ = X.first, X.steps_
    fi = np.broadcast_to(np.asarray(first), (N, 1))[:, 0]
    started = np.broadcast_to(X.started, (N, T))
    win, frac, cut, new = X.win, X.frac, X.cut, X.new
    n1 = lambda x: _n1(x, N)
    TN = lambda x: np.ascontiguousarray(_nt(x, N, T).T)  # a series by step as (T, N)
    use_jit = jit.ON and m.get("fleet_wear") != "balanced"  # balanced (D-RS-B4A-03a): a measurement, numpy path only
    # stacked series: (T, K, N) for the numpy step loop, (K, N, T) for the kernel; `at` is step t of a stack, `byNT` a loop
    # output (T, N) or (N, T) as (N, T)
    stackT = (lambda xs: _stackK(xs, N, T)) if use_jit else (lambda xs: _stackT(xs, N, T))
    at = (lambda x, t: x[..., t]) if use_jit else (lambda x, t: x[t])
    byNT = (lambda x: x) if use_jit else (lambda x: np.ascontiguousarray(x.T))
    PU = parts
    (
        lg,
        GN,
        G,
        gi,
        lgi,
        chain_of,
        hbm_i,
        logic_i,
        nonhbm_i,
        tauW,
        tauD,
        kappa0,
        beta,
        gainT,
        per_chip,
        Pn,
        coh,
        flo,
        pgv,
        pg,
        n_p,
        share_p,
        nshare_p,
        domPc,
        domPf,
        omega,
        pi_p,
        pps_p,
        dps_p,
        rate_p,
        S_p,
        D_p,
        tools_p,
        whole_p,
        C_,
        F_,
        Pc,
        SL,
        sli,
        p_sl,
        sl_gv,
        coef,
        lay_c,
        lay_f,
        gv_all,
        seg_all,
        gv_slots,
        coh_sl_by,
        gv_coh,
        seg_coh,
        flat,
    ) = (lambda d: tuple(d[k] for k in _STATIC))(_memo(memo, ("run", use_jit), lambda: _run_static(p, cfg, grid, groups, parts, N, T, use_jit)))
    fadeT = stackT([groups[g]["fade"] for g in GN])
    MT, AqT = stackT([groups[g]["M"] for g in GN]), stackT([groups[g]["A_qualified"] for g in GN])
    # by kind of part (cohort, flow), contiguous: (T, P, N) series or, for the kernel, (P, N, T)
    paths = {k: [s.pop(k) for s in PU] for k in (("r_path",) if policy else ("r_path", "a_path", "m_path"))}
    rPc, rPf = stackT([paths["r_path"][j] for j in coh]), stackT([paths["r_path"][j] for j in flo])
    if not policy:
        aPc, mPc = stackT([paths["a_path"][j] for j in coh]), stackT([paths["m_path"][j] for j in coh])
        aPf, mPf = stackT([paths["a_path"][j] for j in flo]), stackT([paths["m_path"][j] for j in flo])
    paths = None
    X._memo.clear()  # the cuts are in the series above now
    floor_ = lambda x, js: np.where(whole_p[js][:, None], np.floor(x + EPS), x) if np.any(whole_p[js]) else x
    if Pc:
        seg, starts, L, firstbin, lastbin, chunks = (flat[k] for k in ("seg", "starts", "L", "firstbin", "lastbin", "chunks"))
        if not use_jit:
            if "qflat" not in flat:
                flat["qflat"] = np.concatenate([PU[j]["q_flat"] for j in coh])
            qflat = flat["qflat"]
        if use_jit:  # the kernel ages the bins in place
            inst = flat["inst0"].copy()
            bufs = None
            tmp, kept_b = np.empty(int(seg.max())), np.empty(int(seg.max()))
        else:
            bufs = [np.empty(L), None, np.empty(L), np.empty(L)]  # fails, and the bins (two, alternating)
            fsum = np.empty(Pc * N)
            inst = bufs[2]
            inst[:] = flat["inst0"]
    b_np = np.zeros((Pc, N))
    b_p = np.zeros((Pc, N))

    def minreduce(vals, segs):
        return np.minimum.reduceat(vals, segs, axis=0)

    # fleet_split: the reallocation
    split_on = bool(m.get("fleet_split"))
    pol = realloc_policy(p, c_A) if split_on else None
    # model.fleet_wear (D-RS-B4W-01): shared (the rule before D-RS-B4A-02) wears every group's whole part pool at the AI chain's utilisation util[g];
    # by_group wears the AI side (s + moved x (1 - s)) at util[g] and the rest at its own utilisation (_wear_util). The baseline is
    # unchanged (its rest runs at its own utilisation, the AI chain's), so the baseline keeps its utilisation by step for its scenarios.
    # anchored (D-RS-B4A-01) splits the tools as by_group and wears the rest at its own rebalanced utilisation (_wear_anchored).
    fw = m.get("fleet_wear", "shared")
    if fw not in ("shared", "by_group", "anchored", "balanced", "consistent"):
        raise ValueError(f"bchina: model.fleet_wear {fw!r} (shared | by_group | anchored | balanced | consistent)")
    wear_bg = fw in ("by_group", "anchored", "balanced", "consistent") and split_on
    wear_bal = fw == "balanced"
    wear_cons = fw == "consistent"  # D-RS-B4A-04: the rest's output per chain at the uniform slack h (R_logic = out["rest"])
    wear_cap = bool(m.get("rest_headroom"))
    wear_room = np.ascontiguousarray(1 + n1(p["fleet.rest.headroom"]) if wear_cap else np.ones(N), dtype=float)
    wear_anch = fw in ("anchored", "balanced", "consistent")  # balanced / consistent keep anchored's draw-first util_steps
    # model.bu_calib (D-RS-BU-01; off by default): reported puts each chain's most-utilised group's WEAR utilisation at the reported
    # fab utilisation u* = 1 / (1 + h) (fleet.rest.headroom's draw), k = u* / the chain's max util (_bu_k): the baseline's at t in a
    # scenario (kG; the wear rules read bu' = kG x bu), its own in the baseline, the set-up's at t=0. Only the wear reads it.
    bu_cal = _bu_calib(cfg)
    keep_ut = (wear_bg or bu_cal) and policy
    if (wear_bg or bu_cal) and not policy:
        # (T, G, N): the baseline's util[g] by step (anchored keeps it draw-first as util_steps, (N, T, G), like every other output)
        # (bu_calib under shared: draw-first too, so a draw's output is its own slice)
        bU = np.ascontiguousarray(base["util_steps"].transpose(1, 2, 0)) if wear_anch or (bu_cal and not wear_bg) else base["util_T"]
        chain_g = np.array([{"logic": 0, "hbm": 1}.get(c, 2) for c in chain_of], dtype=np.int64)
    if bu_cal:
        chain_g = np.array([{"logic": 0, "hbm": 1}.get(c, 2) for c in chain_of], dtype=np.int64)
        cal_g = chain_g if bu_cal == "chain" else np.arange(G, dtype=np.int64)  # reported_group (D-RS-BU-01a): each group its own max
        ustar = np.ascontiguousarray(1.0 / (1.0 + n1(p["fleet.rest.headroom"])), dtype=float)
        if not policy:
            kG = np.ascontiguousarray(_bu_k(bU, cal_g, ustar))
            bU = np.ascontiguousarray(kG * bU)
    tk = groups[lg].get("takeover") if m.get("fleet_takeover") else None  # model.fleet_takeover (D-RS-E2-2)
    if tk is not None:
        pol = _takeover_policy(p, cfg, pol, tk)
    Rk = np.zeros((len(jit.R_KEYS), G, N, T) if use_jit else (len(jit.R_KEYS), T, G, N))
    R = {k: Rk[j] for j, k in enumerate(jit.R_KEYS)}
    b21 = m.get("hbm_vendors", "lever") == "b21"

    def get_r(channel, key, g):
        for name in ([f"realloc.{channel}.{key}.b21.{g}"] if b21 else []) + [
            f"realloc.{channel}.{key}.{g}",
            f"realloc.{channel}.{key}.{groups[g]['chain']}",
            f"realloc.{channel}.{key}",
        ]:
            if name in p:
                return p[name]

    un_on, unR = False, np.zeros((1, 1, 1))
    if split_on:
        svcA, svcR, brickT = (
            stackT([groups[g]["svc"]["ai"] for g in GN]),
            stackT([groups[g]["svc"]["rest"] for g in GN]),
            stackT([groups[g]["brick"] for g in GN]),
        )
        # china.simulate's allocate (D-RS-COV239-01 (2b)): min(1, u / s_ai) for the tools channel; 1 for a group without svc_un
        # D-RS-COV239-01b (3): on whenever the coverage rule is (the Western share of the pool alone takes it)
        un_on = realloc_coverage_lost(cfg)
        if un_on:
            unR = np.ascontiguousarray(
                unserviced_ratio(stackT([groups[g]["svc_un"] if groups[g].get("svc_un") is not None else groups[g]["svc"]["ai"] for g in GN]), svcA)
            )
        lam = pol["lam"]
        lam_v = n1(lam) if _arr(lam) else lam
        lam_on = (lam_v > 0) if _arr(lam_v) else lam_v > 0
        any_lam = np.any(lam_on)

        def realloc_static():
            """The reallocation's arrays that depend only on P and the config (shared by the calls on one P)."""
            spS = {k: stackT([groups[g]["split"][k] for g in GN]) for k in ("s", "near", "fab", "far")}
            spS["s_ai"] = stackT([groups[g]["split"].get("s_ai", groups[g]["split"]["s"]) for g in GN])  # near_need (FIX-086)
            GS = lambda f: np.stack([n1(f(g)) for g in GN])
            lags = (lambda channel, key, g: p[f"realloc.{channel}.{key}"]) if m.get("realloc_lags", "own") == "common" else get_r
            lagq = {ch_: GS(lambda g, ch_=ch_: lags(ch_, "lag_q", g)) for ch_ in ("mix", "parts", "consumables", "tools")}
            rampq = {ch_: GS(lambda g, ch_=ch_: lags(ch_, "ramp_q", g)) for ch_ in ("mix", "parts", "consumables", "tools")}
            idle_on = bool(m.get("idle_tools"))
            if idle_on:
                idle = GS(lambda g: p.get(f"idle.{g}.share", p[f"idle.{groups[g]['chain']}.share"]))
                if m.get("idle_kinds", False):
                    idle = idle + n1(p["idle.warehoused.share"])
            if any_lam:
                mix_yield = GS(lambda g: p["realloc.mix.yield.hbm"] if groups[g]["chain"] == "hbm" and m.get("realloc_hbm_yield", False) else 1.0)
                reach = {ch_: GS(lambda g, ch_=ch_: get_r(ch_, "reach", g)) for ch_ in ("mix", "parts", "consumables", "tools")}
                ceil_mix = GS(lambda g: get_r("mix", "ceiling", g))
                ceil_pc = GS(lambda g: _min(get_r("parts", "ceiling", g), get_r("consumables", "ceiling", g)))
                derate = GS(lambda g: realloc_derate(p, cfg, g, get_r("tools", "derate", g)))  # model.realloc_install (MT2)
                derate_row = GS(lambda g: get_r("tools", "derate", g))  # D-RS-COV239-01b (3): the Chinese-made share's
                ceil_tools = GS(lambda g: get_r("tools", "ceiling", g))
                pyield = n1(p["realloc.parts.yield"])
                ppy = 1.0 / pyield
                # the parts channel: each group's Western slots, and whether the per-draw dict calls the slot a consumable
                flowflag = {}
                for s in PU:
                    if s["vintage"] == "W":
                        flowflag[(gi[s["group"]], s["slot"])] = s["flow"]
                wsl = np.array([x for x in range(len(SL)) if SL[x][0] % 2 == 0], dtype=int)  # every group's Western slots, group by group
                wsl_g = sl_gv[wsl] // 2
                wsl_parts = np.array([not flowflag.get((int(g_), SL[x][1])) for x, g_ in zip(wsl, wsl_g)], dtype=bool)[:, None]
                has_up = np.zeros(G, bool)
                has_up[wsl_g] = True
                gw = np.flatnonzero(has_up)
                seg_w = np.array([int(np.flatnonzero(wsl_g == g_)[0]) for g_ in gw], dtype=int)
                reach_w = np.where(wsl_parts, reach["parts"][wsl_g], reach["consumables"][wsl_g])
                lag_w = np.where(wsl_parts, lagq["parts"][wsl_g], lagq["consumables"][wsl_g])
                ramp_w = np.where(wsl_parts, rampq["parts"][wsl_g], rampq["consumables"][wsl_g])
                factor_w = np.where(wsl_parts, pyield, 1.0)
            return {k: v for k, v in locals().items() if k in _REALLOC}

        rs = _memo(memo, ("realloc", bool(any_lam), use_jit), realloc_static)
        spS, lagq, rampq, idle_on = rs["spS"], rs["lagq"], rs["rampq"], rs["idle_on"]
        idle = rs.get("idle")
        # idle_pool (flag, FIX-060; china.simulate's allocate). idle_mode 0 gross, 1 net, 2 net_ai. idle_own: the idle share beyond the
        # running baseline's slack at t=0 (its utilisation with the memory tiers, base["util0"]), idle_far: beyond the rest's h / (1 + h)
        idle_mode = {"gross": 0, "net": 1, "net_ai": 2}[m.get("idle_pool", "gross")] if idle_on else 0
        idle_own = idle_far = idle
        if idle_mode and not policy:
            idle_own = np.maximum(0.0, idle - (1.0 - base["util0"].T))
            h_r = n1(p["fleet.rest.headroom"]) if m.get("rest_headroom") else 0.0
            idle_far = np.maximum(0.0, idle - h_r / (1.0 + h_r))
        if any_lam:
            (
                mix_yield,
                reach,
                ceil_mix,
                ceil_pc,
                derate,
                ceil_tools,
                pyield,
                ppy,
                wsl,
                wsl_g,
                has_up,
                gw,
                seg_w,
                reach_w,
                lag_w,
                ramp_w,
                factor_w,
                derate_row,
            ) = (rs[k] for k in _REALLOC[5:])
            if "off_q" in pol:  # model.fleet_takeover: the channels only the takeover opened run from it
                off = pol["off_q"][:, 0][None, :]
                lagq = {k: v + off for k, v in lagq.items()}
                lag_w = lag_w + off
        if not policy:
            baseR = {k: (np.stack if use_jit else stackT)([base["realloc"][k][g] for g in GN]) for k in ("raw_ai", "raw_rest")}
        room_on = m.get("parts_room", "none") == "donors"  # FIX-084 (china.simulate)
        floor_v = pol["floor"]
        floor_n = n1(floor_v) if _arr(floor_v) else floor_v
        floor_on = floor_n > 0
        if use_jit:  # allocate's arguments for the kernel (dummies where a channel is off)
            zGN, zN = np.zeros((G, N)), np.zeros(N)
            fN = lambda x: np.ascontiguousarray(np.broadcast_to(np.asarray(x, dtype=float), (N,)))
            ka = dict(
                fi=np.ascontiguousarray(np.broadcast_to(np.asarray(first), (N, 1))[:, 0], dtype=np.int64),
                idle_on=idle_on,
                idle=idle if idle_on else zGN,
                idle_mode=idle_mode,
                idle_own=idle_own if idle_mode else zGN,
                idle_far=idle_far if idle_mode else zGN,
                any_lam=bool(any_lam),
                lam_v=fN(lam_v),
                lam_on=np.ascontiguousarray(np.broadcast_to(lam_on, (N,))),
                lag_mix=lagq["mix"],
                ramp_mix=rampq["mix"],
                lag_tools=lagq["tools"],
                ramp_tools=rampq["tools"],
                far=bool(pol["far"]),
                floor_on=np.ascontiguousarray(np.broadcast_to(floor_on, (N,))),
                floor_n=fN(floor_n),
            )
            if any_lam:
                gw_of = np.full(G, -1, dtype=np.int64)
                gw_of[gw] = np.arange(len(gw))
                ka.update(
                    mix_yield=mix_yield,
                    reach_mix=reach["mix"],
                    reach_tools=reach["tools"],
                    ceil_mix=ceil_mix,
                    wsl=wsl.astype(np.int64),
                    wsl_g=wsl_g.astype(np.int64),
                    seg_w=seg_w.astype(np.int64),
                    gw_of=gw_of,
                    has_up=has_up,
                    reach_w=np.ascontiguousarray(reach_w),
                    lag_w=np.ascontiguousarray(lag_w),
                    ramp_w=np.ascontiguousarray(ramp_w),
                    factor_w=np.ascontiguousarray(np.broadcast_to(factor_w, reach_w.shape)),
                    ceil_pc=ceil_pc,
                    ppy=fN(ppy),
                    derate=derate,
                    derate_row=derate_row,
                    ceil_tools=ceil_tools,
                    room_on=room_on,
                )
            else:
                zi = np.zeros(0, dtype=np.int64)
                ka.update(
                    mix_yield=zGN,
                    reach_mix=zGN,
                    reach_tools=zGN,
                    ceil_mix=zGN,
                    wsl=zi,
                    wsl_g=zi,
                    seg_w=zi,
                    gw_of=np.full(G, -1, dtype=np.int64),
                    has_up=np.zeros(G, bool),
                    reach_w=np.zeros((0, N)),
                    lag_w=np.zeros((0, N)),
                    ramp_w=np.zeros((0, N)),
                    factor_w=np.zeros((0, N)),
                    ceil_pc=zGN,
                    ppy=zN,
                    derate=zGN,
                    derate_row=zGN,
                    ceil_tools=zGN,
                    room_on=room_on,
                )
            ka = {k: np.require(v, requirements=["C", "W"]) if isinstance(v, np.ndarray) else v for k, v in ka.items()}

    def allocate(t, U_W, U_D, N_W, up):
        """china.simulate's allocate for every group at once: (U_D after reallocation)."""
        s_, near, fab_, far_ = spS["s"][t], spS["near"][t], spS["fab"][t], spS["far"][t]
        sa_ = spS["s_ai"][t]  # near_need logic (FIX-086): the AI side on the CXMT-free base; 1 - s_ stays the rest
        tw, td, b, gain = tauW, tauD, brickT[t], gainT[t]
        sa, sr = svcA[t], svcR[t]
        even = (U_W * tw * b * sa + U_D * td) * gain
        rest_even = (U_W * tw * b * sr + U_D * td) * gain
        R["raw_ai"][t], R["raw_rest"][t], R["raw_rest_even"][t] = even, rest_even, rest_even
        if policy:
            return U_D
        k = (t - fi) * dt
        y = tw * sa * gain
        with np.errstate(divide="ignore", invalid="ignore"):
            gap = baseR["raw_ai"][t] - even
            active_ = (k >= 0)[None, :] & (y > 0) & ~(gap <= EPS * np.maximum(even, 1.0))
            if not np.any(active_):
                return U_D
            need = gap * sa_ / y
            work = U_W * b + U_D * td / tw
            budget = np.full((G, N), np.inf)
            if np.any(floor_on):
                bud = np.maximum(0.0, rest_even - floor_n * baseR["raw_rest"][t]) * (1 - s_) / np.maximum(tw * sr * gain, EPS)
                budget = np.where(floor_on, bud, budget)
            st_ = dict(got=np.zeros((G, N)), cost=np.zeros((G, N)), budget=budget)

            def take(pool, effect, price, ceiling, mask=True):
                got, cost, budget = st_["got"], st_["cost"], st_["budget"]
                lim = np.where(np.asarray(price) > 0, budget / price, np.inf) if _arr(price) else (budget / price if price > 0 else np.inf)
                x = np.maximum(
                    0.0, np.minimum(np.minimum(np.minimum(pool, (need - got) / np.maximum(effect, EPS)), ceiling * need / np.maximum(effect, EPS)), lim)
                )
                sel = active_ & mask
                st_["got"] = np.where(sel, got + x * effect, got)
                st_["cost"] = np.where(sel, cost + x * price, cost)
                st_["budget"] = np.where(sel, budget - x * price, budget)
                return np.where(sel, x, 0.0)

            reached = lambda channel: _reached(lagq[channel], rampq[channel], k[None, :], dt)
            from_near = np.zeros((G, N))
            if idle_on:
                pool = idle * fab_ * (sa_ / s_) if idle_mode == 0 else idle_own * sa_ + idle_far * near if idle_mode == 1 else idle_own * sa_
                take(pool * work, 1.0, 0.0, 1.0)
            if any_lam:
                if idle_mode == 2:
                    take(lam_v * reach["mix"] * reached("mix") * idle_far * near * work, mix_yield, 0.0, 1.0, lam_on)
                fn = take(lam_v * reach["mix"] * reached("mix") * near * work, mix_yield, 1.0, ceil_mix, lam_on)
                from_near = fn
                if pol["far"]:
                    # parts and consumables: best = min(N_W s, each Western slot's s n_up + lam reach reached (1 - s) n_up yield)
                    best = N_W * sa_
                    if wsl.size:
                        n_up, sw, swa = up[wsl], s_[wsl_g], sa_[wsl_g]
                        term = swa * n_up + lam_v * reach_w * _reached(lag_w, ramp_w, k, dt) * (1 - sw) * n_up * factor_w
                        best[gw] = np.minimum(best[gw], np.minimum.reduceat(term, seg_w, axis=0))
                    cond = has_up[:, None] & (U_W < N_W - EPS)
                    room = np.maximum(0.0, (1 - s_) * work - st_["cost"]) / ppy if room_on else np.inf  # FIX-084 (china.simulate)
                    take(np.minimum(np.maximum(0.0, best - sa_ * U_W), room), b, ppy, ceil_pc, lam_on & cond)
                    dr = derate  # china.simulate (D-RS-COV239-01 (2), -01b (3))
                    if un_on:
                        with np.errstate(divide="ignore", invalid="ignore"):
                            w_ = np.where(work > 0, U_W * b / np.where(work > 0, work, 1.0), 1.0)
                        dr = w_ * derate * unR[t] + (1 - w_) * derate_row
                    if idle_on:
                        take(lam_v * (idle_far if idle_mode else idle) * reach["tools"] * reached("tools") * far_ * work, dr, 0.0, 1.0, lam_on)
                    take(lam_v * reach["tools"] * reached("tools") * np.maximum(0.0, far_ * work - st_["cost"]), dr, 1.0, ceil_tools, lam_on)
            got, cost = st_["got"], st_["cost"]
            R["raw_ai"][t] = np.where(active_, even + got * y / sa_, even)
            R["raw_rest"][t] = np.where(active_, rest_even - cost * tw * sr * gain / (1 - s_), rest_even)
            R["moved"][t] = np.where(active_, cost / np.maximum((1 - s_) * work, EPS), 0.0)
            R["short"][t] = np.where(active_, np.maximum(0.0, 1.0 - got / need), 0.0)
            R["near_used"][t] = np.where(active_, from_near / np.maximum(near * work, EPS), 0.0)
            return np.where(active_, U_D + got * y / (sa_ * td * gain), U_D)

    exog_m0 = np.zeros((Pn, N, T) if use_jit else (T, Pn, N)) if policy else None
    exog_a = np.zeros((Pn, N, T) if use_jit else (T, Pn, N)) if policy else None
    by_need = m.get("kappa_mode", "uptime_ratio") == "capacity_need"
    mode = m.get("bottleneck_mode", "min")
    hcap = hbm_cap_on(m)  # model.hbm_cap (china._bottleneck; D-RS-HBM-01): off, the HBM groups leave the bottleneck

    def ces(xs, sigma):
        low = xs[0]
        for x in xs[1:]:
            low = np.minimum(low, x)
        rho = (sigma - 1.0) / sigma
        with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
            tot = (xs[0] / low) ** rho
            for x in xs[1:]:
                tot = tot + (x / low) ** rho
            val_ = low * (tot / len(xs)) ** (1.0 / rho)
        return np.where(low <= 0, 0.0, val_)

    def bottleneck(chips, extra, hc):
        hbm = [chips[i] for i in hbm_i] if hc else []
        hmin = None
        if hbm:
            hmin = hbm[0]
            for x in hbm[1:]:
                hmin = np.minimum(hmin, x)
        if mode == "ces":
            s = n1(p["conv.ces_sigma"])
            lo = ces([chips[i] for i in logic_i], s)
            return ces([lo] + ([ces(hbm, s) + extra] if hbm else []), s)
        if mode == "yield":
            litho = chips[lgi]
            with np.errstate(divide="ignore", invalid="ignore"):
                covered = np.ones(N)
                for i in range(G):
                    if i != lgi and chain_of[i] != "hbm":
                        covered = np.minimum(covered, chips[i] / litho)
                if hbm:
                    covered = np.minimum(covered, (hmin + extra) / litho)
                fl = p["conv.yield_floor"]
                v = litho * (n1(fl) + (1 - n1(fl)) * covered)
            return np.where(litho <= 0, 0.0, v)
        vals = [chips[i] for i in nonhbm_i] + ([hmin + extra] if hbm else [])
        out_ = vals[0]
        for x in vals[1:]:
            out_ = np.minimum(out_, x)
        return out_

    def chain_output(UW, UD, NW, ND, t, need, mem, lgain=None, hc=True):
        # hc: model.hbm_cap in the loop only (D-RS-HBM-01a); the t=0 calibration calls keep the capped basis (hc True)
        if need is None:
            down = np.maximum(0.0, 1.0 - (UW[lgi] + UD[lgi]) / (NW[lgi] + ND[lgi]))
        else:
            down = np.maximum(0.0, 1.0 - (UW[lgi] * tauW[lgi] * at(fadeT, t)[lgi] + UD[lgi] * tauD[lgi]) * at(gainT, t)[lgi] / need)
        raw = (UW * tauW * at(fadeT, t) + UD * tauD) * at(gainT, t)
        cap = raw / (kappa0 * (1 + beta * down))
        chips = cap / per_chip
        if lgain is not None:  # china._chain_output: chip_growth_hbm logic, the logic chain's chips in grown units
            for i in logic_i:
                chips[i] = chips[i] * lgain
        extra = 0.0
        if mem is not None:
            logic = chips[logic_i[0]]
            for i in logic_i[1:]:
                logic = np.minimum(logic, chips[i])
            hmin = chips[hbm_i[0]]
            for i in hbm_i[1:]:
                hmin = np.minimum(hmin, chips[i])
            short = np.maximum(0.0, logic - hmin)
            mem["drawn"] = np.minimum(short, mem["stock"] / mem["dt"] + mem["flow"][:, t])
            alt = mem["alt"][:, t]
            if "tsv" in mem:  # alt_tier_tsv on (china._chain_output; QV): the binding HBM group's share of the baseline's chips
                r = np.ones(N)
                for k, i in enumerate(hbm_i):
                    b = mem["tsv"][k, :, t]
                    with np.errstate(divide="ignore", invalid="ignore"):
                        r = np.where(b > 0, np.minimum(r, chips[i] / b), r)
                alt = alt * r
            mem["fitted"] = np.minimum(short - mem["drawn"], alt * logic)
            if "capc" in mem:  # nonhbm_count full (china._chain_output; D-PILZ-BANDWIDTH-01): full compute, the demand limit
                mem["fitted"] = np.minimum(mem["fitted"], mem["capc"][:, t] * mem["rate0"] * (lgain if lgain is not None else 1.0))
                counted = mem["fitted"]
            elif "pre" in mem:  # mem_value share (block MEMT; china._alt_value)
                tot = np.minimum(hmin, logic) + mem["drawn"] + mem["fitted"]
                with np.errstate(divide="ignore", invalid="ignore"):
                    f = np.where(tot > 0, mem["fitted"] / tot, 0.0)
                    q = np.where(f > mem["pre"], mem["pre"] / f, 1.0)
                vin = q + (1 - q) * mem["dec"]
                vin = vin + mem["better"][:, t] * np.maximum(0.0, mem["bv"] - vin)
                counted = (mem["inf"][:, t] * vin + (1 - mem["inf"][:, t]) * mem["tv"]) * mem["fitted"]
            else:
                counted = mem["alt_value"][:, t] * mem["fitted"]
            mem["counted"] = counted  # output only (china._chain_output)
            extra = mem["drawn"] + counted
        out_ = bottleneck(chips, extra, hc)
        with np.errstate(divide="ignore", invalid="ignore"):
            util = np.where(chips > 0, np.minimum(1.0, out_ / chips), 1.0)
        return cap, chips, out_, util, down

    NW = np.stack([n1(groups[g]["n0"]) for g in GN])
    ND = np.stack([n1(groups[g].get("n0_D", 0.0)) for g in GN])  # dom_n0 (D339): the domestic stock at t=0
    _, chips0, output0, util, _ = chain_output(NW, ND, NW, ND, 0, None, None)
    u0 = np.minimum(1.0, _bu_k(util, cal_g, ustar) * util) if bu_cal else util  # model.bu_calib (D-RS-BU-01): the set-up's wear
    f0 = np.zeros((Pn, N))
    expo = np.zeros((Pc, N))
    if flo:
        f0[F_] = n_p[F_] * tools_p[F_] * rate_p[F_] * u0[pg[F_]]
    if Pc:
        expo = u0[pg[C_]].copy()
        if use_jit:
            f0c_ = np.empty((Pc, N))
            jit.cohort_f0(inst, flat["qu"], flat["qstart"], starts, seg, expo, f0c_)
            f0[C_] = f0c_
        else:
            f0[C_] = np.add.reduceat(inst * qflat, starts).reshape(Pc, N) * expo
    # the failure history by kind of part; a repair reads failures omega steps back
    fh_c, fh_f = np.zeros((T, Pc, N)), np.zeros((T, len(flo), N))
    f0c, f0f = f0[C_], f0[F_]
    cell_c, cell_f = np.arange(Pc * N).reshape(Pc, N), np.arange(len(flo) * N).reshape(len(flo), N)

    # the chip stock
    fu = m.get("stock_def", "all") in ("fu", "fu_pen")  # china.simulate: fu_pen (D-PILZ-ALLCOMPUTE-02) runs the FU rules
    pen = stock_pen(m, p)
    tier = m.get("fu_threshold", "T2k")
    nf = nonfab_keys(m)  # china.simulate: NONFAB, and the compliant cards under model.compliant stream (block CC)
    w = {k: 1.0 for k in ("made",) + nf}
    if fu:
        w = dict(
            made=p[f"conv.fu.share_new.{tier}"],
            licensed=p[f"nonfab.licensed.fu_share.{tier}"],
            smuggled=p[f"nonfab.smuggled.fu_share.{tier}"],
            stockpile=p[f"conv.fu.share_new.{tier}"],
            rented=p["nonfab.rented.fu_share"],
        )
        if COMPLIANT in nf:
            w[COMPLIANT] = p[f"nonfab.compliant.fu_share.{tier}"]
        w = {k: pen_w(v, pen) for k, v in w.items()}
    n0 = p[f"conv.fu.N_Z0_quarters.{tier}"] if fu else p["conv.N_Z0_quarters"]
    in_china = m.get("stock_scope", "with_offshore") == "in_china"
    n_all = p["conv.N_Z0_quarters"]
    if in_china:
        assert not fu or tier == "T2k", f"stock_scope in_china has no in-China frontier-usable starting stock at {tier} (Q4 gives T2k only)"
        n_all = p["conv.N_Z0_quarters.in_china"]
        n0 = p["conv.fu.N_Z0_quarters.T2k.in_china"] if fu else n_all
    if pen is not None:  # china.simulate: stock_def fu_pen, the starting stock's scattered part at the discount
        n0 = n0 + pen * (n_all - n0)
    idc = p["conv.idc_extra"] / p["conv.output_mh100e_q"] if m.get("stock_idc", "none") == "high" else 0.0
    idc_on = (np.asarray(idc) != 0) if _arr(idc) else bool(idc)
    if np.any(idc_on):
        n0 = _where(idc_on, n0 + idc * w["licensed"], n0)
    # china.simulate's compliant_stock0 in (block DR): the 2025-26 compliant cards in the starting stock, at their FU share under fu
    cs0 = p["conv.compliant_stock0"] / p["conv.output_mh100e_q"] if m.get("compliant_stock0", "none") == "in" else 0.0
    cs0_on = (np.asarray(cs0) != 0) if _arr(cs0) else bool(cs0)
    if np.any(cs0_on):
        n0 = _where(cs0_on, n0 + cs0 * (pen_w(p[f"nonfab.compliant.fu_share.{tier}"], pen) if fu else 1.0), n0)
    absolute = m.get("import_shape", "share") == "absolute"
    imports = m.get("chip_imports", False)
    lever_of = lambda k: f"CHIPS_{k}" if f"CHIPS_{k}" in c_A else "CHIPS"  # noqa: E731  (china.simulate: a measure's own lever)
    reach_row = lambda k, d: c_A.get(f"reach:{lever_of(k)}", d)  # noqa: E731
    chips_cut = win(lever_of("mem")) * frac(lever_of("mem")) * p[reach_row("mem", "scenario.import_reach")] if m.get("import_cut", False) else np.zeros(T)
    chips_cut = _nt(chips_cut, N, T)
    mem = None
    tsv_on = bool(m.get("memory_tiers") and hbm_i) and m.get("alt_tier_tsv", "off") == "on"  # china.simulate's alt_tier_tsv (QV)
    if m.get("memory_tiers") and hbm_i:
        year = grid.year
        inference = _ramp(year, year[0], year[-1], p["mem.inference_share"], _max(p["mem.inference_share"], p["mem.inference_share_end"]))
        better = np.where(
            year >= p["mem.alt_b_start_yr"], _ramp(year, p["mem.alt_b_start_yr"], p["mem.alt_b_start_yr"] + p["mem.alt_b_ramp_q"] / 4.0, 0.0, 1.0), 0.0
        )
        in_inference = p["mem.alt_inference_value"] + better * _max(0.0, p["mem.alt_b_inference_value"] - p["mem.alt_inference_value"])
        o_mem = output0  # mem_basis (china.simulate; FIX-083)
        if m.get("mem_basis", "output") == "logic":
            o_mem = chips0[logic_i[0]]
            for i in logic_i[1:]:
                o_mem = np.minimum(o_mem, chips0[i])
        mem = dict(
            stock=n1(p["mem.import_stock_q"]) * o_mem,
            flow=_nt(p["mem.import_flow"] * o_mem[:, None] * (1 - chips_cut), N, T),
            dt=dt,
            alt=_nt(p["mem.alt_share_max"] * np.ones(T), N, T),
            alt_value=_nt(inference * in_inference + (1 - inference) * p["mem.alt_training_value"], N, T),
        )
        if m.get("mem_value", "constant") == "share":  # mem_value (china.simulate; block MEMT)
            mem.update(
                pre=n1(p["mem.alt_prefill_share"]),
                dec=n1(p["mem.alt_decode_value"]),
                inf=_nt(inference, N, T),
                better=_nt(better, N, T),
                bv=n1(p["mem.alt_b_inference_value"]),
                tv=n1(p["mem.alt_training_value"]),
            )
        if tsv_on and not policy:  # alt_tier_tsv on (china.simulate; QV): the baseline's chips by HBM group, (group, draw, step)
            mem["tsv"] = np.ascontiguousarray(np.stack([base["chips_hbm"][GN[i]] for i in hbm_i]))
        cap_k = china_nonhbm_capc(p, cfg, T)  # nonhbm_count full (china.simulate; D-PILZ-BANDWIDTH-01)
        if cap_k:
            mem.update(capc=_nt(cap_k["capc"], N, T), rate0=np.full(N, np.inf))
    # FIX-102 (D350; china.simulate): the starting stock in quarters of t=0 output, the baseline's chip_rate[0] (with the memory fill),
    # computed at t=0 with the whole t=0 fleet up on a copy of the memory state; a scenario reads its baseline's
    if m.get("stock0_basis", "output") == "output":  # stock0_basis (china.simulate; D350a): output, the rule before
        rate0 = output0
    else:
        if not policy:
            rate0 = np.asarray(base["rate0"], dtype=float)
        elif mem is not None and "capc" in mem:  # nonhbm_count full (china.simulate): nonhbm_rate0's fixed point

            def _t0(m_):
                r_ = chain_output(NW, ND, NW, ND, 0, None, m_)
                return r_[2], m_["fitted"]

            rate0 = china_nonhbm_rate0(_t0, mem)
        else:
            rate0 = chain_output(NW, ND, NW, ND, 0, None, dict(mem) if mem is not None else None)[2]
    if mem is not None and "capc" in mem:
        mem["rate0"] = np.asarray(rate0, dtype=float)  # nonhbm_count full: the limit in the run's units
    o0c = rate0[:, None]
    n_z = n0 * o0c  # (N, 1)
    # china.simulate's chip_gain_form: lumped (default) as above; factors, the logic path lg_arr and the design path dg_arr (split_gain)
    factors = chip_gain_form(cfg) == "factors"
    if not factors:
        chip_gain = _nt(_chip_grown(p, cfg, grid, np.arange(T) * dt) if m.get("baseline_growth") in (True, "chip") else np.ones(T), N, T)
    else:
        lg_arr, dg_arr = split_gain(p, cfg, grid, T) if m.get("baseline_growth") in (True, "chip") else (np.ones(T), np.ones(T))
        lg_arr, dg_arr = _nt(lg_arr, N, T), _nt(dg_arr, N, T)
        chip_gain = _nt(lg_arr * dg_arr, N, T)
    pkg_m = pkg_mult(p, cfg, grid, N, T)  # pkg_penalty (china.pkg_mult): ones under none
    slip_mode = m.get("chip_growth_cut", "none") if not policy and m.get("baseline_growth") in (True, "chip") else "none"
    slip_cut = (
        _nt(cut(p[f"{lg}.tool_lever"], f"tool:{lg}") * new(groups[lg]["chain"], p[f"{lg}.tool_lever"], "tool") * np.ones(T), N, T)
        if slip_mode == "tools"
        else None
    )
    slip = np.zeros(N)
    # china.simulate's chip_growth_hbm logic (block CGH): the yield-and-node share of chip growth on the logic chain's chips only, in
    # the bottleneck (chain_output's lgain), so chip output, utilisation and wear follow the chain that binds after that growth
    # (not under chip_growth_cut: the flag, not this run's slip_mode, so that a scenario and its baseline read one rule)
    hbm_logic = (
        m.get("chip_growth_hbm", "all") == "logic"
        and mode == "min"
        and not (m.get("chip_growth_cut", "none") != "none" and m.get("baseline_growth") in (True, "chip"))
    )
    s_y = n1(p["conv.chip_growth_tool_share"]) if hbm_logic and not factors else np.zeros(N)
    gain_split = factors and hbm_logic  # chip_gain_form factors under chip_growth_hbm logic: lg_arr and dg_arr in place of gain^s, gain^(1 - s)
    components = imports and m.get("nonfab", "merged") == "components"
    rule_step = np.full(N, T)
    rule_on = np.zeros(N, bool)
    usm = policy and us_migration.on(
        m
    )  # rented_us_migr_m: the state of m (us_migration.rows)     # china.simulate: rented_us_migration share (D-RS-USS-01), the stream before the rule's cut
    rented_nr = None
    lic_fill = np.zeros(N, bool)
    lic_dbg = None  # D-RS-FILL237-01a: model.debug_licensed_flow's (licensed stream after the cap, the cap)
    dr = None  # china.simulate's demand_response (block DR): off, or the response's state (_demand_setup)
    ar_N = np.arange(N)
    eased = X.eased
    if components:
        quarters_ = np.arange(T) * dt
        lic, state = p["nonfab.licensed.share"], m.get("licensed_state", "uniform")
        val = X.val
        add = lambda: val(c_A["licensed_add"])
        fill = False
        if state != "uniform":
            fill = (p["nonfab.licensed.u"] < p["nonfab.licensed.fill_prob"]) if state == "mixed" else (state == "fill")
            lic = _where(fill, p["nonfab.licensed.share_fill"], p["nonfab.licensed.share_ration"])
            add = lambda: (
                _where(fill, p[f"{c_A['licensed_add']}_fill"], p[f"{c_A['licensed_add']}_ration"])
                if isinstance(c_A["licensed_add"], str)
                else c_A["licensed_add"]
            )
            lic_fill = np.broadcast_to(np.asarray(fill), (N, 1))[:, 0].copy()
        streams = {k: (lic if k == "licensed" else p[f"nonfab.{k}.share"]) * (1 + p.get(f"nonfab.{k}.growth_q", 0.0)) ** quarters_ for k in NONFAB}
        if m.get("nonfab_growth", "single") == "two_phase":
            for k in ("rented", "smuggled"):
                streams[k] = (
                    p[f"nonfab.{k}.share"]
                    * (1 + p[f"nonfab.{k}.growth_q_near"]) ** np.minimum(quarters_, 4.0)
                    * (1 + p[f"nonfab.{k}.growth_q_late"]) ** np.maximum(quarters_ - 4.0, 0.0)
                )
        if smuggled_anchor(cfg) == "world":  # china.simulate's smuggled_anchor world (D-PILZ-SMUGGLING-01)
            streams["smuggled"] = smuggled_world_stream(p, cfg, grid)
        capped = licensed_cap_mode(cfg) is not None and state != "uniform"
        cap_all = capped and licensed_cap_mode(cfg) == "all"  # china.simulate (FX11): the cap binds both states
        if capped:
            ration = ~fill if _arr(fill) else not fill
            streams["licensed"] = lic * (1 + _where(ration, p["nonfab.licensed.growth_q_ration"], 0.0)) ** quarters_
        streams["stockpile"] = streams["stockpile"] * (grid.year < p["nonfab.stockpile.end_yr"])
        if COMPLIANT in nf:  # china.simulate: the licence-free compliant cards, two growth phases, no reach row
            streams[COMPLIANT] = (
                p["nonfab.compliant.share"]
                * (1 + p["nonfab.compliant.growth_q_near"]) ** np.minimum(quarters_, 4.0)
                * (1 + p["nonfab.compliant.growth_q_late"]) ** np.maximum(quarters_ - 4.0, 0.0)
            )
        if m.get("rented_rule", "none") in ("drawn", "enacted"):
            on = True if m["rented_rule"] == "enacted" else p["nonfab.rented.rule_u"] < p["nonfab.rented.rule_prob"]
            sfx = ".RASA" if m["rented_rule"] == "enacted" and "nonfab.rented.rule_enact_q.RASA" in p else ""  # china.simulate
            rs = _isteps(grid, p["nonfab.rented.rule_enact_q" + sfx] + p["nonfab.rented.cut_lag_q" + sfx])
            rule_on = np.broadcast_to(np.asarray(on), (N, 1))[:, 0].copy()
            rule_step = np.where(rule_on, np.broadcast_to(np.asarray(rs), (N, 1))[:, 0], T)
            if usm:
                rented_nr = streams["rented"]
            streams["rented"] = np.where(
                on, streams["rented"] * np.where(steps_ >= rule_step[:, None], 1.0 - p["nonfab.rented.rule_reach"], 1.0), streams["rented"]
            )
        if in_china:
            streams["rented"] = np.zeros(T)
            rented_nr = None
        nf_scale, cap_unit = nonfab_unit(p, cfg)  # china.simulate (D-RS-F1R-01): every stream in the model's unit
        if m.get("nonfab_unit", "x_unit") == "output":
            streams = {k: v * nf_scale for k, v in streams.items()}
            if rented_nr is not None:
                rented_nr = rented_nr * nf_scale
        risen = np.zeros(T)
        if not policy and "licensed_add" in c_A:
            risen = np.clip(np.cumsum(eased, axis=1) * dt / _max(p["concession.licensed_ramp_q"], dt), 0.0, 1.0)
            streams["licensed"] = streams["licensed"] * (1 + add() * risen / lic)
        # china.simulate's licensed_hk_stock land (D-PILZ-MERGE-H200-02): every run, the baseline too; netted, before the cap
        hk = (
            licensed_stock_flow(np.ones((N, T), bool), n1(hk_stock_q(p, cap_unit)), _isteps(grid, HK_STOCK_LAND_Q), dt)
            if licensed_hk_stock(cfg) == "land"
            else None
        )
        if not policy and "licensed_stock" in c_A:  # china.simulate's licensed_stock (D-RS-FILL237-01): before the cap
            assert cap_unit is not None, "licensed_stock needs the cap's unit (nonfab_unit)"
            stock = val(c_A["licensed_stock"])
            if hk is not None and c_A["licensed_stock"] == "h200.hk_stock_m":  # D-PILZ-MERGE-H200-02: the fold releases the rest
                stock = stock * (1.0 - p["h200.hk_admit_2027"])
            stock_q = n1(stock * val(c_A["licensed_stock_per_unit"]) / cap_unit)
            n_land = _isteps(grid, val(c_A["licensed_stock_land_q"]))
            assert not _arr(n_land), "licensed_stock_land_q is one number for every draw"
            # D-RS-FILL237-01d: in place of the scheduled flow in the landing quarters (the same inventory), not on top
            land_from = eased  # china.simulate's licensed_stock_start_q (D-RS-FILL238-02): from that step in every run
            if "licensed_stock_start_q" in c_A:
                n_start = _isteps(grid, val(c_A["licensed_stock_start_q"]))
                assert not _arr(n_start), "licensed_stock_start_q is one number for every draw"
                land_from = np.broadcast_to(np.arange(T) >= n_start, (N, T))
            fold = licensed_stock_flow(land_from, stock_q, n_land, dt)
            streams["licensed"] = np.maximum(_nt(streams["licensed"], N, T), fold if hk is None else fold + hk)  # disjoint chips: they add
            hk = None
        if hk is not None:
            streams["licensed"] = np.maximum(_nt(streams["licensed"], N, T), hk)
        if capped and (cap_all or np.any(fill)):
            cap = p["nonfab.licensed.cap"] / cap_unit
            risen_n = _nt(risen, N, T)
            if m.get("licensed_cap_rise", "none") == "concession" and np.any(risen_n):
                cap = np.where(risen_n.any(axis=1, keepdims=True), cap * (1 + p["concession.cap_rise"] * risen_n), cap)
            lic_s = _nt(streams["licensed"], N, T)
            room = cap - np.concatenate((np.zeros((N, 1)), np.cumsum(lic_s * dt, axis=1)[:, :-1]), axis=1)
            streams["licensed"] = np.where(fill | cap_all, np.minimum(lic_s, np.maximum(room, 0.0) / dt), lic_s)
            lic_dbg = (streams["licensed"], np.broadcast_to(cap, (N, T)) if np.ndim(cap) == 2 else np.broadcast_to(np.reshape(cap, (-1, 1)), (N, T)), lic_s)
        dr = _demand_setup(p, cfg, grid, policy, fill, capped, c_A, risen, N, T)
        reach_raw = {
            k: win(lever_of(k)) * frac(lever_of(k)) * p.get(reach_row(k, f"nonfab.{k}.reach"), 0.0) if m.get("import_cut", False) else np.zeros(T) for k in nf
        }
        if COMPLIANT in reach_raw:  # china.simulate (FX11): no lever reaches the compliant cards
            reach_raw[COMPLIANT] = np.zeros(T)
        ra_raw = _nt(reach_raw["rented"], N, T)  # rented_runoff: the scenario's own lever on rented compute, before the rule's
        if lever_of("rented") != "CHIPS":  # china.simulate: the bill-arm measure and the drawn rule on the same leased compute
            b = np.where(
                steps_ >= rule_step[:, None],
                p["nonfab.rented.rule_reach"] if np.ndim(p["nonfab.rented.rule_reach"]) == 0 else np.asarray(p["nonfab.rented.rule_reach"]).reshape(-1, 1),
                0.0,
            )
            reach_raw["rented"] = 1.0 - (1.0 - np.maximum(_nt(reach_raw["rented"], N, T), b)) / (1.0 - b)
        if not use_jit:  # by step (T, N); the kernel reads them by draw
            streamsT = {k: TN(v) for k, v in streams.items()}
            if dr is not None:  # demand_response: the loop writes this scenario's own licensed and smuggled flows
                streamsT = {k: np.array(v) for k, v in streamsT.items()}
            reach_nf = {k: TN(v) for k, v in reach_raw.items()}
        wn = {k: n1(v) for k, v in w.items()}
    rental = imports and (components or m.get("import_rental", "owned") == "access")
    assert not rental or m.get("eta_mode", "stock") != "vintage", "leased compute does not track efficiency classes"
    rent_share = p["conv.rent_share"] if rental and not components and not in_china else 0.0
    rent_cutT = (reach_nf["rented"] if components else TN(chips_cut)) if not use_jit else None
    retire = m.get("retire_mode", "constant")
    rent = np.zeros(N)
    if rental:
        rent0 = p["conv.rent_stock0"]
        if fu or np.any(idc_on) or np.any(cs0_on):
            top = p[f"conv.fu.rent_share_max.{tier}"] if fu and m.get("rent_fu_bound", "one") == "record" else 1.0  # FX13 (AR13 F3(b))
            r1 = _min(top, rent0 * (p["conv.N_Z0_quarters"] * w["rented"] / n0))
            rent0 = r1 if fu else _where(idc_on | cs0_on, r1, rent0)
        if in_china:
            rent0 = 0.0
    if rental and retire not in ("lifetime", "split"):
        rent = n1(rent0 * n_z)
        n_z = n_z - rent0 * n_z
    drain = (1 - p["nonfab.rented.termination_yr"]) ** grid.dt_yr if rental and components and m.get("rented_termination", False) else 1.0
    drain_on = not (not _arr(drain) and drain == 1.0)
    drain_n = n1(drain)
    # china.simulate's rented_runoff (china.runoff_table): per draw, the run-off's terms; the drawn rule's step and reach (0 where not
    # drawn); a scenario's own lever's window and reach (china.runoff_lever, draw by draw)
    ro = None
    if rental and components and runoff_mode(m) != "none":
        ro = runoff_table(
            {
                k: n1(p[k])
                for k in (
                    "nonfab.rented.runoff_gf_u",
                    "nonfab.rented.runoff_gf_prob",
                    "nonfab.rented.runoff_now",
                    "nonfab.rented.contract_term_q",
                    "nonfab.rented.wind_q",
                )
            },
            m,
            dt,
            T,
            retire in ("lifetime", "split"),
        )
        ro_rb = np.where(rule_step < T, n1(p["nonfab.rented.rule_reach"]), 0.0)
        ro_ms = None
        if not policy:
            on_a = ra_raw > 0
            s_a = np.where(on_a.any(axis=1), np.argmax(on_a, axis=1), T)
            after = (np.arange(T)[None, :] >= s_a[:, None]) & ~on_a
            e_a = np.where(after.any(axis=1), np.argmax(after, axis=1), T)
            r_a = np.where(s_a < T, ra_raw[ar_N, np.minimum(s_a, T - 1)], 0.0)
            ro_ms = (s_a.astype(np.int64), e_a.astype(np.int64), r_a, lever_of("rented") != "CHIPS")
    pre_b = pre_a = rent  # retire_mode constant: the part of the pool that entered before each rule's step
    by_age = None
    if retire in ("lifetime", "split"):
        if retire == "lifetime":
            life = np.maximum(1, np.rint(1.0 / n1(p["conv.rho"]) / dt).astype(int))
        else:
            life = np.maximum(1, np.rint(n1(p["conv.life_max_q"]) / dt).astype(int))
        built_over = np.minimum(life, np.maximum(1, np.rint(n1(p["conv.N_Z0_quarters"]) / dt).astype(int)))
        if retire == "split":
            life = np.minimum(life, built_over + T)
        PB = _Padded(life, N)
        col = np.arange(PB.W)[None, :] - 1
        in_bo = (col >= 0) & (col < built_over[:, None])
        by_age = np.where(in_bo, (n_z / built_over[:, None]), 0.0)
        profile = np.where(in_bo, 1.0 / built_over[:, None], 0.0)
        if m.get("stock_age", "even") == "young":
            young = np.where(in_bo, (1 + n1(p["conv.stock_growth_q"])[:, None] * dt) ** -np.maximum(col, 0).astype(float), 0.0)
            ysum = _segsum(young, 1, built_over)
            by_age = np.where(in_bo, n_z * young / ysum[:, None], 0.0)
            profile = np.where(in_bo, young / ysum[:, None], 0.0)
        if rental:
            rentA = n1(rent0)[:, None] * by_age
            by_age = by_age - rentA
            n_z = n_z - PB.sum(rentA)[:, None]
            rent = rentA
    if retire == "split":
        Lmax = PB.W - 1
        ages = np.arange(Lmax) * dt
        k_keep = n1(p["conv.keep_share"])
        if m.get("scarce_life", "none") != "none":
            with np.errstate(divide="ignore"):
                lam_s = np.where(k_keep < 1, k_keep / (1 - k_keep), np.inf)
        else:
            lam_s = np.zeros(N)
        life_max = n1(p["conv.life_max_q"])
        rho_phys_dt = (1 - n1(p["conv.rho_phys"])) ** dt

        ages_ext = np.arange(Lmax + 1) * dt
        shifted = bool(np.array_equal(ages + dt, ages_ext[1:]))  # ages + dt is the next bin's age, bit for bit (dt = 1)
        econ = n1(p["conv.life_econ_q"])

        def survival(Lv, rows=slice(None)):
            """china.simulate's survival(L) for the draws `rows`: (n, W) in the padded layout (column 0 and the bins from each
            life's last on zero, as the per-draw f[-1] = 0)."""
            Lv = np.minimum(Lv, life_max[rows])
            s = Lv / 4 * math.sqrt(3) / math.pi
            with np.errstate(invalid="ignore", divide="ignore", over="ignore"):
                log_s = lambda a: -np.logaddexp(0.0, (a - Lv[:, None]) / s[:, None])
                if shifted:
                    g = log_s(ages_ext[None, :])
                    f = rho_phys_dt[rows][:, None] * np.exp(g[:, 1:] - g[:, :-1])
                else:
                    f = rho_phys_dt[rows][:, None] * np.exp(log_s(ages[None, :] + dt) - log_s(ages[None, :]))
            out_ = np.zeros((len(Lv), PB.W))
            out_[:, 1:] = np.where(np.arange(Lmax)[None, :] < (life[rows] - 1)[:, None], f, 0.0)
            return out_

        surv0 = _memo(memo, "surv0", lambda: survival(econ))  # P and the config only (read, never written)
        # each step's survival by age bin (the kernels keep only the bins below T: china._cohort_share reads no others)
        surv_hist = np.zeros((T, N, min(PB.W, T) if use_jit else PB.W))
    # china.simulate: scarce_life_held (D-RS-FIX2-03a), the chips the stretch keeps by age bin, laid out as the stock
    stretch = (
        np.zeros_like(by_age) if retire == "split" and not policy and m.get("scarce_life", "none") != "none" and m.get("scarce_life_held", False) else None
    )
    old = None
    if by_age is not None and retire == "lifetime" and m.get("scarce_life", "none") != "none":
        osize = np.maximum(0, np.rint(n1(p["conv.life_max_q"]) / dt).astype(int) - life)
        PO = _Padded(osize, N)
        old = PO.zeros()
    # china.simulate: rented_us_migration (D-RS-USS-01), the leased pool as it starts (both paths change `rent`, the kernel in place)
    usm_key = usm
    usm = usm and rented_nr is not None and rental
    rent_init = np.array(rent, dtype=float, copy=True) if usm else None
    OUT = np.zeros((jit.O_LEN, N, T) if use_jit else (jit.O_LEN, T, N))  # the series the loop writes (rows: bchina_jit.O_*)
    kept_share, entered, scattered_in = OUT[jit.O_KSHARE], OUT[jit.O_ENTERED], OUT[jit.O_SCAT]
    n_z = n1(n_z)
    rho_dt = (1 - n1(p["conv.rho"])) ** dt
    # china.simulate: response_cap held (FX16), the response's surviving chips by cohort, laid out as the stock
    resp = None if dr is None or not dr["held"] else (np.zeros(N) if by_age is None else np.zeros_like(by_age))
    keep_share = n1(p["conv.keep_share"])
    import_share = n1(p["conv.import_share"]) if imports else 0.0
    if imports and absolute:
        growth_imp = n1(p["conv.import_growth_q"])
    tool_share = n1(p["conv.chip_growth_tool_share"]) if slip_mode != "none" else None
    p_slip = {k: n1(p[k]) for k in ("conv.growth_break_yr", "conv.growth_late_share", "conv.chip_growth_q", "conv.chipser.near_q", "conv.chipser.late_q") if k in p}
    rule_reach = n1(p["nonfab.rented.rule_reach"]) if components and m.get("rented_rule", "none") in ("drawn", "enacted") else None
    w_made = n1(w["made"])
    eta0, gamma = n1(p["conv.eta_Z0"]), n1(p["conv.gamma"])
    y_H = n1(p["conv.y_H"])
    if not policy:
        bN_Z, b_rented, b_chip_rate, b_litho_need = base["N_Z"], base["rented"], base["chip_rate"], base["litho_need"]
    o = {k: OUT[j] for j, k in enumerate(jit.O_KEYS)}
    nonfab_o = {k: OUT[jit.O_NF + j] for j, k in enumerate(nf)}
    bind_i = np.zeros((N, T) if use_jit else (T, N), dtype=int)
    # china.simulate's litho_uptime_floor record (QV, AR13 F2(c)): the litho group's Western uptime at least litho.uptime_floor of its
    # tools up to ufl_end (the cut's first step + litho.uptime_floor_q quarters); the parts' wear reads the unfloored count
    ufl_on = m.get("litho_uptime_floor", "off") == "record"
    ufl_v = n1(p["litho.uptime_floor"]) if ufl_on else np.zeros(N)
    ufl_end = np.ascontiguousarray(fi + _isteps(grid, p["litho.uptime_floor_q"]), dtype=np.int64) if ufl_on else np.zeros(N, np.int64)
    # alt_tier_tsv on: the baseline keeps its chips by HBM group (chips_hbm), which its scenarios read
    keep_hbm = tsv_on and policy
    o_hch = np.zeros((len(hbm_i), N, T) if use_jit else (T, len(hbm_i), N)) if keep_hbm else None
    if full:
        oU, oN = np.zeros((T, 2, G, N)), np.zeros((T, 2, G, N))
        o_util, o_chips = np.zeros((T, G, N)), np.zeros((T, G, N))
        o_wear = np.zeros((T, G, N))  # the wear utilisation by step (D-RS-B4A-05)
        OP = np.zeros((len(jit.OP_KEYS), T, Pn, N))
        o_parts = {k: OP[j] for j, k in enumerate(jit.OP_KEYS)}
        limit = {g: np.full((T, N), "", dtype=object) for g in GN}
    elif keep_ut:
        o_util = np.zeros((T, G, N))  # model.fleet_wear by_group: the baseline's utilisation by step (its scenarios' rest wear)
    else:
        o_util = np.zeros((1, G, N))  # the t=0 utilisation only (idle_pool's slack, read from the baseline: out["util0"])
    if Pc:
        om_c = omega[C_]
        Dc, Sc = D_p[C_].copy(), S_p[C_].copy()
        nshare_c, share_c, n_c, pi_c, dps_c, pps_c = nshare_p[C_], share_p[C_], n_p[C_], pi_p[C_], dps_p[C_], pps_p[C_]
    if flo:
        om_f = omega[F_]
        Sf = S_p[F_].copy()
        share_f, n_f, pps_f, rate_f = share_p[F_], n_p[F_], pps_p[F_], rate_p[F_]
    a_out = np.zeros((Pn, N))
    m_out = np.zeros((Pn, N))
    can = np.zeros((Pn, N))
    isum = np.zeros((Pc, N))
    _tick("setup")
    if use_jit:  # the step loop as one kernel (bchina_jit.run_loop), every draw; dummies where a part or channel is off
        i64 = lambda x: np.asarray(x, dtype=np.int64).reshape(-1)
        fN = lambda x: np.broadcast_to(np.asarray(x, dtype=float), (N,))
        Fn = len(flo)
        z3 = lambda k: np.zeros((1, k, N))
        zN1, zNT = np.zeros((N, 1)), np.zeros((1, 1))
        if not Pc:
            inst, tmp, kept_b = np.zeros(0), np.zeros(0), np.zeros(0)
            flat = dict(qu=np.zeros(0), qstart=np.zeros(0, np.int64))
            starts = seg = np.zeros(0, np.int64)
            om_c = np.zeros((0, N), np.int64)
            Dc = Sc = nshare_c = share_c = n_c = pi_c = dps_c = pps_c = f0c = expo = np.zeros((0, N))
            rPc = domPc = aPc = mPc = np.zeros((1, 0, N))
        if not flo:
            om_f = np.zeros((0, N), np.int64)
            Sf = share_f = n_f = pps_f = rate_f = f0f = np.zeros((0, N))
            rPf = domPf = aPf = mPf = np.zeros((1, 0, N))
        if not split_on:
            zGN, zG = np.zeros((G, N)), np.zeros((1, G, N))
            zi = np.zeros(0, dtype=np.int64)
            ka = dict(
                fi=np.zeros(N, np.int64),
                idle_on=False,
                idle=zGN,
                idle_mode=0,
                idle_own=zGN,
                idle_far=zGN,
                any_lam=False,
                lam_v=np.zeros(N),
                lam_on=np.zeros(N, bool),
                lag_mix=zGN,
                ramp_mix=zGN,
                lag_tools=zGN,
                ramp_tools=zGN,
                far=False,
                floor_on=np.zeros(N, bool),
                floor_n=np.zeros(N),
                mix_yield=zGN,
                reach_mix=zGN,
                reach_tools=zGN,
                ceil_mix=zGN,
                wsl=zi,
                wsl_g=zi,
                seg_w=zi,
                gw_of=np.full(G, -1, dtype=np.int64),
                has_up=np.zeros(G, bool),
                reach_w=zN1.T,
                lag_w=zN1.T,
                ramp_w=zN1.T,
                factor_w=zN1.T,
                ceil_pc=zGN,
                ppy=np.zeros(N),
                derate=zGN,
                derate_row=zGN,
                ceil_tools=zGN,
                room_on=False,
            )
            spS = dict(s=zG, s_ai=zG, near=zG, fab=zG, far=zG)
            brickT = svcA = svcR = zG
        if split_on and policy:
            baseR = dict(raw_ai=np.zeros((1, G, N)), raw_rest=np.zeros((1, G, N)))
        lim_gv = [gv for gv in gv_all if gv % 2 == 0] if full else []
        lim_seg = [sli[gv, gv_slots[gv][0]] for gv in lim_gv]
        lim_idx = np.zeros((T, len(lim_gv), N), dtype=np.int64) if full else np.zeros((1, 0, N), dtype=np.int64)
        retire_k = {"split": 1, "lifetime": 2}.get(retire, 0)
        rent_pad = rental and by_age is not None
        streams_k, reach_k = np.zeros((len(NONFAB), 1, 1)), np.zeros((len(NONFAB), 1, 1))
        if components:  # (stream, draw, step)
            streams_k, reach_k = np.empty((len(nf), N, T)), np.empty((len(nf), N, T))
            for j, k in enumerate(nf):
                streams_k[j], reach_k[j] = streams[k], reach_raw[k]
        kc = dict(
            logic_i=i64(logic_i),
            hbm_i=i64(hbm_i),
            nonhbm_i=i64(nonhbm_i),
            yield_i=i64([i for i in range(G) if i != lgi and chain_of[i] != "hbm"]),
            mode={"ces": 1, "yield": 2}.get(mode, 0),
            hcap=hcap,
            sigma=n1(p["conv.ces_sigma"]) if mode == "ces" else np.zeros(N),
            yfloor=n1(p["conv.yield_floor"]) if mode == "yield" else np.zeros(N),
        )
        if mem is not None:
            kc.update(mstock=_cw(mem["stock"]), mflow=mem["flow"], malt=mem["alt"], maltv=mem["alt_value"])
        else:
            kc.update(mstock=np.zeros(N), mflow=zN1, malt=zN1, maltv=zN1)
        share_on = mem is not None and "pre" in mem  # mem_value share (block MEMT)
        kc.update(
            mshare=share_on,
            mshr=np.ascontiguousarray(np.stack([mem[k] for k in ("pre", "dec", "bv", "tv")], axis=1)) if share_on else np.zeros((N, 4)),
            mvt=np.ascontiguousarray(np.stack([mem["inf"], mem["better"]])) if share_on else np.zeros((2, 1, 1)),
        )
        slip_two = slip_mode != "none" and cfg["model"].get("growth_phase", "constant") == "two"
        if slip_mode != "none":
            s_series = m.get("chip_growth_basis", "flat") == "series"  # china._chip_grown: the series' own near and late rates
            s_rate = n1(p["conv.chipser.near_q"]) if s_series else n1(p["conv.chip_growth_q"])
            if slip_two:
                s_brk = np.maximum(0.0, p_slip["conv.growth_break_yr"] - grid.year[0]) * grid.dt_q / grid.dt_yr
                s_fac = (1 + n1(p["conv.chipser.late_q"])) / (1 + s_rate) if s_series else (1 + s_rate * p_slip["conv.growth_late_share"]) / (1 + s_rate)
        args = dict(
            B=_BLOCK,
            T=T,
            policy=policy,
            full=full,
            dt=dt,
            split_on=split_on,
            imports=bool(imports),
            absolute=bool(imports and absolute),
            components=bool(components),
            fu=fu,
            rental=bool(rental),
            rent_pad=bool(rent_pad),
            retire=retire_k,
            old_on=old is not None,
            drain_on=drain_on,
            slip_mode={"none": 0, "tools": 1}.get(slip_mode, 2),
            slip_two=slip_two,
            import_cut=bool(m.get("import_cut", False)),
            nf_rented=NONFAB.index("rented"),
            inst=inst,
            qu=flat["qu"],
            qstart=flat["qstart"],
            starts=starts,
            seg=seg,
            expo=expo,
            pgv_c=i64(pgv[C_]),
            pg_c=i64(pg[C_]),
            psl_c=i64(p_sl[C_]),
            nshare_c=nshare_c,
            share_c=share_c,
            n_c=n_c,
            pi_c=pi_c,
            dps_c=dps_c,
            pps_c=pps_c,
            whole_c=whole_p[C_],
            om_c=np.asarray(om_c, dtype=np.int64),
            f0c=f0c,
            fh_c=fh_c,
            rPc=rPc,
            domPc=domPc if policy else z3(Pc),
            aPc=z3(Pc) if policy else aPc,
            mPc=z3(Pc) if policy else mPc,
            b_np=b_np,
            b_p=b_p,
            Dc=Dc,
            Sc=Sc,
            a_c=np.zeros((Pc, N)),
            m_c=np.zeros((Pc, N)),
            can_c=np.zeros((Pc, N)),
            isum=isum,
            tmp=tmp,
            kept=kept_b,
            C_=i64(C_),
            coef=coef,
            sl_gv=i64(sl_gv),
            gv_coh=i64(gv_coh),
            coh_sl_by=i64(coh_sl_by),
            seg_coh=i64(seg_coh),
            gv_all=i64(gv_all),
            seg_all=i64(seg_all),
            pgv_f=i64(pgv[F_]),
            pg_f=i64(pg[F_]),
            psl_f=i64(p_sl[F_]),
            share_f=share_f,
            n_f=n_f,
            rate_f=rate_f,
            pps_f=pps_f,
            whole_f=whole_p[F_],
            om_f=np.asarray(om_f, dtype=np.int64),
            f0f=f0f,
            fh_f=fh_f,
            rPf=rPf,
            domPf=domPf if policy else z3(Fn),
            aPf=z3(Fn) if policy else aPf,
            mPf=z3(Fn) if policy else mPf,
            Sf=Sf,
            a_f=np.zeros((Fn, N)),
            m_f=np.zeros((Fn, N)),
            can_f=np.zeros((Fn, N)),
            F_=i64(F_),
            up=np.zeros((len(SL), N)),
            U=np.zeros((2 * G, N)),
            NW=NW,
            ND=ND,
            MT=MT,
            AqT=AqT,
            fi=ka["fi"],
            spS_s=spS["s"],
            spS_sai=spS["s_ai"],
            spS_near=spS["near"],
            spS_fab=spS["fab"],
            spS_far=spS["far"],
            brickT=brickT,
            svcA=svcA,
            svcR=svcR,
            baseA=baseR["raw_ai"] if split_on else zG,
            baseR_=baseR["raw_rest"] if split_on else zG,
            **{
                k: ka[k]
                for k in (
                    "idle_on",
                    "idle",
                    "idle_mode",
                    "idle_own",
                    "idle_far",
                    "any_lam",
                    "lam_v",
                    "lam_on",
                    "mix_yield",
                    "reach_mix",
                    "reach_tools",
                    "lag_mix",
                    "ramp_mix",
                    "lag_tools",
                    "ramp_tools",
                    "ceil_mix",
                    "far",
                    "wsl",
                    "wsl_g",
                    "seg_w",
                    "gw_of",
                    "has_up",
                    "reach_w",
                    "lag_w",
                    "ramp_w",
                    "factor_w",
                    "ceil_pc",
                    "ppy",
                    "derate",
                    "ceil_tools",
                    "room_on",
                    "floor_on",
                    "floor_n",
                    "derate_row",
                )
            },
            R=Rk,
            UAD=np.zeros((G, N)),
            un_on=bool(un_on),
            unR=np.require(unR, requirements=["C", "W"]),
            tauW=tauW,
            tauD=tauD,
            fadeT=fadeT,
            gainT=gainT,
            kappa0=kappa0,
            beta=beta,
            per_chip=per_chip,
            lgi=lgi,
            logic_i=kc["logic_i"],
            hbm_i=kc["hbm_i"],
            nonhbm_i=kc["nonhbm_i"],
            yield_i=kc["yield_i"],
            mode=kc["mode"],
            hcap=kc["hcap"],
            sigma=kc["sigma"],
            yfloor=kc["yfloor"],
            by_need=by_need,
            b_need=b_litho_need if not policy else zN1,
            mem_on=mem is not None,
            mstock=kc["mstock"],
            mflow=kc["mflow"],
            malt=kc["malt"],
            maltv=kc["maltv"],
            mshare=kc["mshare"],
            mshr=kc["mshr"],
            mvt=kc["mvt"],
            mcap_on=mem is not None and "capc" in mem,
            mcap=np.ascontiguousarray(mem["capc"] * mem["rate0"][:, None]) if mem is not None and "capc" in mem else zN1,
            y_H=y_H,
            eta0=eta0,
            gamma=gamma,
            cap=np.zeros((G, N)),
            chips=np.zeros((G, N)),
            util=util,
            bind=bind_i,
            nz=n_z,
            rent1=rent if np.ndim(rent) == 1 else np.zeros(N),
            rent2=rent if np.ndim(rent) == 2 else zN1,
            PBn=PB.n if by_age is not None else np.zeros(N, np.int64),
            byage=by_age if by_age is not None else zN1,
            surv0=surv0 if retire == "split" else zN1,
            surv_hist=surv_hist if retire == "split" else np.zeros((1, 1, 1)),
            econ=econ if retire == "split" else np.zeros(N),
            lam_s=lam_s if retire == "split" else np.zeros(N),
            life_max=life_max if retire == "split" else np.zeros(N),
            rho_phys=rho_phys_dt if retire == "split" else np.zeros(N),
            life=life if by_age is not None else np.zeros(N, np.int64),
            ages_ext=ages_ext if retire == "split" else np.zeros(1),
            shifted=bool(shifted) if retire == "split" else False,
            old=old if old is not None else zN1,
            POn=PO.n if old is not None else np.zeros(N, np.int64),
            keep_share=keep_share,
            rule_on=rule_on,
            rule_step=i64(rule_step),
            rule_reach=fN(rule_reach) if rule_reach is not None else np.zeros(N),
            b_rented=b_rented if not policy else zNT,
            rent_cut=reach_k[NONFAB.index("rented")] if components else chips_cut,
            bNZ=bN_Z if not policy else zNT,
            bCR=b_chip_rate if not policy else zNT,
            import_share=fN(import_share),
            growth_imp=fN(growth_imp) if imports and absolute else np.zeros(N),
            rent_share=fN(rent_share),
            chips_cut=chips_cut,
            streams=streams_k,
            reach_nf=reach_k,
            dr_on=dr is not None,
            nf_lic=NONFAB.index("licensed"),
            nf_smug=NONFAB.index("smuggled"),
            dr_lag=dr["lag"] if dr is not None else np.zeros(N, np.int64),
            dr_sw=dr["sw"] if dr is not None else np.zeros(N, bool),
            dr_u=dr["u"] if dr is not None else np.zeros(N),
            dr_fp=dr["fp"] if dr is not None else np.zeros(N),
            dr_kappa=dr["kappa"] if dr is not None else np.zeros(N),
            dr_es=dr["e_s"] if dr is not None else np.zeros(N),
            dr_alt=dr["alt"] if dr is not None else zN1,
            dr_cap=dr["cap"] if dr is not None else zN1,
            dr_cum=dr["cum"] if dr is not None else np.zeros(N),
            dr_rcap=bool(dr["rcap"]) if dr is not None else False,
            dr_latch=bool(dr["latch"]) if dr is not None else False,
            dr_lifted=dr["lifted"] if dr is not None else np.zeros(N, bool),
            bMADE=base["made"] if dr is not None else zNT,
            dr_repl=bool(dr["repl"]) if dr is not None else False,
            st_on=stretch is not None,
            st2=stretch if stretch is not None else zN1,
            dr_held=resp is not None,
            resp1=resp if resp is not None and resp.ndim == 1 else np.zeros(N),
            resp2=resp if resp is not None and resp.ndim == 2 else zN1,
            wn=np.stack([wn[k] for k in nf]) if components else np.zeros((len(NONFAB), N)),
            w_made=w_made,
            chip_gain=chip_gain,
            pkg_m=pkg_m,
            hbm_logic=hbm_logic,
            s_y=s_y,
            gain_split=gain_split,
            lg_arr=lg_arr if gain_split else zNT,
            dg_arr=dg_arr if gain_split else zNT,
            slip=slip,
            slip_rate=s_rate if slip_mode != "none" else np.zeros(N),
            slip_brk=s_brk if slip_two else np.zeros(N),
            slip_fac=s_fac if slip_two else np.zeros(N),
            slip_cut=slip_cut if slip_mode == "tools" else zNT,
            started=started,
            tool_share=tool_share if tool_share is not None else np.zeros(N),
            drain_n=drain_n,
            rho_dt=rho_dt,
            ufl_on=ufl_on,
            ufl_v=np.ascontiguousarray(ufl_v, dtype=float),
            ufl_end=ufl_end,
            uparts=np.zeros(N),
            tsv_on=bool(mem is not None and "tsv" in mem),
            btsv=mem["tsv"] if mem is not None and "tsv" in mem else np.zeros((1, 1, 1)),
            keep_hbm=keep_hbm,
            ohch=o_hch if keep_hbm else np.zeros((1, 1, 1)),
            ro_on=ro is not None,
            ro_age=np.broadcast_to(ro["age_on"], (N,)).copy() if ro is not None else np.zeros(N, bool),
            ro_n=fN(np.broadcast_to(ro["n"], (N,))) if ro is not None else np.zeros(N),
            ro_K=i64(np.broadcast_to(ro["K"], (N,))) if ro is not None else np.zeros(N, np.int64),
            ro_A=np.ascontiguousarray(np.broadcast_to(ro["A"], (N, T + 1)), dtype=float) if ro is not None else np.zeros((N, 1)),
            ro_rb=fN(ro_rb) if ro is not None else np.zeros(N),
            ms_on=ro is not None and ro_ms is not None,
            ms_s=i64(ro_ms[0]) if ro is not None and ro_ms is not None else np.zeros(N, np.int64),
            ms_e=i64(ro_ms[1]) if ro is not None and ro_ms is not None else np.zeros(N, np.int64),
            ms_r=fN(ro_ms[2]) if ro is not None and ro_ms is not None else np.zeros(N),
            ms_nested=bool(ro_ms[3]) if ro is not None and ro_ms is not None else False,
            ro_pb=np.array(rent, dtype=float) if ro is not None and np.ndim(rent) == 1 else np.zeros(N),
            ro_pa=np.array(rent, dtype=float) if ro is not None and np.ndim(rent) == 1 else np.zeros(N),
            ro_t1=np.zeros(rent.shape[1] if np.ndim(rent) == 2 else 1),
            ro_t2=np.zeros(rent.shape[1] if np.ndim(rent) == 2 else 1),
            wear_bg=bool(wear_bg and not policy),
            wear_anch=bool(wear_anch),
            wear_cons=bool(wear_cons),
            wear_cap=wear_cap,
            wear_room=wear_room,
            keep_ut=bool(keep_ut),
            bU=bU if wear_bg and not policy else np.zeros((1, 1, 1)),
            chain_g=chain_g if (wear_bg and not policy) or bu_cal else np.zeros(G, np.int64),
            uw=np.zeros((G, N)),
            bu_cal=bool(bu_cal),
            ustar=ustar if bu_cal else np.ones(N),
            kG=kG if bu_cal and not policy else np.zeros((1, 1, 1)),
            utilw=np.zeros((G, N)),
            cal_g=cal_g if bu_cal else np.zeros(G, np.int64),
            OUT=OUT,
            exog_a=exog_a if policy else z3(Pn),
            exog_m0=exog_m0 if policy else z3(Pn),
            oU=oU if full else np.zeros((1, 2, G, N)),
            oN=oN if full else np.zeros((1, 2, G, N)),
            o_util=o_util,
            o_chips=o_chips if full else z3(G),
            OP=OP if full else np.zeros((1, 1, Pn, N)),
            nshare_p=nshare_p,
            pgv=i64(pgv),
            lim_idx=lim_idx,
            o_wear=o_wear if full else np.zeros((1, G, N)),
            lim_gv=i64(lim_gv),
            lim_seg=i64(lim_seg),
            lim_end=i64([s + len(gv_slots[gv]) for s, gv in zip(lim_seg, lim_gv)]),
        )
        for k, v in args.items():  # every array C-contiguous and writeable (the in-place ones are already): one compiled kernel
            if isinstance(v, np.ndarray) and not (v.flags.c_contiguous and v.flags.writeable):
                args[k] = np.require(v, requirements=["C", "W"])
            elif isinstance(v, np.ndarray) and v.dtype.kind == "f" and v.dtype != np.float64:
                raise TypeError(k)
        jit.run_loop(**args)
        if full:
            for k, gv in enumerate(lim_gv):
                labels = np.array(gv_slots[gv] + [""], dtype=object)
                limit[GN[gv // 2]] = labels[lim_idx[:, k]]
        _tick("loop")
    for t in range(T if not use_jit else 0):  # the numpy path (the reference)
        _tick("arrivals")
        nt = np.empty((2 * G, N))
        nt[0::2], nt[1::2] = NW, ND
        # cohort parts: failures, replacement and ageing (china._step_cohort), every part and draw at once
        if Pc:
            ntc = nt[pgv[C_]]
            slots = nshare_c * ntc
            fails = bufs[0]
            new_inst = bufs[3] if inst is bufs[2] else bufs[2]
            er = expo.ravel()
            for c0, c1, s0, s1, st_loc, sg in chunks:  # in pieces that stay in cache: fails = inst * q * exposure, their sum, inst - fails moved one bin on
                fl = fails[c0:c1]
                np.multiply(inst[c0:c1], qflat[c0:c1], out=fl)
                np.multiply(fl, np.repeat(er[s0:s1], sg), out=fl)
                fsum[s0:s1] = np.add.reduceat(fl, st_loc)
                np.subtract(inst[c0 : c1 - 1], fl[:-1], out=new_inst[c0 + 1 : c1])
            f = fsum.reshape(Pc, N).copy()
            fh_c[t] = f
            lt = t - om_c
            rep = rPc[t] * np.where(lt >= 0, fh_c.ravel()[np.maximum(lt, 0) * (Pc * N) + cell_c], f0c)
            bnp = b_np + (1 - pi_c) * f
            bp = b_p + pi_c * f
            use_d = np.minimum(Dc, bnp)
            Dc = Dc - use_d
            bnp = bnp - use_d
            want_d = np.maximum(0.0, dps_c * slots - Dc)
            if policy:
                a = domPc[t] * np.maximum(0.0, f - rep)
                local = rep + a
                mm = np.maximum(0.0, bnp - local) + np.maximum(0.0, want_d + bp + pps_c * slots - Sc - np.maximum(0.0, local - bnp))
            else:
                a, mm = aPc[t], mPc[t]
            arrivals = rep + a + mm
            use_np = np.minimum(arrivals, bnp)
            from_pool = np.minimum(Sc, bp)
            from_arr = np.minimum(arrivals - use_np, bp - from_pool)
            use_p = from_pool + from_arr
            left = arrivals - use_np - from_arr
            top_d = np.minimum(left, want_d)
            Dc = Dc + top_d
            Sc = Sc + (left - top_d - from_pool)
            b_np, b_p = bnp - use_np, bp - use_p
            after_last = (inst[lastbin - 1] - fails[lastbin - 1]) + (inst[lastbin] - fails[lastbin])
            new_inst[starts] = 0.0
            new_inst[firstbin] = (use_d + use_np + use_p).ravel()
            new_inst[lastbin] = after_last
            inst = new_inst
            a_out[C_], m_out[C_] = a, mm
            isum = np.add.reduceat(inst, starts).reshape(Pc, N)
            can[C_] = np.minimum(share_c * ntc, floor_(isum / n_c, C_))
        _tick("cohort")
        # slots: the tools each slot can keep running
        up = coef * nt[sl_gv] if len(SL) else np.zeros((0, N))
        for sidx, pidx in lay_c:
            up[sidx] = up[sidx] + can[C_[pidx]]
        u_pre = nt.copy()
        if gv_coh:
            u_pre[gv_coh] = np.minimum(nt[gv_coh], minreduce(up[coh_sl_by], seg_coh))
        if flo:
            ntf = nt[pgv[F_]]
            wanted = share_f * u_pre[pgv[F_]]
            lt = t - om_f
            rep = rPf[t] * np.where(lt >= 0, fh_f.ravel()[np.maximum(lt, 0) * (len(flo) * N) + cell_f], f0f)
            if policy:
                full_use = n_f * wanted * rate_f
                a = domPf[t] * np.maximum(0.0, full_use * util[pg[F_]] - rep)
                mm = np.maximum(0.0, full_use + pps_f * n_f * share_f * ntf - Sf - rep - a)
            else:
                a, mm = aPf[t], mPf[t]
            Sf = Sf + (rep + a + mm)
            supplied = Sf / (n_f * rate_f)
            a_out[F_], m_out[F_] = a, mm
            can[F_] = np.minimum(wanted, floor_(supplied, F_))
            for sidx, pidx in lay_f:
                up[sidx] = up[sidx] + can[F_[pidx]]
        U = u_pre.copy()
        if gv_all:
            U[gv_all] = np.minimum(u_pre[gv_all], minreduce(up, seg_all))
        U_parts = U
        if ufl_on:  # litho_uptime_floor record (china.simulate; QV): the record's floor; wear reads U_parts
            U_parts = U.copy()
            U[2 * lgi] = np.where(t < ufl_end, np.maximum(U[2 * lgi], ufl_v * NW[lgi]), U[2 * lgi])
        UW, UD = U[0::2], U[1::2]
        if full:
            oU[t, 0], oU[t, 1], oN[t, 0], oN[t, 1] = UW, UD, NW, ND
            for gv in gv_all:
                if gv % 2 == 0:
                    gname = GN[gv // 2]
                    sl_ix = [sli[gv, s] for s in gv_slots[gv]]
                    short = nt[gv] - U[gv] > 1.0 + EPS
                    lab = np.array(gv_slots[gv], dtype=object)[np.argmin(up[sl_ix], axis=0)]
                    limit[gname][t] = np.where(short, lab, "")
        _tick("slots+flow")
        # fleet_split: the AI subfleet's running tools after reallocation
        UAD = allocate(t, UW, UD, NW, up) if split_on else UD
        litho_raw = (UW[lgi] * tauW[lgi] * fadeT[t, lgi] + UAD[lgi] * tauD[lgi]) * gainT[t, lgi]
        o["litho_raw"][t] = litho_raw
        need = (litho_raw if policy else b_litho_need[:, t]) if by_need else None
        if gain_split:  # chip_gain_form factors: the logic path
            lgain = lg_arr[:, t]
        else:
            lgain = chip_gain[:, t] ** s_y if hbm_logic else None
        cap, chips, chip_rate, util, down = chain_output(UW, UAD, NW, ND, t, need, mem, lgain, hcap)
        if keep_hbm:
            o_hch[t] = chips[hbm_i]
        out_l = chip_rate  # china.simulate: chip_growth_hbm logic, the output in grown logic units
        if hbm_logic:
            chip_rate = out_l / lgain
        if mem is not None:
            mem["stock"] = np.maximum(0.0, mem["stock"] + (mem["flow"][:, t] - mem["drawn"]) * dt)
            o["mem_drawn"][t], o["mem_fitted"][t] = mem["drawn"], mem["fitted"]
            OUT[jit.O_MCOUNT][t] = mem["counted"]  # D-PILZ-BANDWIDTH-01, output only
            if hbm_logic:  # china.simulate (FX13, AR13 F5): the fitted memory in chip_rate's units
                o["mem_fitted"][t] = mem["fitted"] / lgain
                OUT[jit.O_MCOUNT][t] = mem["counted"] / lgain
        wl = cap[logic_i[0]]
        for i in logic_i[1:]:
            wl = np.minimum(wl, cap[i])
        o["W_L"][t] = wl
        if hbm_i:
            hm = cap[hbm_i[0]]
            for i in hbm_i[1:]:
                hm = np.minimum(hm, cap[i])
            o["H"][t] = hm * y_H
        else:
            o["H"][t] = np.nan * y_H
        o["eta"][t] = eta0 * (1 - gamma * down)
        if rental:
            if ro is not None:  # china.simulate's rented_runoff (china._runoff_read)
                o["rented"][t] = _runoff_read_b(
                    t,
                    rent,
                    pre_b,
                    pre_a,
                    ro,
                    rule_step,
                    ro_rb,
                    ro_ms,
                    policy,
                    b_rented[:, t] if not policy else None,
                    rent_cutT[t],
                    PB if rent.ndim == 2 else None,
                )
            elif policy:
                hit = rule_on & (rule_step == t)
                if np.any(hit):
                    fac = np.where(hit, 1 - rule_reach, 1.0)
                    rent = rent * (fac[:, None] if rent.ndim == 2 else fac)
                o["rented"][t] = PB.sum(rent) if rent.ndim == 2 else rent
            else:
                o["rented"][t] = b_rented[:, t] * (1 - rent_cutT[t])
            n_z = n_z + o["rented"][t]
        if stretch is not None:  # china.simulate: scarce_life_held (D-RS-FIX2-03a), the excess leaves the stretch's chips first
            over = n_z - bN_Z[:, t]
            if np.any(over > 0):
                rem, removed = np.where(over > 0, over, 0.0), np.zeros(N)
                for c in range(1, PB.W):  # youngest first (column 0 is the padding's zero); none once the excess is gone
                    take = np.where(rem > 0, np.minimum(stretch[:, c], rem), 0.0)
                    stretch[:, c], by_age[:, c] = stretch[:, c] - take, by_age[:, c] - take
                    rem, removed = rem - take, removed + take
                n_z = n_z - removed
                if HELD_LOG is not None:
                    HELD_LOG.append(int(np.count_nonzero(removed > 0)))
        if resp is not None:  # china.simulate: response_cap held (FX16), the excess over the baseline leaves the response's chips
            over = n_z - bN_Z[:, t]
            if np.any(over > 0):
                rem, removed = np.where(over > 0, over, 0.0), np.zeros(N)
                if by_age is None:
                    take = np.minimum(resp, rem)
                    resp, removed = resp - take, removed + take
                else:
                    for c in range(1, PB.W):  # youngest first (column 0 is the padding's zero)
                        take = np.minimum(resp[:, c], rem)
                        resp[:, c], by_age[:, c] = resp[:, c] - take, by_age[:, c] - take
                        rem, removed = rem - take, removed + take
                n_z = n_z - removed
        if old is not None and not policy:
            osum = PO.sum(old)
            kept = np.minimum(keep_share * np.maximum(0.0, bN_Z[:, t] - n_z), osum)
        else:
            kept = np.zeros(N)
        o["N_Z"][t], o["chip_rate"][t] = n_z + kept, chip_rate
        if rental:
            n_z = n_z - o["rented"][t]
        if old is not None:
            with np.errstate(divide="ignore", invalid="ignore"):
                kept_share[t] = np.where(kept > 0, kept / (PO.sum(old) if policy else osum), 0.0)
        o["litho_need"][t] = litho_raw * util[lgi]
        bind_i[t] = np.argmin(chips, axis=0)
        if full:
            o_util[t], o_chips[t] = util, chips
        elif keep_ut or t == 0:
            o_util[t] = util

        _tick("alloc+chain+stock")
        # wear follows throughput (model.fleet_wear by_group: each fab group's share at its own utilisation, D-RS-B4W-01)
        uin = util
        if bu_cal:  # model.bu_calib reported (D-RS-BU-01): the AI side's (and shared's) wear at min(1, k x util)
            uin = np.minimum(1.0, (_bu_k(util, cal_g, ustar) if policy else kG[t]) * util)
        rr = R["raw_rest"][t] if split_on else None
        if ufl_on and split_on and wear_bg and not policy:
            # litho_uptime_floor record, D-RS-FLT-03 fix (1) (china.simulate's wear step): the rest's wear reads the litho group's rest
            # throughput from the unfloored count; out["rest"] and the AI chain keep the floored count
            rr = rr.copy()
            rr[lgi] = np.where(t < ufl_end, rr[lgi] - (UW[lgi] - U_parts[2 * lgi]) * tauW[lgi] * brickT[t][lgi] * svcR[t][lgi] * gainT[t][lgi], rr[lgi])
        uw = (
            (
                _wear_consistent(uin, bU[t], rr, baseR["raw_rest"][t], spS["s"][t], R["moved"][t], chain_g, wear_room, wear_cap)
                if wear_cons
                else (_wear_balanced if wear_bal else _wear_anchored if wear_anch else _wear_util)(
                    uin, bU[t], rr, baseR["raw_rest"][t], spS["s"][t], R["moved"][t], chain_g
                )
            )
            if wear_bg and not policy
            else uin
        )
        if full:
            o_wear[t] = uw
        upP = up[p_sl]
        Ugv = U_parts[pgv]
        with np.errstate(divide="ignore", invalid="ignore"):
            running = np.where(upP > 0, can * Ugv / upP, 0.0)
            if Pc:
                expo = uw[pg[C_]] * np.where(upP[C_] > 0, np.minimum(1.0, Ugv[C_] / upP[C_]), 0.0)
        if flo:
            ff = np.minimum(Sf, n_f * running[F_] * rate_f * uw[pg[F_]])
            Sf = Sf - ff
            fh_f[t] = ff
        if full or policy:
            if full:
                installed = np.zeros((Pn, N))
                if flo:
                    installed[F_] = n_f * can[F_]
                if Pc:
                    installed[C_] = isum
                Sall, Dall = np.zeros((Pn, N)), np.zeros((Pn, N))
                if flo:
                    Sall[F_] = Sf
                if Pc:
                    Sall[C_], Dall[C_] = Sc, Dc
                o_parts["installed"][t], o_parts["slots"][t] = installed, nshare_p * nt[pgv]
                o_parts["S"][t] = Sall + Dall
                o_parts["Q"][t] = installed + Sall + Dall
                o_parts["a"][t], o_parts["m"][t] = a_out, m_out
            if policy:
                exog_a[t], exog_m0[t] = a_out, m_out

        _tick("wear")
        # non-fab compute
        if imports:
            inflow = import_share * (chip_rate if policy else b_chip_rate[:, t])
            if absolute:
                start = o["chip_rate"][0] if policy else b_chip_rate[:, 0]
                inflow = import_share * start * (1 + growth_imp) ** (t * dt)
        else:
            inflow = np.zeros(N)
        leased = n1(rent_share) * inflow if _arr(rent_share) else rent_share * inflow
        inflow = inflow - leased
        if m.get("import_cut", False):
            inflow = inflow * (1 - chips_cut[:, t])
        inflow_in, leased_in = inflow, leased
        if components:
            start = o["chip_rate"][0] if policy else b_chip_rate[:, 0]
            if dr is not None:  # china.simulate: demand_response on, the streams answer the lagged shortfall
                tl = t - dr["lag"]
                tlc = np.maximum(tl, 0)
                s_ = np.where(tl >= 0, np.maximum(0.0, 1.0 - o["made"][tlc, ar_N] / np.maximum(base["made"][ar_N, tlc], EPS)), 0.0)
                on = dr["sw"] & (dr["u"] < dr["fp"] + dr["kappa"] * s_)
                if dr["latch"]:  # licensed_lift latch (FX13, AR13 F4): once lifted, lifted for the rest of the run
                    on = on | dr["lifted"]
                    dr["lifted"] = on
                # china.simulate (FX11): the response never over-restores the stock; licensed first, then smuggled, within the shortfall
                gap = np.maximum(0.0, bN_Z[:, t] - o["N_Z"][t])
                x_l = streamsT["licensed"][t]
                if dr["rcap"]:  # licensed_cap all (FX11): the ration flow within what the cap leaves
                    x_l = np.where(dr["sw"], np.minimum(x_l, np.maximum(dr["cap"][:, t] - dr["cum"], 0.0) / dt), x_l)
                lic_t = np.where(on, np.maximum(x_l, np.minimum(dr["alt"][:, t], np.maximum(dr["cap"][:, t] - dr["cum"], 0.0) / dt)), x_l)
                d_l = wn["licensed"] * start * (1 - reach_nf["licensed"][t]) * dt
                with np.errstate(divide="ignore", invalid="ignore"):
                    lim = np.where(d_l > 0, gap / np.where(d_l > 0, d_l, 1.0), np.inf)
                lic_t = np.where(lic_t - x_l > lim, x_l + lim, lic_t)
                gap = np.where(dr["sw"], np.maximum(0.0, gap - d_l * (lic_t - x_l)), gap)
                added = np.where(dr["sw"], d_l * (lic_t - x_l), 0.0)  # response_cap held (FX16): the response's chips this step
                streamsT["licensed"][t] = lic_t
                dr["cum"] = np.where(dr["sw"], dr["cum"] + lic_t * dt, dr["cum"])
                x_s = streamsT["smuggled"][t]
                d_s = wn["smuggled"] * start * (1 - reach_nf["smuggled"][t]) * dt
                with np.errstate(divide="ignore", invalid="ignore"):
                    lim = np.where(d_s > 0, gap / np.where(d_s > 0, d_s, 1.0), np.inf)
                    if dr["repl"]:  # smuggled_response replace (china.simulate, D-PILZ-MERGE-SMUGGLING-03): at most the lagged lost output
                        lost = np.where(tl >= 0, w_made * (base["made"][ar_N, tlc] - o["made"][tlc, ar_N]) * dt, 0.0)
                        room = np.maximum(0.0, lost - added)
                        lim = np.where(d_s > 0, np.minimum(lim, room / np.where(d_s > 0, d_s, 1.0)), lim)
                s_new = np.where(x_s * dr["e_s"] * s_ > lim, x_s + lim, x_s * (1 + dr["e_s"] * s_))
                added = added + d_s * (s_new - x_s)  # (x_s is a view of the row written next)
                streamsT["smuggled"][t] = s_new
            for k in nf:
                nonfab_o[k][t] = streamsT[k][t] * start * (1 - reach_nf[k][t])
            leased = streamsT["rented"][t] * start
            inflow = 0
            inflow_in = 0
            for k in nf:
                if k != "rented":
                    inflow = inflow + nonfab_o[k][t]
            for k in nf:
                if k != "rented":
                    inflow_in = inflow_in + wn[k] * nonfab_o[k][t]
            leased_in = wn["rented"] * leased
        o["inflow"][t] = inflow + leased * (1 - rent_cutT[t])
        made = chip_rate * chip_gain[:, t]
        if hbm_logic:  # china.simulate: the output in grown logic units x gain^(1 - s)
            if gain_split:  # chip_gain_form factors: the design path
                made = out_l * dg_arr[:, t]
            else:
                made = out_l * chip_gain[:, t] ** (1 - s_y)
        if slip_mode != "none":
            made = chip_rate * _chip_grown(p_slip, cfg, grid, t * dt - slip)
            if slip_mode == "tools":
                loss = slip_cut[:, t]
            else:
                loss = started[:, t] * np.maximum(0.0, 1.0 - o["litho_raw"][t] / np.maximum(b_litho_need[:, t], EPS))
            slip = slip + tool_share * np.minimum(1.0, loss) * dt
            o["slip"][t] = slip
        made = made * pkg_m[:, t]  # pkg_penalty (china.simulate): x 1 under none
        o["made"][t] = made
        entered[t] = made_in = w_made * made
        if fu:
            if components:
                extra_s = 0
                for k in nf:
                    if k != "rented":
                        extra_s = extra_s + (1 - wn[k]) * nonfab_o[k][t]
                extra_s = extra_s + (1 - wn["rented"]) * leased
            else:
                extra_s = 0.0
            scattered_in[t] = (1 - w_made) * made + extra_s
        if drain_on:
            rent = rent * (drain_n[:, None] if np.ndim(rent) == 2 else drain_n)
            if ro is not None and by_age is None:
                pre_b, pre_a = pre_b * drain_n, pre_a * drain_n
        if resp is not None:
            add_in = np.minimum(added, (made_in + inflow_in) * dt)
        if by_age is None:
            if resp is not None:
                resp = rho_dt * resp + add_in
            n_z = rho_dt * n_z + (made_in + inflow_in) * dt
            if ro is not None:  # china.simulate (rented_runoff): what enters after a rule's step joins no pre-rule part
                pre_b = np.where(t < rule_step, rho_dt * pre_b + leased_in * dt, rho_dt * pre_b)
                pre_a = np.where(t < ro_ms[0], rho_dt * pre_a + leased_in * dt, rho_dt * pre_a) if ro_ms is not None else rho_dt * pre_a + leased_in * dt
            rent = rho_dt * rent + leased_in * dt
        elif retire == "split":
            if policy:
                s_t = np.zeros(N)
            else:
                with np.errstate(divide="ignore", invalid="ignore"):
                    s_t = np.where((lam_s == 0) | (bN_Z[:, t] <= 0), 0.0, np.maximum(0.0, 1.0 - o["N_Z"][t] / bN_Z[:, t]))
            scarce = np.flatnonzero(s_t > 0)
            if scarce.size:
                f_t = surv0.copy()
                f_t[scarce] = survival(econ[scarce] * (1 + lam_s[scarce] * s_t[scarce]), scarce)
            else:
                f_t = surv0
            surv_hist[t] = f_t
            if stretch is not None:  # china.simulate: scarce_life_held, what only the stretch keeps joins its cohort
                other = by_age - stretch - resp if resp is not None else by_age - stretch
                stretch = PB.shift(stretch * f_t + other * (f_t - surv0), 0.0)
            by_age = PB.shift(by_age * f_t, (made_in + inflow_in) * dt)
            n_z = PB.sum(by_age)
            if resp is not None:
                resp = PB.shift(resp * f_t, add_in)
            if rental:
                rent = PB.shift(rent * surv0, leased_in * dt)
        else:
            if old is not None:
                lastv = by_age[np.arange(N), life]
                old_new = PO.shift(old, lastv)
                old = np.where((PO.n > 0)[:, None], old_new, old)
            by_age = PB.shift(by_age, (made_in + inflow_in) * dt)
            n_z = PB.sum(by_age)
            if resp is not None:
                resp = PB.shift(resp, add_in)
            if rental:
                rent = PB.shift(rent, leased_in * dt)
        _tick("nonfab+retire")
        # new tools arrive with their parts installed
        newW, newD = MT[t] * dt, AqT[t] * dt
        NW = NW + newW
        ND = ND + newD
        if Pc:
            newv = np.where((pgv[C_] % 2 == 0)[:, None], newW[pg[C_]], newD[pg[C_]])
            inst[firstbin] += (nshare_c * newv).ravel()

    _tick("arrivals")
    # after the run (the loop's big arrays let go first)
    bufs = inst = new_inst = fails = rP = rPc = rPf = aP = mP = aPc = mPc = aPf = mPf = fh_c = fh_f = MT = AqT = fadeT = None  # noqa: F841
    TT = lambda x: np.ascontiguousarray(x.T)
    out = {k: byNT(v) for k, v in o.items()}
    out["rate0"] = rate0  # FIX-102: the baseline's t=0 output, the starting stock's scale (a scenario reads it)
    out["mem_counted"] = byNT(OUT[jit.O_MCOUNT])  # D-PILZ-BANDWIDTH-01: the non-HBM chips' counted compute (china.simulate's mem_counted)
    out["nonfab"] = {k: byNT(v) for k, v in nonfab_o.items()}
    names = [s["name"] for s in PU]
    exo = (lambda x, j: x[j]) if use_jit else (lambda x, j: TT(x[:, j]))
    out["exog"] = (
        {"m0": {nm: exo(exog_m0, j) for j, nm in enumerate(names)}, "a": {nm: exo(exog_a, j) for j, nm in enumerate(names)}} if policy else base["exog"]
    )
    out["bind"] = np.array(GN)[byNT(bind_i)]
    if keep_hbm:  # alt_tier_tsv on: the baseline's chips by HBM group, for its scenarios (china.simulate reads out["chips"])
        out["chips_hbm"] = {GN[i]: (o_hch[k] if use_jit else TT(o_hch[:, k])) for k, i in enumerate(hbm_i)}
    out["util0"] = o_util[0].T.copy()
    if keep_ut:
        if wear_anch or (bu_cal and not wear_bg):  # model.fleet_wear anchored (D-RS-B4A-02), bu_calib under shared: draw-first
            out["util_steps"] = np.ascontiguousarray(o_util.transpose(2, 0, 1))
        else:
            out["util_T"] = (
                o_util  # model.fleet_wear by_group (D-RS-B4W-01): (T, G, N), read by the baseline's scenarios   # (draw, group): each group's utilisation at t=0 with the memory tiers (idle_pool reads the baseline's)
            )
    if usm:  # china.simulate's _us_migrate (D-RS-USS-01): after the loop (numpy or kernel path, one code), before NZ is read
        _us_migrate_b(
            out,
            p,
            m,
            grid,
            N,
            T,
            rented_nr,
            rent_init,
            wn["rented"],
            retire,
            drain_n if drain_on else 1.0,
            surv0 if retire == "split" else None,
            PB if by_age is not None else None,
            rho_dt,
            rule_step,
        )
    elif usm_key:
        us_migration.rows(p, m)
        out["rented_us"] = np.zeros((N, T))
    NZ = out["N_Z"]
    if split_on:
        realloc = {k: {g: v[i] if use_jit else TT(v[:, i]) for i, g in enumerate(GN)} for k, v in R.items()}
        out["realloc"] = realloc if full else {k: realloc[k] for k in ("raw_ai", "raw_rest", "short", "moved", "near_used")}
        ref = realloc if policy else base["realloc"]
        room = 1 + p["fleet.rest.headroom"] if m.get("rest_headroom") else 1.0
        for nm, key in (("rest", "raw_rest"), ("rest_even", "raw_rest_even")):
            x = np.min([realloc[key][g] / np.maximum(ref["raw_rest"][g], EPS) for g in GN if groups[g]["chain"] == "logic"], axis=0)
            out[nm] = np.minimum(1.0, room * x) if m.get("rest_headroom") else x
        if wear_bal and not policy:  # D-RS-B4A-03a: the rest's output from the baseline balance, the same R its wear reads
            for nm, key in (("rest", "raw_rest"), ("rest_even", "raw_rest_even")):
                out[nm], Rc = _rest_balanced(realloc[key], base["realloc"]["raw_rest"], bU, chain_g)
                if nm == "rest":
                    out["rest_R_logic"], out["rest_R_hbm"] = Rc[0], Rc.get(1, Rc[0])
        out["fade"] = groups[lg]["svc"]
    if m.get("debug_licensed_flow", False):  # D-RS-FILL237-01a/01d: a test hook, off in every config; nothing reads it
        out["licensed_flow"], out["licensed_cap"], out["licensed_precap"] = lic_dbg if lic_dbg is not None else (None, None, None)
        out["licensed_eased"] = np.array(np.broadcast_to(eased, (N, T)))
        if components:  # the licensed stream as realized after the demand-response step loop (numba: the kernel's stream array)
            out["licensed_realized"] = np.array(streams_k[list(nf).index("licensed")]) if use_jit else np.array(np.asarray(streamsT["licensed"]).T)
    out["licensed_fill"] = lic_fill if components and m.get("licensed_state", "uniform") != "uniform" else np.zeros(N, bool)
    chip_power = NZ * p["conv.p_Z"]
    out["P_Z"] = _nt((1 + p["conv.P_Z_margin"]) * chip_power / p["conv.eta_Z0"], N, T) if policy else base["P_Z"]
    if policy and m.get("power_stock"):
        lag_ = np.broadcast_to(np.asarray(_isteps(grid, p["conv.power_lag_q"])), (N, 1))
        out["P_Z"] = (1 + p["conv.P_Z_margin"]) * _shift(chip_power, np.minimum(lag_, T), chip_power[:, :1], N, T) / p["conv.eta_Z0"]
    by_cohort = m.get("eta_mode", "stock") == "cohort"
    eta = out["eta"]
    if by_cohort:
        eta0c = p["conv.eta_Z0"] * np.ones((N, 1))
        age = np.arange(T)[:, None] - np.arange(T)[None, :] - 1
        worse = byNT(entered) * dt * (eta < eta0c)
        if by_age is None:
            own_w = (
                np.where(
                    age >= 0,
                    (1 - p["conv.rho"])[..., None] ** (dt * np.maximum(age, 0)) if _arr(p["conv.rho"]) else (1 - p["conv.rho"]) ** (dt * np.maximum(age, 0)),
                    0.0,
                )
                * worse[:, None, :]
            )
        elif retire == "split" and use_jit:
            own_w = None  # made draw by draw in eta_need_split
        elif retire == "split":
            # china._cohort_share: of the chips made at step c, the share still there at step t = c + 1 + d
            cs = np.zeros((N, T, T))
            F = np.ones((N, T - 1))
            for d in range(T - 1):  # surv_hist[t, :, 1 + i]: the survival of age bin i over step t
                c = np.arange(T - 1 - d)
                cs[:, c + 1 + d, c] = F
                if d < T - 2:
                    cc = c[: T - 2 - d]
                    nxt = surv_hist[cc + 1 + d, :, d + 1].T if d < surv_hist.shape[2] - 1 else np.zeros((N, T - 2 - d))
                    with np.errstate(invalid="ignore", over="ignore"):
                        F = np.where((d < life)[:, None], F[:, : T - 2 - d] * nxt, 0.0)
            cs *= worse[:, None, :]
            own_w = cs
        else:
            lifec = life[:, None, None]
            own_w = ((age >= 0) & (age < lifec)) * worse[:, None, :]
            osz = PO.n[:, None, None] if old is not None else 0
            own_w = own_w + ((age >= lifec) & (age < lifec + osz)) * byNT(kept_share)[:, :, None] * worse[:, None, :]
        # x = 1 (old_power par): own_w + kept_w, then kept_w and kept_full are zeros (subtracting or adding them changes nothing; they
        # keep their places in the 2T + 1 classes, so each row's pairwise sum is the per-draw one)
        kept_full, zT = np.zeros((N, T)), np.zeros((N, T))
        pZ = n1(p["conv.p_Z"])
        eff = np.concatenate((eta0c, eta, eta), axis=1)  # x = 1 (old_power par): eta0 / 1, eta, eta / 1
        effm = np.maximum(eff, EPS)
        order = np.argsort(-eff, axis=1, kind="stable")
        eff_o = np.maximum(np.take_along_axis(eff, order, axis=1), EPS)
        e0 = np.ascontiguousarray(eta0c[:, 0])
        PZ = out["P_Z"]
        if use_jit:
            full_c, need, tail = np.empty((N, T)), np.empty((N, T)), np.empty((N, T))
            if own_w is None:
                jit.eta_need_split(surv_hist, PB.W, life, np.ascontiguousarray(worse), NZ, pZ, e0, effm, order, eff_o, _cw(PZ), full_c, need, tail)
            else:
                jit.eta_need(np.ascontiguousarray(own_w), NZ, pZ, e0, effm, order, eff_o, _cw(PZ), full_c, need, tail)
        else:
            full_c = np.maximum(0.0, NZ - kept_full - own_w.sum(axis=2) - zT) * pZ[:, None]
            need = np.zeros((N, T))
            tail = np.zeros((N, T))
        for t in range(T if not use_jit else 0):
            rest_t = np.concatenate((kept_full[:, t : t + 1], own_w[:, t, :], zT), axis=1) * pZ[:, None]
            need[:, t] = full_c[:, t] / e0 + (rest_t / effm).sum(axis=1)
            cond = (PZ[:, t] < need[:, t]) & (PZ[:, t] * e0 > full_c[:, t])
            rows = np.flatnonzero(cond)
            if rows.size:  # china._best_first; np.interp row by row (numpy's own interpolation: it rounds through an FMA here)
                cc = np.take_along_axis(rest_t[rows], order[rows], axis=1)
                nd = cc / eff_o[rows]
                xp = np.concatenate((np.zeros((rows.size, 1)), np.cumsum(nd, axis=1)), axis=1)
                fp = np.concatenate((np.zeros((rows.size, 1)), np.cumsum(cc, axis=1)), axis=1)
                xv = PZ[rows, t] - full_c[rows, t] / e0[rows]
                tail[rows, t] = [float(np.interp(xv[k], xp[k], fp[k])) for k in range(rows.size)]
        out["power_bound"] = PZ < need
        out["C"] = np.where(out["power_bound"], np.minimum(PZ * e0[:, None], full_c + tail), chip_power)
        _tick("post: eta cohort")
    else:
        out["C"] = np.minimum(chip_power, out["P_Z"] * eta)
        out["power_bound"] = out["P_Z"] * eta < chip_power
    spare = None
    if fu:
        left = _max(0.0, n_all + idc + cs0 - n0) * o0c
        if by_age is None:
            x = n1(left)
            cs_ = np.zeros((T, N))
            for t in range(T):
                cs_[t] = x
                x = rho_dt * x + byNT(scattered_in)[:, t] * dt
            C_sc = TT(cs_) * p["conv.p_Z"]
        else:
            surv = surv0 if retire == "split" else np.where(PB.valid, 1.0, 0.0)
            x = left * profile
            cs_ = np.zeros((T, N))
            for t in range(T):
                cs_[t] = PB.sum(x)
                x = PB.shift(x * surv, byNT(scattered_in)[:, t] * dt)
            C_sc = TT(cs_) * p["conv.p_Z"]
        if full:
            out["C_scattered"] = C_sc
        spare = p["conv.scattered_usable"] * (1 - p["conv.use_share_scattered"]) * C_sc
    if m.get("used_compute", False):
        pre = "conv.fu." if fu else "conv."
        use = p[f"{pre}use_share"]
        if m.get("use_trend"):
            use = _ramp(grid.year, grid.year[0], p["conv.use_share_end_yr"], use, _max(use, p[f"{pre}use_share_end"]))
        c0 = out["C"] if policy else base["C"]
        out["C_used"] = _used(out["C"], c0, use, p[f"{pre}idle_usable"], spare, N, T)
        flat = p[f"{pre}use_share"]
        rising = _ramp(grid.year, grid.year[0], p["conv.use_share_end_yr"], flat, _max(flat, p[f"{pre}use_share_end"]))
        for nm, share in (("C_used_flat", flat), ("C_used_trend", rising)):
            out[nm] = _used(out["C"], c0, share, p[f"{pre}idle_usable"], spare, N, T)
    _tick("post: rest")
    if full:
        out["U"] = {g: {"W": TT(oU[:, 0, i]), "D": TT(oU[:, 1, i])} for i, g in enumerate(GN)}
        out["N"] = {g: {"W": TT(oN[:, 0, i]), "D": TT(oN[:, 1, i])} for i, g in enumerate(GN)}
        out["util"] = {g: TT(o_util[:, i]) for i, g in enumerate(GN)}
        out["wear_util"] = {g: TT(o_wear[:, i]) for i, g in enumerate(GN)}
        if split_on:  # the AI subfleet's share s by group and step, which the wear blend reads (the identity test's input)
            out["split_s"] = {g: spS["s"][i] if use_jit else TT(spS["s"][:, i]) for i, g in enumerate(GN)}
        out["chips"] = {g: TT(o_chips[:, i]) for i, g in enumerate(GN)}
        out["limit"] = {g: TT(v).astype(str) for g, v in limit.items()}
        for k, v in o_parts.items():
            out[k] = {nm: TT(v[:, j]) for j, nm in enumerate(names)}
        out["A"] = {g: groups[g]["A"] for g in GN}
    return out


def _used(c, c0, use, usable, spare, N, T):
    """core.used per draw."""
    if spare is None:
        u = _nt(use, N, T)
        allone = np.all(u >= 1, axis=1, keepdims=True)
        have = (use + usable * (1 - use)) * c
        return np.where(allone, c, np.minimum(use * c0, have))
    have = (use + usable * (1 - use)) * c
    return np.minimum(use * c0, have + spare)


# --- the configurations the canonical run uses ------------------------------------------------------------------------------------


def canonical(cfg):
    """Every China-block configuration and scenario the canonical run uses (python -m model.run, steps p6, p6robust, p6sens):
    [(label, config, uniform, scenarios)], `uniform` when the config reads the uniform draws (model.draws uniform), `scenarios` the
    allied texts run on it (None is the baseline). Configs that differ only in keys china.simulate never reads (the West's) are
    listed once. For the tests and sweeps."""
    from . import phase2
    from .scenarios import variant_cfg

    c6 = dict(cfg, phase2=cfg["phase6"])
    allied = list(phase2.specs(c6)[0])
    head = [a for a, _ in (tuple(x) for x in cfg["phase6"]["report"].get("headline", []))]
    out, seen = [], set()

    def add(label, c, scen):
        key = repr(sorted((k, repr(v)) for k, v in c["model"].items() if not k.startswith("west")))
        if key in seen:
            return
        seen.add(key)
        if scen is allied:  # phase 8b: the certification report's texts are named against the config's own cert_scenario
            scen = list(phase2.specs(c)[0])
        out.append((label, c, c["model"].get("draws") == "uniform", [None] + scen))

    for s in c6["phase2"]["specs"]:
        for b in cfg["robustness"]["bottleneck_modes"]:
            add(f"robustness {s} {b}", variant_cfg(c6, s, b), allied)
    for p_ in cfg["phase6"]["slices"]["p"]:
        for op in cfg["phase6"]["slices"]["smic_op"]:
            c = dict(c6, model=dict(c6["model"], setup_p=p_, smic_op=op))
            add(f"slice p {p_} {op}", c, allied)
            add(f"slice p {p_} {op} stock_all", dict(c, model=dict(c["model"], stock_def="all")), head)
    lead = dict(c6, model=dict(c6["model"], setup_p="central", smic_op="defect"))
    for step in cfg["phase6"]["chain"]:
        add(f"chain {step}", variant_cfg(lead, step), allied)
    for v in ("bis_r_direct", "bis_r_component", "bis_r_slow", "bis_r_modify", "reach_increment_all"):  # phase 8b (model/reach.py)
        add(f"bis {v}", variant_cfg(lead, v), allied)
    for v in ("fix046_old",):  # phase 8b (FIX-046): the pipeline's t=0 backlog on top of N_W0, the rule before; with every import lagged
        add(f"fix {v}", variant_cfg(lead, v), allied)
        add(f"fix {v} import_qual_all", variant_cfg(variant_cfg(lead, v), "import_qual_all"), allied)
    add("sensitivity", c6, allied)
    # Phase 8b (block CERT): the certification switch with the allies on different scenarios and the rest of the allies apart from NL
    # (the five scenarios themselves are the robustness specs cert_* and the cert_report's allied texts above), and the KR and SG
    # imposed-extra rows (model.kr_sg_imposed jp_copy) under the default and under phase 8's rule, where the late window reads them
    for label, m in (
        ("cert NL C-A, JP C-B-partial, rest C-B-slow", {"cert_scenario": {"NL": "C-A", "JP": "C-B-partial", "rest": "C-B-slow"}}),
        ("cert NL C-B-fast, JP C-none, rest C-A", {"cert_scenario": {"NL": "C-B-fast", "JP": "C-none", "rest": "C-A"}}),
        ("kr_sg_imposed jp_copy", {"kr_sg_imposed": "jp_copy"}),
        ("kr_sg_imposed jp_copy legacy", {"kr_sg_imposed": "jp_copy", "cert_scenario": "legacy"}),
    ):
        add(label, dict(lead, model=dict(lead["model"], **m)), allied)
    return out
