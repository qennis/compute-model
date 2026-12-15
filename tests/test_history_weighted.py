"""The headline weighted by both histories (hill-climb block RP; FIX-063) and the YMTC replay's vendor split (FIX-064)."""

import math

import numpy as np
import pandas as pd
import pytest

from pipeline.validation import history_weighted as hw
from pipeline.validation.episodes import EPISODES


def test_weighted_summary_is_the_plain_summary_with_equal_weights():
    x = np.array([5.0, 1.0, 4.0, 2.0, 3.0])
    s = hw.weighted_summary(x)
    assert s["n"] == 5 and s["ess"] == pytest.approx(5.0)
    assert s["median"] == 3.0 and s["p05"] == 1.0 and s["p95"] == 5.0
    assert s["p_gt3"] == pytest.approx(0.4)


def test_weighted_summary_follows_the_weights():
    x = np.array([1.0, 10.0, 20.0])
    s = hw.weighted_summary(x, [1.0, 0.0, 0.0])
    assert s["median"] == 1.0 and s["p_gt3"] == 0.0 and s["ess"] == pytest.approx(1.0)
    s = hw.weighted_summary(x, [1.0, 1.0, 2.0])
    assert s["median"] == 10.0 and s["p_gt3"] == pytest.approx(0.75) and s["ess"] == pytest.approx(16 / 6)


def test_residual_is_zero_at_the_record_and_signed():
    o = {x.name: x for x in EPISODES["smic"].observables}["growth_2325"]
    r = hw.residual(o, [o.value, o.value * 2, o.value / 2])
    s = math.sqrt(o.sigma_obs() ** 2 + o.model_discrepancy**2)
    assert r[0] == pytest.approx(0.0) and r[1] == pytest.approx(math.log(2) / s) and r[2] == pytest.approx(-math.log(2) / s)


def test_the_table_weights_each_history_by_its_own_observables():
    rec = {x.name: x.value for x in EPISODES["smic"].observables + EPISODES["ymtc"].observables + EPISODES["ymtc"].held_out}
    keys = hw.SMIC_OBS + hw.SMIC_BINARY + hw.YMTC_OBS + hw.YMTC_BINARY
    obs = pd.DataFrame({k: [rec[k], rec[k]] for k in keys})
    obs = pd.concat([obs, obs[[k for k in keys if k not in hw.SMIC_OBS + hw.SMIC_BINARY]].add_prefix(hw.PRE)], axis=1)
    obs.loc[1, "growth_2325"] = rec["growth_2325"] * 3  # draw 1 far from SMIC's record, on YMTC's
    t = hw.table(obs, np.array([2.0, 10.0]), "run-x").set_index("weighting")
    assert list(t.index) == [w.label for w in hw.WEIGHTINGS]
    assert (t.status == hw.LABEL).all() and (t.run == "run-x").all() and (t.draws == 2).all()
    assert list(t.role[:4]) == ["central"] * 4 and (t.role[4:] == "sensitivity").all()
    none, smic, ymtc, both = (t.loc[w.label] for w in hw.WEIGHTINGS[:4])
    assert both.name == hw.BOTH and t.limits.astype(bool).sum() == 1
    assert none.ess == pytest.approx(2.0) and none.p_gt3 == pytest.approx(0.5)
    assert ymtc.ess == pytest.approx(2.0)  # YMTC's observables sit on the record for both draws
    assert smic.ess < 1.1 and smic["median"] == 2.0 and both["median"] == 2.0 and both.p_gt3 < 0.05


def test_ymtc_replay_splits_the_etch_fleet_by_vendor():
    """FIX-064: the fade and the tool cut fall on the US vendors' share of the evolving Western fleet, as SMIC's and the toy's."""
    from model import china
    from model.core import values

    ep = EPISODES["ymtc"]
    table, cfg, _ = ep.setup()
    assert cfg["model"]["tool_vendors"] == "share" and cfg["model"]["service_vendors"] == "share"
    names, X = ep.draws(1)
    p = values(table, dict(zip(names, X[0])))
    assert china.vendors(p, cfg, "etch") == {"US": pytest.approx(p["ymtc.us_share"])}


def test_bootstrap_median_brackets_the_median_and_is_seeded():
    x = np.arange(300, dtype=float)
    lo, hi = hw.bootstrap_median(x)
    assert lo <= 149.5 <= hi
    w = np.exp(-0.5 * ((x - 150) / 10) ** 2)  # an effective sample of about 35
    lo_w, hi_w = hw.bootstrap_median(x, w)
    assert lo_w <= 150 <= hi_w and (hi_w - lo_w) < (hi - lo)  # concentrated weights: a narrower spread of x around 150
    assert hw.bootstrap_median(x, w) == (lo_w, hi_w)  # seeded


def test_the_shift_is_paired_and_zero_without_weights():
    x = np.arange(300, dtype=float)
    assert hw.bootstrap_shift(x, np.ones(300)) == (0.0, 0.0)
    lo, hi = hw.bootstrap_shift(x, (x < 100).astype(float) + 1e-9)
    assert hi < -50  # weight on the lowest third: the median falls by about 100
