"""The H200 release state (D-RS-FILL237-01): a one-off licensed chip stock released with the fold, landing over four quarters, before
the licensed cap. It lands once, the cap clips it, other states are bit-identical, and the batch block equals the per-draw block."""

import functools

import numpy as np

from model import batch, bchina, china
from model.china import licensed_stock_flow

STATE, FOLD = "match_ndaa10323_fold_h200", "match_ndaa10323_fold"


@functools.cache
def _setup():
    from grid import build as gb

    cfg, table, grid, lib = gb.setup()
    return gb, cfg, table, grid, lib


def _inputs(pid):
    gb, cfg, _, _, lib = _setup()
    mi = gb._mi(lib, pid)
    # D-PILZ-MERGE-H200-05: these tests pin the release-state rules of FILL237/238, made before the Hong Kong H200 landing became the
    # default; they run in that state (licensed_hk_stock off). The landing itself is tests/test_pilz_merge_h200.py's.
    return dict(mi.c_A), dict(cfg, model=dict(cfg["model"], licensed_hk_stock="off", **mi.cfg_model))


@functools.cache
def _draws(n=60, seed=3):
    gb, cfg, table, _, _ = _setup()
    return gb.batch_P(table, cfg, seed, n)


def test_flow_lands_once_from_the_first_eased_step():
    T, dt = 20, 1.0
    eased = np.zeros((3, T), bool)
    eased[0, 5:] = True
    eased[1, 12:] = True  # run 2: never eased
    f = licensed_stock_flow(eased, np.array([0.8, 0.4, 0.9]), 4, dt)
    assert np.allclose((f * dt).sum(axis=1), [0.8, 0.4, 0.0])
    assert np.flatnonzero(f[0]).tolist() == [5, 6, 7, 8] and np.flatnonzero(f[1]).tolist() == [12, 13, 14, 15]
    assert not f[2].any()
    g = licensed_stock_flow(eased[0], 0.8, 4, 0.5)  # a per-draw (T,) call, half-quarter steps
    assert np.isclose((g * 0.5).sum(), 0.8) and np.flatnonzero(g).tolist() == [5, 6, 7, 8]


def test_only_the_h200_state_carries_the_key():
    gb, _, _, _, lib = _setup()
    have = [p for p in lib.ids(kind="policy") if any(k.startswith("licensed_stock") for k in gb._mi(lib, p).c_A)]
    assert have == sorted([STATE, "ndaa_fy27_final_h200"])  # D-RS-FILL238-02 adds the H200 release on its own (no fold)
    c_h, _ = _inputs(STATE)
    c_f, _ = _inputs(FOLD)
    assert {k: v for k, v in c_h.items() if not k.startswith("licensed_stock")} == c_f
    assert c_h["licensed_stock"] == "h200.hk_stock_m" and c_h["licensed_stock_per_unit"] == "conv.h100e_per_h200" and c_h["licensed_stock_land_q"] == 4


def _runs(P, c_A, cfg):
    _, _, _, grid, _ = _setup()
    from model import bseries

    Pd = bseries.derived(P, cfg)
    base = bchina.simulate(Pd, cfg, grid)
    return bchina.simulate(Pd, cfg, grid, c_A, base=base), Pd


def _flows(P, c_A, cfg):
    """(run, licensed stream after the cap, the cap, derived draws) with model.debug_licensed_flow on (D-RS-FILL237-01a/01d); the run
    also carries licensed_precap, licensed_realized (after the demand-response loop) and licensed_eased."""
    cfg = dict(cfg, model=dict(cfg["model"], debug_licensed_flow=True))
    r, Pd = _runs(P, c_A, cfg)
    assert r["licensed_flow"] is not None, "the licensed cap did not run (licensed_cap all, licensed_state mixed are the defaults)"
    return r, np.asarray(r["licensed_flow"]), np.asarray(r["licensed_cap"]), Pd


def _windows(P):
    """Both runs, their capped streams, the cap, which runs fold, the landing window in steps and the grid."""
    _, _, _, grid, _ = _setup()
    c_h, cfg = _inputs(STATE)
    c_f, _ = _inputs(FOLD)
    h, Lh, cap, Pd = _flows(P, c_h, cfg)
    f, Lf, _, _ = _flows(P, c_f, cfg)
    fold = np.asarray(Pd["fold.u"]) < np.asarray(Pd["fold.prob"])
    return h, f, Lh, Lf, cap, fold, grid.steps(c_h["licensed_stock_land_q"]), grid, Pd


def test_lands_netted_from_the_first_eased_step_in_a_model_run():
    """(i, D-RS-FILL237-01d (2)) In a model run: the eased steps are the fold runs' (none elsewhere); the H200 state's licensed stream
    before the cap is exactly max(the fold's scheduled stream, the draw's stock x conv.h100e_per_h200 / the cap's unit spread over the
    four quarters from the first eased step): the stock lands in those quarters only, in place of the scheduled flow, not on top."""
    from model.china import nonfab_unit

    h, f, _, _, _, fold, n_land, grid, Pd = _windows(_draws())
    eased = np.asarray(h["licensed_eased"])
    assert np.array_equal(eased, np.asarray(f["licensed_eased"]))
    assert np.array_equal(eased.any(axis=1), fold) and fold.any() and (~fold).any()
    _, cap_unit = nonfab_unit(Pd, _inputs(STATE)[1])
    stock_q = np.asarray(Pd["h200.hk_stock_m"]) * np.asarray(Pd["conv.h100e_per_h200"]) / np.asarray(cap_unit)
    e0 = np.where(fold, eased.argmax(axis=1), eased.shape[1])
    steps = np.arange(eased.shape[1])
    on = (steps >= e0[:, None]) & (steps < e0[:, None] + n_land)
    flow = on * (stock_q / (n_land * grid.dt_q))[:, None]
    pre_h, pre_f = np.asarray(h["licensed_precap"]), np.asarray(f["licensed_precap"])
    assert np.allclose(pre_h, np.maximum(pre_f, flow), rtol=1e-12, atol=0)
    assert np.array_equal(pre_h[~on], pre_f[~on])  # outside the window: the scheduled flow
    assert np.array_equal(np.asarray(h["C"])[~fold], np.asarray(f["C"])[~fold])  # no fold, no release: bit-identical
    landed = ((pre_h - pre_f) * grid.dt_q).sum(axis=1)
    assert np.all(landed <= stock_q + 1e-12) and np.all(landed[~fold] == 0) and np.any(landed[fold] > 0)
    assert np.all(landed[fold] < stock_q[fold] + 1e-12)  # netted: never more than the stock


def test_realized_cumulative_licensed_never_exceeds_the_cap():
    """(ii, D-RS-FILL237-01d (2)) The licensed stream as REALIZED after the demand-response loop (the H200s, the scheduled flow and
    any response), cumulated, never exceeds the cap, any run, any step; on the numba kernel and the numpy loop alike."""
    from model import bchina_jit

    _, _, _, grid, _ = _setup()
    c_h, cfg = _inputs(STATE)
    assert cfg["model"].get("demand_response") in ("on", True)
    for P in (_draws(), dict(_draws(), **{"nonfab.licensed.cap": np.asarray(_draws()["nonfab.licensed.cap"]) * 0.3})):
        h, _, cap, _ = _flows(P, c_h, cfg)
        R = np.asarray(h["licensed_realized"])
        cum = np.cumsum(R * grid.dt_q, axis=1)
        assert np.all(cum <= cap + 1e-9), float(np.max(cum - cap))
        on = bchina_jit.ON
        try:
            bchina_jit.ON = False
            hn, _, _, _ = _flows(P, c_h, cfg)
        finally:
            bchina_jit.ON = on
        assert np.allclose(np.asarray(hn["licensed_realized"]), R, rtol=1e-12, atol=1e-15)


def test_stock_at_each_landing_quarter_at_least_the_fold():
    """(iii, D-RS-FILL237-01b) (a) In each landing quarter the cumulative realized licensed inflow is at least the fold's, every fold
    run. (b) Where the cap is not reached inside the window, the stock is at least the fold's at each landing quarter. Runs whose cap
    is reached inside the window are counted and their stock differences reported, not asserted."""
    h, f, Lh, Lf, cap, fold, n_land, grid, _ = _windows(_draws())
    Ch, Cf = np.asarray(h["C"]), np.asarray(f["C"])
    Rh, Rf = np.asarray(h["licensed_realized"]), np.asarray(f["licensed_realized"])
    cum_h, cum_f = np.cumsum(Rh * grid.dt_q, axis=1), np.cumsum(Rf * grid.dt_q, axis=1)
    eased = np.asarray(h["licensed_eased"])
    free, bound = 0, []
    for i in np.flatnonzero(fold):
        e0 = int(eased[i].argmax())
        w = slice(e0, min(e0 + n_land, Ch.shape[1]))
        if not np.any(Lh[i, w] > Lf[i, w]):  # netted to nothing (the scheduled flow at or above the stock's rate) or no room
            continue
        assert np.all(cum_h[i, w] >= cum_f[i, w] - 1e-12), i  # (a)
        if np.any(cap[i, w] - np.cumsum(Lh[i] * grid.dt_q)[w] <= 1e-12):
            bound.append(float((Ch[i, w] - Cf[i, w]).min()))
            continue
        assert np.all(Ch[i, w] >= Cf[i, w] - 1e-12), i  # (b)
        free += 1
    assert free > 0
    print(f"landing windows with room: {free}; cap reached inside the window: {len(bound)}, worst stock difference {min(bound) if bound else 0.0:.5f}")


def test_end_difference_reported():
    """(iv) The end-of-horizon difference against the fold is reported, not asserted positive (the cap may let the stock displace
    later licensed chips: D-RS-FILL237-01a)."""
    h, f, _, _, _, fold, _, _, _ = _windows(_draws())
    d = (np.asarray(h["C"]) - np.asarray(f["C"]))[fold, -1]
    assert np.all(np.isfinite(d))
    print(
        f"H200 end-of-horizon C difference vs fold (fold runs {fold.sum()}): median {np.median(d):.3f}, "
        f"p5 {np.quantile(d, 0.05):.3f}, p95 {np.quantile(d, 0.95):.3f}, lower in {(d < 0).sum()}"
    )


def test_zero_stock_and_a_full_cap_change_nothing():
    P = _draws()
    c_h, cfg = _inputs(STATE)
    c_f, _ = _inputs(FOLD)
    f, _ = _runs(P, c_f, cfg)
    z, _ = _runs(P, dict(c_h, licensed_stock=0.0), cfg)
    assert np.array_equal(np.asarray(z["C"]), np.asarray(f["C"]))
    P0 = dict(P, **{"nonfab.licensed.cap": np.zeros(batch.size(P))})  # the cap already used: nothing more is let in
    h0, _ = _runs(P0, c_h, cfg)
    f0, _ = _runs(P0, c_f, cfg)
    assert np.array_equal(np.asarray(h0["C"]), np.asarray(f0["C"]))


def test_stock_is_drawn_per_run_within_the_range_with_the_pert_central():
    """D-RS-FILL237-01c: licensed_stock reads h200.hk_stock_m, drawn per run within [0.4, 0.7] M H200 with the PERT central (mode 0.5,
    mean (0.4 + 4 x 0.5 + 0.7) / 6)."""
    gb, cfg, table, _, _ = _setup()
    assert table.loc["h200.hk_stock_m", ["value_low", "value_central", "value_high"]].astype(float).tolist() == [0.4, 0.5, 0.7]
    x = np.asarray(gb.batch_P(table, cfg, 1, 4000)["h200.hk_stock_m"], dtype=float)
    assert x.shape == (4000,) and np.unique(x).size > 3000
    assert x.min() >= 0.4 and x.max() <= 0.7
    assert abs(x.mean() - (0.4 + 4 * 0.5 + 0.7) / 6) < 0.005
    h, edges = np.histogram(x, bins=12, range=(0.4, 0.7))
    assert 0.475 <= edges[np.argmax(h)] <= 0.525  # the mode at the central


def test_batch_equals_per_draw():
    _, _, _, grid, _ = _setup()
    from model import bseries

    c_h, cfg = _inputs(STATE)
    P = _draws(8, 5)
    Pd = bseries.derived(P, cfg)
    bb = bchina.simulate(Pd, cfg, grid)
    sb = bchina.simulate(Pd, cfg, grid, c_h, base=bb)
    for i in range(8):
        d = batch.draw(Pd, i)
        base = china.simulate(d, cfg, grid)
        r = china.simulate(d, cfg, grid, c_h, base=base)
        assert np.allclose(np.asarray(sb["C"])[i], np.asarray(r["C"]), rtol=0, atol=0), i
