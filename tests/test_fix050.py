"""FIX-050 (docs/reorg/FIX_LOG.md; hill-climb block HG): hbm.growth_q is the HBM chain's total capacity growth (CXMT's HBM wafer starts,
Q7-A-094), not a per-tool gain on top of the fleet's growth. model.growth_basis total (default): the per-tool gain is the total path over
the baseline fleet's own growth (china.fleet_growth), floored at 1 (china.per_tool_gain) except on the HBM build-out pace (FX17, D277: there
the capacity is the path whatever build_rel is); per_tool (variant growth_per_tool): the rule
before.

(a) the switch, its variant, the robustness set and the chains; (b) total: the fleet path the gain divides by is the run's own baseline
fleet, step by step, so the baseline's capacity follows (1+g)^q (growth_phase two included), exactly on the fleet and within the tools
down for parts on the working fleet; the floor; 0 changes nothing; (c) per_tool is the old code's gain exactly and the logic chain is
untouched; (d) the batch twin equals the per-draw code on both settings."""

from pathlib import Path

import numpy as np
import pytest
import yaml

from model import batch, bchina, china
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
HBM = ("hbm_tsv", "hbm_depo", "hbm_bond", "hbm_thin", "hbm_metro")


def _after_hb(cfg):
    """The variants of block HB's chain step and every step after it (hill-climb MT's rule steps and D-HC-42's values follow HB's)."""
    chain = cfg["phase8b"]["chain"]
    return tuple(dict.fromkeys(st["variant"] for st in chain[[st["step"] for st in chain].index("hbm binding headroom") :]))


@pytest.fixture(scope="module")
def setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    table = apply_overrides(load_params(ROOT / cfg["params_dir"]), cfg.get("overrides"))
    return dict(cfg, phase2=cfg["phase6"]), table, make_grid(cfg["horizon"])


def _draws(c, table, n=4, seed=50):
    names, X = sample(table, n, seed, *sampling_args(c))
    return batch.values_batch(table, names, X)


def _groups(p, c, grid):
    """china._groups' constants in the baseline (no cut)."""
    return china._groups(p, china.active(c), grid, lambda lever, item, kind=None: np.zeros(grid.n))


def _total(p, c, grid):
    return china._grown(p, c, grid, p["hbm.growth_q"], np.arange(grid.n) * grid.dt_q)


# --- (a) the switch ---------------------------------------------------------------------------------------------------------------


def test_switch_variant_robustness_and_chains(setup):
    cfg, _, _ = setup
    assert cfg["model"]["growth_basis"] == "total" and cfg["model"]["baseline_growth"] is True
    assert cfg["variants"]["growth_per_tool"] == {"growth_basis": "per_tool"}
    assert "growth_per_tool" in cfg["phase6"]["specs"]
    plan = yaml.safe_load(open(ROOT / "analysis_plan/analysis_plan.yaml"))
    assert "growth_per_tool" in plan["robustness_rule"]["specs"]
    # FIX-050's own step (block GR's before) and the later steps' variants (chain8b_gr: GR's step, D-HC-13 before; chain8b_rs: D-HC-13's
    # step, block TS's split before; chain8b_ts: TS's step, block MG's split before; chain8b_mg: MG's step, block DY's split before) run
    # total growth
    chains = [
        k
        for k in cfg["variants"]
        if k.startswith(("chain7_", "chain8_", "chain8b_"))
        and k
        not in ("chain8b_fix050", "chain8b_gr", "chain8b_rs", "chain8b_ts", "chain8b_mg", "chain8b_dy", "chain8b_fix051", "chain8b_so", "chain8b_cs")
        + _after_hb(cfg)
    ]  # chain8b_dy: DY's step; chain8b_fix051: FIX-051's
    for k in chains:  # every earlier chain step runs the rule before, so each keeps reproducing its run
        assert variant_cfg(cfg, k)["model"]["growth_basis"] == "per_tool", k
    fix = [st for st in cfg["phase8b"]["chain"] if st["step"] == "FIX-050"]
    assert fix == [{"step": "FIX-050", "variant": "chain8b_fix050", "changes": ["FIX-050"]}]  # block GR's step follows it
    assert variant_cfg(cfg, "chain8b_fix050")["model"]["growth_basis"] == "total"
    for f in ("smic", "ymtc", "lightsrc"):  # the backtests have no growth chain
        c = yaml.safe_load(open(ROOT / f"configs/{f}.yaml"))
        assert not any("growth" in gc for gc in c["china"]["groups"].values()), f


# --- (b) total: the baseline's capacity follows the path --------------------------------------------------------------------------


@pytest.mark.parametrize("spec", ["default", "growth_constant", "import_qual_all", "pullforward"])
def test_baseline_capacity_follows_the_total_path(setup, spec):
    cfg, table, grid = setup
    c = variant_cfg(cfg, spec)
    P = _draws(c, table)
    for i in range(batch.size(P)):
        p = batch.draw(P, i)
        total = _total(p, c, grid)
        gs_all = _groups(p, c, grid)
        out = china.simulate(p, c, grid)
        for g in HBM:
            gs = gs_all[g]
            tw, td = gs["tau"]["W"], gs["tau"]["D"]
            # the fleet the gain divides by is the run's own baseline fleet, step by step
            fleet = (out["N"][g]["W"] * tw + out["N"][g]["D"] * td) / (gs["n0"] * tw)
            assert np.allclose(fleet * np.maximum(1.0, total / fleet), np.maximum(total, fleet), rtol=1e-12, atol=0), (spec, i, g)
            # FX17 (D277): on a build-out pace the gain is not floored, so the capacity is the path at every step
            buildout = china.buildout_on(p, c["model"], c["china"]["groups"][g], g)
            assert buildout == (c["model"]["hbm_import_pace"] == "buildout"), (spec, g)
            want = total / fleet if buildout else np.maximum(1.0, total / fleet)
            assert np.allclose(gs["gain"], want, rtol=1e-12, atol=0), (spec, i, g)
            # capacity on the fleet: the total path wherever it outgrows the fleet (everywhere on a build-out pace)
            cap_n = fleet * gs["gain"]
            ahead = (total >= fleet) | buildout
            assert np.allclose(cap_n[ahead], total[ahead], rtol=1e-12, atol=0), (spec, i, g)
            # capacity on the working fleet: the same, less the tools down for a part (a few per cent at most in the baseline)
            cap_u = (out["U"][g]["W"] * tw + out["U"][g]["D"] * td) * gs["gain"] / (gs["n0"] * tw)
            assert np.all(cap_u <= cap_n * (1 + 1e-12)), (spec, i, g)
            assert np.allclose(cap_u[ahead], total[ahead], rtol=0.05, atol=0), (spec, i, g)


def test_the_floor_and_zero_growth(setup):
    cfg, table, grid = setup
    p = dict(batch.draw(_draws(cfg, table), 0))
    gs = _groups(dict(p, **{"hbm.growth_q": 0.0}), cfg, grid)
    for g in HBM:
        assert np.all(gs[g]["gain"] == 1.0), g  # no growth: the fleet alone, as before
    # the fleet outgrows the path: a tool keeps its t=0 throughput, the capacity follows the fleet. hbm_import_flat (the rule this was
    # written for): imports at M0_rel x lithography's rate, at its corner; buildout (block HIP, default; FX15): the fleet adds
    # build_rel x the path's increment, which outgrows the path at build_rel 2 (the range's high end), qualification lags and the
    # domestic tools' lower throughput included
    fast = dict(p, **{"hbm.growth_q": 0.001, "litho.M0": 30.0, "litho.N_W0": 330.0, **{f"{g}.M0_rel": 2.0 for g in HBM}})
    # (FX17, review AR15 F1; D277): the floor stays under hbm_import_flat only; on the build-out pace build_rel 2 is more tools per wafer,
    # so the gain falls below 1 and the capacity stays on the path
    gs = _groups(fast, variant_cfg(cfg, "hbm_import_flat"), grid)
    for g in HBM:
        assert np.all(gs[g]["gain"] == 1.0), g
    q = dict(p, **{"hbm.growth_q": 0.001, **{f"{g}.build_rel": 2.0 for g in HBM}})
    gs = _groups(q, cfg, grid)
    for g in HBM:
        assert np.all(gs[g]["gain"] <= 1.0 + 1e-12) and np.any(gs[g]["gain"] < 1.0), g
    f = china.fleet_growth(10.0, np.array([2.0, 2.0, 2.0]), np.array([0.0, 1.0, 1.0]), 0.5, 1.0)
    assert np.allclose(f, [1.0, 1.2, 1.45])  # a step's arrivals count from the next step; domestic tools at tau_D_rel
    assert np.allclose(china.per_tool_gain(np.array([1.0, 1.1, 2.9]), f), [1.0, 1.0, 2.0])
    assert np.allclose(china.per_tool_gain(np.array([1.0, 1.1, 2.9]), f, floor=False), [1.0, 1.1 / 1.2, 2.0])


# --- (c) per_tool is the rule before ----------------------------------------------------------------------------------------------


def test_per_tool_is_the_old_gain_and_logic_is_untouched(setup):
    cfg, table, grid = setup
    old = variant_cfg(cfg, "growth_per_tool")
    P = _draws(cfg, table)
    for i in range(batch.size(P)):
        p = batch.draw(P, i)
        new_g, old_g = _groups(p, cfg, grid), _groups(p, old, grid)
        total = _total(p, cfg, grid)
        for g in new_g:
            if g in HBM:
                assert np.array_equal(old_g[g]["gain"], total), g  # the old code's gain: the path itself, per tool
                assert np.all(new_g[g]["gain"] <= old_g[g]["gain"]), g  # the fleet only grows
                assert cfg["model"]["hbm_import_pace"] == "buildout" or np.all(new_g[g]["gain"] >= 1.0), g  # floored off the build-out pace (FX17)
            else:
                assert np.all(new_g[g]["gain"] == 1.0) and np.all(old_g[g]["gain"] == 1.0), g
            for k in ("n0", "M", "A_qualified"):
                assert np.array_equal(new_g[g][k], old_g[g][k]), (g, k)
    hbm_only = variant_cfg(cfg, "growth_hbm_only")
    none = variant_cfg(cfg, "no_growth")
    p = batch.draw(P, 0)
    assert any(np.any(gs["gain"] > 1.0) for gs in _groups(p, hbm_only, grid).values())
    assert all(np.all(gs["gain"] == 1.0) for gs in _groups(p, none, grid).values())


# --- (d) the batch twin -----------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("spec", ["default", "growth_per_tool", "pullforward"])
def test_batch_equals_per_draw(setup, spec):
    cfg, table, grid = setup
    c = variant_cfg(cfg, spec)
    assert bchina.supports(c)
    P = _draws(c, table, n=3, seed=5)
    bb = bchina.simulate(P, c, grid, full=True)
    for i in range(batch.size(P)):
        r = china.simulate(batch.draw(P, i), c, grid)
        for g in HBM:
            for v in "WD":
                assert np.array_equal(bb["U"][g][v][i], r["U"][g][v]), (spec, i, g, v)
        assert np.array_equal(bb["H"][i], r["H"]), (spec, i)
