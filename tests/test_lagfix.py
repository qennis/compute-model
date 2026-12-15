"""D-RS-LAGFIX-01: the delay lookup (bseries.lag, phase2.lag) reads the reference's running max on the lag side, and below a
dipped reference dates the level gap at t with g_back (censored). Monotone references are unchanged (bar 1); the scalar and
the vectorised function agree draw by draw (bar 2)."""

import numpy as np

from model import bseries, phase2
from model.bseries import CAP_Q, _pymax, _squares


# --- frozen copies of the functions before D-RS-LAGFIX-01 (integration 8d38915a) -------------------------------------------


def _old_phase2_lag(cs, c0, basis="level"):
    n = len(c0)
    x0, xs = np.log(np.maximum(c0, 1e-300)), np.log(np.maximum(cs, 1e-300))
    moved = np.abs(xs - x0) > 1e-12
    off = phase2.falls_out(x0) if basis == "falls_out" else None
    if off is not None:
        x0, xs = x0 + off, xs + off
    g_back = max((x0[4] - x0[0]) / 4.0, (x0[-1] - x0[0]) / (n - 1), 1e-3)
    g_fwd = max((x0[-1] - x0[-5]) / 4.0, 1e-3)
    out, below = np.zeros(n), np.zeros(n, bool)
    for t in np.flatnonzero(moved):
        x = xs[t]
        if x < x0[t]:
            hit = np.flatnonzero(x0[:t] <= x)
            if hit.size:
                s = hit[-1]
                tp = s + (x - x0[s]) / (x0[s + 1] - x0[s])
            else:
                tp, below[t] = (x - x0[0]) / g_back, True
        else:
            hit = np.flatnonzero(x0[t + 1 :] >= x)
            if hit.size:
                s = t + 1 + hit[0]
                tp = s - (x0[s] - x) / (x0[s] - x0[s - 1])
            else:
                tp = n - 1 + (x - x0[-1]) / g_fwd
        out[t] = t - tp
    return np.clip(out, -CAP_Q, CAP_Q), below


def _old_bseries_lag(cs, c0, basis="level"):
    cs, c0 = np.atleast_2d(np.asarray(cs, dtype=float)), np.atleast_2d(np.asarray(c0, dtype=float))
    cs, c0 = np.broadcast_arrays(cs, c0)
    N, n = c0.shape
    x0, xs = np.log(np.maximum(c0, 1e-300)), np.log(np.maximum(cs, 1e-300))
    act = np.abs(xs - x0) > 1e-12
    off = bseries.falls_out(x0) if basis == "falls_out" else None
    if off is not None:
        x0, xs = x0 + off, xs + off
    g_back = _pymax((x0[:, 4] - x0[:, 0]) / 4.0, (x0[:, -1] - x0[:, 0]) / (n - 1), 1e-3)[:, None]
    g_fwd = _pymax((x0[:, -1] - x0[:, -5]) / 4.0, 1e-3)[:, None]
    down = xs < x0
    t = np.arange(n)
    _squares(n)
    E, L, TB, TF = bseries._EARLIER[n], bseries._LATER[n], bseries._TB[n], bseries._TF[n]
    s_back, s_fwd = np.full((N, n), -1), np.full((N, n), n)
    rb = np.flatnonzero((act & down).any(axis=1))
    rf = np.flatnonzero((act & ~down).any(axis=1))
    if rb.size:
        s_back[rb] = np.where(E & (x0[rb, None, :] <= xs[rb, :, None]), TB, np.int16(-1)).max(axis=2)
    if rf.size:
        s_fwd[rf] = np.where(L & (x0[rf, None, :] >= xs[rf, :, None]), TF, np.int16(n)).min(axis=2)
    rows = np.arange(N)[:, None]
    with np.errstate(all="ignore"):
        sb = np.clip(s_back, 0, n - 2)
        tp_back = sb + (xs - x0[rows, sb]) / (x0[rows, sb + 1] - x0[rows, sb])
        tp_below = (xs - x0[:, :1]) / g_back
        sf = np.clip(s_fwd, 1, n - 1)
        tp_fwd = sf - (x0[rows, sf] - xs) / (x0[rows, sf] - x0[rows, sf - 1])
        tp_end = n - 1 + (xs - x0[:, -1:]) / g_fwd
    tp = np.where(down, np.where(s_back >= 0, tp_back, tp_below), np.where(s_fwd < n, tp_fwd, tp_end))
    out = np.where(act, t[None, :] - tp, 0.0)
    below = act & down & (s_back < 0)
    return np.clip(out, -CAP_Q, CAP_Q), below


# --- paths --------------------------------------------------------------------------------------------------------------------


def _monotone(rng, N, n=17):
    g = rng.uniform(0.0, 0.12, (N, n - 1)) * (rng.random((N, n - 1)) > 0.1)  # some flat quarters
    c0 = np.exp(np.concatenate((np.zeros((N, 1)), np.cumsum(g, axis=1)), axis=1)) * rng.uniform(0.5, 5.0, (N, 1))
    cs = c0 * np.exp(rng.normal(-0.15, 0.25, (N, n)) * (rng.random((N, n)) > 0.2))
    cs[:, :2] = np.where(rng.random((N, 1)) < 0.5, c0[:, :2], cs[:, :2])  # pre-cut quarters equal to the reference
    return cs, c0


def _dipping(rng, N, n=17):
    g = rng.normal(0.05, 0.06, (N, n - 1))  # rises with falls
    g[:, rng.integers(0, n - 1, N)] -= rng.uniform(0.0, 0.1, N)
    c0 = np.exp(np.concatenate((np.zeros((N, 1)), np.cumsum(g, axis=1)), axis=1))
    cs = c0 * np.exp(rng.normal(-0.1, 0.2, (N, n)) * (rng.random((N, n)) > 0.2))
    return cs, c0


def _close(a, b):
    return np.allclose(a, b, rtol=0.0, atol=1e-12, equal_nan=True)


def _lagfix06_cells(cs, c0, basis="level"):
    """Cells D-RS-LAGFIX-06 / -06a / -06b may move (N x n): lag cells below the start (rule (i)) or at a quarter t with a near-flat
    reference quarter anywhere in [1, t] (a superset of rule (ii'')'s span), on the path lag searches. The old == new comparisons
    below are narrowed to the other cells (D-RS-LAGFIX-06c)."""
    cs, c0 = np.atleast_2d(cs), np.atleast_2d(c0)
    x0, xs = np.log(np.maximum(c0, 1e-300)), np.log(np.maximum(cs, 1e-300))
    N, n = x0.shape
    if basis == "falls_out":
        off = bseries.falls_out(x0, _pymax((x0[:, 4] - x0[:, 0]) / 4.0, (x0[:, -1] - x0[:, 0]) / (n - 1), 1e-3))
        if off is not None:
            x0, xs = x0 + off, xs + off
    g_avg = np.maximum((x0[:, -1] - x0[:, 0]) / (n - 1), 1e-3)[:, None]
    k = np.arange(1, n)
    m = np.minimum(k + 4, n - 1)
    with np.errstate(all="ignore"):
        g_next = (x0[:, m] - x0[:, k]) / (m - k)
    flat = (np.diff(x0, axis=1) < 0.5 * np.minimum(g_avg, g_next)) & (k < n - 1)
    anyflat = np.zeros((N, n), bool)
    anyflat[:, 1:] = np.logical_or.accumulate(flat, axis=1)
    _, below = bseries.lag(cs, c0, basis)
    return (xs < x0) & (below | anyflat)


# --- the dip ------------------------------------------------------------------------------------------------------------------


def _dip_case():
    n = 17
    x0 = 0.06 * np.arange(n, dtype=float)
    x0[1:] += np.log(0.97) - 0.06  # quarter 1: the reference falls 3% ...
    x0[2:] += 0.06  # ... and grows on from there
    xs = x0.copy()
    xs[1:] += np.log(0.985)  # the package 1.5% below it from quarter 1
    return np.exp(xs), np.exp(x0)


def test_dip_reads_a_small_censored_delay():
    cs, c0 = _dip_case()
    d, b = phase2.lag(cs, c0)
    od, _ = _old_phase2_lag(cs, c0)
    x0 = np.log(c0)
    g_back = max((x0[4] - x0[0]) / 4.0, (x0[-1] - x0[0]) / 16, 1e-3)
    assert b[1] and 0.0 < d[1] < 0.5  # under 1.5 months
    assert abs(d[1] - (-np.log(0.985)) / g_back) < 1e-12  # the 1.5% gap at the back growth rate
    assert od[1] > d[1] + 0.3  # the old reading counted the dip
    bd, bb = bseries.lag(cs[None, :], c0[None, :])
    assert _close(bd[0], d) and (bb[0] == b).all()


# --- bar 1: monotone references unchanged -------------------------------------------------------------------------------------


def test_monotone_references_unchanged():
    rng = np.random.default_rng(20261209)
    cs, c0 = _monotone(rng, 400)
    for basis in ("level", "falls_out"):
        keep = ~_lagfix06_cells(cs, c0, basis)  # D-RS-LAGFIX-06c: the cells -06 leaves alone
        assert keep.sum() > 0.25 * keep.size
        nd, nb = bseries.lag(cs, c0, basis)
        od, ob = _old_bseries_lag(cs, c0, basis)
        assert _close(nd[keep], od[keep]) and (nb == ob).all()
        for i in range(len(c0)):
            pd_, pb = phase2.lag(cs[i], c0[i], basis)
            qd, qb = _old_phase2_lag(cs[i], c0[i], basis)
            assert _close(pd_[keep[i]], qd[keep[i]]) and (pb == qb).all()


def test_monotone_prefix_unchanged():
    """A quarter whose reference is non-decreasing on [0, t] keeps its old value even if the reference falls later."""
    rng = np.random.default_rng(7)
    cs, c0 = _dipping(rng, 300)
    nd, nb = bseries.lag(cs, c0)
    od, ob = _old_bseries_lag(cs, c0)
    mono = np.ones(c0.shape, bool)
    mono[:, 1:] = np.logical_and.accumulate(np.diff(np.log(c0), axis=1) >= 0, axis=1)
    mono &= ~_lagfix06_cells(cs, c0)  # D-RS-LAGFIX-06c: the cells -06 leaves alone
    assert mono.sum() > 0 and (~mono).sum() > 0
    assert _close(nd[mono], od[mono]) and (nb[mono] == ob[mono]).all()


# --- bar 2: parity on non-monotone references --------------------------------------------------------------------------------


def test_parity_non_monotone():
    rng = np.random.default_rng(11)
    for maker in (_dipping, _monotone):
        cs, c0 = maker(rng, 300)
        for basis in ("level", "falls_out"):
            bd, bb = bseries.lag(cs, c0, basis)
            for i in range(len(c0)):
                pd_, pb = phase2.lag(cs[i], c0[i], basis)
                assert _close(bd[i], pd_) and (bb[i] == pb).all(), (maker.__name__, basis, i)


def test_leads_unchanged():
    rng = np.random.default_rng(3)
    cs, c0 = _dipping(rng, 300)
    nd, _ = bseries.lag(cs, c0)
    od, _ = _old_bseries_lag(cs, c0)
    lead = np.log(np.maximum(cs, 1e-300)) >= np.log(np.maximum(c0, 1e-300))
    assert _close(nd[lead], od[lead])


# --- falls_out ---------------------------------------------------------------------------------------------------------------


def _fall_before_rise(c0):
    """Rows whose reference falls before its first rise (D-RS-LAGFIX-02 changes only these under falls_out)."""
    inc = np.diff(np.log(np.atleast_2d(c0)), axis=1)
    first_rise = np.where((inc > 0).any(1), (inc > 0).argmax(1), inc.shape[1])
    first_fall = np.where((inc < 0).any(1), (inc < 0).argmax(1), inc.shape[1])
    return first_fall < first_rise


def test_falls_out_basis():
    """Under falls_out the shifted reference never falls, so LAGFIX-01 leaves falls_out cells as they were; LAGFIX-02 changes only
    rows whose reference falls before its first rise (narrowed to those rows' complement, as D-RS-LAGFIX-02 bar 3 states)."""
    rng = np.random.default_rng(5)
    cs, c0 = _dipping(rng, 200)
    keep = ~_fall_before_rise(c0)
    assert keep.sum() > 0 and (~keep).sum() > 0
    k6 = ~_lagfix06_cells(cs, c0, "falls_out") & keep[:, None]  # D-RS-LAGFIX-06c: and the cells -06 leaves alone
    assert k6.sum() > 0
    nd, nb = bseries.lag(cs, c0, "falls_out")
    od, ob = _old_bseries_lag(cs, c0, "falls_out")
    assert _close(nd[k6], od[k6]) and (nb[keep] == ob[keep]).all()
    for i in range(len(c0)):
        pd_, pb = phase2.lag(cs[i], c0[i], "falls_out")
        assert np.array_equal(pd_, nd[i]) and np.array_equal(pb, nb[i])
        if keep[i]:
            qd, qb = _old_phase2_lag(cs[i], c0[i], "falls_out")
            assert np.array_equal(pd_[k6[i]], qd[k6[i]]) and np.array_equal(pb, qb)


# --- D-RS-LAGFIX-02: a fall before any rise is carried at g_back under falls_out -----------------------------------------------


def test_first_quarter_dip_falls_out():
    cs, c0 = _dip_case()  # reference falls 3% in quarter 1, before any rise
    x0 = np.log(c0)
    g0 = max((x0[4] - x0[0]) / 4.0, (x0[-1] - x0[0]) / 16, 1e-3)
    off = phase2.falls_out(x0, g0)
    assert abs(off[1] - (g0 - (x0[1] - x0[0]))) < 1e-15  # carried at g_back, not 1e-3
    assert np.allclose(phase2.falls_out(x0), np.r_[0.0, np.full(16, 1e-3 - (x0[1] - x0[0]))])  # the default is as before
    d, b = phase2.lag(cs, c0, "falls_out")
    od, _ = _old_phase2_lag(cs, c0, "falls_out")
    assert od[1] > 1.0  # the 1e-3 carry read over a quarter
    xs1, x01 = np.log(cs[1]) + off[1], x0[1] + off[1]
    assert 0.0 < d[1] < 0.5 and abs(d[1] - (x01 - xs1) / g0) < 1e-9  # the 1.5% gap at the carried rise
    assert np.all(d[2:] <= od[2:] + 1e-12)
    bd, bb = bseries.lag(cs[None, :], c0[None, :], "falls_out")
    assert np.array_equal(bd[0], d) and np.array_equal(bb[0], b)


def test_first_dip_parity_and_others_unchanged():
    rng = np.random.default_rng(29)
    N, n = 400, 17
    g = rng.normal(0.06, 0.04, (N, n - 1))
    dip = rng.random(N) < 0.5
    g[dip, 0] = -rng.uniform(0.005, 0.15, dip.sum())  # a first-quarter dip in half the rows
    g[dip, 1:3] = np.abs(g[dip, 1:3])
    c0 = np.exp(np.concatenate((np.zeros((N, 1)), np.cumsum(g, axis=1)), axis=1))
    cs = c0 * np.exp(-np.abs(rng.normal(0.02, 0.05, (N, n))) * (np.arange(n) >= 1))
    for basis in ("level", "falls_out"):
        bd, bb = bseries.lag(cs, c0, basis)
        for i in range(N):
            pd_, pb = phase2.lag(cs[i], c0[i], basis)
            assert np.array_equal(bd[i], pd_) and np.array_equal(bb[i], pb), (basis, i)
    keep = ~_fall_before_rise(c0)
    assert keep.any() and (~keep[dip]).all()
    od, ob = _old_bseries_lag(cs, c0, "falls_out")
    nd, nb = bseries.lag(cs, c0, "falls_out")
    k6 = ~_lagfix06_cells(cs, c0, "falls_out")  # D-RS-LAGFIX-06c: the cells -06 leaves alone
    assert (k6 & keep[:, None]).sum() > 0 and (k6 & ~keep[:, None]).sum() > 0
    assert np.array_equal(nd[keep][k6[keep]], od[keep][k6[keep]]) and np.array_equal(nb[keep], ob[keep])
    assert (np.abs(nd[~keep][k6[~keep]] - od[~keep][k6[~keep]]) > 1e-9).any()


def test_cap_clip():
    cs, c0 = _dip_case()
    cs = cs * np.r_[1.0, np.full(16, 1e-30)]
    d, _ = phase2.lag(cs, c0)
    bd, _ = bseries.lag(cs[None, :], c0[None, :])
    assert d.max() == CAP_Q and _close(bd[0], d)
