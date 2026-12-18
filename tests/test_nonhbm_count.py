"""model.nonhbm_count (D-PILZ-BANDWIDTH-01): chips without HBM at full compute under a demand limit, behind a flag whose default (tier)
leaves every run as it was. The per-draw block, bchina's numpy path and its kernels agree bit for bit under the new value; rate0 is
the t=0 output's fixed point; the limit binds where it should."""

import numpy as np
import pytest

from model import bchina, bchina_jit, china, phase2
from model.batch import draw
from tests.test_batch_china import _canonical, _check, _diff, _sampled, _setup


def _full(c, **kw):
    return dict(c, model=dict(c["model"], nonhbm_count="full", **kw))


def test_flag_values():
    assert not china.nonhbm_full({}) and not china.nonhbm_full({"nonhbm_count": "tier"}) and china.nonhbm_full({"nonhbm_count": "full"})
    with pytest.raises(ValueError):
        china.nonhbm_full({"nonhbm_count": "on"})


@pytest.mark.parametrize("label", ["robustness default min"])
def test_full_batch_equals_per_draw(label):
    cfg, _, grid = _setup()
    c, scen = _canonical()[label]
    c = _full(c)
    bad = _check(c, grid, _sampled(c, 4, 17), scen[:6])
    assert not bad, "\n".join(bad[:20])


def test_full_kernels_equal_numpy_path():
    cfg, _, grid = _setup()
    c, scen = _canonical()["robustness default min"]
    c = _full(c)
    P = _sampled(c, 30, 31)
    allied = phase2.specs(c)[0] if "allied" in c.get("phase2", {}) else {}
    out = {}
    try:
        for on in (True, False):
            bchina_jit.ON = on
            b = bchina.simulate(P, c, grid, full=True)
            out[on] = [b] + [bchina.simulate(P, c, grid, allied[a], base=b, full=True) for a in scen[:6] if a is not None]
    finally:
        bchina_jit.ON = True
    for x, y in zip(out[True], out[False]):
        assert not _diff(x, y)


def test_rate0_fixed_point_and_limit():
    """rate0 equals the t=0 chain output evaluated at it (FIX-102 with the limit); a tight limit binds (fitted at capc x rate0), a
    loose one leaves the old fitted chips, now counted whole."""
    cfg, table, grid = _setup()
    c, _ = _canonical()["robustness default min"]
    P = _sampled(c, 40, 5)
    for cap in (0.05, 50.0):
        Pc = dict(P, **{"nonhbm.demand_cap_mcards_yr": np.full(40, cap)})
        tier = bchina.simulate(Pc, c, grid)
        full = bchina.simulate(Pc, _full(c), grid)
        f, cnt = np.asarray(full["mem_fitted"]), np.asarray(full["mem_counted"])
        assert np.array_equal(f, cnt)  # full compute: counted = fitted
        if cap > 1:  # a loose limit: the non-HBM chips count whole, so t=0 output is at least the tier's
            assert np.all(np.asarray(full["rate0"]) >= np.asarray(tier["rate0"]) - 1e-12)
        else:  # a tight one binds at t=0 wherever chips were fitted: fitted = capc x rate0
            capc = 0.05 / 4 * np.asarray(Pc["nonhbm.h100e_per_card0"]) / np.asarray(Pc["conv.output_mh100e_q"])
            on = np.asarray(tier["mem_fitted"])[:, 0] > capc * np.asarray(full["rate0"]) * (1 + 1e-9)
            assert on.any()
            assert np.allclose(f[on, 0], (capc * np.asarray(full["rate0"]))[on])
        assert np.all(np.asarray(tier["mem_counted"]) <= np.asarray(tier["mem_fitted"]) + 1e-15)
        for i in range(0, 40, 13):
            r = china.simulate(draw(Pc, i), _full(c), grid)
            assert r["rate0"] == full["rate0"][i]
        if cap > 1:
            assert np.allclose(np.asarray(full["mem_fitted"])[:, 0], np.asarray(tier["mem_fitted"])[:, 0])
