"""Hill-climb block IT (FIX-060, D234; docs/hillclimb/readings/IT.md): model.idle_pool, read only under idle_tools. Each pool is the
idle share beyond the slack the model already holds at t=0: on the AI subfleet 1 - the running baseline's utilisation at t=0 (memory
tiers and all), on the rest fleet.rest.headroom's h / (1 + h). net (default): the handoff's pool, every idle tool at the AI fabs under
any policy, so netted. net_ai (variant idle_tools_net_ai): the AI subfleet's own net pool under any policy, the same fabs' other lines'
only through the mix channel. gross (variant idle_tools_gross): the rule before, not netted. The batch twin is
checked against the per-draw code in tests/test_batch_china.py (FAST and the kernel test carry idle_tools and idle_tools_gross)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import yaml

from model import china
from model.core import load_params, make_grid, values
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
MIRROR = {
    "US": 1,
    "NL": 1,
    "JP": 1,
    "sunset": False,
    "service:US": 1.0,
    "leak:NL": "ally.leakage.NL",
    "leak:JP": "ally.leakage.JP",
    "leak_decay_q": "ally.leakage.decay_q",
    "leak_window_q": "ally.leakage.window_q",
    "lag:NL": "ally.cert_q",
    "lag:JP": "ally.cert_q",
}
IDLE = ("idle.logic.share", "idle.etch.share", "idle.hbm.share", "idle.warehoused.share")


@pytest.fixture(scope="module")
def setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    return cfg, load_params(ROOT / cfg["params_dir"]), make_grid(cfg["horizon"])


def _run(p, cfg, grid, c_a):
    base = china.simulate(p, cfg, grid)
    return base, china.simulate(p, cfg, grid, c_a, base=base)


def test_the_flag_its_variants_and_the_robustness_set(setup):
    cfg, _, _ = setup
    plan = yaml.safe_load(open(ROOT / "analysis_plan/analysis_plan.yaml"))
    assert cfg["model"]["idle_pool"] == "net" and cfg["model"]["idle_tools"] is False
    assert cfg["variants"]["idle_tools_gross"] == {"idle_tools": True, "idle_pool": "gross"}
    assert cfg["variants"]["idle_tools_net_ai"] == {"idle_tools": True, "idle_pool": "net_ai"}
    assert cfg["variants"]["chain7_phase6"]["idle_pool"] == "gross"  # the phase-6 model reproduces its idle_tools draws
    for v in ("idle_tools_gross", "idle_tools_net_ai"):
        assert v in cfg["phase6"]["specs"] and v in plan["robustness_rule"]["specs"], v


def test_a_config_without_the_key_is_the_rule_before(setup):
    cfg, table, grid = setup
    gross = variant_cfg(cfg, "idle_tools_gross")
    bare = dict(gross, model={k: v for k, v in gross["model"].items() if k != "idle_pool"})
    p = values(table)
    for pol in ("none", "mix", "full"):
        a, b = _run(p, gross, grid, MIRROR | {"realloc": pol})[1], _run(p, bare, grid, MIRROR | {"realloc": pol})[1]
        assert np.array_equal(a["C"], b["C"]), pol


def test_no_idle_tools_is_the_model_without_the_mechanism(setup):
    """Every idle row at 0: no pool holds anything, under every policy and both net rules."""
    cfg, table, grid = setup
    p = values(table, {k: 0.0 for k in IDLE})
    for spec in ("idle_tools", "idle_tools_net_ai"):
        on = variant_cfg(cfg, spec)
        for pol in ("none", "mix", "floor", "full"):
            a, b = _run(p, on, grid, MIRROR | {"realloc": pol})[1], _run(p, cfg, grid, MIRROR | {"realloc": pol})[1]
            assert np.array_equal(a["C"], b["C"]), (spec, pol)


def test_the_ai_pool_is_net_of_the_running_baselines_slack_at_t0(setup):
    """net_ai, no reallocation, every idle row but idle.logic.share at 0: the litho and track pools are empty while idle.logic.share
    is at or below the running baseline's slack at t=0 (its utilisation with the memory tiers, out["util"][g][0]) and add output just
    above it (VX: the t=0 call without memory tiers shows more slack, so netting against it credited too little)."""
    cfg, table, grid = setup
    cfg = variant_cfg(
        cfg, "leak_goods"
    )  # hill-climb MT: the rule this test was written for; at the class rows' centrals (tool 0.85, part 0.5, service 0.9) the idle pools add nothing here (docs/hillclimb/readings/TF.md)
    zero = {k: 0.0 for k in IDLE}
    base = china.simulate(values(table, zero), cfg, grid)
    slack = min(1 - base["util"][g][0] for g in ("litho", "track"))
    assert 0.05 < slack < 0.9
    c_a, on = MIRROR | {"realloc": "none"}, variant_cfg(cfg, "idle_tools_net_ai")
    off = _run(values(table, zero), cfg, grid, c_a)[1]["C"]
    below = _run(values(table, zero | {"idle.logic.share": slack - 1e-6}), on, grid, c_a)[1]["C"]
    above = _run(values(table, zero | {"idle.logic.share": slack + 0.05}), on, grid, c_a)[1]["C"]
    assert np.array_equal(below, off)
    assert np.all(above >= off - 1e-12) and np.any(above > off * (1 + 1e-6))


def test_the_rules_are_ordered(setup):
    """No reallocation: net_ai <= net <= gross, and net adds to the model without the mechanism (the other lines' idle tools above the
    rest's headroom); under mix, net_ai's other lines move through the mix channel."""
    cfg, table, grid = setup
    cfg = variant_cfg(
        cfg, "leak_goods"
    )  # hill-climb MT: the rule this test was written for; at the class rows' centrals (tool 0.85, part 0.5, service 0.9) the idle pools add nothing here (docs/hillclimb/readings/TF.md)
    p = values(table)
    run = lambda spec, pol: _run(p, variant_cfg(cfg, spec) if spec else cfg, grid, MIRROR | {"realloc": pol})[1]["C"]  # noqa: E731
    off, ai, net, gross = (run(s, "none") for s in (None, "idle_tools_net_ai", "idle_tools", "idle_tools_gross"))
    assert np.all(ai >= off - 1e-12) and np.all(net >= ai - 1e-12) and np.all(gross >= net - 1e-12)
    assert np.any(net > off * (1 + 1e-6)) and np.any(gross > net * (1 + 1e-6))
    mix_ai, mix_off = run("idle_tools_net_ai", "mix"), run(None, "mix")
    assert np.all(mix_ai >= ai - 1e-12) and np.all(mix_ai >= mix_off * (1 - 1e-12))
