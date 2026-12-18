"""v3 model change 1 (D-HC-61; docs/writeup/v3/rental/RENTAL.md): model.rented_runoff. mixed (default): a remote-access rule (the drawn
rule in both arms, RASA as a measure in the bill's arm) bars new leases at once and lets the covered leased pool that existed before it
run off: nonfab.rented.runoff_now at the rule's step, the rest grandfathered to the end of each cohort's term (branch G, where
runoff_gf_u < runoff_gf_prob) or wound down over wind_q (branch W, on rented_wind_shape). grandfather and wind force the branch;
none (variant rented_runoff_none, the rule before; also a config without the key) removes the covered pool at once. Checks: the
registration (flags, variants, chain, side lists, unread rows); none and no key are the rule before bit for bit; the limits that are
the step (all of it now; a one-step term; a zero window); a scenario with no lever of its own reads its baseline bit for bit; a
cohort's weight never rises while its rules are in force; the run-off spreads the cut on the headline (NDAA as written + RASA); the
batch paths equal the per-draw code and the kernel the numpy path, under each retire_mode and branch."""

import functools

import numpy as np
import pytest
import yaml

from model import batch, bchina, bchina_jit, china, phase2, sides
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, unread_rows, values
from model.scenarios import variant_cfg

ROWS = ["nonfab.rented.runoff_now", "nonfab.rented.runoff_gf_prob", "nonfab.rented.runoff_gf_u", "nonfab.rented.wind_q", "nonfab.rented.contract_term_q"]
RASA = {"CHIPS_rented": 1, "reach:CHIPS_rented": "nonfab.rented.rule_reach", "lag:CHIPS_rented": "nonfab.rented.rasa_lag_q"}


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return dict(cfg, phase2=cfg["phase6"]), table, make_grid(cfg["horizon"])


def _with(cfg, **m):
    return dict(cfg, model=dict(cfg["model"], **m))


def _headline(cfg, variant="ndaa_all_measures"):
    """The article's headline bill: the NDAA as written + RASA (ndaa_all_measures), China putting AI work first (M-mix); or another
    bill under M-mix (default: S. 4281, the bill's own CHIPS lever, not nested; ndaa_text_measures: no RASA; rasa_enacted: the rule in
    both arms from the .RASA rows)."""
    c = variant_cfg(cfg, variant)
    return c, phase2.specs(c)[0]["M-mix"]


BILLS = ("ndaa_all_measures", "default", "ndaa_text_measures", "rasa_enacted")


@functools.cache
def _P(n=4, seed=31):
    cfg, table, _ = _setup()
    names, X = sample(table, n, seed, *sampling_args(cfg))
    P = batch.values_batch(table, names, X)
    P["nonfab.rented.rule_u"] = np.where(np.arange(n) % 2 == 0, 0.0, 0.99)  # the drawn rule in half the draws
    P["nonfab.rented.runoff_gf_u"] = np.where(np.arange(n) // 2 == 0, 0.0, 0.99)  # branch G in half, crossed with the rule
    return P


def test_flags_variants_chain_and_unread():
    cfg, table, _ = _setup()
    m = cfg["model"]
    assert m["rented_runoff"] == "mixed" and m["rented_wind_shape"] == "linear"
    v = cfg["variants"]
    assert v["rented_runoff_none"] == {"rented_runoff": "none"}
    assert v["rented_runoff_grandfather"] == {"rented_runoff": "grandfather"} and v["rented_runoff_wind"] == {"rented_runoff": "wind"}
    assert v["rented_wind_cliff"] == {"rented_wind_shape": "cliff"} and v["rented_wind_late_ramp"] == {"rented_wind_shape": "late_ramp"}
    assert {"rented_runoff", "rented_wind_shape"} <= set(sides.CHINA_ONLY) and {"rented_runoff", "rented_wind_shape"} <= sides.verified()[1]
    chain = cfg["phase8b"]["chain"]
    # D-HC-66 / D-HC-67 (13 Nov 2026): two steps after v3's (v4 west channels, v4 power values), so v3's step runs chain8b_v3, the
    # default with the v4 West channels at their rule before (west_v4 [])
    assert chain[-4] == {
        "step": "v3 rented runoff",
        "variant": "chain8b_v3",
        "changes": ["v3 rented runoff", "v3 west derisk rows", "v3 service compliance row"],
    }
    assert (
        v["chain8b_v3"]
        == {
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
            "west_v4": [],
            "near_need": "pool",
        }
        and variant_cfg(cfg, "chain8b_v3")["model"]["rented_runoff"] == "mixed"
    )
    assert chain[-5] == {"step": "v3 allies values", "variant": "chain8b_hbc", "changes": ["v3 allies values"]}
    assert chain[-6] == {"step": "HBC hbm beta", "variant": "chain8b_hbc", "changes": ["HBC hbm beta"]}
    assert v["chain8b_hbc"] == {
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
        "rented_runoff": "none",
        "west_v4": [],
        "near_need": "pool",
    }
    for st in chain[:-4]:  # the rule before in every earlier step
        assert variant_cfg(cfg, st["variant"])["model"]["rented_runoff"] == "none", st["step"]
    changes = yaml.safe_load(open("configs/phase8b_changes.yaml"))["changes"]
    assert changes["v3 rented runoff"] == ROWS
    for r in ROWS:
        assert table.loc[r, "block"] == "hillclimb_v3" and "D-HC-61" in table.loc[r, "note"]
    assert [table.loc[r, ["value_low", "value_central", "value_high"]].tolist() for r in ROWS] == [
        ["0.02", "0.08", "0.25"],
        ["0.1", "0.3", "0.5"],
        ["0", "0.5", "1"],
        ["0.33", "1.33", "4"],
        ["8", "16", "24"],
    ]  # wind_q 1.33 -> 1.04 (D302, block RT16) -> 1.33 (D-RS-RRTRIAGE-01 (c), -01c)
    assert not any(r in unread_rows(cfg, table.index) for r in ROWS)  # mixed reads all five
    un = unread_rows(variant_cfg(cfg, "rented_runoff_none"), table.index)
    assert all(r in un for r in ROWS)
    assert all(r in unread_rows({"model": {}}, table.index) for r in ROWS)  # no key: none
    ug, uw = (unread_rows(variant_cfg(cfg, f"rented_runoff_{b}"), table.index) for b in ("grandfather", "wind"))
    assert set(ug) & set(ROWS) == {"nonfab.rented.runoff_gf_prob", "nonfab.rented.runoff_gf_u", "nonfab.rented.wind_q"}
    assert set(uw) & set(ROWS) == {"nonfab.rented.runoff_gf_prob", "nonfab.rented.runoff_gf_u", "nonfab.rented.contract_term_q"}


def test_none_and_no_key_are_the_rule_before():
    """rented_runoff_none and a config without the key give the same outputs, bit for bit, baseline and the headline's scenario, with the
    rule drawn; the default differs from them where a rule is in force."""
    cfg, table, grid = _setup()
    c, S = _headline(cfg)
    p = dict(values(table), **{"nonfab.rented.rule_u": 0.0})
    nokey = dict(c, model={k: x for k, x in c["model"].items() if k != "rented_runoff"})
    runs = {}
    for name, cc in (("none", _with(c, rented_runoff="none")), ("nokey", nokey), ("mixed", c)):
        b = china.simulate(p, cc, grid)
        runs[name] = (b, china.simulate(p, cc, grid, S, base=b))
    for j in (0, 1):
        for k in ("N_Z", "rented", "C", "inflow"):
            assert np.array_equal(runs["none"][j][k], runs["nokey"][j][k]), (j, k)
    assert np.any(runs["mixed"][0]["rented"] != runs["none"][0]["rented"])
    assert np.any(runs["mixed"][1]["rented"] != runs["none"][1]["rented"])
    # the rule before, pinned (review_1 F2): none and no key share a code path, so pin its numbers. Taken 2026-11-04 from the working
    # tree, which matched HEAD 3c226d3a's model/ on rented_runoff none in 192 arrays (review_1 F2). Before D-HC-69 the drawn rule's step
    # was 4 (the scenario's RASA cut landed there, the baseline's rule two quarters later); since D-HC-69 it is 0. If a sourced row's value moves, re-take these.
    b, s = (np.asarray(runs["none"][j]["rented"]) for j in (0, 1))
    # Re-taken 2026-11-16 (D-HC-69): with Commerce's rule in force from step 0 in both arms, the baseline's rule has already cut the
    # pool and RASA's cut adds nothing, so the two arms are equal.
    # Re-taken 2026-11-18 (FIX-102, D350): the leased share rent0 x n_z now starts on chip_rate[0] (the memory fill), not output0:
    # 1.1465242617474507, 1.3246928507429296, 1.5065262169868991, 1.6861787824064256, 2.709682725427818 (before) ->
    # 1.511837481239763, 1.6859196096084372, 1.8634524652931301, 2.0385342482263233, 3.024729947111437 (both arms still equal).
    # Re-taken 2026-11-18 (D358, D309a): nonfab.rented.growth_q_near 0.03 -> 0.05 and growth_q_late 0 -> 0.06 at the centrals:
    # 1.511837481239763, 1.6859196096084372, 1.8634524652931301, 2.0385342482263233, 3.024729947111437 (before) ->
    # 1.5225037542879782, 1.7077614448139924, 1.9007294710120168, 2.1037735320232285, 3.5599505522154535 (both arms still equal).
    # Re-taken 2026-12-05 (D-RS-D1T-01/01a): the starting-stock rows re-dated to end-2026 (conv.N_Z0_quarters central 16 -> 14.2,
    # conv.fu.N_Z0_quarters.T2k 10 -> 8.8), so the leased starting pool is smaller:
    # 1.5225037542879782, 1.7077614448139924, 1.9007294710120168, 2.1037735320232285, 3.5599505522154535 (before) ->
    # 1.413119619337008, 1.6000307087525525, 1.7948102816706113, 1.9998544244663714, 3.4733717178152763 (both arms still equal).
    # Re-taken 2026-12-06 (D-RS-F1R-01/01a): the non-fab streams in the draw's unit (model.nonfab_unit output), so the rented stream at
    # the centrals is nonfab.rented.share x 0.30 / 0.36 of t=0 output (the starting leased pool unchanged):
    # 1.413119619337008, 1.6000307087525525, 1.7948102816706113, 1.9998544244663714, 3.4733717178152763 (before) ->
    # 1.3226565029545632, 1.4768647466095133, 1.6375607418962153, 1.8067211619223014, 3.020866266038338 (both arms still equal).
    new = [1.3226565029545632, 1.4768647466095133, 1.6375607418962153, 1.8067211619223014, 3.020866266038338]
    assert np.allclose(b[[3, 4, 5, 6, 12]], new, rtol=1e-12, atol=0)
    assert np.allclose(s[[3, 4, 5, 6, 12]], new, rtol=1e-12, atol=0)


@pytest.mark.parametrize("retire", ["split", "lifetime", "constant"])
def test_limits_that_are_the_step(retire):
    """All of the covered pool leaving now (runoff_now 1) is the step in both branches; so is a zero window (wind, wind_q 0) and, on the
    pool's ages, a one-step term (grandfather, contract_term_q 1 quarter): baseline and headline scenario, to rounding."""
    cfg, table, grid = _setup()
    c, S = _headline(_with(cfg, retire_mode=retire))
    p0 = dict(values(table), **{"nonfab.rented.rule_u": 0.0, "nonfab.rented.rule_enact_q": 1.0, "nonfab.rented.cut_lag_q": 2.0})
    step = _with(c, rented_runoff="none")
    b0 = china.simulate(p0, step, grid)
    s0 = china.simulate(p0, step, grid, S, base=b0)
    cases = [("wind", {"nonfab.rented.runoff_now": 1.0}), ("grandfather", {"nonfab.rented.runoff_now": 1.0}), ("wind", {"nonfab.rented.wind_q": 0.0})]
    if retire != "constant":
        cases.append(("grandfather", {"nonfab.rented.contract_term_q": 1.0}))
    for mode, rows in cases:
        p = dict(p0, **rows)
        cc = _with(c, rented_runoff=mode)
        b = china.simulate(p, cc, grid)
        s = china.simulate(p, cc, grid, S, base=b)
        for k in ("rented", "N_Z", "C"):
            assert np.allclose(b[k], b0[k], rtol=1e-12, atol=0), (mode, rows, k)
            assert np.allclose(s[k], s0[k], rtol=1e-12, atol=0), (mode, rows, k)


def test_a_scenario_without_a_lever_of_its_own_reads_its_baseline():
    cfg, table, grid = _setup()
    for retire in ("split", "constant"):
        c = _with(cfg, retire_mode=retire)
        for gf in (0.0, 0.99):
            p = dict(values(table), **{"nonfab.rented.rule_u": 0.0, "nonfab.rented.runoff_gf_u": gf})
            b = china.simulate(p, c, grid)
            s = china.simulate(p, c, grid, {}, base=b)
            assert np.array_equal(s["rented"], b["rented"]), (retire, gf)


def test_a_cohorts_weight_never_rises_while_its_rules_hold():
    """runoff_weights for one pre-rule cohort over time: non-increasing in both arms, both branches, every shape, nested or not;
    1 before any rule; at both rules in force and the run-off complete, 1 - max(a, b) (nested) of the raw cohort."""
    _, table, _ = _setup()
    p = values(table)
    T = 36
    for shape in china.WIND_SHAPES:
        for mode in ("wind", "grandfather"):
            for aged in (True, False):
                ro = china.runoff_table(p, {"rented_runoff": mode, "rented_wind_shape": shape}, 1.0, T, aged)
                for nested in (True, False):
                    rs, s_a, rb, ra = 4, 7, 0.4, 0.6
                    hb, hs = [], []
                    for t in range(T):
                        e, age = -3, t + 3  # entered before both rules, ageing with time
                        Hb, Hs = china.runoff_weights(t, e, age, ro, rs, rb, (s_a, T, ra, nested))
                        hb.append(float(Hb))
                        hs.append(float(Hs))
                    assert all(x >= y - 1e-15 for x, y in zip(hb, hb[1:])) and all(x >= y - 1e-15 for x, y in zip(hs, hs[1:]))
                    assert hb[0] == hs[0] == 1.0
                    if mode == "wind" or aged:  # (the geometric run-off under retire_mode constant has no end)
                        end = 1 - (max(ra, rb) if nested else 1 - (1 - rb) * (1 - ra))
                        assert hs[-1] == pytest.approx(end, abs=1e-12) and hb[-1] == pytest.approx(1 - rb, abs=1e-12)


def test_wind_shapes():
    """The wind-down's accessible share of the covered pool (after runoff_now) by quarter since the rule, as each quarter's mean of the
    shape (review_1 F1): linear from 1 to 0 over wind_q; cliff 1 until wind_q, 0 from it; late_ramp 1 to half the window, then linear
    to 0. A window shorter than a quarter is part of a quarter, and tends to the step as it shrinks."""
    _, table, _ = _setup()
    p = dict(values(table), **{"nonfab.rented.wind_q": 4.0, "nonfab.rented.runoff_now": 0.0})
    A = {s: china.runoff_table(p, {"rented_runoff": "wind", "rented_wind_shape": s}, 1.0, 8, True)["A"][:6] for s in china.WIND_SHAPES}
    assert np.allclose(A["linear"], [0.875, 0.625, 0.375, 0.125, 0, 0])
    assert np.allclose(A["cliff"], [1, 1, 1, 1, 0, 0])
    assert np.allclose(A["late_ramp"], [1, 1, 0.75, 0.25, 0, 0])
    for shape in china.WIND_SHAPES:
        a = [
            china.runoff_table(dict(p, **{"nonfab.rented.wind_q": w}), {"rented_runoff": "wind", "rented_wind_shape": shape}, 1.0, 4, True)["A"]
            for w in (1.33, 0.33, 0.01)
        ]
        assert a[0][0] > a[1][0] > a[2][0] and a[2][0] <= 0.01 + 1e-12 and all(x[1] == 0 for x in a[1:]), shape  # continuous with the step
    assert china.runoff_table(dict(p, **{"nonfab.rented.wind_q": 1.33}), {"rented_runoff": "wind"}, 1.0, 4, True)["A"][0] == pytest.approx(
        1 - 0.5 / 1.33
    )  # linear, a 4-month window: its first quarter
    g = china.runoff_table(dict(p, **{"nonfab.rented.contract_term_q": 16.0}), {"rented_runoff": "grandfather"}, 1.0, 8, False)["A"]
    assert np.allclose(g[:3], [1, 1 - 1 / 8.8, (1 - 1 / 8.8) ** 2])  # geometric, mean remaining term 0.55 x 16


def test_the_runoff_spreads_the_cut_on_the_headline():
    """The headline (NDAA as written + RASA, AI work first) at the centrals with no drawn rule: under the rule before, RASA removes its
    reach of the leased pool in the quarter it takes effect; wound down at the central 4 months it takes two quarters more; grandfathered
    at the central 4-year term, most of the covered pool is still in reach two years after the rule."""
    cfg, table, grid = _setup()
    c, S = _headline(cfg)
    # no drawn rule: rule_prob 0 (D-HC-69 moved rule_prob to 0.8|1|1, so rule_u 0.99 no longer means "no rule")
    p = dict(values(table), **{"nonfab.rented.rule_u": 0.99, "nonfab.rented.rule_prob": 0.0})
    out = {}
    for mode in ("none", "wind", "grandfather"):
        cc = _with(c, rented_runoff=mode)
        b = china.simulate(p, cc, grid)
        s = china.simulate(p, cc, grid, S, base=b)
        out[mode] = s["rented"] / b["rented"]
    rho = p["nonfab.rented.rule_reach"]
    first = int(np.argmax(out["none"] < 1 - 1e-12))
    assert out["none"][first] == pytest.approx(1 - rho, rel=1e-9)  # the whole reach in one quarter
    w = out["wind"]
    a0 = china.runoff_table(p, {"rented_runoff": "wind"}, grid.dt_q, 4, False)["A"][0]
    assert w[first] == pytest.approx(1 - rho * (1 - a0), rel=1e-9)  # the on-demand share and the window's first quarter
    assert 1 - rho < w[first] < 1 - rho * p["nonfab.rented.runoff_now"]
    assert w[first + 1] > w[first + 2] and w[first + 2] < 1 - rho + 0.05  # gone within the window
    g = out["grandfather"]
    # (at the centrals, 2026-11-04, after review_1 F1: wind 0.79, 0.52, then 0.5 from the third quarter; grandfather 0.94 at the step, 0.65 at 2 years,
    # 0.5 from the term's end, 16 quarters on: docs/writeup/v3/model/CHANGES.md)
    assert np.all(np.diff(g[first : first + 17]) <= 1e-12) and g[first + 16] == pytest.approx(1 - rho, rel=1e-9)
    assert g[first + 8] > w[first + 8] + 0.1  # grandfathered: much of it still in reach at 2 years
    assert np.all(g[first:] >= out["none"][first:] - 1e-12) and np.all(w[first:] >= out["none"][first:] - 1e-12)


@pytest.mark.parametrize("bill", BILLS)
@pytest.mark.parametrize("retire", ["split", "lifetime", "constant"])
def test_batch_equals_per_draw(retire, bill):
    cfg, _, grid = _setup()
    c0, S = _headline(_with(cfg, retire_mode=retire), bill)
    P = _P()
    for mode in ("mixed",):  # the draws hold both branches (runoff_gf_u) and the rule drawn and not (rule_u)
        c = _with(c0, rented_runoff=mode)
        b = bchina.simulate(P, c, grid)
        z = bchina.simulate(P, c, grid, S, base=b)
        for i in range(len(P["nonfab.rented.rule_u"])):
            p = batch.draw(P, i)
            bb = china.simulate(p, c, grid)
            o = china.simulate(p, c, grid, S, base=bb)
            for k in ("rented", "N_Z", "C", "inflow"):
                assert np.array_equal(bb[k], np.asarray(b[k])[i]), (retire, bill, mode, i, k, "base")
                assert np.array_equal(o[k], np.asarray(z[k])[i]), (retire, bill, mode, i, k)


@pytest.mark.skipif(not bchina_jit.ON, reason="numba is not installed (or MATCH_NUMBA=0): bchina runs its numpy code")
@pytest.mark.parametrize("bill", BILLS)
@pytest.mark.parametrize("retire", ["split", "lifetime", "constant"])
def test_kernel_equals_numpy_path(retire, bill):
    cfg, _, grid = _setup()
    c0, S = _headline(_with(cfg, retire_mode=retire), bill)
    P = _P()
    for mode in ("mixed", "wind"):
        c = _with(c0, rented_runoff=mode)
        out = {}
        try:
            for on in (True, False):
                bchina_jit.ON = on
                b = bchina.simulate(P, c, grid, full=True)
                out[on] = (b, bchina.simulate(P, c, grid, S, base=b, full=True))
        finally:
            bchina_jit.ON = True
        for k in ("rented", "N_Z", "C", "made", "inflow"):
            for j in (0, 1):
                assert np.array_equal(np.asarray(out[True][j][k]), np.asarray(out[False][j][k])), (retire, bill, mode, k, j)
