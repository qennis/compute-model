"""Stock-out arithmetic of the dollar step (analysis_plan retaliation_cost.method.stock_out; S4 design A steps 3-6).

Arrays are draws x weeks, float32. Week w runs from the cut; its time in quarters is w / 13 (the start of the week).
"""
from __future__ import annotations

import numpy as np

WEEKS = 312
WEEKS_PER_Q = 13.0
F = np.float32


def ramp_reroute(reroute_q, weeks: int = WEEKS) -> np.ndarray:
    """R(w): rerouting's share of its level, a straight line from 0 at the cut to 1 at rc.clock.reroute_q quarters."""
    q = np.maximum(np.asarray(reroute_q, dtype=F).reshape(-1, 1), F(1e-6))
    t = (np.arange(weeks, dtype=F) / F(WEEKS_PER_Q)).reshape(1, -1)
    return np.clip(t / q, 0, 1).astype(F)


def ramp_sub(sub_full_q, sub_delay, weeks: int = WEEKS) -> np.ndarray:
    """A(w): substitution, zero for the delay share of the full clock, then a straight line to 1 at rc.clock.sub_full_q quarters
    (model/west.py's typed path: wait = soften_delay x full, then linear)."""
    full = np.maximum(np.asarray(sub_full_q, dtype=F).reshape(-1, 1), F(1e-6))
    wait = np.clip(np.asarray(sub_delay, dtype=F).reshape(-1, 1), 0, 1 - 1e-6) * full
    t = (np.arange(weeks, dtype=F) / F(WEEKS_PER_Q)).reshape(1, -1)
    return np.clip((t - wait) / (full - wait), 0, 1).astype(F)


def cover(reroute, clocks: dict, weeks: int = WEEKS) -> np.ndarray:
    """1 - (1 - r R(w)) (1 - A(w)): rerouting and substitution, each on its own clock."""
    r = np.asarray(reroute, dtype=F).reshape(-1, 1)
    R = ramp_reroute(clocks["reroute_q"], weeks)
    A = ramp_sub(clocks["sub_full_q"], clocks["sub_delay"], weeks)
    return (1 - (1 - r * R) * (1 - A)).astype(F)


def missing(depth, share, reroute, clocks: dict, weeks: int = WEEKS) -> np.ndarray:
    """m = depth x china_share x (1 - cover): the missing share of normal use, by draw and week. depth and share are (draws,) or
    (draws, weeks) (a phase-in)."""
    d = np.asarray(depth, dtype=F)
    c = np.asarray(share, dtype=F)
    d = d.reshape(-1, 1) if d.ndim == 1 else d
    c = c.reshape(-1, 1) if c.ndim == 1 else c
    return np.clip(d * c * (1 - cover(reroute, clocks, weeks)), 0, 1).astype(F)


def drawdown(m: np.ndarray, S) -> np.ndarray:
    """Stock S (weeks of normal use) covers the missing rate until it is spent; then the shortfall is m. Exact within a week:
    shortfall_w = max(0, M_w - S) - max(0, M_{w-1} - S), M the cumulative missing."""
    S = np.asarray(S, dtype=np.float64).reshape(-1, 1)
    M = np.cumsum(m, axis=1, dtype=np.float64)
    over = np.maximum(M - S, 0.0)
    out = np.diff(over, axis=1, prepend=0.0)
    return np.clip(out, 0, 1).astype(F)


def named_first(short: np.ndarray, n) -> tuple[np.ndarray, np.ndarray]:
    """TAI-n: the shortfall M goes to the named share n of use first. (named loss share, others' loss share):
    named lose min(1, M / n), the others max(0, M - n) / (1 - n). n x named + (1 - n) x others = M."""
    n = np.clip(np.asarray(n, dtype=F).reshape(-1, 1), 0, 1)
    named = np.where(n > 0, np.minimum(1, short / np.maximum(n, F(1e-12))), 0).astype(F)
    others = np.where(n < 1, np.maximum(0, short - n) / np.maximum(1 - n, F(1e-12)), 0).astype(F)
    return named, others


def ration(short: np.ndarray, users: dict[str, np.ndarray], named: dict | None = None) -> tuple[dict[str, np.ndarray], np.ndarray]:
    """Each user's shortfall share of its use. Pro rata (default): every user with a positive share loses M (end-use shares decide
    membership only). With named = {"n": (draws,), "set": {users}} (TAI-n): the named buyers' use n sits first in the named-set users,
    up to their use share U (w = min(1, n / U) of each one's use is named); any excess n - U sits pro rata in the rest of the use (the
    other users and the use outside the user rows), w_o = max(0, n - U) / (1 - U). A user loses w x named + (1 - w) x others
    (named_first), so the use-weighted loss over all use is M.
    Returns ({user: draws x weeks}, outside): outside is the named use that lies outside the user rows, (n - U)+ (1 - T) / (1 - U)
    with T the users' total share (draws,); its loss is not priced."""
    n_draws = short.shape[0]
    out: dict[str, np.ndarray] = {}
    if not named:
        for j, u in users.items():
            member = (np.asarray(u) > 0).reshape(-1, 1)
            out[j] = np.where(member, short, 0).astype(F)
        return out, np.zeros(n_draws)
    L_n, L_o = named_first(short, named["n"])
    n = np.clip(np.asarray(named["n"], dtype=np.float64), 0, 1)
    U, T = np.zeros(n_draws), np.zeros(n_draws)
    for j, u in users.items():
        T = T + np.asarray(u, dtype=np.float64)
        if j in named["set"]:
            U = U + np.asarray(u, dtype=np.float64)
    w = np.where(U > 0, np.minimum(1.0, n / np.maximum(U, 1e-12)), 0.0).astype(F).reshape(-1, 1)
    excess = np.maximum(0.0, n - U)
    w_o = np.where(U < 1, np.minimum(1.0, excess / np.maximum(1 - U, 1e-12)), 0.0).astype(F).reshape(-1, 1)
    for j, u in users.items():
        member = (np.asarray(u) > 0).reshape(-1, 1)
        wj = w if j in named["set"] else w_o
        out[j] = np.where(member, wj * L_n + (1 - wj) * L_o, 0).astype(F)
    outside = excess * np.clip(1 - T, 0, 1) / np.maximum(1 - U, 1e-12)
    return out, np.where(U < 1, outside, 0.0)


def ration_scoped(short: np.ndarray, users: dict[str, np.ndarray], n, buyers: set,
                  parent: dict | None = None) -> tuple[dict[str, np.ndarray], np.ndarray]:
    """A buyer-scoped cut (D325 TAI-dc; D328 TAI-n and TAI-n-narrow): only the scoped buyers' use, a share n of the input's use, is
    cut; every other buyer keeps its supply. The scoped use sits in the users of `buyers` up to their use share U: each of them loses
    w x M on its whole use, w = min(1, n / U), where M is the shortfall share the cut leaves on the scoped use (the case's own missing
    rate after the stock); every other user loses 0, so nothing spills over. Returns ({user: draws x weeks}, outside): outside is the
    scoped use that lies outside the users of `buyers`, max(0, n - U) (draws,); its loss is not priced.
    The total missing use is the priced part of n x M (min(n, U) x M), never more than M.
    parent (D330): a case whose buyers are a subset of another's (TAI-n-narrow of TAI-n) takes w = min(w, w_parent), w_parent =
    min(1, n_parent / U_parent) the parent's own share over the parent's set, so no user loses more than under the parent; the
    subset's named use that the parent's allocation does not place in the subset's rows is not priced (in `outside`)."""
    n_draws = short.shape[0]
    n = np.clip(np.asarray(n, dtype=np.float64), 0, 1)
    U = np.zeros(n_draws)
    for j, u in users.items():
        if j in buyers:
            U = U + np.asarray(u, dtype=np.float64)
    w1 = np.where(U > 0, np.minimum(1.0, n / np.maximum(U, 1e-12)), 0.0)
    if parent is not None:
        n_p = np.clip(np.asarray(parent["n"], dtype=np.float64), 0, 1)
        U_p = np.zeros(n_draws)
        for j, u in users.items():
            if j in parent["set"]:
                U_p = U_p + np.asarray(u, dtype=np.float64)
        w1 = np.minimum(w1, np.where(U_p > 0, np.minimum(1.0, n_p / np.maximum(U_p, 1e-12)), 0.0))
    w = w1.astype(F).reshape(-1, 1)
    out: dict[str, np.ndarray] = {}
    for j, u in users.items():
        member = (np.asarray(u) > 0).reshape(-1, 1)
        out[j] = np.where(member, w * short, 0).astype(F) if j in buyers else np.zeros_like(short, dtype=F)
    return out, np.maximum(0.0, n - w1 * U)


def value_ration(short: np.ndarray, users: dict[str, np.ndarray], value: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """magnet_ration value (named variant; S6/magnet_ration/PLAN.md): the missing use T = M x sum_j u_j, the same quantity pro rata takes
    from the users, falls on them in order of their value per unit of use v_j / u_j, lowest first: each loses its whole use in turn,
    the marginal one in part, sh_j = clip((T - U_<j) / u_j, 0, 1). By draw (the order may differ by draw) and week."""
    names = [j for j, u in users.items() if np.any(np.asarray(u) > 0)]
    out = {j: np.zeros_like(short, dtype=F) for j in users}
    if not names:
        return out
    u = np.stack([np.asarray(users[j], dtype=np.float64) for j in names], axis=1)                  # (n, J)
    v = np.stack([np.asarray(value[j], dtype=np.float64) for j in names], axis=1)
    per = np.where(u > 0, v / np.where(u > 0, u, 1.0), np.inf)
    order = np.argsort(per, axis=1, kind="stable")                                                  # lowest value per unit first
    us = np.take_along_axis(u, order, axis=1)
    before = np.cumsum(us, axis=1) - us                                                              # U_<j in the order
    T = np.asarray(short, dtype=np.float64) * u.sum(axis=1, keepdims=True)                           # (n, W)
    for pos in range(len(names)):
        idx = order[:, pos]
        uj = us[:, pos:pos + 1]
        shj = np.where(uj > 0, np.clip((T - before[:, pos:pos + 1]) / np.where(uj > 0, uj, 1.0), 0.0, 1.0), 0.0)
        for jj, name in enumerate(names):
            sel = (idx == jj).reshape(-1, 1)
            out[name] = np.where(sel, shj, out[name]).astype(F)
    return out
