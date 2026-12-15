"""Phase 8b, block SVC (docs/prompts/TOY_MODEL_PHASE8B_Q8.md section 3; research/Q8/model_handoff.md sections 2 and 4; model/reach.py;
deviations D198-D200): servicing reach by servicer category and legal layer (model.service_reach q8; variant service_reach_broad, Q5's
rule) and the BIS response after a (B) filing (model.bis_response, a reported switch).

(a) The old setting (service_reach broad, svc_old) reproduces phase 8's canonical run, and the new rule with every factor at 1 is the old
rule exactly; (b) the factors are the weighted reach the module documents, by column and set; (c) each lever reads its column (the US
lever 3(c)(1); an allied lever 3(c)(3) in the imposed window, its own law once certified); (d) the BIS response maps the 3(c)(3) draws
onto the low or high end of their ranges; (e) the coherent and incoherent pairs; (f) the rows and the research targets."""

import csv
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from model import china, phase2, reach
from model.core import PARAM_COLUMNS, load_params, make_grid, sample, values
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
P8_RUN = ROOT / "runs" / "p6-66109b1a0114"  # phase 8's canonical run (the phase-8b chain's reference)


@pytest.fixture(scope="module")
def setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    return cfg, load_params(ROOT / cfg["params_dir"]), make_grid(cfg["horizon"])


@pytest.fixture(scope="module")
def draws(setup):
    _, table, _ = setup
    names, X = sample(table, 3, seed=29)
    return [values(table)] + [values(table, dict(zip(names, x))) for x in X]


def _c6(cfg, **model):
    return dict(cfg, phase2=cfg["phase6"], model=dict(cfg["model"], **model))


def _allied(cfg):
    return phase2.specs(dict(cfg, phase2=cfg["phase6"]))[0]


def _same(a, b):
    return (
        np.array_equal(a["C"], b["C"])
        and np.array_equal(a["chip_rate"], b["chip_rate"])
        and np.array_equal(a["N_Z"], b["N_Z"])
        and all(np.array_equal(a["U"][g][v], b["U"][g][v]) for g in a["U"] for v in "WD")
    )


# --- (a) the old rule -------------------------------------------------------------------------------------------------------------


def test_switches_and_variants(setup):
    cfg, _, _ = setup
    m, v = cfg["model"], cfg["variants"]
    assert (m["service_reach"], m["bis_response"]) == ("q8", "unspecified")
    assert v["service_reach_broad"] == v["svc_old"] == {"service_reach": "broad"}
    assert v["bis_r_direct"] == {"bis_response": "R-direct"} and v["bis_r_component"] == {"bis_response": "R-component"}
    assert v["bis_r_slow"] == {"bis_response": "R-slow"} and v["bis_r_modify"] == {"bis_response": "R-modify"}
    assert m["service_reach_base"] == "by_category" and v["reach_increment_all"] == {"service_reach_base": "increment_all"}
    assert reach.FAB_SPECIFIC == {"us": ("us_firm",), "ally": ()}
    assert "service_reach_broad" in cfg["phase6"]["specs"]
    # every chain step of phases 7 and 8 keeps Q5's rule (they reproduce runs made before phase 8b)
    for block in ("phase7", "phase8"):
        for st in cfg[block]["chain"]:
            assert variant_cfg(cfg, st["variant"])["model"]["service_reach"] == "broad", (block, st)


def test_old_setting_reproduces_phase_8s_canonical_run(setup):
    """With service_reach broad and phase 8's parameter table, the headline slice's China-side series are reproduced draw for draw."""
    from model.p6out import LEAD, slice_cfg

    cfg, _, grid = setup
    path = P8_RUN / "outputs" / "draws.parquet"
    if not path.exists():
        pytest.skip("phase 8's per-draw outputs are not here (gitignored; pipeline.runs.outputs)")
    table = pd.read_csv(P8_RUN / "params_used.csv", dtype=str, keep_default_na=False).set_index("param")[PARAM_COLUMNS[1:]]
    pairs = [["M", "TC"], ["M-fold", "TCf"], ["S4281", "R0"], ["M-NLimposed", "R0"]]
    base = slice_cfg(dict(cfg, phase2=dict(cfg["phase6"], report={"svc": pairs}), stochastic=dict(cfg["stochastic"], draws=6)), *LEAD)
    old = variant_cfg(base, "svc_old")
    old = dict(old, model=dict(old["model"], cert_scenario="legacy"))  # phase 8b's certification switch at phase 8's rule too (block CERT)
    old = variant_cfg(old, "fix046_old")  # and FIX-046's rule before the fix
    for v in (
        "growth_per_tool",
        "import_rate_relative",
        "leak_runoff_exponential",
        "tc_depth_shared",
        "nd_magnet_joint",
        "dy_magnet_joint",
        "nd_magnet_supply_common",
        "consumable_cover_scaled",
        "hbm_headroom_common",
        "drift_independent",
        "leak_goods",
        "esc_origin_lever",
        "tc_cells_shared",
        "retal_depth_increment",
        "west_supply_absolute",
        "subtier_additive",
        "ally_leak_all",
        "west_perf_fleet",
        "cut_start_pert",
        "no_stockpile",
        "surge_parts_tool",
        "surge_scope_all",
        "surge_window_cut",
        "resist_companion",
        "setup_loss_exponent",
        "ageing_calendar",
        "mem_basis_output",
        "parts_room_none",
        "compliant_none",
        "drift_combine_sum",
        "chip_growth_hbm_all",
        "demand_response_off",
        "compliant_stock0_none",
        "front_end_pooled",
        "near_pooled",
        "mem_value_constant",
        "licensed_cap_fill",
        "lag_basis_level",
        "rent_fu_bound_one",
        "licensed_lift_quarterly",
        "west_outbid_capped",
        "hbm_import_flat",
        "rf_ramp_endpoints",
        "response_cap_step",
        "hbm_beta_logic",
    ):  # D-HC-49's rules before (D253), D256's, D259's, block LB's, block CGH's
        old = variant_cfg(old, v)  # and the hill-climb's rules before (FIX-050, GR, RS, TS, MG, MT)
    _, _, stack, _ = phase2.ensemble(table, old, grid)
    o = pd.read_parquet(path)
    o = o[(o.slice == "p-central_op-" + LEAD[1]) & (o.draw < 6)]
    for a, r in pairs:
        for s in ("delay_china_installed", "fade_loss_ai", "fade_loss_rest", "relative_installed"):
            w = o[(o.allied == a) & (o.retaliation == r) & (o.series == s)].pivot(index="draw", columns="q_since_cut", values="value").sort_index()
            assert len(w) == 6, (a, r, s)
            assert np.allclose(stack[a, r][s][:, w.columns.to_numpy()], w.to_numpy(), rtol=0, atol=1e-9), (a, r, s)


def test_every_factor_at_one_is_the_old_rule(setup, draws, monkeypatch):
    cfg, _, grid = setup
    allied = _allied(cfg)
    one = lambda p, cfg, lever: {"us": 1.0} if lever == "US" else {"cb": 1.0, "ca": 1.0} if lever in reach.ALLIES else None  # noqa: E731
    for p in draws[:2]:
        old = _c6(cfg, service_reach="broad")
        b0 = china.simulate(p, old, grid)
        with monkeypatch.context() as mp:
            mp.setattr(reach, "factors", one)
            b1 = china.simulate(p, _c6(cfg), grid)
            assert _same(b0, b1)
            for a in ("M", "M-fold", "M-NLimposed", "S4281"):
                assert _same(china.simulate(p, old, grid, allied[a], base=b0), china.simulate(p, _c6(cfg), grid, allied[a], base=b1)), a


def test_the_baseline_is_unchanged(setup, draws):
    cfg, _, grid = setup
    for p in draws[:2]:
        assert _same(china.simulate(p, _c6(cfg), grid), china.simulate(p, _c6(cfg, service_reach="broad"), grid))


def test_other_texts_and_the_broad_rule_have_no_factor(setup, draws):
    cfg, _, _ = setup
    p = draws[0]
    assert reach.factors(p, _c6(cfg, service_reach="broad"), "US") is None
    assert reach.factors(p, _c6(cfg, bill_text="HR8170"), "NL") is None
    assert reach.factors(p, _c6(cfg), "JPX") is None and reach.factors(p, _c6(cfg), "CHIPS") is None


# --- (b) the factors ----------------------------------------------------------------------------------------------------------------


def _by_hand(p, cats, wset, cells, base_cells):
    """The bill's increment over today's coverage, from the cells and the base each category's coverage gives."""
    w = {c: p[f"reach.w.{wset}.{c}"] for c in cats}
    total = sum(w[c] * cells[c] for c in cats) / sum(w.values())
    base = sum(w[c] * base_cells[c] for c in cats) / sum(w.values())
    return min(1.0, max(0.0, (total - base) / (1 - base)))


def test_factors_are_the_weighted_reach(setup, draws):
    cfg, _, _ = setup
    for p in draws:
        cur = {c: p[f"reach.cur.{c}"] for c in reach.ALLY_SET + ("us_firm_nonus",)}
        us = {c: p[f"reach.us.{c}"] for c in reach.US_SET}
        cb = {c: p[f"reach.cb.{c}"] for c in reach.ALLY_SET}
        for pre in ("service", "none"):  # the bill's increment over today's coverage, whatever the pre-cut setting
            c = _c6(cfg, china_pre_cut=pre)
            # US persons' current coverage (744.6 at Chinese-HQ advanced fabs) is the pre-cut fabs: base 0 on the US lever
            assert np.isclose(reach.factors(p, c, "US")["us"], _by_hand(p, reach.US_SET, "us", us, dict(cur, us_firm=0.0)), rtol=1e-12)
            old = dict(c, model=dict(c["model"], service_reach_base="increment_all"))
            assert np.isclose(reach.factors(p, old, "US")["us"], _by_hand(p, reach.US_SET, "us", us, cur), rtol=1e-12)
            assert reach.factors(p, old, "US")["us"] < reach.factors(p, c, "US")["us"]
            assert reach.factors(p, old, "NL") == reach.factors(p, c, "NL")  # the allied levers' bases are fleet-wide
            for ally, split in (
                ("NL", "NL.service_reach_if_NL_adopts_denial"),
                ("JP", "JP.service_reach_if_JP_acts"),
                ("KR", "NL.service_reach_if_NL_adopts_denial"),
                ("SG", "NL.service_reach_if_NL_adopts_denial"),
            ):
                ca = dict(cur, a5_us=p["reach.ca.a5_us"], ally_home=p[split], ally_china_sub=p[split])
                f = reach.factors(p, c, ally)
                assert np.isclose(f["cb"], _by_hand(p, reach.ALLY_SET, "ally", cb, cur), rtol=1e-12), (ally, pre)
                assert np.isclose(f["ca"], _by_hand(p, reach.ALLY_SET, "ally", ca, cur), rtol=1e-12), (ally, pre)


def test_factors_are_shares_and_the_bill_reaches_more_than_today(setup, draws):
    """Every factor is in [0, 1]; at the centrals Q8's reach on US-produced tools is the broadest and short of Q5's rule (1)."""
    cfg, _, _ = setup
    for p in draws:
        for lever in ("US",) + reach.ALLIES:
            for x in reach.factors(p, _c6(cfg), lever).values():
                assert 0.0 <= x <= 1.0
    f = {lever: reach.factors(draws[0], _c6(cfg), lever) for lever in ("US", "NL", "JP")}
    assert f["NL"]["cb"] < f["US"]["us"] < 1.0 and f["JP"]["ca"] < f["NL"]["ca"]


def test_the_grandfathered_fabs_are_not_in_the_model_fleet(setup):
    """No weight or cell for servicers at the grandfathered foreign-owned fabs: the modelled fleet is the Chinese-owned fleet."""
    _, table, _ = setup
    assert not any("grandfathered" in k for k in table.index)
    assert "Chinese-owned" in table.loc["litho.N_W0", "note"]


# --- (c) the column each lever reads ------------------------------------------------------------------------------------------------


def test_an_allied_lever_reads_3c3_while_imposed_and_its_own_law_once_certified(setup, draws, monkeypatch):
    """With the 3(c)(3) factor 1 and the ally's own 0, the Dutch servicing cut acts only in the imposed window (from the deadline until
    certification); with them the other way round, only from certification on. The scanners (the NL lever) show it."""
    cfg, _, grid = setup
    # D-RS-FADE-07b: written for continuous (the default then), run on it explicitly; and on reach (the default since) with
    # svc.scanner_q1.repair_down 0: repair_down is a parts term on the litho parts clock (D-RS-FADE-07d item 4), which runs from the
    # Dutch lever's start through certification whatever the servicing factors (its own test below)
    for form, pin in (("continuous", {}), ("reach", {"svc.scanner_q1.repair_down": 0.0})):
        p = dict(draws[0], **pin)
        c6 = _c6(cfg, fade_form=form)
        c6 = dict(c6, model=dict(c6["model"], cert_scenario="legacy"))  # phase 8's certification dates (block CERT's default rewrites them)
        base = china.simulate(p, c6, grid)
        m = dict(_allied(cfg)["M"], **{"lag:NL": 6.0, "deadline_q:NL": 1.0})  # imposed from quarter 1, certified at quarter 6
        first = grid.cut_step(p)
        k1, k6 = first + grid.steps(1.0), first + grid.steps(6.0)
        fade = {}
        for name, f in (("imposed", {"cb": 1.0, "ca": 0.0}), ("certified", {"cb": 0.0, "ca": 1.0})):
            with monkeypatch.context() as mp:
                mp.setattr(reach, "factors", lambda p, cfg, lever, f=f: f if lever == "NL" else None)
                fade[name] = china.simulate(p, c6, grid, m, base=base)["fade"]["ai"]
        assert np.all(fade["certified"][: k6 + 1] == 1.0) and fade["certified"][-1] < 1.0, form
        assert np.all(fade["imposed"][: k1 + 1] == 1.0) and fade["imposed"][k6 - 1] < 1.0 and np.all(fade["imposed"][k6:] == 1.0), form


def test_repair_down_follows_the_litho_parts_clock_d_rs_fade_07d(setup, draws, monkeypatch):
    """D-RS-FADE-07d item 4 (corrects 07c item 4): under fade_form reach, svc.scanner_q1.repair_down (0.018 at
    its central: the 0.982) is a parts term. It reads the litho parts clock, the legal cut on the ASML-origin parts (china.reach.
    repair_parts, lever NL), from the step after the clock's first step, through the imposed window and after certification alike,
    and NOT the servicing window or its 3(c)(3) / certification factors: with the Dutch servicing cut acting only while imposed
    (k1 to k6) or only once certified (from k6), the fade with the row differs from the fade at 0 on exactly the same steps, k1 + 1 to
    the end, and there it is the fade at 0 times 0.982 (the parts cut is full)."""
    cfg, _, grid = setup
    p = draws[0]
    rd = p["svc.scanner_q1.repair_down"]
    assert rd == 0.018
    c6 = _c6(cfg)
    assert c6["model"]["fade_form"] == "reach" and c6["china"]["reach"]["repair_parts"] == ["stage_optics", "gen_spares"]
    assert {p["litho.stage_optics.lever"], p["litho.gen_spares.lever"]} == {"NL"}
    c6 = dict(c6, model=dict(c6["model"], cert_scenario="legacy"))
    m = dict(_allied(cfg)["M"], **{"lag:NL": 6.0, "deadline_q:NL": 1.0})
    first = grid.cut_step(p)
    k1 = first + grid.steps(1.0)
    want = np.arange(k1 + 1, grid.n)
    for name, f in (("imposed", {"cb": 1.0, "ca": 0.0}), ("certified", {"cb": 0.0, "ca": 1.0})):
        with monkeypatch.context() as mp:
            mp.setattr(reach, "factors", lambda p, cfg, lever, f=f: f if lever == "NL" else None)
            fd = {}
            for r in (rd, 0.0):
                q = dict(p, **{"svc.scanner_q1.repair_down": r})
                fd[r] = china.simulate(q, c6, grid, m, base=china.simulate(q, c6, grid))["fade"]["ai"]
        on = np.flatnonzero(fd[rd] != fd[0.0])
        assert np.array_equal(on, want), (name, on)
        np.testing.assert_allclose(fd[rd][on], fd[0.0][on] * (1 - rd), rtol=1e-12, atol=0)
    # the Dutch lever's parts off: no clock, no term (the servicing cut alone does not carry it)
    m_off = dict(m, **{"off:part:stage_optics": True, "off:part:gen_spares": True})
    fd = [china.simulate(q, c6, grid, m_off, base=china.simulate(q, c6, grid))["fade"]["ai"] for q in (p, dict(p, **{"svc.scanner_q1.repair_down": 0.0}))]
    assert np.array_equal(fd[0], fd[1]) and np.any(fd[0] < 1)


def test_repair_down_clock_takes_the_allys_own_easing_d_rs_fade_07i(setup, draws):
    """D-RS-FADE-07i item 1 (FB-FD-01): the litho parts clock is the legal cut after relief_of (the ally's own easing, the US
    fold's relief), leakage still excluded. In an M-fold-allies draw where the US folds and NL follows, repair_down's term on the
    Dutch parts drops with ease_goods:NL: once NL has eased, the fade with the row is the fade at 0 times 1 - rd x (1 - g), g the
    drawn goods relief; with NL not following it stays 1 - rd."""
    cfg, _, grid = setup
    c6 = _c6(cfg)
    a = _allied(cfg)["M-fold-allies"]
    rd = draws[0]["svc.scanner_q1.repair_down"]
    p = dict(draws[0], **{a["concession_u"]: 0.0, a["ease_u:NL"]: 0.0, a["ease_u:JP"]: 1.0})
    g = p[a["ease_goods:NL"]]
    assert rd > 0 and 0 < g < 1

    def ratio(q):
        fd = [china.simulate(x, c6, grid, a, base=china.simulate(x, c6, grid))["fade"]["ai"] for x in (q, dict(q, **{"svc.scanner_q1.repair_down": 0.0}))]
        return fd[0][-1] / fd[1][-1]

    np.testing.assert_allclose(ratio(p), 1 - rd * (1 - g), rtol=1e-12)
    np.testing.assert_allclose(ratio(dict(p, **{a["ease_u:NL"]: 1.0})), 1 - rd, rtol=1e-12)


def test_an_imposed_scenario_reads_3c3_throughout(setup, draws, monkeypatch):
    cfg, _, grid = setup
    # repair_down 0: under fade_form reach (the default) it is a parts term on the litho parts clock (D-RS-FADE-07d item 4), which
    # the servicing factors do not touch; this test is about the servicing cut (repair_down's own test above)
    p = dict(draws[0], **{"svc.scanner_q1.repair_down": 0.0})
    c6 = _c6(cfg)
    base = china.simulate(p, c6, grid)
    a = _allied(cfg)["M-NLimposed"]
    res = {}
    for name, f in (("cb", {"cb": 1.0, "ca": 0.0}), ("ca", {"cb": 0.0, "ca": 1.0})):
        with monkeypatch.context() as mp:
            mp.setattr(reach, "factors", lambda p, cfg, lever, f=f: f if lever == "NL" else None)
            res[name] = china.simulate(p, c6, grid, a, base=base)["fade"]["ai"]
    assert res["cb"][-1] < 1.0 and np.all(res["ca"] == 1.0)
    assert reach.imposed_service({"service:NL": "scenario.service_denial.imposed"}, "NL")
    assert reach.imposed_service({"imposed:JP": True}, "JP") and not reach.imposed_service({"service:NL": "scenario.service_denial.aligned"}, "NL")


def test_the_reach_lowers_the_servicing_cut(setup, draws):
    """At Q8's reach the mirror's service fade is shallower than under Q5's broad rule, in every draw."""
    cfg, _, grid = setup
    m = _allied(cfg)["M"]
    for p in draws:
        new, old = _c6(cfg), _c6(cfg, service_reach="broad")
        fn = china.simulate(p, new, grid, m, base=china.simulate(p, new, grid))["fade"]["ai"]
        fo = china.simulate(p, old, grid, m, base=china.simulate(p, old, grid))["fade"]["ai"]
        assert np.all(fn >= fo - 1e-15) and fn[-1] > fo[-1]


# --- (d) the BIS response -----------------------------------------------------------------------------------------------------------


def test_bis_response_maps_the_3c3_cells(setup, draws):
    cfg, table, _ = setup
    for p in draws:
        for cat in reach.ALLY_SET:
            name = f"reach.cb.{cat}"
            lo, c, hi = p["_rows"][name]
            x = p[name]
            assert reach.cell(p, "cb", cat) == x
            low, high = reach.cell(p, "cb", cat, resp="R-component"), reach.cell(p, "cb", cat, resp="R-direct")
            assert lo - 1e-12 <= low <= c + 1e-12 and c - 1e-12 <= high <= hi + 1e-12, cat
            for r in ("R-slow", "R-modify", "unspecified"):
                assert reach.cell(p, "cb", cat, resp=r) == x
    # monotone in the draw, and the ends map to the ends
    p = dict(draws[0])
    lo, c, hi = p["_rows"]["reach.cb.ally_home"]
    for x, want_lo, want_hi in ((lo, lo, c), (hi, c, hi)):
        p["reach.cb.ally_home"] = x
        assert np.isclose(reach.cell(p, "cb", "ally_home", resp="R-component"), want_lo)
        assert np.isclose(reach.cell(p, "cb", "ally_home", resp="R-direct"), want_hi)
    f = {r: reach.factors(draws[1], _c6(cfg, bis_response=r), "NL") for r in reach.RESPONSES}
    assert f["R-component"]["cb"] < f["R-direct"]["cb"]
    assert all(f[r]["ca"] == f["unspecified"]["ca"] for r in reach.RESPONSES)  # the response moves the 3(c)(3) column only
    assert reach.factors(draws[1], _c6(cfg, bis_response="R-direct"), "US") == reach.factors(draws[1], _c6(cfg), "US")
    with pytest.raises(ValueError):
        reach.factors(draws[1], _c6(cfg, bis_response="R-sideways"), "NL")


# --- (e) coherent pairs -------------------------------------------------------------------------------------------------------------


def test_coherent_pairs():
    status = {(c, r): s for c, r, s in reach.combinations()}
    for c in reach.C_B:
        assert status[c, "unspecified"] == status[c, "R-direct"] == status[c, "R-component"] == "coherent"
    assert status["C-B-slow", "R-slow"] == status["C-B-partial", "R-modify"] == "coherent"
    assert status["C-B-fast", "R-slow"] == status["C-B-partial", "R-slow"] == "incoherent"
    assert status["C-B-fast", "R-modify"] == status["C-B-slow", "R-modify"] == "incoherent"
    for c in ("C-A", "C-none"):
        assert status[c, "unspecified"] == "coherent" and all(status[c, r] == "ignored" for r in reach.RESPONSES[1:])
    cfg = {"model": {"service_reach": "q8", "bill_text": "S4281", "bis_response": "R-slow", "cert_scenario": "C-B-fast"}}
    with pytest.raises(ValueError):
        reach.check(cfg, {"NL": 1})
    reach.check(dict(cfg, model=dict(cfg["model"], cert_scenario="C-B-slow")), {"NL": 1})
    reach.check(dict(cfg, model=dict(cfg["model"], cert_scenario={"NL": "C-A", "JP": "C-B-slow", "rest": "as_NL"})), {"NL": 1, "JP": 1, "KR": 1})


# --- (f) rows, derivations, research targets ----------------------------------------------------------------------------------------


def test_rows_are_q8s_values_with_their_grades(setup):
    _, table, _ = setup
    grades = {r["param_id"]: r for r in csv.DictReader(open(ROOT / "evidence/tables/parameter_grades.csv"))}
    q8 = {
        ("cur", "us_firm"): (0.3, 0.5, 0.7),
        ("us", "us_firm"): (0.85, 0.95, 1.0),
        ("cb", "us_firm"): (0.6, 0.85, 1.0),
        ("us", "a5_us"): (0, 0.3, 1.0),
        ("cb", "a5_us"): (0, 0.3, 1.0),
        ("cur", "us_firm_nonus"): (0.2, 0.4, 0.6),
        ("us", "us_firm_nonus"): (0.3, 0.7, 1.0),
        ("cur", "ally_home"): (0.05, 0.15, 0.3),
        ("cb", "ally_home"): (0.1, 0.4, 0.9),
        ("cur", "ally_china_sub"): (0.05, 0.15, 0.3),
        ("cb", "ally_china_sub"): (0.1, 0.35, 0.85),
        ("cur", "third_party"): (0.05, 0.15, 0.3),
        ("us", "third_party"): (0.2, 0.5, 0.9),
        ("cb", "third_party"): (0.05, 0.25, 0.7),
        ("cur", "remote"): (0.6, 0.8, 0.95),
        ("us", "remote"): (0.8, 0.95, 1.0),
        ("cb", "remote"): (0.8, 0.95, 1.0),
    }
    for (col, cat), v in q8.items():
        name = f"reach.{col}.{cat}"
        assert tuple(float(table.loc[name, k]) for k in ("value_low", "value_central", "value_high")) == v, name
        assert grades[name]["grade"] == "C", name
    for name in ("reach.cur.a5_us", "reach.ca.a5_us"):
        assert table.loc[name, "value_central"] in ("0", 0, 0.0) and grades[name]["grade"] == "C"
    for name, v in (("NL.service_reach_if_NL_adopts_denial", (0.3, 0.5, 0.7)), ("JP.service_reach_if_JP_acts", (0.2, 0.4, 0.6))):
        assert tuple(float(table.loc[name, k]) for k in ("value_low", "value_central", "value_high")) == v and grades[name]["grade"] == "C"
    weights = [k for k in table.index if k.startswith("reach.w.")]
    assert len(weights) == len(reach.US_SET) + len(reach.ALLY_SET)
    for name in weights:
        assert grades[name]["grade"] == "D", name
        lo, c, hi = (float(table.loc[name, k]) for k in ("value_low", "value_central", "value_high"))
        assert hi >= 2 * c and lo <= c / 2, name  # wide: at least a factor of two either side of the central


def test_derivations_carry_counsel_tags():
    der = {r["param_id"]: r for r in csv.DictReader(open(ROOT / "evidence/tables/derivations.csv"))}
    names = [k for k in der if (k.startswith("reach.") and not k.endswith((".SA6691", ".NDAA10323"))) or k.endswith(("_adopts_denial", "_if_JP_acts"))]
    assert len(names) == 32  # S. 4281's reach; the .SA6691 cells are the NDAA text's (block NDA, D-HC-50)
    for k in names:
        assert "counsel_q: " in der[k]["reason"], k


def test_research_targets_list_every_weight(setup):
    _, table, _ = setup
    rows = list(csv.DictReader(open(ROOT / "docs/phase8b/research_targets.csv")))
    listed = {r["parameter"] for r in rows if r["block"] == "SVC"}
    assert listed == {k for k in table.index if k.startswith("reach.w.")}
    assert all(r["grade"] == "D" for r in rows if r["block"] == "SVC")


def test_changes_for_the_chain(setup):
    _, table, _ = setup
    ch = yaml.safe_load(open(ROOT / "configs/phase8b_changes.yaml"))["changes"]["servicing reach"]
    want = {
        k
        for k in table.index
        if (k.startswith("reach.") and not k.endswith(".SA6691")) or k in ("NL.service_reach_if_NL_adopts_denial", "JP.service_reach_if_JP_acts")
    }  # the .SA6691 cells: block NDA
    assert set(ch) == want
