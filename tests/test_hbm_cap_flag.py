"""model.hbm_cap (D-RS-HBM-01): default on leaves every number byte-unchanged; off takes the HBM groups out of the chain's
bottleneck, so China's AI-chip output is at least the default's in every draw and quarter, and above it where the HBM chain binds;
the logic chain and the HBM chain's own capacity at t=0 are untouched. Batch numpy path, jit kernels and the per-draw china.simulate."""

import functools

import numpy as np
import pytest

from model import batch, bchina, bchina_jit, china
from tests.test_batch_china import _canonical, _diff, _sampled, _setup, _take

LABEL = "robustness default min"


@functools.cache
def _base():
    cfg, _, grid = _setup()
    c, _ = _canonical()[LABEL]
    return c, grid, _sampled(c, 6, 17)


def _with(c, v):
    return dict(c, model=dict(c["model"], hbm_cap=v))


def _run(c, grid, P, jit_on):
    try:
        bchina_jit.ON = jit_on
        return bchina.simulate(P, c, grid, full=True)
    finally:
        bchina_jit.ON = True


@functools.cache
def _off(jit_on):
    c, grid, P = _base()
    return _run(_with(c, False), grid, P, jit_on)  # YAML reads `off` as False (grid.build --set-model hbm_cap=off)


@functools.cache
def _default(jit_on):
    c, grid, P = _base()
    assert "hbm_cap" not in c["model"]
    return _run(c, grid, P, jit_on)


@pytest.mark.parametrize("jit_on", [True, False])
def test_default_byte_identical(jit_on):
    c, grid, P = _base()
    d = _default(jit_on)
    for v in ("on", True):
        assert not _diff(_run(_with(c, v), grid, P, jit_on), d)


def test_default_byte_identical_per_draw():
    c, grid, P = _base()
    i = 0
    assert not _diff(china.simulate(batch.draw(P, i), _with(c, "on"), grid), china.simulate(batch.draw(P, i), c, grid))


def test_off_raises_output_and_paths_agree():
    c, grid, P = _base()
    d, o = _default(True), _off(True)
    assert not _diff(_off(False), o), "hbm_cap off: the jit kernels and the numpy path differ"
    a, b = np.asarray(d["chip_rate"]), np.asarray(o["chip_rate"])
    assert (b >= a * (1 - 1e-12)).all()  # never below the default (float noise only)
    # a draw whose weakest group at t=0 is an HBM one can still be unchanged (the memory tiers fill the gap); the quarter-level test
    # of strictly more output where the HBM side binds is the per-draw one below
    assert (np.asarray(P["hbm.headroom"]) < 1).any()
    assert (b > a * (1 + 1e-6)).any(), "hbm_cap off changed nothing"


def test_off_per_draw_matches_batch_and_rises_where_hbm_binds():
    """china.simulate under off: equal to the batch draw bit for bit; in every quarter where the default's HBM side (the weakest HBM
    group plus the outside memory) is strictly below the weakest logic group, the output is strictly above the default's."""
    c, grid, P = _base()
    o = _off(True)
    hits = 0
    for i in range(2):
        r0 = china.simulate(batch.draw(P, i), c, grid)
        r1 = china.simulate(batch.draw(P, i), _with(c, "off"), grid)
        assert not _diff(_take(o, i), r1)
        assert all(s != "hbm" for s in r1["side"])
        a, b = np.asarray(r0["chip_rate"]), np.asarray(r1["chip_rate"])
        assert (b >= a * (1 - 1e-12)).all()
        for t, s in enumerate(r0["side"]):
            if s == "hbm":
                hits += 1
                assert b[t] > a[t]
    assert hits


def test_non_hbm_paths_unchanged():
    """The HBM chain's own capacity (H) and the logic chain's capacity (W_L) at t=0, and the whole output of any draw where the HBM chain
    never binds (the same chip rate in every quarter), do not move."""
    d, o = _default(True), _off(True)
    for k in ("H", "W_L"):
        np.testing.assert_allclose(np.asarray(o[k])[:, 0], np.asarray(d[k])[:, 0], rtol=1e-12, atol=0)
    same = (np.asarray(o["chip_rate"]) == np.asarray(d["chip_rate"])).all(axis=1)  # bit-equal in every quarter
    assert same.any()
    for i in np.flatnonzero(same):
        assert not _diff(_take(o, int(i)), _take(d, int(i)))


# D-RS-HBM-01a: the t=0 calibration stays on the capped basis; hbm_cap acts in the loop only


@functools.cache
def _lead():
    from model.core import apply_overrides, load_params, make_grid, sample, sampling_args
    from pipeline.restructure import policy_run as pr

    cfg = pr.lead_cfg()
    cfg = dict(cfg, model=dict(cfg["model"], stock_def="all"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    names, X = sample(table, 12, 1, *sampling_args(cfg))
    return cfg, make_grid(cfg["horizon"]), batch.values_batch(table, names, X)


def test_lead_levels_off_at_least_on_and_start_stock_equal():
    """The lead config under stock_def=all, on the M H100e basis the export uses (pipeline.levels.china._to_mh, each run by its own
    rate0): rate0 and the end-2026 stock equal off vs on; output off >= on in every draw and quarter, and strictly above it in every
    quarter where the per-draw run's HBM side binds."""
    from pipeline.levels import china as lv

    cfg, grid, P = _lead()
    N = batch.size(P)
    r = {v: _run(_with(cfg, v), grid, P, True) for v in ("on", False)}
    a, b = r["on"], r[False]
    assert np.array_equal(np.asarray(a["rate0"]), np.asarray(b["rate0"]))
    mh = {v: {k: lv._to_mh(z[k], z, z, P, N) for k in ("chip_rate", "N_Z")} for v, z in r.items()}
    np.testing.assert_allclose(mh[False]["N_Z"][:, 0], mh["on"]["N_Z"][:, 0], rtol=1e-12, atol=0)
    x, y = mh["on"]["chip_rate"], mh[False]["chip_rate"]
    assert (y >= x * (1 - 1e-12)).all()
    assert (mh[False]["N_Z"] >= mh["on"]["N_Z"] * (1 - 1e-12)).all()
    hits = 0
    for i in range(N):
        side = china.simulate(batch.draw(P, i), cfg, grid)["side"]
        for t, s in enumerate(side):
            if s == "hbm":
                hits += 1
                assert y[i, t] > x[i, t], (i, t)
    assert hits


def test_off_scenario_jit_numpy_per_draw():
    """A controls scenario (the canonical default's allied texts) under off: jit = numpy = per-draw."""
    from tests.test_batch_china import _check
    from model import phase2

    c, grid, P = _base()
    _, scen = _canonical()[LABEL]
    c = _with(c, False)
    names = [a for a in scen if a is not None][:2]
    assert names
    assert not _check(c, grid, P, names)
    allied = phase2.specs(c)[0]
    bb = {on: _run(c, grid, P, on) for on in (True, False)}
    for a in names:
        s = {}
        for on in (True, False):
            try:
                bchina_jit.ON = on
                s[on] = bchina.simulate(P, c, grid, allied[a], base=bb[on], full=True)
            finally:
                bchina_jit.ON = True
        assert not _diff(s[True], s[False])


@pytest.mark.parametrize("v", ["of", "no", 0, "OFF"])
def test_unknown_value_raises(v):
    from model.core import hbm_cap_on

    with pytest.raises(ValueError):
        hbm_cap_on({"hbm_cap": v})
    assert hbm_cap_on({}) and hbm_cap_on({"hbm_cap": "on"}) and hbm_cap_on({"hbm_cap": True})
    assert not hbm_cap_on({"hbm_cap": "off"}) and not hbm_cap_on({"hbm_cap": False})
