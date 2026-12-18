"""Measures beside the bill (D260; blocks RASA, BILLS): a measure's own lever on one non-fab stream (CHIPS_<stream>, reach:/lag: keys),
the remote-access rule enacted in both arms (rented_rule enacted), and the bill-arm measure composed with the drawn rule; the per-draw
and batched paths equal."""

import functools

import numpy as np
import yaml

from model import batch, bchina, china, phase2
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return dict(cfg, phase2=cfg["phase6"]), table, make_grid(cfg["horizon"])


def _M(cfg, **extra):
    return dict(phase2.specs(cfg)[0]["M"], **extra)


RASA = {"CHIPS_rented": 1, "reach:CHIPS_rented": "nonfab.rented.rule_reach", "lag:CHIPS_rented": "nonfab.rented.rasa_lag_q"}


def _with(cfg, **m):
    return dict(cfg, model=dict(cfg["model"], **m))


def test_a_measure_lever_reaches_only_its_stream():
    cfg, table, grid = _setup()
    # D-RS-A5COMBO-01a: the draw before the floor (cut_start_floor none). Under the floor, draw 1's later cut lets the rented cut's
    # shortfall reach the demand response (D-RS demand_response on), which lifts the smuggled stream: China's reaction, not the
    # lever's reach. The lever-reach check below runs on the floored draws with the response off.
    names, X = sample(table, 4, 21, *sampling_args(_with(cfg, cut_start_floor="none")))
    P = batch.values_batch(table, names, X)
    # D-PILZ-MERGE-SMUGGLING-02: under smuggled_anchor world (the default) the RASA cut's rented shortfall reaches the demand response
    # on these draws too and lifts the (larger) smuggled stream: China's reaction, not the lever's reach. So the reach check runs with
    # the response off under the default, and with it on under the rule before (fab), as before the flip.
    for c in (_with(cfg, rented_rule="none", demand_response="off"), _with(cfg, rented_rule="none", smuggled_anchor="fab")):
        _reach_only_its_stream(c, table, grid, P)


def _reach_only_its_stream(c, table, grid, P):
    for i in range(4):
        p = batch.draw(P, i)
        base = china.simulate(p, c, grid)
        m = china.simulate(p, c, grid, _M(c), base=base)
        r = china.simulate(p, c, grid, _M(c, **RASA), base=base)
        for k in ("licensed", "smuggled", "stockpile"):
            assert np.allclose(r["nonfab"][k], m["nonfab"][k], rtol=1e-12, atol=0)
        assert np.all(r["nonfab"]["rented"] <= m["nonfab"]["rented"] + 1e-15)
        assert np.all(r["rented"] <= m["rented"] + 1e-15)


def test_a_measure_lever_reaches_only_its_stream_on_the_floored_draws():
    """D-RS-A5COMBO-01a: the default (floored) draws, with the demand response off so only the lever acts."""
    cfg, table, grid = _setup()
    names, X = sample(table, 4, 21, *sampling_args(cfg))
    P = batch.values_batch(table, names, X)
    assert np.rint(P["scenario.cut_start_q"]).min() >= 2
    c = _with(cfg, rented_rule="none", demand_response="off")
    for i in range(4):
        p = batch.draw(P, i)
        base = china.simulate(p, c, grid)
        m = china.simulate(p, c, grid, _M(c), base=base)
        r = china.simulate(p, c, grid, _M(c, **RASA), base=base)
        for k in ("licensed", "smuggled", "stockpile"):
            assert np.allclose(r["nonfab"][k], m["nonfab"][k], rtol=1e-12, atol=0)
        assert np.all(r["nonfab"]["rented"] <= m["nonfab"]["rented"] + 1e-15)


def test_bill_arm_measure_is_not_charged_twice_where_the_rule_is_drawn():
    cfg, table, grid = _setup()
    names, X = sample(table, 4, 23, *sampling_args(cfg))
    P = batch.values_batch(table, names, X)
    for i in range(4):
        p = dict(batch.draw(P, i))
        p["nonfab.rented.rule_u"] = 0.0  # the rule drawn in both arms
        p["nonfab.rented.rule_enact_q"], p["nonfab.rented.cut_lag_q"] = 0.0, 0.0
        base = china.simulate(p, cfg, grid)
        m = china.simulate(p, cfg, grid, _M(cfg), base=base)
        r = china.simulate(p, cfg, grid, _M(cfg, **RASA), base=base)
        late = r["rented"] > 0
        # the same reach as the rule: nothing more to cut once both are in force
        tail = slice(grid.steps(p["scenario.cut_start_q"]) + 2, None) if "scenario.cut_start_q" in p else slice(-4, None)
        assert np.allclose(r["rented"][tail][late[tail]], m["rented"][tail][late[tail]], rtol=1e-9)


def test_enacted_is_the_rule_drawn_with_probability_one_at_rasas_timing():
    cfg, table, grid = _setup()
    names, X = sample(table, 3, 25, *sampling_args(cfg))
    P = batch.values_batch(table, names, X)
    for i in range(3):
        p = dict(batch.draw(P, i))
        a = china.simulate(p, _with(cfg, rented_rule="enacted"), grid)
        p["nonfab.rented.rule_u"] = 0.0  # the drawn rule on, at RASA's own timing rows
        p["nonfab.rented.rule_enact_q"], p["nonfab.rented.cut_lag_q"] = p["nonfab.rented.rule_enact_q.RASA"], p["nonfab.rented.cut_lag_q.RASA"]
        b = china.simulate(p, cfg, grid)
        assert np.allclose(a["N_Z"], b["N_Z"], rtol=1e-12) and np.allclose(a["rented"], b["rented"], rtol=1e-12)


def test_batch_equals_per_draw():
    cfg, table, grid = _setup()
    names, X = sample(table, 4, 27, *sampling_args(cfg))
    P = batch.values_batch(table, names, X)
    P["nonfab.rented.rule_u"] = np.array([0.0, 0.9, 0.0, 0.9])
    for c in (cfg, _with(cfg, rented_rule="enacted")):
        M = _M(c, **RASA)
        bb = bchina.simulate(P, c, grid)
        bc = bchina.simulate(P, c, grid, M, base=bb)
        for i in range(4):
            p = batch.draw(P, i)
            z = china.simulate(p, c, grid, M, base=china.simulate(p, c, grid))
            assert np.allclose(bc["C"][i], z["C"], rtol=1e-9, atol=0), i
            assert np.allclose(bc["rented"][i], z["rented"], rtol=1e-9, atol=0), i


def test_mem_basis_batch_equals_per_draw_and_logic_is_no_smaller():
    cfg, table, grid = _setup()
    names, X = sample(table, 4, 29, *sampling_args(cfg))
    P = batch.values_batch(table, names, X)
    for c in (cfg, _with(cfg, mem_basis="output")):
        bb = bchina.simulate(P, c, grid)
        for i in range(4):
            z = china.simulate(batch.draw(P, i), c, grid)
            assert np.allclose(bb["C"][i], z["C"], rtol=1e-9, atol=0), i
    for i in range(4):
        p = batch.draw(P, i)
        a, b = china.simulate(p, cfg, grid), china.simulate(p, _with(cfg, mem_basis="output"), grid)
        assert np.all(a["C"] >= b["C"] * (1 - 1e-12))
