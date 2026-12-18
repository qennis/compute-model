"""Block MEMT (block RTL's finding M3): under model.memory_tiers a chip with capacity-tier memory counts as a share of an HBM chip.
model.mem_value share (default): in inference it is worth min(1, p/f) + max(0, 1 - p/f) x r, f the capacity tier's share of the
quarter's chips, p mem.alt_prefill_share, r mem.alt_decode_value (china._alt_value); constant (variant mem_value_constant, the rule
before): mem.alt_inference_value. share equals constant where the share rule's value equals the constant's (r = the constant, p = 0);
share equals constant at 1 where p = 1; the batch paths equal the per-draw code and the kernel the numpy path."""

import functools

import numpy as np
import pytest
import yaml

from model import batch, bchina, bchina_jit, china, phase2, sides
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, unread_rows

PRE, DEC, CONST = "mem.alt_prefill_share", "mem.alt_decode_value", "mem.alt_inference_value"


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return dict(cfg, phase2=cfg["phase6"]), table, make_grid(cfg["horizon"])


def _with(cfg, **m):
    return dict(cfg, model=dict(cfg["model"], **m))


def _P(table, cfg, n, seed):
    names, X = sample(table, n, seed, *sampling_args(cfg))
    return batch.values_batch(table, names, X)


def _run(p, cfg, grid, scen):
    base = china.simulate(p, cfg, grid)
    return base, china.simulate(p, cfg, grid, phase2.specs(cfg)[0][scen], base=base)


def _same(a, b):
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, np.ndarray):
        return a.shape == b.shape and (np.array_equal(a, b, equal_nan=True) if a.dtype.kind == "f" else np.array_equal(a, b))
    return a == b or (a != a and b != b)


def test_flag_variant_sets_and_unread_rows():
    cfg, table, _ = _setup()
    assert cfg["model"]["mem_value"] == "share" and cfg["model"]["memory_tiers"]
    assert cfg["variants"]["mem_value_constant"] == {"mem_value": "constant"}
    plan = yaml.safe_load(open("analysis_plan/analysis_plan.yaml"))
    assert "mem_value_constant" in plan["robustness_rule"]["specs"] and "mem_value_constant" in cfg["phase6"]["specs"]
    assert "mem_value" in sides.verified()[1]
    for v in ("pre_hc49", "chain8b_h49c", "chain8b_cc", "chain8b_dr", "chain8b_spl"):
        assert cfg["variants"][v]["mem_value"] == "constant", v
    assert cfg["variants"]["chain8b_tidy"] == {
        "dom_n0": "none",
        "dom_n0_tied": False,
        "dom_tool_parts": "none",
        "stock0_basis": "output",
        "nonfab_unit": "x_unit",
        "west_perf": "fleet",
        "west_reroute": "instant",
        "cut_start_floor": "none",
        "lag_rule": "lagfix02",
        "smuggled_anchor": "fab",  # D-PILZ-MERGE-SMUGGLING-01/-02: the chain steps carry the smuggled stream before the flip
        "smuggled_response": "share",  # D-PILZ-MERGE-SMUGGLING-03: and its response before the one-for-one bound
        "stock_def": "fu",  # D-PILZ-MERGE-INTEG-06: and the other PILZ flips' rules before
        "licensed_hk_stock": "off",
        "rented_us_migration": "none",
        "us_stock_mirror": "off",
        "mem_value": "constant",
        "licensed_cap": True,
        "lag_basis": "level",
        "rent_fu_bound": "one",
        "licensed_lift": "quarterly",
        "west_outbid_cap": "inside",
        "hbm_import_pace": "flat",
        "rf_ramp": "endpoints",
        "response_cap": "step",
        "hbm_beta": "logic",
        "rented_runoff": "none",
        "west_v4": [],
        "near_need": "pool",
    } and cfg["variants"]["chain8b_memt"] == {
        "dom_n0": "none",
        "dom_n0_tied": False,
        "dom_tool_parts": "none",
        "stock0_basis": "output",
        "nonfab_unit": "x_unit",
        "west_perf": "fleet",
        "west_reroute": "instant",
        "cut_start_floor": "none",
        "lag_rule": "lagfix02",
        "smuggled_anchor": "fab",  # D-PILZ-MERGE-SMUGGLING-01/-02: the chain steps carry the smuggled stream before the flip
        "smuggled_response": "share",  # D-PILZ-MERGE-SMUGGLING-03: and its response before the one-for-one bound
        "stock_def": "fu",  # D-PILZ-MERGE-INTEG-06: and the other PILZ flips' rules before
        "licensed_hk_stock": "off",
        "rented_us_migration": "none",
        "us_stock_mirror": "off",
        "licensed_cap": True,
        "lag_basis": "level",
        "rent_fu_bound": "one",
        "licensed_lift": "quarterly",
        "west_outbid_cap": "inside",
        "hbm_import_pace": "flat",
        "rf_ramp": "endpoints",
        "response_cap": "step",
        "hbm_beta": "logic",
        "rented_runoff": "none",
        "west_v4": [],
        "near_need": "pool",
    }
    assert cfg["phase8b"]["chain"][-15] == {
        "step": "MEMT share value",
        "variant": "chain8b_memt",
        "changes": ["MEMT share value"],
    }  # FX11's, FX13's, OBC's, HIP's, RFP's and FX16's steps after
    assert yaml.safe_load(open("configs/phase8b_changes.yaml"))["changes"]["MEMT share value"] == [PRE, DEC]
    u = unread_rows(cfg, table.index)
    assert CONST in u and PRE not in u and DEC not in u
    u = unread_rows(_with(cfg, mem_value="constant"), table.index)
    assert CONST not in u and PRE in u and DEC in u
    assert PRE in unread_rows(_with(cfg, memory_tiers=False), table.index)


def test_alt_value_rule():
    """The value by share: 1 up to p, then toward r; the better tier lifts it; the training share as before."""
    mem = dict(pre=0.4, dec=0.3, bv=0.8, tv=0.2, inf=np.array([1.0, 0.5]), better=np.array([0.0, 0.5]), drawn=0.0)
    for fitted, h, want in ((0.3, 0.7, 1.0), (0.4, 0.6, 1.0), (0.8, 0.2, 0.5 + 0.5 * 0.3), (1.0, 0.0, 0.4 + 0.6 * 0.3)):
        assert china._alt_value(dict(mem, fitted=fitted), 0, h) == pytest.approx(want, abs=1e-12)
    v = 0.5 + 0.5 * 0.3
    assert china._alt_value(dict(mem, fitted=0.8), 1, 0.2) == pytest.approx(0.5 * (v + 0.5 * (0.8 - v)) + 0.5 * 0.2, abs=1e-12)
    assert china._alt_value(dict(mem, fitted=0.0), 0, 0.0) == 1.0  # no chips: f = 0
    assert china._alt_value(dict(alt_value=np.array([0.7])), 0, 0.5) == 0.7  # constant: the rule before


def test_share_is_constant_at_p_zero_r_constant():
    """With p = 0 the share rule values every capacity-tier chip at r, which is the constant rule's value when r is the constant."""
    cfg, table, grid = _setup()
    P = _P(table, cfg, 3, 311)
    const = _with(cfg, mem_value="constant")
    for i in range(3):
        p = dict(batch.draw(P, i))
        q = dict(p, **{PRE: 0.0, DEC: p[CONST]})
        for scen in ("M", "M-mix"):
            a, b = _run(q, cfg, grid, scen), _run(q, const, grid, scen)
            for x, y in zip(a, b):
                for k in ("C", "N_Z", "made"):
                    assert np.allclose(x[k], y[k], rtol=1e-12, atol=0), (i, scen, k)


def test_share_is_constant_one_at_p_one():
    """With p = 1 the capacity tier never exceeds the prefill share, so every such chip is worth an HBM chip in inference: the constant
    rule at 1. (The trajectories are not bounded in between draw by draw: a lower output wears the tools less, so a later quarter can
    run more of them.)"""
    cfg, table, grid = _setup()
    P = _P(table, cfg, 3, 313)
    const = _with(cfg, mem_value="constant")
    for i in range(3):
        p = dict(batch.draw(P, i))
        a, b = _run(dict(p, **{PRE: 1.0}), cfg, grid, "M"), _run(dict(p, **{CONST: 1.0}), const, grid, "M")
        for x, y in zip(a, b):
            for k in ("C", "N_Z", "made"):
                assert np.allclose(x[k], y[k], rtol=1e-12, atol=0), (i, k)


@pytest.mark.parametrize("variant", [None, "mem_value_constant"])
def test_batch_equals_per_draw(variant):
    cfg, table, grid = _setup()
    c = _with(cfg, **cfg["variants"][variant]) if variant else cfg
    P = _P(table, c, 4, 317)
    for scen in ("M", "M-mix"):
        S = phase2.specs(c)[0][scen]
        bb = bchina.simulate(P, c, grid)
        bm = bchina.simulate(P, c, grid, S, base=bb)
        for i in range(4):
            zb, zm = _run(batch.draw(P, i), c, grid, scen)
            for zz, b in ((zb, bb), (zm, bm)):
                for k in ("C", "N_Z", "made"):
                    assert np.allclose(b[k][i], zz[k], rtol=1e-9, atol=0), (scen, k, i)


@pytest.mark.skipif(not bchina_jit.ON, reason="numba is not installed (or MATCH_NUMBA=0): bchina runs its numpy code")
@pytest.mark.parametrize("rule", ["share", "constant"])
def test_kernel_equals_numpy_path(rule):
    cfg, table, grid = _setup()
    c = _with(cfg, mem_value=rule)
    P = _P(table, c, 8, 331)
    S = phase2.specs(c)[0]["M"]
    out = {}
    try:
        for on in (True, False):
            bchina_jit.ON = on
            b = bchina.simulate(P, c, grid, full=True)
            out[on] = (b, bchina.simulate(P, c, grid, S, base=b, full=True))
    finally:
        bchina_jit.ON = True
    for k in ("C", "N_Z", "made"):
        for j in (0, 1):
            assert np.array_equal(out[True][j][k], out[False][j][k]), (k, j)
