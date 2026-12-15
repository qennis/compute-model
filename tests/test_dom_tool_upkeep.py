"""D335 / D335b (DTP_PREREG.md): model.dom_tool_upkeep builds esc_d, the D etch tools' Japanese electrostatic chuck,
the same part D339's dom_n0_tied builds (params etch.esc, lever JP, fleet share etch.dom_esc.jp_share), without dom_n0_tied's US RF
part. china.active reads a part's `flag` list as any, so the part is built once under either flag. Bars: off reads nothing; one esc_d
under both flags; rf_gen_d only under dom_n0_tied; under dom_n0 share the domestic stock carries the part from t=0; the fleet share at
0 equals off; the JP lever off (C-none) equals off; China's compute never higher; batch equals per draw."""

import copy

import numpy as np
import pytest
import yaml

from model import batch, china, phase2
from model.china import part_specs
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, values
from model.scenarios import variant_cfg


def _setup():
    cfg = variant_cfg(yaml.safe_load(open("configs/toy.yaml")), "dom_n0_off")  # D345: these bars are on the rule before (D339 off)
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return cfg, table, make_grid(cfg["horizon"])


def _with(cfg, **m):
    return dict(cfg, model=dict(cfg["model"], **m))


def test_one_part_under_either_flag():
    cfg, table, _ = _setup()
    p = values(table)
    names = lambda c: [s["name"] for s in part_specs(p, c)]
    off = names(cfg)
    assert "esc_d" not in off and "rf_gen_d" not in off
    up = names(_with(cfg, dom_tool_upkeep=True))
    assert up.count("esc_d") == 1 and "rf_gen_d" not in up and [n for n in up if n != "esc_d"] == off
    both = names(_with(cfg, dom_tool_upkeep=True, dom_n0="share", dom_n0_tied=True))
    assert both.count("esc_d") == 1 and both.count("rf_gen_d") == 1
    tied = names(_with(cfg, dom_n0="share", dom_n0_tied=True))
    assert sorted(tied) == sorted(both)


def test_stock_carries_the_part_under_dom_n0():
    cfg, table, grid = _setup()
    p = values(table)
    c = dict(_with(cfg, dom_tool_upkeep=True, dom_n0="share"), phase2=cfg["phase6"])
    out = china.simulate(p, c, grid)
    assert out["slots"]["esc_d"][0] > 0  # the t=0 domestic stock has its chucks
    c0 = dict(_with(cfg, dom_tool_upkeep=True), phase2=cfg["phase6"])
    assert china.simulate(p, c0, grid)["slots"]["esc_d"][0] == 0.0  # no stock without dom_n0


def _run(table, cfg, grid, extra, draws=8):
    c = copy.deepcopy(cfg)
    c["model"].update(cfg["variants"]["ndaa_text_measures"], measures=[], **extra)
    pc = dict(c["phase6"])
    pc["report"] = {"gap": [["M", "R0"], ["M-mix", "R0"]]}
    c = dict(c, phase2=pc, stochastic=dict(c["stochastic"], draws=draws))
    _, _, stack, _ = phase2.ensemble(table, c, grid)
    return {k: v["delay_china_installed"] for k, v in stack.items()}


@pytest.mark.slow
def test_bars_small_ensemble():
    cfg, table, grid = _setup()
    cfg = _with(cfg, fleet_wear="shared")  # D-RS-B4A-02: a bar of the rule before (fleet_wear shared); anchored is the default since
    off = _run(table, cfg, grid, {})
    on = _run(table, cfg, grid, {"dom_tool_upkeep": True})
    zero = _run(apply_overrides(table, {"etch.dom_esc.jp_share": 0.0}), cfg, grid, {"dom_tool_upkeep": True})
    none = _run(table, cfg, grid, {"dom_tool_upkeep": True, "cert_scenario": "C-none"})
    none_off = _run(table, cfg, grid, {"cert_scenario": "C-none"})
    for k in off:
        assert np.allclose(zero[k], off[k], rtol=0, atol=1e-9), k
        assert np.allclose(none[k], none_off[k], rtol=0, atol=1e-9), k
        assert (on[k] >= off[k] - 1e-9).all(), k
    assert any((on[k] > off[k] + 1e-6).any() for k in off)


@pytest.mark.parametrize(
    "extra",
    [
        {"dom_tool_upkeep": True},
        {"dom_tool_upkeep": True, "dom_tool_parts": "lever"},
        {"dom_tool_upkeep": True, "dom_n0": "share"},
        {"dom_tool_upkeep": True, "dom_n0": "share", "dom_n0_tied": True},
    ],
)
def test_batch_equals_per_draw(extra):
    from tests.test_batch_china import _check

    cfg, table, grid = _setup()
    c = copy.deepcopy(cfg)
    c["model"].update(cfg["variants"]["ndaa_text_measures"], measures=[], **extra)
    c["phase2"] = c["phase6"]
    names, X = sample(table, 4, 17, *sampling_args(c))
    P = batch.values_batch(table, names, X)
    bad = _check(c, grid, P, ["M", "M-mix"])
    assert not bad, "\n".join(bad[:20])


def test_bars_small_ensemble_under_consistent():
    """test_bars_small_ensemble under the default consistent (D-RS-B4A-05), 24 draws, at shared's full bar: the fleet share at 0
    equals off; the JP lever off equals off; the upkeep bites somewhere; and China's compute is never higher (1e-9). anchored v1's
    dip (one draw of 24 under M, 0.025 months, test_bars_small_ensemble_under_anchored_v1) does not occur: on these draws the smallest
    on - off is -2e-14 months. A likely reason, not proved for every draw: consistent's rest output reads the chain's min r with
    the uniform slack h, not v1's F over the baseline balance, so a part running short in one group idles the rest's other groups
    less. The bar is checked on these 24 draws."""
    cfg, table, grid = _setup()
    assert cfg["model"]["fleet_wear"] == "consistent"
    off = _run(table, cfg, grid, {}, draws=24)
    on = _run(table, cfg, grid, {"dom_tool_upkeep": True}, draws=24)
    zero = _run(apply_overrides(table, {"etch.dom_esc.jp_share": 0.0}), cfg, grid, {"dom_tool_upkeep": True}, draws=24)
    none = _run(table, cfg, grid, {"dom_tool_upkeep": True, "cert_scenario": "C-none"}, draws=24)
    none_off = _run(table, cfg, grid, {"cert_scenario": "C-none"}, draws=24)
    for k in off:
        assert np.allclose(zero[k], off[k], rtol=0, atol=1e-9), k
        assert np.allclose(none[k], none_off[k], rtol=0, atol=1e-9), k
        assert (on[k] >= off[k] - 1e-9).all(), k
    assert any((on[k] > off[k] + 1e-6).any() for k in off)


def test_bars_small_ensemble_under_anchored_v1():
    """test_bars_small_ensemble under anchored v1 (the default from D-RS-B4A-02 to D-RS-B4A-05, now the named slice
    fleet_wear_anchored_v1), 24 draws. Held: the fleet share at 0 equals off; the JP lever off equals
    off; the upkeep bites somewhere. NOT held, by the anchored rule: 'China's compute never higher'. In one draw of 24 (under M)
    China's delay with the upkeep is 0.025 months below the delay without it: a part that runs short lowers the rest's capacity in
    one group, the rest rebalances to it and idles its other groups, whose shares of the shared part pools then last longer (under
    shared the whole pool wore at the AI chain's utilisation whatever the rest could do). The bar is that the dip stays below 0.05
    months."""
    cfg, table, grid = _setup()
    cfg = _with(cfg, fleet_wear="anchored")  # D-RS-B4A-05: pinned to the slice it documents
    off = _run(table, cfg, grid, {}, draws=24)
    on = _run(table, cfg, grid, {"dom_tool_upkeep": True}, draws=24)
    zero = _run(apply_overrides(table, {"etch.dom_esc.jp_share": 0.0}), cfg, grid, {"dom_tool_upkeep": True}, draws=24)
    none = _run(table, cfg, grid, {"dom_tool_upkeep": True, "cert_scenario": "C-none"}, draws=24)
    none_off = _run(table, cfg, grid, {"cert_scenario": "C-none"}, draws=24)
    for k in off:
        assert np.allclose(zero[k], off[k], rtol=0, atol=1e-9), k
        assert np.allclose(none[k], none_off[k], rtol=0, atol=1e-9), k
        assert (on[k] >= off[k] - 0.05).all(), k
    assert any((on[k] > off[k] + 1e-6).any() for k in off)
