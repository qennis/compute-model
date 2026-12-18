"""Block TIDY item 3 (block SPL section 6, item 2): the logic chain's near pool (the AI fabs' other products, which the mix channel moves
onto AI lines and whose servicers the service channel redirects under mix) holds CXMT's commodity-DRAM tools. model.near_split split
(default): the pool less CXMT's share, near x (1 - fleet.logic.ai_hbm_share) (china.near_cxmt_share). pooled (variant near_pooled, the
rule before): the whole pool. FX11 (AR11 #1, as decided): the split applies to the tools moved (the mix channel and the idle
pool) only; the service channel's donors under mix keep the whole pool (servicers are not firm-specific). split equals pooled at h = 0
bit for bit; with no reallocation the flag moves nothing; the service fade is the same under split and pooled; the split never gives the
AI subfleet more; the batch paths equal the per-draw code and the kernel the numpy path."""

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


def _run(p, cfg, grid, scen):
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
    assert cfg["model"]["near_split"] == "split"
    assert cfg["variants"]["near_pooled"] == {"near_split": "pooled"}
    plan = yaml.safe_load(open("analysis_plan/analysis_plan.yaml"))
    assert "near_pooled" in plan["robustness_rule"]["specs"] and "near_pooled" in cfg["phase6"]["specs"]
    assert "near_split" in sides.verified()[1]  # a China-only setting
    for v in ("pre_hc49", "chain8b_h49c", "chain8b_cc", "chain8b_lb", "chain8b_cgh", "chain8b_cs0", "chain8b_dr"):  # the old-rule sets
        assert cfg["variants"][v]["near_split"] == "pooled", v
    assert cfg["variants"]["chain8b_spl"] == {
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
    }  # block MEMT's and FX11's rules before too
    assert cfg["phase8b"]["chain"][-16] == {
        "step": "TIDY near split",
        "variant": "chain8b_tidy",
        "changes": ["TIDY near split"],
    }  # MEMT's, FX11's, FX13's, OBC's, HIP's, RFP's and FX16's steps after
    assert yaml.safe_load(open("configs/phase8b_changes.yaml"))["changes"]["TIDY near split"] == []
    # the helper: the row on the logic chain under split; None on the HBM chain, under pooled and without china.hbm_share
    p = {H: 0.4}
    assert china.near_cxmt_share(p, cfg, "logic") == 0.4
    assert china.near_cxmt_share(p, cfg, "hbm") is None
    assert china.near_cxmt_share(p, _with(cfg, near_split="pooled"), "logic") is None
    assert china.near_cxmt_share(p, {"model": {}, "china": cfg["china"]}, "logic") is None
    assert china.near_cxmt_share(p, dict(cfg, china={k: v for k, v in cfg["china"].items() if k != "hbm_share"}), "logic") is None
    # the CXMT share is read by the near pool under split (even with front_end_split split), unread under near_pooled
    assert H not in unread_rows(cfg, table.index)
    assert H in unread_rows(_with(cfg, near_split="pooled"), table.index)
    assert H not in unread_rows(_with(cfg, near_split="pooled", front_end_split="pooled"), table.index)


def test_split_is_pooled_at_h_zero_and_moves_nothing_without_reallocation():
    cfg, table, grid = _setup()
    P = _P(table, cfg, 3, 211)
    pooled = _with(cfg, near_split="pooled")
    for i in range(3):
        p = dict(batch.draw(P, i))
        for scen in ("M-mix", "M-full"):
            assert _same(_run(dict(p, **{H: 0.0}), cfg, grid, scen), _run(dict(p, **{H: 0.0}), pooled, grid, scen)), (i, scen)
        assert _same(_run(p, cfg, grid, "M"), _run(p, pooled, grid, "M")), i  # no reallocation: no near pool read
        b = china.simulate(p, cfg, grid)
        assert _same(b, china.simulate(p, pooled, grid)), i  # the baseline moves no tool


def test_split_never_gives_the_ai_subfleet_more():
    """A smaller donor pool fills less of the gap. With the demand response off (it answers a deeper shortfall with more imports),
    China's installed compute under M-mix is lower somewhere by over 1% and nowhere higher by more than 1e-4 relative (the donors keep
    their tools, so the rest's own output, which also counts, can rise a hair)."""
    cfg, table, grid = _setup()
    cfg = _with(cfg, demand_response="off", near_need="pool")  # TIDY's rule as measured (FIX-086's near_need logic: tests/test_near_need.py)
    P = _P(table, cfg, 6, 223)
    pooled = _with(cfg, near_split="pooled")
    lower = False
    for i in range(6):
        p = dict(batch.draw(P, i))
        _, s = _run(p, cfg, grid, "M-mix")
        _, o = _run(p, pooled, grid, "M-mix")
        assert np.all(s["C"] <= o["C"] * (1 + 1e-4)), i
        lower |= bool(np.any(s["C"] < o["C"] * 0.99))
    assert lower


def test_flag_equals_the_measured_rule():
    """The flag is the rule block TIDY measured (evidence/provenance/hillclimb/rederive/TIDY/mix_cxmt_effect.py) as FX11 narrowed it: the logic chain's
    near pool scaled by 1 - h for the tools moved on the rule before, the service channel reading the whole pool, bit for bit on the
    batch path."""
    cfg, table, grid = _setup()
    cfg = _with(cfg, near_need="pool")  # TIDY's rule as measured: the need on the whole s (FIX-086's rule before)
    P = _P(table, cfg, 4, 227)
    pooled = _with(cfg, near_split="pooled")
    S = phase2.specs(cfg)[0]["M-mix"]
    orig = bchina._fleet_shares

    def scaled(p, grid, name, chain, cfg_model, N):
        out = orig(p, grid, name, chain, cfg_model, N)
        if chain == "logic":
            out = dict(out, near=out["near"] * (1.0 - np.asarray(p[H], dtype=float).reshape(-1, 1)), near_svc=out["near"])
        return out

    bb = bchina.simulate(P, cfg, grid)
    want = bchina.simulate(P, cfg, grid, S, base=bb)
    try:
        bchina._fleet_shares = scaled
        bp = bchina.simulate(P, pooled, grid)
        got = bchina.simulate(P, pooled, grid, S, base=bp)
    finally:
        bchina._fleet_shares = orig
    assert _same(bb, bp) and _same(want, got)


def test_service_channel_reads_the_whole_near_pool():
    """FX11 (AR11 #1): the near split moves tools only. Under mix the service channel's donors are the whole near pool, so the scanner
    fade (the AI subfleet's and the rest's, which only the service channel's coverage moves) is the same under split and pooled, bit
    for bit, under mix as under the far policies (full, floor), whose service donors are the far pool."""
    cfg, table, grid = _setup()
    P = _P(table, cfg, 4, 239)
    pooled = _with(cfg, near_split="pooled")
    moved = False
    for i in range(4):
        p = dict(batch.draw(P, i))
        _, s = _run(p, cfg, grid, "M-mix")
        _, o = _run(p, pooled, grid, "M-mix")
        assert _same(s["fade"], o["fade"]), i
        moved |= not np.array_equal(s["C"], o["C"])  # the mix channel still moves fewer tools
        for scen in ("M-full", "M-floor"):
            assert _same(_run(p, cfg, grid, scen)[1]["fade"], _run(p, pooled, grid, scen)[1]["fade"]), (i, scen)
    assert moved


@pytest.mark.parametrize("variant", [None, "near_pooled", "near_need_pool"])
def test_batch_equals_per_draw(variant):
    cfg, table, grid = _setup()
    c = _with(cfg, **cfg["variants"][variant]) if variant else cfg
    P = _P(table, c, 4, 229)
    for scen in ("M-mix", "M-full"):
        S = phase2.specs(c)[0][scen]
        bb = bchina.simulate(P, c, grid)
        bm = bchina.simulate(P, c, grid, S, base=bb)
        for i in range(4):
            zb, zm = _run(batch.draw(P, i), c, grid, scen)
            for zz, b in ((zb, bb), (zm, bm)):
                for k in ("C", "N_Z", "made"):
                    assert np.allclose(b[k][i], zz[k], rtol=1e-9, atol=0), (scen, k, i)


@pytest.mark.skipif(not bchina_jit.ON, reason="numba is not installed (or MATCH_NUMBA=0): bchina runs its numpy code")
@pytest.mark.parametrize("split", ["split", "pooled"])
def test_kernel_equals_numpy_path(split):
    cfg, table, grid = _setup()
    c = _with(cfg, near_split=split)
    P = _P(table, c, 8, 233)
    S = phase2.specs(c)[0]["M-mix"]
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
            assert np.allclose(out[True][j][k], out[False][j][k], rtol=1e-9, atol=0), (k, j)
