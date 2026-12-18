"""Phase 8, block STB (docs/prompts/TOY_MODEL_PHASE8.md section 3, the answers Q18-Q21; deviations D180-D184):
- Q18: the in-China stock (Q4-P03, Q4-P07) as the variant stock_in_china (model.stock_scope in_china);
- Q19: every group's tools counted fractionally (model.integer_tools false); the phase-7 rule (variant whole_tools_logic) and the
  phase-6 rule (variant hbm_whole_tools) stay;
- Q20: the KR and SG levers carried by the fold, M-fold-p4 and S4281 as NL and JP are (model.kr_sg_scenarios all; variant
  kr_sg_mirror_only);
- Q21: the US and Japanese bonders' heads follow their vendors' levers (model.bond_head_vendors all; variant bond_head_kr_sg).

(a) The old settings (variant stb_old) reproduce the phase-7 canonical run's per-draw outputs; (b) each old setting is the new rule with
the added keys or splits taken out; (c) each new rule does what the answer says."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from model import china, phase2
from model.core import PARAM_COLUMNS, load_params, make_grid, sample, values
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
P7_RUN = ROOT / "runs" / "p6-2c20f5afd7eb"  # the phase-7 canonical run (the phase-8 chain's reference)
# The variants that put the phase-8 defaults back to their phase-7 rules. This block's is stb_old; when other blocks' defaults are
# merged their old-setting variants join this tuple, so that the phase-7 run is still reproduced.
OLD_VARIANTS = (
    "stb_old",
    "sta_old",
    "cert_legacy",
    "svc_old",
    "fix046_old",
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
)  # D-HC-49's rules before (D253), D256's, D259's, block LB's, block CGH's   # (subtier_additive: FIX-078, block MT2; the six before: hill-climb MT's rules before) phase 8b's certification and servicing switches at phase 8's rules; FIX-046, FIX-050 and the hill-climb's GR, RS, TS, MG undone
HBM = ("hbm_tsv", "hbm_depo", "hbm_bond", "hbm_thin", "hbm_metro")


@pytest.fixture(scope="module")
def setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    # D-PILZ-MERGE-ALLCOMPUTE-01: block STB's in-China rows are tested on the frontier-usable stock (the default before; stock_fu_t2k)
    cfg = dict(cfg, model=dict(cfg["model"], **cfg["variants"]["stock_fu_t2k"]))
    return cfg, load_params(ROOT / cfg["params_dir"]), make_grid(cfg["horizon"])


@pytest.fixture(scope="module")
def draws(setup):
    _, table, _ = setup
    names, X = sample(table, 4, seed=11)
    return [values(table)] + [values(table, dict(zip(names, x))) for x in X]


def _with(cfg, **model):
    return dict(cfg, model=dict(cfg["model"], **model))


def _allied(cfg):
    return phase2.specs(dict(cfg, phase2=cfg["phase6"]))[0]


def _old(cfg):
    for v in OLD_VARIANTS:
        cfg = variant_cfg(cfg, v)
    return cfg


def _same(a, b):
    """The China block's outputs equal exactly: compute, chip output, the stock and every group's tools and chips."""
    return (
        np.array_equal(a["C"], b["C"])
        and np.array_equal(a["chip_rate"], b["chip_rate"])
        and np.array_equal(a["N_Z"], b["N_Z"])
        and all(np.array_equal(a["U"][g][v], b["U"][g][v]) and np.array_equal(a["N"][g][v], b["N"][g][v]) for g in a["U"] for v in "WD")
        and all(np.array_equal(a["chips"][g], b["chips"][g]) for g in a["chips"])
    )


def _drop(c_a, keys):
    return {k: v for k, v in c_a.items() if k not in keys}


KR_SG_KEYS = lambda c_a: [k for k in c_a if k.rsplit(":", 1)[-1] in ("KR", "SG")]  # noqa: E731


# --- (a) the old settings are the phase-7 model -----------------------------------------------------------------------------------


def test_old_settings_reproduce_the_phase7_canonical_run(setup):
    """With the block's flags at their phase-7 values (stb_old) and the phase-7 run's parameter table, every China-side series of its lead
    slice is reproduced draw for draw on the pairs the block touches (the fold, phase 4's fold, S4281, and the mirror's HBM cuts)."""
    from model.p6out import LEAD, slice_cfg

    cfg, _, grid = setup
    path = P7_RUN / "outputs" / "draws.parquet"
    if not path.exists():
        pytest.skip("the phase-7 run's per-draw outputs are not here (gitignored; pipeline.runs.outputs)")
    table = pd.read_csv(P7_RUN / "params_used.csv", dtype=str, keep_default_na=False).set_index("param")[PARAM_COLUMNS[1:]]
    pairs = [["M", "R0"], ["M-full", "R0"], ["M-fold", "TCf"], ["M-fold-p4", "TCf"], ["S4281", "R0"], ["M-NLimposed", "R0"]]
    base = slice_cfg(dict(cfg, phase2=dict(cfg["phase6"], report={"stb": pairs}), stochastic=dict(cfg["stochastic"], draws=8)), *LEAD)
    old = _old(base)
    assert (old["model"]["integer_tools"], old["model"]["kr_sg_scenarios"], old["model"]["bond_head_vendors"]) == (True, "mirror", "kr_sg")
    _, _, stack, _ = phase2.ensemble(table, old, grid)
    o = pd.read_parquet(path)
    o = o[(o.slice == "p-central_op-" + LEAD[1]) & (o.draw < 8)]
    n = 0
    for a, r in pairs:
        for s in ("delay_china_installed", "rest_loss", "fade_loss_ai", "fade_loss_rest", "relative_installed"):
            w = o[(o.allied == a) & (o.retaliation == r) & (o.series == s)].pivot(index="draw", columns="q_since_cut", values="value").sort_index()
            assert len(w) == 8, (a, r, s)
            assert np.allclose(stack[a, r][s][:, w.columns.to_numpy()], w.to_numpy(), rtol=0, atol=1e-9), (a, r, s)
            n += 1
    assert n == len(pairs) * 5


def test_old_variants_name_the_rule_before(setup):
    cfg, _, _ = setup
    v, m = cfg["variants"], cfg["model"]
    assert (m["integer_tools"], m["stock_scope"], m["kr_sg_scenarios"], m["bond_head_vendors"]) == (False, "with_offshore", "all", "all")
    assert v["whole_tools_logic"] == {"integer_tools": True}
    assert v["hbm_whole_tools"] == {"integer_tools": True, "hbm_whole_tools": True}
    assert v["kr_sg_mirror_only"] == {"kr_sg_scenarios": "mirror"} and v["bond_head_kr_sg"] == {"bond_head_vendors": "kr_sg"}
    assert v["stb_old"] == {"integer_tools": True, "kr_sg_scenarios": "mirror", "bond_head_vendors": "kr_sg"}
    assert v["stock_in_china"] == {"stock_scope": "in_china"}
    # the phase-7 chain's settings keep the phase-7 rules (chain7_phase6 the phase-6 ones)
    for name in ("chain7_phase6", "chain7_q4q6", "chain7_q7"):
        assert variant_cfg(cfg, name)["model"]["integer_tools"] is True, name
    assert variant_cfg(cfg, "chain7_q7")["model"]["kr_sg_scenarios"] == "mirror"
    assert variant_cfg(cfg, "chain7_q7")["model"]["bond_head_vendors"] == "kr_sg"


def test_robustness_set(setup):
    """stock_in_china joins the robustness set beside stock_all, fu_1k and fu_10k, and the rules Q20 and Q21 replaced join it as phase 7's
    replaced rules did; the whole-tool rules stay outside it (an artefact of rounding, as phase 7 judged hbm_whole_tools). The plan agrees."""
    cfg, _, _ = setup
    specs = cfg["phase6"]["specs"]
    for s in ("stock_in_china", "kr_sg_mirror_only", "bond_head_kr_sg", "stock_all", "fu_1k", "fu_10k"):
        assert s in specs, s
    assert "whole_tools_logic" not in specs and "hbm_whole_tools" not in specs
    plan = yaml.safe_load(open(ROOT / "analysis_plan/analysis_plan.yaml"))
    assert plan["robustness_rule"]["specs"] == specs


# --- Q18: the in-China stock ----------------------------------------------------------------------------------------------------------


def test_in_china_with_the_default_rows_and_no_offshore_compute_is_the_default(setup, draws):
    """The zero-effect limit: with the in-China rows equal to the default's and no compute rented abroad (no leased starting pool, no
    rented stream), stock_in_china is the default exactly, baseline and scenario, under the FU stock and under every chip."""
    cfg, _, grid = setup
    for flags in ({}, {"stock_def": "all"}):
        c = _with(cfg, **flags)
        ic = _with(c, stock_scope="in_china")
        for p in draws:
            q = p | {
                "conv.N_Z0_quarters.in_china": p["conv.N_Z0_quarters"],
                "conv.fu.N_Z0_quarters.T2k.in_china": p["conv.fu.N_Z0_quarters.T2k"],
                "conv.rent_stock0": 0.0,
                "nonfab.rented.share": 0.0,
            }
            b0, b1 = china.simulate(q, c, grid), china.simulate(q, ic, grid)
            assert _same(b0, b1) and np.array_equal(b0["C_used"], b1["C_used"])
            s = {"US": 1.0, "NL": 1.0, "JP": 1.0, "CHIPS": 1.0, "sunset": False}
            assert _same(china.simulate(q, c, grid, s, base=b0), china.simulate(q, ic, grid, s, base=b1))


def test_in_china_reads_its_rows_and_leaves_out_offshore_compute(setup, draws):
    """stock_in_china: no rented compute at any step, and the starting stock scales with the in-China row (of the FU stock under fu, of
    every chip under stock_all), not with the default's."""
    cfg, _, grid = setup
    for spec, row in (("default", "conv.fu.N_Z0_quarters.T2k.in_china"), ("stock_all", "conv.N_Z0_quarters.in_china")):
        c = variant_cfg(variant_cfg(variant_cfg(cfg, spec), "stock_in_china"), "compliant_stock0_none")  # block DR: the row alone
        for p in draws:
            z = china.simulate(p, c, grid)
            assert np.all(z["rented"] == 0.0) and np.all(z["nonfab"]["rented"] == 0.0)
            assert z["N_Z"][0] > 0
            twice = china.simulate(p | {row: 2 * p[row]}, c, grid)
            assert np.isclose(twice["N_Z"][0], 2 * z["N_Z"][0], rtol=1e-12)
            other = "conv.fu.N_Z0_quarters.T2k" if spec == "default" else "conv.N_Z0_quarters"
            moved = china.simulate(p | {other: 2 * p[other]}, c, grid)
            assert np.array_equal(moved["N_Z"][:1], z["N_Z"][:1])
        assert china.simulate(draws[0], variant_cfg(cfg, "default"), grid)["rented"].max() > 0  # the default rents abroad


def test_in_china_has_no_frontier_usable_row_at_other_thresholds(setup, draws):
    cfg, _, grid = setup
    for spec in ("fu_1k", "fu_10k"):
        with pytest.raises(AssertionError, match="in_china"):
            china.simulate(draws[0], variant_cfg(variant_cfg(cfg, spec), "stock_in_china"), grid)


def test_q4_p03_and_p07_are_adopted_and_check():
    from pipeline.evidence import proposals

    specs = {p["id"]: p for p in proposals.specs()}
    for pid, param in (("Q4-P03", "conv.N_Z0_quarters.in_china"), ("Q4-P07", "conv.fu.N_Z0_quarters.T2k.in_china")):
        assert specs[pid]["status"] == "adopted" and specs[pid]["param"] == param and "stock_in_china" in specs[pid]["reason"]
    assert [x for x in proposals.check() if x.startswith("Q4-")] == []
    table = load_params(ROOT / "params")
    # Q4's 7|12|22 and 3|6|13, re-dated from the end of 2027Q1 to end-2026, the model's t=0 (D-RS-D1T-01/01b: the whole range down by
    # Q4's own Monte Carlo shift, 1.3 and 0.7 quarters)
    assert tuple(table.loc["conv.N_Z0_quarters.in_china", ["value_low", "value_central", "value_high"]]) == ("5.7", "10.7", "20.7")
    assert tuple(table.loc["conv.fu.N_Z0_quarters.T2k.in_china", ["value_low", "value_central", "value_high"]]) == ("2.3", "5.3", "12.3")


# --- Q19: every group counted fractionally ------------------------------------------------------------------------------------------


def test_every_group_is_fully_up_at_baseline(setup, draws):
    """Counted fractionally (default), no group of the fleet loses a tool to a floor at baseline; under the phase-7 rule
    (whole_tools_logic) the logic groups do lose their floor (under one tool per part alternative) and the HBM groups do not; under the
    phase-6 rule (hbm_whole_tools) every group is floored."""
    cfg, _, grid = setup
    for p in draws:
        runs = {s: china.simulate(p, variant_cfg(cfg, s), grid) for s in ("default", "whole_tools_logic", "hbm_whole_tools")}
        for g in runs["default"]["U"]:
            down = {s: z["N"][g]["W"] - z["U"][g]["W"] for s, z in runs.items()}
            assert np.allclose(down["default"], 0.0, atol=1e-9), (g, down["default"].max())
            if g in HBM:
                assert np.allclose(down["whole_tools_logic"], 0.0, atol=1e-9), g
            else:
                assert np.all(down["whole_tools_logic"] <= 3.0) and np.array_equal(down["whole_tools_logic"], down["hbm_whole_tools"]), g
        assert any(np.any(runs["whole_tools_logic"]["N"][g]["W"] - runs["whole_tools_logic"]["U"][g]["W"] > 1e-9) for g in runs["default"]["U"] if g not in HBM)


def test_the_logic_groups_change_by_under_one_percent(setup, draws):
    """What phase 7 reported for the answer (under 1% on the logic groups): baseline chip output and compute under the default against
    the phase-7 rule."""
    cfg, _, grid = setup
    for p in draws:
        a, b = china.simulate(p, cfg, grid), china.simulate(p, variant_cfg(cfg, "whole_tools_logic"), grid)
        assert np.all(np.abs(b["chip_rate"] / a["chip_rate"] - 1) < 0.01) and np.all(np.abs(b["C"] / a["C"] - 1) < 0.01)


def test_whole_tools_flags(setup, draws):
    """The variants are the flags they name: the phase-7 rule floors exactly the logic groups, the phase-6 rule every group."""
    cfg, _, grid = setup
    p = draws[1]
    assert _same(china.simulate(p, variant_cfg(cfg, "whole_tools_logic"), grid), china.simulate(p, _with(cfg, integer_tools=True, hbm_whole_tools=False), grid))
    assert _same(china.simulate(p, variant_cfg(cfg, "hbm_whole_tools"), grid), china.simulate(p, _with(cfg, integer_tools=True, hbm_whole_tools=True), grid))
    assert _same(china.simulate(p, cfg, grid), china.simulate(p, _with(cfg, hbm_whole_tools=True), grid))  # nothing floored either way


# --- Q20: KR and SG in the fold, phase 4's fold and S4281 -------------------------------------------------------------------------------


def test_the_scenarios_carry_kr_and_sg_as_nl_and_jp(setup):
    cfg, _, _ = setup
    a = _allied(cfg)
    for name in ("M-fold", "M-full-fold", "M-fold-allies", "M-fold-NLsolo", "M-fold-p4"):
        assert a[name]["cert_extra:KR"] == a[name]["cert_extra:SG"] == a[name]["cert_extra:NL"] == a[name]["cert_extra:JP"], name
    assert a["M-fold-p4"]["relief_levers"] == "US,NL,JP,KR,SG" and a["M-fold"]["relief_levers"] == "US"
    s = a["S4281"]
    assert s["hbm_kr_sg"] == "extend" and s["KR"] == s["SG"] == s["NL"] == 1
    for k in ("eff", "service", "lag"):
        assert s[f"{k}:KR"] == s[f"{k}:SG"] == s[f"{k}:NL"] == s[f"{k}:JP"], k


def test_mirror_only_is_the_phase7_scenarios(setup, draws):
    """kr_sg_mirror_only: M-fold without its KR and SG certification slip, M-fold-p4 relieving US, NL and JP only, and S4281 without any KR
    or SG key, each exactly; the mirror itself is the same under both settings."""
    cfg, _, grid = setup
    old = variant_cfg(cfg, "kr_sg_mirror_only")
    a = _allied(cfg)
    phase7 = {
        "M-fold": _drop(a["M-fold"], ("cert_extra:KR", "cert_extra:SG")),
        "M-fold-p4": _drop(a["M-fold-p4"], ("cert_extra:KR", "cert_extra:SG")) | {"relief_levers": "US,NL,JP"},
        "S4281": _drop(a["S4281"], KR_SG_KEYS(a["S4281"]) + ["hbm_kr_sg"]),
    }
    for p in draws:
        q = p | {"fold.u": 0.0, "fold.cert_extra_q": 3.0}  # the fold happens, with a slip
        for x in (p, q):
            base = china.simulate(x, old, grid)
            for name, c_a in phase7.items():
                assert _same(china.simulate(x, old, grid, a[name], base=base), china.simulate(x, old, grid, c_a, base=base)), name
            assert _same(china.simulate(x, old, grid, a["M"], base=base), china.simulate(x, cfg, grid, a["M"], base=base))


def test_the_fold_slips_kr_and_sg_certification(setup, draws):
    """Where the fold happens with a slip, the Korean and Singaporean certifications come later, as the Dutch and Japanese do: the bonders
    keep at least the tools they kept without the slip, more while it lasts, and no other group changes. Shown under late_cert none (a cut
    only from certification): under the default late_cert deadline the cut runs from the deadline at the imposed leakage until
    certification, and KR and SG have no imposed-extra row (none proposed by Q7), so their imposed and certified leakage are equal and
    the slip changes nothing for them (docs/phase8/readings/STB.md)."""
    cfg, table, grid = setup
    cfg = _with(cfg, cert_scenario="legacy")  # phase 8's rule (phase 8b: model.cert_scenario; under C-B the slip delays the (c)(3) rule)
    a = _allied(cfg)
    p = values(table, {"fold.u": 0.0, "fold.cert_extra_q.S4281": 6.0, "ally.leakage.KR": 0.0, "ally.cert_q.KR": 0.0, "ally.cert_q.SG": 0.0})
    # under Q5's servicing rule (svc_old): under Q8's reach (phase 8b) the imposed window's servicing reads the 3(c)(3) column and the
    # certified one the ally's own law, so the slip moves KR and SG's servicing too (docs/phase8b/readings/SVC.md)
    old = variant_cfg(cfg, "svc_old")
    base = china.simulate(p, old, grid)
    assert _same(
        china.simulate(p, old, grid, a["M-fold"], base=base), china.simulate(p, old, grid, _drop(a["M-fold"], ("cert_extra:KR", "cert_extra:SG")), base=base)
    )
    cfg = _with(cfg, late_cert="none")
    base = china.simulate(p, cfg, grid)
    new = china.simulate(p, cfg, grid, a["M-fold"], base=base)
    without = china.simulate(p, cfg, grid, _drop(a["M-fold"], ("cert_extra:KR", "cert_extra:SG")), base=base)
    nb, wb = new["N"]["hbm_bond"]["W"], without["N"]["hbm_bond"]["W"]
    assert np.all(nb >= wb - 1e-9) and np.any(nb > wb + 1e-9)
    for g in base["N"]:
        if g != "hbm_bond":
            assert np.array_equal(new["N"][g]["W"], without["N"][g]["W"]), g


def test_phase4_fold_relieves_kr_and_sg(setup):
    """M-fold-p4 gives back KR's and SG's cuts with every other lever's: with full relief from the start, KR and SG bite on nothing."""
    cfg, table, grid = setup
    cfg = variant_cfg(cfg, "no_stockpile")  # D-HC-49: bonders bought ahead of the cut would sit on top of the relief
    a = _allied(cfg)
    p = values(
        table, {"fold.u": 0.0, "fold.relief_goods": 1.0, "fold.relief_service": 1.0, "ally.leakage.KR": 0.0, "ally.cert_q.KR": 0.0, "ally.cert_q.SG": 0.0}
    )
    base = china.simulate(p, cfg, grid)
    run = china.simulate(p, cfg, grid, a["M-fold-p4"], base=base)["N"]["hbm_bond"]["W"]
    none = china.simulate(p, cfg, grid, a["M-fold-p4"] | {"KR": 0, "SG": 0}, base=base)["N"]["hbm_bond"]["W"]
    kept = china.simulate(p, cfg, grid, a["M-fold-p4"] | {"relief_levers": "US,NL,JP"}, base=base)["N"]["hbm_bond"]["W"]
    assert kept[-1] < none[-1] - 1e-9  # unrelieved, the KR and SG cuts bite
    assert np.all(run >= kept - 1e-9) and run[-1] > kept[-1] + 1e-9


def test_s4281_cuts_kr_and_sg_on_the_aligned_rows(setup, draws):
    """S4281 cuts the Korean and Singaporean bonders as it cuts NL and JP: the bonders lose tools against S4281 without them, and no other
    group changes."""
    cfg, table, grid = setup
    a = _allied(cfg)
    s = a["S4281"]
    stripped = _drop(s, KR_SG_KEYS(s) + ["hbm_kr_sg"])
    for p in draws[:3]:
        base = china.simulate(p, cfg, grid)
        run, without = china.simulate(p, cfg, grid, s, base=base), china.simulate(p, cfg, grid, stripped, base=base)
        assert run["N"]["hbm_bond"]["W"][-1] < without["N"]["hbm_bond"]["W"][-1]
        for g in base["N"]:
            if g != "hbm_bond":
                assert np.array_equal(run["N"][g]["W"], without["N"][g]["W"]), g


# --- Q21: every bonder's heads follow its vendor's lever ---------------------------------------------------------------------------------


def test_bond_heads_split_by_every_vendor(setup, draws):
    """Default: the bond head is one alternative per vendor lever (US, JP, KR, SG) at that vendor's share of the bonders, and the uncut rest;
    bond_head_kr_sg (phase 7): KR and SG only, the US and Japanese bonders' heads in the rest."""
    cfg, _, _ = setup
    old = variant_cfg(cfg, "bond_head_kr_sg")
    for p in draws:
        split = china.vendors(p, cfg, "hbm_bond")
        new = {s["name"]: (s["lever_name"], s["fleet_share"]) for s in china.part_specs(p, cfg) if s["group"] == "hbm_bond"}
        was = {s["name"]: (s["lever_name"], s["fleet_share"]) for s in china.part_specs(p, old) if s["group"] == "hbm_bond"}
        for lever in ("US", "JP", "KR", "SG"):
            if lever in split:
                assert new[f"bond_head_{lever.lower()}"] == (lever, split[lever]), lever
        assert (
            set(was) <= {"bond_head_kr", "bond_head_sg", "bond_head_other"} and was["bond_head_other"][1] >= 1 - split.get("KR", 0) - split.get("SG", 0) - 1e-9
        )
        assert np.isclose(sum(x[1] for x in new.values()), 1.0)


def test_a_us_cut_reaches_the_us_bonders_heads(setup, draws):
    """A US cut alone now stops the US bonders' heads (and only those of the bond heads); under bond_head_kr_sg it stopped none."""
    cfg, _, grid = setup
    old = variant_cfg(cfg, "bond_head_kr_sg")
    for p in draws[:3]:
        if "US" not in (china.vendors(p, cfg, "hbm_bond") or {}):
            continue
        for c, heads in ((cfg, {"bond_head_us"}), (old, set())):
            base = china.simulate(p, c, grid)
            run = china.simulate(p, c, grid, {"US": 1.0, "hbm_kr_sg": True}, base=base)
            moved = {n for n in run["m"] if n.startswith("bond_head") and not np.array_equal(run["m"][n], base["m"][n])}
            assert moved == heads, (moved, heads)


def test_bond_heads_with_no_us_or_japanese_bonders_are_the_phase7_rule(setup, draws):
    """The zero-effect limit: with no US or Japanese bonders the default is bond_head_kr_sg exactly, baseline and the mirror."""
    cfg, _, grid = setup
    old = variant_cfg(cfg, "bond_head_kr_sg")
    a = _allied(cfg)
    for p in draws:
        q = p | {"hbm.bond.share_us": 0.0, "hbm.bond.share_jp": 0.0}
        b1, b0 = china.simulate(q, cfg, grid), china.simulate(q, old, grid)
        assert _same(b1, b0)
        for name in ("M", "M-full", "M-fold"):
            assert _same(china.simulate(q, cfg, grid, a[name], base=b1), china.simulate(q, old, grid, a[name], base=b0)), name
