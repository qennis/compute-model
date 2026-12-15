"""Stockpiling on by default (decision D-HC-49; deviation D253; blocks STK and RST): the surge is bought on the share of a
group's imports the cut removes (surge_scope), over the enactment-to-US-rule window t.us_rule (surge_window), parts at their own
multiple (surge_parts); the rules before are variants. Per draw and batched alike."""

import functools

import numpy as np
import yaml

from model import batch, bchina, china, phase2
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, values
from model.scenarios import variant_cfg


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return dict(cfg, phase2=cfg["phase6"]), table, make_grid(cfg["horizon"])


def test_defaults_and_their_rules_before():
    cfg, _, _ = _setup()
    m = cfg["model"]
    assert m["surge"] and m["pullforward"] and m["surge_parts"] == "own" and m["surge_window"] == "us_rule" and m["surge_scope"] == "cut"
    v = cfg["variants"]
    assert v["no_stockpile"] == {"surge": False, "pullforward": False} and v["surge_parts_tool"] == {"surge_parts": "tool"}
    assert v["surge_window_cut"] == {"surge_window": "cut"} and v["surge_scope_all"] == {"surge_scope": "all"}
    for spec in ("no_stockpile", "surge_parts_tool", "surge_scope_all", "surge_window_cut", "surge_window_group", "resist_companion", "resist_facility"):
        assert spec in cfg["phase6"]["specs"], spec


def test_window_multiple_and_share():
    cfg, table, grid = _setup()
    p = values(table)
    lost = np.zeros(grid.n)
    lost[5:] = 0.4
    m0 = np.ones(grid.n)
    assert china.surge_at(lost, 3, p, cfg, grid) == (3, p["t.us_rule"])  # us_rule: at the US cut, the rule's interval
    assert china.surge_at(lost, 3, p, variant_cfg(cfg, "surge_window_cut"), grid) == (3, p["surge.window_q"])
    at, w = china.surge_at(lost, 3, p, variant_cfg(cfg, "surge_window_group"), grid)
    assert at == 5 and np.isclose(w, p["t.us_rule"] + 2 * grid.dt_q)  # group: to the group's own first cut
    assert china.surge_share(lost, m0, cfg) == 0.4 and china.surge_share(np.zeros(grid.n), m0, cfg) == 0.0
    assert china.surge_share(lost, m0, variant_cfg(cfg, "surge_scope_all")) == 1.0
    assert china.surge_multiple(p, cfg, "part") == p["surge.parts.multiple"]
    assert china.surge_multiple(p, variant_cfg(cfg, "surge_parts_tool"), "part") == min(p["surge.multiple"], p["surge.delivery_cap"])


def test_no_cut_buys_nothing_ahead_and_a_cut_buys_ahead_before_it():
    """A zero cut leaves the baseline untouched; under the mirror scenario the fleet is the no-surge run's before the cut and larger from
    the cut on (the tools bought ahead are imports of the step before it, in the fleet at the cut), and so is compute."""
    cfg, table, grid = _setup()
    p = values(table)
    base = china.simulate(p, cfg, grid)
    assert np.array_equal(china.simulate(p, cfg, grid, {"US": 0.0, "NL": 0.0, "JP": 0.0}, base=base)["C"], base["C"])
    M = phase2.specs(cfg)[0]["M"]
    off = variant_cfg(cfg, "no_surge")
    on, no = china.simulate(p, cfg, grid, M, base=base), china.simulate(p, off, grid, M, base=china.simulate(p, off, grid))
    first = grid.cut_step(p)
    for g in ("litho", "etch", "track"):
        assert np.array_equal(on["N"][g]["W"][:first], no["N"][g]["W"][:first]) and np.all(on["N"][g]["W"][first:] > no["N"][g]["W"][first:]), g
    assert np.all(on["C"] >= no["C"]) and on["C"][first + 1] > no["C"][first + 1]


def test_batch_equals_per_draw_under_every_stockpiling_rule():
    cfg, table, grid = _setup()
    names, X = sample(table, 4, 29, *sampling_args(cfg))
    P = batch.values_batch(table, names, X)
    M = phase2.specs(cfg)[0]["M"]
    for spec in ("default", "surge_parts_tool", "surge_scope_all", "surge_window_cut", "surge_window_group"):
        c = variant_cfg(cfg, spec)
        bb = bchina.simulate(P, c, grid)
        bc = bchina.simulate(P, c, grid, M, base=bb)
        for i in range(4):
            p = batch.draw(P, i)
            z = china.simulate(p, c, grid, M, base=china.simulate(p, c, grid))
            assert np.allclose(bc["C"][i], z["C"], rtol=1e-9, atol=0), (spec, i)
