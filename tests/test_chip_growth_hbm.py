"""Block CGH: model.chip_growth_hbm logic on the batch engine and the default. The yield-and-node share of chip
growth (conv.chip_growth_tool_share) raises only the logic chain's chips: made = min(logic chips x gain^s, HBM chips + the memory
tiers) x gain^(1 - s), under bottleneck_mode min and not under chip_growth_cut. all (variant chip_growth_hbm_all) is the rule before.
Both rules on the per-draw code and both batch paths (the kernel and bchina's numpy code), equal bit for bit."""

import functools

import numpy as np
import pytest
import yaml

from model import batch, bchina, bchina_jit, china, phase2
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, unread_rows
from tests.test_batch_china import _check, _diff

ROW = "conv.chip_growth_tool_share"


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return cfg, table, make_grid(cfg["horizon"])


def _with(cfg, **m):
    return dict(cfg, model=dict(cfg["model"], **m))


def _P(cfg, n, seed):
    _, table, _ = _setup()
    names, X = sample(table, n, seed, *sampling_args(cfg))
    return batch.values_batch(table, names, X)


def _configs():
    cfg, _, _ = _setup()
    p2 = dict(cfg, phase2=cfg["phase6"])
    return {
        "default": p2,
        "all": _with(p2, **cfg["variants"]["chip_growth_hbm_all"]),
        "stock_all": _with(p2, stock_def="all"),
        "memory_hbm_only": _with(p2, memory_tiers=False),
        "nonfab_merged": _with(p2, nonfab="merged"),
        "mem_basis_output": _with(p2, mem_basis="output"),
    }


def test_logic_is_the_default_and_all_the_rule_before():
    cfg, table, _ = _setup()
    assert cfg["model"]["chip_growth_hbm"] == "logic"
    assert cfg["variants"]["chip_growth_hbm_all"] == {"chip_growth_hbm": "all"}
    assert "chip_growth_hbm_logic" not in cfg["variants"]
    plan = yaml.safe_load(open("analysis_plan/analysis_plan.yaml"))
    assert "chip_growth_hbm_all" in plan["robustness_rule"]["specs"]
    assert "chip_growth_hbm_all" in cfg["phase6"]["specs"]
    for v in ("pre_hc49", "chain8b_fix084", "chain8b_cc", "chain8b_lb"):
        assert cfg["variants"][v]["chip_growth_hbm"] == "all", v
    assert {"step": "CGH hbm growth", "variant": "chain8b_cgh", "changes": ["CGH hbm growth"]} in cfg["phase8b"]["chain"]  # block DR's steps follow
    assert bchina.supports(cfg) and bchina.supports(_with(cfg, chip_growth_hbm="all"))
    # the tool share is read under logic (bottleneck min) and not under all or another bottleneck mode (chip_growth_cut none)
    assert ROW not in unread_rows(cfg, table.index)
    assert ROW in unread_rows(_with(cfg, chip_growth_hbm="all"), table.index)
    assert ROW in unread_rows(_with(cfg, bottleneck_mode="ces"), table.index)
    assert ROW not in unread_rows(_with(cfg, chip_growth_hbm="all", chip_growth_cut="shortfall"), table.index)


def test_logic_is_the_formula_and_all_is_chip_rate_times_gain():
    cfg, _, grid = _setup()
    P = _P(cfg, 3, 61)
    hbm_only = _with(cfg, memory_tiers=False)  # no memory tiers: the HBM side is the HBM chain's chips alone
    groups = china.active(cfg)["china"]["groups"]
    logic = [g for g in groups if groups[g]["chain"] == "logic"]
    hbm = [g for g in groups if groups[g]["chain"] == "hbm"]
    for i in range(3):
        p = batch.draw(P, i)
        gain = china._grown(p, cfg, grid, p["conv.chip_growth_q"], np.arange(grid.n) * grid.dt_q)
        a = china.simulate(p, _with(hbm_only, chip_growth_hbm="all"), grid)
        b = china.simulate(p, hbm_only, grid)
        assert np.array_equal(a["made"], a["chip_rate"] * gain)  # all: the rule before
        L = np.min([b["chips"][g] for g in logic], axis=0)  # in grown units (x gain^s) under logic
        H = np.min([b["chips"][g] for g in hbm], axis=0)
        s = p[ROW]
        assert np.allclose(b["made"], np.minimum(L, H) * gain ** (1 - s), rtol=1e-12, atol=0)
        assert np.allclose(b["made"], b["chip_rate"] * gain, rtol=1e-12, atol=0)  # chip_rate is made / gain
        # the bottleneck reads the grown logic chips: utilisation follows the chain that binds after growth
        for g in hbm:
            assert np.allclose(b["util"][g], np.minimum(1.0, np.minimum(L, H) / b["chips"][g]), rtol=1e-12)
        assert np.all(b["made"] <= a["made"] * (1 + 1e-12))  # gain >= 1: logic never adds chips
        c = china.simulate(p, cfg, grid)
        assert np.all(c["made"] <= china.simulate(p, _with(cfg, chip_growth_hbm="all"), grid)["made"] * (1 + 1e-12))
        # a share of 0: every chip made grows at the full rate, the rule before exactly
        p0 = dict(p, **{ROW: 0.0})
        assert np.array_equal(china.simulate(p0, cfg, grid)["made"], china.simulate(p0, _with(cfg, chip_growth_hbm="all"), grid)["made"])


def test_other_bottleneck_modes_and_the_slip_ignore_the_flag():
    cfg, _, grid = _setup()
    P = _P(cfg, 2, 67)
    p = batch.draw(P, 0)
    for m in ({"bottleneck_mode": "ces"}, {"bottleneck_mode": "yield"}, {"chip_growth_cut": "shortfall"}):
        a = china.simulate(p, _with(cfg, chip_growth_hbm="all", **m), grid)
        b = china.simulate(p, _with(cfg, chip_growth_hbm="logic", **m), grid)
        assert not _diff(a, b), m
        bb = bchina.simulate(P, _with(cfg, chip_growth_hbm="logic", **m), grid)
        ba = bchina.simulate(P, _with(cfg, chip_growth_hbm="all", **m), grid)
        assert not _diff(ba, bb), m


@pytest.mark.parametrize("name", ["default", "all", "stock_all", "memory_hbm_only", "nonfab_merged", "mem_basis_output"])
def test_batch_equals_per_draw(name):
    """Both rules, the baseline and every allied text, bit for bit (the batch twin's own standard)."""
    c = _configs()[name]
    _, _, grid = _setup()
    scen = [None] + list(phase2.specs(c)[0])
    bad = _check(c, grid, _P(c, 4, 71), scen, full=True)
    assert not bad, "\n".join(bad[:20])


@pytest.mark.parametrize("name", ["default", "all", "memory_hbm_only"])
def test_kernel_equals_numpy_path(name):
    c = _configs()[name]
    _, _, grid = _setup()
    P = _P(c, 40, 73)
    allied = phase2.specs(c)[0]
    out = {}
    try:
        for on in (True, False):
            bchina_jit.ON = on
            b = bchina.simulate(P, c, grid, full=True)
            out[on] = [b] + [bchina.simulate(P, c, grid, allied[a], base=b, full=True) for a in ("M", "M-mix", "M-full") if a in allied]
    finally:
        bchina_jit.ON = True
    for x, y in zip(out[True], out[False]):
        assert not _diff(x, y)


def test_raising_a_cut_never_raises_china_compute_under_logic():
    """The bottleneck reads the grown logic chips, so utilisation and wear follow the chain that binds after growth: raising a cut
    never raises China's compute beyond test_model's timing residual (0.1%). Block CGH's first form (made from the grown chips, the
    bottleneck and wear from the ungrown ones) failed this by 0.16% (0.36% without the memory tiers): a deeper logic cut left made
    unchanged where L < H + extra < L x gain^s but ran the HBM tools at L / H, saving their parts for later."""
    cfg, table, grid = _setup()
    from model.core import values

    p = values(table)
    for tiers in (True, False):
        c = _with(cfg, memory_tiers=tiers)
        base = china.simulate(p, c, grid)
        for lever in ("US", "NL", "JP"):
            prev = None
            for x in (0.0, 0.25, 0.5, 0.75, 1.0):
                cz = china.simulate(p, c, grid, {k: 1.0 for k in ("US", "NL", "JP")} | {lever: x}, base=base)["C"]
                assert prev is None or np.all(cz <= prev * (1 + 1e-3)), (tiers, lever, x)
                prev = cz
