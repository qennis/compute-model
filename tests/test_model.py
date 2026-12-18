"""Core model tests: the China and West blocks' invariants (zero cuts, monotone levers, conservation), the scenarios, variants and
mechanisms on the toy configuration and parameter tables."""

import itertools
from pathlib import Path

import numpy as np
import pytest
import yaml

from model import china, west
from model.core import apply_overrides, cut_window, load_params, make_grid, sample, v4_cfg
from model.core import values as _values
from model.scenarios import ensemble, lever_items, robustness, run_scenarios, scenario_cuts, single_lever_table, variant_cfg


def _twins(over, rows):
    """D-HC-66/68 (gate fix): under the default v4 channels some base rows are read from
    their .v4 twin (core.v4_rows: electronics' china_share and dc_share under ai_board, optics_module's and yttrium's rows), so a
    value a test sets on such a row is set on its twin too, unless the test sets the twin itself: the row a test sets is the row
    the model reads. `rows`: the rows that exist (a parameter table's index or a drawn dict)."""
    return over | {f"{k}.v4": v for k, v in over.items() if f"{k}.v4" in rows and f"{k}.v4" not in over}


def values(table, overrides=None, rng=None):
    """core.values with each override carried to its .v4 twin (_twins)."""
    return _values(table, _twins(overrides, table.index) if overrides else overrides, rng)


ROOT = Path(__file__).resolve().parents[1]


def _segments_cfg(cfg):
    """The earlier West block, with cuts that last (most tests of it read the end of the run)."""
    return cfg | {"model": cfg["model"] | {"west_mode": "segments", "sunset": False}}


TOL = 1e-9


def _old_gate(table):
    """The build-out pace and chip margin these constructed cases were built on (centrals before the 2026-10-12 AI-capacity research)."""
    table = table.copy()
    table.loc["west.gate0", "value_central"], table.loc["west.chip_margin", "value_central"] = "0.06", "0.05"
    return table


@pytest.fixture(scope="module")
def setup():
    """The model as it stood at the end of phase 3 (the phase-4 defaults put back: variant phase3), for the tests of the
    mechanisms built in phases 1-3. The phase-4 structure has its own tests below, on setup4. Phase 7: with the phase-6 chip stock
    and non-fab flows (variant chip_stock_p6), the settings these tests were written for (Q4/Q6's mechanisms: test_phase7_q4q6.py)."""
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    table = load_params(ROOT / cfg["params_dir"])
    c3 = variant_cfg(variant_cfg(cfg, "phase3"), "no_stockpile")  # D-HC-49: buying ahead (off until then) raises compute before a cut
    # D-RS-C2-14: the West core is the default since; these tests are of the build-out block, run as the variant west_core_buildout
    # D-RS-RED-04: nonfab_unit x_unit, the rule these tests were written under (D-RS-F1R-01; F1R-01a item 3 pattern)
    # D-PILZ-MERGE-SMUGGLING-01/-02: smuggled_anchor fab, the rule these tests were written under (same pattern); the default (world)
    # is checked on its own in tests/test_pilz_smuggling.py, including the response's small non-monotonicity (D-PILZ-MERGE-SMUGGLING-02)
    return (
        c3
        | {
            "model": c3["model"]
            | cfg["variants"]["chip_stock_p6"]
            | cfg["variants"]["west_core_buildout"]
            | cfg["variants"]["nonfab_unit_x"]
            | cfg["variants"]["smuggled_fab"]
        },
        table,
        make_grid(cfg["horizon"]),
    )


@pytest.fixture(scope="module")
def setup4():
    """The default config (phase 4)."""
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    table = load_params(ROOT / cfg["params_dir"])
    return cfg, table, make_grid(cfg["horizon"])


def _before_phase2(setup):
    """The config with the phase-2 defaults put back (HBM chain alone, constant use share, no compute-in-use columns): for
    tests of mechanisms that those defaults change by design."""
    cfg, table, grid = setup
    return (
        cfg | {"model": cfg["model"] | {"memory_tiers": False, "use_trend": False, "used_compute": False, "nonfab": "merged", "compliant_stock0": "none"}},
        table,
        grid,
    )


def _before_phase3(setup):
    """The config with non-fab compute as one stream (the rule before phase 3): for tests of the merged stream's own rows
    (conv.import_share, scenario.import_reach) and of mechanisms that rented compute changes by design (it is switched off
    in the quarter a chip lever starts, and it rules out eta_mode vintage)."""
    cfg, table, grid = setup
    return cfg | {"model": cfg["model"] | {"nonfab": "merged", "compliant_stock0": "none"}}, table, grid  # block DR: the stock as researched


def test_all_cuts_zero_equals_baseline(setup):
    cfg, table, grid = setup
    p = values(table)
    base_z, base_w = china.simulate(p, cfg, grid), west.simulate(p, cfg, grid)
    zero_a = {lever: 0.0 for lever in ("US", "NL", "JP", "none")}
    zero_z = {j: 0.0 for j in cfg["west"]["inputs"]}
    assert np.array_equal(china.simulate(p, cfg, grid, zero_a, base=base_z)["C"], base_z["C"])
    assert np.array_equal(west.simulate(p, cfg, grid, zero_z, base=base_w)["C"], base_w["C"])
    assert np.all(run_scenarios(p, cfg, grid, ["0"])["0"]["delta"] == 0.0)


def test_infinite_stocks_without_tool_cuts_leave_china_unchanged(setup):
    cfg, table, grid = setup
    cfg = cfg | {
        "model": cfg["model"] | {"hbm_vendors": "lever"}
    }  # phase 6: the HBM groups on single levers, as this test was written (decision 7 adds a third part alternative, whose integer floor adds a tool)
    cfg = variant_cfg(
        variant_cfg(cfg, "imports_untouched"), "service_all_vendors"
    )  # the CHIPS lever would cut non-fab compute; the vendor split cuts etch service by lever
    over = {"stock.cover_months": 1e9, "stock.dedicated_months": 1e9}
    over.update({k: 1e9 for k in table.index if k.endswith(".cover_months")})  # a part's own stock row (block CS, D226) is a stock too
    over.update({f"{g}.tool_lever": "none" for g in cfg["china"]["groups"]})
    over["litho.dom_jp_part.fleet_share"] = 0.0  # domestic tools do not exist at t=0, so their part has no initial stock
    over["dom_imp.stock_q"] = 1e9  # D348a: infinite stocks include the domestic toolmakers' own (china.dom_kit)
    res = run_scenarios(values(table, over), cfg, grid)
    for name, r in res.items():
        assert np.allclose(r["d_china"], 0.0, atol=1e-12), name


def test_infinite_stocks_alone_are_not_enough_when_tools_are_cut(setup):
    """Guards the test above against passing vacuously."""
    cfg, table, grid = setup
    res = run_scenarios(values(table, {"stock.cover_months": 1e9, "stock.dedicated_months": 1e9}), cfg, grid, ["A3"])
    assert res["A3"]["d_china"].min() < -0.01


# Monotonicity is tested to within RESIDUAL. Two documented effects stay below it: the integer floor
# (the baseline loses a tool when sub-fleets do not divide evenly) and timing (lower output early
# saves cut consumables for later). On the West side, shifting scarce cells between UPS and BESS has the same size.
RESIDUAL = 1e-3


def hbm_all(cfg):
    """Block CGH: chip growth on every chip made (chip_growth_hbm all, the rule before), the rule the tests that call it were written
    for: they compare against the ces and yield modes or the slip (which read no logic rule), or pin the growth formulas of the
    all rule (tests/test_chip_growth_hbm.py holds the logic rule's)."""
    return cfg | {"model": cfg["model"] | {"chip_growth_hbm": "all"}}


@pytest.mark.parametrize("lever", ["US", "NL", "JP"])
@pytest.mark.parametrize("others", [0.0, 0.3, 1.0])
def test_raising_an_allied_cut_never_raises_china_compute(setup, lever, others):
    cfg, table, grid = setup
    p = values(table)
    base = china.simulate(p, cfg, grid)
    prev = None
    for c in (0.0, 0.25, 0.5, 0.75, 1.0):
        c_a = {l: others for l in ("US", "NL", "JP")} | {lever: c}
        cz = china.simulate(p, cfg, grid, c_a, base=base)["C"]
        assert np.all(cz <= base["C"] * (1 + RESIDUAL))
        if prev is not None:
            assert np.all(cz <= prev * (1 + RESIDUAL)), f"C_Z rose when c_A[{lever}] went up to {c} (others at {others})"
        prev = cz


@pytest.mark.parametrize("j", ["transformer", "battery"])
@pytest.mark.parametrize("others", [0.0, 1.0])
def test_raising_retaliation_never_raises_west_compute(setup, j, others):
    cfg, table, grid = setup
    cfg = _segments_cfg(cfg)
    p = values(table)
    base = west.simulate(p, cfg, grid)
    prev = None
    for c in (0.0, 0.25, 0.5, 0.75, 1.0):
        c_z = {k: others for k in cfg["west"]["inputs"]} | {j: c}
        cw = west.simulate(p, cfg, grid, c_z, base=base)["C"]
        if prev is not None:
            assert np.all(cw <= prev * (1 + RESIDUAL))
        prev = cw


def test_parts_conservation_and_tool_bounds(setup):
    cfg, table, grid = setup
    res = run_scenarios(values(table), cfg, grid)
    for name, r in res.items():
        z = r["china"]
        for part in z["Q"]:
            assert np.all(z["S"][part] >= -TOL), (name, part)  # pool never negative
            assert np.all(z["installed"][part] >= -TOL), (name, part)
            assert np.all(z["installed"][part] <= z["slots"][part] * (1 + 1e-9) + TOL), (name, part)  # installed <= N * n_p
        for g in z["U"]:
            for v in "WD":
                assert np.all(z["U"][g][v] <= z["N"][g][v] + TOL), (name, g, v)  # U_g^v <= N_g^v
                assert np.all(z["U"][g][v] >= 0)
        for j, x in r["west"]["X"].items():
            assert np.all(x >= -TOL), (name, j)


def test_baseline_fleet_is_fully_up(setup):
    """At baseline no part is short, so only the integer floor keeps U below N."""
    cfg, table, grid = setup
    cfg = cfg | {
        "model": cfg["model"] | {"hbm_vendors": "lever"}
    }  # phase 6: the HBM groups on single levers, as this test was written (decision 7 adds a third part alternative, whose integer floor adds a tool)
    z = china.simulate(values(table), cfg, grid)
    for g in z["U"]:
        assert np.all(z["N"][g]["W"] - z["U"][g]["W"] <= 2.0)


def test_monotone_once_kappa_feedback_floor_and_retirement_are_off(setup):
    """What is left after beta = 0 is timing: lower output early saves cut parts for later, which a
    retiring chip stock (rho > 0) weights more. Cumulative output (rho = 0) is monotone to within 0.001%.
    With HBM capacity and compute per chip growing (baseline_growth) a part saved for later makes more, so the same effect reaches 0.25%."""
    cfg, table, grid = setup
    p = values(table, {k: 0.0 for k in table.index if k.endswith(".beta")} | {"conv.rho": 0.0})
    for growth, tol in ((False, 1e-5), (cfg["model"]["baseline_growth"], 4e-3)):
        c_ = cfg | {"model": cfg["model"] | {"integer_tools": False, "retire_mode": "constant", "baseline_growth": growth}}
        base = china.simulate(p, c_, grid)
        for lever, others in itertools.product(("US", "NL", "JP"), (0.0, 0.3, 1.0)):
            prev = None
            for c in (0.0, 0.25, 0.5, 0.75, 1.0):
                cz = china.simulate(p, c_, grid, {l: others for l in ("US", "NL", "JP")} | {lever: c}, base=base)["C"]
                assert prev is None or np.all(cz <= prev * (1 + tol)), (growth, lever, others, c)
                prev = cz


def test_spec_v1_still_has_the_kappa_monotonicity_failure(setup):
    """The variant keeps the original behaviour, including its known failure (NL up with US and JP fully cut)."""
    cfg, table, grid = setup
    spec = variant_cfg(cfg, "spec_v1")
    p = values(table)
    base = china.simulate(p, spec, grid)
    lo = china.simulate(p, spec, grid, {"US": 1.0, "JP": 1.0, "NL": 0.0}, base=base)["C"]
    hi = china.simulate(p, spec, grid, {"US": 1.0, "JP": 1.0, "NL": 1.0}, base=base)["C"]
    assert (hi > lo * (1 + RESIDUAL)).any()


@pytest.mark.parametrize("mode,param,value", [("ces", "conv.ces_sigma", 1e-4), ("yield", "conv.yield_floor", 0.0)])
def test_soft_bottlenecks_reduce_to_the_min_rule(setup, mode, param, value):
    cfg, table, grid = setup
    cfg = hbm_all(cfg)  # block CGH: the rule this test was written for (chip_growth_hbm all; see tests/test_chip_growth_hbm.py)
    p = values(table, {param: value})
    hard = run_scenarios(p, cfg, grid, ["A3"])
    soft = run_scenarios(p, variant_cfg(cfg, bottleneck=mode), grid, ["A3"])
    for name in ("0", "A3"):
        assert np.allclose(soft[name]["china"]["C"], hard[name]["china"]["C"], rtol=1e-3), name


@pytest.mark.parametrize("mode", ["ces", "yield"])
def test_soft_bottlenecks_never_fall_below_the_min_rule_and_stay_monotone(setup, mode):
    cfg, table, grid = setup
    soft = variant_cfg(cfg, bottleneck=mode)
    p = values(table)
    base = china.simulate(p, soft, grid)
    assert np.all(base["chip_rate"] >= np.minimum.reduce(list(base["chips"].values())) - TOL)
    prev = None
    for c in (0.0, 0.5, 1.0):
        cz = china.simulate(p, soft, grid, {"US": c, "NL": c, "JP": c}, base=base)["C"]
        assert prev is None or np.all(cz <= prev * (1 + RESIDUAL))
        prev = cz


def test_zero_response_rate_leaves_substitution_on_its_baseline_path(setup):
    cfg, table, grid = setup
    # D348a: under dom_tool_parts lever (the default since D348) a cut also reaches the domestic makers' imported subsystems
    # (china.dom_kit). That is not a response, so the premise "no response" also takes the subsystem tie out (dom_imp rows at 0)
    p = values(table, {k: 0.0 for k in table.index if k.endswith(".alpha") or k.endswith(".alpha_tool") or ".dom_imp." in k})
    base = china.simulate(p, cfg, grid)
    cut = china.simulate(p, cfg, grid, {"US": 1.0, "NL": 1.0, "JP": 1.0}, base=base)
    for part in base["a"]:
        assert np.array_equal(cut["a"][part], base["a"][part]), part
    for g in base["A"]:
        assert np.array_equal(cut["A"][g], base["A"][g]), g
        assert np.array_equal(cut["N"][g]["D"], base["N"][g]["D"]), g


def test_response_adds_domestic_supply_after_the_lag(setup):
    cfg, table, grid = setup
    cfg = variant_cfg(cfg, "no_sunset")
    p = values(table)
    base = china.simulate(p, cfg, grid)
    cut = china.simulate(p, cfg, grid, {"US": 1.0, "NL": 1.0, "JP": 1.0}, base=base)
    start, lag = grid.cut_step(p), grid.steps(p["etch.esc.delta_q"])
    # hill-climb MT: the chucks follow their tool vendors (esc_us, esc_jp; model.esc_follow_vendors) and a part cut leaks on its class's
    # row (model.leak_scope class: scenario.cut_effectiveness.part); every lever is cut, so each alternative responds the same way
    eff = p["scenario.cut_effectiveness.part"] if cfg["model"]["leak_scope"] == "class" else p["scenario.cut_effectiveness"]
    # D345: the domestic etch tools' chuck esc_d (vintage D; D339 tied, the default) is not one of the Western chucks this test follows
    west = {s["name"] for s in china.part_specs(p, china.active(cfg)) if s["params"] == "etch.esc" and s["vintage"] == "W"}
    esc = [k for k in base["a"] if k in west]
    assert sorted(esc) == ["esc_jp", "esc_us"]
    for k in esc:
        extra = cut["a"][k] - base["a"][k]
        assert np.all(extra[: start + lag] == 0.0) and np.all(extra[start + lag :] > 0.0), k
        assert np.allclose(extra[start + lag :], p["etch.esc.alpha"] * eff * base["exog"]["m0"][k][start:-lag]), k


@pytest.mark.parametrize("over", [{}, {"conv.N_Z0_quarters": 6}, {"conv.rho": 0.05}, {"conv.P_Z_margin": 0.1}])
def test_china_is_chip_bound_at_baseline_by_construction(setup, over):
    cfg, table, grid = setup
    assert not china.simulate(values(table, over), cfg, grid)["power_bound"].any()


def test_battery_cut_gates_only_storage(setup):
    cfg, table, grid = setup
    cfg = _segments_cfg(cfg)
    p = values(table)
    base = west.simulate(p, cfg, grid)
    cut = west.simulate(p, cfg, grid, {"battery": 1.0}, base=base)
    assert np.all(cut["P_compute"] >= base["P_compute"] - TOL)  # compute still gets built (and inherits spare transformers)
    assert cut["P_storage"][-1] < base["P_storage"][-1]
    strict = cfg | {"model": cfg["model"] | {"storage_mode": "complementary"}}
    sb = west.simulate(p, strict, grid)
    assert west.simulate(p, strict, grid, {"battery": 1.0}, base=sb)["P_W"][-1] < sb["P_W"][-1]  # all storage required: not all energized


def test_ups_bess_mode_only_delays_energization(setup):
    """Under the split, a cell cut costs at most the BESS delay. Which mode loses more depends on parameters."""
    cfg, table, grid = setup
    cfg = _segments_cfg(cfg)
    split, strict = cfg, cfg | {"model": cfg["model"] | {"storage_mode": "complementary"}}
    p = values(table)
    base, base_split = west.simulate(p, strict, grid), west.simulate(p, split, grid)
    assert np.allclose(base["P_W"], base_split["P_W"])  # same baseline
    loose = west.simulate(p, split, grid, {"battery": 1.0}, base=base_split)
    lag = grid.steps(p["west.bess_delay_q"])  # never more than the delay behind baseline
    assert np.all(loose["P_W"][lag:] >= base["P_W"][:-lag] - TOL)


def test_no_cut_before_cut_start(setup):
    cfg, table, grid = _before_phase3(setup)
    p = values(table, {"scenario.cut_start_q": 5})
    res = run_scenarios(p, cfg, grid, ["A3-sweeping"])["A3-sweeping"]
    assert np.all(res["delta"][:6] == 0.0) and res["delta"][-1] != 0.0


def test_sub_stepping_gives_a_similar_answer(setup):
    """The quarterly step should not drive the result: weekly-ish steps land close."""
    cfg, table, grid = setup
    fine = make_grid(cfg["horizon"] | {"steps_per_quarter": 6})
    p = values(table)
    for name in ("A2", "A3-sweeping"):
        coarse = run_scenarios(p, cfg, grid, [name])[name]["delta"][grid.quarter_steps]
        sub = run_scenarios(p, cfg, fine, [name])[name]["delta"][fine.quarter_steps]
        assert np.max(np.abs(coarse - sub)) < 0.05, name


def test_scenario_set(setup):
    cfg, _, _ = setup
    assert len(scenario_cuts(cfg)) == 13  # baseline + 4 allied cuts x 3 retaliation variants


def test_ymtc_backtest_config_runs_and_draws_are_reproducible():
    cfg = yaml.safe_load(open(ROOT / "configs/ymtc.yaml"))
    cfg["stochastic"]["draws"] = 5
    table = apply_overrides(load_params([ROOT / d for d in cfg["params_dir"]]), cfg["overrides"])
    grid = make_grid(cfg["horizon"])
    res = run_scenarios(values(table), cfg, grid)["US_only"]
    assert np.all(res["d_china"] <= TOL) and res["d_china"][-1] < 0
    bands, draws = ensemble(table, cfg, grid)
    assert bands.equals(ensemble(table, cfg, grid)[0]) and len(draws) == 5
    assert (bands[bands.series == "output_vs_baseline"].p95 <= 1 + 1e-9).all()


@pytest.mark.parametrize("name, scenario", [("ymtc", "US_only"), ("lightsrc", "US_parts")])
def test_backtest_configs_run_under_the_default_flags(name, scenario):
    cfg = yaml.safe_load(open(ROOT / f"configs/{name}.yaml"))
    toy = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    for flag in ("leaky_cuts", "leak_scope", "service_vendors", "repair_mode", "service_mode", "kappa_mode"):
        assert cfg["model"][flag] == toy["model"][flag], flag  # a backtest carries its own model block: keep it in step
    assert cfg["stochastic"]["common"]["china_soften"] == toy["stochastic"]["common"]["china_soften"]
    cfg["stochastic"]["draws"], cfg["morris"]["workers"] = 5, 2
    dirs = cfg["params_dir"] if isinstance(cfg["params_dir"], list) else [cfg["params_dir"]]
    table = apply_overrides(load_params([ROOT / d for d in dirs]), cfg["overrides"])
    grid = make_grid(cfg["horizon"])
    z = run_scenarios(values(table), cfg, grid)
    out, base = z[scenario]["china"]["chip_rate"], z["0"]["china"]["chip_rate"]
    assert np.all(out <= base * (1 + 1e-9)) and np.all(out > 0)
    if name == "lightsrc":  # only the US light-source part is cut: no fade, no lost tools, the other parts as at baseline
        china_z = z[scenario]["china"]
        assert np.allclose(china_z["N"]["litho"]["W"], z["0"]["china"]["N"]["litho"]["W"])
        assert all(np.allclose(china_z["m"][k], z["0"]["china"]["m"][k]) for k in ("light_src_jp", "stage_optics", "gen_spares"))
        assert china_z["m"]["light_src_us"].sum() < z["0"]["china"]["m"]["light_src_us"].sum()
    _, draws = ensemble(table, cfg, grid)
    k = cfg["outputs"]["metric_quarters_since_cut"][-1]
    assert len(draws) == 5 and (draws[f"output_vs_baseline_cut+{k}q"] <= 1 + 1e-9).all()


def test_single_lever_table_covers_every_jp_item(setup):
    cfg, table, grid = setup
    cfg = cfg | {
        "model": cfg["model"] | {"hbm_vendors": "lever"}
    }  # phase 6: the HBM groups on single levers, as this test was written (decision 7 adds a third part alternative, whose integer floor adds a tool)
    tab = single_lever_table(values(table), cfg, grid, "A2", "JP")
    # hill-climb MT (model.esc_follow_vendors true): the chucks split with their tool vendors, so JP's lever reaches its own share (esc_jp)
    assert {"etch part: sic_ring", "etch part: esc_jp", "litho part: light_src_jp", "hbm_thin tools", "all of JP"} <= set(tab.item)
    assert "etch part: esc" in set(single_lever_table(values(table), variant_cfg(cfg, "esc_origin_lever"), grid, "A2", "JP").item)  # the rule before
    a3 = run_scenarios(values(table), cfg, grid, ["A2", "A3"])
    k = cfg["outputs"]["metric_quarters_since_cut"][-1]
    i = a3["A3"]["cut_quarter"] + k
    assert np.isclose(tab.set_index("item").loc["all of JP", f"delta_cut+{k}q"], a3["A3"]["d_china"][i])


def test_cut_dependent_repair_only_bites_under_a_cut(setup):
    cfg, table, grid = setup
    cfg = variant_cfg(
        cfg, "leak_goods"
    )  # hill-climb MT: the rule this test was written for: at the class rows' centrals (tool 0.85, part 0.5, service 0.9) the binding constraint moves and the mechanism tested here does not show (docs/hillclimb/readings/TF.md)
    flagged, cfg = cfg, cfg | {"model": cfg["model"] | {"repair_mode": "constant"}}
    p = values(table)
    assert np.array_equal(china.simulate(p, cfg, grid)["C"], china.simulate(p, flagged, grid)["C"])  # same baseline
    a = run_scenarios(p, cfg, grid, ["A3"])["A3"]["d_china"]
    b = run_scenarios(p, flagged, grid, ["A3"])["A3"]["d_china"]
    assert np.all(b <= a + TOL) and b[-1] < a[-1]
    keep_all = values(table, {k: 1.0 for k in table.index if k.endswith(".r_keep")})
    assert np.array_equal(run_scenarios(keep_all, flagged, grid, ["A3"])["A3"]["d_china"], a)


def test_service_decay_only_bites_where_the_tool_lever_is_cut(setup):
    cfg, table, grid = setup
    flagged, cfg = cfg, cfg | {"model": cfg["model"] | {"service_mode": "none"}}
    p = values(table)
    base = china.simulate(p, flagged, grid)
    assert np.array_equal(base["C"], china.simulate(p, cfg, grid)["C"])  # same baseline
    kr = {"KR": 1.0}  # only bonding is on KR
    # equal to rounding (1e-15): since phase 8 (Q19) the logic groups' tools are counted fractionally, so no floor snaps them to whole tools
    assert np.allclose(
        china.simulate(p, flagged, grid, kr, base=base)["chips"]["litho"], china.simulate(p, cfg, grid, kr, base=base)["chips"]["litho"], rtol=1e-12, atol=0
    )
    nl = {"NL": 1.0}
    assert china.simulate(p, flagged, grid, nl, base=base)["C"][-1] < china.simulate(p, cfg, grid, nl, base=base)["C"][-1]


def test_robustness_runs_every_variant_on_the_same_draws(setup):
    cfg, table, grid = setup
    cfg = cfg | {"stochastic": cfg["stochastic"] | {"draws": 6}, "morris": cfg["morris"] | {"workers": 2}}
    shares, draws = robustness(table, cfg, grid)
    assert len(draws) == 6 * 3 * len(cfg["robustness"]["specs"]) and set(shares.verdict) <= {"robust", "fragile", "in between"}
    assert shares.share.between(0, 1).all()
    one = draws[draws.draw == 0]
    assert one["stock.cover_months"].nunique() == 1  # common random numbers across variants
    from model.scenarios import claim_drivers

    drivers = claim_drivers(draws, cfg, bins=2)
    assert drivers.spread.between(0, 1).all() and (drivers.groupby(["claim", "bottleneck_mode", "spec"]).size() <= 5).all()


@pytest.fixture(scope="module")
def draws(setup):
    cfg, table, grid = setup
    names, X = sample(table, 40, seed=7)
    return [values(table, dict(zip(names, x))) for x in X]


def test_baseline_fleets_are_up_across_draws(setup, draws):
    """The baseline orders enough for every tool, whatever the pooling share, stock or utilization."""
    cfg, table, grid = setup
    for i, p in enumerate(draws):
        z = china.simulate(p, cfg, grid)
        for g in z["U"]:
            down = z["N"][g]["W"] - z["U"][g]["W"]
            assert np.all(down <= 3.0), (i, g, down.max())  # the integer floor can cost a tool per sub-fleet


def test_west_never_gains_from_retaliation_across_draws(setup, draws):
    cfg, table, grid = setup
    cfg = _segments_cfg(cfg)
    for i, p in enumerate(draws):
        base = west.simulate(p, cfg, grid)
        for c_z in cfg["scenarios"]["retaliation"].values():
            # Known limit (west.py docstring): optional BESS competes with compute for transformers in the
            # baseline, so a cell cut can free some and raise compute by up to about 2%.
            assert np.all(west.simulate(p, cfg, grid, c_z, base=base)["C"] <= base["C"] * 1.03), i


def test_starting_chip_stock_is_in_quarters_of_starting_output(setup, draws):
    cfg, table, grid = _before_phase2(setup)
    for p in draws[:10]:
        z = china.simulate(p, cfg, grid)
        assert np.isclose(z["N_Z"][0], p["conv.N_Z0_quarters"] * z["chip_rate"][0], rtol=0.03)


def test_vintage_efficiency_matches_the_spec_when_efficiency_never_degrades(setup):
    cfg, table, grid = _before_phase3(setup)
    p = values(table, {"conv.gamma": 0.0})
    a = run_scenarios(p, variant_cfg(cfg, "retire_constant"), grid, ["A3"])["A3"]["china"]["C"]
    b = run_scenarios(p, variant_cfg(cfg, "eta_vintage"), grid, ["A3"])["A3"]["china"]["C"]
    assert np.allclose(a, b)


def test_vintage_efficiency_removes_the_early_a3_above_a2_cases(setup, draws):
    """With one efficiency for the whole stock, an idle litho fleet under A3 can leave compute above A2's
    six quarters in when China is power-bound. With vintages, power goes to the best chips first.
    (Later on A3 can still edge above A2: litho parts saved while idle make better chips afterwards.)"""
    cfg, table, grid = _before_phase3(setup)
    vint = variant_cfg(cfg, "eta_vintage")
    cuts = cfg["scenarios"]["allied"]
    for i, p in enumerate(draws):
        base = china.simulate(p, vint, grid)
        k = min(grid.cut_step(p) + 6 * grid.spq, grid.n - 1)
        a2 = china.simulate(p, vint, grid, cuts["A2"], base=base)["C"][k]
        a3 = china.simulate(p, vint, grid, cuts["A3"], base=base)["C"][k]
        assert a3 <= a2 * (1 + RESIDUAL), (i, a3 / a2)


@pytest.mark.parametrize("spec", ["default", "imports_leased", "old_power_cost", "retire_constant", "fixed_life", "spec_v1"])
def test_cohort_efficiency_is_the_spec_when_efficiency_never_degrades_and_never_beats_the_baseline(setup, draws, spec):
    """eta_mode cohort on the default structure (age-based retirement, kept old chips, leased compute). Efficiency
    acts only through the power limit: with gamma 0 the result is the spec's, bit for bit, power-bound or not."""
    cfg, table, grid = setup
    cfg = variant_cfg(cfg, spec)
    cfg = cfg | {"model": cfg["model"] | {"eta_mode": "stock"}}  # the comparison is against the stock rule
    coh = cfg | {"model": cfg["model"] | {"eta_mode": "cohort", "used_compute": True}}
    cuts = cfg["scenarios"]["allied"]
    for i, p in enumerate(draws[:12]):
        p = dict(p, **{"conv.P_Z_margin": -0.1 if i % 2 else p["conv.P_Z_margin"]})  # half the draws power-bound at baseline
        flat = dict(p, **{"conv.gamma": 0.0})
        base, base0 = china.simulate(p, coh, grid), china.simulate(flat, cfg, grid)
        same = (
            np.array_equal if spec != "old_power_cost" else lambda x, y: np.allclose(x, y, rtol=1e-12, atol=0)
        )  # the dearer kept chips are summed in another order
        assert same(
            china.simulate(flat, coh, grid, cuts["A3"], base=china.simulate(flat, coh, grid))["C"], china.simulate(flat, cfg, grid, cuts["A3"], base=base0)["C"]
        ), i
        zero = china.simulate(p, coh, grid, {lever: 0.0 for lever in ("US", "NL", "JP", "CHIPS")}, base=base)
        assert np.array_equal(zero["C"], base["C"]) and np.array_equal(zero["C_used"], base["C_used"]), i
        for a in ("A1", "A2", "A3"):
            z = china.simulate(p, coh, grid, cuts[a], base=base)
            if spec != "spec_v1":  # the spec's kappa rule lets a cut raise compute, whatever the efficiency rule
                assert np.all(z["C"] <= base["C"] * (1 + 1e-12)) and np.all(z["C_used"] <= base["C_used"] * (1 + 1e-12)), (i, a)
            if not z["power_bound"].any() and not china.simulate(p, cfg, grid, cuts[a], base=base)["power_bound"].any():
                assert np.array_equal(z["C"], china.simulate(p, cfg, grid, cuts[a], base=base)["C"]), (i, a)


def test_cohort_efficiency_removes_the_power_bound_a3_above_a2_cases(setup, draws):
    """Power-bound draws (margin below zero), default structure. With one efficiency for the whole stock an idle litho fleet
    under A3 leaves compute above A2's six quarters in (by up to 4% here); with the efficiency fixed when a chip is made what
    is left is 0.1%: A3's fewer new chips are better ones, and they are the last to get power. A shortfall no longer degrades
    chips made before it: compute is never below the spec's while the cut lasts.
    Under constant retirement the cohorts agree with the efficiency classes of eta_vintage."""
    cfg, table, grid = _before_phase3(setup)
    cfg = variant_cfg(
        cfg, "leak_goods"
    )  # hill-climb MT: the rule this test was written for: at the class rows' centrals (tool 0.85, part 0.5, service 0.9) the binding constraint moves and the mechanism tested here does not show (docs/hillclimb/readings/TF.md)
    # block CGH: the rule this test was written for. Under chip_growth_hbm logic the baseline's litho runs below full use where HBM
    # binds (litho_need falls), so on draws 9, 27 and 37 the scenario's litho shortfall ends inside the cut window; eta returns to
    # eta_Z0 and the stock rule forgets the worse chips made earlier while the cohort rule keeps them (cohort below stock by up to
    # 0.33%), which is the cohort rule working, not a failure of it
    cfg = hbm_all(cfg)
    # block HIP (D277; FX15): the rule this test was written for too (hbm_import_flat). Under the build-out pace, draw 27's litho
    # shortfall ends inside the cut window (litho_raw over the baseline's need 0.959 at step 3, 1.006 at step 5, HBM metrology binding),
    # eta returns to eta_Z0 and the stock rule forgets the worse chips made earlier while the cohort rule keeps them (cohort below stock
    # by 7.4e-5 at step 5): the case block CGH describes above, the cohort rule working, not a failure of it
    cfg = variant_cfg(cfg, "hbm_import_flat")
    coh, cuts = cfg, cfg["scenarios"]["allied"]
    cfg = variant_cfg(cfg, "eta_stock")
    worst = 0.0
    for i, p in enumerate(draws):
        p = dict(p, **{"conv.P_Z_margin": -0.1})
        base = china.simulate(p, coh, grid)
        k = min(grid.cut_step(p) + 6 * grid.spq, grid.n - 1)
        a2, a3 = (china.simulate(p, coh, grid, cuts[a], base=base)["C"] for a in ("A2", "A3"))
        assert a3[k] <= a2[k] * (1 + 2 * RESIDUAL), (i, a3[k] / a2[k])
        spec = [china.simulate(p, cfg, grid, cuts[a], base=china.simulate(p, cfg, grid))["C"] for a in ("A2", "A3")]
        worst = max(worst, spec[1][k] / spec[0][k] - 1)
        late = cut_window(grid, p, cfg)[1]
        assert np.all(a2[:late] >= spec[0][:late] * (1 - 1e-12)) and np.all(a3[:late] >= spec[1][:late] * (1 - 1e-12)), i
    assert worst > 10 * RESIDUAL  # the spec does have the cases this removes
    p = dict(draws[1], **{"conv.P_Z_margin": -0.1})
    # Q5's servicing rule (phase 8b, svc_old): with Q8's reach the A2 cut's servicing loss is smaller and constant retirement comes
    # within 2% of the lifetime rule on this draw; the comparison is of the retirement rules, written on the broad servicing cut.
    # FIX-050 (hill-climb HG) likewise: with hbm.growth_q as total growth the gap closes on this draw; written on the per-tool gain
    cfg = variant_cfg(variant_cfg(cfg, "svc_old"), "growth_per_tool")
    vint = variant_cfg(cfg, "eta_vintage")
    both = [run_scenarios(p, c, grid, ["A2"])["A2"]["china"]["C"] for c in (vint, vint | {"model": vint["model"] | {"eta_mode": "cohort"}})]
    assert np.allclose(both[0], both[1], rtol=0.02) and not np.allclose(
        both[0], run_scenarios(p, variant_cfg(cfg, "retire_constant"), grid, ["A2"])["A2"]["china"]["C"], rtol=0.02
    )


def test_random_part_failures_use_common_random_numbers(setup):
    cfg, table, grid = setup
    p = values(table)
    a = run_scenarios(p, cfg, grid, ["0", "A3"], rng=11)
    b = run_scenarios(p, cfg, grid, ["0", "A3"], rng=11)
    c = run_scenarios(p, cfg, grid, ["0", "A3"], rng=12)
    assert np.array_equal(a["A3"]["delta"], b["A3"]["delta"])  # reproducible
    assert not np.array_equal(a["A3"]["delta"], c["A3"]["delta"])  # and actually random
    base = china.simulate(p, cfg, grid, rng=11)
    assert np.array_equal(china.simulate(p, cfg, grid, {"US": 0.0}, base=base, rng=11)["C"], base["C"])  # zero cut = baseline
    assert abs(a["A3"]["delta"][-1] - run_scenarios(p, cfg, grid, ["A3"])["A3"]["delta"][-1]) < 0.1


def test_west_subtier_input_is_inert_by_default_and_bites_when_switched_on(setup):
    cfg, table, grid = setup
    cfg = _segments_cfg(cfg)
    on = cfg | {"model": cfg["model"] | {"west_subtier": True}}
    p = values(table, {"west.electronics.china_share": 0.7, "west.electronics.sub_cover": 0.0, "west.electronics.stock_months": 0.5})
    sweeping = cfg["scenarios"]["retaliation"]["sweeping"]
    off_base, on_base = west.simulate(p, cfg, grid), west.simulate(p, on, grid)
    assert "electronics" not in off_base["X"] and "electronics" in on_base["X"]
    loss = lambda c, b: np.log(west.simulate(p, c, grid, sweeping, base=b)["C"][-1] / b["C"][-1])
    assert loss(on, on_base) < loss(cfg, off_base) - 0.01
    narrow = west.simulate(p, on, grid, cfg["scenarios"]["retaliation"]["narrow"], base=on_base)
    assert "electronics" not in narrow["bind"]  # narrow retaliation leaves it alone


def test_chip_imports_dilute_the_loss_and_vanish_at_zero(setup):
    cfg, table, grid = _before_phase2(setup)
    on = variant_cfg(cfg, "imports_untouched")
    hb = {"hbm.backend_headroom": 0.6}  # the HBM chain at the old product's centrals (block HB, D231: the row's mode is 0.44)
    a = run_scenarios(values(table, hb), variant_cfg(cfg, "no_imports"), grid, ["A3"])["A3"]["d_china"]
    assert np.array_equal(run_scenarios(values(table, {"conv.import_share": 0.0, **hb}), on, grid, ["A3"])["A3"]["d_china"], a)
    b = run_scenarios(values(table, {"conv.import_share": 1.0, **hb}), on, grid, ["A3"])["A3"]["d_china"]
    assert np.all(b >= a - TOL) and b[-1] > a[-1] + 0.02


def test_absolute_imports_start_equal_and_fall_behind_growing_output(setup):
    cfg, table, grid = _before_phase3(setup)
    on, cfg = cfg, variant_cfg(cfg, "imports_share")
    p = values(table, {"conv.import_growth_q": 0.0})
    share, flat = china.simulate(p, cfg, grid), china.simulate(p, on, grid)
    assert flat["inflow"][0] == share["inflow"][0] > 0 and np.all(flat["inflow"] == flat["inflow"][0])
    assert np.array_equal(flat["chip_rate"], share["chip_rate"])  # fab output does not depend on the inflow
    ratio = flat["inflow"] / flat["chip_rate"]
    assert ratio[-1] < 0.6 * ratio[0]  # baseline output grows, the inflow does not
    grown = china.simulate(values(table, {"conv.import_growth_q": 0.05}), on, grid)["inflow"]
    assert np.allclose(grown, grown[0] * 1.05 ** (np.arange(grid.n) * grid.dt_q))
    a3 = cfg["scenarios"]["allied"]["A3"]  # the CHIPS lever cuts it as far as its reach
    cut = china.simulate(values(table, {"conv.import_growth_q": 0.0, "scenario.import_reach": 1.0}), on, grid, a3, base=flat)
    first, end = cut_window(grid, p, on)
    assert np.all(cut["inflow"][first:end] == 0.0) and cut["inflow"][first - 1] == flat["inflow"][first - 1]


def test_absolute_imports_vanish_at_zero_and_dilute_less_late_when_flat(setup):
    cfg, table, grid = _before_phase2(setup)
    cfg = variant_cfg(cfg, "no_growth")  # the ordering below is against fleet growth of about 3% a quarter
    on = variant_cfg(cfg, "imports_untouched")
    d = lambda over, c=on: run_scenarios(values(table, over), c, grid, ["A3"])["A3"]["d_china"]
    none = d({}, variant_cfg(cfg, "no_imports"))
    assert np.array_equal(d({"conv.import_share": 0.0}), none)
    flat, growing = d({"conv.import_growth_q": 0.0}), d({"conv.import_growth_q": 0.05})
    share = d({}, variant_cfg(on, "imports_share"))
    assert np.all(flat >= none - TOL) and none[-1] < flat[-1] < share[-1] < growing[-1]


@pytest.mark.parametrize("k,mean", [(1.0, 0.9), (1.5, 2.0), (3.0, 0.9)])
def test_cohort_failure_rate_matches_the_mean_life(k, mean):
    """In steady state a slot fails once per mean life, including for shapes with early failures."""
    from model.core import weibull_bins

    q, w = weibull_bins(k, mean, 0.25, 600)
    assert abs((w * q).sum() * mean / 0.25 - 1) < 0.05
    inst = w.copy()
    for _ in range(50):  # w is stationary under the cohort update
        f = inst * q
        inst = np.concatenate(([f.sum()], (inst - f)[:-2], [(inst - f)[-2] + (inst - f)[-1]]))
    assert np.allclose(inst, w, atol=1e-6)


def test_leaky_cuts_scale_every_allied_cut_on_tools_and_parts(setup):
    cfg, table, grid = setup
    leaky, cfg = variant_cfg(cfg, "leak_all"), variant_cfg(cfg, "no_leak")
    a3 = cfg["scenarios"]["allied"]["A3"]
    p = values(table, {"scenario.cut_effectiveness": 0.6})
    base = china.simulate(p, cfg, grid)
    assert np.array_equal(
        china.simulate(p, leaky, grid, a3, base=base)["C"],  # the chip lever has its own leak (import_reach)
        china.simulate(p, cfg, grid, {k: (1.0 if k == "CHIPS" else 0.6) * v for k, v in a3.items()}, base=base)["C"],
    )
    full = values(table, {"scenario.cut_effectiveness": 1.0})
    base = china.simulate(full, cfg, grid)
    assert np.array_equal(china.simulate(full, leaky, grid, a3, base=base)["C"], china.simulate(full, cfg, grid, a3, base=base)["C"])


def test_leak_scope_goods_leaves_service_and_repair_cut_in_full(setup):
    cfg, table, grid = setup
    goods, every, none, klass = variant_cfg(cfg, "leak_goods"), variant_cfg(cfg, "leak_all"), variant_cfg(cfg, "no_leak"), variant_cfg(cfg, "leak_by_class")
    assert goods["model"]["leak_scope"] == "goods" and cfg["model"]["leak_scope"] == "class"  # class: the default since hill-climb MT
    assert klass["model"] == cfg["model"]  # leak_by_class kept as a name: the default
    a3 = cfg["scenarios"]["allied"]["A3"]
    p = values(table, {"scenario.cut_effectiveness": 0.6} | {f"scenario.cut_effectiveness.{k}": 0.6 for k in ("tool", "part", "service")})
    base = china.simulate(p, cfg, grid)
    run = lambda c, q=p: china.simulate(q, c, grid, a3, base=base)["C"]
    assert np.all(run(none) <= run(goods) + TOL) and np.all(run(goods) <= run(every) + TOL) and run(goods)[-1] < run(every)[-1]
    assert np.array_equal(run(klass), run(every))  # one rate in every class is the single rate
    assert np.array_equal(run(klass, {**p, "scenario.cut_effectiveness.service": 1.0}), run(goods))
    quiet = {**p, **{k: 0.0 for k in p if k.endswith(".service_loss")}, **{k: 1.0 for k in p if k.endswith(".r_keep")}}
    base = china.simulate(quiet, cfg, grid)
    assert np.array_equal(run(goods, quiet), run(every, quiet))  # nothing to lose from service or repair: the scopes agree


def test_lifetime_retirement_keeps_a_young_stock_and_then_retires_it(setup):
    cfg, table, grid = setup
    life = variant_cfg(cfg, "no_imports")  # lifetime retirement is the default
    p = values(table, {"conv.rho": 0.05, "conv.N_Z0_quarters": 8})  # 20-quarter life, 8 quarters of stock
    z = china.simulate(p, life, grid)
    made = np.cumsum(z["made"])  # chips in compute units (per-chip growth)
    assert np.allclose(z["N_Z"][1:12], z["N_Z"][0] + made[:11])  # nothing retires for the first 12 quarters
    assert z["N_Z"][25] < z["N_Z"][0] + made[24] - 0.9 * z["N_Z"][0]  # by quarter 25 the starting stock is gone
    res = run_scenarios(p, life, grid, ["0", "A3"])
    assert np.all(res["0"]["delta"] == 0.0) and res["A3"]["d_china"][-1] < 0


TIGHT = {"west.supply_slack": 1.0, "west.spare_china_share": 1.0} | {  # no spare supply to absorb a cut
    f"west.{j}.supply_ratio0": 1.0 for j in ("electronics", "battery", "inp", "gallium", "germanium", "faraday", "tungsten")
}


def _dy_share(table, share):
    """Hill-climb DY (D221): under model.dy_magnet_share split (default) west.dy_magnet.china_share is exposure x origin_share, so a
    test that fixes the Chinese share sets the exposure that gives it at origin_share's central."""
    return {"west.dy_magnet.exposure": share / float(table.loc["west.dy_magnet.origin_share", "value_central"])}


def _sites_cfg(cfg):
    """Sites and power sources without the hardware layer, with cuts that last."""
    return cfg | {"model": cfg["model"] | {"west_mode": "sites", "west_hardware": False, "sunset": False}}


def test_west_sites_zero_cut_is_the_baseline_and_retaliation_never_helps(setup, draws):
    cfg, table, grid = setup
    sites, sweeping = _sites_cfg(cfg), cfg["scenarios"]["retaliation"]["sweeping"]
    for i, p in enumerate(draws):
        base = west.simulate(p, sites, grid)
        assert np.array_equal(west.simulate(p, sites, grid, {j: 0.0 for j in sweeping}, base=base)["C"], base["C"])
        assert np.all(base["P_site"][1:] <= np.maximum(base["P_src"][1:], base["P_site"][:-1]) + TOL)  # sites are not finished ahead of power
        # Sites delayed by a shortage need no replacements meanwhile, and the inputs they did not use wait in
        # stock (west_idle_stock: banked), so late compute can pass the baseline (over 1% in under 1% of draws,
        # at most about 8% in 1,000). The total never does. Under resold no quarter does (test below).
        cut = west.simulate(p, sites, grid, sweeping, base=base)["C"]
        assert np.all(cut <= base["C"] * 1.06) and cut.sum() <= base["C"].sum() * 1.005, i


def test_west_sites_outbidding_and_response_soften_a_cut(setup):
    cfg, table, grid = setup
    cfg = variant_cfg(cfg, "west_no_soften_cap")  # each softener on its own, in full: under the time cap none makes up a cut at once
    sites = _sites_cfg(variant_cfg(cfg, "west_upkeep_darken"))  # with refresh postponable (the default) it absorbs part of this cut first
    hard = TIGHT | {
        "west.electronics.china_share": 0.7,
        "west.electronics.sub_cover": 0.0,
        "west.electronics.stock_months": 0.5,
        "west.electronics.outbid": 0.0,
        "west.electronics.alpha": 0.0,
        "west.chip_margin": 0.2,
    }
    loss = lambda over: (
        lambda p: (lambda b: np.log(west.simulate(p, sites, grid, {"electronics": 1.0}, base=b)["C"][-1] / b["C"][-1]))(west.simulate(p, sites, grid))
    )(values(table, hard | over))
    plain = loss({})
    assert plain < -0.05
    assert plain < loss({"west.electronics.alpha": 0.5}) < loss({"west.electronics.alpha": 1.0}) <= TOL
    half, full = (loss({"west.electronics.outbid": x, "west.electronics.dc_share": 0.1}) for x in (0.5, 1.0))
    assert plain < half < full and abs(full) <= TOL  # outbid is the share of the lost supply won back from other buyers


def test_west_sites_ups_cells_come_before_grid_storage(setup):
    """A cell cut that leaves enough cells for UPS stops solar-plus-storage, not the sites."""
    cfg, table, grid = setup
    sites = _sites_cfg(cfg)
    p = values(
        table,
        TIGHT
        | {
            "west.battery.china_share": 0.8,
            "west.battery.sub_cover": 0.0,
            "west.battery.outbid": 0.0,
            "west.battery.alpha": 0.0,
            "west.battery.q_site": 0.05,
            "west.src_flex": 0.0,
        },
    )
    base = west.simulate(p, sites, grid)
    cut = west.simulate(p, sites, grid, {"battery": 1.0}, base=base)
    assert cut["src"]["solar_storage"][-1] < 0.9 * base["src"]["solar_storage"][-1]
    assert np.allclose(cut["src"]["grid"], base["src"]["grid"])
    assert "battery" in cut["bind"]


def test_west_sites_replacement_shortage_darkens_running_sites(setup):
    cfg, table, grid = setup
    sites = _sites_cfg(variant_cfg(cfg, "west_upkeep_darken"))  # the rule before debate 23: every replacement has first call
    hard = TIGHT | {
        "west.electronics.china_share": 0.7,
        "west.electronics.sub_cover": 0.0,
        "west.electronics.stock_months": 0.5,
        "west.electronics.outbid": 0.0,
        "west.electronics.alpha": 0.0,
        "west.electronics.supply_ratio0": 1.0,
        "west.electronics.reroute": 0.0,
    }
    p = values(table, hard | {"west.electronics.upkeep": 0.08})
    base = west.simulate(p, sites, grid)
    cut = west.simulate(p, sites, grid, {"electronics": 1.0}, base=base)
    assert base["dark"].max() < 1e-9 and cut["dark"].max() > 0.01
    assert (cut["P_W"] < cut["P_site"] - 1e-6).any()  # running sites, not just new ones, are lost
    none = west.simulate(values(table, hard | {"west.electronics.upkeep": 0.0}), sites, grid, {"electronics": 1.0})
    assert none["dark"].max() == 0.0


def test_west_sites_other_sources_take_over_the_flex_share_of_a_shortfall(setup):
    cfg, table, grid = setup
    sites = _sites_cfg(cfg)
    hard = TIGHT | {
        "west.battery.china_share": 0.8,
        "west.battery.sub_cover": 0.0,
        "west.battery.outbid": 0.0,
        "west.battery.alpha": 0.0,
        "west.battery.stock_months": 1.0,
        "west.src_flex_lag_q": 2,
        "west.catchup": 1.0,
    }
    made_up = []
    for flex in (0.0, 0.5, 1.0):
        p = values(table, hard | {"west.src_flex": flex})
        base = west.simulate(p, sites, grid)
        cut = west.simulate(p, sites, grid, {"battery": 1.0}, base=base)
        lost = base["src"]["solar_storage"][-1] - cut["src"]["solar_storage"][-1]
        made_up.append((cut["src"]["grid"][-1] + cut["src"]["gas"][-1] - base["src"]["grid"][-1] - base["src"]["gas"][-1]) / lost)
        assert cut["P_src"][-1] <= base["P_src"][-1] + TOL
    assert abs(made_up[0]) < 1e-9 and 0.3 < made_up[1] < 0.6 and 0.8 < made_up[2] <= 1.0 + TOL


def test_chips_lever_cuts_non_fab_compute_as_far_as_its_reach(setup):
    cfg, table, grid = _before_phase3(setup)
    cfg = variant_cfg(cfg, "no_sunset")
    d = lambda reach, c=cfg: run_scenarios(values(table, {"scenario.import_reach": reach}), c, grid, ["A3"])["A3"]["d_china"]
    untouched = d(0.5, variant_cfg(cfg, "imports_untouched"))
    assert np.array_equal(d(0.0), untouched)
    assert d(1.0)[-1] < d(0.5)[-1] < untouched[-1]


def test_sunset_ends_the_cuts_and_both_sides_recover(setup):
    cfg, table, grid = setup
    p = values(table, {"scenario.sunset_q": 16})
    on, off = run_scenarios(p, cfg, grid, ["A3-sweeping"])["A3-sweeping"], run_scenarios(p, variant_cfg(cfg, "no_sunset"), grid, ["A3-sweeping"])["A3-sweeping"]
    end = grid.cut_step(p) + grid.steps(16)
    assert np.array_equal(on["d_china"][:end], off["d_china"][:end]) and np.array_equal(on["d_west"][:end], off["d_west"][:end])
    assert on["d_china"][-1] > off["d_china"][-1] + 0.01  # imports, parts and service come back


def test_substitute_text_denies_only_a_share_of_servicing(setup):
    cfg, table, grid = setup
    # hill-climb MT: leak_goods, the rule this test was written for. Under leak_scope class the full cut's service leaks on
    # scenario.cut_effectiveness.service while the substitute text's denial share takes the leak's place, so d(1.0) is not the full cut
    # (an open question: docs/hillclimb/readings/TF.md)
    cfg = variant_cfg(cfg, "leak_goods")
    sub = variant_cfg(variant_cfg(cfg, "no_sunset"), "service_substitute")
    d = lambda x: run_scenarios(values(table, {"scenario.service_denial": x}), sub, grid, ["A2"])["A2"]["d_china"]
    full = run_scenarios(values(table), variant_cfg(cfg, "no_sunset"), grid, ["A2"])["A2"]["d_china"]
    none = run_scenarios(
        values(table),
        variant_cfg(cfg, "no_sunset") | {"model": variant_cfg(cfg, "no_sunset")["model"] | {"service_mode": "none", "repair_mode": "constant"}},
        grid,
        ["A2"],
    )["A2"]["d_china"]
    assert np.array_equal(d(1.0), full) and np.array_equal(d(0.0), none)  # nothing denied: no fade and repair as before the cut
    assert full[-1] < d(0.5)[-1] < none[-1]


def test_west_hardware_layer_lets_retaliation_bind_on_chips(setup):
    cfg, table, grid = setup
    sites = _sites_cfg(cfg)
    # D360: under the rerouting clock (the default) reroute 1 leaves the cut in force while the clock runs, so the identity below
    # (reroute 1 removes the loss) is the instant rule's; under the clock the loss is still smaller than with no rerouting
    clock = sites | {"model": sites["model"] | {"west_hardware": True}}
    hw = clock | {"model": clock["model"] | {"west_reroute": "instant"}}
    hard = TIGHT | {
        f"west.inp.{k}": v
        for k, v in {
            "china_share": 0.8,
            "sub_cover": 0.0,
            "outbid": 0.0,
            "alpha": 0.0,
            "stock_months": 1.0,
            "pre_cut": 0.0,
            "reroute": 0.0,
            "design_out": 0.0,
        }.items()
    }
    p = values(table, hard | {"west.hw.optics.essential": 1.0})
    assert cfg["model"]["west_hardware"] and "inp" not in west.simulate(p, sites, grid)["X"]
    base = west.simulate(p, hw, grid)
    assert np.array_equal(west.simulate(p, hw, grid, {"inp": 0.0}, base=base)["C"], base["C"])
    cut = west.simulate(p, hw, grid, {"inp": 1.0}, base=base)
    assert cut["C"][-1] < 0.9 * base["C"][-1] and cut["B_W"][-1] <= 1e-9  # chip-bound: no hardware waiting for power
    assert np.array_equal(cut["P_W"], base["P_W"])  # power and sites are untouched


def test_west_hardware_softeners_each_reduce_the_loss(setup):
    cfg, table, grid = setup
    sites = _sites_cfg(cfg)
    # D360: under the rerouting clock (the default) reroute 1 leaves the cut in force while the clock runs, so the identity below
    # (reroute 1 removes the loss) is the instant rule's; under the clock the loss is still smaller than with no rerouting
    clock = sites | {"model": sites["model"] | {"west_hardware": True}}
    hw = clock | {"model": clock["model"] | {"west_reroute": "instant"}}
    hard = (
        TIGHT
        | {
            f"west.inp.{k}": v
            for k, v in {
                "china_share": 0.8,
                "sub_cover": 0.0,
                "outbid": 0.0,
                "alpha": 0.0,
                "stock_months": 1.0,
                "pre_cut": 0.0,
                "reroute": 0.0,
                "design_out": 0.0,
            }.items()
        }
        | {"west.hw.optics.essential": 1.0}
    )

    def loss(over, c=hw):
        p = values(table, hard | over)
        base = west.simulate(p, c, grid)
        return np.log(west.simulate(p, c, grid, {"inp": 1.0}, base=base)["C"][-1] / base["C"][-1])

    plain = loss({})
    for over in ({"west.inp.pre_cut": 0.5}, {"west.inp.reroute": 0.5}, {"west.inp.design_out": 0.5}, {"west.hw.optics.essential": 0.5}):
        assert plain < loss(over) <= TOL, over
    assert abs(loss({"west.inp.reroute": 1.0})) < 1e-12 and abs(loss({"west.hw.optics.essential": 0.0})) < 1e-12
    assert loss({}, clock) < loss({"west.inp.reroute": 1.0}, clock) <= TOL


def test_common_factor_moves_softeners_together_and_keeps_their_ranges(setup):
    cfg, table, grid = setup
    from model.core import common_groups, ranged

    common, r = cfg["stochastic"]["common"], ranged(table)
    members = common_groups(table, common)
    assert members["litho.service_loss"] == ("china_soften", -1) and members["west.inp.alpha"] == ("west_adjust", 1)
    assert members["west.inp.design_lag_q"] == ("west_adjust", -1)
    assert not any(k.endswith((".reroute", ".outbid", ".pre_cut")) for k in members)  # China's enforcement, contracts, a measured fact: on their own
    assert "scenario.cut_effectiveness" not in members and "scenario.import_reach" not in members  # leakage is drawn on its own
    assert not any(k.startswith("west.") for k, (g, _) in members.items() if g == "china_soften")
    names, free = sample(table, 400, seed=3)
    for corr in (0.0, 1.0):
        fixed = table.copy()
        # a group whose copula rows the table lacks (chip_split until its rows are derived) has no members and is skipped
        fixed.loc[[g["corr"] for g in common.values() if g["corr"] in fixed.index], ["value_low", "value_central", "value_high"]] = ["", str(corr), ""]
        n2, X = sample(fixed, 400, seed=3, common=common)
        col = lambda k: X[:, n2.index(k)]
        assert all(r[k][0] - TOL <= col(k).min() and col(k).max() <= r[k][2] + TOL for k in n2)
        if corr == 0.0:  # independent draws are untouched
            assert np.allclose(X, free[:, [names.index(k) for k in n2]], atol=1e-9)
        else:  # all at the factor's quantile, in the softening direction
            q = lambda k: (col(k) - r[k][0]) / (r[k][2] - r[k][0])
            f = q("sample.china_soften.factor")
            assert np.allclose(q("litho.light_src.alpha"), f, atol=1e-6) and np.allclose(q("etch.service_loss"), 1 - f, atol=1e-6)
            assert not np.allclose(col("conv.rho"), col("conv.rho")[0])
            a = q("sample.west_adjust.factor")  # the West's adjustment moves as one
            assert np.allclose(q("west.inp.alpha"), a, atol=1e-6) and np.allclose(q("west.inp.resp_lag_q"), 1 - a, atol=1e-6)
            for k in ("west.inp.reroute", "west.inp.outbid", "west.gallium.pre_cut"):  # and nothing else on the West side moves with it
                assert abs(np.corrcoef(q(k), a)[0, 1]) < 0.15 and np.array_equal(col(k), free[:, names.index(k)])
    names, X = sample(table, 400, seed=3, common=common)  # unrelated parameters keep their draws
    assert np.array_equal(X[:, names.index("conv.rho")], free[:, names.index("conv.rho")])
    # A factor fixed by an override is used at its value (it was read as 0.5 whatever the value).
    fixed = table.copy()
    for row, value in (("sample.china_soften.factor", 0.9), ("sample.china_soften.corr", 1.0)):
        fixed.loc[row, ["value_low", "value_central", "value_high"]] = ["", str(value), ""]
    n3, X = sample(fixed, 50, seed=3, common=common)
    q = lambda k: (X[:, n3.index(k)] - r[k][0]) / (r[k][2] - r[k][0])
    assert np.allclose(q("litho.light_src.alpha"), 0.9, atol=1e-6) and np.allclose(q("etch.service_loss"), 0.1, atol=1e-6)


def test_scarce_life_softens_a_cut_and_never_passes_the_baseline_or_the_fixed_life(setup, draws):
    """Old chips fill part of the gap a cut leaves: between the fixed-life result and the baseline, in every draw."""
    cfg, table, grid = setup
    cfg, keep = variant_cfg(cfg, "fixed_life"), variant_cfg(cfg, "scarce_life_both")
    cuts = cfg["scenarios"]["allied"]
    softened = 0
    for i, p in enumerate(draws):
        base = china.simulate(p, cfg, grid)
        assert np.array_equal(china.simulate(p, keep, grid)["C"], base["C"])  # same baseline
        assert np.array_equal(china.simulate(p, keep, grid, {"US": 0.0}, base=base)["C"], base["C"])  # zero cut
        runs = {m: {a: china.simulate(p, c, grid, cuts[a], base=base) for a in ("A1", "A2", "A3")} for m, c in (("fixed", cfg), ("kept", keep))}
        fixed, kept = ({a: r["C"] for a, r in runs[m].items()} for m in ("fixed", "kept"))
        for a in fixed:
            assert np.all(kept[a] >= fixed[a]) and np.all(kept[a] <= np.maximum(base["C"], fixed[a])), (i, a)
        softened += kept["A3"][-1] > fixed["A3"][-1] * (1 + 1e-6)
        # keeping old chips adds no case of a larger cut leaving a larger chip stock than a smaller one (compute can still
        # cross when power binds, because a deeper cut on other chains leaves litho less stretched and chips more efficient)
        worse = lambda m: max((runs[m]["A2"]["N_Z"] - runs[m]["A1"]["N_Z"]).max(), (runs[m]["A3"]["N_Z"] - runs[m]["A2"]["N_Z"]).max())
        assert worse("kept") <= max(worse("fixed"), 0.0) + 1e-9 * base["C"].max(), i
        none = china.simulate({**p, "conv.keep_share": 0.0}, keep, grid, cuts["A3"], base=base)["C"]
        short = china.simulate({**p, "conv.life_max_q": 1.0}, keep, grid, cuts["A3"], base=base)["C"]
        assert np.array_equal(none, fixed["A3"]) and np.array_equal(short, fixed["A3"])  # nested
    assert softened > 0


def test_scarce_life_west_keeps_hardware_only_when_short_of_hardware(setup, draws):
    cfg, table, grid = setup
    table = _old_gate(table)
    cfg = variant_cfg(variant_cfg(cfg, "fixed_life"), "west_supply_own_net")
    # FIX-053 (hill-climb FX3; AR2 M6): under own_net nothing floors a site input short at baseline (draw 22's
    # west.nd_magnet.supply_own, 0.81, makes magnets short), and before the fix scarce_life both kept up to 0.14% more compute than
    # the baseline there (block SO had pinned this test to nd_magnet_supply_common). The draws below run under the default
    # west_supply and under own_net, nd_magnet's supply at the default.
    on_default = variant_cfg(setup[0], "fixed_life")
    # west.hw_keep_share is also the postponable share of electronics refresh (west_upkeep: defer); darken keeps this test to the hardware layers.
    hw = variant_cfg(cfg, "west_upkeep_darken")
    hw = hw | {"model": hw["model"] | {"sunset": False}}
    keep = hw | {"model": hw["model"] | {"scarce_life": "both"}}
    hard = TIGHT | {
        f"west.inp.{k}": v
        for k, v in {
            "china_share": 0.8,
            "sub_cover": 0.0,
            "outbid": 0.0,
            "alpha": 0.0,
            "stock_months": 1.0,
            "pre_cut": 0.0,
            "reroute": 0.0,
            "design_out": 0.0,
        }.items()
    }
    p = values(table, hard | {"west.hw.optics.essential": 1.0, "west.hw_life_q": 16, "west.hw_keep_share": 1.0})
    base = west.simulate(p, hw, grid)
    assert np.array_equal(west.simulate(p, keep, grid)["C"], base["C"])
    assert np.array_equal(west.simulate(p, keep, grid, {"inp": 0.0}, base=base)["C"], base["C"])
    fixed, kept = (west.simulate(p, c, grid, {"inp": 1.0}, base=base)["C"] for c in (hw, keep))
    assert np.all(kept >= fixed) and np.all(kept <= base["C"] * (1 + 1e-12)) and kept[-1] > 1.02 * fixed[-1]  # short of optics
    power = {"transformer": 1.0, "goes": 1.0, "battery": 1.0}  # short of power: nothing to run old hardware on
    assert np.array_equal(west.simulate(p, keep, grid, power, base=base)["C"], west.simulate(p, hw, grid, power, base=base)["C"])
    sweeping = cfg["scenarios"]["retaliation"]["sweeping"]
    # The bound below holds by construction of FIX-053's cap (AR3 M10), so the loop also runs each draw with the cap lifted (a
    # baseline whose compute is infinite, read only by the cap; its per-layer hardware still bounds each layer's gap) and
    # requires the bound to fail there for some case: without the cap the test catches the excess. Since D-HC-27 none of the 40
    # draws has magnets short at baseline (draw 22's west.nd_magnet.supply_own is 0.87, not 0.81), so the 40 alone no longer
    # exercise the cap; the extra case is draw 22 with SO's 0.81 under own_net (uncapped: 0.11% above the bound; capped: 0).
    uncapped = 0
    short = draws[22] | {"west.nd_magnet.supply_own": 0.81}
    for name, c0, qs in (("own_net", cfg, draws + [short]), ("default", on_default, draws)):
        both = variant_cfg(c0, "scarce_life_both")
        for i, q in enumerate(qs):
            base = west.simulate(q, c0, grid)
            fixed = west.simulate(q, c0, grid, sweeping, base=base)
            kept = west.simulate(q, both, grid, sweeping, base=base)
            assert np.all(kept["C"] >= fixed["C"]) and np.all(kept["C"] <= np.maximum(base["C"], fixed["C"])), (name, i)
            cap = np.maximum(base["C"] / q["west.eta_W"], np.max([fixed["hw"][k] for k in fixed["hw"]], axis=0)) * (1 + 1e-12)
            assert all(np.all(kept["hw"][k] <= cap) for k in kept["hw"]), (name, i)  # the per-layer diagnostic too
            free = west.simulate(q, both, grid, sweeping, base={**base, "C": np.full_like(base["C"], np.inf)})["C"]
            uncapped += bool(np.any(free > np.maximum(base["C"], fixed["C"]) * (1 + 1e-12)))
    assert uncapped > 0


def test_baseline_growth_leaves_zero_cut_at_baseline_and_no_cut_above_it(setup):
    cfg, table, grid = setup
    names, draws = sample(table, 4, 3)
    for spec in ("default", "growth_hbm_only", "growth_chip"):
        on = variant_cfg(cfg, spec)
        for p in [values(table)] + [values(table, dict(zip(names, x))) for x in draws]:
            base = china.simulate(p, on, grid)
            zero = china.simulate(p, on, grid, {lever: 0.0 for lever in ("US", "NL", "JP", "CHIPS")}, base=base)
            assert np.array_equal(zero["C"], base["C"])
            for c_a in on["scenarios"]["allied"].values():
                assert np.all(china.simulate(p, on, grid, c_a, base=base)["C"] <= base["C"] * (1 + TOL))


def test_baseline_growth_speeds_output_and_frees_the_hbm_chain(setup):
    cfg, table, grid = setup
    cfg = variant_cfg(cfg, "no_growth")
    p = values(table)  # central: HBM is the weakest chain at t=0
    off, on = china.simulate(p, cfg, grid), china.simulate(p, variant_cfg(cfg, "growth_both"), grid)
    chain = lambda r, t: cfg["china"]["groups"][r["bind"][t]]["chain"]
    assert chain(off, 0) == chain(on, 0) == chain(off, 20) == "hbm" and chain(on, 20) == "logic"
    assert on["made"][0] == off["made"][0] and on["made"][20] > 3 * off["made"][20]
    # Rates of zero change nothing: under hbm_import_flat (the rule this was written for), where the HBM groups import at M0_rel x
    # lithography's pace with growth or without. Under buildout (block HIP, default; FX15) their imports are the drawn path's additions,
    # so a zero rate is no additions, which is the rule before with no imports (M0_rel 0); without growth they keep the flat pace.
    chip = variant_cfg(cfg, "growth_chip")
    zero = values(table, {"conv.chip_growth_q": 0.0, "hbm.growth_q": 0.0})
    flat = china.simulate(zero, variant_cfg(variant_cfg(cfg, "growth_both"), "hbm_import_flat"), grid)
    assert np.array_equal(flat["C"], off["C"])
    hbm = [g for g, gc in cfg["china"]["groups"].items() if gc["chain"] == "hbm"]
    built = china.simulate(zero, variant_cfg(cfg, "growth_both"), grid)
    still = china.simulate(values(table, {f"{g}.M0_rel": 0.0 for g in hbm}), cfg, grid)
    assert np.array_equal(built["C"], still["C"]) and all(np.all(built["N"][g]["W"] == built["N"][g]["W"][0]) for g in hbm)
    # Faster growth of compute per chip makes the stock younger, so the same tool cut bites sooner.
    cut = lambda q: run_scenarios(values(table, {"conv.chip_growth_q": q}), chip | {"model": chip["model"] | {"chip_imports": False}}, grid, ["A2"])["A2"][
        "d_china"
    ][8]
    assert cut(0.15) < cut(0.0) < 0


def test_west_supply_variants_zero_cut_is_the_baseline_and_retaliation_never_helps(setup, draws):
    cfg, table, grid = setup
    sweeping = cfg["scenarios"]["retaliation"]["sweeping"]
    for spec in ("west_supply_common", "west_supply_own", "west_supply_own_net", "west_no_outbid_short", "west_grid_gas_inputs"):
        sites = _sites_cfg(variant_cfg(cfg, spec))
        for i, p in enumerate(draws):
            base = west.simulate(p, sites, grid)
            assert np.array_equal(west.simulate(p, sites, grid, {j: 0.0 for j in sweeping}, base=base)["C"], base["C"])
            cut = west.simulate(p, sites, grid, sweeping, base=base)["C"]  # same known limit as the default (see above)
            assert np.all(cut <= base["C"] * 1.06) and cut.sum() <= base["C"].sum() * 1.005, (spec, i)


def test_west_supply_own_ratios_gate_reading_and_source_inputs(setup):
    cfg, table, grid = setup
    sites = _sites_cfg(variant_cfg(cfg, "west_supply_common"))
    flag = lambda **kw: sites | {"model": sites["model"] | kw}
    ample = {"west.goes.supply_own": 1.5, "west.electronics.supply_own": 1.5, "west.site_gate_ratio": 0.8}  # sites limit compute; only transformers are short
    # D-HC-68: the default v4 channels power2 and ai_board add inputs with their own supply_own rows (some below 1); "only transformers
    # are short" therefore sets every other v4 input's own supply (and its .v4 twin where one exists) ample too
    v4in = [j for j in v4_cfg(sites)["west"]["sites"]["in_gate"] if j != "transformer"]
    ample |= {f"west.{j}.supply_own{s}": 1.5 for j in v4in for s in ("", ".v4") if f"west.{j}.supply_own{s}" in table.index}
    run = lambda c, tr: west.simulate(values(table, ample | {"west.transformer.supply_own": tr}), c, grid)["C"]
    # own: the transformer's own ratio replaces slack x supply_ratio0 (the default ignores it), and a ratio below 1 slows the baseline.
    assert np.array_equal(run(sites, 0.65), run(sites, 1.0))
    assert run(flag(west_supply="own"), 0.65)[8] < 0.95 * run(flag(west_supply="own"), 1.0)[8]  # eases later: supply grows faster than the gate
    # own_net: the shortage is already in the gate, so the baseline is the one with a ratio of exactly 1.
    assert np.array_equal(run(flag(west_supply="own_net"), 0.65), run(flag(west_supply="own"), 1.0))
    # Grid power that needs cells: a cell cut holds up at most the dependent share of new grid power, and gas only through yttrium.
    hard = {
        "west.battery.china_share": 0.8,
        "west.battery.sub_cover": 0.0,
        "west.battery.outbid": 0.0,
        "west.battery.alpha": 0.0,
        "west.battery.supply_own": 1.0,
        "west.battery.spare_china": 1.0,
        "west.src_flex": 0.0,
        "west.src.grid.input_dep": 0.5,
    }
    p = values(table, hard)
    for c, touched in ((flag(west_supply="own"), False), (flag(west_supply="own", west_grid_inputs=True), True)):
        base = west.simulate(p, c, grid)
        cut = west.simulate(p, c, grid, {"battery": 1.0}, base=base)
        added = (cut["src"]["grid"][-1] - cut["src"]["grid"][0]) / (base["src"]["grid"][-1] - base["src"]["grid"][0])
        assert (0.5 - TOL <= added < 0.95) if touched else added == 1.0
        assert np.array_equal(cut["src"]["gas"], base["src"]["gas"])
    y = {
        f"west.yttrium.{k}": v
        for k, v in {
            "supply_ratio0": 1.0,
            "sub_cover": 0.0,
            "outbid": 0.0,
            "alpha": 0.0,
            "pre_cut": 0.0,
            "reroute": 0.0,
            "design_out": 0.0,
            "stock_months": 3.0,
        }.items()
    } | {"west.supply_slack": 1.0, "west.src_flex": 0.0}
    # D-HC-66 (D284): the default v4 channel yttrium turns west_gas_inputs on and reads yttrium's outbid and pre_cut from their .v4
    # twins, so the case without gas inputs is the rule before (west_v4 []) and the hard case sets the twins to the same values
    y |= {f"west.yttrium.{k}.v4": y[f"west.yttrium.{k}"] for k in ("outbid", "pre_cut")}
    for c, touched in ((flag(west_v4=[]), False), (flag(west_gas_inputs=True), True)):
        base = west.simulate(values(table, y), c, grid)
        cut = west.simulate(values(table, y), c, grid, {"yttrium": 1.0}, base=base)
        assert (cut["src"]["gas"][-1] < 0.98 * base["src"]["gas"][-1]) == touched and np.all(cut["C"] <= base["C"] + TOL)


def test_west_supply_own_gate_never_lets_an_in_gate_input_bind_the_baseline(setup, draws):
    """own_net nets the scarcest in-gate input to 1.0 x demand at t=0 only: where its supply then grows more slowly than the
    build-out it slows the baseline a second time. own_gate holds the reading at every date."""
    cfg, table, grid = setup
    cfg = variant_cfg(cfg, "west_floor_in_gate")  # the in-gate inputs on their own: the floor for the unsourced inputs has its own test
    # D-HC-66 (D284): the default v4 channel optics adds optics_module and optics_parts to in_gate inside the West block (core.v4_cfg),
    # optics_module reading its supply_own from the .v4 twin (core.v4_rows): the in-gate list is the merged one, and "ample" sets the twin
    gate, sweeping, in_gate = cfg, cfg["scenarios"]["retaliation"]["sweeping"], v4_cfg(cfg)["west"]["sites"]["in_gate"]
    cfg = variant_cfg(cfg, "west_supply_own_net")
    slowed = 0
    for i, p in enumerate(draws):
        ample = p | {f"west.{j}.supply_own{s}": 50.0 for j in in_gate for s in ("", ".v4") if not s or f"west.{j}.supply_own.v4" in p}
        free, net, base = west.simulate(ample, cfg, grid), west.simulate(p, cfg, grid), west.simulate(p, gate, grid)
        assert np.array_equal(base["C"], free["C"]) and not set(base["bind"]) & set(in_gate), i  # the baseline with those inputs unconstrained
        assert np.array_equal(west.simulate(ample, gate, grid)["C"], free["C"]), i  # own supply above demand: own_net exactly
        slowed += net["C"][-1] < 0.99 * free["C"][-1]
        assert np.array_equal(west.simulate(p, gate, grid, {j: 0.0 for j in sweeping}, base=base)["C"], base["C"]), i
        cut = west.simulate(p, gate, grid, sweeping, base=base)
        assert np.array_equal(cut["C"], west.simulate(p, gate, grid, sweeping)["C"]), i  # the floor is the baseline's, with or without `base`
        assert all(np.array_equal(cut["need"][j], base["need"][j]) for j in in_gate), i  # a scenario cannot move it
        assert np.all(cut["C"] <= base["C"] * 1.06) and cut["C"].sum() <= base["C"].sum() * 1.005, i  # the banked-stock limit (west.py docstring)
    # the fault under own_net, on the same draws: how many of the 40 depends on the parameter table (5 before C.1 raised west.gate0's
    # low from 0.03 to 0.08, 3 after it; 27 of 200 draws), so the test asks that it shows, not how often
    assert slowed >= 1


def test_west_supply_own_gate_cut_takes_the_chinese_share_of_what_the_baseline_orders(setup):
    cfg, table, grid = setup
    cfg = variant_cfg(
        variant_cfg(cfg, "west_no_soften_cap"), "west_floor_in_gate"
    )  # the rule on its own: the time cap would also hold back spare and outbidding; under own_gate the floor would also cover the unsourced inputs, which own_net leaves to bind
    sites = _sites_cfg(variant_cfg(variant_cfg(cfg, "west_supply_own_net"), "west_upkeep_darken"))  # no refresh to postpone: the cut falls on new sites
    net, gate = sites, sites | {"model": sites["model"] | {"west_supply": "own_gate"}}
    # Electronics alone short, its supply growing more slowly than the build-out, nothing to soften a cut.
    hard = {
        f"west.electronics.{k}": v
        for k, v in {
            "china_share": 0.5,
            "sub_cover": 0.0,
            "stock_months": 0.5,
            "alpha": 0.0,
            "outbid": 0.0,
            "reroute": 0.0,
            "spare_china": 0.0,
            "supply_own": 0.7,
            "supply_growth": 0.02,
        }.items()
    } | {"west.transformer.supply_own": 3.0, "west.goes.supply_own": 3.0, "west.gate_growth": 0.06, "west.site_gate_ratio": 0.8, "west.battery.site_alt": 0.0}
    # D-HC-68 (gate fix): "electronics alone short" also needs the default v4 channels' other in-gate inputs (power2's site and gas
    # inputs, optics, ai_board) ample, as transformers and GOES are (their own supply rows, and the .v4 twin where one exists)
    v4in = [j for j in v4_cfg(gate)["west"]["sites"]["in_gate"] if j not in ("electronics", "transformer", "goes")]
    hard |= {f"west.{j}.supply_own{s}": 3.0 for j in v4in for s in ("", ".v4") if f"west.{j}.supply_own{s}" in table.index}

    def run(c, size, **over):
        p = values(table, hard | over)
        b = west.simulate(p, c, grid)
        return b, west.simulate(p, c, grid, {"electronics": size}, base=b)

    (b_net, _), (b_gate, full), (_, half) = run(net, 1.0), run(gate, 1.0), run(gate, 0.5)
    assert b_net["C"][-1] < 0.9 * b_gate["C"][-1]  # own_net: electronics hold the baseline back after t=0
    ample = {"west.electronics.supply_own": 3.0, "west.electronics.supply_growth": 0.07}
    b, cut = run(gate, 1.0, **ample)
    assert np.array_equal(b_gate["C"], b["C"])
    assert full["C"][-1] < half["C"][-1] < 0.95 * b_gate["C"][-1]  # no spare: the Chinese share of each quarter's order is lost
    # Supply above the build-out is spare as under own_net, and here none of it is Chinese: the cut is absorbed.
    assert np.array_equal(cut["C"], b["C"]) and np.array_equal(cut["C"], run(net, 1.0, **ample)[1]["C"])
    # InP: use per unit rises (q_growth). own_net counts the rise as spare capacity (Chinese to spare_china_share, here 0), so
    # the cut takes the Chinese share of the t=0 need only. own_gate takes it of the whole order.
    hw = lambda c: c | {"model": c["model"] | {"west_hardware": True}}
    inp = (
        TIGHT
        | {
            f"west.inp.{k}": v
            for k, v in {
                "china_share": 0.8,
                "sub_cover": 0.0,
                "outbid": 0.0,
                "alpha": 0.0,
                "stock_months": 1.0,
                "pre_cut": 0.0,
                "reroute": 0.0,
                "design_out": 0.0,
                "supply_own": 1.0,
                "supply_growth": 0.05,
                "q_growth": 0.05,
            }.items()
        }
        | {"west.hw.optics.essential": 1.0, "west.spare_china_share": 0.0, "west.gate_growth": 0.0}
    )
    loss = {}
    for name, c in (("net", hw(net)), ("gate", hw(gate))):
        p = values(table, inp)
        b = west.simulate(p, c, grid)
        loss[name] = np.log(west.simulate(p, c, grid, {"inp": 1.0}, base=b)["C"][-1] / b["C"][-1])
    assert loss["gate"] < loss["net"] - 0.05


def test_west_outbid_spare_only_applies_to_inputs_short_at_baseline(setup):
    cfg, table, grid = setup
    table = _old_gate(table)
    net = _sites_cfg(variant_cfg(variant_cfg(cfg, "west_outbid_market"), "west_supply_own_net"))
    assert net["model"]["west_supply"] == "own_net"
    strict = net | {"model": net["model"] | {"west_outbid": "spare_only"}}
    hard = {
        f"west.electronics.{k}": v
        for k, v in {"china_share": 0.7, "sub_cover": 0.0, "stock_months": 0.5, "alpha": 0.0, "outbid": 0.5, "dc_share": 0.1, "spare_china": 1.0}.items()
    } | {"west.transformer.supply_own": 1.05, "west.goes.supply_own": 1.5}
    loss = lambda c, ratio: (
        lambda p: (lambda b: np.log(west.simulate(p, c, grid, {"electronics": 1.0}, base=b)["C"][-1] / b["C"][-1]))(west.simulate(p, c, grid))
    )(values(table, hard | {"west.electronics.supply_own": ratio}))
    assert loss(net, 0.7) == 0.0 and loss(strict, 0.7) < -0.05  # short at baseline: other buyers' supply is not there to take
    assert loss(strict, 1.0) == 0.0  # not short: outbidding as before


def test_west_outbid_form_cut_covers_at_most_its_share_of_a_cut(setup):
    cfg, table, grid = setup
    cfg = variant_cfg(cfg, "west_no_soften_cap")  # outbidding in full from the first quarter, as before the time cap
    net = _sites_cfg(variant_cfg(variant_cfg(cfg, "west_outbid_market"), "west_upkeep_darken"))  # outbidding alone, no refresh to postpone
    flag = lambda **kw: net | {"model": net["model"] | kw}
    hard = {
        f"west.electronics.{k}": v
        for k, v in {
            "china_share": 0.7,
            "sub_cover": 0.0,
            "stock_months": 0.5,
            "alpha": 0.0,
            "dc_share": 0.1,
            "reroute": 0.0,
            "spare_china": 1.0,
            "supply_own": 0.7,
        }.items()
    } | {"west.transformer.supply_own": 1.05, "west.goes.supply_own": 1.5}

    def loss(c, outbid, size=1.0, k=-1, **over):
        p = values(table, hard | {"west.electronics.outbid": outbid} | over)
        b = west.simulate(p, c, grid)
        return np.log(west.simulate(p, c, grid, {"electronics": size}, base=b)["C"][k] / b["C"][k])

    cut = flag(west_outbid_form="cut")
    assert loss(net, 0.5) == 0.0  # market: 0.5 x 9 times their own supply replaces any cut
    assert loss(cut, 0.0) == loss(net, 0.0) < loss(cut, 0.5) < loss(cut, 1.0) == 0.0  # cut: only outbid = 1 replaces it all
    assert loss(cut, 0.5) <= loss(cut, 0.5, size=0.5) < 0.0 and loss(cut, 0.5, size=0.0) == 0.0  # a larger cut loses no less
    assert loss(flag(west_outbid_form="cut_if_short"), 0.5) == loss(cut, 0.5)  # short at baseline: the cut form
    assert loss(flag(west_outbid_form="cut_if_short"), 0.5, **{"west.electronics.supply_own": 1.0}) == 0.0  # not short: the market form
    # west_outbid_lag: nothing is taken from other buyers before west.outbid_lag_q; a lag of 0 changes nothing.
    k = grid.cut_step(values(table)) + 3
    lag = flag(west_outbid_lag=True)
    assert loss(lag, 0.5, k=k, **{"west.outbid_lag_q": 0.0}) == loss(net, 0.5, k=k) == 0.0
    assert loss(lag, 0.5, k=k, **{"west.outbid_lag_q": 8.0}) == loss(net, 0.0, k=k) < -0.01


def test_west_idle_stock_banked_passes_the_baseline_and_resold_does_not(setup):
    """Magnets are short at baseline and no cut reaches them; a cut on electrical steel holds sites up for a while."""
    cfg, table, grid = setup
    table = _old_gate(table)
    assert cfg["model"]["west_idle_stock"] == "banked"
    cfg = variant_cfg(
        variant_cfg(cfg, "west_supply_own_net"), "west_no_soften_cap"
    )  # the case below was built on own_net (steel short after t=0) and no time cap
    flag = lambda mode: cfg | {"model": cfg["model"] | {"west_hardware": False, "west_idle_stock": mode}}
    p = values(
        table,
        {
            "west.supply_slack": 1.0,
            "west.dy_magnet.supply_ratio0": 0.7,
            "west.dy_magnet.upkeep": 0.05,
            "west.goes.china_share": 0.5,
            "west.goes.sub_cover": 0.0,
            "west.goes.outbid": 0.0,
            "west.goes.alpha": 0.0,
            "west.goes.stock_months": 1.0,
            "west.goes.reroute": 0.0,
        },
    )
    run = {}
    for mode in ("banked", "resold"):
        base = west.simulate(p, flag(mode), grid)
        run[mode] = west.simulate(p, flag(mode), grid, {"goes": 1.0}, base=base)
        assert base["bind"][-1] == "dy_magnet" and run[mode]["C"][5] < 0.99 * base["C"][5]
    # banked: the magnets the delayed sites did not use, and the replacements they did not need, build more sites later.
    assert run["banked"]["C"][-1] > base["C"][-1] * 1.0001 and run["banked"]["C"].sum() < base["C"].sum()
    assert np.any(run["banked"]["X"]["dy_magnet"] > base["X"]["dy_magnet"] + TOL)
    # resold: no more stock than the baseline at any date; sites close in on the baseline from below and never pass it.
    assert all(np.all(run["resold"]["X"][j] <= base["X"][j]) for j in base["X"])
    gap = base["C"][5:] - run["resold"]["C"][5:]
    assert np.all(gap > 0) and np.all(np.diff(gap / base["C"][5:]) < 0)


def test_west_idle_stock_resold_never_passes_the_baseline_and_is_monotone_in_the_cut(setup, draws):
    cfg, table, grid = setup
    sweeping = cfg["scenarios"]["retaliation"]["sweeping"]
    resold = lambda c: c | {"model": c["model"] | {"west_idle_stock": "resold"}}
    for hardware, c in ((False, resold(_sites_cfg(cfg))), (True, resold(cfg))):  # the second is the default with its sunset
        for i, p in enumerate(draws):
            base = west.simulate(p, c, grid)
            prev = west.simulate(p, c, grid, {j: 0.0 for j in sweeping}, base=base)
            assert np.array_equal(prev["C"], base["C"])
            for level in (0.25, 0.5, 0.75, 1.0):
                cut = west.simulate(p, c, grid, {j: v * level for j, v in sweeping.items()}, base=base)
                assert all(np.all(cut["X"][j] <= base["X"][j]) for j in base["X"]), (hardware, i, level)
                # Sites and power never pass the baseline. Since the time cap they fall with the cut only to within 1%: a deeper
                # cut can leave more power than a shallower one for a few quarters, never more in total. Two routes, both seen in
                # these draws: src_flex hands more of a short source's plan to the other sources, which build it at once (0.3%);
                # and a deeper cut held up by one input (magnets) keeps the baseline's stock of another (cells) that the shallower
                # cut has used up, so it catches up faster when the cap ends (0.9%). In the ensemble's 1,000 draws: at most 0.2%
                # (0.03% without the cap). Hardware built later retires later, so with the hardware layer a larger cut can still
                # leave a slightly larger fleet late in the run (at most 0.9% in the ensemble's 1,000 draws).
                assert np.all(cut["P_W"] <= base["P_W"] * (1 + TOL)) and np.all(cut["P_W"] <= prev["P_W"] * 1.01), (hardware, i, level)
                assert np.all(cut["C"] <= prev["C"] * (1.02 if hardware else 1.01)), (hardware, i, level)
                assert cut["C"].sum() <= prev["C"].sum() * (1 + TOL), (hardware, i, level)
                prev = cut


def test_west_idle_stock_deferred_keeps_held_stock_and_takes_no_more(setup, draws):
    cfg, table, grid = setup
    table = _old_gate(table)
    cfg = variant_cfg(cfg, "west_supply_own_net")  # as above
    sweeping = cfg["scenarios"]["retaliation"]["sweeping"]
    mode = lambda m: cfg | {"model": cfg["model"] | {"west_idle_stock": m}}
    for i, p in enumerate(draws):
        base = west.simulate(p, mode("deferred"), grid)
        assert np.array_equal(west.simulate(p, mode("deferred"), grid, {j: 0.0 for j in sweeping}, base=base)["C"], base["C"])
        cut = {m: west.simulate(p, mode(m), grid, sweeping, base=base) for m in ("banked", "deferred", "resold")}
        for j, x in cut["deferred"]["X"].items():  # a stock rises only as far as the baseline's; what is held is not taken away
            assert np.all(x[1:] <= np.maximum(x[:-1], base["X"][j][1:]) + TOL), (i, j)
    # The magnet case of the test above: the magnets held at the cut date are kept, and they are enough to pass the baseline.
    flag = lambda m: cfg | {"model": cfg["model"] | {"west_hardware": False, "west_idle_stock": m}}
    p = values(
        table,
        {
            "west.supply_slack": 1.0,
            "west.dy_magnet.supply_ratio0": 0.7,
            "west.dy_magnet.upkeep": 0.05,
            "west.goes.china_share": 0.5,
            "west.goes.sub_cover": 0.0,
            "west.goes.outbid": 0.0,
            "west.goes.alpha": 0.0,
            "west.goes.stock_months": 1.0,
            "west.goes.reroute": 0.0,
        },
    )
    base = west.simulate(p, flag("banked"), grid)
    end = {m: west.simulate(p, flag(m), grid, {"goes": 1.0}, base=base)["C"][-1] for m in ("banked", "deferred", "resold")}
    assert end["resold"] < base["C"][-1] < end["deferred"] <= end["banked"]


def test_young_starting_stock_keeps_the_total_retires_later_and_is_nested(setup, draws):
    """stock_age young: the same stock, most of it recent, so less of it retires early. Growth 0 is the even spread."""
    cfg, table, grid = setup
    young = variant_cfg(cfg, "stock_young")
    p = values(table, {"conv.rho": 0.05, "conv.N_Z0_quarters": 30, "conv.stock_growth_q": 0.15})  # 20-quarter life, full age range
    even, skew = china.simulate(p, cfg, grid), china.simulate(p, young, grid)
    assert np.isclose(skew["N_Z"][0], even["N_Z"][0])
    assert np.all(skew["N_Z"][1:20] > even["N_Z"][1:20]) and np.allclose(skew["N_Z"][21:], even["N_Z"][21:])  # same once it is all gone
    cuts = cfg["scenarios"]["allied"]
    # block DR: under demand_response on a draw Beijing switches to the fill state can end a little above its baseline (the switch is
    # discrete, bounded by the US cap; tests/test_demand_response.py), so the never-above check reads the rule before
    young = variant_cfg(young, "demand_response_off")
    for i, q in enumerate(draws):
        base = china.simulate(q, young, grid)
        assert np.array_equal(china.simulate(q, young, grid, {"US": 0.0}, base=base)["C"], base["C"])  # zero cut
        for a in ("A2", "A3"):
            assert np.all(china.simulate(q, young, grid, cuts[a], base=base)["C"] <= base["C"]), (i, a)
        flat = {**q, "conv.stock_growth_q": 0.0}
        assert np.array_equal(china.simulate(flat, young, grid)["C"], china.simulate(flat, cfg, grid)["C"])  # nested


def test_old_chip_power_cost_keeps_fewer_only_where_power_is_short_and_is_nested(setup, draws):
    """old_power cost: kept chips need more power, so they never add more than at par, and less where power is tight."""
    cfg, table, grid = _before_phase2(setup)
    cost, fixed = variant_cfg(cfg, "old_power_cost"), variant_cfg(cfg, "fixed_life")
    cuts = cfg["scenarios"]["allied"]
    lower = 0
    for i, q in enumerate(draws):
        q = {
            **q,
            "conv.P_Z_margin": q["conv.P_Z_margin"] - 0.4 * (i % 2),
        }  # some draws short of power (the row's low end is 0 since phase 2; the fixture's draws moved with the phase-3 rows)
        base = china.simulate(q, cfg, grid)
        assert np.array_equal(china.simulate(q, cost, grid)["C"], base["C"])  # same baseline
        assert np.array_equal(china.simulate(q, cost, grid, {"US": 0.0}, base=base)["C"], base["C"])  # zero cut
        par, dear, none = (china.simulate(q, c, grid, cuts["A3"], base=base)["C"] for c in (cfg, cost, fixed))
        assert np.all(dear <= par * (1 + 1e-12)) and np.all(dear >= none * (1 - 1e-12)) and np.all(dear <= base["C"]), i
        lower += (dear < par * (1 - 1e-6)).any()
        one = china.simulate({**q, "conv.old_power_x": 1.0}, cost, grid, cuts["A3"], base=base)["C"]
        assert np.allclose(one, par, rtol=1e-12, atol=0.0), i  # nested
    assert lower > 0
    # ample power: the cost changes nothing; no spare power: kept chips run only on the power the missing chips free
    p = values(table, {"conv.keep_share": 0.6, "conv.rho": 0.05, "conv.N_Z0_quarters": 30, "conv.old_power_x": 2.0, "conv.gamma": 0.0})
    for margin, same in ((5.0, True), (0.0, False)):
        q = {**p, "conv.P_Z_margin": margin}
        base = china.simulate(q, cfg, grid)
        par, dear, none = (china.simulate(q, c, grid, cuts["A3"], base=base) for c in (cfg, cost, fixed))
        assert np.allclose(dear["C"], par["C"]) == same
        if not same:
            gap, kept = base["C"] - none["C"], par["C"] - none["C"]
            assert kept.max() > 0 and np.allclose(dear["C"] - none["C"], np.minimum(kept, gap / 2.0))
            assert dear["power_bound"].any() and not par["power_bound"].any()


def test_service_recover_gives_a_hump_between_the_plateau_and_no_fade(setup):
    cfg, table, grid = setup
    cfg = variant_cfg(cfg, "no_sunset")
    rec = cfg | {"model": cfg["model"] | {"service_shape": "recover"}}
    none = cfg | {"model": cfg["model"] | {"service_mode": "none"}}
    a3, p = cfg["scenarios"]["allied"]["A3"], values(table)
    base = china.simulate(p, cfg, grid)
    run = lambda c, q=p, cut=a3: china.simulate(q, c, grid, cut, base=base)["C"]
    assert np.array_equal(china.simulate(p, rec, grid)["C"], base["C"]) and np.array_equal(run(rec, cut={}), base["C"])  # zero cut
    assert np.all(run(cfg) <= run(rec) + TOL) and np.all(run(rec) <= run(none) + TOL) and run(cfg)[-1] < run(rec)[-1] < run(none)[-1]
    assert np.array_equal(run(rec, {**p, "default.group.service_recover": 0.0}), run(cfg))  # nothing learned: the plateau
    whole = {**p, "default.group.service_recover": 1.0, "default.group.service_learn_q": 2.0}
    loss = 1 - china._groups(whole, rec, grid, lambda lever, item, kind=None: np.ones(grid.n))["litho"]["fade"]
    assert loss.max() > 10 * loss[-1] > 0 and loss.argmax() < grid.n // 2  # a shock that passes
    for c in (0.25, 0.5, 1.0):  # a larger cut never helps
        part, more = ({k: c * v for k, v in a3.items()}, {k: min(1.0, (c + 0.25) * v) for k, v in a3.items()})
        assert np.all(run(rec, cut=more) <= run(rec, cut=part) * (1 + 1e-3)) and np.all(run(rec, cut=part) <= base["C"] * (1 + 1e-3))


def test_service_vendors_cut_service_only_on_the_joining_vendors_tools(setup):
    cfg, table, grid = setup
    cfg = cfg | {
        "model": cfg["model"] | {"hbm_vendors": "lever"}
    }  # phase 6: the HBM groups on single levers, as this test was written (decision 7 adds a third part alternative, whose integer floor adds a tool)
    cfg = variant_cfg(variant_cfg(cfg, "no_sunset"), "service_all_vendors")
    ven = cfg | {"model": cfg["model"] | {"service_vendors": "share"}}
    p = values(table, {"etch.headroom": 1.1})  # the phase-7 central, as the test was written (at phase 8's 0.75: docs/phase8/readings/EV.md, FIX036.md)
    cut = lambda c_a: lambda lever, item, kind=None: np.full(grid.n, c_a.get(lever, 0.0))
    loss = lambda c, c_a, q=p: 1 - china._groups(q, c, grid, cut(c_a))["etch"]["fade"][-1]
    a2, a3 = cfg["scenarios"]["allied"]["A2"], cfg["scenarios"]["allied"]["A3"]
    assert np.isclose(loss(ven, a2), p["etch.us_vendor_share"] * loss(cfg, a2)) and np.isclose(loss(ven, a3), loss(cfg, a3))
    assert np.isclose(loss(ven, {"JP": 1.0}), (1 - p["etch.us_vendor_share"]) * loss(cfg, a2)) and loss(cfg, {"JP": 1.0}) == 0
    assert loss(ven, a2, {**p, "etch.us_vendor_share": 1.0}) == loss(cfg, a2)  # all tools American: as before
    base = china.simulate(p, cfg, grid)
    run = lambda c, c_a: china.simulate(p, c, grid, c_a, base=base)["C"]
    assert np.array_equal(run(ven, {}), base["C"]) and np.all(run(cfg, a2) <= run(ven, a2) + TOL) and np.all(run(ven, a2) <= base["C"] + TOL)
    assert np.allclose(run(ven, a3), run(cfg, a3), rtol=1e-9)  # every vendor joins: as before
    assert np.all(run(ven, a3) <= run(ven, a2) * (1 + 1e-3))


def test_all_vendor_service_cut_exceeds_the_joining_vendor_cut_only_through_wear(setup, monkeypatch):
    """docs/phase8/readings/FIX036.md. With etch binding at baseline (etch.headroom 0.75), cutting service on every vendor's etch
    tools (A2) fades etch more than the joining vendors' cut: output falls further while etch binds, litho runs below full use and
    wears fewer of its parts, and once litho binds the spares saved keep more litho tools up, so late output is slightly higher.
    Wear follows throughput (a stated rule since phase 4), not a bug: with wear at full use the larger cut never gives more."""
    cfg, table, grid = setup
    cfg = variant_cfg(
        cfg, "leak_goods"
    )  # hill-climb MT: the rule this test was written for: at the class rows' centrals (tool 0.85, part 0.5, service 0.9) the binding constraint moves and the mechanism tested here does not show (docs/hillclimb/readings/TF.md)
    cfg = cfg | {"model": cfg["model"] | {"hbm_vendors": "lever"}}
    cfg = variant_cfg(variant_cfg(cfg, "no_sunset"), "service_all_vendors")
    ven = cfg | {"model": cfg["model"] | {"service_vendors": "share"}}
    # litho.beta at 0.5, its central when this test was written (D298 moved the central to 0: under this phase-3 setup the
    # late-output gain is exactly 0, since it runs through beta; the mechanism is still tested here at the value it was written for)
    a2, p = cfg["scenarios"]["allied"]["A2"], values(table, {"etch.headroom": 0.75, "litho.beta": 0.5})
    base = china.simulate(p, cfg, grid)
    every, joining = (china.simulate(p, c, grid, a2, base=base) for c in (cfg, ven))
    etch = np.array([b == "etch" for b in joining["bind"]])
    assert etch.any() and np.all(every["C"][etch] <= joining["C"][etch] + TOL)  # while etch binds: less
    assert np.all(every["util"]["litho"] <= joining["util"]["litho"] + TOL)  # litho runs less ...
    assert np.all(every["Q"]["gen_spares"] >= joining["Q"]["gen_spares"] - TOL)  # ... and keeps more spares
    assert np.all(every["C"] <= joining["C"] * (1 + 1e-3)) and np.any(every["C"] > joining["C"] * (1 + 1e-6))  # small, but real
    real = china._chain_output  # wear at full use:
    monkeypatch.setattr(china, "_chain_output", lambda *a, **k: (lambda r: (*r[:3], dict.fromkeys(r[3], 1.0), r[4]))(real(*a, **k)))
    every, joining = (china.simulate(p, c, grid, a2, base=base)["C"] for c in (cfg, ven))
    assert np.all(every <= joining + TOL)  # the larger cut never helps


def _west_b(cfg, **flags):
    """Sites without the hardware layer, cuts that last, and the given flags."""
    return _sites_cfg(cfg) | {"model": _sites_cfg(cfg)["model"] | flags}


def test_west_site_alt_covers_ups_cells_but_not_grid_storage(setup, draws):
    cfg, table, grid = setup
    off, on = _west_b(cfg, west_site_alt=False), _west_b(cfg, west_site_alt=True)
    hard = TIGHT | {
        "west.battery.china_share": 0.9,
        "west.battery.sub_cover": 0.0,
        "west.battery.outbid": 0.0,
        "west.battery.alpha": 0.0,
        "west.battery.q_site": 0.5,
        "west.battery.stock_months": 1.0,
        "west.src_flex": 0.0,
        "scenario.cut_start_q": 2,
    }

    def run(c, over, size=1.0):
        p = values(table, hard | over)
        base = west.simulate(p, c, grid)
        return base, west.simulate(p, c, grid, {"battery": size}, base=base)

    base, plain = run(off, {})
    assert plain["P_site"][-1] < 0.95 * base["P_site"][-1]  # a cell cut holds up sites
    assert np.array_equal(run(on, {"west.battery.site_alt": 0.0})[1]["C"], plain["C"])
    _, half = run(on, {"west.battery.site_alt": 0.5, "west.battery.site_alt_lag_q": 4})
    _, full = run(on, {"west.battery.site_alt": 1.0, "west.battery.site_alt_lag_q": 4})
    cut = grid.cut_step(values(table, hard))
    assert np.array_equal(full["P_site"][: cut + 5], plain["P_site"][: cut + 5])  # nothing before the lag
    assert plain["P_site"][-1] < half["P_site"][-1] < full["P_site"][-1] <= base["P_site"][-1] + TOL
    assert np.all(full["src"]["solar_storage"] <= plain["src"]["solar_storage"] + TOL)  # storage gets no more cells
    assert full["src"]["solar_storage"][-1] < 0.9 * base["src"]["solar_storage"][-1]
    # A larger cut never helps. Under resold: with banked stock, sites that resume find the electronics they did not use
    # and pass the baseline (the known limit in west.py), as they do under the default when a cut ends.
    resold = on | {"model": on["model"] | {"west_idle_stock": "resold"}}
    for c in (0.25, 0.5, 0.75):
        less, more = (run(resold, {"west.battery.site_alt": 1.0, "west.battery.site_alt_lag_q": 0}, x)[1]["C"] for x in (c, c + 0.25))
        assert np.all(more <= less + TOL) and np.all(less <= base["C"] + TOL)
    # Across draws: zero cut is the baseline, and the cut passes it no further than under the default.
    b_cfg, sweeping = cfg, cfg["scenarios"]["retaliation"]["sweeping"]
    cfg = variant_cfg(cfg, "west_no_ups_alt")
    for i, p in enumerate(draws):
        base = west.simulate(p, b_cfg, grid)
        assert np.array_equal(base["C"], west.simulate(p, cfg, grid)["C"]), i  # the flags leave the baseline alone
        assert np.array_equal(west.simulate(p, b_cfg, grid, {j: 0.0 for j in sweeping}, base=base)["C"], base["C"]), i
        assert np.all(west.simulate(p, b_cfg, grid, sweeping, base=base)["C"] <= base["C"] * 1.09), i


def test_set_on_a_model_flag_wins_over_the_variant(tmp_path, monkeypatch):
    """--variant no_leak --set model.leaky_cuts=true used to run without leakage: the variant was applied last."""
    import sys

    from model import run

    monkeypatch.chdir(ROOT)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "run",
            "--steps",
            "audit",
            "--variant",
            "no_leak",
            "--set",
            "model.leaky_cuts=true",
            "--set",
            f"runs_dir={tmp_path}",
            "--set",
            "model.bottleneck_mode=ces",
        ],
    )
    monkeypatch.setattr(run, "range_audit", lambda table, cfg, grid, grades: (_ for _ in ()).throw(StopIteration))  # stop after the config is written
    with pytest.raises(StopIteration):
        run.main()
    written = yaml.safe_load(next(tmp_path.glob("*/config.yaml")).read_text())
    assert written["model"]["leaky_cuts"] is True and written["model"]["bottleneck_mode"] == "ces" and written["variant"] == "no_leak"


def test_every_robustness_variant_changes_a_flag_from_its_default(setup):
    """After a default flip a variant can end up naming the default (growth_chain does today, outside this set): it would
    then be reported as a second structural variant. Flags not read under the default structure (storage_mode and
    west_subtier under west_mode sites) are not caught here."""
    cfg, _, _ = setup
    specs = [s for s in cfg["robustness"]["specs"] if s != "default"]
    assert len(set(specs)) == len(specs)
    for s in specs:
        assert any(cfg["model"].get(k) != v for k, v in cfg["variants"][s].items()), s


def test_leased_compute_is_neutral_at_zero_and_never_lifts_compute(setup):
    """import_rental access: zero rows reproduce the default, a zero cut is the baseline, the baseline is the
    default's, and no cut puts compute above it."""
    cfg, table, grid = setup
    names, draws = sample(table, 4, 5)
    zero = {"conv.rent_share": 0.0, "conv.rent_stock0": 0.0}
    allied = cfg["scenarios"]["allied"]
    for spec in ("default", "no_sunset", "retire_constant"):
        on = variant_cfg(variant_cfg(cfg, spec), "imports_leased")
        off = on | {"model": on["model"] | {"import_rental": "owned"}}
        for p in [values(table)] + [values(table, dict(zip(names, x))) for x in draws]:
            base = china.simulate(p, on, grid)
            assert np.allclose(base["C"], china.simulate(p, off, grid)["C"], rtol=1e-12)  # the leased pool is the same compute
            assert np.array_equal(china.simulate(p, on, grid, {k: 0.0 for k in allied["A3"]}, base=base)["C"], base["C"])
            for c_a in allied.values():
                assert np.all(china.simulate(p, on, grid, c_a, base=base)["C"] <= base["C"] * (1 + TOL))
            q = p | zero
            base, base_off = china.simulate(q, on, grid), china.simulate(q, off, grid)
            for c_a in allied.values():
                assert np.array_equal(china.simulate(q, on, grid, c_a, base=base)["C"], china.simulate(q, off, grid, c_a, base=base_off)["C"])


def test_leased_compute_is_switched_off_by_the_chips_lever_and_comes_back(setup):
    cfg, table, grid = _before_phase3(setup)
    on = variant_cfg(cfg, "imports_leased")
    p = values(table, {"conv.rent_share": 0.5, "conv.rent_stock0": 0.3, "scenario.import_reach": 0.6})
    first, end = cut_window(grid, p, on)
    base = china.simulate(p, on, grid)
    assert abs(base["rented"][0] / base["N_Z"][0] - 0.3) < 1e-12
    chips = china.simulate(p, on, grid, {"CHIPS": 1.0}, base=base)  # the chip lever alone
    assert np.allclose(chips["rented"][first:end], 0.4 * base["rented"][first:end]) and chips["rented"][first:end].min() > 0
    assert np.array_equal(chips["rented"][end:], base["rented"][end:]) and np.array_equal(chips["rented"][:first], base["rented"][:first])
    owned = china.simulate(p, cfg, grid, {"CHIPS": 1.0}, base=china.simulate(p, cfg, grid))
    d = lambda r, b: np.log(r["C"] / b["C"])
    assert d(chips, base)[first] < -0.05 and abs(d(owned, china.simulate(p, cfg, grid))[first]) < 1e-12  # existing access goes at once
    # monotone in reach, and inert when the lever does not touch non-fab compute
    a3 = lambda reach, c=on: run_scenarios(p | {"scenario.import_reach": reach}, c, grid, ["A3"])["A3"]["d_china"]
    assert np.all(a3(0.9)[first:end] < a3(0.3)[first:end]) and np.all(a3(0.3)[first:end] < a3(0.0)[first:end])
    fixed = variant_cfg(variant_cfg(cfg, "imports_untouched"), "fixed_life")
    assert np.allclose(a3(0.6, variant_cfg(fixed, "imports_leased")), a3(0.6, fixed), atol=1e-12)
    # Leased compute that ages out is not in the pool of old chips a scenario can keep, so with the lever off the loss is no smaller.
    kept, own = a3(0.6, variant_cfg(on, "imports_untouched")), a3(0.6, variant_cfg(cfg, "imports_untouched"))
    assert np.all(kept <= own + TOL) and kept[-1] < own[-1] - 0.005


def test_tool_vendors_cut_only_the_joining_vendors_imports(setup):
    cfg, table, grid = setup
    cfg = cfg | {
        "model": cfg["model"] | {"hbm_vendors": "lever"}
    }  # phase 6: the HBM groups on single levers, as this test was written (decision 7 adds a third part alternative, whose integer floor adds a tool)
    # phase 7 (Q3): imports productive on arrival, as this test was written; under import_qual pipeline the working fleet keeps its
    # pre-cut vendor mix for the qualification lag (tests/test_phase7_q3.py)
    cfg = cfg | {"model": cfg["model"] | {"import_qual": "arrival"}}
    cfg = variant_cfg(variant_cfg(cfg, "no_sunset"), "tool_vendors_lever")
    # hill-climb MT: the chucks on etch.esc.lever, as this test was written (under esc_follow_vendors the part list itself depends on
    # model.tool_vendors, so a baseline of one setting cannot be shared with another's cut; tests/test_mt_methods.py tests that rule)
    cfg = variant_cfg(cfg, "esc_origin_lever")
    etch_only, ven = (cfg | {"model": cfg["model"] | {"tool_vendors": v}} for v in ("share", "share_hbm"))
    p = values(table, {"hbm_tsv.us_vendor_share": 0.9})
    a1, a2, a3 = (cfg["scenarios"]["allied"][a] for a in ("A1", "A2", "A3"))
    cut = lambda c_a: lambda lever, item, kind=None: np.full(grid.n, max(c_a.get(lever, 0.0), c_a.get(item, 0.0)))
    lost = lambda c, c_a, g="etch", q=p: 1 - china._groups(q, c, grid, cut(c_a))[g]["M"][-1] / china._groups(q, c, grid, cut({}))[g]["M"][-1]
    s = p["etch.us_vendor_share"]
    assert lost(cfg, a2) == 1 and np.isclose(lost(ven, a2), s) and np.isclose(lost(ven, {"JP": 1.0}), 1 - s) and np.isclose(lost(ven, a3), 1)
    assert (
        np.isclose(lost(ven, a1), s * a1["US"])
        and np.isclose(lost(ven, a2, "hbm_tsv"), 0.9)
        and np.isclose(lost(ven, a2, "hbm_depo"), p["hbm_depo.us_vendor_share"])
    )
    assert np.isclose(lost(etch_only, a2), s) and lost(etch_only, a2, "hbm_tsv") == 1 and lost(etch_only, a2, "hbm_depo") == 1  # share: etch only
    assert np.isclose(lost(ven, {"tool:etch:US": 1.0}), s)  # diagnostic: one vendor's share
    # tools still bought from a vendor that has not joined keep their service: the fleet's loss falls below the starting share
    fade = lambda c, c_a: 1 - china._groups(p, c, grid, cut(c_a))["etch"]["fade"]
    full = fade(cfg | {"model": cfg["model"] | {"service_vendors": "lever"}}, a2)
    assert 0.9 * s * full[1] < fade(ven, a2)[1] < s * full[1] and fade(ven, a2)[-1] < 0.9 * s * full[-1] and np.allclose(fade(ven, a3), full)
    ones = {**p, **{f"{g}.us_vendor_share": 1.0 for g in ("etch", "hbm_tsv", "hbm_depo")}}  # every tool American: as before
    base = china.simulate(ones, cfg, grid)
    for c_a in (a1, a2, a3, {"JP": 1.0}, {"tool:etch": 1.0}):
        for c in (etch_only, ven):
            assert np.array_equal(china.simulate(ones, c, grid, c_a, base=base)["C"], china.simulate(ones, cfg, grid, c_a, base=base)["C"])
    base = china.simulate(p, ven, grid)  # "tool:etch" is still all vendors
    one, both, whole = (
        china.simulate(p, ven, grid, c_a, base=base)["C"] for c_a in ({"tool:etch:US": 1.0}, {"tool:etch:US": 1.0, "tool:etch:JP": 1.0}, {"tool:etch": 1.0})
    )
    assert np.array_equal(both, whole) and np.all(whole <= one + TOL) and whole[-1] < one[-1] <= base["C"][-1]
    names = lambda c, lever: [k for k, _ in lever_items(p, c, lever)]
    assert "tool:etch" in names(cfg, "US") and "tool:etch:US" in names(ven, "US") and "tool:etch:JP" in names(ven, "JP")
    assert "part:tsv_chamber_kit_jp" in names(ven, "JP") and "part:tsv_chamber_kit" in names(cfg, "US") and "part:tsv_chamber_kit" in names(etch_only, "US")


def test_tool_vendors_never_raise_compute_and_a_larger_cut_never_helps(setup):
    cfg, table, grid = setup
    cfg = variant_cfg(cfg, "no_sunset")
    a2, a3 = cfg["scenarios"]["allied"]["A2"], cfg["scenarios"]["allied"]["A3"]
    for v in ("share", "share_hbm"):
        ven = cfg | {"model": cfg["model"] | {"tool_vendors": v}}
        for over in ({}, {"etch.alpha_tool": 1.0, "hbm_depo.alpha_tool": 1.0}, {"etch.us_vendor_share": 0.4, "hbm_tsv.us_vendor_share": 0.5}):
            p = values(table, over)
            base = china.simulate(p, ven, grid)
            run = lambda c_a: china.simulate(p, ven, grid, c_a, base=base)["C"]
            assert np.array_equal(run({}), base["C"]) and np.array_equal(run({k: 0.0 for k in a3}), base["C"])
            prev = base["C"]
            for c_a in ({k: 0.3 * x for k, x in a2.items()}, {k: 0.6 * x for k, x in a2.items()}, a2, {**a2, "JP": 0.5}, a3):
                now = run(c_a)
                assert np.all(now <= prev * (1 + 2e-3)) and np.all(now <= base["C"] * (1 + TOL)), (v, over, c_a)
                prev = now


def test_service_scope_facility_scales_the_service_and_repair_cut_and_is_nested(setup):
    cfg, table, grid = setup
    cfg = hbm_all(cfg)  # block CGH: the rule this test was written for (chip_growth_hbm all; see tests/test_chip_growth_hbm.py)
    cfg = variant_cfg(cfg, "no_sunset")
    fac = cfg | {"model": cfg["model"] | {"service_scope": "facility"}}
    named = cfg | {"model": cfg["model"] | {"service_scope": "facility_named"}}
    # the per-chip growth this case was built on (the central before phase 7): at Q4's 0.10 (Q4-P18) the documented timing effect (parts
    # saved while tools run slower, released later; see the next test) puts the fleet-wide cut about 3e-5 above facility_named late on
    a3, p = cfg["scenarios"]["allied"]["A3"], values(table, {"conv.chip_growth_q": 0.07})
    share = lambda x: {**p, "default.group.covered_share": x, "litho.covered_share": x}
    cut = lambda lever, item, kind=None: np.ones(grid.n)
    loss = lambda c, q, g: 1 - china._groups(q, c, grid, cut)[g]["fade"]
    for g in ("litho", "etch", "hbm_tsv"):  # the loss is pro rata to the covered share
        assert np.allclose(loss(fac, share(0.4), g), 0.4 * loss(cfg, p, g)) and loss(fac, share(0.0), g).max() == 0
    assert np.array_equal(loss(named, share(0.4), "litho"), loss(cfg, p, "litho"))  # scanners: country-wide
    assert np.allclose(loss(named, share(0.4), "etch"), 0.4 * loss(cfg, p, "etch"))
    repair = lambda c, q: {s["name"]: s["r_path"][-1] for s in china._parts(q, c, grid, china._groups(q, c, grid, cut), cut, None)}
    for name, r in repair(fac, share(0.4)).items():  # so is the repair lost
        full, none = repair(cfg, p)[name], repair(fac, share(0.0))[name]
        assert np.isclose(r, none - 0.4 * (none - full))
    base = china.simulate(p, cfg, grid)
    run = lambda c, c_a, q=p: china.simulate(q, c, grid, c_a, base=base)["C"]
    for c in (fac, named):
        assert np.array_equal(china.simulate(p, c, grid)["C"], base["C"]) and np.array_equal(run(c, {}), base["C"])  # zero cut
        assert np.array_equal(run(c, a3, share(1.0)), run(cfg, a3))  # a share of 1: the fleet-wide cut
        assert np.all(run(cfg, a3) <= run(c, a3) + TOL) and np.all(run(c, a3) <= base["C"] + TOL) and run(cfg, a3)[-1] < run(c, a3)[-1]
    assert np.all(run(fac, a3, share(0.9)) <= run(fac, a3, share(0.5)) * (1 + 1e-3))  # a larger share never helps


def test_service_scope_facility_never_raises_compute_across_draws(setup, draws):
    cfg, table, grid = setup
    a2, a3 = cfg["scenarios"]["allied"]["A2"], cfg["scenarios"]["allied"]["A3"]
    for i, p in enumerate(draws[:12]):
        for scope in ("facility", "facility_named"):
            fac = cfg | {"model": cfg["model"] | {"service_scope": scope}}
            base = china.simulate(p, fac, grid)
            assert np.array_equal(china.simulate(p, fac, grid, {k: 0.0 for k in a3}, base=base)["C"], base["C"])
            prev = base["C"]
            for c_a in ({k: 0.5 * x for k, x in a2.items()}, a2):
                now = china.simulate(p, fac, grid, c_a, base=base)["C"]
                assert np.all(now <= prev * (1 + 5e-3)) and np.all(now <= base["C"] * (1 + TOL)), (i, scope, c_a)
                prev = now
            # A3 against A2, and the fleet-wide cut against this one, can cross by a few per cent at some quarter (parts saved
            # while tools run slower, released later: the timing effect the default has between A3 and A2)
            for c_a, c in ((a3, fac), (a2, cfg)):
                other = china.simulate(p, c, grid, c_a, base=base)["C"]
                assert np.all(other <= now * 1.1) and np.all(other <= base["C"] * (1 + TOL)), (i, scope)


def test_chip_growth_cut_slows_per_chip_growth_only_under_a_cut(setup):
    """chip_growth_cut: a share of 0 is the growth variant bit for bit, the flag off is the default, zero cut is the
    baseline, no cut lifts compute above it, and a larger share or cut never gives more compute."""
    cfg, table, grid = setup
    cfg = hbm_all(cfg)  # block CGH: the rule this test was written for (chip_growth_hbm all; see tests/test_chip_growth_hbm.py)
    names, draws = sample(table, 4, 5)
    zero_cut = {lever: 0.0 for lever in ("US", "NL", "JP", "CHIPS")}
    assert cfg["model"]["chip_growth_cut"] == "none"
    for spec in ("growth_slip", "growth_slip_tools"):
        on, growth = variant_cfg(cfg, spec), variant_cfg(cfg, "growth_both")
        for x in [{}] + [dict(zip(names, d)) for d in draws]:
            p = values(table, x)
            base = china.simulate(p, on, grid)
            assert np.array_equal(base["C"], china.simulate(p, growth, grid)["C"])  # the baseline is the growth variant's
            assert np.array_equal(china.simulate(p, on, grid, zero_cut, base=base)["C"], base["C"])
            none = values(table, x | {"conv.chip_growth_tool_share": 0.0})
            last = None
            for a in ("A1", "A2", "A3"):
                c_a = on["scenarios"]["allied"][a]
                same = china.simulate(none, on, grid, c_a, base=base)
                assert np.array_equal(same["C"], china.simulate(none, growth, grid, c_a, base=base)["C"])
                part, full = (china.simulate(values(table, x | {"conv.chip_growth_tool_share": s}), on, grid, c_a, base=base) for s in (0.5, 1.0))
                assert np.all(full["C"] <= part["C"] * (1 + TOL)) and np.all(part["C"] <= same["C"] * (1 + TOL))
                assert np.all(full["C"] <= base["C"] * (1 + TOL)) and np.all(np.diff(full["slip"]) >= 0)
                assert a != "A2" or np.all(full["slip"] >= last - RESIDUAL)  # the same levers cut further slip the roadmap at least as far
                last = full["slip"]
    # Without per-chip growth there is nothing to lose: the flag is inert when only HBM capacity grows.
    cfg = variant_cfg(cfg, "growth_hbm_only")
    p, off = values(table), cfg | {"model": cfg["model"] | {"chip_growth_cut": "shortfall"}}
    a3 = cfg["scenarios"]["allied"]["A3"]
    assert np.array_equal(
        china.simulate(p, off, grid, a3, base=china.simulate(p, off, grid))["C"], china.simulate(p, cfg, grid, a3, base=china.simulate(p, cfg, grid))["C"]
    )


def test_chip_growth_slip_stops_growing_after_the_sunset_and_is_not_made_up(setup):
    cfg, table, grid = setup
    cfg = variant_cfg(cfg, "growth_constant")  # the last check below is the constant-rate formula
    # the cut at full depth: the one leak row and (model.leak_scope class, the default since hill-climb MT) each class's row
    p = values(
        table,
        {"conv.chip_growth_tool_share": 1.0, "scenario.cut_effectiveness": 1.0} | {f"scenario.cut_effectiveness.{k}": 1.0 for k in ("tool", "part", "service")},
    )
    run = lambda on, q=p: china.simulate(q, on, grid, on["scenarios"]["allied"]["A2"], base=china.simulate(q, on, grid))
    on = variant_cfg(cfg, "growth_slip_tools")
    first, end = cut_window(grid, p, on)
    slip = run(on)["slip"]
    assert end < grid.n and slip[first] == grid.dt_q  # all of the growth stops while litho tools are cut
    assert np.isclose(slip[end - 1], (end - first) * grid.dt_q) and np.all(slip[end:] == slip[end - 1])
    on = variant_cfg(cfg, "growth_slip")
    r = run(on)
    assert 0 < r["slip"][end - 1] < (end - first) * grid.dt_q and np.all(r["slip"][end:] == r["slip"][end - 1])
    # Chips made after the sunset carry the slip: per-chip compute is that of slip quarters earlier.
    g = 1 + p["conv.chip_growth_q"]
    assert np.isclose(r["made"][-1] / r["chip_rate"][-1], g ** ((grid.n - 1) * grid.dt_q - r["slip"][-1]))


def test_used_compute_is_an_extra_outcome_and_equals_installed_at_full_use(setup):
    cfg, table, grid = _before_phase2(setup)
    # Block GR (hill-climb): with etch's own import rate the central draw's A2-sweeping loss is smaller and idle compute absorbs nearly
    # all of it; the mechanism is written on the relative import rate, where the central's loss reaches compute in use.
    cfg = variant_cfg(cfg, "import_rate_relative")
    from model.scenarios import claim_inputs, claims

    on = variant_cfg(cfg, "used_compute")
    p = values(table)
    off_run, on_run = run_scenarios(p, cfg, grid, ["A2-sweeping"]), run_scenarios(p, on, grid, ["A2-sweeping"])
    assert "C_used" not in off_run["0"]["china"] and "delta_used" not in off_run["A2-sweeping"]
    for side in ("china", "west"):  # the headline is untouched
        assert np.array_equal(off_run["A2-sweeping"][side]["C"], on_run["A2-sweeping"][side]["C"])
    assert np.array_equal(off_run["A2-sweeping"]["delta"], on_run["A2-sweeping"]["delta"])
    assert np.all(on_run["0"]["delta_used"] == 0.0)  # zero cut equals baseline
    # Nothing idle on either side: compute in use is installed compute, exactly.
    full = run_scenarios(values(table, {"conv.use_share": 1.0, "west.use_share": 1.0}), on, grid, ["A2-sweeping"])["A2-sweeping"]
    assert all(np.array_equal(full[f"{k}_used"], full[k]) for k in ("delta", "d_china", "d_west"))
    # No idle unit can substitute: the same ratios (to rounding). Every idle unit can: the loss is smaller, never a gain.
    none = run_scenarios(values(table, {"conv.idle_usable": 0.0, "west.idle_usable": 0.0}), on, grid, ["A2-sweeping"])["A2-sweeping"]
    assert np.allclose(none["d_china_used"], none["d_china"], atol=1e-12) and np.allclose(none["d_west_used"], none["d_west"], atol=1e-12)
    every = run_scenarios(values(table, {"conv.idle_usable": 1.0, "west.idle_usable": 1.0}), on, grid, ["A2-sweeping"])["A2-sweeping"]
    r = on_run["A2-sweeping"]
    for k in ("d_china", "d_west"):
        assert np.all(r[k] <= r[f"{k}_used"] + TOL) and np.all(r[f"{k}_used"] <= every[f"{k}_used"] + TOL) and np.all(every[f"{k}_used"] <= TOL)
    assert r["d_china_used"].min() < 0 and np.any(r["d_china_used"] > r["d_china"] + 1e-3)
    # The claims read the installed columns unless robustness.measure says used.
    x = claim_inputs(p, on, grid)
    df = __import__("pandas").DataFrame([x, claim_inputs(p, cfg, grid)])
    assert x["A2_18"] == df.A2_18[1] and x["A2_18"] < x["A2_18_used"] <= 0 and np.isnan(df.A2_18_used[1])
    held, held_used = claims(df, cfg), claims(df, cfg | {"robustness": cfg["robustness"] | {"measure": "used"}})
    assert held.iloc[0].equals(held.iloc[1]) and held_used.iloc[1].equals(held.iloc[1])  # without the columns, the installed claims
    col = f"h: Δ below -{cfg['robustness']['material_delta']}, A2, 18q, no retaliation"
    assert held_used[col][0] == (x["A2_18_used"] < -cfg["robustness"]["material_delta"])


def test_used_compute_never_rises_with_a_cut_and_kept_chips_are_not_counted_twice(setup, draws):
    cfg, table, grid = _before_phase2(setup)
    on = variant_cfg(cfg, "used_compute")
    fixed = on | {"model": on["model"] | {"scarce_life": "none"}}
    a2, a3 = cfg["scenarios"]["allied"]["A2"], cfg["scenarios"]["allied"]["A3"]
    sweep = cfg["scenarios"]["retaliation"]["sweeping"]
    for i, p in enumerate(draws[:12]):
        base, base_w = china.simulate(p, on, grid), west.simulate(p, on, grid)
        assert np.allclose(base["C_used"], p["conv.use_share"] * base["C"]) and np.allclose(base_w["C_used"], p["west.use_share"] * base_w["C"])
        assert np.array_equal(china.simulate(p, on, grid, {k: 0.0 for k in a3}, base=base)["C_used"], base["C_used"])
        assert np.array_equal(west.simulate(p, on, grid, {k: 0.0 for k in sweep}, base=base_w)["C_used"], base_w["C_used"])
        assert np.all(west.simulate(p, on, grid, sweep, base=base_w)["C_used"] <= base_w["C_used"])  # also where banked stock lifts C
        prev = base
        for c_a in ({k: 0.5 * x for k, x in a2.items()}, a2):  # a larger cut never raises compute in use
            now = china.simulate(p, on, grid, c_a, base=base)
            assert np.all(now["C_used"] <= prev["C_used"] * (1 + 5e-3)) and np.all(now["C_used"] <= base["C_used"]), i
            assert np.all(now["C_used"] <= now["C"] + TOL)  # and no more is used than is installed
            prev = now
        # Old chips kept in service and idle chips pressed into use fill the same gap once: keeping chips adds no more to
        # compute in use than it adds to installed compute, and the two together never pass demand.
        base_f = china.simulate(p, fixed, grid)
        short = china.simulate(p, fixed, grid, a2, base=base_f)
        assert np.allclose(base_f["C"], base["C"])
        gain, gain_used = now["C"] - short["C"], now["C_used"] - short["C_used"]
        assert np.all(gain >= -TOL) and np.all(gain_used >= -TOL) and np.all(gain_used <= gain + TOL), i


STOCK_DEBATE = ("west_demand_gate", "west_gate_spare_relative", "west_stock_common", "west_upkeep_darken")  # each default of debate 23 put back


def test_west_debate_23_old_rules_zero_cut_is_the_baseline_and_retaliation_stays_within_the_banked_limit(setup, draws):
    cfg, table, grid = setup
    sweeping = cfg["scenarios"]["retaliation"]["sweeping"]
    old = cfg
    for spec in STOCK_DEBATE:
        old = variant_cfg(old, spec)
    for spec, c in [(s, variant_cfg(cfg, s)) for s in STOCK_DEBATE] + [("all four", old)]:
        for i, p in enumerate(draws[:20]):
            base = west.simulate(p, c, grid)
            assert np.array_equal(west.simulate(p, c, grid, {j: 0.0 for j in sweeping}, base=base)["C"], base["C"]), (spec, i)
            cut = west.simulate(p, c, grid, sweeping, base=base)["C"]  # the banked-stock limit (west.py docstring)
            assert np.all(cut <= base["C"] * 1.06) and cut.sum() <= base["C"].sum() * 1.005, (spec, i)
            if spec == "west_gate_spare_relative":  # the netting never touched the baseline
                assert np.array_equal(base["C"], west.simulate(p, cfg, grid)["C"]), i


def test_west_debate_23_defaults_do_what_they_say(setup):
    cfg, table, grid = setup
    cfg = variant_cfg(cfg, "west_no_soften_cap")  # each rule on its own: the time cap would hold back the spare these cases turn on
    old = lambda spec: variant_cfg(cfg, spec)
    # binding: a site gate above the power gate (or a hardware gate above the site gate) adds no stock or capacity.
    x0 = lambda c, r, j: west.simulate(values(table, {"west.site_gate_ratio": r}), c, grid)["X"][j][0]
    gate = old("west_demand_gate")
    assert x0(gate, 1.5, "dy_magnet") > 1.2 * x0(gate, 1.0, "dy_magnet")
    assert x0(cfg, 1.5, "dy_magnet") == x0(cfg, 1.0, "dy_magnet") == x0(gate, 1.0, "dy_magnet")
    assert x0(cfg, 0.5, "tungsten") < x0(gate, 0.5, "tungsten") == x0(gate, 1.0, "tungsten")
    # own spare: transformers short for the whole market, electronics shorter. Read relative to electronics, transformers have
    # spare that absorbs a cut on them; on their own ratio they have none and the Chinese share of each order is lost.
    hard = {
        f"west.transformer.{k}": v
        for k, v in {
            "china_share": 0.2,
            "sub_cover": 0.0,
            "stock_months": 0.1,
            "stock_own": 0.1,
            "alpha": 0.0,
            "outbid": 0.0,
            "supply_own": 0.9,
            "supply_growth": 0.03,
        }.items()
    } | {"west.electronics.supply_own": 0.5, "west.goes.supply_own": 1.5, "west.spare_china_share": 0.0, "west.gate_growth": 0.03, "west.site_gate_ratio": 0.8}

    def loss(c, **over):
        p = values(table, hard | over)
        b = west.simulate(p, c, grid)
        return np.log(west.simulate(p, c, grid, {"transformer": 1.0}, base=b)["C"] / b["C"]).min()

    assert loss(old("west_gate_spare_relative")) == 0.0 and loss(cfg) < -0.02
    assert loss(cfg, **{"west.transformer.supply_own": 3.0}) == 0.0  # spare of its own still absorbs the cut
    # own stock: the row replaces stock_months for transformers only; a stock of nothing is nothing.
    common = old("west_stock_common")
    x = lambda c, **over: west.simulate(values(table, over), c, grid)["X"]
    assert x(cfg, **{"west.transformer.stock_own": 0.0})["transformer"][0] == 0.0
    # at stock_months' own central (3 until D-HC-66 (6), the power rows of 13 Nov 2026, moved it to 2): read from the table, not pinned
    sm = float(table.loc["west.transformer.stock_months", "value_central"])
    assert np.array_equal(x(cfg, **{"west.transformer.stock_own": sm})["transformer"], x(common)["transformer"])
    assert np.array_equal(x(cfg)["goes"], x(common)["goes"])
    # deferred refresh: the share of electronics replacement that can wait darkens nothing and comes after new sites.
    short = TIGHT | {
        "west.electronics.china_share": 0.7,
        "west.electronics.sub_cover": 0.0,
        "west.electronics.stock_months": 0.5,
        "west.electronics.outbid": 0.0,
        "west.electronics.alpha": 0.0,
        "west.electronics.supply_own": 1.0,
        "west.electronics.reroute": 0.0,
        "west.electronics.upkeep": 0.08,
    }
    sites, darken = _sites_cfg(cfg), _sites_cfg(old("west_upkeep_darken"))
    dark = lambda c, keep: west.simulate(values(table, short | {"west.hw_keep_share": keep}), c, grid, {"electronics": 1.0})["dark"].max()
    assert dark(darken, 1.0) == dark(darken, 0.0) == dark(sites, 0.0) > 0.01
    assert dark(sites, 1.0) == 0.0 and dark(sites, 0.2) < dark(darken, 0.2)

    def site(c, keep):
        p = values(table, short | {"west.hw_keep_share": keep, "west.electronics.china_share": 0.3, "west.site_gate_ratio": 0.8})
        b = west.simulate(p, c, grid)
        return (west.simulate(p, c, grid, {"electronics": 1.0}, base=b)["P_site"] / b["P_site"]).min()

    assert site(darken, 1.0) < site(sites, 0.1) < site(sites, 1.0) <= 1.0  # boards go to new sites first


def test_west_soften_cap_bounds_the_softeners_and_is_nested(setup, draws):
    """The cap never softens a cut. Reached at once it changes nothing after the first quarter; never reached it is the
    run with no response, redesign or outbidding (supply: and all spare capacity Chinese, where nothing is rerouted). Zero cut is the baseline."""
    cfg, table, grid = setup
    sweeping = cfg["scenarios"]["retaliation"]["sweeping"]
    hw = [j for v in cfg["west"]["sites"]["hardware"].values() for j in v]
    none = {f"west.{j}.{k}": 0.0 for j in list(sweeping) for k in ("alpha", "outbid") + (("design_out",) if j in hw + ["dy_magnet"] else ())}
    chinese = {"west.spare_china_share": 1.0, "west.battery.spare_china": 1.0, "west.pv.spare_china": 1.0, "west.electronics.spare_china": 1.0}
    assert cfg["model"]["west_soften_cap"] == "supply"
    cfg = variant_cfg(variant_cfg(cfg, "west_soften_line"), "west_no_soften_cap")  # the cap on the common row alone; the typed rows have their own test
    cfg = variant_cfg(cfg, "west_design_inside")  # with redesign under the cap, as the nesting below assumes; outside has its own test
    cfg = variant_cfg(cfg, "west_outbid_capped")  # and outbidding (block OBC; outside has its own test, test_obc.py)
    for form, bare in (("response", none), ("supply", none | chinese)):
        on = cfg | {"model": cfg["model"] | {"west_soften_cap": form}}
        for i, p in enumerate(draws[:12]):
            base = west.simulate(p, cfg, grid)
            cut_step, cut_end = cut_window(grid, p, cfg)
            assert np.array_equal(west.simulate(p, on, grid, base=base)["C"], base["C"])
            assert np.array_equal(west.simulate(p, on, grid, {j: 0.0 for j in sweeping}, base=base)["C"], base["C"])
            plain, capped = (west.simulate(p, c, grid, sweeping, base=base) for c in (cfg, on))
            for j in sweeping:  # never more deliverable than without the cap
                assert np.all(capped["short"][j] >= plain["short"][j] - TOL), (i, j)
            assert np.all(capped["C"] <= base["C"] * 1.06) and capped["C"][cut_step:cut_end].sum() <= plain["C"][cut_step:cut_end].sum() * 1.002, i
            # supply holds spare back at the cut's depth before rerouting, so the two agree where nothing is rerouted. Since review 7
            # the spare the baseline itself orders goes at its Chinese share only, so they agree where that share is 1 on both sides
            # (before, the cap took all of it whatever the share: a cut on cells with nothing Chinese behind it cost compute).
            direct = {k: 0.0 for k in p if k.endswith(".reroute")} | chinese if form == "supply" else {}
            never = west.simulate(p | direct | {"west.soften_full_q": 1e12}, on, grid, sweeping, base=base)
            assert np.allclose(never["C"], west.simulate(p | direct | bare, cfg, grid, sweeping, base=base)["C"], rtol=1e-6), i
            at_once = west.simulate(p | {"west.soften_full_q": 1e-9}, on, grid, sweeping, base=base)
            assert all(np.array_equal(at_once["short"][j][cut_step + 1 :], plain["short"][j][cut_step + 1 :]) for j in sweeping), i
    # The share made up k quarters in is at most k / soften_full_q, whatever the softeners are set to.
    soft = {
        f"west.electronics.{k}": v for k, v in {"china_share": 0.7, "sub_cover": 0.0, "outbid": 1.0, "alpha": 1.0, "resp_lag_q": 0.0, "reroute": 0.0}.items()
    }
    p = values(table, soft | {"west.soften_full_q": 10.0})
    on = cfg | {"model": cfg["model"] | {"west_soften_cap": "supply"}}
    cut_step = cut_window(grid, p, cfg)[0]
    short = west.simulate(p, on, grid, {"electronics": 1.0})["short"]["electronics"]
    assert west.simulate(p, cfg, grid, {"electronics": 1.0})["short"]["electronics"].max() < TOL  # uncapped: all made up at once
    for k in (0, 1, 4, 9):
        assert short[cut_step + k * grid.spq] == pytest.approx(0.7 * (1 - k / 10.0)), k
    assert short[cut_step + 10 * grid.spq] < TOL
    # With a share rerouted, the share made up is reroute + (1 - reroute) x k / soften_full_q: a leak does not open spare capacity.
    leaky = west.simulate(p | {"west.electronics.reroute": 0.4}, on, grid, {"electronics": 1.0})["short"]["electronics"]
    assert leaky[cut_step + 4 * grid.spq] == pytest.approx(0.7 * 0.6 * (1 - 4 / 10.0))


def test_west_even_rows_are_read_only_with_the_flag_and_each_softens_its_input(setup):
    """Run under the default time cap: rerouting and controls in force are outside it."""
    cfg, table, grid = setup
    on = _sites_cfg(cfg)
    sites = on | {"model": on["model"] | {"west_even_rows": False}}
    rows = cfg["west"]["sites"]["even_rows"]
    assert cfg["model"]["west_even_rows"] and cfg["variants"]["west_no_even_rows"] == {"west_even_rows": False}
    assert rows and all(f"west.{r}" in table.index for r in rows)
    for r in rows:
        j, key = r.split(".")
        hard = TIGHT | {
            f"west.{j}.{k}": v
            for k, v in {
                "china_share": 0.8,
                "sub_cover": 0.0,
                "outbid": 0.0,
                "alpha": 0.0,
                "stock_months": 1.0,
                "supply_ratio0": 1.0,
                "supply_own": 1.0,
                "spare_china": 1.0,
            }.items()
        }
        hard |= {f"west.{x}": 0.0 for x in rows}
        hard |= {
            "west.chip_margin": 0.0
        }  # D-HC-68 moved its central 0 -> -0.08; at -0.08 a half pre_cut on dy_magnet is fully absorbed (loss 0 at 0.5 and 1), so the built case holds the old central

        def loss(c, over):
            p = values(table, hard | over)
            base = west.simulate(p, c, grid)
            return np.log(west.simulate(p, c, grid, {j: 1.0}, base=base)["C"] / base["C"]).sum()

        plain = loss(on, {})
        assert plain < -0.05, r
        assert loss(sites, {f"west.{r}": 0.9}) == loss(sites, {}) == plain, r  # flag off: the row is not read
        assert plain < loss(on, {f"west.{r}": 0.5}) < loss(on, {f"west.{r}": 1.0}) and abs(loss(on, {f"west.{r}": 1.0})) <= TOL, r


PRE_ROWS = ("logic.pre_cut.US", "logic.pre_cut.NL", "hbm.pre_cut.US")


def test_china_pre_cut_scales_only_the_new_part_of_a_cut_and_is_nested(setup):
    cfg, table, grid = setup
    cfg = hbm_all(cfg)  # block CGH: the rule this test was written for (chip_growth_hbm all; see tests/test_chip_growth_hbm.py)
    cfg = cfg | {
        "model": cfg["model"] | {"hbm_vendors": "lever"}
    }  # phase 6: the HBM groups on single levers, as this test was written (decision 7 adds a third part alternative, whose integer floor adds a tool)
    cfg = variant_cfg(variant_cfg(cfg, "no_sunset"), "no_pre_cut")
    a3, p = cfg["scenarios"]["allied"]["A3"], values(table)
    flag = lambda scope, c=cfg: c | {"model": c["model"] | {"china_pre_cut": scope}}
    pre = lambda us, nl=0.0: {**p, "logic.pre_cut.US": us, "hbm.pre_cut.US": us, "logic.pre_cut.NL": nl}
    cut = lambda lever, item, kind=None: np.ones(grid.n)
    new = lambda q, kinds: lambda chain, lever, kind: 1 - q.get(f"{chain}.pre_cut.{lever}", 0.0) if kind in kinds else 1.0
    loss = lambda q, g, kinds=("service",): 1 - china._groups(q, cfg, grid, cut, new(q, kinds))[g]["fade"]
    us = p["etch.us_vendor_share"]
    assert np.allclose(loss(pre(0.4), "etch"), (1 - 0.4 * us) * loss(p, "etch", ()))  # only the US vendors' tools; TEL's lose it all
    assert np.allclose(loss(pre(0.4), "hbm_tsv"), 0.6 * loss(p, "hbm_tsv", ()))
    assert np.array_equal(loss(pre(1.0), "litho"), loss(p, "litho", ())) and loss(pre(1.0), "hbm_tsv").max() == 0  # the scanners' lever is NL
    assert np.allclose(loss(pre(0.0, 0.25), "litho"), 0.75 * loss(p, "litho", ()))
    assert np.array_equal(loss(pre(1.0), "hbm_thin"), loss(p, "hbm_thin", ()))  # no row for JP: nothing is in force
    base = china.simulate(p, cfg, grid)
    run = lambda c, c_a, q=p: china.simulate(q, c, grid, c_a, base=base)["C"]
    for scope in ("service", "installed", "all"):
        c = flag(scope)
        assert np.array_equal(china.simulate(pre(0.7, 0.2), c, grid)["C"], base["C"])  # the baseline never changes
        assert np.array_equal(run(c, {}, pre(0.7, 0.2)), base["C"])  # zero cut
        assert np.array_equal(run(c, a3, pre(0.0)), run(cfg, a3))  # a share of 0: the default
        now = run(c, a3, pre(0.7, 0.2))
        assert np.all(run(cfg, a3) <= now + TOL) and np.all(now <= base["C"] + TOL) and run(cfg, a3)[-1] < now[-1]
        assert np.all(run(c, a3, pre(0.3, 0.1)) <= now * (1 + 1e-3))  # a smaller share already cut never helps
    assert np.array_equal(run(flag("all"), {"US": 1.0}, pre(1.0)), base["C"])  # everything US already in force: nothing to add
    assert run(flag("service"), {"US": 1.0}, pre(1.0))[-1] < base["C"][-1]  # service alone: its goods are still cut
    # with service_scope facility the tools already cut are among the covered ones: 0.5 covered less 0.2 already cut
    fac = flag("service", cfg | {"model": cfg["model"] | {"service_scope": "facility"}})
    q = {**pre(0.0, 0.2), "litho.covered_share": 0.5}
    fade = 1 - china._groups(q, fac, grid, cut, new(q, ("service",)))["litho"]["fade"]
    assert np.allclose(fade, 0.3 * loss(p, "litho", ()))


def test_china_pre_cut_never_raises_compute_across_draws(setup, draws):
    cfg, table, grid = setup
    a2, a3 = cfg["scenarios"]["allied"]["A2"], cfg["scenarios"]["allied"]["A3"]
    for i, p in enumerate(draws[:12]):
        assert all(0 <= p[k] <= 1 for k in PRE_ROWS)
        base = china.simulate(p, cfg, grid)
        for scope in ("service", "installed", "all"):
            c = cfg | {"model": cfg["model"] | {"china_pre_cut": scope}}
            assert np.array_equal(china.simulate(p, c, grid)["C"], base["C"])
            assert np.array_equal(china.simulate(p, c, grid, {k: 0.0 for k in a3}, base=base)["C"], base["C"])
            prev = base["C"]
            for c_a in ({k: 0.5 * x for k, x in a2.items()}, a2):
                now = china.simulate(p, c, grid, c_a, base=base)["C"]
                assert np.all(now <= prev * (1 + 5e-3)) and np.all(now <= base["C"] * (1 + TOL)), (i, scope, c_a)
                prev = now
            # the cut measured from no controls is at least as deep, up to the timing effect the default has between A3 and A2
            other = china.simulate(p, variant_cfg(cfg, "no_pre_cut"), grid, a2, base=base)["C"]  # not cfg: the default is `service` itself
            assert np.all(other <= now * 1.1) and np.all(now <= base["C"] * (1 + TOL)), (i, scope)


def test_partial_cut_bends_only_levers_between_zero_and_one(setup):
    cfg, table, grid = setup
    a1, a2, a3 = (cfg["scenarios"]["allied"][a] for a in ("A1", "A2", "A3"))
    flag = lambda mode, c=cfg: c | {"model": c["model"] | {"partial_cut": mode}}
    p = values(table)
    assert cfg["model"]["partial_cut"] == "linear" and p["scenario.partial_exponent"] > 1
    base = china.simulate(p, cfg, grid)
    run = lambda c, c_a, g=None: china.simulate(p if g is None else {**p, "scenario.partial_exponent": g}, c, grid, c_a, base=base)["C"]
    no_flag = cfg | {"model": {k: v for k, v in cfg["model"].items() if k != "partial_cut"}}
    assert all(np.array_equal(run(no_flag, a), run(cfg, a)) for a in (a1, a2, a3))  # a config without the key is linear
    for mode in ("service", "convex"):
        c = flag(mode)
        assert np.array_equal(china.simulate(p, c, grid)["C"], base["C"]) and np.array_equal(run(c, {k: 0.0 for k in a3}), base["C"])
        for a in (a1, a2, a3, {"JP": 1.0}, {"tool:litho": 1.0}):
            assert np.array_equal(run(c, a, 1.0), run(cfg, a))  # an exponent of 1 is the linear model
        for g in (2.0, 3.0):
            assert np.array_equal(run(c, a2, g), run(cfg, a2)) and np.array_equal(run(c, a3, g), run(cfg, a3))  # full cuts untouched
        lin, two, three = run(cfg, a1), run(c, a1, 2.0), run(c, a1, 3.0)
        assert np.all(lin <= two + TOL) and np.all(two <= three + TOL) and np.all(three <= base["C"] + TOL) and lin[-1] < two[-1] < three[-1]
    # the service fade of a lever at 0.3 with exponent 2 is that of a lever at 0.09; the CHIPS lever and part imports stay linear
    first, end = cut_window(grid, p, cfg)
    for mode, classes in (("service", ("service",)), ("convex", ("tool", "service"))):
        by_class = variant_cfg(flag(mode), "leak_by_class")
        eff = lambda **on: {
            **p,
            "scenario.partial_exponent": 2.0,
            **{f"scenario.cut_effectiveness.{k}": float(on.get(k, 0)) for k in ("tool", "part", "service")},
        }
        sim = lambda c, q, f: china.simulate(q, c, grid, {"US": f, "NL": f}, base=base)["C"]
        q = eff(**{k: 1 for k in classes})
        assert np.allclose(sim(by_class, q, 0.3), sim(variant_cfg(cfg, "leak_by_class"), q, 0.09), rtol=1e-12)
        assert sim(by_class, q, 0.3)[end - 1] < base["C"][end - 1]
        rest = eff(**{k: 1 for k in ("tool", "part", "service") if k not in classes})
        assert np.array_equal(sim(by_class, rest, 0.3), sim(variant_cfg(cfg, "leak_by_class"), rest, 0.3))
    assert np.array_equal(run(flag("convex"), {"CHIPS": 0.3}, 3.0), run(cfg, {"CHIPS": 0.3})) and run(cfg, {"CHIPS": 0.3})[end - 1] < base["C"][end - 1]


def test_partial_cut_never_raises_compute_and_a_larger_lever_never_helps_across_draws(setup, draws):
    cfg, table, grid = setup
    a2 = cfg["scenarios"]["allied"]["A2"]
    for i, p in enumerate(draws[:12]):
        assert 1 <= p["scenario.partial_exponent"] <= 3
        base = china.simulate(p, cfg, grid)
        for mode in ("service", "convex"):
            c = cfg | {"model": cfg["model"] | {"partial_cut": mode}}
            run = lambda f, q=p: china.simulate(q, c, grid, {k: f * x for k, x in a2.items()}, base=base)["C"]
            assert np.array_equal(run(0.0), base["C"])
            assert np.array_equal(run(1.0), china.simulate(p, cfg, grid, a2, base=base)["C"])
            prev = base["C"]
            for f in (0.1, 0.3, 0.6, 0.9, 1.0):  # up to the timing effect the linear model has between cuts
                now = run(f)
                assert np.all(now <= prev * (1 + 2e-3)) and np.all(now <= base["C"] * (1 + TOL)), (i, mode, f)
                prev = now
            # the bent cut is never deeper than the linear one, and a higher exponent never deepens it
            lin = china.simulate(p, cfg, grid, {k: 0.3 * x for k, x in a2.items()}, base=base)["C"]
            assert np.all(lin <= run(0.3) * (1 + 2e-3)) and np.all(run(0.3) <= run(0.3, {**p, "scenario.partial_exponent": 3.0}) * (1 + 2e-3)), (i, mode)


def test_west_soften_path_typed_is_nested_in_the_line_and_never_softer(setup, draws):
    """Recovery debate. Under line the typed rows are not read. With every row at the common value and no delay, typed is the line
    exactly. At the same full times the delay never delivers more; zero cut is the baseline; a deeper cut is never less short."""
    cfg, table, grid = setup
    assert cfg["model"]["west_soften_path"] == "typed" and cfg["model"]["west_soften_cap"] == "supply"
    sweeping = cfg["scenarios"]["retaliation"]["sweeping"]
    cfg = variant_cfg(cfg, "west_sub_sum")  # the path alone: under west_sub_budget limit the delayed inputs also differ from the line in what the limit covers
    line = variant_cfg(cfg, "west_soften_line")
    own = [k for k in table.index if k.endswith(".soften_full_q") and k != "west.soften_full_q"]
    delayed = cfg["west"]["sites"]["soften_delayed"]
    assert own and all(f"west.{j}.soften_full_q" in own for j in delayed)  # a delay only where the input has its own row
    for i, p in enumerate(draws[:10]):
        base = west.simulate(p, cfg, grid)
        flat = west.simulate(p, line, grid, sweeping, base=base)
        moved = p | {k: 1.0 for k in own} | {"west.soften_delay": 0.9}
        assert np.array_equal(west.simulate(moved, line, grid, sweeping, base=base)["C"], flat["C"])  # line: rows not read
        same = p | {k: p["west.soften_full_q"] for k in own}
        assert np.array_equal(west.simulate(same | {"west.soften_delay": 0.0}, cfg, grid, sweeping, base=base)["C"], flat["C"]), i
        late = west.simulate(same, cfg, grid, sweeping, base=base)  # the delay alone
        assert all(np.all(late["short"][j] >= flat["short"][j] - TOL) for j in sweeping), i
        assert all(np.array_equal(late["short"][j], flat["short"][j]) for j in sweeping if j not in delayed), i
        assert np.array_equal(west.simulate(p, cfg, grid, {j: 0.0 for j in sweeping}, base=base)["C"], base["C"])
        full, half = (west.simulate(p, cfg, grid, {j: x for j in sweeping}, base=base) for x in (1.0, 0.5))
        assert np.all(full["C"] <= base["C"] * 1.05), i  # banked stock (west.py docstring): at most 4.7% in 1,000 draws of the default; 6.3% under line
        assert all(np.all(full["short"][j] >= half["short"][j] - TOL) for j in sweeping), i


def test_west_soften_path_typed_gives_the_stated_share(setup):
    """share(k) = clip((k / full_q - delay) / (1 - delay), 0, 1): full_q the input's own row where it has one, a delay only for
    the inputs in west.sites.soften_delayed."""
    cfg, table, grid = setup
    cfg = variant_cfg(cfg, "west_outbid_capped")  # outbidding under the limit, so the share is the limit's alone (block OBC: test_obc.py)
    names = ("electronics", "battery", "dy_magnet")
    soft = {
        f"west.{j}.{k}": v
        for j in names
        for k, v in {"china_share": 0.7, "sub_cover": 0.0, "outbid": 1.0, "alpha": 1.0, "resp_lag_q": 0.0, "reroute": 0.0, "pre_cut": 0.0}.items()
    }
    soft |= {"west.battery.site_alt": 0.0, "west.battery.spare_china": 1.0, "west.electronics.spare_china": 1.0, "west.spare_china_share": 1.0}
    soft |= {"west.dy_magnet.design_out": 0.0} | _dy_share(table, 0.7)  # redesign is outside the limit (west_design)
    p = values(
        table, soft | {"west.soften_full_q": 20.0, "west.electronics.soften_full_q": 8.0, "west.dy_magnet.soften_full_q": 16.0, "west.soften_delay": 0.25}
    )
    cut_step = cut_window(grid, p, cfg)[0]
    cut = {j: 1.0 for j in names}
    short = {v: west.simulate(p, c, grid, cut)["short"] for v, c in (("typed", cfg), ("line", variant_cfg(cfg, "west_soften_line")))}
    share = lambda k, full, wait: min(1.0, max(0.0, (k / full - wait) / (1 - wait)))
    for k in (0, 1, 2, 4, 6, 8, 12, 16):
        at = cut_step + k * grid.spq
        for j, (full, wait) in {"electronics": (8.0, 0.0), "battery": (20.0, 0.0), "dy_magnet": (16.0, 0.25)}.items():
            assert short["typed"][j][at] == pytest.approx(0.7 * (1 - share(k, full, wait)), abs=1e-9), (j, k)
            assert short["line"][j][at] == pytest.approx(0.7 * (1 - k / 20.0), abs=1e-9), (j, k)


def test_infinite_stocks_stress_case_reaches_every_stock_row(setup):
    """west_stock own reads west.transformer.stock_own in place of stock_months: the stress case must set it too, or
    'infinite stocks' leaves transformers with the drawn buffer and the West still loses compute through them."""
    cfg, table, grid = setup
    from model.scenarios import _matching

    spec = cfg["stress"]["removals"]["infinite stocks"]
    over = {k: float(spec["value"]) for k in _matching(table, spec["suffixes"])}
    assert all(k in over for k in table.index if k.endswith(".stock_own"))
    names, draws = sample(table, 6, 1, common=cfg["stochastic"]["common"])
    for x in draws:
        p = values(table, {**dict(zip(names, x)), **over})
        base = west.simulate(p, cfg, grid)
        cut = west.simulate(p, cfg, grid, cfg["scenarios"]["retaliation"]["sweeping"], base=base)
        assert np.all(cut["C"] >= base["C"] * (1 - 1e-9))


def test_west_site_alt_fills_what_the_time_cap_holds_back_at_full_response(setup):
    """A full supply response (alpha 1) leaves no cut after its lag, but under west_soften_cap the cut still bites until the
    cap ends. The UPS alternative used to switch off there (it tested the softened cut), so alpha 1 did worse than 0.99."""
    cfg, table, grid = setup
    hard = {
        "west.battery.china_share": 0.8,
        "west.battery.sub_cover": 0.0,
        "west.battery.outbid": 0.0,
        "west.battery.stock_months": 0.5,
        "west.battery.supply_own": 1.0,
        "west.battery.resp_lag_q": 2,
        "west.battery.site_alt": 1.0,
        "west.battery.site_alt_lag_q": 0,
        "west.soften_full_q": 40,
        "west.battery.q_site": 0.05,
        "west.site_gate_ratio": 0.8,
    }

    def low(alpha):
        p = values(table, hard | {"west.battery.alpha": alpha})
        base = west.simulate(p, cfg, grid)
        return (west.simulate(p, cfg, grid, {"battery": 1.0}, base=base)["P_site"] / base["P_site"]).min()

    assert low(1.0) >= low(0.99) - TOL


def test_west_sub_budget_counts_planned_diversification_against_the_mineral_limit(setup, draws):
    """Divers debate. west_sub_budget limit: for an input in west.sites.soften_delayed no more than the limit's share of the Chinese
    supply at the cut date is back, planned or made up; sum gives 1 - (1 - planned)(1 - limit). Other inputs keep sum under both.
    limit is never softer than sum, does not move the baseline, and is not read under west_soften_path line."""
    cfg, table, grid = setup
    from model.core import ramp

    assert cfg["model"]["west_sub_budget"] == "limit"
    cfg = variant_cfg(cfg, "west_outbid_capped")  # outbidding under the limit, so the share is the limit's alone (block OBC: test_obc.py)
    old = variant_cfg(cfg, "west_sub_sum")
    names = ("electronics", "battery", "dy_magnet")
    soft = {
        f"west.{j}.{k}": v
        for j in names
        for k, v in {
            "china_share": 0.7,
            "sub_cover": 0.6,
            "sub_end_yr": 2030,
            "outbid": 1.0,
            "alpha": 1.0,
            "resp_lag_q": 0.0,
            "reroute": 0.0,
            "pre_cut": 0.0,
        }.items()
    }
    soft |= {
        "west.battery.site_alt": 0.0,
        "west.battery.spare_china": 1.0,
        "west.electronics.spare_china": 1.0,
        "west.spare_china_share": 1.0,
        "west.dy_magnet.design_out": 0.0,
    } | _dy_share(table, 0.7)
    p = values(
        table, soft | {"west.soften_full_q": 20.0, "west.electronics.soften_full_q": 8.0, "west.dy_magnet.soften_full_q": 16.0, "west.soften_delay": 0.25}
    )
    cut_step = cut_window(grid, p, cfg)[0]
    short = {v: west.simulate(p, c, grid, {j: 1.0 for j in names})["short"] for v, c in (("limit", cfg), ("sum", old))}
    china = lambda t: 0.7 * (1 - 0.6 * ramp(grid.year[t], p["west.battery.sub_start_yr"], 2030, 0.0, 1.0))
    share = lambda k, full, wait: min(1.0, max(0.0, (k / full - wait) / (1 - wait)))
    for k in (0, 1, 2, 4, 6, 12, 15):
        at = cut_step + k * grid.spq
        for j, (full, wait) in {"electronics": (8.0, 0.0), "battery": (20.0, 0.0), "dy_magnet": (16.0, 0.25)}.items():
            added = china(at) * (1 - share(k, full, wait))
            assert short["sum"][j][at] == pytest.approx(added, abs=1e-9), (j, k)
            assert short["limit"][j][at] == pytest.approx(china(cut_step) * (1 - share(k, full, wait)) if j == "dy_magnet" else added, abs=1e-9), (j, k)
    sweeping, line = cfg["scenarios"]["retaliation"]["sweeping"], variant_cfg(cfg, "west_soften_line")
    for i, p in enumerate(draws[:12]):
        base = west.simulate(p, cfg, grid)
        assert np.array_equal(west.simulate(p, old, grid)["C"], base["C"]), i
        assert np.array_equal(west.simulate(p, cfg, grid, {j: 0.0 for j in sweeping}, base=base)["C"], base["C"]), i
        new, was = (west.simulate(p, c, grid, sweeping, base=base) for c in (cfg, old))
        assert all(np.all(new["short"][j] >= was["short"][j] - TOL) for j in sweeping), i
        assert np.all(new["C"] <= base["C"] * 1.05), i  # banked stock (west.py docstring)
        assert np.array_equal(
            west.simulate(p, line, grid, sweeping, base=base)["C"], west.simulate(p, variant_cfg(line, "west_sub_sum"), grid, sweeping, base=base)["C"]
        ), i


def test_west_floor_unsourced_keeps_placeholder_ratios_from_slowing_the_baseline(setup, draws):
    """Divers debate. west_floor unsourced: an input with no supply_own row has at least what the baseline orders, so its
    supply_ratio0 cannot hold the baseline back; with ample supply the floor does nothing. A zero cut is the baseline."""
    cfg, table, grid = setup
    assert cfg["model"]["west_floor"] == "unsourced"
    old = variant_cfg(cfg, "west_floor_in_gate")
    sites = cfg["west"]["sites"]
    used = [j for v in [sites["site"], *sites["sources"].values(), *sites["hardware"].values()] for j in v]
    loose = [j for j in used if f"west.{j}.supply_own" not in table.index and j not in sites["in_gate"]]
    assert set(loose) == {"dy_magnet", "gallium", "germanium", "faraday", "tungsten"}
    ends = [values(table, {f"west.{j}.supply_ratio0": r for j in loose} | {"west.supply_slack": 1.0}) for r in (0.3, 3.0)]
    low, high = (west.simulate(p, cfg, grid) for p in ends)
    assert np.allclose(low["C"], high["C"], rtol=1e-12) and not set(low["bind"]) & set(loose)
    assert west.simulate(ends[0], old, grid)["C"][-1] < 0.9 * low["C"][-1]  # in_gate: the same ratios bind
    assert np.allclose(west.simulate(ends[1], old, grid)["C"], high["C"], rtol=1e-12)  # with ample supply the floor does nothing
    sweeping = cfg["scenarios"]["retaliation"]["sweeping"]
    for i, p in enumerate(draws[:12]):
        base = west.simulate(p, cfg, grid)
        assert np.all(base["C"] >= west.simulate(p, old, grid)["C"] * (1 - 1e-6)) and not set(base["bind"]) & set(loose), i
        assert np.array_equal(west.simulate(p, cfg, grid, {j: 0.0 for j in sweeping}, base=base)["C"], base["C"]), i
        full, half = (west.simulate(p, cfg, grid, {j: x for j in sweeping}, base=base) for x in (1.0, 0.5))
        assert np.all(full["C"] <= base["C"] * 1.05), i  # banked stock (west.py docstring)
        assert all(np.all(full["short"][j] >= half["short"][j] - TOL) for j in sweeping), i


def test_west_design_out_is_outside_the_time_limit_after_its_own_lag(setup, draws):
    """Divers debate. west_design outside: after design_lag_q redesign takes its share off the cut whatever the limit allows;
    inside, the limit holds it back with the rest. Outside is never shorter, and the same before the lag and without redesign."""
    cfg, table, grid = setup
    assert cfg["model"]["west_design"] == "outside"
    old = variant_cfg(cfg, "west_design_inside")
    hard = {
        f"west.dy_magnet.{k}": v
        for k, v in {
            "china_share": 0.6,
            "sub_cover": 0.0,
            "pre_cut": 0.0,
            "alpha": 0.0,
            "outbid": 0.0,
            "design_out": 0.5,
            "design_lag_q": 4,
            "soften_full_q": 40.0,
        }.items()
    } | {"west.soften_delay": 0.5}
    hard |= _dy_share(table, 0.6)
    p = values(table, hard)
    cut_step = cut_window(grid, p, cfg)[0]
    out, ins = (west.simulate(p, c, grid, {"dy_magnet": 1.0})["short"]["dy_magnet"] for c in (cfg, old))
    for k in (0, 2, 3):
        assert out[cut_step + k * grid.spq] == pytest.approx(0.6) == pytest.approx(ins[cut_step + k * grid.spq]), k
    for k in (4, 8, 12):  # inside the delay: the limit gives nothing back, redesign half
        assert out[cut_step + k * grid.spq] == pytest.approx(0.3) and ins[cut_step + k * grid.spq] == pytest.approx(0.6), k
    none = west.simulate(p | {"west.dy_magnet.design_out": 0.0}, cfg, grid, {"dy_magnet": 1.0})["short"]["dy_magnet"]
    assert np.array_equal(none, west.simulate(p | {"west.dy_magnet.design_out": 0.0}, old, grid, {"dy_magnet": 1.0})["short"]["dy_magnet"])
    sweeping = cfg["scenarios"]["retaliation"]["sweeping"]
    for i, p in enumerate(draws[:12]):
        base = west.simulate(p, cfg, grid)
        new, was = (west.simulate(p, c, grid, sweeping, base=base) for c in (cfg, old))
        assert all(np.all(new["short"][j] <= was["short"][j] + TOL) for j in sweeping), i
        assert np.all(new["C"] <= base["C"] * 1.05), i  # banked stock (west.py docstring)


def test_growth_phase_two_is_the_constant_rate_at_a_share_of_one_and_slower_after_the_break(setup):
    """growth_phase two (the default since debate 29); a later share of 1 (or a break past the end) is the constant rate bit for bit, with the
    slip variants, HBM-only and chip-only growth too; before the break nothing changes; after it the rates are the share."""
    cfg, table, grid = setup
    cfg = hbm_all(cfg)  # block CGH: the rule this test was written for (chip_growth_hbm all; see tests/test_chip_growth_hbm.py)
    assert cfg["model"]["growth_phase"] == "two"
    cfg0, cfg = cfg, variant_cfg(cfg, "growth_constant")
    two = lambda c: c | {"model": c["model"] | {"growth_phase": "two"}}
    names, draws = sample(table, 3, 7)
    for spec in ("default", "growth_hbm_only", "growth_chip", "growth_slip", "growth_slip_tools", "no_growth"):
        off = variant_cfg(cfg, spec) | {"model": variant_cfg(cfg, spec)["model"] | {"growth_phase": "constant"}}
        for x in [{}] + [dict(zip(names, d)) for d in draws]:
            for same in ({"conv.growth_late_share": 1.0}, {"conv.growth_break_yr": 2036.0}):
                p = values(table, x | same)
                base, base2 = china.simulate(p, off, grid), china.simulate(p, two(off), grid)
                assert np.array_equal(base["C"], base2["C"]), spec
                for a in ("A2", "A3"):
                    c_a = off["scenarios"]["allied"][a]
                    assert np.array_equal(china.simulate(p, off, grid, c_a, base=base)["C"], china.simulate(p, two(off), grid, c_a, base=base2)["C"]), spec
    on = cfg0
    p = values(table, {"conv.growth_break_yr": 2031.0, "conv.growth_late_share": 0.25})
    a, b = china.simulate(p, cfg, grid), china.simulate(p, on, grid)
    brk = int(np.flatnonzero(grid.year >= 2031.0)[0])
    assert np.array_equal(a["made"][: brk + 1], b["made"][: brk + 1]) and np.all(b["made"][brk + 1 :] < a["made"][brk + 1 :])
    g, late = 1 + p["conv.chip_growth_q"], 1 + 0.25 * p["conv.chip_growth_q"]
    assert np.isclose(b["made"][-1] / b["chip_rate"][-1], g ** (brk * grid.dt_q) * late ** ((grid.n - 1 - brk) * grid.dt_q))
    none = china.simulate(values(table, {"conv.growth_break_yr": 2031.0, "conv.growth_late_share": 0.0}), variant_cfg(on, "growth_chip"), grid)
    assert np.allclose(none["made"][brk:] / none["chip_rate"][brk:], g ** (brk * grid.dt_q))  # a share of 0: per-chip compute is flat


def test_growth_phase_two_leaves_zero_cut_at_baseline_and_no_cut_above_it(setup):
    cfg, table, grid = setup
    names, draws = sample(table, 4, 11)
    zero_cut = {lever: 0.0 for lever in ("US", "NL", "JP", "CHIPS")}
    # demand_response on (block DR) under response_cap held (FX16): the response's chips never take the stock above the baseline's at
    # any step. Under the rule before (FX11's cap at the step the chips enter; FX15's finding) the chips short earlier retire before the
    # response's chips (retire_mode lifetime here), so the stock passed the baseline's once they had: draw 0 here under A1, +0.042% at
    # step 35; seed 12's draw 38 under A2, +0.62%.
    for spec in ("default", "growth_slip", "growth_slip_tools", "imports_untouched", "fixed_life", "used_compute"):
        on = variant_cfg(cfg, spec)  # the default keeps old chips under scarcity; fixed_life does not
        on = on | {"model": on["model"] | {"growth_phase": "two"}}
        assert on["model"]["demand_response"] == "on" and on["model"]["response_cap"] == "held"
        for x in [{}] + [dict(zip(names, d)) for d in draws]:
            p = values(table, x)
            base = china.simulate(p, on, grid)
            assert np.array_equal(china.simulate(p, on, grid, zero_cut, base=base)["C"], base["C"])
            last = base["C"]
            for a in ("A1", "A2"):  # the same levers cut further never leave more compute
                o = china.simulate(p, on, grid, on["scenarios"]["allied"][a], base=base)
                c = o["C"]
                assert np.all(c <= last * (1 + 2e-3)) and np.all(c <= base["C"] * (1 + TOL)), (spec, a)
                assert np.all(o["N_Z"] <= base["N_Z"] * (1 + 1e-12)), (spec, a)  # FX16: the stock never above the baseline's
                last = c
            a3 = china.simulate(p, on, grid, on["scenarios"]["allied"]["A3"], base=base)
            assert all(np.all(a3[k] <= base[k] * (1 + TOL)) for k in ("C", "C_used") if k in base)
            if "slip" in spec:  # a larger tool share of the growth never gives more compute
                part, full = (
                    china.simulate(values(table, x | {"conv.chip_growth_tool_share": s}), on, grid, on["scenarios"]["allied"]["A2"], base=base)["C"]
                    for s in (0.5, 1.0)
                )
                assert np.all(full <= part * (1 + TOL)) and np.all(part <= base["C"] * (1 + TOL))


def test_west_gate_shape_neutral_values_are_the_constant_rate_and_the_ceiling_holds(setup, draws):
    """Westflat debate. west_gate_shape ceiling (the default since): a ceiling out of reach is the constant rate bit for bit (two: a share of 1 or a break past
    the end); planned and energized power never pass the ceiling, with or without a cut; a draw under it is untouched, a draw
    over it keeps its start and grows more slowly."""
    cfg, table, grid = setup
    assert cfg["model"]["west_gate_shape"] == "ceiling" and cfg["variants"]["spec_v1"]["west_gate_shape"] == "constant"
    top, two, cfg = cfg, variant_cfg(cfg, "west_gate_two"), variant_cfg(cfg, "west_gate_constant")
    sweeping = cfg["scenarios"]["retaliation"]["sweeping"]
    capped = 0
    for i, p in enumerate(draws[:16]):
        base = west.simulate(p, cfg, grid)
        cut = west.simulate(p, cfg, grid, sweeping, base=base)
        for c, same in ((top, {"west.gate_ceiling": 1e3}), (two, {"west.gate_late_share": 1.0}), (two, {"west.gate_break_yr": 2036.0})):
            b = west.simulate(p | same, c, grid)
            assert np.array_equal(b["C"], base["C"]) and np.array_equal(b["gate"], base["gate"]), i
            assert np.array_equal(west.simulate(p | same, c, grid, sweeping, base=b)["C"], cut["C"]), i
        b = west.simulate(p, top, grid)
        reach = min(1.0, p["west.site_gate_ratio"])
        planned = lambda out: p["west.P_W0"] + reach * out["gate"].sum() * grid.dt_q
        limit = p["west.gate_ceiling"] * p["west.P_W0"]
        assert planned(b) <= limit * (1 + TOL) and b["gate"][0] == base["gate"][0], i
        for out in (b, west.simulate(p, top, grid, sweeping, base=b)):
            assert out["P_W"].max() <= limit * (1 + TOL), i
        if planned(base) <= limit:
            assert np.array_equal(b["C"], base["C"]), i
        else:
            capped += 1
            assert planned(b) == pytest.approx(limit, rel=1e-6) and np.all(b["gate"][1:] < base["gate"][1:]), i
            assert np.all(b["C"] <= base["C"] * (1 + TOL)), i
    assert 0 < capped < 16  # both kinds of draw were seen
    p = draws[0] | {"west.gate_growth": 0.05, "west.gate_break_yr": 2031.0, "west.gate_late_share": 0.25}
    a, b = west.simulate(p, cfg, grid)["gate"], west.simulate(p, two, grid)["gate"]
    brk = int(np.flatnonzero(grid.year >= 2031.0)[0])
    assert np.array_equal(a[: brk + 1], b[: brk + 1]) and np.all(b[brk + 1 :] < a[brk + 1 :])
    assert np.allclose(b[brk + 1 :] / b[brk:-1], (1 + 0.25 * 0.05) ** grid.dt_q)


def test_west_gate_shape_leaves_zero_cut_at_baseline_and_retaliation_within_the_banked_limit(setup, draws):
    cfg, table, grid = setup
    sweeping = cfg["scenarios"]["retaliation"]["sweeping"]
    for spec in ("default", "west_gate_two"):
        for extra in ("default", "no_west_hardware", "west_floor_in_gate", "scarce_life_both"):
            c = variant_cfg(variant_cfg(cfg, spec), extra)
            for i, p in enumerate(draws[:12]):
                base = west.simulate(p, c, grid)
                assert np.array_equal(west.simulate(p, c, grid, {j: 0.0 for j in sweeping}, base=base)["C"], base["C"]), (spec, extra, i)
                last = base["C"]
                for depth in (0.5, 1.0):  # a deeper cut never leaves more, beyond the banked-stock limit (west.py docstring)
                    cut = west.simulate(p, c, grid, {j: depth for j in sweeping}, base=base)["C"]
                    assert np.all(cut <= base["C"] * 1.06) and cut.sum() <= min(base["C"].sum(), last.sum()) * 1.005, (spec, extra, i, depth)
                    last = cut


def test_west_cut_that_removes_no_supply_is_the_baseline_under_every_gate_shape(setup, draws):
    """Westflat debate. With all of an input's Chinese supply already withheld (pre_cut 1) a cut on it takes nothing, from normal supply
    or from spare capacity, whatever the gate's path does to the split between the two. Before the fix a cut took the whole Chinese
    share of spare, which showed wherever orders passed demand0 x the gate (a slow gate: the ceiling, or gate_growth at 0 or below)."""
    cfg, table, grid = setup
    sweeping = cfg["scenarios"]["retaliation"]["sweeping"]
    tight = {"west.supply_slack": 1.0, "west.spare_china_share": 1.0}
    for spec in ("default", "west_gate_two", "west_gate_constant"):
        for extra in ("default", "no_west_hardware", "west_floor_in_gate", "west_soften_cap_response", "west_no_soften_cap"):
            c = variant_cfg(variant_cfg(variant_cfg(cfg, spec), extra), "no_sunset")
            for i, p in enumerate(draws[:4]):
                for slow in ({}, {"west.gate_growth": -0.02}):
                    own = {
                        f"west.{j}.{k}": 1.0 for j in sweeping for k in ("supply_own", "spare_china")
                    }  # every input outside the floor, all its spare Chinese
                    for q in (p | slow | tight, p | slow | tight | own):
                        q = q | {f"west.{j}.pre_cut": 1.0 for j in sweeping}
                        base = west.simulate(q, c, grid)
                        for c_z in [sweeping] + [{j: 1.0} for j in ("dy_magnet", "battery", "electronics", "gallium")]:
                            assert np.array_equal(west.simulate(q, c, grid, c_z, base=base)["C"], base["C"]), (spec, extra, i, list(c_z))
    j, hard = (
        "dy_magnet",
        TIGHT
        | {
            f"west.dy_magnet.{k}": v
            for k, v in {
                "china_share": 0.8,
                "sub_cover": 0.0,
                "outbid": 0.0,
                "alpha": 0.0,
                "stock_months": 1.0,
                "supply_ratio0": 1.0,
                "supply_own": 1.0,
                "spare_china": 1.0,
            }.items()
        },
    )
    hard |= _dy_share(table, 0.8)
    for spec in ("default", "west_gate_two", "west_gate_constant"):  # the case that showed it; half the supply withheld still leaves a loss
        c = variant_cfg(_sites_cfg(cfg), spec)
        loss = []
        for pre in (0.0, 0.5, 1.0):
            p = values(table, hard | {"west.gate_growth": 0.0, "west.goes.reroute": 0.0, "west.dy_magnet.pre_cut": pre})
            base = west.simulate(p, c, grid)
            loss.append(np.log(west.simulate(p, c, grid, {j: 1.0}, base=base)["C"] / base["C"]).sum())
        assert loss[0] < loss[1] < -0.05 and loss[2] == 0.0, (spec, loss)


def test_a_growth_break_before_the_start_is_a_break_at_the_start(setup):
    """Review 7: a break year before the first quarter rescaled the t=0 calibration (HBM capacity per tool, compute per chip and the
    West gate all started below their rows). It is now the late rate from the first quarter, with t=0 as calibrated."""
    cfg, table, grid = setup
    on = cfg | {"model": cfg["model"] | {"growth_phase": "two"}}
    at_start = china.simulate(values(table, {"conv.growth_break_yr": 2027.0}), on, grid)
    for year in (2026.0, 2020.0):
        before = china.simulate(values(table, {"conv.growth_break_yr": year}), on, grid)
        for key in ("C", "chip_rate", "made"):
            assert np.array_equal(before[key], at_start[key])
    two = variant_cfg(cfg, "west_gate_two")
    w_start = west.simulate(values(table, {"west.gate_break_yr": 2027.0}), two, grid)
    w_before = west.simulate(values(table, {"west.gate_break_yr": 2020.0}), two, grid)
    assert np.array_equal(w_before["gate"], w_start["gate"]) and np.array_equal(w_before["C"], w_start["C"])
    assert w_start["gate"][0] == pytest.approx(values(table)["west.gate0"] * values(table)["west.P_W0"])


@pytest.mark.parametrize(
    "spec",
    [
        "default",
        "no_west_hardware",
        "no_sunset",
        "west_supply_common",
        "west_supply_own_net",
        "west_no_outbid_short",
        "west_outbid_market",
        "west_outbid_lagged",
        "west_idle_deferred",
        "west_no_ups_alt",
        "west_demand_gate",
        "west_gate_spare_relative",
        "west_stock_common",
        "west_upkeep_darken",
        "west_no_soften_cap",
        "west_soften_cap_response",
        "west_soften_line",
        "west_sub_sum",
        "west_floor_in_gate",
        "west_design_inside",
        "west_gate_constant",
        "west_gate_two",
    ],
)
def test_west_cut_with_nothing_chinese_behind_it_is_the_baseline(setup, draws, spec):
    """Review 7. A cut on an input with no Chinese share of normal supply (or all of it already withheld) and no Chinese share of
    spare removes nothing, so the West stays at the baseline bit for bit. Before the fix west_soften_cap supply held back all
    capacity above demand0 x the gate, including what the baseline itself orders there (replacements on a growing base, a slow
    gate): a cut on cells with no Chinese cell cost up to 16% of compute. Now the spare the baseline uses loses its Chinese part only."""
    cfg, table, grid = setup
    cfg = variant_cfg(cfg, spec)
    names = ("battery", "pv", "electronics", "gallium", "transformer")
    no_spare = {k: 0.0 for k in table.index if k.endswith(".spare_china")} | {"west.spare_china_share": 0.0}
    cases = (
        {f"west.{j}.china_share": 0.0 for j in names} | no_spare,
        {f"west.{j}.pre_cut": 1.0 for j in names} | {k: 1.0 for k in no_spare},  # all withheld already: the spare too
        {f"west.{j}.china_share": 0.0 for j in names} | no_spare | {"west.gate_growth": -0.02},
    )
    for i, p in enumerate(draws[:3]):
        for case in cases:
            q = p | _twins(case, p)  # the twins too (D-HC-68: electronics under ai_board)
            base = west.simulate(q, cfg, grid)
            for c_z in [{j: 1.0} for j in names] + [{j: 1.0 for j in names}, {j: 0.5 for j in names}]:
                cut = west.simulate(q, cfg, grid, c_z, base=base)
                assert np.array_equal(cut["C"], base["C"]) and np.array_equal(cut["P_W"], base["P_W"]), (spec, i, list(c_z))
            assert np.array_equal(west.simulate(q, cfg, grid, {"battery": 1.0})["C"], base["C"]), (spec, i)  # and without a base handed in


def test_west_cut_takes_only_the_chinese_part_of_the_spare_the_baseline_uses(setup, draws):
    """Review 7. With no Chinese share of normal supply, a cut on cells costs nothing at a Chinese share of spare of 0, and no less
    at a share of 1 than at 0.5: what it withholds of the supply the baseline orders is the Chinese part and no more."""
    cfg, table, grid = setup
    assert cfg["model"]["west_soften_cap"] == "supply"
    bites = 0
    for i, p in enumerate(draws[:12]):
        q = p | {"west.battery.china_share": 0.0, "west.battery.site_alt": 0.0}
        base = west.simulate(q, cfg, grid)  # the baseline reads neither row
        none, half, full = (west.simulate(q | {"west.battery.spare_china": s}, cfg, grid, {"battery": 1.0}, base=base)["C"] for s in (0.0, 0.5, 1.0))
        assert np.array_equal(none, base["C"]), i
        assert half.sum() <= base["C"].sum() * (1 + TOL) and full.sum() <= half.sum() * (1 + 1e-6), i
        bites += full.sum() < base["C"].sum() * (1 - 1e-4)
    assert bites > 0  # Chinese spare that the baseline uses does go with a cut


def test_west_stock_dep_is_off_by_default_nested_in_the_old_rule_and_never_softer(setup, draws):
    """Magnet debate. west_stock_dep: magnet stocks are those of the share of sites that need magnets (china_share / origin_share).
    Off, the row is unread. On, the baseline and a zero cut are unchanged; origin_share = china_share is the old rule exactly;
    over the run a cut never costs less than under the old rule, and never lifts compute past the banked-stock limit. Under
    model.dy_magnet_share joint (hill-climb DY, D221): the flag is stated over a drawn china_share and origin_share; under split
    origin_share is also a factor of china_share."""
    cfg, table, grid = setup
    assert not cfg["model"].get("west_stock_dep")
    cfg = variant_cfg(cfg, "dy_magnet_joint")
    new, D = variant_cfg(cfg, "west_magnet_stock"), "west.dy_magnet."
    sweeping = cfg["scenarios"]["retaliation"]["sweeping"]
    for i, p in enumerate(draws[:12]):
        base = west.simulate(p, cfg, grid)
        old = west.simulate(p, cfg, grid, sweeping, base=base)["C"]
        assert np.array_equal(west.simulate(p | {D + "origin_share": 0.3}, cfg, grid, sweeping, base=base)["C"], old), i
        bnew = west.simulate(p, new, grid)
        assert np.array_equal(bnew["C"], base["C"]), i
        # A zero cut under the flag against the flag's own baseline (D-RS-C2-11): a scenario replays its baseline's orders and need
        # (west._sites), and the flag's baseline orders magnets for a smaller stock. Replaying the flag-off baseline's orders (as this
        # line did) differs wherever magnets bind the baseline late in the run: draw 6 since west.gate0's high end widened (gate0 0.23).
        assert np.array_equal(west.simulate(p, new, grid, {j: 0.0 for j in sweeping}, base=bnew)["C"], bnew["C"]), i
        assert np.array_equal(west.simulate(p | {D + "origin_share": p[D + "china_share"]}, new, grid, sweeping)["C"], old), i
        full, half = (west.simulate(p, new, grid, {j: x for j in sweeping}) for x in (1.0, 0.5))
        assert full["C"].sum() <= old.sum() * (1 + 1e-9) and np.all(full["C"] <= base["C"] * 1.05), i  # banked stock (west.py docstring)
        assert all(np.all(full["short"][j] >= half["short"][j] - TOL) for j in sweeping), i


def test_west_stock_dep_runs_the_magnet_stock_down_at_the_origin_share(setup):
    """Magnet debate. A quarter of sites need magnets that are 92% Chinese (china_share 0.23), six months of stock, no softener.
    The stock of the sites that need them is gone in the third quarter of a full cut (6 / 0.92 months); set against every
    site's use it would last nine quarters (6 / 0.23 months), so the old rule shows no loss for two years. Under
    model.dy_magnet_share joint (hill-climb DY, D221), where the two rows are drawn apart."""
    cfg, table, grid = setup
    cfg = variant_cfg(cfg, "dy_magnet_joint")
    new, D = variant_cfg(cfg, "west_magnet_stock"), "west.dy_magnet."
    hard = {
        D + k: v
        for k, v in {
            "china_share": 0.23,
            "origin_share": 0.92,
            "sub_cover": 0.0,
            "pre_cut": 0.0,
            "alpha": 0.0,
            "outbid": 0.0,
            "design_out": 0.0,
            "stock_months": 6.0,
            "upkeep": 0.0,
            "soften_full_q": 60.0,
        }.items()
    } | {"west.soften_delay": 0.5, "west.site_gate_ratio": 0.5}
    p = values(table, hard)  # site_gate_ratio 0.5: sites, not power, limit the baseline
    cut, spq = cut_window(grid, p, cfg)[0], grid.spq
    base = west.simulate(p, cfg, grid)
    run, old = (west.simulate(p, c, grid, {"dy_magnet": 1.0}) for c in (new, cfg))
    added = lambda r, k: r["P_site"][cut + (k + 1) * spq] - r["P_site"][cut + k * spq]  # sites finished in quarter k of the cut
    assert (
        run["X"]["dy_magnet"][cut + 2 * spq] == pytest.approx(0.0, abs=1e-9)
        and old["X"]["dy_magnet"][cut + 2 * spq] > 0.5 * base["X"]["dy_magnet"][cut + 2 * spq]
    )
    assert added(run, 0) == pytest.approx(added(base, 0)) and added(run, 3) < 0.8 * added(base, 3)
    assert all(added(old, k) == pytest.approx(added(base, k)) for k in range(8)) and added(old, 10) < 0.9 * added(base, 10)


# --- phase 2: the bill as written -----------------------------------------------------------------------


def test_delay_is_zero_without_a_cut_and_exact_on_a_constant_growth_path():
    from model.phase2 import lag, lag_approx

    c0 = np.exp(0.1 * np.arange(36))
    assert np.allclose(lag(c0 * np.exp(-0.25), c0)[0][10:], 2.5) and np.allclose(lag_approx(c0 * np.exp(-0.25), c0)[10:], 2.5)
    dip = c0.copy()
    dip[3:6] *= 0.8  # a baseline that is not monotone: no cut is still no delay
    assert np.all(lag(dip, dip)[0] == 0)
    d, censored = lag(c0 * 0.5, c0)
    assert censored[:6].all() and not censored[8:].any() and np.all(d > 0)


def test_phase2_scenarios_resolve_and_no_text_cuts_chips(setup):
    from model import phase2

    cfg, table, grid = setup
    allied, retaliation, labels = phase2.specs(cfg)
    assert all("base" not in c and "label" not in c for c in list(allied.values()) + list(retaliation.values()))
    assert [k for k, c in allied.items() if c.get("CHIPS")] == ["S4281+chips"] and "NOT IN BILL TEXT" in labels["S4281+chips"]
    # resist to covered facilities is within S. 4281's reach (3(c)(3)(C), 3(g)(3); FE6, SC2), its implementation contested; alone it is in no text
    assert all(("NOT IN BILL TEXT" if k.endswith("-alone") else "implementation contested") in labels[k] for k, c in allied.items() if c.get("JPX"))
    # phase 3: a sunset stops new actions only, so the House texts run on; the lapse reading is a variant
    assert (
        not any(allied[k]["sunset"] for k in ("S4281", "SA6691", "HouseSub", "HR8170"))
        and allied["HouseSub-lapse"]["sunset"]
        and allied["HR8170-lapse"]["sunset"]
    )
    assert cfg["phase2"]["headlines"] == ["S4281", "S4281-svc"] and all(r != "R4" for _, r in cfg["phase2"]["report"]["headline"])
    assert allied["S4281-svc"]["service:NL"] == 1.0 and allied["S4281"]["service:NL"] == "scenario.service_denial.aligned"
    assert set(retaliation["R2"]) < set(retaliation["R2w"]) and 4 <= len([k for k in retaliation["R2w"] if k != "cascade"]) <= 7


def test_scenario_keys_lag_service_concession_and_off_items(setup):
    """The keys a text carries: a lag delays a lever, a servicing share of 0 leaves only the goods cut, a concession with no
    relief changes nothing and one with full relief ends the cut, and leaving every item of a lever out equals not cutting it."""
    from model import phase2

    cfg, table, grid = setup
    p = values(table, {"scenario.cut_start_q": 2})
    base = china.simulate(p, cfg, grid)
    head = phase2.specs(cfg)[0]["S4281"]
    run = lambda c: china.simulate(p, cfg, grid, c, base=base)["C"]
    full = run(head)
    assert np.all(full <= base["C"] * (1 + 1e-12)) and full[-1] < base["C"][-1]
    late = run({**head, "lag:US": 4.0, "lag:NL": 4.0, "lag:JP": 4.0})
    assert np.array_equal(late[:6], base["C"][:6]) and np.all(late >= full * (1 - 1e-9)) and late[12] > full[12]
    soft = run({**head, "service:US": 0.0, "service:NL": 0.0, "service:JP": 0.0})
    assert np.all(soft >= full * (1 - 1e-9)) and soft[-1] > full[-1]
    assert np.array_equal(run({**head, "concession_q": 3.0, "relief:goods": 0.0, "relief:service": 0.0}), full)
    eased = run({**head, "concession_q": 3.0, "relief:goods": 1.0, "relief:service": 1.0})
    assert np.all(eased >= full * (1 - 1e-9)) and eased[-1] > full[-1]
    from model.scenarios import lever_items

    off = {f"off:{key}": True for key, _ in lever_items(p, cfg, "JP")}
    no_jp = run({**head, "JP": 0})
    assert np.allclose(run({**head, **off, "service:JP": 0.0}), no_jp, rtol=1e-9)


def test_retaliation_shape_depth_breaks_and_sunset(setup):
    from model.west import _retaliation

    cfg, table, grid = setup
    p = values(
        table,
        {
            "scenario.cut_start_q": 2,
            "retal.R1.depth": 0.5,
            "retal.R1.acute_q": 1,
            "retal.R1.acute_relief": 0.4,
            "concession.q": 6,
            "concession.retal_relief": 1.0,
            "retal.cascade": 0.3,
            "retal.R3.depth": 0.5,
        },
    )
    from model import phase2

    _, ret, _ = phase2.specs(cfg)
    c, shape, first, end = _retaliation(p, cfg, grid, {**ret["R1c"], "sunset": False})
    assert c["gallium"] == 0.5 and first == 2 and end == grid.n
    assert shape[1] == 0 and shape[2] == 1 and np.isclose(shape[3], 0.6) and np.isclose(shape[7], 0.6) and shape[8] == 0 and shape[-1] == 0
    c, shape, _, end = _retaliation(p, cfg, grid, {**ret["R3"], "sunset": True})
    assert c == {"node:JP": 0.5} and end < grid.n and shape[end:].sum() == 0
    assert _retaliation(p, cfg, grid, ret["R2w"])[0]["cascade"] == 0.3
    base = west.simulate(p, cfg, grid)
    for name in ("R1", "R2", "R2w", "R3", "R4", "R2c"):
        w = west.simulate(p, cfg, grid, {**ret[name], "sunset": False}, base=base)
        assert np.all(w["C"] <= base["C"] * (1 + 1e-6)), name


def test_memory_tiers_soften_an_hbm_shortfall_and_nest(setup):
    """With no imported HBM and capacity-tier memory worth nothing, the tiers change nothing; worth a full chip, HBM never binds."""
    cfg, table, grid = setup
    off = cfg | {"model": cfg["model"] | {"memory_tiers": False}}
    zero = {
        "mem.import_stock_q": 0.0,
        "mem.import_flow": 0.0,
        "mem.alt_inference_value": 0.0,
        "mem.alt_b_inference_value": 0.0,
        "mem.alt_training_value": 0.0,
        "mem.alt_prefill_share": 0.0,
        "mem.alt_decode_value": 0.0,
    }  # D272 (mem_value share): worth nothing at p = 0, r = 0
    p = values(table, {"hbm.headroom": 0.4, "hbm.backend_headroom": 0.4, **zero})
    a, b = china.simulate(p, cfg, grid), china.simulate(p, off, grid)
    assert np.allclose(a["chip_rate"], b["chip_rate"], rtol=1e-12)
    worth = values(table, {"hbm.headroom": 0.4, "hbm.backend_headroom": 0.4})
    c = china.simulate(worth, cfg, grid)
    # at t=0 the HBM chain binds by construction (headroom 0.4). Phase 7 (Q7): quarter 8, the one this guard used before, is where the
    # chain stops binding once the HBM groups' tools are counted fractionally (model.hbm_whole_tools false), and it stops by quarter 7 with
    # hbm.growth_q's central at 0.16; the floors had kept it binding there
    assert np.all(c["chip_rate"] >= b["chip_rate"] * (1 - 1e-12)) and c["chip_rate"][0] > b["chip_rate"][0]
    full = values(
        table,
        {
            "hbm.headroom": 0.4,
            "hbm.backend_headroom": 0.4,
            "mem.alt_inference_value": 1.0,
            "mem.alt_training_value": 1.0,
            "mem.alt_share_max": 1.0,
            "mem.alt_decode_value": 1.0,
        },
    )  # D272: a full chip at r = 1 under mem_value share
    roomy = values(table, {"hbm.headroom": 50.0, "hbm.backend_headroom": 50.0})
    assert np.allclose(china.simulate(full, cfg, grid)["chip_rate"], china.simulate(roomy, off, grid)["chip_rate"], rtol=1e-9)


def test_series_has_three_measures_and_r0_has_no_west_delay(setup, draws):
    from model import phase2

    cfg, table, grid = setup
    for p in draws[:6]:
        out, info = phase2.series(p, cfg, grid, [("S4281", "R0"), ("S4281", "R2"), ("S4281+chips", "R0"), ("S4281-svc", "R0")])
        r0, r2 = out["S4281", "R0"], out["S4281", "R2"]
        assert len(r0["relative_installed"]) == 31 and all(np.all(r0[f"delay_west_{m}"] == 0) for m in phase2.MEASURES)
        assert np.all(r0["delay_china_installed"] >= -1e-6)
        for m in ("used_trend", "used_flat"):  # idle capacity absorbs part of a cut: never more delay in use than installed
            assert np.all(r0[f"delay_china_{m}"] <= r0["delay_china_installed"] + 1e-6)
        assert np.all(r2["delay_west_installed"] >= -0.5) and np.array_equal(r2["delay_china_installed"], r0["delay_china_installed"])
        assert np.all(out["S4281+chips", "R0"]["delay_china_installed"] >= r0["delay_china_installed"] - 1e-6)
        assert np.all(out["S4281-svc", "R0"]["delay_china_installed"] >= r0["delay_china_installed"] - 1e-6)  # more servicing denied
        assert info["west_stage|R0"] == "none"


# --- phase 3 -------------------------------------------------------------------------------------------------


def test_nonfab_components_nest_the_merged_stream(setup):
    """One stream with the merged stream's size, growth and reach, and nothing rented, is the merged model exactly."""
    cfg, table, grid = setup
    merged = cfg | {"model": cfg["model"] | {"nonfab": "merged"}}
    p = values(
        table,
        {
            "scenario.cut_start_q": 2,
            "conv.import_share": 0.8,
            "conv.import_growth_q": 0.03,
            "scenario.import_reach": 0.5,
            "nonfab.licensed.share": 0.8,
            "nonfab.licensed.growth_q": 0.03,
            "nonfab.licensed.reach": 0.5,
            "nonfab.smuggled.share": 0.0,
            "nonfab.rented.share": 0.0,
            "nonfab.stockpile.share": 0.0,
            "conv.rent_stock0": 0.0,
            "nonfab.compliant.share": 0.0,
            "mem.import_flow": 0.0,
            "mem.import_stock_q": 0.0,
        },
    )
    cut = {"US": 1, "CHIPS": 1}
    for c in (cfg, merged):
        base = china.simulate(p, c, grid)
        c["_out"] = base["C"], china.simulate(p, c, grid, cut, base=base)["C"]
    assert np.allclose(cfg["_out"][0], merged["_out"][0], rtol=1e-12) and np.allclose(cfg["_out"][1], merged["_out"][1], rtol=1e-12)
    del cfg["_out"], merged["_out"]


def test_nonfab_reach_and_the_licensing_concession(setup):
    """The chip lever reaches each stream as far as its reach row; a concession on licensing raises China's compute, by nothing when the step is zero."""
    from model import phase2

    cfg, table, grid = setup
    allied = phase2.specs(cfg)[0]
    p = values(table, {"scenario.cut_start_q": 2, "concession.q": 3, "concession.licensed_add": 0.4})
    base = china.simulate(p, cfg, grid)
    run = lambda c, q=p: china.simulate(q, cfg, grid, c, base=base)
    head, chips, conc = run(allied["S4281"]), run(allied["S4281+chips"]), run(allied["S4281+conc-chips"])
    assert np.all(chips["C"] <= head["C"] * (1 + 1e-12)) and chips["C"][-1] < head["C"][-1]
    assert np.array_equal(chips["nonfab"]["stockpile"], head["nonfab"]["stockpile"])  # no reach row: untouched
    assert np.allclose(chips["nonfab"]["licensed"][8], head["nonfab"]["licensed"][8] * (1 - p["nonfab.licensed.reach"]))
    assert np.all(conc["C"] >= head["C"] * (1 - 1e-12)) and conc["C"][-1] > head["C"][-1] and np.array_equal(conc["C"][:5], head["C"][:5])
    none = values(table, {"scenario.cut_start_q": 2, "concession.q": 3, "concession.licensed_add": 0.0})
    assert np.array_equal(run(allied["S4281+conc-chips"], none)["C"], run(allied["S4281"], none)["C"])


def test_west_nodes_cascade_and_a_cut_aimed_at_an_ally(setup):
    """With no node cut the nodes change nothing; a cut on Japan's upstream lowers Western compute only through the inputs
    Japan supplies, by more the more of its output needs Chinese material, and by nothing once the node has no such need."""
    cfg, table, grid = setup
    off = cfg | {"model": cfg["model"] | {"west_nodes": False}}
    hard = {
        "scenario.cut_start_q": 2,
        "node.stock_q": 0.0,
        "node.soften_ceiling": 0.0,
        "west.dy_magnet.china_share": 0.5,
        "west.dy_magnet.origin_share": 0.8,
        "west.dy_magnet.design_out": 0.0,
        "west.dy_magnet.stock_months": 1.0,
        "west.dy_magnet.outbid": 0.0,
        "node.JP.dy_magnet.share": 0.75,
        "west.dy_magnet.supply_ratio0": 0.6,
        "west.supply_slack": 1.0,
        "west.catchup": 0.0,
    }
    p = values(table, hard | {"node.JP.dy_magnet.upstream": 0.95})
    base = west.simulate(p, cfg, grid)
    assert np.array_equal(base["C"], west.simulate(p, off, grid)["C"])
    direct = {"dy_magnet": 1.0, "gallium": 1.0}
    assert np.array_equal(west.simulate(p, cfg, grid, direct, base=base)["C"], west.simulate(p, off, grid, direct, base=west.simulate(p, off, grid))["C"])
    aimed = west.simulate(p, cfg, grid, {"node:JP": 1.0}, base=base)
    assert np.all(aimed["C"] <= base["C"] * (1 + 1e-9)) and aimed["node_loss"]["dy_magnet"].max() > 0 and aimed["node_loss"]["transformer"].max() == 0
    assert np.array_equal(west.simulate(p, off, grid, {"node:JP": 1.0}, base=west.simulate(p, off, grid))["C"], base["C"])
    less = values(table, hard | {"node.JP.dy_magnet.upstream": 0.3})
    assert (
        west.simulate(less, cfg, grid, {"node:JP": 1.0}, base=west.simulate(less, cfg, grid))["node_loss"]["dy_magnet"].max()
        < aimed["node_loss"]["dy_magnet"].max()
    )
    none = values(table, hard | {f"node.JP.{j}.upstream": 0.0 for j in ("dy_magnet", "gallium", "tungsten", "inp", "faraday", "germanium")})
    assert np.array_equal(west.simulate(none, cfg, grid, {"node:JP": 1.0}, base=west.simulate(none, cfg, grid))["C"], west.simulate(none, cfg, grid)["C"])
    spread = west.simulate(p, cfg, grid, {**direct, "cascade": 1.0}, base=base)  # a direct cut extended to allied exporters
    assert np.all(spread["C"] <= west.simulate(p, cfg, grid, direct, base=base)["C"] * (1 + 1e-9)) and spread["node_loss"]["dy_magnet"].max() > 0


def test_west_slack_softens_and_is_off_by_default(setup):
    cfg, table, grid = setup
    on = cfg | {"model": cfg["model"] | {"west_slack": True}}
    assert not cfg["model"]["west_slack"]
    r4 = {j: 1.0 for j in ("transformer", "goes", "dy_magnet", "battery", "electronics", "pv", "inp", "gallium", "germanium", "faraday", "tungsten")}
    p = values(table, {"scenario.cut_start_q": 2, "west.slack.priority": 0.9, "west.slack.lag_q": 0.0})
    base = west.simulate(p, cfg, grid)
    assert np.array_equal(base["C"], west.simulate(p, on, grid)["C"])
    hit, eased = west.simulate(p, cfg, grid, r4, base=base)["C"], west.simulate(p, on, grid, r4, base=base)["C"]
    assert eased.sum() >= hit.sum() and hit.sum() < base["C"].sum()
    zero = values(table, {"scenario.cut_start_q": 2, "west.slack.priority": 0.0})
    assert np.array_equal(
        west.simulate(zero, on, grid, r4, base=west.simulate(zero, on, grid))["C"], west.simulate(zero, cfg, grid, r4, base=west.simulate(zero, cfg, grid))["C"]
    )


def test_japan_items_flag_adds_track_and_resist_only_on_their_levers(setup):
    """The coater/developer group sits on the Japanese lever; resist is on a lever no text of the bill sets; without the flag
    neither exists and SiC rings are wholly Japanese."""
    from model.scenarios import lever_items

    cfg, table, grid = setup
    old = cfg | {"model": cfg["model"] | {"japan_items": False}}
    p = values(table, {"scenario.cut_start_q": 2})
    names = lambda c, lever: [k for k, _ in lever_items(p, c, lever)]
    assert "tool:track" in names(cfg, "JP") and "tool:track" not in names(old, "JP")
    assert names(cfg, "JPX") == ["part:resist_w", "part:resist_d"] and names(old, "JPX") == []
    base = china.simulate(p, cfg, grid)
    assert "track" in base["U"] and "track" not in china.simulate(p, old, grid)["U"]
    resist = china.simulate(p, cfg, grid, {"JPX": 1}, base=base)["C"]
    assert np.all(resist <= base["C"] * (1 + 1e-12)) and resist[-1] < base["C"][-1]
    assert np.array_equal(china.simulate(p, cfg, grid, {"US": 1, "NL": 1}, base=base)["m"]["resist_w"], base["m"]["resist_w"])


def test_power_stock_nests_the_fixed_margin_and_can_bind_the_baseline(setup):
    cfg, table, grid = setup
    on = cfg | {"model": cfg["model"] | {"power_stock": True}}
    p = values(table, {"conv.power_lag_q": 0.0})
    assert np.array_equal(china.simulate(p, on, grid)["C"], china.simulate(p, cfg, grid)["C"])
    slow = values(table, {"conv.power_lag_q": 8.0, "conv.P_Z_margin": 0.1})
    a, b = china.simulate(slow, on, grid), china.simulate(slow, cfg, grid)
    assert a["power_bound"].any() and not b["power_bound"].any() and np.all(a["C"] <= b["C"] * (1 + 1e-12)) and a["C"][-1] < b["C"][-1]


# --- phase 4 ---------------------------------------------------------------------------------------------------------

MIRROR = {
    "US": 1,
    "NL": 1,
    "JP": 1,
    "sunset": False,
    "service:US": 1.0,
    "leak:NL": "ally.leakage.NL",
    "leak:JP": "ally.leakage.JP",
    "leak_decay_q": "ally.leakage.decay_q",
    "leak_window_q": "ally.leakage.window_q",
    "lag:NL": "ally.cert_q",
    "lag:JP": "ally.cert_q",
}


def test_even_split_with_no_concentration_is_the_whole_fleet(setup4):
    """fleet_split with policy none, the already-denied tools spread evenly: the AI subfleet is a scaled copy of the fleet."""
    cfg, table, grid = setup4
    cfg = cfg | {
        "model": cfg["model"] | cfg["variants"]["fleet_wear_shared"]
    }  # D-RS-B4A-02: a bar of the rule before (fleet_wear shared); anchored is the default since
    p = values(table, {"fleet.pre_cut_conc": 0.0})
    whole = cfg | {"model": cfg["model"] | {"fleet_split": False}}
    for c in (cfg, whole):
        c["_runs"] = china.simulate(p, c, grid, MIRROR, base=china.simulate(p, c, grid))["C"]
    assert np.allclose(cfg.pop("_runs"), whole.pop("_runs"), rtol=1e-9)


def test_reallocation_helps_china_costs_the_rest_and_never_passes_the_baseline(setup4):
    cfg, table, grid = setup4
    cfg = variant_cfg(cfg, "no_stockpile")  # D-HC-49: tools bought ahead of the cut do pass the baseline before it
    p = values(table)
    base = china.simulate(p, cfg, grid)
    run = {pol: china.simulate(p, cfg, grid, MIRROR | {"realloc": pol}, base=base) for pol in ("none", "mix", "floor", "full")}
    for pol in ("mix", "floor", "full"):
        assert np.all(run[pol]["C"] >= run["none"]["C"] * (1 - RESIDUAL)), pol
        assert np.all(run[pol]["rest"] <= run[pol]["rest_even"] + 1e-12), pol
        for g, x in run[pol]["realloc"]["raw_ai"].items():
            assert np.all(x <= base["realloc"]["raw_ai"][g] * (1 + 1e-9) + 1e-12), (pol, g)
    assert run["full"]["C"][-1] > run["none"]["C"][-1] * 1.05  # guards against passing vacuously
    assert np.all(run["none"]["rest"] == run["none"]["rest_even"])


def test_floor_policy_keeps_the_rest_above_its_floor_where_the_cut_alone_does(setup4):
    cfg, table, grid = setup4
    p = values(table, {"realloc.rest_floor": 0.5})
    base = china.simulate(p, cfg, grid)
    r = china.simulate(p, cfg, grid, MIRROR | {"realloc": "floor"}, base=base)
    logic = [g for g in cfg["china"]["groups"] if cfg["china"]["groups"][g]["chain"] == "logic" and g in r["realloc"]["raw_rest"]]
    for g in logic:
        above = r["realloc"]["raw_rest_even"][g] >= 0.5 * base["realloc"]["raw_rest"][g]
        assert np.all(r["realloc"]["raw_rest"][g][above] >= 0.5 * base["realloc"]["raw_rest"][g][above] * (1 - 1e-9))


def test_brick_locks_exposed_scanners_and_does_nothing_where_impossible(setup4):
    cfg, table, grid = setup4
    on = values(table, {"brick.u": 0.0, "brick.possible": 1.0, "brick.exposed_share": 1.0, "brick.delay_q": 0.0})
    off = values(table, {"brick.u": 1.0, "brick.possible": 0.0})
    for p, locked in ((on, True), (off, False)):
        base = china.simulate(p, cfg, grid)
        r = china.simulate(p, cfg, grid, MIRROR | {"brick": True}, base=base)
        first = grid.cut_step(p)
        b = r["realloc"]["raw_ai"]["litho"][first + 1 :]
        if locked:  # only domestic scanners are left
            assert np.all(b <= r["realloc"]["raw_ai"]["litho"][first + 1 :] + 1e-12) and b[-1] < base["realloc"]["raw_ai"]["litho"][-1] * 0.5
        else:  # no lock and, in a brick scenario, no fade either: the scanners lose nothing to servicing
            fade = china.simulate(p, cfg, grid, MIRROR, base=base)
            assert np.all(r["C"] >= fade["C"] * (1 - RESIDUAL))


def test_leakage_at_zero_is_a_full_cut_and_at_one_is_none(setup4):
    cfg, table, grid = setup4
    # phase 8's certification rule (phase 8b: model.cert_scenario); one leak row for tools, parts and servicing (hill-climb MT2: the
    # variant ally_leak_all; under the default ally_leak_scope service the servicing bites whatever the row, tested in test_mt2_leak_precut)
    cfg = dict(cfg, model=dict(cfg["model"], cert_scenario="legacy", ally_leak_scope="all"))
    p = values(table, {"ally.leakage.NL": 0.0, "ally.cert_q": 0.0})
    base = china.simulate(p, cfg, grid)
    leak0 = china.simulate(p, cfg, grid, {"NL": 1, "leak:NL": "ally.leakage.NL", "sunset": False}, base=base)["C"]
    full = china.simulate(p, cfg, grid, {"NL": 1, "eff:NL": 1.0, "service:NL": 1.0, "sunset": False}, base=base)["C"]
    assert np.allclose(leak0, full)
    p1 = values(table, {"ally.leakage.NL": 1.0, "ally.leakage.decay_q": 1e12})
    assert np.allclose(
        china.simulate(
            p1, cfg, grid, {"NL": 1, "leak:NL": "ally.leakage.NL", "leak_decay_q": "ally.leakage.decay_q", "sunset": False}, base=china.simulate(p1, cfg, grid)
        )["C"],
        china.simulate(p1, cfg, grid)["C"],
        rtol=RESIDUAL,
    )  # an infinitesimal cut can trip the integer floor


def test_fold_is_hold_where_the_executive_does_not_concede(setup4):
    from model import p4out, phase2

    cfg, table, grid = setup4
    c4 = p4out.cfg4(cfg)
    p = values(table, {"fold.u": 0.99, "fold.prob": 0.3})
    p = values(table, {"fold.u": 0.99, "fold.prob": 0.3, "fold.cert_extra_q": 0.0, "fold.cert_extra_q.S4281": 0.0})  # phase 7 (Q5): the text's row is read
    out, _ = phase2.series(p, c4, grid, [("M", "TC"), ("M-fold", "TCf")])
    for s in ("relative_installed", "delay_china_installed", "delay_west_installed"):
        assert np.allclose(out["M", "TC"][s], out["M-fold", "TCf"][s]), s
    p = values(table, {"fold.u": 0.0, "fold.prob": 0.9})
    out, _ = phase2.series(p, c4, grid, [("M", "TC"), ("M-fold", "TCf")])
    assert out["M-fold", "TCf"]["relative_installed"][-1] < out["M", "TC"]["relative_installed"][-1]


def test_licensed_state_and_its_concession(setup4):
    """Phase 4's two states (phase 7: with licensed_cap false, the rule they were built under; the cap: test_phase7_q4q6.py)."""
    cfg, table, grid = setup4
    p = values(table)
    for state, share in (("ration", "nonfab.licensed.share_ration"), ("fill", "nonfab.licensed.share_fill")):
        # licensed_hk_stock off: the stream's own rule (D-PILZ-MERGE-H200-05's Hong Kong landing replaces 2027's flow by design;
        # tests/test_pilz_merge_h200.py)
        c = cfg | {"model": cfg["model"] | {"licensed_state": state, "licensed_cap": False, "licensed_hk_stock": "off"}}
        base = china.simulate(p, c, grid)
        assert np.isclose(
            base["nonfab"]["licensed"][0], p[share] * china.nonfab_unit(p, c)[0] * base["chip_rate"][0]
        )  # D-RS-RED-05: the draw's unit (D-RS-F1R-01)
        assert base["licensed_fill"] == (state == "fill")
        conc = china.simulate(p, c, grid, {"US": 1, "concession_q": 0, "licensed_add": "concession.licensed_add"}, base=base)
        rise = conc["nonfab"]["licensed"][-1] / base["nonfab"]["licensed"][-1] - 1
        assert np.isclose(rise, p[f"concession.licensed_add_{state}"] / p[share])


def test_phase3_variant_is_the_phase3_model(setup4):
    cfg, table, grid = setup4
    c3 = variant_cfg(cfg, "phase3")
    assert all(c3["model"][k] == v for k, v in {"fleet_split": False, "service_fade": "single", "licensed_state": "uniform", "foreign_fix": False}.items())
    p = values(table)
    assert "rest" not in china.simulate(p, c3, grid)


# --- phase 5 ---------------------------------------------------------------------------------------------------------------


def test_split_triangular_has_median_and_mode_at_central():
    from model.core import _from_quantile

    u = np.linspace(0.0005, 0.9995, 2000)
    x = _from_quantile(u, 0.0, 1.0, 3.3, "split")
    assert np.isclose(np.median(x), 1.0, atol=0.01) and x.min() >= 0 and x.max() <= 3.3
    assert np.all(np.diff(x) >= 0)


def test_common_drift_draws_scale_every_row_together_inside_its_range(setup4):
    cfg, table, grid = setup4
    cfg = cfg | {"model": cfg["model"] | {"drift_draws": "common"}}  # phase 6: the variant drift_common_factor (default independent)
    p = values(table)
    rows = [f"svc.scanner.{s}" for s, _ in cfg["china"]["subsystems"]["scanner"]]
    at = lambda q: values(table, {"svc.severity.scanner": q})
    for name in rows:  # at the centrals each row is its table central; a severity of 0 stops every row; a high one hits the range
        assert np.isclose(china.drift_rate(p, cfg, "scanner", name.split(".")[-1]), p["_rows"][f"{name}.drift_q"][1])
        assert china.drift_rate(at(0.0), cfg, "scanner", name.split(".")[-1]) == 0.0
        lo, _, hi = p["_rows"][f"{name}.drift_q"]
        assert lo <= china.drift_rate(values(table, {"svc.severity.scanner": 3.3, f"{name}.dev": 1.5}), cfg, "scanner", name.split(".")[-1]) <= hi
    old = cfg | {"model": cfg["model"] | {"drift_draws": "uniform_indep"}}
    q = values(table, {f"{rows[0]}.drift_q": 0.033})
    assert china.drift_rate(q, old, "scanner", rows[0].split(".")[-1]) == 0.033
    assert china.drift_rate(q, cfg, "scanner", rows[0].split(".")[-1]) == p["_rows"][f"{rows[0]}.drift_q"][1]  # the drawn value is not read


def test_us_fold_eases_only_the_us_lever_and_allies_ease_only_when_drawn(setup4):
    from model import p5out, phase2

    cfg, table, grid = setup4
    c5 = p5out.cfg5(cfg)
    fixed = {"fold.u": 0.0, "fold.prob": 0.9, "fold.cert_extra_q": 0.0, "fold.cert_extra_q.S4281": 0.0}  # phase 7 (Q5): the text's row is read
    pairs = [
        ("M", "R0"),
        ("M-fold", "R0"),
        ("M-fold-allies", "R0"),
        ("M-NLsolo", "R0"),
        ("M-JPsolo", "R0"),
        ("M-NLsolo-reimp", "R0"),
        ("M-noNL", "R0"),
        ("M-noUS-fold", "R0"),
    ]
    c5["phase2"] = dict(
        c5["phase2"],
        allied=dict(c5["phase2"]["allied"], **{"M-noUS-fold": {"label": "", "base": "M-fold", "US": 0}, "M-noUS": {"label": "", "base": "M", "US": 0}}),
    )
    pairs.append(("M-noUS", "R0"))
    no = {"allyfold.NL.follow_u": 0.99, "allyfold.JP.follow_u": 0.99, "allyfold.NL.solo_u": 0.99, "allyfold.JP.solo_u": 0.99}
    out, _ = phase2.series(values(table, fixed | no), c5, grid, pairs)
    d = lambda a: out[a, "R0"]["delay_china_installed"]
    assert np.allclose(d("M-fold-allies"), d("M-fold")) and np.allclose(d("M-NLsolo"), d("M")) and np.allclose(d("M-JPsolo"), d("M"))
    assert np.allclose(d("M-noUS-fold"), d("M-noUS"))  # without the US lever, the US fold changes nothing: allies keep their controls
    yes = {
        "allyfold.NL.solo_u": 0.0,
        "allyfold.NL.solo_relief_goods": 1.0,
        "allyfold.NL.solo_relief_service": 1.0,
        "allyfold.NL.solo_lag_q": 0.0,
        "allyfold.reimpose_u": 0.99,
    }
    out, _ = phase2.series(values(table, fixed | yes), c5, grid, pairs)
    assert np.allclose(d("M-NLsolo"), d("M-noNL"), atol=0.05)  # a full Dutch solo fold at once is the mirror without the Dutch lever
    assert d("M-NLsolo-reimp")[-1] == pytest.approx(d("M-NLsolo")[-1])  # no reimposition drawn
    out, _ = phase2.series(values(table, fixed | yes | {"allyfold.reimpose_u": 0.0}), c5, grid, pairs)
    assert d("M-NLsolo-reimp")[-1] > d("M-NLsolo")[-1]


def test_late_certification_counts_as_imposed(setup4):
    from model import p5out, phase2

    cfg, table, grid = setup4
    cfg = dict(cfg, model=dict(cfg["model"], cert_scenario="legacy"))  # phase 8's certification rule (phase 8b: model.cert_scenario)
    c5 = p5out.cfg5(cfg)
    # etch.headroom at the phase-7 central (1.1), where litho binds: at phase 8's 0.75 (question 7) etch binds first and the Dutch
    # certification lag moves the delay at quarter 4 by under 0.1 month
    p = values(
        table,
        {
            "ally.cert_q": 4.0,
            "scenario.waiver_q": 0.0,
            "scenario.impose_lag_q": 0.0,
            "ally.imposed_extra.NL": 0.0,
            "ally.imposed_extra.JP": 0.0,
            "etch.headroom": 1.1,
        },
    )
    late, _ = phase2.series(p, c5, grid, [("M", "R0")])
    none, _ = phase2.series(p, variant_cfg(c5, "late_cert_none"), grid, [("M", "R0")])
    a, b = late["M", "R0"]["delay_china_installed"], none["M", "R0"]["delay_china_installed"]
    assert a[4] > b[4] + 0.1 and np.all(a >= b - 0.05)
    p = values(table, {"ally.cert_q": 0.0, "scenario.impose_lag_q": 0.0})  # certified in time: the flag changes nothing
    late, _ = phase2.series(p, c5, grid, [("M", "R0")])
    none, _ = phase2.series(p, variant_cfg(c5, "late_cert_none"), grid, [("M", "R0")])
    assert np.allclose(late["M", "R0"]["delay_china_installed"], none["M", "R0"]["delay_china_installed"])


def test_imposed_leakage_is_at_least_the_mirrors(setup4):
    from model import p5out, phase2

    cfg, table, grid = setup4
    cfg = dict(cfg, model=dict(cfg["model"], cert_scenario="legacy"))  # phase 8's certification rule (phase 8b: model.cert_scenario)
    c5 = p5out.cfg5(cfg)
    p = values(table, {"ally.imposed_extra.NL": 0.0, "ally.cert_q": 0.0, "scenario.waiver_q": 0.0, "scenario.impose_lag_q": 0.0})
    # Q5's servicing rule (phase 8b, svc_old): under Q8's reach (model.service_reach q8) the imposed lever's servicing reads the 3(c)(3)
    # column and the certified one the ally's own law, so with no extra leakage they still differ (tests/test_phase8b_svc.py)
    out, _ = phase2.series(p, variant_cfg(c5, "svc_old"), grid, [("M", "R0"), ("M-NLimposed", "R0")])
    assert np.allclose(out["M", "R0"]["delay_china_installed"], out["M-NLimposed", "R0"]["delay_china_installed"])
    p = values(table, {"ally.imposed_extra.NL": 0.7, "ally.cert_q": 0.0, "scenario.waiver_q": 0.0, "scenario.impose_lag_q": 0.0})
    out, _ = phase2.series(p, variant_cfg(c5, "svc_old"), grid, [("M", "R0"), ("M-NLimposed", "R0")])
    assert np.all(out["M-NLimposed", "R0"]["delay_china_installed"] <= out["M", "R0"]["delay_china_installed"] + 0.05)


def test_ai_inflow_changes_only_the_split_not_the_even_spread(setup4):
    from model import p5out, phase2

    cfg, table, grid = setup4
    # phase 8 (Q5): the qualification lag now falls on the AI subfleet's share of imports, which ai_inflow sets; on every import (the
    # variant import_qual_all) the split still leaves the even spread as it was
    c5 = variant_cfg(
        variant_cfg(p5out.cfg5(cfg), "import_qual_all"), "fleet_wear_shared"
    )  # D-RS-B4A-02: a bar of the rule before (fleet_wear shared); anchored is the default since
    p = values(table)
    own, _ = phase2.series(p, c5, grid, [("M", "TC")])
    old, _ = phase2.series(p, variant_cfg(c5, "ai_inflow_fleet"), grid, [("M", "TC")])
    assert np.allclose(own["M", "TC"]["relative_installed"], old["M", "TC"]["relative_installed"])
    sh = china.fleet_shares(p, grid, "litho", "logic", c5["model"])
    assert sh["fab"][0] == pytest.approx(p["fleet.logic.ai_fab_share"]) and np.all((sh["fab"] >= 0) & (sh["fab"] <= 1))


# --- phase 6 (docs/history/TOY_MODEL_PHASE6.md) ---------------------------------------------------------------------------------


def _c6(cfg, **model):
    return dict(cfg, phase2=cfg["phase6"], model=dict(cfg["model"], **model))


def test_curves_read_q1_units_on_the_reference_and_spare_the_mature_rest(setup4):
    cfg, table, grid = setup4
    p = values(table)
    D = np.array([0.0, 0.1, 0.5, 1.0, 2.0])
    for ch in ("overlay", "focus", "cd"):
        assert np.allclose(china.on_curve(p, cfg, "logic", ch, D), np.exp(-D))  # the AI logic lines at the central reading: exp(-D)
        rest = china.on_curve(p, cfg, "rest", ch, D)
        assert rest[0] == 1.0 and np.all(rest[1:] > np.exp(-D[1:]))  # 28nm loses less at the same physical error
    litho = cfg | {"model": cfg["model"] | {"smic_op": "litho"}}
    assert np.all(china.on_curve(p, litho, "logic", "overlay", D[1:]) < np.exp(-D[1:]))  # the litho-limited reading: less margin


def test_set_up_event_row_rises_with_p_and_ignores_the_rows_correction(setup4):
    cfg, table, grid = setup4
    # drift_independent (hill-climb MT: the rule before drift_draws common): the zeroed matching rows below are read as drawn only there;
    # under common a drift row is read at its table central x the severity factor, so the override would not reach it
    cfg = variant_cfg(cfg, "drift_independent")
    from model import phase2

    loss = {}
    for sp in ("low", "central", "high", "one"):
        out, _ = phase2.series(values(table), _c6(cfg, setup_p=sp), grid, [("M", "R0")])
        loss[sp] = out["M", "R0"]["fade_loss_ai"][16]
    assert loss["low"] < loss["central"] < loss["high"] < loss["one"]
    # p replaces the set-up rows' correction and their static rates are not read; the matching rows share the alias, so compare at
    # zero matching drift too
    z = {"svc.scanner_q1.matching.drift_q": 0.0, "svc.scanner_q1.matching_up.drift_q": 0.0}
    a, _ = phase2.series(values(table, z | {"svc.scanner.calibration.recal": 0.0}), _c6(cfg), grid, [("M", "R0")])
    b, _ = phase2.series(values(table, z), _c6(cfg), grid, [("M", "R0")])
    assert np.allclose(a["M", "R0"]["fade_loss_ai"], b["M", "R0"]["fade_loss_ai"])


def test_coupling_is_convex_and_off_at_r_zero(setup4):
    cfg, table, grid = setup4
    from model import phase2

    # D-RS-FADE-SW-01a: the coupling loop term on the continuous fade (set explicitly: the default is reach since D-RS-FADE-07) and
    # under reach with the loop term in tier O (reach_coupling O, state 5); under the reach headline (loop term in tier F at all) the
    # fab requalifies its references and the term is reached away (tests/test_fade_reach.py)
    for form in (dict(fade_form="continuous"), dict(fade_form="reach", reach_coupling="O")):
        run = lambda ov, form=form, **m: phase2.series(values(table, ov), _c6(cfg, **form, **m), grid, [("M", "R0")])[0]["M", "R0"]["fade_loss_ai"]
        assert np.allclose(run({"svc.scanner_q1.coupling.r": 0.0}), run({}, coupling=False)), form
        assert np.all(run({"svc.scanner_q1.coupling.r": 0.05})[8:] > run({}, coupling=False)[8:]), form


def test_independent_draws_read_each_drawn_row(setup4):
    cfg, table, grid = setup4
    q = values(table, {"svc.scanner_q1.grid.drift_q": 0.033})
    # hill-climb MT2 (FE8-3): drift_draws copula is the default; MT's common factor is the variant drift_common, the independent
    # rows (phase 6 R2) the variant drift_independent
    assert cfg["model"]["drift_draws"] == "copula"
    assert china.drift_rate(q, variant_cfg(cfg, "drift_independent"), "scanner_q1", "grid") == 0.033
    lo, c, hi = q["_rows"]["svc.scanner_q1.grid.drift_q"]  # common: the row's central x its deviation x the severity
    assert china.drift_rate(q, variant_cfg(cfg, "drift_common"), "scanner_q1", "grid") == float(
        np.clip(c * q["svc.scanner_q1.grid.dev"] * q["svc.severity.scanner"], lo, hi)
    )


def test_dutch_solo_fold_is_drawn_jointly_with_the_us_fold(setup4):
    cfg, table, grid = setup4
    from model import phase2

    c6 = _c6(cfg)
    pairs = [("M-fold", "R0"), ("M-fold-NLsolo", "R0"), ("M", "R0"), ("M-NLsolo", "R0")]
    big = {
        "allyfold.NL.solo_relief_goods": 1.0,
        "allyfold.NL.solo_relief_service": 1.0,
        "allyfold.NL.solo_prob": 0.1,
        "allyfold.NL.solo_prob_fold": 0.6,
        "allyfold.NL.solo_u": 0.3,
        "fold.prob": 0.9,
    }
    d = lambda out, a: out[a, "R0"]["delay_china_installed"]
    out, info = phase2.series(values(table, big | {"fold.u": 0.0}), c6, grid, pairs)  # the US folds: the joint probability (0.6) applies
    assert info["solo_NL_joint"] and not np.allclose(d(out, "M-fold-NLsolo"), d(out, "M-fold"))
    assert np.allclose(d(out, "M-NLsolo"), d(out, "M"))  # where the US holds, the lower probability (0.1)
    out, info = phase2.series(values(table, big | {"fold.u": 0.99}), c6, grid, pairs)  # no US fold: 0.3 is above 0.1, nothing eases
    assert not info["solo_NL_joint"] and np.allclose(d(out, "M-fold-NLsolo"), d(out, "M-fold"))


def test_late_certification_counts_from_the_deadline_itself(setup4):
    cfg, table, grid = setup4
    cfg = dict(cfg, model=dict(cfg["model"], cert_scenario="legacy"))  # phase 8's certification rule (phase 8b: model.cert_scenario)
    from model import phase2

    p = values(table, {"ally.cert_q": 4.0, "scenario.impose_lag_q": 4.0})
    run = lambda mode: phase2.series(p, _c6(cfg, late_cert=mode), grid, [("M", "R0")])[0]["M", "R0"]["delay_china_installed"]
    assert np.all(run("deadline") >= run("imposed") - 1e-9) and run("deadline")[4] > run("imposed")[4]


def test_rest_headroom_cuts_the_rests_loss_and_zero_changes_nothing(setup4):
    cfg, table, grid = setup4
    cfg = variant_cfg(cfg, "no_stockpile")  # D-HC-49: buying ahead makes the rest's loss negative before the cut
    from model import phase2

    run = lambda h, on: phase2.series(values(table, {"fleet.rest.headroom": h}), _c6(cfg, rest_headroom=on), grid, [("M", "TC")])[0]["M", "TC"]["rest_loss"]
    assert np.allclose(run(0.0, True), run(0.3, False))
    assert np.all(run(0.3, True) <= run(0.0, True) + 1e-12) and np.all(run(0.3, True) >= 0)


def test_smic_backtest_runs_with_scanner_slack(setup4):
    from model.scenarios import variant_cfg

    cfg = yaml.safe_load(open(ROOT / "configs/smic.yaml"))
    table = apply_overrides(load_params([ROOT / d for d in cfg["params_dir"]]), cfg["overrides"])
    grid = make_grid(cfg["horizon"])
    for v in ("default", "no_slack", "phase5"):
        r = china.simulate(values(table), variant_cfg(cfg, v), grid)
        assert np.all(np.isfinite(r["chip_rate"])) and r["chip_rate"][-1] > 0


def test_hbm_vendors_b21_leave_the_tools_on_no_lever_uncut(setup4):
    cfg, table, grid = setup4
    p = values(table)
    split = china.vendors(p, cfg, "hbm_tsv")
    assert set(split) == {"US", "JP"} and sum(split.values()) < 1
    names = [s["name"] for s in china.part_specs(p, cfg) if s["group"] == "hbm_tsv"]
    assert any(n.endswith("_other") for n in names)
    hi = values(table, {"hbm.tsv.share_us": 0.8, "hbm.tsv.share_jp": 0.3})
    assert np.isclose(sum(china.vendors(hi, cfg, "hbm_tsv").values()), 1.0)  # a draw above 1 is scaled down
    lever = cfg | {"model": cfg["model"] | {"hbm_vendors": "lever"}}
    assert china.vendors(p, lever, "hbm_tsv") is None  # decision 7 undone: the single US lever


def test_every_reallocation_row_is_read(setup4):
    """FIX-008: the etch group's own row realloc.tools.lag_q.etch was drawn in every run since phase 4 and never read, because the
    channels' lag and ramp were read only from the common rows. Every realloc.* row is read under the reallocation policies (B15's
    common HBM rows under the variant hbm_lever), at the central values with the cut at full depth."""
    from model import phase2

    cfg, table, grid = setup4
    seen: set[str] = set()

    class Recorded(dict):
        def __getitem__(self, k):
            seen.add(k)
            return dict.__getitem__(self, k)

        def get(self, k, d=None):
            seen.add(k)
            return dict.get(self, k, d)

    c6 = dict(
        variant_cfg(cfg, "fleet_wear_shared"), phase2=cfg["phase6"]
    )  # D-RS-B4A-02: a bar of the rule before (fleet_wear shared); anchored is the default since
    pairs = [("M-mix", "TC"), ("M-floor", "TC"), ("M-full", "TC")]
    for spec in ("default", "hbm_lever", "idle_tools"):
        phase2.series(Recorded(values(table)), variant_cfg(c6, spec), grid, pairs)
    # Phase 7 (Q7's values, the HBM groups' tools counted fractionally): at the centrals no HBM metrology tool is ever down for a part, and the
    # parts channel is read only for a group with tools down; with the HBM groups' parts unrepairable they run short and it is read
    short = {k: 0.0 for k in table.index if k.startswith("hbm_") and k.endswith(".r")}
    # leak_goods (hill-climb MT: the rule before leak_scope class): at the class rows' centrals no HBM group runs short of parts even
    # unrepairable, so the HBM parts channel (realloc.parts.reach.hbm) is read only under the single leak row
    for spec in ("default", "hbm_lever"):
        for c in (c6, variant_cfg(c6, "leak_goods")):
            phase2.series(Recorded(values(table, short)), variant_cfg(c, spec), grid, pairs)
    unread = sorted(k for k in table.index if k.startswith("realloc.") and k not in seen)
    # the thinning group's only part is a consumable, which moves through the consumables channel
    assert unread == ["realloc.parts.reach.b21.hbm_thin"], unread


def test_phase7_chain_starts_from_the_canonical_run(setup4):
    """The chain of effects (model.p7out): every row that differs from the reference run's parameters belongs to a change, and the
    first step (the phase-6 model on the reference run's parameters) reproduces the reference run's lead slice draw for draw."""
    import pandas as pd

    from model import p7out, phase2
    from model.p6out import LEAD, slice_cfg

    cfg, table, grid = setup4
    steps, unattributed = p7out.step_tables(table, cfg)
    # rows phase 8 moves belong to phase 8's changes (configs/phase8_changes.yaml), not to the phase-7 chain
    phase8 = set()
    for f in ("phase8_changes.yaml", "phase8b_changes.yaml"):  # and phase 8b's (configs/phase8b_changes.yaml)
        p8 = yaml.safe_load((ROOT / "configs" / f).read_text()) if (ROOT / "configs" / f).exists() else {}
        phase8 |= {r for rs in ((p8 or {}).get("changes") or {}).values() for r in (rs or [])}
    assert [r for r in unattributed if r not in phase8] == [], unattributed
    path = ROOT / cfg["phase7"]["reference_run"] / "outputs" / "draws.parquet"
    if not path.exists():
        pytest.skip("the reference run's per-draw outputs are not here (gitignored; pipeline.runs.outputs)")
    st, t = steps[0]
    pairs = [["M", "TC"], ["M-full", "TC"], ["M-fold", "TCf"]]
    base = slice_cfg(dict(cfg, phase2=dict(cfg[cfg["phase7"]["block"]], report={"chain": pairs}), stochastic=dict(cfg["stochastic"], draws=12)), *LEAD)
    _, _, stack, _ = phase2.ensemble(t, variant_cfg(base, st["variant"]), grid)
    o = pd.read_parquet(path)
    o = o[(o.slice == "p-central_op-defect") & (o.series == "relative_installed") & (o.draw < 12)]
    for a, r in pairs:
        w = o[(o.allied == a) & (o.retaliation == r)].pivot(index="draw", columns="q_since_cut", values="value").sort_index()
        assert np.allclose(stack[a, r]["relative_installed"][:, w.columns.to_numpy()], w.to_numpy(), rtol=0, atol=1e-9), (a, r)


def test_pert_draws_off_centre_ranges_and_draws_uniform_is_the_rule_before(setup4):
    """Decision 6 (phase 7): a range drawn uniform until now is drawn Beta-PERT with its mode at its central when the central is not
    the midpoint; a range at its midpoint, an event draw and the triangular and split rows are drawn as before. The variant
    draws_uniform reproduces the old draws exactly."""
    from model.core import pert, ranged, sample, sampling_args

    cfg, table, _ = setup4
    names, X = sample(table, 400, 1, *sampling_args(cfg))
    _, X_u = sample(table, 400, 1, *sampling_args(variant_cfg(cfg, "draws_uniform")))
    _, X_old = sample(
        table,
        400,
        1,
        "uniform",
        cfg["stochastic"]["common"],
        cfg["stochastic"]["triangular"],
        cfg["stochastic"]["split"],
        sampling_args(cfg)[4],
        cut_floor=sampling_args(cfg)[6],
    )  # FIX-051's tie is not the draws' family: both rules tie;
    #                                                               D-RS-CUTSTART-01b: and both carry the statutory cut-start floor
    assert np.array_equal(X_u, X_old)
    from model.core import common_groups, family, off_centre

    r, common = ranged(table), cfg["stochastic"]["common"]
    groups = common_groups(table, common)
    # a row moves if it is off-centre itself, or its copula group's correlation row is (the coupling then moves every member)
    coupled = {n for n, (g, _) in groups.items() if common[g]["corr"] in r and off_centre(*r[common[g]["corr"]])}
    moved = [names[j] for j in range(len(names)) if not np.array_equal(X[:, j], X_u[:, j])]
    assert moved, "no row is off-centre"
    for n in moved:
        # an event draw moves only through its copula group (phase 7, Q5: fold.q_fast_u sits in the group `fold`); its own family stays uniform
        assert (off_centre(*r[n]) or n in coupled) and (not n.endswith((".u", "_u")) or n in coupled), n
        if n.endswith((".u", "_u")):
            assert family(table, cfg, n) == "uniform", n
    u = np.linspace(0.001, 0.999, 999)
    x = pert(u, 0.0, 0.1, 1.0)
    assert abs(np.mean(x) - (0.0 + 4 * 0.1 + 1.0) / 6) < 0.002 and np.median(x) < 0.5  # PERT mean (lo + 4 mode + hi) / 6


# --- D-RS-B4A-05: the consistent default's own bars for the three properties pinned above to fleet_wear shared (anchored v1's below) --


def _even_split_cut(setup4, p):
    """The cut run (MIRROR) under the default split and under the whole fleet, each on its own baseline: (C_split, C_whole)."""
    cfg, _, grid = setup4
    whole = cfg | {"model": cfg["model"] | {"fleet_split": False}}
    b_s, b_w = china.simulate(p, cfg, grid), china.simulate(p, whole, grid)
    return (np.asarray(china.simulate(p, cfg, grid, MIRROR, base=b_s)["C"]), np.asarray(china.simulate(p, whole, grid, MIRROR, base=b_w)["C"]))


def _spec_rest_wear(p, cfg, u_scale=1.0, cap_on=None, r_scale=1.0):
    """D-RS-ES-01b (P3): an independent copy of D-RS-B4A-04's rest-wear rule, written from the decision's text (not imported from
    model/): r_g = raw_rest_g / the baseline's raw_rest_g (1 where that is <= 1e-9); per chain (each group's own), x_c = min of r over
    its groups, R_c = min(1, (1 + fleet.rest.headroom) x x_c) under model.rest_headroom, else x_c; u_rest_g = min(1, R_c x bu_g / r_g)
    (bu_g where r_g <= 1e-9); uw = u_rest + a x (util - u_rest), a = min(1, max(0, s + moved x (1 - s))). room and the cap are read
    from the config and the draw, not from the production call's arguments. u_scale / cap_on / r_scale make the size mutants."""
    cap = bool(cfg["model"].get("rest_headroom")) if cap_on is None else cap_on
    room = 1.0 + p["fleet.rest.headroom"]

    def rule(groups, util, t, realloc, base, _room, _cap):
        r = {}
        for g in groups:
            b = base["realloc"]["raw_rest"][g][t]
            r[g] = r_scale * realloc["raw_rest"][g][t] / b if b > 1e-9 else 1.0
        x = {}
        for g in groups:
            c = groups[g]["chain"]
            x[c] = min(x.get(c, np.inf), r[g])
        R = {c: (min(1.0, room * v) if cap else v) for c, v in x.items()}
        uw = {}
        for g in groups:
            bu = base["util"][g][t]
            u_rest = u_scale * (min(1.0, R[groups[g]["chain"]] * bu / r[g]) if r[g] > 1e-9 else bu)
            s_ = groups[g]["split"]["s"][t]
            a = min(1.0, max(0.0, s_ + realloc["moved"][g][t] * (1.0 - s_)))
            uw[g] = u_rest + a * (util[g] - u_rest)
        return uw

    return rule


def _rest_wear_at(scale):
    """A wear rule for model.fleet_wear consistent with the rest of each group at min(1, scale x the AI chain's util) (the AI side,
    s + moved x (1 - s) of the tools, at util as in china._wear_consistent): scale 1 is one-pool wear, 0 the rest not wearing."""

    def rule(groups, util, t, realloc, base, room, cap):
        uw = {}
        for g in groups:
            s_ = groups[g]["split"]["s"][t]
            a = min(1.0, max(0.0, s_ + realloc["moved"][g][t] * (1.0 - s_)))
            u_rest = min(1.0, scale * util[g])
            uw[g] = u_rest + a * (util[g] - u_rest)
        return uw

    return rule


def test_even_split_under_consistent_is_the_whole_fleet_at_baseline_only(setup4, monkeypatch):
    """Under the default consistent (D-RS-B4A-05) the scaled-copy property holds for the baseline (wear is not split there) but NOT
    under a cut, by construction: the rest's share (1 - s) wears at R x bu / r, R its one output at the uniform slack h, not at the
    AI chain's utilisation, so the whole fleet and the split differ through wear alone. EXACT bars: the cut
    run equal at rtol 1e-9 through step 9 (out["rest"] first falls below 1 at step 8; wear acts the step after), and
    C_split >= C_whole at every step (the rest wears less, never more, than the whole fleet at the AI chain's utilisation).
    D-RS-ES-01a: the former rtol 0.06 on the whole run was a regression bound fitted to the gap of the day (5.43% at 7813b388; 6.07%
    after litho.resist.dom_start_yr 2027 -> 2028 at 78f7f810), never a property; it is replaced by two derived properties.
    (P1, exact) wear alone: with the rest's wear at the AI chain's utilisation the split IS the whole fleet at every step.
    (P2, derived ceiling) C_split <= C_zero, the split with the rest not wearing at all: wear only draws down part pools, so the
    rest wearing less never lowers output, and the split's gap is bounded by the whole of the rest's wear.
    (P3, exact; D-RS-ES-01b, FB-ES-01) the size of the gap: the real run equals, at rtol 1e-9 every step, the run under an
    independent in-test copy of D-RS-B4A-04's rest-wear rule (_spec_rest_wear)."""
    cfg, table, grid = setup4
    assert cfg["model"]["fleet_wear"] == "consistent"
    p = values(table, {"fleet.pre_cut_conc": 0.0})
    whole = cfg | {"model": cfg["model"] | {"fleet_split": False}}
    b_s, b_w = china.simulate(p, cfg, grid), china.simulate(p, whole, grid)
    assert np.allclose(b_s["C"], b_w["C"], rtol=1e-9)
    c_s, c_w = _even_split_cut(setup4, p)
    assert np.allclose(c_s[:10], c_w[:10], rtol=1e-9)
    assert np.all(c_s >= c_w * (1 - 1e-12))
    assert not np.allclose(c_s, c_w, rtol=1e-9)  # the wear split shows under the cut
    monkeypatch.setattr(china, "_wear_consistent", _rest_wear_at(1.0))
    c_one, c_w1 = _even_split_cut(setup4, p)
    assert np.allclose(c_w1, c_w, rtol=1e-12)  # the whole fleet does not read the wear rule
    assert np.allclose(c_one, c_w, rtol=1e-9)  # P1
    monkeypatch.setattr(china, "_wear_consistent", _rest_wear_at(0.0))
    c_zero, _ = _even_split_cut(setup4, p)
    assert np.all(c_s <= c_zero * (1 + 1e-12))  # P2
    monkeypatch.setattr(china, "_wear_consistent", _spec_rest_wear(p, cfg))
    c_spec, _ = _even_split_cut(setup4, p)
    assert np.allclose(c_s, c_spec, rtol=1e-9, atol=0)  # P3: the size of the gap is the registered rule's (D-RS-ES-01b)


def test_even_split_properties_catch_mutants(setup4, monkeypatch):
    """D-RS-ES-01a's mutants, each of which the even-split test above must reject: (m1) the even spread reallocating (realloc_policy
    forced to mix where the scenario has none), a non-wear difference between the split and the whole fleet, breaks P1; (m2) the
    rest wearing ABOVE the AI chain's utilisation (1.5 x util) breaks C_split >= C_whole."""
    cfg, table, grid = setup4
    p = values(table, {"fleet.pre_cut_conc": 0.0})
    real = china.realloc_policy
    monkeypatch.setattr(china, "_wear_consistent", _rest_wear_at(1.0))
    monkeypatch.setattr(china, "realloc_policy", lambda p_, c_A: real(p_, dict(c_A or {}, realloc="mix")))
    c_one, c_w = _even_split_cut(setup4, p)
    assert not np.allclose(c_one, c_w, rtol=1e-9)  # m1 fails P1
    monkeypatch.setattr(china, "realloc_policy", real)
    monkeypatch.setattr(china, "_wear_consistent", _rest_wear_at(1.5))
    c_over, c_w = _even_split_cut(setup4, p)
    assert not np.all(c_over >= c_w * (1 - 1e-12))  # m2 fails the exact bar


def test_even_split_p3_catches_wear_size_mutants(setup4, monkeypatch):
    """D-RS-ES-01b (FB-ES-01): the production rest-wear rule replaced by a mutant that changes only the SIZE of the gap must fail
    P3 (the run under the independent spec copy): (m3) rest wear x0.8 of the rule, (m4) the headroom cap dropped, (m5) r read 10% high."""
    cfg, table, grid = setup4
    p = values(table, {"fleet.pre_cut_conc": 0.0})
    monkeypatch.setattr(china, "_wear_consistent", _spec_rest_wear(p, cfg))
    c_spec, _ = _even_split_cut(setup4, p)
    for name, mut in (
        ("m3 rest wear x0.8", _spec_rest_wear(p, cfg, u_scale=0.8)),
        ("m4 headroom cap dropped", _spec_rest_wear(p, cfg, cap_on=False)),
        ("m5 r read 10% high", _spec_rest_wear(p, cfg, r_scale=1.1)),
    ):
        monkeypatch.setattr(china, "_wear_consistent", mut)
        c_mut, _ = _even_split_cut(setup4, p)
        assert not np.allclose(c_mut, c_spec, rtol=1e-9, atol=0), name


def test_ai_inflow_under_consistent_changes_the_spread_only_through_wear(setup4):
    """Under the default consistent (D-RS-B4A-05) the AI share of imports moves s, and s splits wear (the AI side at the AI chain's
    utilisation, the rest at R x bu / r), so the even spread's relative months move a little: 0.020 months at most at the centrals,
    against anchored v1's 0.0008, because the rest wears further below the AI chain under consistent (see the even-split test above),
    so moving tools between the sides moves wear more. Bar (D-RS-TF-01): equal through quarter 7 up to float
    rounding (_assert_equal_through_q7), before the rest's output first falls below 1. The wear exposure already differs from step 3,
    but every failure is replaced the same step, so capacity does not, beyond the last bit. The 0.025-month bound on the whole run is a REGRESSION BOUND fitted to today's
    horizon (the gap rises to its last quarter), not a property."""
    from model import p5out, phase2

    cfg, table, grid = setup4
    c5 = variant_cfg(p5out.cfg5(cfg), "import_qual_all")
    assert c5["model"]["fleet_wear"] == "consistent"
    p = values(table)
    own, _ = phase2.series(p, c5, grid, [("M", "TC")])
    old, _ = phase2.series(p, variant_cfg(c5, "ai_inflow_fleet"), grid, [("M", "TC")])
    a_, b_ = np.asarray(own["M", "TC"]["relative_installed"]), np.asarray(old["M", "TC"]["relative_installed"])
    _assert_equal_through_q7(a_, b_)
    assert np.allclose(a_, b_, rtol=0, atol=0.025)  # regression bound
    sh = china.fleet_shares(p, grid, "litho", "logic", c5["model"])
    assert sh["fab"][0] == pytest.approx(p["fleet.logic.ai_fab_share"]) and np.all((sh["fab"] >= 0) & (sh["fab"] <= 1))


def _assert_equal_through_q7(a_, b_):
    """Equal through quarter 7 up to float rounding (D-RS-TF-01; was np.array_equal, which failed at 1.3e-14 months). The float
    cause is summation order over age bins: s moves each part's wear exposure (wear_util differs from step 3), so failures leave
    different age bins (china._step_cohort); every failure is replaced the same step (no backlog), so the installed count is the
    full slot count in both runs, but the sum over the bins, s["inst"].sum(), rounds differently: etch's esc_us at step 4 sums to
    470.1149999999999 under ai_inflow fleet against 470.115 (2 ulp apart). can_run = min(share x tools, inst.sum() / n) then takes
    the lower value, so etch (binding) is lower in the last bits, then made[4] and C[5], and d_china = log(zs / z0), a log gap of 1e-4 near zero, turns
    that into 1.3e-14 months, 4.7e-12 relative, at quarter 3. rtol 1e-12 alone is too tight where the gap is near zero; atol 1e-12
    months (75x the rounding) covers it, and a real change of 1e-6 relative in the stock moves these months by orders more
    (test_ai_inflow_equality_catches_a_real_change)."""
    assert np.allclose(a_[:8], b_[:8], rtol=1e-12, atol=1e-12), a_[:8] - b_[:8]


def test_ai_inflow_equality_catches_a_real_change(setup4, monkeypatch):
    """D-RS-TF-01 mutant: the equality through quarter 7 still fails a real, wear-independent change of 1e-6 relative: China's
    scenario compute (C, what the installed delay reads) scaled by 1 + 1e-6 in the ai_inflow fleet run, every quarter."""
    from model import p5out, phase2

    cfg, table, grid = setup4
    c5 = variant_cfg(p5out.cfg5(cfg), "import_qual_all")
    p = values(table)
    own, _ = phase2.series(p, c5, grid, [("M", "TC")])
    real = china.simulate

    def bumped(*a, **k):
        z = real(*a, **k)
        if k.get("base") is not None:  # a scenario run (its baseline passed): compute 1e-6 higher, wear untouched
            z = dict(z, C=z["C"] * (1 + 1e-6))
        return z

    monkeypatch.setattr(china, "simulate", bumped)
    old, _ = phase2.series(p, variant_cfg(c5, "ai_inflow_fleet"), grid, [("M", "TC")])
    a_, b_ = np.asarray(own["M", "TC"]["relative_installed"]), np.asarray(old["M", "TC"]["relative_installed"])
    assert np.all(np.abs(a_[:8] - b_[:8]) > 1e-9)  # every quarter through 7 moves, far above the tolerance
    with pytest.raises(AssertionError):
        _assert_equal_through_q7(a_, b_)


def test_every_reallocation_row_is_read_under_consistent(setup4):
    """FIX-008's bar under the default consistent (D-RS-B4A-05; unchanged from anchored v1's, which holds too). At the centrals the etch group's tools are never down for a part (the rest wears
    less there than under shared), so realloc.parts.reach.etch is read only once the etch parts are unrepairable (etch.*.r = 0), as
    the test above makes the HBM parts unrepairable; with that run added every realloc.* row but the thinning group's is read."""
    from model import phase2

    cfg, table, grid = setup4
    assert cfg["model"]["fleet_wear"] == "consistent"
    seen: set[str] = set()

    class Recorded(dict):
        def __getitem__(self, k):
            seen.add(k)
            return dict.__getitem__(self, k)

        def get(self, k, d=None):
            seen.add(k)
            return dict.get(self, k, d)

    c6 = dict(cfg, phase2=cfg["phase6"])
    pairs = [("M-mix", "TC"), ("M-floor", "TC"), ("M-full", "TC")]
    for spec in ("default", "hbm_lever", "idle_tools"):
        phase2.series(Recorded(values(table)), variant_cfg(c6, spec), grid, pairs)
    short = {k: 0.0 for k in table.index if k.startswith("hbm_") and k.endswith(".r")}
    for spec in ("default", "hbm_lever"):
        for c in (c6, variant_cfg(c6, "leak_goods")):
            phase2.series(Recorded(values(table, short)), variant_cfg(c, spec), grid, pairs)
    assert sorted(k for k in table.index if k.startswith("realloc.") and k not in seen) == ["realloc.parts.reach.b21.hbm_thin", "realloc.parts.reach.etch"]
    phase2.series(Recorded(values(table, {k: 0.0 for k in table.index if k.startswith("etch.") and k.endswith(".r")})), c6, grid, pairs)
    assert sorted(k for k in table.index if k.startswith("realloc.") and k not in seen) == ["realloc.parts.reach.b21.hbm_thin"]


def test_even_split_under_anchored_v1_is_the_whole_fleet_at_baseline_only(setup4):
    """Under anchored v1 (the default before D-RS-B4A-05, now the slice fleet_wear_anchored_v1) the scaled-copy property holds for the baseline (wear is not split there) but NOT under a cut, by
    construction: the rest's share (1 - s) wears at its own rebalanced utilisation, not at the AI chain's, so the whole fleet and the
    split differ through wear alone (by about 1% of C at the centrals: 1.12%). The bar: baseline equal; the cut run within 2%."""
    cfg, table, grid = setup4
    cfg = variant_cfg(cfg, "fleet_wear_anchored_v1")  # D-RS-B4A-05: pinned to the slice (the default before)
    p = values(table, {"fleet.pre_cut_conc": 0.0})
    whole = cfg | {"model": cfg["model"] | {"fleet_split": False}}
    b_s, b_w = china.simulate(p, cfg, grid), china.simulate(p, whole, grid)
    assert np.allclose(b_s["C"], b_w["C"], rtol=1e-9)
    c_s, c_w = china.simulate(p, cfg, grid, MIRROR, base=b_s)["C"], china.simulate(p, whole, grid, MIRROR, base=b_w)["C"]
    assert np.allclose(c_s, c_w, rtol=0.02) and not np.allclose(c_s, c_w, rtol=1e-9)


def test_ai_inflow_under_anchored_v1_changes_the_spread_only_through_wear(setup4):
    """Under anchored v1 (the default before D-RS-B4A-05, now the slice fleet_wear_anchored_v1) the AI share of imports moves s, and s now splits wear (the AI side at the AI chain's utilisation,
    the rest at its own), so the even spread's relative months move a little (0.0008 months at most at the centrals, under 1e-3 of
    the value): the bar is 1e-3 months, not shared's float tolerance."""
    from model import p5out, phase2

    cfg, table, grid = setup4
    c5 = variant_cfg(p5out.cfg5(cfg), "import_qual_all")
    c5 = variant_cfg(c5, "fleet_wear_anchored_v1")  # D-RS-B4A-05: pinned to the slice (the default before)
    p = values(table)
    own, _ = phase2.series(p, c5, grid, [("M", "TC")])
    old, _ = phase2.series(p, variant_cfg(c5, "ai_inflow_fleet"), grid, [("M", "TC")])
    assert np.allclose(own["M", "TC"]["relative_installed"], old["M", "TC"]["relative_installed"], rtol=0, atol=1e-3)
    sh = china.fleet_shares(p, grid, "litho", "logic", c5["model"])
    assert sh["fab"][0] == pytest.approx(p["fleet.logic.ai_fab_share"]) and np.all((sh["fab"] >= 0) & (sh["fab"] <= 1))


def test_every_reallocation_row_is_read_under_anchored_v1(setup4):
    """FIX-008's bar under anchored v1 (the default before D-RS-B4A-05). At the centrals the etch group's tools are never down for a part (the rest wears
    less there than under shared), so realloc.parts.reach.etch is read only once the etch parts are unrepairable (etch.*.r = 0), as
    the test above makes the HBM parts unrepairable; with that run added every realloc.* row but the thinning group's is read."""
    from model import phase2

    cfg, table, grid = setup4
    cfg = variant_cfg(cfg, "fleet_wear_anchored_v1")  # D-RS-B4A-05: pinned to the slice (the default before)
    seen: set[str] = set()

    class Recorded(dict):
        def __getitem__(self, k):
            seen.add(k)
            return dict.__getitem__(self, k)

        def get(self, k, d=None):
            seen.add(k)
            return dict.get(self, k, d)

    c6 = dict(cfg, phase2=cfg["phase6"])
    pairs = [("M-mix", "TC"), ("M-floor", "TC"), ("M-full", "TC")]
    for spec in ("default", "hbm_lever", "idle_tools"):
        phase2.series(Recorded(values(table)), variant_cfg(c6, spec), grid, pairs)
    short = {k: 0.0 for k in table.index if k.startswith("hbm_") and k.endswith(".r")}
    for spec in ("default", "hbm_lever"):
        for c in (c6, variant_cfg(c6, "leak_goods")):
            phase2.series(Recorded(values(table, short)), variant_cfg(c, spec), grid, pairs)
    assert sorted(k for k in table.index if k.startswith("realloc.") and k not in seen) == ["realloc.parts.reach.b21.hbm_thin", "realloc.parts.reach.etch"]
    phase2.series(Recorded(values(table, {k: 0.0 for k in table.index if k.startswith("etch.") and k.endswith(".r")})), c6, grid, pairs)
    assert sorted(k for k in table.index if k.startswith("realloc.") and k not in seen) == ["realloc.parts.reach.b21.hbm_thin"]
