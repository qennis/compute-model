"""The batch twin of phase2's delay layer: series, run_pairs, lag, lag_approx and west_stage on N draws at once,
and the plumbing that runs phase2.ensemble, robustness, morris, sobol, attribution and
japan_thresholds on blocks of draws.

Every function here computes what its phase2 namesake computes on each draw: draw i of a batch result equals the per-draw result on
draw i, bit for bit (the same formulas on the same operands; numpy's elementwise ops give the same IEEE results on arrays as on
scalars, and a sum along the last axis of a C-contiguous array is the same pairwise sum as on the 1-D row). tests/test_batch_series.py
checks it.

The China and West blocks are run through one point each (_china, _west): the batch twins (model/bchina.py, model/bwest.py) where they
exist and support the configuration (`supports(cfg, c)`), otherwise the stand-ins below, which run the per-draw block draw by draw and
stack the results (and say so on stderr, once per configuration). `cache` (a dict the caller keeps across variants, or None) is passed
to those two points and nowhere else: the place to share runs between variants.

MATCH_BATCH=0 in the environment makes phase2 use its per-draw path (the reference, for comparison runs); the default is this layer.

The pools (bmap here, p6out.write): MATCH_WORKERS in the environment (the Snakefile sets it from a rule's {threads}) sets their size
before the config's morris.workers, so a job uses the cores it declares; the config, and so the run id and the run's config.yaml, stay
as they are. Results do not depend on the size: blocks() only cuts the draws into contiguous blocks, each draw's result is the
per-draw result whatever block it is in (above), pool.map returns the blocks in order and they are concatenated in order; robustness
tasks are one spec each on every draw, whatever the size. The workers start from a forkserver that has imported the model once
(pool(); MATCH_FORKSERVER=0 for the platform's default start method, spawn on macOS): the same functions on the same arguments.
"""

from __future__ import annotations

import importlib
import importlib.util
import math
import os
import sys
from collections import OrderedDict
from contextlib import contextmanager
from multiprocessing import Pool
from typing import Any

import numpy as np
import pandas as pd

from . import china, west
from .batch import draw, size, stack, values_batch
from .core import values

CAP_Q = 80.0  # phase2.CAP_Q
MEASURES = ("installed", "used_trend", "used_flat")
HEAD = "installed"


def enabled() -> bool:
    """Whether phase2 runs on this layer (MATCH_BATCH unset or anything but 0)."""
    return os.environ.get("MATCH_BATCH", "1") != "0"


# --- the blocks: batch twins where they exist, the per-draw blocks draw by draw where not -------------------------------

_MODULES: dict[str, Any] = {}
_WARNED: set = set()


def _module(name):
    """model.bchina / model.bwest if present (imported lazily, so a branch without them runs on the stand-ins), else None."""
    if name not in _MODULES:
        full = f"{__package__}.{name}"
        _MODULES[name] = importlib.import_module(full) if importlib.util.find_spec(full) is not None else None
    return _MODULES[name]


def _warn(kind, cfg, c):
    """Say on stderr, once per process for a missing twin and once per configuration for an unsupported one, that a block runs per draw."""
    m = _module({"China": "bchina", "West": "bwest"}[kind])
    key = (kind,) if m is None else (kind, repr(sorted((cfg.get("model") or {}).items())), repr(c))
    if key not in _WARNED:
        _WARNED.add(key)
        why = "no batch twin on this branch" if m is None else f"the batch twin does not support this configuration (cut {c!r})"
        print(f"bseries: FALLBACK to the per-draw {kind} block, draw by draw: {why}", file=sys.stderr)


def draw_of(out, i):
    """Draw i of a batch block output, as the per-draw block gives it: the per-draw run itself where the output came from a stand-in
    (or was recomputed for one), else the output unstacked."""
    if out is None:
        return None
    if isinstance(out, dict) and "_runs" in out:
        return out["_runs"][i]
    if isinstance(out, dict):
        return {k: draw_of(v, i) for k, v in out.items()}
    if isinstance(out, np.ndarray) and out.ndim >= 1:
        x = out[i]
        if isinstance(x, np.ndarray) and x.dtype.kind == "U":
            return [str(s) for s in x]
        return x
    return out


def _stack(runs):
    """batch.stack, lenient: a dict key some draws lack, or a leaf whose shape differs across draws, is left out (the stand-in keeps
    the per-draw runs themselves for anything that reads them)."""
    first = runs[0]
    if isinstance(first, dict):
        out = {}
        for k in first:
            if all(isinstance(r, dict) and k in r for r in runs):
                try:
                    out[k] = _stack([r[k] for r in runs])
                except (ValueError, TypeError):
                    pass
        return out
    return stack(runs)


def _stand_in(block, P, cfg, grid, c, base):
    runs = [block.simulate(draw(P, i), cfg, grid, c, draw_of(base, i)) for i in range(size(P))]
    out = _stack(runs)
    out["_runs"] = runs
    return out


def _per_draw_base(block, P, cfg, grid, base):
    """A baseline the per-draw block can read: the stand-in's own runs, or (a batch twin's baseline) the per-draw baselines run again."""
    if base is None or "_runs" in base:
        return base
    base["_runs"] = [block.simulate(draw(P, i), cfg, grid) for i in range(size(P))]
    return base


def stand_in_china(P, cfg, grid, c_A=None, base=None):
    """china.simulate on every draw of P, stacked (the batch interface of bchina.simulate)."""
    return _stand_in(china, P, cfg, grid, c_A, base)


def stand_in_west(P, cfg, grid, c_Z=None, base=None):
    """west.simulate on every draw of P, stacked (the batch interface of bwest.simulate)."""
    return _stand_in(west, P, cfg, grid, c_Z, base)


def _china(P, cfg, grid, c_A=None, base=None, cache=None):
    """The one point where a China block run is made (cache: the caller's dict for sharing runs across variants; unused here).
    The batch twin where it supports the configuration and the baseline is its own (not a stand-in's), else the stand-in."""
    m = _module("bchina")
    if m is not None and (base is None or "_runs" not in base) and m.supports(cfg, c_A):
        return m.simulate(P, cfg, grid, c_A, base)
    _warn("China", cfg, c_A)
    return stand_in_china(P, cfg, grid, c_A, _per_draw_base(china, P, cfg, grid, base))


def _west(P, cfg, grid, c_Z=None, base=None, cache=None):
    """The one point where a West block run is made (cache as in _china)."""
    m = _module("bwest")
    if m is not None and (base is None or "_runs" not in base) and m.supports(cfg, c_Z):
        return m.simulate(P, cfg, grid, c_Z, base)
    _warn("West", cfg, c_Z)
    return stand_in_west(P, cfg, grid, c_Z, _per_draw_base(west, P, cfg, grid, base))


# --- helpers ---------------------------------------------------------------------------------------


def _pymax(*xs):
    """Python's max(a, b, ...) elementwise: the first item unless a later one is strictly greater (NaN never replaces, and is kept
    when first), as builtins.max does on floats."""
    m = xs[0]
    for x in xs[1:]:
        m = np.where(x > m, x, m)
    return m


def _where(c, a, b):
    """`a if c else b`, elementwise when c is an array."""
    if np.ndim(c) == 0:
        return a if c else b
    return np.where(c, a, b)


def _lt(a, b, n):
    """bool(a < b) for every draw, as an (n,) bool array."""
    return np.broadcast_to(np.asarray(np.less(a, b), dtype=bool), (n,)).copy()


_DERIVED: OrderedDict = OrderedDict()


def derived(P, cfg):
    """core.derived on a batch parameter set (the same rows, chosen draw by draw). Memoized on P's identity, the identities of its
    values and the four settings it reads, so the calls on one P under configs that differ elsewhere (a robustness task's bottleneck
    rules) get the same dict, and bchina._pmemo shares the results that depend only on P across them. P's arrays must not be changed
    in place between calls (bchina._pmemo's rule)."""
    m = cfg["model"]
    flags = (m.get("bill_text", "S4281"), m.get("fold_timing", "single"), m.get("fold_ceiling", "none"), m.get("nl_joint", "as_drawn"))
    fp = tuple(map(id, P.values()))
    e = _DERIVED.get((id(P), flags))
    if e is not None and e[0] is P and e[1] == fp:
        _DERIVED.move_to_end((id(P), flags))
        return e[2]
    out = _derived(P, *flags)
    _DERIVED[id(P), flags] = (P, fp, out)  # holds P, so its id stays unique while the entry lives
    while len(_DERIVED) > 2:
        _DERIVED.popitem(last=False)
    return out


def _derived(P, text, fold_timing, fold_ceiling, nl_joint):
    new = {}
    if fold_timing == "mixture":
        new["fold.q"] = _where(P["fold.q_fast_u"] < P[f"fold.q_fast_share.{text}"], P["fold.q_fast"], P["fold.q_slow"])
    if fold_ceiling == "text":  # the text's ceilings (core.fold_text_rows: NDAA10323's are its ndaa10323.fold_* rows)
        from .core import fold_text_rows

        for row, name in fold_text_rows(text, lambda k: k in P):
            new[row] = P[name]
    if nl_joint == "sensitivity":
        new["allyfold.NL.solo_prob_fold"] = P["allyfold.NL.solo_prob_fold.sens"]
    if not new:
        return P
    out = dict(P)
    out.update(new)
    return out


# --- the delays --------------------------------------------------------------------------------------

_EARLIER: dict = {}
_LATER: dict = {}
_TB: dict = {}
_TF: dict = {}


def _squares(n):
    """The (t, s) masks and indices lag searches with, for paths of n quarters (made once)."""
    if n not in _EARLIER:
        t = np.arange(n)
        _EARLIER[n], _LATER[n] = t[None, :] < t[:, None], t[None, :] > t[:, None]
        _TB[n] = np.broadcast_to(t[None, :], (n, n)).astype(np.int16)
        _TF[n] = np.broadcast_to(t[None, :], (n, n)).astype(np.int16)


def falls_out(x0, first=1e-3):
    """phase2.falls_out on every row of x0 (N x n): the offset (N x n; 0 on the rows that never fall), or None where no row falls.
    The carried rise is the last rise before each quarter (a running index of the rises), and the offset the same cumulative sum.
    first: the rise carried for a fall before any rise, a scalar or one per row (D-RS-LAGFIX-02: lag passes each row's g_back)."""
    inc = np.diff(x0, axis=1)
    fall = inc < 0
    if not fall.any():
        return None
    N, m = inc.shape
    idx = np.maximum.accumulate(np.where(inc > 0, np.arange(m)[None, :], -1), axis=1)
    first = np.broadcast_to(np.asarray(first, dtype=float).reshape(-1, 1), (N, 1)) if np.ndim(first) else first
    last = np.where(idx >= 0, np.take_along_axis(inc, np.maximum(idx, 0), axis=1), first)
    adj = np.zeros((N, m + 1))
    adj[:, 1:] = np.where(fall, last - inc, 0.0)
    return np.cumsum(adj, axis=1)


def lag(cs, c0, basis="level", rule="lagfix06"):
    """phase2.lag on every row of cs and c0 (N x n): (delay, censored), each N x n, equal draw by draw to phase2.lag.

    Every quarter's search over earlier (later) quarters is a mask over the (t, s) square; the last (first) hit is the same index
    phase2.lag finds, and the delay is the same expression on the same operands. Quarters phase2.lag skips (the paths within 1e-12)
    are 0, and a quarter's value is the branch phase2.lag takes. basis: phase2.lag's (model.lag_basis): under falls_out both paths
    are shifted by falls_out first (by 0.0 on the rows that never fall, which leaves them as they are). D-RS-LAGFIX-01: the backward
    search and its interpolation read the running max of x0. D-RS-LAGFIX-06: the below branch is (xs - M[0]) / g_back for
    every reference (censored; fix B, D-RS-RCREG-02), and a lag quarter with a near-flat reference quarter (a pause the reference recovers from) in the
    four quarters up to it reads at most the level gap / g_avg (D-RS-LAGFIX-06a / -06b / -06d), as phase2.lag. rule: phase2.lag's
    (model.lag_rule; lagfix02 the rule before)."""
    from .phase2 import LAG_RULES

    assert rule in LAG_RULES, rule
    cs, c0 = np.atleast_2d(np.asarray(cs, dtype=float)), np.atleast_2d(np.asarray(c0, dtype=float))
    cs, c0 = np.broadcast_arrays(cs, c0)
    N, n = c0.shape
    x0, xs = np.log(np.maximum(c0, 1e-300)), np.log(np.maximum(cs, 1e-300))
    act = np.abs(xs - x0) > 1e-12
    # D-RS-LAGFIX-02: a fall before any rise is carried at the row's g_back (the expression below, on the unshifted path)
    off = falls_out(x0, _pymax((x0[:, 4] - x0[:, 0]) / 4.0, (x0[:, -1] - x0[:, 0]) / (n - 1), 1e-3)) if basis == "falls_out" else None
    if off is not None:
        x0, xs = x0 + off, xs + off
    g_back = _pymax((x0[:, 4] - x0[:, 0]) / 4.0, (x0[:, -1] - x0[:, 0]) / (n - 1), 1e-3)[:, None]
    g_fwd = _pymax((x0[:, -1] - x0[:, -5]) / 4.0, 1e-3)[:, None]
    down = xs < x0  # phase2.lag: `if x < x0[t]` (else: forward, NaN included)
    t = np.arange(n)
    _squares(n)
    s_back, s_fwd = np.full((N, n), -1), np.full((N, n), n)
    rb = np.flatnonzero((act & down).any(axis=1))  # the searches only on the draws that need them (most draws: one way)
    rf = np.flatnonzero((act & ~down).any(axis=1))
    M = np.maximum.accumulate(x0, axis=1)  # D-RS-LAGFIX-01: the lag search runs on the running max
    if rb.size:  # [i, t, s]: s < t and M[i, s] <= xs[i, t]; the last such s
        s_back[rb] = np.where(_EARLIER[n] & (M[rb, None, :] <= xs[rb, :, None]), _TB[n], np.int16(-1)).max(axis=2)
    if rf.size:  # s > t and x0[i, s] >= xs[i, t]; the first such s
        s_fwd[rf] = np.where(_LATER[n] & (x0[rf, None, :] >= xs[rf, :, None]), _TF[n], np.int16(n)).min(axis=2)
    rows = np.arange(N)[:, None]
    with np.errstate(all="ignore"):
        sb = np.clip(s_back, 0, n - 2)
        tp_back = sb + (xs - M[rows, sb]) / (M[rows, sb + 1] - M[rows, sb])
        if rule == "lagfix02":  # the rule before: from x0[0] where x0 is non-decreasing on [0, t], else the gap at t at g_back
            mono = np.ones((N, n), bool)
            mono[:, 1:] = np.logical_and.accumulate(np.diff(x0, axis=1) >= 0, axis=1)
            tp_below = np.where(mono, (xs - x0[:, :1]) / g_back, t[None, :] - (x0 - xs) / g_back)
        else:  # D-RS-RCREG-02 (LAGFIX-06 (i) fix B): from the reference's start, any reference
            tp_below = (xs - M[:, :1]) / g_back
        sf = np.clip(s_fwd, 1, n - 1)
        tp_fwd = sf - (x0[rows, sf] - xs) / (x0[rows, sf] - x0[rows, sf - 1])
        tp_end = n - 1 + (xs - x0[:, -1:]) / g_fwd
    tp = np.where(down, np.where(s_back >= 0, tp_back, tp_below), np.where(s_fwd < n, tp_fwd, tp_end))
    out = np.where(act, t[None, :] - tp, 0.0)
    # D-RS-LAGFIX-06a / -06b / -06d: a lag quarter t with a near-flat reference quarter k in max(1, t - 3) <= k <= t (a pause the
    # reference recovers from: x0[k] - x0[k-1] < min(g_avg, its growth over the next <= 4 quarters) / 2, k <= n - 2) reads at
    # most the level gap / g_avg; nf counts the near-flat quarters up to each k
    g_avg = _pymax((x0[:, -1] - x0[:, 0]) / (n - 1), 1e-3)[:, None]
    k = np.arange(1, n)
    m = np.minimum(k + 4, n - 1)
    nf = np.zeros((N, n), np.int64)
    with np.errstate(all="ignore"):
        g_next = (x0[:, m] - x0[:, k]) / (m - k)
        nf[:, 1:] = np.cumsum((x0[:, 1:] - x0[:, :-1] < 0.5 * np.minimum(g_avg, g_next)) & (k < n - 1), axis=1)
        spans = nf > nf[:, np.maximum(t - 4, 0)]  # a near-flat k in [max(1, t - 3), t]
        if rule == "lagfix06":
            out = np.where(act & down & spans, np.minimum(out, (x0 - xs) / g_avg), out)
    below = act & down & (s_back < 0)
    return np.clip(out, -CAP_Q, CAP_Q), below


def lag_approx(cs, c0):
    """phase2.lag_approx on every row (N x n)."""
    x0 = np.log(np.maximum(c0, 1e-300))
    N = x0.shape[0]
    g = np.concatenate((np.broadcast_to(((x0[:, 4] - x0[:, 0]) / 4.0)[:, None], (N, 4)), (x0[:, 4:] - x0[:, :-4]) / 4.0), axis=1)
    return np.clip(-(np.log(np.maximum(cs, 1e-300)) - x0) / np.maximum(g, 1e-6), -CAP_Q, CAP_Q)


# --- the runs ----------------------------------------------------------------------------------------


def run_pairs(P, cfg, grid, pairs, extra=None, cache=None):
    """phase2.run_pairs on a batch parameter set: (base_z, base_w, cz, cw), each run a batch block output."""
    from .phase2 import specs

    allied, retaliation, _ = specs(cfg)
    allied = {**allied, **(extra or {})}
    base_z, base_w = _china(P, cfg, grid, None, None, cache), _west(P, cfg, grid, None, None, cache)
    cz, cw = {}, {}
    for a, r in pairs:
        if a not in cz:
            cz[a] = _china(P, cfg, grid, allied[a], base_z, cache)
        key = (r, bool(allied[a].get("sunset", cfg["model"].get("sunset"))))
        if key not in cw:
            c_z = retaliation[r]
            cw[key] = _west(P, cfg, grid, {**c_z, "sunset": key[1]}, base_w, cache) if any(k not in ("sunset",) for k in c_z) else base_w
    return base_z, base_w, cz, cw


def _level(run, m):
    for key in {"installed": ("C",), "used_trend": ("C_used_trend", "C_used", "C"), "used_flat": ("C_used_flat", "C_used", "C")}[m]:
        if key in run:
            return run[key]


def cut_steps(P, grid):
    """grid.cut_step for every draw (N,)."""
    v = np.broadcast_to(np.asarray(P["scenario.cut_start_q"], dtype=float), (size(P),))
    return np.array([grid.cut_step({"scenario.cut_start_q": x}) for x in v], dtype=int)


def series(P, cfg, grid, pairs, extra=None, stock_all=False, cache=None):
    """phase2.series on every draw of P: (out, info), out[(a, r)][series] of shape (N, K+1), info a DataFrame with a row per draw
    and the per-draw info dicts' columns in their order."""
    from .phase2 import lag_basis, lag_rule, ranged_cut_high, specs, stock_all_names, west_perf

    N = size(P)
    P = derived(P, cfg)
    base_z, base_w, cz, cw = run_pairs(P, cfg, grid, pairs, extra, cache)
    names_all = stock_all_names(cfg, pairs) if stock_all else set()
    if names_all:
        allied_all, _, _ = specs(cfg)
        allied_all = {**allied_all, **(extra or {})}
        cfg_all = dict(cfg, model=dict(cfg["model"], stock_def="all"))
        base_all = _china(P, cfg_all, grid, None, None, cache)
        z_all = {a: _china(P, cfg_all, grid, allied_all[a], base_all, cache) for a in dict.fromkeys(a for a, _ in pairs if a in names_all)}
    allied, _, _ = specs(cfg)
    allied = {**allied, **(extra or {})}
    qs = grid.quarter_steps
    cstep = cut_steps(P, grid)
    cut = cstep // grid.spq
    K = len(qs) - 1 - int(round(ranged_cut_high(cfg)))
    nq = len(qs)
    if cut.min() < 0 or cut.max() + K >= nq:
        raise ValueError("bseries.series: a draw's cut quarter leaves its slice outside the run")
    flat = (np.arange(N)[:, None] * nq + cut[:, None] + np.arange(K + 1)[None, :]).reshape(-1)  # each draw's slice cut .. cut + K
    take = lambda x: np.broadcast_to(x, (N, nq)).reshape(-1)[flat].reshape(N, K + 1)  # noqa: E731
    perf = _perf(P, cfg, grid)
    basis, rule = lag_basis(cfg), lag_rule(cfg)
    lags: dict = {}  # lag by the identity of its two level paths: a run shared by several pairs (or a measure that falls
    hbm: dict = {}  # back to the same path) is lagged once; the result is the same array either way
    out = {}
    for a, r in pairs:
        wkey = (r, bool(allied[a].get("sunset", cfg["model"].get("sunset"))))
        z, w = cz[a], cw[wkey]
        row = {}
        for m in MEASURES:
            lz_s, lz_0, lw_s, lw_0 = _level(z, m), _level(base_z, m), _level(w, m), _level(base_w, m)
            zs, z0 = lz_s[:, qs], lz_0[:, qs]
            ws, w0 = west_perf(lw_s[:, qs], perf, cfg), west_perf(lw_0[:, qs], perf, cfg)  # phase2.west_perf (block MT, WP; embodied2 row by row)
            if (id(lz_s), id(lz_0)) not in lags:
                lags[id(lz_s), id(lz_0)] = lag(zs, z0, basis, rule)
            if (id(lw_s), id(lw_0)) not in lags:
                lags[id(lw_s), id(lw_0)] = lag(ws, w0, basis, rule)
            dz, below = lags[id(lz_s), id(lz_0)]
            dw = lags[id(lw_s), id(lw_0)][0]
            row[f"delay_china_{m}"], row[f"delay_west_{m}"], row[f"relative_{m}"] = 3 * take(dz), 3 * take(dw), 3 * take(dz - dw)
            if m == HEAD and a in names_all:
                la_s, la_0 = _level(z_all[a], m), _level(base_all, m)
                if (id(la_s), id(la_0)) not in lags:
                    lags[id(la_s), id(la_0)] = lag(la_s[:, qs], la_0[:, qs], basis, rule)
                dz_all = lags[id(la_s), id(la_0)][0]
                row[f"delay_china_{m}_all"], row[f"relative_{m}_all"] = 3 * take(dz_all), 3 * take(dz_all - dw)
            if m == HEAD:
                row["relative_approx"] = 3 * take(lag_approx(zs, z0) - lag_approx(ws, w0))
                row["censored"] = take(below).astype(float)
                row["d_china"] = take(np.log(np.maximum(zs, 1e-9 * z0) / z0))
                row["d_west"] = take(np.log(np.maximum(ws, 1e-9 * w0) / w0))
        if "rest" in z:
            row["rest_loss"], row["rest_loss_cut"] = 1 - take(z["rest"][:, qs]), 1 - take(z["rest_even"][:, qs])
            for gname, x in z["realloc"]["short"].items():
                row[f"short_{gname}"] = take(x[:, qs])
            for gname in ("litho", "etch"):
                row[f"moved_{gname}"], row[f"near_used_{gname}"] = take(z["realloc"]["moved"][gname][:, qs]), take(z["realloc"]["near_used"][gname][:, qs])
            if a not in hbm:
                hbm[a] = take(_is_hbm(cfg, np.asarray(z["bind"])[:, qs])).astype(float)
            row["bind_hbm"] = hbm[a].copy()
            if "fade" in z:
                row["fade_loss_ai"], row["fade_loss_rest"] = 1 - take(z["fade"]["ai"][:, qs]), 1 - take(z["fade"]["rest"][:, qs])
        out[a, r] = row
    return out, _info(P, cfg, grid, base_z, base_w, cz, cw, cstep, N)


def _perf(P, cfg, grid):
    """The West's compute per watt by quarter step (1.0 without model.west_perf_growth), as series reads it: a vector (one growth row)
    or draws x quarters, which phase2.west_perf broadcasts row by row under every west_perf mode (fleet, embodied, embodied2)."""
    qs = grid.quarter_steps
    if cfg["model"].get("west_perf_growth"):
        g = P["west.perf_growth_q"]
        return (1 + g) ** np.arange(len(qs)) if np.ndim(g) == 0 else (1 + np.asarray(g)[:, None]) ** np.arange(len(qs))
    return 1.0


# --- each side of series on its own (robustness, the depth and held slices: a block run once for every configuration that gives it the
# same inputs; model/sides.py says which those are) -------------------------------------------------------------------------------


def _prep(P, cfg, grid):
    """series' common start: (the derived P, each draw's cut step, its cut quarter, the slice length K), with series' check."""
    from .phase2 import ranged_cut_high

    P = derived(P, cfg)
    qs = grid.quarter_steps
    cstep = cut_steps(P, grid)
    cut = cstep // grid.spq
    K = len(qs) - 1 - int(round(ranged_cut_high(cfg)))
    if cut.min() < 0 or cut.max() + K >= len(qs):
        raise ValueError("bseries.series: a draw's cut quarter leaves its slice outside the run")
    return P, cstep, cut, K


def _picker(cut, K, ks=None):
    """take() of series, or its columns ks (each draw's quarters cut + k): a gather, so pick(a) - pick(b) == take(a - b)[:, ks]."""
    ks = np.arange(K + 1) if ks is None else np.asarray(ks)
    if ks.size and (ks.min() < 0 or ks.max() > K):
        raise IndexError(f"bseries: claim quarters {ks.tolist()} outside the slice 0..{K}")
    idx, rows = cut[:, None] + ks[None, :], np.arange(len(cut))[:, None]
    return lambda x: np.broadcast_to(x, (len(cut), x.shape[-1]))[rows, idx]


def china_delays(P, cfg, grid, names, kinds, pick, cache=None):
    """series' China side on the derived P for the allied texts `names`: (base_z, {a: {m: pick(China's delay)}}), the delay as series
    computes it (lag of the text's level path on the baseline's at the quarter steps; a path two measures share is lagged once).
    The texts run in the order given, each run dropped once its delays are taken."""
    from .phase2 import lag_basis, lag_rule, specs

    allied, _, _ = specs(cfg)
    qs = grid.quarter_steps
    base_z = _china(P, cfg, grid, None, None, cache)
    out: dict = {}
    for a in names:
        z = _china(P, cfg, grid, allied[a], base_z, cache)
        lags: dict = {}
        out[a] = {}
        for m in kinds:
            lz_s, lz_0 = _level(z, m), _level(base_z, m)
            if (id(lz_s), id(lz_0)) not in lags:
                lags[id(lz_s), id(lz_0)] = pick(lag(lz_s[:, qs], lz_0[:, qs], lag_basis(cfg), lag_rule(cfg))[0])
            out[a][m] = lags[id(lz_s), id(lz_0)]
        del z, lags
    return base_z, out


def west_delays(P, cfg, grid, texts, kinds, pick, cache=None):
    """series' West side on the derived P: {(r, sunset): {m: pick(the West's delay)}} for texts {(r, sunset): c_Z of retaliation r},
    the delay as series computes it (a text with no cut but the sunset is the baseline itself)."""
    from .phase2 import lag_basis, lag_rule, west_perf

    qs = grid.quarter_steps
    perf = _perf(P, cfg, grid)
    base_w = _west(P, cfg, grid, None, None, cache)
    out: dict = {}
    for key, c_z in texts.items():
        w = _west(P, cfg, grid, {**c_z, "sunset": key[1]}, base_w, cache) if any(k not in ("sunset",) for k in c_z) else base_w
        lags: dict = {}
        out[key] = {}
        for m in kinds:
            lw_s, lw_0 = _level(w, m), _level(base_w, m)
            if (id(lw_s), id(lw_0)) not in lags:
                lags[id(lw_s), id(lw_0)] = pick(lag(west_perf(lw_s[:, qs], perf, cfg), west_perf(lw_0[:, qs], perf, cfg), lag_basis(cfg), lag_rule(cfg))[0])
            out[key][m] = lags[id(lw_s), id(lw_0)]
        del w, lags
    return out


def _is_hbm(cfg, names):
    """Whether each named group's chain is hbm (a name that is not a group raises KeyError, as the per-draw lookup does)."""
    groups = cfg["china"]["groups"]
    known, hbm = np.zeros(names.shape, bool), np.zeros(names.shape, bool)
    for g, spec in groups.items():
        eq = names == g
        known |= eq
        if spec["chain"] == "hbm":
            hbm |= eq
    if not known.all():
        raise KeyError(str(names[~known][0]))
    return hbm


def _info(P, cfg, grid, base_z, base_w, cz, cw, cstep, N):
    rows = np.arange(N)
    info: dict = {}
    info["china_power_bound"] = np.asarray(base_z["power_bound"]).reshape(N, -1).any(axis=1)
    head = cfg["phase2"]["headline"]
    info["china_power_bound_cut"] = np.asarray(cz[head]["power_bound"]).reshape(N, -1).any(axis=1) if head in cz else np.zeros(N, bool)
    bind_cut = np.asarray(base_z["bind"])[rows, cstep]
    info["regime"] = np.array([str(x) for x in np.where(_is_hbm(cfg, bind_cut), "hbm", bind_cut)], dtype=object)
    mf = np.ascontiguousarray(base_z["mem_fitted"], dtype=float)
    cr = np.ascontiguousarray(base_z["chip_rate"], dtype=float)
    den = np.sum(cr, axis=1)
    info["mem_fitted_share"] = np.sum(mf, axis=1) / _pymax(den, 1e-12)
    lf = base_z.get("licensed_fill", False)
    info["licensed_fill"] = np.broadcast_to(np.asarray(lf, dtype=bool), (N,)).copy()
    info["brick_possible"] = _lt(P.get("brick.u", 1.0), P.get("brick.possible", 0.0), N)
    info["fold"] = _lt(P.get("fold.u", 1.0), P.get("fold.prob", 0.0), N)
    for L in ("NL", "JP"):
        for k in ("follow", "solo"):
            info[f"{k}_{L}"] = _lt(P.get(f"allyfold.{L}.{k}_u", 1.0), P.get(f"allyfold.{L}.{k}_prob", 0.0), N)
    info["reimpose"] = _lt(P.get("allyfold.reimpose_u", 1.0), P.get("allyfold.reimpose_prob", 0.0), N)
    if "allyfold.NL.solo_prob_fold" in P:
        info["solo_NL_joint"] = _lt(P["allyfold.NL.solo_u"], np.where(info["fold"], P["allyfold.NL.solo_prob_fold"], P["allyfold.NL.solo_prob"]), N)
    nonfab = base_z.get("nonfab", {})
    if nonfab:
        total = base_z["made"] + base_z["inflow"]
        for k, x in nonfab.items():
            for year in (2027, 2030):
                sel = np.floor(grid.year) == year
                num = np.sum(np.ascontiguousarray(np.asarray(x)[:, sel]), axis=1)
                info[f"nonfab_{k}_{year}"] = num / _pymax(np.sum(np.ascontiguousarray(total[:, sel]), axis=1), 1e-12)
    for (r, _), w in cw.items():
        if f"west_stage|{r}" not in info:
            info[f"west_stage|{r}"] = west_stage(w, base_w, cstep)
    return pd.DataFrame(info)


def _stage_names(w, n):
    """The stage map of a batch West run: one dict for every draw where it is the same in all, else a list of per-draw dicts."""
    st = w["stage"]
    if all(not isinstance(v, np.ndarray) or (v.ndim == 0 or (v == v.flat[0]).all()) for v in st.values()):
        return {j: str(v.flat[0]) if isinstance(v, np.ndarray) else v for j, v in st.items()}
    return [{j: (str(v[i]) if isinstance(v, np.ndarray) else v) for j, v in st.items()} for i in range(n)]


def west_stage(w, base_w, cut):
    """phase2.west_stage on every draw: an (N,) object array of stage names. `cut` is each draw's cut step (N,)."""
    N = len(cut)
    if w is base_w or "stage" not in w:
        return np.array(["none"] * N, dtype=object)
    C, C0 = np.asarray(w["C"]), np.asarray(base_w["C"])
    T = C.shape[1]
    t = np.arange(T)
    low = (t[None, :] >= cut[:, None]) & (C < C0 * 0.999)
    bind = np.asarray(w["bind"])
    use = low & (bind != "gate")
    res = np.where(low.any(axis=1), np.where(use.any(axis=1), "", "gate"), "none").astype(object)
    todo = np.flatnonzero(use.any(axis=1))
    if not todo.size:
        return np.array([str(x) for x in res], dtype=object)
    smap = _stage_names(w, N)
    if isinstance(smap, dict):
        uniq = np.unique(bind[use])
        stage_of = {u: smap.get(str(u), str(u)) for u in uniq}
        stages = list(dict.fromkeys(stage_of.values()))
        code = np.full(bind.shape, -1)
        for u, s in stage_of.items():
            code[use & (bind == u)] = stages.index(s)
        sub = code[todo]  # (n, T), -1 where not counted
        onehot = sub[:, :, None] == np.arange(len(stages))[None, None, :]
        counts = onehot.sum(axis=1)
        first = np.where(onehot.any(axis=1), np.argmax(onehot, axis=1), T)  # the quarter each stage first binds
        best = np.where(counts == counts.max(axis=1, keepdims=True), first, T + 1).argmin(axis=1)
        res[todo] = [stages[k] for k in best]
    else:
        for i in todo:
            names = [str(bind[i, s]) for s in np.flatnonzero(use[i])]
            st = [smap[i].get(j, j) for j in names]
            res[i] = max(dict.fromkeys(st), key=st.count)
    return np.array([str(x) for x in res], dtype=object)


# --- the outcomes Morris and Sobol rank on ------------------------------------------------------------


def _mean(x, ks):
    return np.mean(np.ascontiguousarray(x[:, ks]), axis=1)


def scalars(P, cfg, grid, cache=None):
    """phase2.scalars on every draw: an (N, outputs) array."""
    ks = cfg["phase2"]["sobol_quarters"]
    rel, ch = f"relative_{HEAD}", f"delay_china_{HEAD}"
    mean = lambda x: _mean(x, ks)  # noqa: E731
    if "fold" in cfg["phase2"]["report"]:
        out, _ = series(
            P, cfg, grid, [("M", "TC"), ("M-full", "TC"), ("M-fold", "TCf"), ("M-NLsolo", "TC"), ("M", "R0"), ("M-noJP", "R0"), ("M-noNL", "R0")], cache=cache
        )
        cols = [
            mean(out["M", "TC"][rel]),
            mean(out["M-full", "TC"][rel]),
            mean(out["M-fold", "TCf"][rel]),
            mean(out["M", "R0"][ch]),
            mean(out["M-NLsolo", "TC"][rel] - out["M", "TC"][rel]),
            mean(out["M-noNL", "R0"][ch] - out["M-noJP", "R0"][ch]),
        ]
    elif "policies" in cfg["phase2"]:
        out, _ = series(P, cfg, grid, [("M", "TC"), ("M-full", "TC"), ("Mb", "TC"), ("M", "R0"), ("M-noJP", "R0"), ("M-noNL", "R0")], cache=cache)
        cols = [
            mean(out["M", "TC"][rel]),
            mean(out["M-full", "TC"][rel]),
            mean(out["Mb", "TC"][rel]),
            mean(out["M", "R0"][ch]),
            mean(out["M-noNL", "R0"][ch] - out["M-noJP", "R0"][ch]),
        ]
    else:
        head = cfg["phase2"]["headline"]
        out, _ = series(P, cfg, grid, [(head, "R0"), (head, "R2w"), (head, "R3"), (f"{head}-noJP", "R0"), (f"{head}-noNL", "R0")], cache=cache)
        cols = [
            mean(out[head, "R0"][rel]),
            mean(out[head, "R2w"][rel]),
            mean(out[head, "R2w"][f"delay_west_{HEAD}"]),
            mean(out[head, "R3"][f"delay_west_{HEAD}"]),
            mean(out[f"{head}-noNL", "R0"][ch] - out[f"{head}-noJP", "R0"][ch]),
        ]
    return np.column_stack(cols)


# --- the plumbing: blocks of draws in parallel ------------------------------------------------------------


def env_workers() -> int | None:
    """The pool size from MATCH_WORKERS (a positive integer), or None where it is unset or empty, or in a pool's worker (a worker runs
    its share inline, as its config says: p6out._inline; the variable is inherited, and a pool within a pool is not allowed)."""
    import multiprocessing as mp

    v = os.environ.get("MATCH_WORKERS", "").strip()
    if not v or mp.parent_process() is not None:
        return None
    try:
        n = int(v)
    except ValueError:
        raise ValueError(f"MATCH_WORKERS={v!r}: not an integer") from None
    if n < 1:
        raise ValueError(f"MATCH_WORKERS={v!r}: must be at least 1")
    return n


def workers(cfg):
    """The pool size: MATCH_WORKERS, else the config's morris.workers, else every core."""
    return env_workers() or cfg["morris"].get("workers") or os.cpu_count() or 1


# What the forkserver imports once, before it forks each worker (with spawn, every worker of every pool would import them)
PRELOAD = [
    "numpy",
    "pandas",
    "model.core",
    "model.batch",
    "model.china",
    "model.west",
    "model.bchina_jit",
    "model.bchina",
    "model.bwest",
    "model.phase2",
    "model.scenarios",
    "model.bseries",
    "model.p6out",
]


_FORKSERVER_ENV: dict | None = None  # the MATCH_* variables when this process's forkserver started


def _match_env() -> dict:
    return {k: v for k, v in os.environ.items() if k.startswith("MATCH_")}


def pool(n: int, initializer=None, initargs=()):
    """A multiprocessing Pool of n workers started from a forkserver that preloads the model (PRELOAD); MATCH_FORKSERVER=0, or a
    platform without forkserver, gives the default start method's pool. The forkserver's workers see the environment it started with
    (some modules read MATCH_* when imported: bchina_jit), so a process whose MATCH_* variables have changed since gets the default
    pool, whose workers start from the environment as it is."""
    global _FORKSERVER_ENV
    import multiprocessing as mp

    env = _match_env()
    if (
        os.environ.get("MATCH_FORKSERVER", "1") == "0"
        or "forkserver" not in mp.get_all_start_methods()
        or (_FORKSERVER_ENV is not None and env != _FORKSERVER_ENV)
    ):
        return Pool(n, initializer=initializer, initargs=initargs)
    ctx = mp.get_context("forkserver")
    if _FORKSERVER_ENV is None:
        ctx.set_forkserver_preload(PRELOAD)  # read when the forkserver starts, at the first pool below (once a process)
        _FORKSERVER_ENV = env
    return ctx.Pool(n, initializer=initializer, initargs=initargs)


def blocks(n, nworkers, cap=None, per_worker=2):
    """Contiguous [start, stop) blocks covering 0..n: about per_worker blocks a worker (so a slow block does not hold the rest back),
    none larger than cap."""
    k = max(1, min(n, per_worker * nworkers))
    if cap:
        k = max(k, math.ceil(n / cap))
    edges = np.linspace(0, n, k + 1).round().astype(int)
    return [(int(a), int(b)) for a, b in zip(edges[:-1], edges[1:]) if b > a]


def bmap(fn, tasks, context, nworkers):
    """fn(task) for every task in a pool of nworkers processes, in order. The context goes to each worker once (scenarios._init, as
    scenarios.pmap does); tasks go one at a time (chunksize 1), and each returns compact arrays."""
    from .scenarios import _init

    tasks = list(tasks)
    if nworkers <= 1 or len(tasks) <= 1:
        _init(*context)
        return [fn(t) for t in tasks]
    with pool(min(nworkers, len(tasks)), initializer=_init, initargs=context) as p:
        return p.map(fn, tasks, chunksize=1)


@contextmanager
def _pool(context, nworkers, ntasks):
    """bmap's pool, kept open for several maps (the context goes to each worker once); None where the tasks run here."""
    from .scenarios import _init

    if nworkers <= 1 or ntasks <= 1:
        _init(*context)
        yield None
        return
    with Pool(min(nworkers, ntasks), initializer=_init, initargs=context) as pool:
        yield pool


def _map(pool, fn, tasks):
    """fn on every task, in order (chunksize 1)."""
    return [fn(t) for t in tasks] if pool is None else pool.map(fn, tasks, chunksize=1)


def _imap(pool, fn, tasks):
    """fn on every task, as each finishes (chunksize 1): fn returns its task beside its result."""
    return (fn(t) for t in tasks) if pool is None else pool.imap_unordered(fn, tasks, chunksize=1)


def _ctx():
    from .scenarios import _CONTEXT

    return _CONTEXT


# ensemble

ENSEMBLE_BLOCK = 500  # draws an ensemble block runs at most: what an inline slice ran at the canonical 1,000 draws (two blocks)


def kept(name, keep):
    """Whether a stack keeps the series `name`: every series where keep is None, else those keep names (a name ending in * keeps
    every series it begins)."""
    return keep is None or name in keep or any(k.endswith("*") and name.startswith(k[:-1]) for k in keep)


def _ensemble_block(X):
    table, cfg, grid, params, pairs, keep = _ctx()
    out, info = series(values_batch(table, params, X), cfg, grid, pairs, stock_all=True)
    return {pair: {s: x for s, x in out[pair].items() if kept(s, keep)} for pair in pairs}, info


def ensemble_stack(table, cfg, grid, params, X, pairs, keep=None):
    """phase2.ensemble's stack and info frame, from blocks of draws: at most ENSEMBLE_BLOCK each, so a block's memory does not grow
    with the run's draws. `keep` (series names; kept()), where given, says which series
    the stack keeps: the rest are dropped in the worker, block by block, never sent or stacked (a stack of every series is ~0.8 GB a
    slice at 1,000 draws and grows with them; docs/perf/PERF_LOG.md). Each block's results go into the stack as they arrive, in
    order (the same arrays np.concatenate made of them), so the blocks and the stack are never held whole twice."""
    from .scenarios import _init

    nw = workers(cfg)
    edges = blocks(len(X), nw, ENSEMBLE_BLOCK)
    ctx = (table, cfg, grid, params, pairs, None if keep is None else tuple(keep))
    st: dict = {}
    infos = []

    def fill(res):
        for (a, b), (out, info) in zip(edges, res):
            for pair in pairs:
                ser = st.setdefault(pair, {})
                if infos:
                    assert list(out[pair]) == list(ser), f"ensemble_stack: blocks with different series ({pair})"
                for s, x in out[pair].items():
                    if not infos:
                        ser[s] = np.empty((len(X),) + x.shape[1:], dtype=x.dtype)
                    assert x.dtype == ser[s].dtype, f"ensemble_stack: blocks of {pair} {s} with different types"
                    ser[s][a:b] = x
            infos.append(info)
            del out

    if nw <= 1 or len(edges) <= 1:
        _init(*ctx)
        fill(_ensemble_block(X[a:b]) for a, b in edges)
    else:
        with pool(min(nw, len(edges)), initializer=_init, initargs=ctx) as p:
            fill(p.imap(_ensemble_block, (X[a:b] for a, b in edges), chunksize=1))
    return st, pd.concat(infos, ignore_index=True)


# robustness: each distinct China and West configuration once (docs/perf/PLAN_2026-10-29.md, items 4 and 11)

ROBUST_BLOCK = 250  # draws a robustness task runs (the same results as 1,000, a quarter of the memory a call holds)


def _robust_china(task):
    """One China task: a block of draws of the China classes that differ only in the bottleneck rule (one P, so derived() and
    bchina._pmemo share what does not depend on the rule), each class's runs once. The task carries its block's draws (base or
    uniform, as the group reads them; not the whole sample in every worker's context: 0.86 GB a copy at 100,000 draws). Returns
    ((reps, block), per class: (china_power_bound, regime, China's delay on every measure at the claim quarters: (allied texts,
    MEASURES, draws, quarters)))."""
    from .scenarios import variant_cfg

    table, cfg, grid, params, variants, pairs, ks, _ = _ctx()
    reps, (a, b), Xb = task
    names = list(dict.fromkeys(x for x, _ in pairs))
    P = None
    out = []
    for v in reps:
        bm, s = variants[v]
        c = variant_cfg(cfg, s, bm)
        if P is None:
            P = values_batch(table, params, Xb)
        P_, cstep, cut, K = _prep(P, c, grid)
        base_z, dz = china_delays(P_, c, grid, names, MEASURES, _picker(cut, K, ks))
        N = b - a
        bound = np.asarray(base_z["power_bound"]).reshape(N, -1).any(axis=1)
        bind_cut = np.asarray(base_z["bind"])[np.arange(N), cstep]
        regime = np.array([str(x) for x in np.where(_is_hbm(c, bind_cut), "hbm", bind_cut)], dtype=object)
        out.append((bound, regime, np.stack([np.stack([dz[x][m] for m in MEASURES]) for x in names])))
        del base_z, dz
    return (reps, (a, b)), out


def _robust_west(task):
    """One West task: a block of draws (carried by the task, as _robust_china's) of one West class, its runs once: ((class's
    representative, block), the West's delay on every measure at the claim quarters for each of its texts ((r, sunset)): (texts,
    MEASURES, draws, quarters))."""
    from .scenarios import variant_cfg

    table, cfg, grid, params, variants, _, ks, retaliation = _ctx()
    v, texts, (a, b), Xb = task
    bm, s = variants[v]
    c = variant_cfg(cfg, s, bm)
    P, _, cut, K = _prep(values_batch(table, params, Xb), c, grid)
    dw = west_delays(P, c, grid, {t: retaliation[t[0]] for t in texts}, MEASURES, _picker(cut, K, ks))
    return (v, (a, b)), np.stack([np.stack([dw[t][m] for m in MEASURES]) for t in texts])


def robust_columns(pairs, ks):
    """The claim columns of robustness's draws frame, in its order: '{allied}|{retaliation}|{measure}|{k}'."""
    return [f"{a}|{r}|{m}|{k}" for (a, r) in dict.fromkeys(pairs) for m in MEASURES for k in ks]


def robust_variants(table, cfg, grid, params, X, X_u, variants, pairs, ks):
    """phase2.robustness's numbers a variant at a time: yields (variant index, its claim columns (columns, draws) in
    robust_columns' order, china_power_bound (draws,), regime (draws,)) for every variant, each once, in the order they finish.

    The same numbers as series on every variant, computed once per distinct China configuration and once per distinct West one
    (model/sides.py: a variant's China class is its model block less the settings only the West reads; its West class, less those
    only China reads; with the draws it reads, base or uniform). Tasks are blocks of ROBUST_BLOCK draws: the West tasks first (one
    class each, cheap), then the China tasks (the classes of one China configuration under every bottleneck rule), longest group
    first, a group's blocks one after another. A task returns China's (or the West's) delay at the claim quarters only, and the
    parent forms each claim column as series does, 3 * (China's delay - the West's delay), the same operations on the same numbers.

    Memory (docs/perf/PERF_LOG.md, 100,000 draws): nothing here holds draws x variants. The parent holds the West's delays of every
    class on every draw (classes' texts x MEASURES x draws x quarters: 2.5 GB at the canonical run's 150 texts and 100,000 draws), the
    China delays of the groups whose blocks are still arriving (a group's classes x allied texts x MEASURES x draws x quarters: 0.7
    GB, about two groups at a time as the pool works through them in order), and the one variant's columns it yields (0.25 GB);
    a worker, its block's draws and runs, whatever the run's size."""
    from . import sides
    from .phase2 import specs
    from .scenarios import variant_cfg

    pairs = list(dict.fromkeys(pairs))
    names = list(dict.fromkeys(a for a, _ in pairs))
    n, nk, nm = len(X), len(ks), len(MEASURES)
    retaliation = specs(cfg)[1]
    zcls: dict = {}  # China key -> (class id, representative variant, its texts' specs)
    zgroups: dict = {}  # China key less the bottleneck rule -> [China keys]
    wcls: dict = {}  # West key -> (class id, representative variant, {(r, sunset): None} its texts)
    vz, vw, vt = [], [], []  # per variant: China class, West class, the West text of each pair
    for v, (bm, s) in enumerate(variants):
        c = variant_cfg(cfg, s, bm)
        assert all(c[k] is cfg[k] for k in cfg if k != "model"), "robust_draws: a variant changes more than the model block"
        uni = c["model"].get("draws") == "uniform"
        allied, ret, _ = specs(c)
        texts = {a: repr(allied[a]) for a in names}
        kz, kw = (uni, sides.china_key(c["model"])), (uni, sides.west_key(c["model"]))
        if kz not in zcls:
            zcls[kz] = (len(zcls), v, texts)
            zgroups.setdefault((uni, sides.china_key(c["model"], drop=("bottleneck_mode",))), []).append(kz)
        assert zcls[kz][2] == texts, "robust_draws: two variants of one China class run different allied texts"
        assert all(repr(ret[r]) == repr(retaliation[r]) for _, r in pairs), "robust_draws: a variant's retaliation texts differ"
        wt = [(r, bool(allied[a].get("sunset", c["model"].get("sunset")))) for a, r in pairs]
        if kw not in wcls:
            wcls[kw] = (len(wcls), v, {})
        wcls[kw][2].update(dict.fromkeys(wt))
        vz.append(zcls[kz][0])
        vw.append(wcls[kw][0])
        vt.append(wt)
    edges = blocks(n, 1, ROBUST_BLOCK, per_worker=1)
    wtexts = {i: list(t) for i, _, t in wcls.values()}
    wrep = {i: rep for i, rep, _ in wcls.values()}
    xs = lambda uni: X_u if uni else X  # noqa: E731
    wuni = {i: k[0] for k, (i, _, _) in wcls.items()}
    gkeys = sorted(zgroups, key=lambda g: len(zgroups[g]), reverse=True)
    groups, guni = [[zcls[k][1] for k in zgroups[g]] for g in gkeys], [g[0] for g in gkeys]
    by_z: dict = {}
    for v, z in enumerate(vz):
        by_z.setdefault(z, []).append(v)
    # the tasks, made as the pool takes them (each carries its block's draws)
    wtasks = ((wrep[i], wtexts[i], (a, b), xs(wuni[i])[a:b]) for i in wtexts for a, b in edges)
    ztasks = ((reps, (a, b), xs(u)[a:b]) for reps, u in zip(groups, guni) for a, b in edges)
    nw = workers(cfg)
    with _pool((table, cfg, grid, params, variants, pairs, ks, retaliation), nw, len(wtexts) * len(edges) + len(groups) * len(edges)) as pool:
        west = {i: np.empty((len(t), nm, n, nk)) for i, t in wtexts.items()}  # West class -> its texts' delays, every draw
        for (rep, (a, b)), r in _imap(pool, _robust_west, wtasks):
            west[vw[rep]][:, :, a:b] = r
        left = {tuple(reps): len(edges) for reps in groups}  # a group's blocks still to come
        part: dict = {}  # a group's China delays as its blocks arrive
        for (reps, (a, b)), res in _imap(pool, _robust_china, ztasks):
            key = tuple(reps)
            if key not in part:
                part[key] = [(np.zeros(n, bool), np.empty(n, dtype=object), np.empty((len(names), nm, n, nk))) for _ in reps]
            for (bound, regime, dz), (bd, rg, d) in zip(part[key], res):
                bound[a:b], regime[a:b], dz[:, :, a:b] = bd, rg, d
            left[key] -= 1
            if left[key]:
                continue
            for rep, (bound, regime, dz) in zip(reps, part.pop(key)):  # the group is complete: each of its variants
                for v in by_z[vz[rep]]:
                    dw, wt = west[vw[v]], wtexts[vw[v]]
                    cols = np.empty((len(pairs) * nm * nk, n))
                    for pi, (x, _) in enumerate(pairs):
                        zi, wi = names.index(x), wt.index(vt[v][pi])
                        for mi in range(nm):
                            j = (pi * nm + mi) * nk
                            cols[j : j + nk] = (3 * (dz[zi, mi] - dw[wi, mi])).T
                    yield v, cols, bound, regime
                    del cols
            del bound, regime, dz


def robust_frame(cols, bound, regime, variants, pairs, ks, n):
    """robust_draws' frame from the variants' blocks: valsT (columns, draws, variants), bound and regime (variants, draws): a row per
    draw and variant, in the per-draw order (draw, then variant)."""
    V = len(variants)
    frame = pd.DataFrame(cols.reshape(cols.shape[0], n * V).T, columns=robust_columns(pairs, ks), copy=False)
    for name, x in reversed(
        list(
            {
                "draw": np.repeat(np.arange(n), V),
                "bottleneck_mode": np.array([b for b, _ in variants] * n, dtype=object),
                "spec": np.array([s for _, s in variants] * n, dtype=object),
                "china_power_bound": bound.T.reshape(-1),
                "regime": regime.T.reshape(-1),
            }.items()
        )
    ):
        frame.insert(0, name, x)
    return frame


def robust_draws(table, cfg, grid, params, X, X_u, variants, pairs, ks):
    """phase2.robustness's `draws` frame (before the join of the draws' parameters): a row per draw and variant, in the per-draw
    order (draw, then variant), from robust_variants (draws x variants x columns in memory: the p6robust step streams the variants
    instead, phase2.robustness_streamed)."""
    V, n = len(variants), len(X)
    valsT = np.empty((len(robust_columns(pairs, ks)), n, V))  # the frame's float block (columns, rows): each column contiguous
    bound, regime = np.zeros((V, n), bool), np.empty((V, n), dtype=object)
    for v, cols, bd, rg in robust_variants(table, cfg, grid, params, X, X_u, variants, pairs, ks):
        valsT[:, :, v], bound[v], regime[v] = cols, bd, rg
    return robust_frame(valsT, bound, regime, variants, pairs, ks, n)


# the depth and held slices (model.depthslices, model.heldslices): settings that hold a row at a value, China (West) run once for
# the settings that give it the same inputs (docs/perf/PLAN_2026-10-29.md, item 9)


def _differ(P, Q) -> set:
    """The names whose values differ between two batch parameter sets (bit for bit; a name in one only differs)."""
    out = set(P) ^ set(Q)
    for k in set(P) & set(Q):
        a, b = P[k], Q[k]
        if isinstance(a, np.ndarray) or isinstance(b, np.ndarray):
            a, b = np.asarray(a), np.asarray(b)
            same = a.shape == b.shape and a.dtype == b.dtype and a.tobytes() == b.tobytes()
        else:
            same = type(a) is type(b) and (a == b or (isinstance(a, float) and math.isnan(a) and math.isnan(b)))
        if not same:
            out.add(k)
    return out


def _owners(diff, cfgs, side):
    """For each setting, the first setting whose `side` runs it reads (itself where none earlier gives the same inputs): the same
    config but for the settings only the other side reads, and parameter sets that differ only in rows this side never reads.
    diff[i, j] (i > j): the names whose values differ between settings i and j's parameter sets (_differ)."""
    from . import sides

    key = sides.china_key if side == "China" else sides.west_key
    out: list = []
    for i, c in enumerate(cfgs):
        own = i
        for j in sorted(set(out)):
            cj = cfgs[j]
            if all(c.get(k) is cj.get(k) or c.get(k) == cj.get(k) for k in set(c) | set(cj) if k != "model") and key(c["model"]) == key(cj["model"]):
                unread = sides.rows_unread(side, c)
                if all(k.startswith(unread) for k in diff[i, j]):
                    own = j
                    break
        out.append(own)
    return out


def _settings_block(task):
    """One block of draws of every setting (the task carries each setting's draws of the block): {pair: the relative delay on installed
    compute (draws, K + 1)} per setting."""
    settings, grid, pairs, zof, wof, wtexts = _ctx()
    (a, b), Xs = task
    names = list(dict.fromkeys(x for x, _ in pairs))
    china, west, rel = {}, {}, []
    for i, ((table, c, params), Xb) in enumerate(zip(settings, Xs)):
        P, _, cut, K = _prep(values_batch(table, params, Xb), c, grid)
        pick = _picker(cut, K)
        if zof[i] == i:
            china[i] = china_delays(P, c, grid, names, (HEAD,), pick)[1]
        if wof[i] == i:
            west[i] = west_delays(P, c, grid, wtexts[i], (HEAD,), pick)
        allied = _allied(c)
        rel.append({(x, r): 3 * (china[zof[i]][x][HEAD] - west[wof[i]][r, bool(allied[x].get("sunset", c["model"].get("sunset")))][HEAD]) for x, r in pairs})
    return rel


def _allied(cfg):
    from .phase2 import specs

    return specs(cfg)[0]


def relative_settings(settings, grid, pairs):
    """[{pair: phase2.ensemble(table, cfg, grid)[2][pair]["relative_installed"]} for (table, cfg) in settings]: the same numbers, each
    setting's draws sampled as ensemble samples them, and China (West) run once for the settings with the same China (West) inputs
    (_owners; model/sides.py). Blocks of draws in the pool; every setting of a block in one task."""
    from .core import ranged, sample, sampling_args
    from .phase2 import _CUT_HIGH, specs

    pairs = list(dict.fromkeys(pairs))
    highs = {ranged(t).get("scenario.cut_start_q", (0, 0, float(t.value_central["scenario.cut_start_q"])))[2] for t, _ in settings}
    if len(highs) != 1:
        raise ValueError("relative_settings: the settings' cut quarters have different ranges")
    _CUT_HIGH["v"] = highs.pop()  # as phase2.ensemble sets it
    # Each setting's draws, a column kept once where settings share it (a setting holds a row or two: the rest of its draws are the
    # others', column for column): one sample's worth for all, not one each (0.86 GB a setting at 100,000 draws; docs/perf/PERF_LOG.md)
    full, store = [], {}
    for t, c in settings:
        params, X = sample(t, c["stochastic"]["draws"], c["stochastic"]["seed"], *sampling_args(c))
        cols = []
        for j, name in enumerate(params):
            x = np.ascontiguousarray(X[:, j])
            same = next((y for y in store.get(name, ()) if y.tobytes() == x.tobytes()), None)
            if same is None:
                store.setdefault(name, []).append(x)
            cols.append(x if same is None else same)
        full.append((t, c, params, cols))
        del X
    n = len(full[0][3][0]) if full[0][3] else 0
    assert all((len(f[3][0]) if f[3] else 0) == n for f in full)
    rows = lambda i, a, b: np.column_stack([x[a:b] for x in full[i][3]]) if full[i][3] else np.empty((b - a, 0))  # noqa: E731
    cfgs = [c for _, c in settings]
    # which settings' China (West) runs are another's: _differ on every draw, a block of draws at a time (the names that differ on
    # the whole are those that differ on some block)
    diff: dict = {}
    for a, b in blocks(n, 1, 5000, per_worker=1):
        Pb = [values_batch(t, params, rows(i, a, b)) for i, (t, _, params, _) in enumerate(full)]
        for i in range(len(full)):
            for j in range(i):
                diff.setdefault((i, j), set()).update(_differ(Pb[i], Pb[j]))
        del Pb
    zof, wof = _owners(diff, cfgs, "China"), _owners(diff, cfgs, "West")
    for i, c in enumerate(cfgs):  # a shared run reads the same texts
        assert repr({x: _allied(c)[x] for x, _ in pairs}) == repr({x: _allied(cfgs[zof[i]])[x] for x, _ in pairs})
        assert repr(specs(c)[1]) == repr(specs(cfgs[wof[i]])[1])
    wtexts: dict = {}
    for i, c in enumerate(cfgs):
        allied, ret = _allied(c), specs(c)[1]
        for x, r in pairs:
            wtexts.setdefault(wof[i], {})[r, bool(allied[x].get("sunset", c["model"].get("sunset")))] = ret[r]
    nw = workers(cfgs[0])
    edges = blocks(n, nw, ROBUST_BLOCK)
    out = [{p: None for p in pairs} for _ in settings]
    ctx = ([(t, c, params) for t, c, params, _ in full], grid, pairs, zof, wof, wtexts)
    tasks = (((a, b), [rows(i, a, b) for i in range(len(full))]) for a, b in edges)

    def fill(res):
        for (a, b), got in zip(edges, res):  # each block into place as it comes (the arrays np.concatenate made of them)
            for i, r in enumerate(got):
                for p in pairs:
                    if out[i][p] is None:
                        out[i][p] = np.empty((n,) + r[p].shape[1:], dtype=r[p].dtype)
                    assert r[p].dtype == out[i][p].dtype, "relative_settings: blocks of different types"
                    out[i][p][a:b] = r[p]

    if nw <= 1 or len(edges) <= 1:
        from .scenarios import _init

        _init(*ctx)
        fill(map(_settings_block, tasks))
    else:
        from .scenarios import _init

        with pool(min(nw, len(edges)), initializer=_init, initargs=ctx) as p:
            fill(p.imap(_settings_block, tasks, chunksize=1))
    return out


# Morris and Sobol


def _scalar_block(X):
    table, cfg, grid, params = _ctx()
    return scalars(values_batch(table, params, X), cfg, grid)


def scalar_points(table, cfg, grid, params, X, cap=200):
    """np.array(pmap(phase2._scalar_point, X, ...)): phase2.scalars at every point, from blocks of points."""
    nw = workers(cfg)
    res = bmap(_scalar_block, [X[a:b] for a, b in blocks(len(X), nw, cap)], (table, cfg, grid, params), nw)
    return np.concatenate(res)


# attribution


def _attribution_block(X):
    from .phase2 import specs
    from .scenarios import _CONTEXT

    table, cfg, grid, params, items = _CONTEXT
    P = values_batch(table, params, X)
    head = cfg["phase2"]["headline"]
    allied, _, _ = specs(cfg)
    extra = {f"off {key}": {**allied[head], f"off:{key}": True} for key in items}
    out, _ = series(P, cfg, grid, [(head, "R0")] + [(name, "R0") for name in extra], extra)
    return {(key, m): out[head, "R0"][f"delay_china_{m}"] - out[f"off {key}", "R0"][f"delay_china_{m}"] for key in items for m in MEASURES}


def attribution_points(table, cfg, grid, params, X, items):
    """(item, measure) -> draws x quarters: what phase2.attribution stacks from _attribution_point."""
    nw = workers(cfg)
    res = bmap(_attribution_block, [X[a:b] for a, b in blocks(len(X), nw)], (table, cfg, grid, params, list(items)), nw)
    return {key: np.concatenate([r[key] for r in res]) for key in res[0]}


# japan_thresholds


def _corner_block(task):
    table, cfg, grid, heads = _ctx()
    names, X = task
    P = values_batch(table, names, X)
    ks = cfg["phase2"]["sobol_quarters"]
    ch = f"delay_china_{HEAD}"
    res: list = [{} for _ in range(len(X))]
    for h in heads:
        ser, _ = series(P, cfg, grid, [(h, "R0"), (f"{h}-noJP", "R0"), (f"{h}-noNL", "R0")])
        jp, nl = _mean(ser[h, "R0"][ch] - ser[f"{h}-noJP", "R0"][ch], ks), _mean(ser[h, "R0"][ch] - ser[f"{h}-noNL", "R0"][ch], ks)
        for i in range(len(X)):
            res[i][h] = (float(jp[i]), float(nl[i]))
    return res


def corner_points(table, cfg, grid, heads, overs):
    """[phase2._corner_point((over,)) for over in overs]: each case's overrides as a row over the union of their names (a name a
    case leaves alone at its value in values(table), as values(table, over) has it)."""
    base = values(table)
    names = list(dict.fromkeys(k for o in overs for k in o))
    if any(not isinstance(base[k], float) for k in names):
        raise ValueError("corner_points: an override of a parameter that is not a number")
    X = np.array([[float(o.get(k, base[k])) for k in names] for o in overs], dtype=float).reshape(len(overs), len(names))
    nw = workers(cfg)
    res = bmap(_corner_block, [(names, X[a:b]) for a, b in blocks(len(X), nw)], (table, cfg, grid, heads), nw)
    return [r for part in res for r in part]


# range audit (scenarios.range_audit): one parameter at a time at its low and its high, the others at central


def claim_inputs(P, cfg, grid, allied=("A1", "A2", "A3"), singles=("JP", "US")) -> list[dict]:
    """scenarios.claim_inputs on every draw of P (a list of the per-draw dicts, the same values and types)."""
    cuts = cfg["scenarios"]["allied"]
    N, qs = size(P), grid.quarter_steps
    rows = np.arange(N)
    cut_step = np.rint(np.broadcast_to(np.asarray(P["scenario.cut_start_q"], dtype=float), (N,))).astype(int) * grid.spq
    cut = cut_step // grid.spq
    k6, k18 = (np.minimum(cut + k, len(qs) - 1) for k in cfg["outputs"]["metric_quarters_since_cut"])
    base = _china(P, cfg, grid)
    runs: dict = {}

    def run(c_a):
        key = tuple(sorted(c_a.items()))
        if key not in runs:
            runs[key] = _china(P, cfg, grid, c_a, base)
        return runs[key]

    term = lambda c_a, C="C": np.log(np.maximum(run(c_a)[C], 1e-9 * base[C]) / base[C])[:, qs]  # noqa: E731
    base_w = _west(P, cfg, grid)
    swept = _west(P, cfg, grid, cfg["scenarios"]["retaliation"]["sweeping"], base_w)
    d_west = np.log(swept["C"] / base_w["C"])[:, qs]
    weakest = np.asarray(base["bind"])[rows, cut_step]
    hbm = {g for g, gc in cfg["china"]["groups"].items() if gc["chain"] == "hbm"}
    out: list[dict] = [dict(regime="hbm" if w in hbm else str(w)) for w in weakest]
    cols: dict = dict(
        china_power_bound=np.asarray(base["power_bound"]).any(axis=1),
        west_chip_bound=(base_w["B_W"] <= 0).all(axis=1),
        west_6=d_west[rows, k6],
        west_18=d_west[rows, k18],
    )
    for a in allied:
        d = term(cuts[a])
        cols.update({f"{a}_6": d[rows, k6], f"{a}_18": d[rows, k18], f"{a}_half": (d <= np.log(0.5)).any(axis=1)})
    for lever in singles:
        cols[f"{lever}_alone_6"] = term({lever: 1.0})[rows, k6]
    if cfg["model"].get("used_compute", False):
        term_u = lambda c_a: term(c_a, "C_used")  # noqa: E731
        d_west = np.log(swept["C_used"] / base_w["C_used"])[:, qs]
        cols.update(west_6_used=d_west[rows, k6], west_18_used=d_west[rows, k18])
        for a in allied:
            d = term_u(cuts[a])
            cols.update({f"{a}_6_used": d[rows, k6], f"{a}_18_used": d[rows, k18], f"{a}_half_used": (d <= np.log(0.5)).any(axis=1)})
        for lever in singles:
            cols[f"{lever}_alone_6_used"] = term_u({lever: 1.0})[rows, k6]
    for k, x in cols.items():
        cast = bool if x.dtype == bool else float
        for i in range(N):
            out[i][k] = cast(x[i])
    return out


def _audit_block(X):
    table, cfg, grid, params = _ctx()
    tol = cfg["robustness"]["retaliation_tolerance"]
    return [
        dict(
            baseline_weakest=x["regime"],
            china_power_bound=x["china_power_bound"],
            retaliation_matters=abs(x["west_18"]) >= tol,
            A2_halves=x["A2_half"],
            A3_halves=x["A3_half"],
        )
        for x in claim_inputs(values_batch(table, params, X), cfg, grid)
    ]


def audit_points(table, cfg, grid, points, cap=250) -> list[dict]:
    """[scenarios._audit_point(p) for p in points] (points: (name, value), every other parameter at central), from batch blocks."""
    from .core import ranged

    params = list(ranged(table))
    col = {k: j for j, k in enumerate(params)}
    X = np.tile(np.array([float(table.value_central[k]) for k in params]), (len(points), 1))
    for i, (name, v) in enumerate(points):
        X[i, col[name]] = v
    nw = workers(cfg)
    res = bmap(_audit_block, [X[a:b] for a, b in blocks(len(X), nw, cap)], (table, cfg, grid, params), nw)
    return [r for rs in res for r in rs]
