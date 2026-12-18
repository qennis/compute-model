"""Block HIP (blocks HBX and ETR's mechanism finding): model.hbm_import_pace. buildout (default): each HBM group's
fleet adds <group>.build_rel x the increment of the chain's capacity path (hbm.growth_q; one draw for the line) x its working fleet at
t=0 a quarter, and its Western imports are the share 1 / (1 + domestic deliveries over imports) of that; M0_rel is unread. flat (variant
hbm_import_flat, the rule before): M0_rel x lithography's import rate x N_W0, held flat. Checks: the registration; at build_rel 1 with no lags
the fleet is the capacity path, and the variant reads none of the new rows (identity); the additions identity and
the direction (more HBM imports to lose); the batch paths equal the per-draw code and the kernel the numpy path, under both rules.
FX17 (review AR15 F1): under buildout the HBM groups' per-tool gain is not floored at 1, so the baseline capacity (fleet x gain) is the
drawn path at every build_rel, lags included; under the variant the floor stays (the rule before, identity)."""

import functools
import sys

import numpy as np
import pytest
import yaml

from model import batch, bchina, bchina_jit, bseries, china, phase2, sides
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, unread_rows, values
from model.scenarios import variant_cfg

HBM = ("hbm_tsv", "hbm_depo", "hbm_bond", "hbm_thin", "hbm_metro")
NEW_ROWS = [f"{g}.build_rel" for g in HBM]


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


def _none(*_):
    return 0.0


def _a_rel(p, g, grid):
    """The group's domestic deliveries over its imports by step, as china._groups reads them (A0 = m0 x this)."""
    return china.ramp(np.arange(grid.n) * grid.dt_q, 0.0, p[f"{g}.A_ramp_q"], p[f"{g}.A_rel_start"], p[f"{g}.A_rel_end"]) * p[f"{g}.A_scale"]


def test_flag_variant_sets_chain_rows_and_unread():
    cfg, table, _ = _setup()
    assert cfg["model"]["hbm_import_pace"] == "buildout"
    assert cfg["variants"]["hbm_import_flat"] == {"hbm_import_pace": "flat"}
    plan = yaml.safe_load(open("analysis_plan/analysis_plan.yaml"))
    assert "hbm_import_flat" in plan["robustness_rule"]["specs"] and "hbm_import_flat" in cfg["phase6"]["specs"]
    assert "hbm_import_pace" in sides.CHINA_ONLY and "hbm_import_pace" in sides.verified()[1]  # read by the China block only
    from pipeline.reports import decision_brief as DB

    assert "the rule before block HIP" in DB.BESIDE_SPECS["hbm_import_flat"]
    chain = cfg["phase8b"]["chain"]
    assert chain[-9] == {"step": "HIP hbm buildout", "variant": "chain8b_hip", "changes": ["HIP hbm buildout"]}  # RFP's, FX16's and HBC's steps after
    assert cfg["variants"]["chain8b_hip"] == {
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
        "rf_ramp": "endpoints",
        "response_cap": "step",
        "hbm_beta": "logic",
        "rented_runoff": "none",
        "west_v4": [],
        "near_need": "pool",
    }  # HIP's own rule on, RFP's and FX16's at their rules before
    assert chain[-10]["variant"] == "chain8b_obc" and cfg["variants"]["chain8b_obc"] == {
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
        "hbm_import_pace": "flat",
        "rf_ramp": "endpoints",
        "response_cap": "step",
        "hbm_beta": "logic",
        "rented_runoff": "none",
        "west_v4": [],
        "near_need": "pool",
    }
    assert all(cfg["variants"][st["variant"]].get("hbm_import_pace") == "flat" for st in chain[:-9])  # the rule before in every earlier step
    assert yaml.safe_load(open("configs/phase8b_changes.yaml"))["changes"]["HIP hbm buildout"] == NEW_ROWS
    t = table.loc[NEW_ROWS, ["value_low", "value_central", "value_high"]].astype(float)
    assert all(list(t.loc[f"{g}.build_rel"]) == [0.5, 1.0, 2.0] for g in HBM)
    u, uf = unread_rows(cfg, table.index), unread_rows(variant_cfg(cfg, "hbm_import_flat"), table.index)
    assert all(f"{g}.M0_rel" in u and f"{g}.build_rel" not in u for g in HBM)
    assert all(f"{g}.M0_rel" not in uf and f"{g}.build_rel" in uf for g in HBM)
    assert "etch.M0_rel" not in u or "etch.rate_q" in table.index  # the logic groups keep their own rule
    assert all(f"{g}.build_rel" in unread_rows({"model": {}, "china": cfg["china"]}, table.index) for g in HBM)  # no key: flat
    assert "hbm.buildout_q" not in table.index and "hbm.growth_q" not in u and "hbm.growth_q" not in uf  # one draw for the line


def test_the_variant_reads_none_of_the_new_rows():
    """Identity under the variant: hbm_import_flat is the rule before, so moving the five new rows to any value changes nothing, bit for
    bit; and its imports are M0_rel x lithography's rate x N_W0, flat."""
    cfg, table, grid = _setup()
    c = variant_cfg(cfg, "hbm_import_flat")
    p = values(table)
    p["import.pullforward_share"] = 0.0  # the flat pace as it is (pullforward runs a share of it off)
    q = dict(p, **{f"{g}.build_rel": 1.9 for g in HBM})
    S = phase2.specs(c)[0]["M-full"]
    b0, b1 = china.simulate(p, c, grid), china.simulate(q, c, grid)
    s0, s1 = china.simulate(p, c, grid, S, base=b0), china.simulate(q, c, grid, S, base=b1)
    for k in ("C", "N_Z", "made"):
        assert np.array_equal(b0[k], b1[k]) and np.array_equal(s0[k], s1[k]), k
    gs = china._groups(p, c, grid, _none)
    for g in HBM:
        m0 = p[f"{g}.M0_rel"] * p["litho.M0"] / p["litho.N_W0"] * p[f"{g}.N_W0"]
        assert np.allclose(gs[g]["A0"] / _a_rel(p, g, grid), m0, rtol=1e-12)  # imports at the flat rate (no pullforward)


def test_one_draw_the_fleet_is_the_capacity_path():
    """The lead's one-draw rule: with no lags, domestic tools at full throughput and build_rel 1, each HBM group's baseline fleet is
    hbm.growth_q's capacity path itself, so the per-tool gain is 1 at every step; with build_rel 0.5 the fleet adds half the path's
    increments and the gain is the path over that fleet; with hbm.growth_q 0 the group adds no tools; with build_rel 2 the fleet adds
    twice the increments and the gain (FX17: not floored) is the path over that fleet, below 1 (the extra tools a wafer needs)."""
    cfg, table, grid = _setup()
    c = _with(cfg, import_qual="arrival", pullforward=False)
    q = np.arange(grid.n) * grid.dt_q
    for br, gq in ((1.0, None), (0.5, None), (1.0, 0.0), (2.0, None)):
        p = values(table)
        if gq is not None:
            p["hbm.growth_q"] = gq
        path = china._grown(p, c, grid, p["hbm.growth_q"], q)
        for g in HBM:
            p[f"{g}.build_rel"], p[f"{g}.tau_D_rel"], p[f"{g}.qual_lag_q"] = br, 1.0, 0.0
        gs = china._groups(p, c, grid, _none)
        for g in HBM:
            fleet = 1.0 + br * (path - 1.0)
            assert np.allclose(gs[g]["gain"], path / fleet, rtol=1e-10), (br, gq, g)
            if br > 1:
                assert gs[g]["gain"][-1] < 1.0
            if gq == 0.0:
                assert np.allclose(gs[g]["A0"], 0.0) and np.allclose(gs[g]["M"], 0.0)


def test_additions_identity_and_direction():
    """Under buildout, at the centrals: Western imports plus domestic deliveries are build_rel x the capacity path's increment x the
    working fleet at t=0 in every quarter; import_backlog on the t=0 rate returns that working fleet; the Western share falls as the
    domestic ratio rises; and the imports are above the rule before's (about 16% of the fleet a quarter at t=0 against lithography's
    4%), so a full cut on the HBM tools takes more imports away."""
    cfg, table, grid = _setup()
    p = values(table)
    new = china._groups(p, cfg, grid, _none)
    old = china._groups(p, variant_cfg(cfg, "hbm_import_flat"), grid, _none)
    every = lambda *a: np.ones(grid.n)  # noqa: E731
    cut_new, cut_old = china._groups(p, cfg, grid, every), china._groups(p, variant_cfg(cfg, "hbm_import_flat"), grid, every)
    qual = grid.steps(p["fleet.import_qual_lag_q"])
    q = np.arange(grid.n) * grid.dt_q
    adds = (china._grown(p, cfg, grid, p["hbm.growth_q"], q + grid.dt_q) - china._grown(p, cfg, grid, p["hbm.growth_q"], q)) / grid.dt_q
    for g in HBM:
        x = new[g]
        a = _a_rel(p, g, grid)
        m0 = x["A0"] / a
        assert np.allclose(m0 + x["A0"], p[f"{g}.build_rel"] * adds * x["n0"], rtol=1e-12)  # the additions, Western and domestic
        assert np.allclose(m0 / (m0 + x["A0"]), 1 / (1 + a), rtol=1e-12)  # the Western share
        share = china.ai_import_share(p, g, "hbm", cfg["model"])
        assert x["n0"] == pytest.approx(p[f"{g}.N_W0"] - share * m0[0] * grid.dt_q * min(qual, grid.n), rel=1e-12)
        assert m0[0] / x["n0"] > 2 * (old[g]["A0"] / _a_rel(p, g, grid))[0] / old[g]["n0"]
        lost_new = np.sum(x["M"] - cut_new[g]["M"]) / x["n0"]
        lost_old = np.sum(old[g]["M"] - cut_old[g]["M"]) / old[g]["n0"]
        assert lost_new > lost_old > 0


BR = np.array([2.0, 1.6, 0.6, 1.0])  # FX17: draws above 1, where the gain falls below 1 under buildout


def _P_br(table, c, n, seed):
    P = _P(table, c, n, seed)
    for g in HBM:
        P[f"{g}.build_rel"] = np.resize(BR, n).astype(float)
    return P


@pytest.mark.parametrize("variant", [None, "hbm_import_flat"])
@pytest.mark.parametrize("br", [False, True])
def test_batch_equals_per_draw(variant, br):
    cfg, table, grid = _setup()
    c = variant_cfg(cfg, variant) if variant else cfg
    P = (_P_br if br else _P)(table, c, 4, 811)
    pairs = [("M", "TC"), ("M-mix", "TC"), ("M-full", "TC")]
    bo, _ = bseries.series(P, c, grid, pairs)
    for i in range(4):
        o, _ = phase2.series(batch.draw(P, i), c, grid, pairs)
        for key, row in o.items():
            for k, x in row.items():
                assert np.allclose(bo[key][k][i], x, rtol=1e-9, atol=1e-12, equal_nan=True), (variant, key, k, i)


@pytest.mark.skipif(not bchina_jit.ON, reason="numba is not installed (or MATCH_NUMBA=0): bchina runs its numpy code")
@pytest.mark.parametrize("rule", ["buildout", "flat"])
@pytest.mark.parametrize("br", [False, True])
def test_kernel_equals_numpy_path(rule, br):
    cfg, table, grid = _setup()
    c = _with(cfg, hbm_import_pace=rule)
    Pb = (_P_br if br else _P)(table, c, 12, 813)
    S = phase2.specs(c)[0]["M-full"]
    out = {}
    try:
        for on in (True, False):
            bchina_jit.ON = on
            b = bchina.simulate(Pb, c, grid, full=True)
            out[on] = (b, bchina.simulate(Pb, c, grid, S, base=b, full=True))
    finally:
        bchina_jit.ON = True
    for k in ("C", "N_Z", "made", "bind"):
        for j in (0, 1):
            assert np.array_equal(np.asarray(out[True][j][k]), np.asarray(out[False][j][k])), (rule, k, j)


@pytest.mark.parametrize("variant", [None, "hbm_import_flat"])
def test_capacity_stays_on_the_path_under_buildout(variant, monkeypatch):
    """FX17 (review AR15 F1; D277): under buildout <group>.build_rel above 1 is more tools per wafer, not more wafers, so each HBM
    group's baseline capacity relative to t=0 (the fleet's own growth x the per-tool gain) is the chain's drawn path at every step and
    every build_rel, the qualification lags and tau_D_rel included; under hbm_import_flat (the rule before) the gain stays floored at 1,
    so the capacity is the larger of the fleet and the path. Captured at china.per_tool_gain on the default config (lags on)."""
    cfg, table, grid = _setup()
    c = variant_cfg(cfg, variant) if variant else cfg
    seen = []
    orig = china.per_tool_gain

    def spy(total, fleet, floor=True):
        g = orig(total, fleet, floor)
        seen.append((sys._getframe(1).f_locals["name"], total, fleet, g, floor))
        return g

    monkeypatch.setattr(china, "per_tool_gain", spy)
    names, X = sample(table, 40, 17, *sampling_args(c))
    above = 0
    for k, x in enumerate(X):
        p = values(table, dict(zip(names, x)))
        for g in HBM:
            p[f"{g}.build_rel"] = float(BR[k % len(BR)]) if k < 8 else p[f"{g}.build_rel"]
        seen.clear()
        gs = china._groups(p, c, grid, _none)
        hbm = [s[1:] for s in seen if gs[s[0]]["chain"] == "hbm"]
        assert len(hbm) == len(HBM)
        for total, fleet, gain, floor in hbm:
            if variant is None:
                assert not floor and np.allclose(fleet * gain, total, rtol=1e-12)
            else:
                assert floor and np.all(gain >= 1.0) and np.allclose(fleet * gain, np.maximum(fleet, total), rtol=1e-12)
                above += np.any(fleet > total * (1 + 1e-9))
    if variant is not None:
        assert above > 0  # the floor binds somewhere under the rule before, so the check above is not empty
