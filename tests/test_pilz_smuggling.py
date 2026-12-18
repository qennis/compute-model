"""PILZ-1234 lane smuggling (D-PILZ-SMUGGLING-01): model.smuggled_anchor world, the smuggled stream as a share of global AI-chip volume
(china.smuggled_world_stream). The rule before (fab, and a config without the key) is unchanged bit for bit; the world stream is its
share x the West core's world shipments in H100e; the per-draw and batched paths agree."""

import functools

import numpy as np
import pytest
import yaml

from model import batch, bchina, china, phase2, sides, west_core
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


def test_the_flag_defaults_to_world_and_is_china_only():
    # D-PILZ-MERGE-SMUGGLING-01: world is the default in configs/toy.yaml; a config without the key keeps the rule before (fab),
    # and the named variant smuggled_fab sets it.
    cfg, table, _ = _setup()
    assert cfg["model"]["smuggled_anchor"] == "world" and china.smuggled_anchor(cfg) == "world"
    # D-PILZ-MERGE-SMUGGLING-03: smuggled_fab is the whole rule before, its response without the one-for-one bound too
    assert cfg["variants"]["smuggled_fab"] == {"smuggled_anchor": "fab", "smuggled_response": "share"}
    assert china.smuggled_anchor({"model": {}}) == "fab"
    with pytest.raises(AssertionError):
        china.smuggled_anchor({"model": {"smuggled_anchor": "nope"}})
    assert "smuggled_anchor" in sides.verified()[1]
    for r in ("nonfab.smuggled.world_share", "nonfab.smuggled.world_drift_near", "nonfab.smuggled.world_drift_late"):
        assert r in table.index


def test_fab_is_bit_for_bit_the_config_without_the_key():
    cfg, table, grid = _setup()
    cfg = dict(cfg, model={k: v for k, v in cfg["model"].items() if k != "smuggled_anchor"})  # the config without the key
    P = _P(table, cfg, 3, 61)
    M = phase2.specs(cfg)[0]["M"]
    fab = _with(cfg, smuggled_anchor="fab")
    for i in range(3):
        p = batch.draw(P, i)
        a, b = china.simulate(p, cfg, grid), china.simulate(p, fab, grid)
        assert np.array_equal(a["N_Z"], b["N_Z"]) and np.array_equal(a["C"], b["C"])
        am, bm = china.simulate(p, cfg, grid, M, base=a), china.simulate(p, fab, grid, M, base=b)
        assert np.array_equal(am["N_Z"], bm["N_Z"])


def test_the_world_stream_is_its_share_times_world_volume():
    cfg, table, grid = _setup()
    w = _with(cfg, smuggled_anchor="world")
    P = _P(table, w, 3, 67)
    q = np.arange(grid.n) * grid.dt_q
    for i in range(3):
        p = batch.draw(P, i)
        S0, _, CN, _, c0 = west_core.shipments({k: v for k, v in p.items() if k.startswith("west_core.")}, w, grid, {}, 1)
        W = (S0 + CN)[0, c0 : c0 + grid.n] * p["west_core.h100e_per_b300e"] / 1e6  # M H100e a quarter
        assert np.allclose(china.world_ai_volume(p, w, grid), W, rtol=1e-12, atol=0)
        share = (
            p["nonfab.smuggled.world_share"]
            * (1 + p["nonfab.smuggled.world_drift_near"]) ** (2.5 + np.minimum(q, 4.0))
            * (1 + p["nonfab.smuggled.world_drift_late"]) ** np.maximum(q - 4.0, 0.0)
        )
        base = china.simulate(p, w, grid)
        want = share * W / p["nonfab.x_unit_mh100e"] * china.nonfab_unit(p, w)[0] * base["chip_rate"][0]
        assert np.allclose(base["nonfab"]["smuggled"], want, rtol=1e-12, atol=0)
        old = china.simulate(p, _with(cfg, smuggled_anchor="fab"), grid)
        for k in china.nonfab_keys(cfg["model"]):  # only the smuggled stream moves
            if k != "smuggled":
                assert np.allclose(base["nonfab"][k], old["nonfab"][k], rtol=1e-12, atol=0), k


def test_batch_equals_per_draw_under_world():
    cfg, table, grid = _setup()
    w = _with(cfg, smuggled_anchor="world")
    P = _P(table, w, 4, 71)
    M = phase2.specs(w)[0]["M"]
    bb = bchina.simulate(P, w, grid)
    bm = bchina.simulate(P, w, grid, M, base=bb)
    for i in range(4):
        p = batch.draw(P, i)
        zb = china.simulate(p, w, grid)
        zm = china.simulate(p, w, grid, M, base=zb)
        for zz, b in ((zb, bb), (zm, bm)):
            assert np.allclose(b["C"][i], zz["C"], rtol=1e-9, atol=0), i
            assert np.allclose(b["N_Z"][i], zz["N_Z"], rtol=1e-9, atol=0), i
            assert np.allclose(b["nonfab"]["smuggled"][i], zz["nonfab"]["smuggled"], rtol=1e-9, atol=0), i


def test_the_west_core_functions_china_reads_are_china_code():
    """The batch-sharing scan (model/sides.py) counts the west_core functions the China path calls as China code, so every model
    setting they read stays in the China key (never West-only): a future flag read inside west_core.shipments cannot share China runs."""
    import re

    clo = sides.west_core_closure()
    assert {"shipments", "_vec", "_qindex"} <= set(clo)
    china_text = sides.sources()[0]
    read = set()
    for src in clo.values():
        read |= set(re.findall(r"""\["model"\]\.get\(\s*["'](\w+)["']""", src))
        read |= set(re.findall(r"""\["model"\]\[["'](\w+)["']\]""", src))
    assert "west_core_cn_scale" in read
    west_only = sides.verified()[0]
    for k in read:
        assert k in sides.tokens(china_text) and k not in west_only, k
    # the guard works on a setting the hand list still names West-only: put one in WEST_ONLY and it is dropped
    assert "west_core_cn_scale" not in west_only


def test_world_share_a_deeper_cut_stays_bounded_and_never_passes_the_baseline():
    """D-PILZ-MERGE-SMUGGLING-02: under smuggled_anchor world with smuggled_response share (the rule before -03) a deeper allied cut (A2
    against half of it) can leave China slightly MORE compute at some step: the demand response's smuggled channel (nonfab.smuggled.e_short
    x the shortfall x the stream) is a share of a much larger stream, and its cap restores toward the baseline. Measured at most +0.98%
    at the candidate (seed 7, draws 1 and 10); never above the baseline; with the response off, or under fab, exactly monotone. Pinned
    here so a change shows."""
    from model.core import values

    cfg, table, grid = _setup()
    cfg = _with(cfg, smuggled_response="share")
    names, X = sample(table, 40, 7)
    a2 = cfg["scenarios"]["allied"]["A2"]
    half = {k: 0.5 * x for k, x in a2.items()}
    worst = {}
    for label, c in (("world", cfg), ("off", _with(cfg, demand_response="off")), ("fab", _with(cfg, smuggled_anchor="fab"))):
        w = 0.0
        for i in (1, 10):
            p = values(table, dict(zip(names, X[i])))
            b = china.simulate(p, c, grid)
            h, f = china.simulate(p, c, grid, half, base=b), china.simulate(p, c, grid, a2, base=b)
            assert np.all(f["C"] <= b["C"] * (1 + 1e-9)) and np.all(h["C"] <= b["C"] * (1 + 1e-9))
            w = max(w, float(np.max(f["C"] / h["C"] - 1)))
        worst[label] = w
    assert 0.0 < worst["world"] <= 0.02, worst
    assert worst["off"] <= 1e-9 and worst["fab"] <= 1e-9, worst


@pytest.mark.parametrize("seed,draws", [(7, (1, 10)), (3, (0, 2, 5)), (11, (0, 4))])
def test_default_a_deeper_cut_never_leaves_china_more_compute(seed, draws):
    """D-PILZ-MERGE-SMUGGLING-03: under the defaults (world, smuggled_response replace) the strict property holds again: A2 never leaves
    China more compute than half of it at any step (the draws where share broke it included), and neither passes the baseline."""
    from model.core import values

    cfg, table, grid = _setup()
    assert cfg["model"]["smuggled_response"] == "replace" and cfg["model"]["smuggled_anchor"] == "world"
    names, X = sample(table, 40, seed)
    a2 = cfg["scenarios"]["allied"]["A2"]
    half = {k: 0.5 * x for k, x in a2.items()}
    for i in draws:
        p = values(table, dict(zip(names, X[i])))
        b = china.simulate(p, cfg, grid)
        h, f = china.simulate(p, cfg, grid, half, base=b), china.simulate(p, cfg, grid, a2, base=b)
        assert np.all(f["C"] <= b["C"] * (1 + 1e-9)) and np.all(h["C"] <= b["C"] * (1 + 1e-9))
        assert np.all(f["C"] <= h["C"] * (1 + 1e-12)), (i, float(np.max(f["C"] / h["C"] - 1)))


def test_the_response_flag_defaults_to_replace_and_share_is_the_config_without_the_key():
    """D-PILZ-MERGE-SMUGGLING-03: replace is the default; share (variant smuggled_response_share, and a config without the key) is the rule
    before, bit for bit, in the baseline and under a cut."""
    from model.core import values

    cfg, table, grid = _setup()
    assert china.smuggled_response(cfg) == "replace" and china.smuggled_response({"model": {}}) == "share"
    assert cfg["variants"]["smuggled_response_share"] == {"smuggled_response": "share"}
    with pytest.raises(AssertionError):
        china.smuggled_response({"model": {"smuggled_response": "nope"}})
    nokey = dict(cfg, model={k: v for k, v in cfg["model"].items() if k != "smuggled_response"})
    share = _with(cfg, smuggled_response="share")
    names, X = sample(table, 40, 7)
    a2 = cfg["scenarios"]["allied"]["A2"]
    for i in (1, 10):
        p = values(table, dict(zip(names, X[i])))
        a, b = china.simulate(p, nokey, grid), china.simulate(p, share, grid)
        assert np.array_equal(a["N_Z"], b["N_Z"]) and np.array_equal(a["C"], b["C"])
        am, bm = china.simulate(p, nokey, grid, a2, base=a), china.simulate(p, share, grid, a2, base=b)
        assert np.array_equal(am["N_Z"], bm["N_Z"]) and np.array_equal(am["C"], bm["C"])
        assert np.array_equal(am["nonfab"]["smuggled"], bm["nonfab"]["smuggled"])


@pytest.mark.parametrize("kernel", [True, False])
def test_replace_batch_equals_per_draw_where_the_bound_binds(kernel):
    """D-PILZ-MERGE-SMUGGLING-03: the bound in china.simulate, bchina's numpy path and its kernel (bchina_jit) agree, on draws where it
    binds (replace differs from share), under A2."""
    from model import bchina_jit

    if kernel and not bchina_jit.ON:
        pytest.skip("numba is not installed")
    cfg, table, grid = _setup()
    P = _P(table, cfg, 12, 7)
    a2 = cfg["scenarios"]["allied"]["A2"]
    on = bchina_jit.ON
    try:
        bchina_jit.ON = kernel
        bb = bchina.simulate(P, cfg, grid)
        bm = bchina.simulate(P, cfg, grid, a2, base=bb)
    finally:
        bchina_jit.ON = on
    bound = 0
    for i in range(12):
        p = batch.draw(P, i)
        zb = china.simulate(p, cfg, grid)
        zm = china.simulate(p, cfg, grid, a2, base=zb)
        assert np.allclose(bm["C"][i], zm["C"], rtol=1e-9, atol=0), i
        assert np.allclose(bm["N_Z"][i], zm["N_Z"], rtol=1e-9, atol=0), i
        assert np.allclose(bm["nonfab"]["smuggled"][i], zm["nonfab"]["smuggled"], rtol=1e-9, atol=0), i
        sh = china.simulate(p, _with(cfg, smuggled_response="share"), grid, a2, base=china.simulate(p, _with(cfg, smuggled_response="share"), grid))
        bound += not np.allclose(sh["nonfab"]["smuggled"], zm["nonfab"]["smuggled"], rtol=1e-12, atol=0)
    assert bound > 0  # the bound binds on at least one of these draws, so the comparison tests it
