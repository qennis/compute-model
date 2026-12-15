"""The magnet rationing variant (S6/magnet_ration/PLAN.md, hashed first; a NAMED VARIANT, never the headline): the pool's all-buyer
shortfall falls on the magnet users in order of value added lost per magnet dollar, lowest first. Code checks on toy inputs only (the
rule: no run on the real rows before the deviation is filed): off is the rule; the order on a toy; the missing use equals pro
rata's; the loss never exceeds pro rata's."""

import numpy as np
import pytest

from pipeline.retal import dollar, params, stockout
from pipeline.retal.draws import central
from tests.test_retal_corrections import _tab
from tests.test_retal_invariants import _spec

# a toy magnet pool: imported magnets only (no elements), two applications: mag_ev (light vehicles, VA/GO 0.25, large GO) and mag_hdd
# (disk drives, small GO)
MAG = {
    "rc.depth.x": 1.0,
    "rc.share.magnet.us": 0.5,
    "rc.imports_supply.magnet.us": 1.0,
    "rc.stock.magnet.us": 4.0,
    "rc.reroute.magnet.us": 0.0,
    "rc.clock.reroute_q.magnet": 1.0,
    "rc.clock.sub_full_q.magnet": 1000.0,
    "rc.clock.sub_delay.magnet": 0.5,
    "rc.k.magnet": 0.5,
    "rc.enduse.magnet.us.mag_ev": 0.5,
    "rc.enduse.magnet.us.mag_hdd": 0.5,
    "rc.enduse.magnet.all.other_alloc": 1.0,
    "rc.go.us.336111": 520000.0,
    "rc.go.us.336112": 520000.0,
    "rc.go.us.334112": 5200.0,
    "rc.vago.us.336111": 0.25,
    "rc.vago.us.336112": 0.25,
    "rc.vago.us.334112": 0.25,
    "rc.upva.us.336111": 0.5,
    "rc.upva.us.336112": 0.5,
    "rc.upva.us.334112": 0.5,
    "rc.price.va_defl.us": 1.0,
    "rc.price.go_defl.us": 1.0,
}


def test_value_ration_order_and_total():
    M = np.array([[0.2, 0.5, 1.0]])
    users = {"a": np.array([0.3]), "b": np.array([0.7])}
    out = stockout.value_ration(M, users, {"a": np.array([1.0]), "b": np.array([100.0])})  # a: least value per unit, first
    assert np.allclose(out["a"], [[0.2 / 0.3, 1.0, 1.0]]) and np.allclose(out["b"], [[0.0, 0.2 / 0.7, 1.0]])
    for t in range(3):
        assert np.isclose(0.3 * out["a"][0, t] + 0.7 * out["b"][0, t], M[0, t])  # the same missing use as pro rata
    flip = stockout.value_ration(M, users, {"a": np.array([100.0]), "b": np.array([1.0])})
    assert np.allclose(flip["b"], [[0.2 / 0.7, 0.5 / 0.7, 1.0]]) and np.allclose(flip["a"][0, :2], 0.0)
    two = stockout.value_ration(
        np.array([[0.2], [0.2]]), {"a": np.array([0.3, 0.3]), "b": np.array([0.7, 0.7])}, {"a": np.array([1.0, 100.0]), "b": np.array([100.0, 1.0])}
    )  # the order by draw
    assert two["a"][0, 0] > 0 and two["b"][0, 0] == 0 and two["a"][1, 0] == 0 and two["b"][1, 0] > 0


@pytest.fixture(scope="module")
def toy():
    sp = _spec(params.spec(), ["magnet"])
    return sp, central(_tab(MAG))


def test_off_is_the_rule(toy):
    sp, P = toy
    a = dollar.run("H", P, sp)
    b = dollar.run("H", P, sp, dollar.Opts(magnet_ration="pro_rata"))
    assert a.industry.keys() == b.industry.keys() and all(np.array_equal(a.industry[k], b.industry[k]) for k in a.industry)
    assert dollar.CORRECTIONS["new-magnet-value"] == dict(dollar.CORRECTIONS["new"], magnet_ration="value")
    assert dollar.Opts().magnet_ration == "pro_rata" and "magnet_ration" not in dollar.CORRECTIONS["new"]


def test_value_order_spares_the_high_value_users_and_never_loses_more(toy):
    sp, P = toy
    pro = dollar.run("H", P, sp)
    val = dollar.run("H", P, sp, dollar.Opts(magnet_ration="value"))
    hdd, ev = ("US", "BEA2017_detail", "334112", "va_direct"), ("US", "BEA2017_detail", "336111", "va_direct")
    assert np.any(pro.industry[ev] > 0) and np.any(pro.industry[hdd] > 0)
    # 50% of the magnets missing after the stock, the disk drives (less VA per magnet) take all of it: the vehicles lose nothing
    assert ev not in val.industry or not np.any(val.industry[ev] > 0)
    assert np.all(val.industry[hdd] >= pro.industry[hdd])
    assert np.all(val.headline() <= pro.headline() * (1 + 1e-9))
