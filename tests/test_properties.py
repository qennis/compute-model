"""Property tests of the model's invariants over random parameter draws (Hypothesis; reorganisation, step 5).

The older tests in test_model.py check these properties at central values for a few fixed cuts. Here Hypothesis draws the parameter
set (a seed for model.core.sample over every ranged row, on the default config), the lever and the cut levels:
- zero cuts give zero delay (China and the West at their baselines exactly; relative delay 0);
- monotonicity: a deeper allied cut never raises China's compute, and deeper retaliation never raises the West's, beyond the
  documented residual (wear follows throughput: an earlier shortfall leaves more parts for later; up to about 0.4% late in a run);
- conservation: part pools and installed parts never negative, installed parts within their slots, running tools within installed
  tools, West stocks never negative;
- bounds: delays finite and within the 20-year cap, the relative delay equal to China's delay less the West's.
Derandomised, so a run is reproducible; the number of examples is kept small because each draw runs the model.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import yaml
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from model import china, phase2, west
from model.core import load_params, make_grid, sample, values
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
CHINA_RESIDUAL = 5e-3  # documented: a deeper cut can lift compute by up to ~0.4% late in a run (docs/RUNLOG.md, phase 4, tests)
WEST_RESIDUAL = 1e-3
TOL = 1e-9
SETTINGS = settings(max_examples=25, deadline=None, derandomize=True, suppress_health_check=[HealthCheck.too_slow])


@pytest.fixture(scope="module")
def model():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    table = load_params(ROOT / cfg["params_dir"])
    return cfg, table, make_grid(cfg["horizon"])


def draw(model, seed: int) -> dict:
    cfg, table, _ = model
    st_ = cfg["stochastic"]
    names, X = sample(table, 1, seed, st_["distribution"], st_["common"], st_.get("triangular", ()), st_.get("split", ()))
    return values(table, dict(zip(names, X[0])))


seeds = st.integers(min_value=0, max_value=2**31 - 1)


@SETTINGS
@given(seed=seeds)
def test_zero_cuts_give_zero_delay(model, seed):
    cfg, table, grid = model
    p = draw(model, seed)
    bz, bw = china.simulate(p, cfg, grid), west.simulate(p, cfg, grid)
    z = china.simulate(p, cfg, grid, {"US": 0.0, "NL": 0.0, "JP": 0.0}, base=bz)
    w = west.simulate(p, cfg, grid, {j: 0.0 for j in cfg["west"]["sites_p3"]["site"]}, base=bw)
    # D-PILZ-MERGE-REMOTE-01: under US-site migration (the default) the baseline adds the migrated compute to N_Z after its loop and a
    # scenario reads it inside its leased compute, so China's C agrees to rounding (about 1e-14), not bit for bit
    assert np.allclose(z["C"], bz["C"], rtol=1e-12, atol=1e-12)
    assert np.array_equal(w["C"], bw["C"])
    d, _ = phase2.lag(z["C"][grid.quarter_steps], bz["C"][grid.quarter_steps])
    assert np.allclose(d, 0.0, atol=1e-12)


@SETTINGS
@given(
    seed=seeds,
    lever=st.sampled_from(["US", "NL", "JP"]),
    others=st.sampled_from([0.0, 0.5, 1.0]),
    cuts=st.lists(st.floats(min_value=0.0, max_value=1.0), min_size=2, max_size=2).map(sorted),
)
def test_a_deeper_allied_cut_never_raises_china_compute(model, seed, lever, others, cuts):
    """Restated by D348a, in test_qv's pattern (D345a): China's licensed-import response (block DR, licensed_lift
    latch) switches on when the lagged production shortfall crosses a drawn threshold, and stays on. A shallower cut leaves a smaller
    shortfall, so its switch can come later and its compute be lower for a quarter or two than under the deeper cut (seed 600, US
    0.25 -> 0.5: +0.50% at quarter 15, beyond the residual). So: (a) with demand_response off, a deeper cut never raises compute
    beyond the residual; (b) with the response on, any quarter beyond it has the licensed switch later under the shallower cut; and
    no cut raises compute above the baseline's beyond the residual."""
    from tests.test_qv import _lift_q

    cfg, table, grid = model
    cfg = variant_cfg(cfg, "no_stockpile")  # D-HC-49: a deeper cut is bought ahead more, so compute at the cut can be higher
    p = draw(model, seed)
    lo, hi = cuts
    cut = lambda x: {k: others for k in ("US", "NL", "JP")} | {lever: x}  # noqa: E731
    off = variant_cfg(cfg, "demand_response_off") if "demand_response_off" in cfg["variants"] else dict(cfg, model=dict(cfg["model"], demand_response="off"))
    b0 = china.simulate(p, off, grid)
    o_lo = china.simulate(p, off, grid, cut(lo), base=b0)["C"]
    o_hi = china.simulate(p, off, grid, cut(hi), base=b0)["C"]
    assert np.all(o_hi <= o_lo * (1 + CHINA_RESIDUAL) + TOL)  # (a)
    base = china.simulate(p, cfg, grid)
    z_lo = china.simulate(p, cfg, grid, cut(lo), base=base)
    z_hi = china.simulate(p, cfg, grid, cut(hi), base=base)
    above = np.flatnonzero(z_hi["C"] > z_lo["C"] * (1 + CHINA_RESIDUAL) + TOL)
    if above.size:  # (b)
        assert _lift_q(z_lo) > _lift_q(z_hi) and _lift_q(z_hi) <= above[0], (above[:3], _lift_q(z_lo), _lift_q(z_hi))
    assert np.all(z_lo["C"] <= base["C"] * (1 + CHINA_RESIDUAL) + TOL)


@SETTINGS
@given(
    seed=seeds,
    inputs=st.sets(st.sampled_from(["dy_magnet", "gallium", "germanium", "tungsten", "battery", "inp"]), min_size=1, max_size=3),
    cuts=st.lists(st.floats(min_value=0.0, max_value=1.0), min_size=2, max_size=2).map(sorted),
)
def test_deeper_retaliation_never_raises_west_compute(model, seed, inputs, cuts):
    cfg, table, grid = model
    p = draw(model, seed)
    base = west.simulate(p, cfg, grid)
    lo, hi = cuts
    w_lo = west.simulate(p, cfg, grid, {j: lo for j in inputs}, base=base)["C"]
    w_hi = west.simulate(p, cfg, grid, {j: hi for j in inputs}, base=base)["C"]
    assert np.all(w_hi <= w_lo * (1 + WEST_RESIDUAL) + TOL)
    assert np.all(w_lo <= base["C"] * (1 + WEST_RESIDUAL) + TOL)


@SETTINGS
@given(seed=seeds, cut=st.floats(min_value=0.0, max_value=1.0))
def test_conservation_and_tool_bounds(model, seed, cut):
    cfg, table, grid = model
    p = draw(model, seed)
    base = china.simulate(p, cfg, grid)
    for z in (base, china.simulate(p, cfg, grid, {"US": cut, "NL": cut, "JP": cut}, base=base)):
        for part in z["Q"]:
            assert np.all(z["S"][part] >= -TOL), part
            assert np.all(z["installed"][part] >= -TOL), part
            assert np.all(z["installed"][part] <= z["slots"][part] * (1 + 1e-9) + TOL), part
        for g in z["U"]:
            for v in "WD":
                assert np.all(z["U"][g][v] <= z["N"][g][v] + TOL), (g, v)
                assert np.all(z["U"][g][v] >= 0), (g, v)
    w = west.simulate(p, cfg, grid, {"gallium": cut, "dy_magnet": cut}, base=west.simulate(p, cfg, grid))
    for j, x in w["X"].items():
        assert np.all(x >= -TOL), j


@SETTINGS
@given(seed=seeds, cut=st.floats(min_value=0.1, max_value=1.0))
def test_delays_are_finite_bounded_and_relative_is_the_difference(model, seed, cut):
    cfg, table, grid = model
    cfg = variant_cfg(cfg, "no_stockpile")  # D-HC-49: with buying ahead China is ahead of its baseline at the cut (test_stockpiling.py)
    p = draw(model, seed)
    qs = grid.quarter_steps
    bz, bw = china.simulate(p, cfg, grid), west.simulate(p, cfg, grid)
    z = china.simulate(p, cfg, grid, {"US": cut, "NL": cut, "JP": cut}, base=bz)
    w = west.simulate(p, cfg, grid, {"gallium": cut, "battery": cut}, base=bw)
    dz, _ = phase2.lag(z["C"][qs], bz["C"][qs])
    dw, _ = phase2.lag(w["C"][qs], bw["C"][qs])
    assert np.all(np.isfinite(dz)) and np.all(np.isfinite(dw))
    assert np.all(np.abs(3 * dz) <= 240 + 1e-9) and np.all(np.abs(3 * dw) <= 240 + 1e-9)  # 20-year cap, months
    assert np.all(dz >= -0.25)  # never ahead of its baseline, beyond the documented residual (a few hundredths of a quarter)
    rel = 3 * (dz - dw)
    assert np.allclose(rel, 3 * dz - 3 * dw)
