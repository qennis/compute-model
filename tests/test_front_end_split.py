"""Block SPL (from block HFE's verifier): the AI subfleet's front-end groups pool SMIC's advanced lines, the Huawei-linked fabs and CXMT,
and the pool is counted in logic chips. model.front_end_split split (default): the logic chain's scanners fade on the AI logic curve
alone, CXMT's DRAM share drops out (china.hbm_curve_share None). pooled (variant front_end_pooled, the rule before): the share
fleet.logic.ai_hbm_share fades on CXMT's G4 curve, (1 - h) y(logic) + h y(hbm). The split equals the pool at h = 0 bit for bit; it
loses at least as much as the pool wherever G4 is the gentler curve; the batch paths equal the per-draw code."""

import functools

import numpy as np
import pytest
import yaml

from model import batch, bchina, bchina_jit, china, phase2, sides
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, unread_rows

H = "fleet.logic.ai_hbm_share"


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


def _run(p, cfg, grid, scen="M"):
    base = china.simulate(p, cfg, grid)
    return base, china.simulate(p, cfg, grid, phase2.specs(cfg)[0][scen], base=base)


def _same(a, b):
    """Every array of two outputs equal bit for bit (dicts and lists walked)."""
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, np.ndarray):
        return a.shape == b.shape and (np.array_equal(a, b, equal_nan=True) if a.dtype.kind == "f" else np.array_equal(a, b))
    return a == b or (a != a and b != b)


def test_flag_variant_sets_and_unread_rows():
    cfg, table, _ = _setup()
    assert cfg["model"]["front_end_split"] == "split"
    assert cfg["variants"]["front_end_pooled"] == {"front_end_split": "pooled"}
    plan = yaml.safe_load(open("analysis_plan/analysis_plan.yaml"))
    assert "front_end_pooled" in plan["robustness_rule"]["specs"] and "front_end_pooled" in cfg["phase6"]["specs"]
    assert "front_end_split" in sides.verified()[1]  # a China-only setting
    for v in ("pre_hc49", "chain8b_cc", "chain8b_lb", "chain8b_cgh", "chain8b_cs0"):  # the old-rule sets carry the rule before
        assert cfg["variants"][v]["front_end_split"] == "pooled", v
    assert cfg["variants"]["chain8b_dr"] == {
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
    }  # block TIDY's and MEMT's and FX11's rules before too
    assert cfg["phase8b"]["chain"][-17] == {"step": "SPL front-end split", "variant": "chain8b_spl", "changes": ["SPL front-end split"]}
    assert yaml.safe_load(open("configs/phase8b_changes.yaml"))["changes"]["SPL front-end split"] == []
    # the helper: None under split; the row under pooled; a config without the key is the rule before
    p = {H: 0.4}
    assert china.hbm_curve_share(p, cfg) is None
    assert china.hbm_curve_share(p, _with(cfg, front_end_split="pooled")) == 0.4
    assert china.hbm_curve_share(p, {"model": {}, "china": cfg["china"]}) == 0.4
    # unread: the CXMT share and the G4 curve under split; read under pooled; the G4 rows stay read when the HBM curve is the AI one
    u = unread_rows(_with(cfg, near_split="pooled"), table.index)  # block TIDY: the default's near pool reads the CXMT share
    g4 = [k for k in table.index if k.startswith("curve.g4.")]
    assert H in u and g4 and all(k in u for k in g4)
    pooled = unread_rows(_with(cfg, front_end_split="pooled"), table.index)
    assert H not in pooled and not any(k in pooled for k in g4 if ".overlay_lin" not in k)
    assert all(pooled[k].startswith("model.overlay_mode: rss") for k in g4 if ".overlay_lin" in k)  # block TIDY: rss reads overlay_rss


def test_split_is_the_pool_at_h_zero_bit_for_bit():
    """split equals pooled with fleet.logic.ai_hbm_share = 0, for the baseline and the bill, on the default and two curve variants."""
    cfg, table, grid = _setup()
    P = _P(table, cfg, 3, 83)
    for c in (cfg, _with(cfg, curve_ai="n3"), _with(cfg, overlay_mode="linear")):
        for i in range(3):
            p = dict(batch.draw(P, i))
            a = _run(p, c, grid)
            b = _run(dict(p, **{H: 0.0}), _with(c, front_end_split="pooled"), grid)
            assert _same(a, b), i


def test_uncurved_settings_do_not_move():
    """Under yield_map node_x no scanner channel is on a curve: the flag changes nothing."""
    cfg, table, grid = _setup()
    P = _P(table, cfg, 2, 89)
    nx = _with(cfg, yield_map="node_x")
    for i in range(2):
        p = dict(batch.draw(P, i))
        assert _same(_run(p, nx, grid), _run(p, _with(nx, front_end_split="pooled"), grid))


def test_split_loses_at_least_the_pool_where_g4_is_gentler():
    """The pool's mix (1 - h) y_N+2 + h y_G4 is at least y_N+2 wherever G4 keeps more: the AI subfleet's scanner fade loses at least as
    much under split, and more in some quarter, whenever h > 0 and the cut has begun."""
    cfg, table, grid = _setup()
    P = _P(table, cfg, 4, 97)
    for i in range(4):
        p = dict(batch.draw(P, i))
        _, s = _run(p, cfg, grid)
        _, o = _run(p, _with(cfg, front_end_split="pooled"), grid)
        g = s["fade"]["ai"], o["fade"]["ai"]
        assert np.all(g[0] <= g[1] + 1e-12) and np.any(g[0] < g[1] - 1e-6), i


@pytest.mark.parametrize("variant", [None, "front_end_pooled"])
def test_batch_equals_per_draw(variant):
    cfg, table, grid = _setup()
    c = _with(cfg, **cfg["variants"][variant]) if variant else cfg
    P = _P(table, c, 4, 101)
    for scen in ("M", "M-mix"):
        S = phase2.specs(c)[0][scen]
        bb = bchina.simulate(P, c, grid)
        bm = bchina.simulate(P, c, grid, S, base=bb)
        for i in range(4):
            zb, zm = _run(batch.draw(P, i), c, grid, scen)
            for zz, b in ((zb, bb), (zm, bm)):
                for k in ("C", "N_Z", "made"):
                    assert np.allclose(b[k][i], zz[k], rtol=1e-9, atol=0), (scen, k, i)
                for w in ("ai", "rest"):
                    assert np.allclose(b["fade"][w][i], zz["fade"][w], rtol=1e-9, atol=0), (scen, w, i)


@pytest.mark.skipif(not bchina_jit.ON, reason="numba is not installed (or MATCH_NUMBA=0): bchina runs its numpy code")
@pytest.mark.parametrize("split", ["split", "pooled"])
def test_kernel_equals_numpy_path(split):
    cfg, table, grid = _setup()
    c = _with(cfg, front_end_split=split)
    P = _P(table, c, 8, 103)
    M = phase2.specs(c)[0]["M"]
    out = {}
    try:
        for on in (True, False):
            bchina_jit.ON = on
            b = bchina.simulate(P, c, grid, full=True)
            out[on] = (b, bchina.simulate(P, c, grid, M, base=b, full=True))
    finally:
        bchina_jit.ON = True
    assert _same(out[True], out[False])
