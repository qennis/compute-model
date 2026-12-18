"""FIX-086 (D301, D-HC-75): model.near_need. Under near_split split the logic chain's near donors are CXMT-free,
near x (1 - h), h = fleet.logic.ai_hbm_share; logic (default) puts the AI subfleet the reallocation fills on the same base, s x (1 - h)
(the split dict's s_ai: the need, the AI side's idle and parts terms, the conversion back to output), the rest's 1 - s and the service
channel unchanged. pool (variant near_need_pool, the rule before): the need on the whole s. Checks: the flag is a no-op wherever the
near split is (pooled, h = 0, the HBM chain, no reallocation); under mix, on the logic base, the AI subfleet's reallocated output is the
pooled rule's (the share scales out of need and donors alike) while the rest keeps CXMT's near tools; the rule before is the default
model with s_ai dropped; the old-rule sets and the chain carry it; batch, per-draw and kernel paths agree (tests/test_near_split.py)."""

import functools

import numpy as np
import yaml

from model import batch, bchina, china, phase2, sides
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args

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
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, np.ndarray):
        return a.shape == b.shape and (np.array_equal(a, b, equal_nan=True) if a.dtype.kind == "f" else np.array_equal(a, b))
    return a == b or (a != a and b != b)


def _strip(z):
    """An output with the split dicts' s_ai key dropped (the only key the flag adds)."""
    if isinstance(z, dict):
        return {k: _strip(v) for k, v in z.items() if k != "s_ai"}
    if isinstance(z, (list, tuple)):
        return type(z)(_strip(v) for v in z)
    return z


def test_config_and_records():
    cfg, _, _ = _setup()
    assert cfg["model"]["near_need"] == "logic" and cfg["model"]["near_split"] == "split"
    assert cfg["variants"]["near_need_pool"] == {"near_need": "pool"}
    assert "near_need_pool" in cfg["phase6"]["specs"]
    assert "near_need" in sides.verified()[1]
    assert cfg["phase8b"]["chain"][-1] == {"step": "R2 near need", "variant": "default", "changes": ["R2 near need", "restructure (D-RS lanes)"]}  # D-RS-RED-12
    assert cfg["variants"]["chain8b_v4"] == {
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
        "near_need": "pool",
    }
    assert yaml.safe_load(open("configs/phase8b_changes.yaml"))["changes"]["R2 near need"] == []
    for name, v in cfg["variants"].items():  # every old-rule set that carries the v4 West rule before carries this one
        if v.get("west_v4") == [] and name != "west_v4_none":
            assert v.get("near_need") == "pool", name


def test_no_op_where_the_near_split_is():
    """near_split pooled, h = 0, and no reallocation (M): logic equals pool bit for bit (the s_ai key aside)."""
    cfg, table, grid = _setup()
    P = _P(table, cfg, 3, 307)
    pool = _with(cfg, near_need="pool")
    for i in range(3):
        p = dict(batch.draw(P, i))
        for scen in ("M-mix", "M-full", "M-floor"):
            assert _same(_run(p, _with(cfg, near_split="pooled"), grid, scen), _run(p, _with(pool, near_split="pooled"), grid, scen)), (i, scen)
            assert _same(_strip(_run(dict(p, **{H: 0.0}), cfg, grid, scen)), _strip(_run(dict(p, **{H: 0.0}), pool, grid, scen))), (i, scen)
        assert _same(_strip(_run(p, cfg, grid, "M")), _strip(_run(p, pool, grid, "M"))), i
        assert _same(_strip(china.simulate(p, cfg, grid)), _strip(china.simulate(p, pool, grid))), i


def test_mix_on_one_base():
    """Under M-mix (the mix channel alone, no floor) h scales out of the need and the donors alike: the logic groups' reallocated AI
    output equals the near_pooled rule's (rtol 1e-9), the share of the gap left short too, while the tools moved from the rest are the
    share 1 - h of the pooled rule's (CXMT's near tools stay where they are). The HBM groups are untouched."""
    cfg, table, grid = _setup()
    cfg = _with(cfg, demand_response="off", fleet_wear="shared")  # D-RS-B4A-02: a bar of the rule before (fleet_wear shared); anchored is the default since
    P = _P(table, cfg, 4, 311)
    pooled = _with(cfg, near_split="pooled")
    logic_groups = [g for g, gc in cfg["china"]["groups"].items() if gc["chain"] == "logic"]
    moved_any = False
    for i in range(4):
        p = dict(batch.draw(P, i))
        _, a = _run(p, cfg, grid, "M-mix")
        _, b = _run(p, pooled, grid, "M-mix")
        for g in logic_groups:
            assert np.allclose(a["realloc"]["raw_ai"][g], b["realloc"]["raw_ai"][g], rtol=1e-9, atol=1e-12), (i, g)
            assert np.allclose(a["realloc"]["short"][g], b["realloc"]["short"][g], rtol=1e-9, atol=1e-12), (i, g)
            assert np.allclose(a["realloc"]["moved"][g], b["realloc"]["moved"][g] * (1 - p[H]), rtol=1e-9, atol=1e-12), (i, g)
            moved_any |= bool(np.any(b["realloc"]["moved"][g] > 1e-9))
    assert moved_any


def test_rule_before_is_the_need_on_the_whole_s():
    """near_need pool: the batch path with s_ai never set equals the default model run at near_need pool (the rule before), and
    differs from logic under M-mix."""
    cfg, table, grid = _setup()
    P = _P(table, cfg, 4, 313)
    S = phase2.specs(cfg)[0]["M-mix"]
    pool = _with(cfg, near_need="pool")
    bp = bchina.simulate(P, pool, grid)
    mp = bchina.simulate(P, pool, grid, S, base=bp)
    bl = bchina.simulate(P, cfg, grid)
    ml = bchina.simulate(P, cfg, grid, S, base=bl)
    assert np.array_equal(bp["C"], bl["C"])  # the baseline moves no tool
    assert not np.array_equal(mp["C"], ml["C"])


def test_idle_gross_on_one_base():
    """FIX-086b (D305, D-HC-76): under idle_tools with idle_pool gross (variant idle_tools_gross) the gross idle pool,
    idle x fab, held CXMT's share h while near_need logic put the need on s x (1 - h); the pool is now scaled by s_ai / s, so under M
    (the idle channel alone) the logic AI subfleet's output is the rule before FIX-086's (near_need pool) and the near_pooled rule's, and
    the net pools (net, net_ai) are untouched by this fix."""
    cfg, table, grid = _setup()
    gross = _with(cfg, idle_tools=True, idle_pool="gross")
    P = _P(table, gross, 4, 317)
    logic_groups = [g for g, gc in cfg["china"]["groups"].items() if gc["chain"] == "logic"]
    topped = False
    for i in range(4):
        p = dict(batch.draw(P, i))
        assert p[H] > 0
        _, a = _run(p, gross, grid, "M")
        _, b = _run(p, _with(gross, near_need="pool"), grid, "M")
        _, c = _run(p, _with(gross, near_split="pooled"), grid, "M")
        _, d = _run(p, cfg, grid, "M")  # no idle pool: what the idle channel adds
        for g in logic_groups:
            assert np.allclose(a["realloc"]["raw_ai"][g], b["realloc"]["raw_ai"][g], rtol=1e-9, atol=1e-12), (i, g)
            assert np.allclose(a["realloc"]["raw_ai"][g], c["realloc"]["raw_ai"][g], rtol=1e-9, atol=1e-12), (i, g)
            topped |= bool(np.any(a["realloc"]["raw_ai"][g] > d["realloc"]["raw_ai"][g] + 1e-9))
        assert np.allclose(a["C"], b["C"], rtol=1e-9, atol=1e-12), i
    assert topped
    # the batch path (numpy and kernel alike: tests/test_batch_china.py runs idle_tools_gross on both) agrees with the per-draw one
    S = phase2.specs(gross)[0]["M"]
    bb = bchina.simulate(P, gross, grid)
    mb = bchina.simulate(P, gross, grid, S, base=bb)
    bq = bchina.simulate(P, _with(gross, near_need="pool"), grid)
    mq = bchina.simulate(P, _with(gross, near_need="pool"), grid, S, base=bq)
    assert np.allclose(mb["C"], mq["C"], rtol=1e-9, atol=1e-12)


def test_mix_on_one_base_under_consistent():
    """test_mix_on_one_base's relations under the default consistent (D-RS-B4A-05; the same bars as anchored v1's, below, which hold). They hold exactly until the logic groups first move tools: after
    that the two rules move different numbers of tools (pooled moves 1 / (1 - h) times as many), and under anchored the moved tools
    wear at the AI chain's utilisation and the rest at its own, so wear, and through the parts pools the AI output, differ (by about
    1% at most at these draws); under shared the whole pool wore at one utilisation whoever held the tools."""
    cfg, table, grid = _setup()
    cfg = _with(cfg, demand_response="off")
    assert cfg["model"]["fleet_wear"] == "consistent"
    P = _P(table, cfg, 4, 311)
    pooled = _with(cfg, near_split="pooled")
    logic_groups = [g for g, gc in cfg["china"]["groups"].items() if gc["chain"] == "logic"]
    for i in range(4):
        p = dict(batch.draw(P, i))
        _, a = _run(p, cfg, grid, "M-mix")
        _, b = _run(p, pooled, grid, "M-mix")
        t1 = min(int(np.flatnonzero(b["realloc"]["moved"][g] > 1e-9)[0]) for g in logic_groups) + 1  # wear acts the step after
        for g in logic_groups:
            x, y = a["realloc"]["raw_ai"][g], b["realloc"]["raw_ai"][g]
            assert np.allclose(x[:t1], y[:t1], rtol=1e-9, atol=1e-12), (i, g)
            assert np.allclose(x, y, rtol=0.02), (i, g)


def test_mix_on_one_base_under_anchored_v1():
    """test_mix_on_one_base's relations under anchored v1 (the default before D-RS-B4A-05). They hold exactly until the logic groups first move tools: after
    that the two rules move different numbers of tools (pooled moves 1 / (1 - h) times as many), and under anchored the moved tools
    wear at the AI chain's utilisation and the rest at its own, so wear, and through the parts pools the AI output, differ (by about
    1% at most at these draws); under shared the whole pool wore at one utilisation whoever held the tools."""
    cfg, table, grid = _setup()
    cfg = _with(cfg, demand_response="off")
    cfg = _with(cfg, fleet_wear="anchored")  # D-RS-B4A-05: pinned to the slice anchored v1 (the default before)
    P = _P(table, cfg, 4, 311)
    pooled = _with(cfg, near_split="pooled")
    logic_groups = [g for g, gc in cfg["china"]["groups"].items() if gc["chain"] == "logic"]
    for i in range(4):
        p = dict(batch.draw(P, i))
        _, a = _run(p, cfg, grid, "M-mix")
        _, b = _run(p, pooled, grid, "M-mix")
        t1 = min(int(np.flatnonzero(b["realloc"]["moved"][g] > 1e-9)[0]) for g in logic_groups) + 1  # wear acts the step after
        for g in logic_groups:
            x, y = a["realloc"]["raw_ai"][g], b["realloc"]["raw_ai"][g]
            assert np.allclose(x[:t1], y[:t1], rtol=1e-9, atol=1e-12), (i, g)
            assert np.allclose(x, y, rtol=0.02), (i, g)
