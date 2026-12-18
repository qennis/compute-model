"""Block LB (the independent reading is the high end, not a separate variant): how the drift rows on one curved
channel combine (model.drift_combine drawn, the row svc.drift_combine = w). (1 - w) x the rows' summed D (the rule before: an L-beta
norm of their physical errors on the reference curve) + w x D_rss (the errors in root sum of squares, put back on the curve). The rule
before (variant drift_combine_sum, w fixed at 0) leaves every output as it was; the uncurved channels never change; the batch paths
equal the per-draw code."""

import functools
import math

import numpy as np
import pytest
import yaml

from model import batch, bchina, bchina_jit, china, phase2, sides
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args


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


def _run(p, cfg, grid):
    base = china.simulate(p, cfg, grid)
    return base, china.simulate(p, cfg, grid, phase2.specs(cfg)[0]["M"], base=base)


def _same(a, b):
    """Every array of two outputs equal bit for bit (dicts and lists walked)."""
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, np.ndarray):
        return a.shape == b.shape and (np.array_equal(a, b, equal_nan=True) if a.dtype.kind == "f" else np.array_equal(a, b))
    return a == b or (a != a and b != b)


def test_default_is_drawn_and_the_variant_is_the_rule_before():
    cfg, table, _ = _setup()
    assert cfg["model"]["drift_combine"] == "drawn"
    assert cfg["variants"]["drift_combine_sum"] == {"drift_combine": "sum"}
    lo, c, hi = (float(table.loc["svc.drift_combine", k]) for k in ("value_low", "value_central", "value_high"))
    assert lo == 0.0 and hi == 1.0 and lo <= c <= hi  # w = 0 the rule before, w = 1 independent errors (the high end)
    p = {"svc.drift_combine": 0.7}
    assert china.drift_weight(p, cfg) == 0.7
    assert china.drift_weight(p, _with(cfg, drift_combine="sum")) is None
    assert china.drift_weight(p, {"model": {}}) is None  # a config without the key: the rule before
    assert "drift_combine" in sides.verified()[1]  # a China-only setting
    # the chains: every old-rule set carries the rule before; the last step turns it on
    assert cfg["variants"]["pre_hc49"]["drift_combine"] == "sum" and cfg["variants"]["chain8b_cc"]["drift_combine"] == "sum"
    # block CGH's step follows on the default; LB's step runs on chain8b_lb (CGH's rule before)
    assert {"step": "LB drift combine", "variant": "chain8b_lb", "changes": ["LB drift combine"]} in cfg["phase8b"]["chain"]  # block DR's steps follow
    assert cfg["variants"]["chain8b_lb"] == {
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
        "chip_growth_hbm": "all",
        "demand_response": "off",
        "compliant_stock0": "none",
        "front_end_split": "pooled",
        "near_split": "pooled",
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
    }
    changes = yaml.safe_load(open("configs/phase8b_changes.yaml"))["changes"]
    assert changes["LB drift combine"] == ["svc.drift_combine"]


def test_combine_rows_is_the_rss_of_the_errors_on_the_curve():
    cfg, table, _ = _setup()
    p = {k: float(table.loc[k, "value_central"]) for k in table.index if k.startswith("curve.")}
    for ch in ("overlay", "focus", "cd"):
        d50, b = china._curve(p, cfg, "ref", ch)
        D = np.array([0.0, 0.05, 0.3, 1.2])
        rows = [D, 0.5 * D, 0.25 * D]
        tot = D + 0.5 * D + 0.25 * D
        err = lambda x: d50 * (x / china.LN2) ** (1 / b)  # noqa: B023,E731
        assert np.array_equal(china.combine_rows(p, cfg, ch, tot, rows, 0.0), tot)  # w = 0: the sum, exactly
        rss = china.combine_rows(p, cfg, ch, tot, rows, 1.0)
        assert np.allclose(err(rss), np.sqrt(sum(err(r) ** 2 for r in rows)), rtol=1e-12)  # the errors in quadrature
        # the sum is the errors' L-beta norm; for beta > 2 (every central here) it is below the RSS
        assert np.allclose(err(tot), sum(err(r) ** b for r in rows) ** (1 / b), rtol=1e-12)
        assert b > 2 and np.all(rss[1:] > tot[1:])
        half = china.combine_rows(p, cfg, ch, tot, rows, 0.5)
        assert np.allclose(half, 0.5 * tot + 0.5 * rss, rtol=1e-12)
    # two equal errors: x 2^(1/beta) under the sum (1.235 at the RSS overlay curve's 3.284), x sqrt 2 under the RSS
    d50, b = china._curve(p, cfg, "ref", "overlay")
    assert math.isclose(b, 3.284)
    one = np.array([0.4])
    two = china.combine_rows(p, cfg, "overlay", 2 * one, [one, one], 1.0)
    assert np.allclose((two / one) ** (1 / b), math.sqrt(2), rtol=1e-12) and math.isclose(2 ** (1 / b), 1.2349, rel_tol=1e-4)
    # below beta 2 (the linear overlay curve's central 1.931) the RSS is the smaller
    lin = _with(cfg, overlay_mode="linear")
    b_lin = china._curve(p, lin, "ref", "overlay")[1]
    assert b_lin < 2 and china.combine_rows(p, lin, "overlay", 2 * one, [one, one], 1.0)[0] < 2 * one[0]


def test_the_rule_before_is_w_zero_and_the_variant_changes_nothing():
    """drift_combine sum (the variant) and drawn at w = 0 give the same output, bit for bit, for the baseline and the bill."""
    cfg, table, grid = _setup()
    P = _P(table, cfg, 3, 61)
    for c in (cfg, _with(cfg, overlay_mode="linear"), _with(cfg, curve_ai="n3")):
        for i in range(3):
            p = dict(batch.draw(P, i))
            a = _run(p, _with(c, drift_combine="sum"), grid)
            b = _run(dict(p, **{"svc.drift_combine": 0.0}), c, grid)
            assert _same(a, b), i


def test_uncurved_channels_do_not_move():
    """Under yield_map node_x no channel is on a curve: the row is read nowhere."""
    cfg, table, grid = _setup()
    P = _P(table, cfg, 2, 67)
    nx = _with(cfg, yield_map="node_x")
    for i in range(2):
        p = dict(batch.draw(P, i))
        assert _same(_run(dict(p, **{"svc.drift_combine": 1.0}), nx, grid), _run(p, _with(nx, drift_combine="sum"), grid))


def test_independent_errors_lose_more_where_beta_exceeds_two():
    """At w = 1 the scanners keep less of their output than under the sum, in every draw whose reference betas are above 2."""
    cfg, table, grid = _setup()
    P = _P(table, cfg, 6, 71)
    seen = 0
    for i in range(6):
        p = dict(batch.draw(P, i))
        if min(china._curve(p, cfg, "ref", ch)[1] for ch in ("overlay", "focus", "cd")) <= 2:
            continue
        seen += 1
        _, m0 = _run(p, _with(cfg, drift_combine="sum"), grid)
        _, m1 = _run(dict(p, **{"svc.drift_combine": 1.0}), cfg, grid)
        f0, f1 = m0["fade"]["ai"], m1["fade"]["ai"]
        assert np.all(f1 <= f0 + 1e-15) and np.any(f1 < f0)
    assert seen


@pytest.mark.parametrize("variant", [None, "drift_combine_sum", "overlay_linear"])
def test_batch_equals_per_draw(variant):
    cfg, table, grid = _setup()
    c = _with(cfg, **cfg["variants"][variant]) if variant else cfg
    P = _P(table, c, 4, 73)
    M = phase2.specs(c)[0]["M"]
    bb = bchina.simulate(P, c, grid)
    bm = bchina.simulate(P, c, grid, M, base=bb)
    for i in range(4):
        zb, zm = _run(batch.draw(P, i), c, grid)
        for zz, b in ((zb, bb), (zm, bm)):
            for k in ("C", "N_Z", "made"):
                assert np.allclose(b[k][i], zz[k], rtol=1e-9, atol=0), (k, i)
            for w in ("ai", "rest"):
                assert np.allclose(b["fade"][w][i], zz["fade"][w], rtol=1e-9, atol=0), (w, i)


@pytest.mark.skipif(not bchina_jit.ON, reason="numba is not installed (or MATCH_NUMBA=0): bchina runs its numpy code")
def test_kernel_equals_numpy_path():
    cfg, table, grid = _setup()
    P = _P(table, cfg, 8, 79)
    M = phase2.specs(cfg)[0]["M"]
    out = {}
    try:
        for on in (True, False):
            bchina_jit.ON = on
            b = bchina.simulate(P, cfg, grid, full=True)
            out[on] = (b, bchina.simulate(P, cfg, grid, M, base=b, full=True))
    finally:
        bchina_jit.ON = True
    assert _same(out[True], out[False])
