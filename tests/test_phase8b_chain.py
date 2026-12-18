"""Phase 8b's paired chain of effects (model.p7out with configs/toy.yaml phase8b; docs/prompts/TOY_MODEL_PHASE8B_Q8.md 6.1): every
parameter row that differs from phase 8's canonical run (p6-66109b1a0114) belongs to a step, the rows the new structure reads before
their own step are at their old values, and the first step (phase 8's model on that run's parameters) reproduces its lead slice draw for
draw."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from model import p7out, phase2
from model.core import load_params, make_grid
from model.p6out import LEAD, slice_cfg
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
STEPS = [
    "phase 8",
    "Q8 evidence",
    "certification",
    "servicing reach",
    "timing",
    "Q5 supersessions",
    "FIX-046",
    "FIX-050",
    "D-HC-12",
    "import rate",
    "D-HC-15",
    "D-HC-13",
    "TC depth split",
    "nd_magnet split",
    "dy_magnet split",
    "FIX-051",
    "D-HC-23 values",
    "nd_magnet supply_own",
    "consumable cover",
    "D-HC-26 values",
    "D-HC-30 evidence",
    "hbm binding headroom",
    # hill-climb MT's rule steps (docs/hillclimb/readings/MT.md) and the corpus re-derivation's values (D-HC-41, D-HC-42)
    "MT drift common",
    "MT leak class",
    "MT esc vendors",
    "MT cells",
    "FIX depth total",
    "MT supply demand",
    "D-HC-42 values",
    "MT2 drift copula",
    "FIX-078",
    "MT2 ally leak",
    "MT2 west perf embodied",
    "FIX-079",  # hill-climb MT2 (FE8-3, FE8-5, FE7-3)
    "MT3 west perf fleet",
    "FIX-080",  # hill-climb MT3 (FE10-1: D250 reverted; FE10-5)
    "D-HC-49 values",
    "D-HC-49 certification",
    "D-HC-49 resist",
    "D-HC-49 stockpiling",
    "D-HC-50 rows",
    "PAP values",
    "D256 setup share",
    "D259 ageing pulses",
    "FIX-083 mem basis",
    "D-HC-54 values",
    "FIX-084 parts room",
    "CC compliant",
    "LB drift combine",
    "CGH hbm growth",
    "DR compliant stock",
    "DR demand response",
    "SPL front-end split",
    "TIDY near split",
    "MEMT share value",
    "FX11 licensed cap",
    "FX13 lag basis",
    "FX13 offshore bound",
    "FX13 ration latch",
    "OBC outbid outside",
    "HIP hbm buildout",
    "RFP rf pace",
    "FX16 response cap",
    "HBC hbm beta",
    "v3 allies values",
    "v3 rented runoff",
    "v4 west channels",
    "v4 power values",
    "R2 near need",
]  # D-HC-66 / D-HC-67 (13 Nov 2026): the v4 West rule (rows of channel power2 and deal.q ride on it) and the power rows
# v3 (D-HC-61, D-HC-62); hill-climb OBC, blocks HIP and RFP, FX16, block HBC   # the decisions D253; the last on the default model
# hill-climb MT's rules before (variants drift_independent, leak_goods, esc_origin_lever, tc_cells_shared, retal_depth_increment and
# the West supply rule's old setting): every step up to block HB's runs them
# the decisions D-HC-49, D253: the four rules before, in every step up to the last four
HC49_OLD = {
    "cert_scenario": {"NL": "C-B-fast", "JP": "C-B-fast", "rest": "as_NL"},
    "resist": "companion",
    "surge": False,
    "pullforward": False,
    "surge_parts": "tool",
    "surge_window": "cut",
    "surge_scope": "all",
    "setup_loss": "exponent",
    "ageing_basis": "calendar",
    "mem_basis": "output",
    "parts_room": "none",
    "compliant": "none",
    "drift_combine": "sum",
    "chip_growth_hbm": "all",
    "demand_response": "off",
    "compliant_stock0": "none",
    "front_end_split": "pooled",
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
}  # west_v4 []: D-HC-66's v4 West channels at their rule before
MT2_OLD = {
    "drift_draws": "common",
    "subtier_shares": "additive",
    "ally_leak_scope": "all",
    "west_perf": "fleet",
    "cut_start_draw": "pert",
    "node_depth": "stated",
    **HC49_OLD,
}  # hill-climb MT2: the drift rule before the copula (drift_common), FIX-078's (subtier_additive)
MT_OLD = {
    "drift_draws": "independent",
    "leak_scope": "goods",
    "esc_follow_vendors": False,
    "tc_cells": "shared",
    "retal_depth": "increment",
    "west_supply_growth": "absolute",
    "subtier_shares": "additive",
    "ally_leak_scope": "all",
    "west_perf": "fleet",
    "cut_start_draw": "pert",
    "node_depth": "stated",
    **HC49_OLD,
}  # (the last four: FIX-078's and FE7-3's rules before, block MT2)


@pytest.fixture(scope="module")
def setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    return cfg, load_params(ROOT / cfg["params_dir"]), make_grid(cfg["horizon"])


def test_every_changed_row_belongs_to_a_step(setup):
    cfg, table, _ = setup
    steps, unattributed = p7out.step_tables(table, cfg, "phase8b")
    assert unattributed == [], unattributed
    assert [st["step"] for st, _ in steps] == STEPS
    assert steps[-1][0]["variant"] == "default"  # the last step is the default model
    last, now = steps[-1][1], table.loc[steps[-1][1].index]  # ... on the current parameter rows: every column the model
    cols = [c for c in last.columns if c != "note"]  # reads (a note is text; the hill-climb's block NT corrected 31)
    assert last[cols].equals(now[cols])


def test_the_old_rows_hold_their_old_values_until_their_step(setup):
    cfg, table, _ = setup
    steps, _ = p7out.step_tables(table, cfg, "phase8b")
    cols = ["value_low", "value_central", "value_high"]
    rows = p7out.change_rows(cfg, "phase8b")
    brings = {r: next(st["step"] for st in cfg["phase8b"]["chain"] if any(r in rows[c] for c in st.get("changes", []))) for r in cfg["phase8b"]["old_rows"]}
    assert brings == {
        "t.apa_overlay": "timing",
        "t.allied_rule": "timing",
        "retal.TC.depth.metals": "D-HC-23 values",
        "west.nd_magnet.supply_own": "D-HC-26 values",
        "hbm_thin.wheel_blade.cover_months": "D-HC-26 values",
    }
    for st, t in steps:
        for r, old in cfg["phase8b"]["old_rows"].items():
            done = STEPS.index(st["step"]) >= STEPS.index(brings[r])
            want = list(table.loc[r, cols]) if done else [f"{float(x):g}" for x in old]
            assert list(t.loc[r, cols]) == want, (st["step"], r)
    # the old values: no APA overlay (Q5's legal ceiling) and the (c)(3) rule's old counterpart, scenario.impose_lag_q
    assert [float(x) for x in cfg["phase8b"]["old_rows"]["t.allied_rule"]] == [float(table.loc["scenario.impose_lag_q", c]) for c in cols]


D345_OLD = {
    "dom_n0": "none",
    "dom_n0_tied": False,
    "dom_tool_parts": "none",
    "stock0_basis": "output",
    "nonfab_unit": "x_unit",
}  # D345 (D345a): D339's rule before, on every historical chain step


def test_each_step_turns_on_one_change(setup):
    cfg, _, _ = setup
    # D345a: every chain8b step carries D339's rule before (dom_n0 none, tied false) so the chain reproduces the pre-D345 runs; checked
    # here for each step, then the step's own settings are compared as before
    assert all({k: d.get(k) for k in D345_OLD} == D345_OLD for name, d in cfg["variants"].items() if name.startswith("chain8b_")), D345_OLD
    # D309: the chain8b steps after MT3's D252 (fleet the default then) carry west_perf fleet explicitly; every chain8b step runs fleet
    # except the MT2 steps that ran D250's embodied (chain8b_mt2w, chain8b_fix079), which the comparisons below still check
    emb = {"chain8b_mt2w", "chain8b_fix079"}
    assert all(d.get("west_perf") == "fleet" for name, d in cfg["variants"].items() if name.startswith("chain8b_") and name not in emb)
    d309 = {
        f"chain8b_{s}"
        for s in (
            "mt3w",
            "fix080",
            "h49v",
            "h49c",
            "h49s",
            "h49r",
            "h49d",
            "h59",
            "h83",
            "fix084",
            "cc",
            "lb",
            "cgh",
            "cs0",
            "dr",
            "spl",
            "tidy",
            "memt",
            "fx11",
            "fx13a",
            "fx13b",
            "fx13c",
            "obc",
            "hip",
            "rfp",
            "fx16",
            "hbc",
            "v3",
            "v4",
        )
    }  # the 29 steps D309 pinned
    # D360 (D-HC-88): every historical chain step (chain7_*, chain8_*, chain8b_*) carries the rerouting rule before (west_reroute
    # instant); checked here, then left out of the step-by-step comparisons
    chains = [name for name in cfg["variants"] if name.startswith(("chain7_", "chain8_", "chain8b_"))]
    assert chains and all(cfg["variants"][name].get("west_reroute") == "instant" for name in chains)
    # D-RS-CUTSTART-01b (d): likewise every chain step carries the cut-start draw before and LAGFIX-06's lookup before; checked here,
    # then left out of the step-by-step comparisons
    # D-PILZ-MERGE-SMUGGLING-01/-02: and the smuggled stream before the flip (smuggled_anchor fab)
    # D-PILZ-MERGE-SMUGGLING-03: and its response without the one-for-one bound (smuggled_response share)
    # D-PILZ-MERGE-INTEG-06: and the other PILZ merge flips' rules before (no Hong Kong H200 landing, no US-site migration, the US stock
    # unmirrored, and the frontier-usable stock where the step sets no stock definition of its own: the five phase-6/7 steps keep all)
    later = {
        "cut_start_floor": "none",
        "lag_rule": "lagfix02",
        "smuggled_anchor": "fab",
        "smuggled_response": "share",
        "licensed_hk_stock": "off",
        "rented_us_migration": "none",
        "us_stock_mirror": "off",
    }
    assert all({k: cfg["variants"][name].get(k) for k in later} == later for name in chains)
    stock = {name: cfg["variants"][name]["stock_def"] for name in chains}
    assert {n for n, x in stock.items() if x != "fu"} == {"chain7_phase6", "chain7_fix008", "chain7_d6", "chain7_q3", "chain7_q5"}
    assert all(stock[n] == "all" for n in ("chain7_phase6", "chain7_fix008", "chain7_d6", "chain7_q3", "chain7_q5"))  # their own (all chips)

    def pilz_fu(name, k, x):  # the PILZ merge's stock rule before, left out of the step-by-step comparisons as the keys above
        return name in chains and k == "stock_def" and x == "fu"

    v = {
        name: (
            {
                k: x
                for k, x in d.items()
                if k not in D345_OLD and k != "west_reroute" and k not in later and not (name in d309 and k == "west_perf") and not pilz_fu(name, k, x)
            }
            if name.startswith("chain8b_")
            else {k: x for k, x in d.items() if not (name in chains and (k == "west_reroute" or k in later)) and not pilz_fu(name, k, x)}
        )
        for name, d in cfg["variants"].items()
    }
    first = v[cfg["phase8b"]["chain"][0]["variant"]]
    for name in ("cert_legacy", "svc_old"):
        assert all(first[k] == x for k, x in v[name].items()), name
    assert first["import_backlog"] == "twice"  # FIX-046's rule before the fix (its variant fix046_old)
    cert = v["chain8b_cert"]
    assert cert["cert_scenario"] == HC49_OLD["cert_scenario"] and cert["service_reach"] == "broad" and cert["import_backlog"] == "twice"
    old = {
        "leak_runoff": "exponential",
        "tc_depth": "shared",  # D-HC-13's rule before (leak_runoff_exponential), block TS's
        "nd_magnet_share": "joint",
        "dy_magnet_share": "joint",  # (tc_depth_shared), block MG's (nd_magnet_joint), DY's
        "tc_depth_draw": "fold",  # and FIX-051's (tc_depth_fold), block SO's
        "nd_magnet_supply": "common",  # (nd_magnet_supply_common), block CS's
        "consumable_cover": "scaled",  # (consumable_cover_scaled), block HB's
        "hbm_headroom": "common",
        **MT_OLD,
    }  # (hbm_headroom_common), block MT's
    assert v["chain8b_svc"] == {"import_backlog": "twice", "growth_basis": "per_tool", "import_rate": "relative", **old}
    assert v["chain8b_fix046"] == {"growth_basis": "per_tool", "import_rate": "relative", **old}  # FIX-050's rule before (growth_per_tool)
    assert v["chain8b_fix050"] == {"import_rate": "relative", **old}  # block GR's rule before (its variant import_rate_relative)
    assert v["chain8b_gr"] == old
    hb = {"hbm_headroom": "common", **MT_OLD}  # block HB's rule before (hbm_headroom_common), MT's
    cs = {"consumable_cover": "scaled", **hb}  # block CS's rule before (consumable_cover_scaled)
    so = {"nd_magnet_supply": "common", **cs}
    assert v["chain8b_rs"] == {"tc_depth": "shared", "nd_magnet_share": "joint", "dy_magnet_share": "joint", "tc_depth_draw": "fold", **so}
    assert v["chain8b_ts"] == {"nd_magnet_share": "joint", "dy_magnet_share": "joint", "tc_depth_draw": "fold", **so}  # block TS's own step
    assert v["chain8b_mg"] == {"dy_magnet_share": "joint", "tc_depth_draw": "fold", **so}  # block MG's own step; DY's split at its rule before
    assert v["chain8b_dy"] == {"tc_depth_draw": "fold", **so}  # block DY's own step; FIX-051 at its rule before
    assert v["chain8b_fix051"] == so  # FIX-051's own step; blocks SO's and CS's rules before
    assert v["chain8b_so"] == cs  # block SO's own step; block CS's own cover at its rule before
    assert v["chain8b_cs"] == hb  # block CS's step and the two value steps; block HB's rule before
    chain = cfg["phase8b"]["chain"]
    i = [st["step"] for st in chain].index("hbm binding headroom")
    assert chain[i] == {"step": "hbm binding headroom", "variant": "chain8b_hb", "changes": ["hbm binding headroom"]}
    # MT's steps after block HB's, each turning on one of its rules; the next two on MT2's drift rule before (drift_common), then MT2's step
    assert [(st["variant"], st["changes"]) for st in chain[i + 1 :]] == [
        ("chain8b_mtd", ["MT drift common"]),
        ("chain8b_mtl", ["MT leak class"]),
        ("chain8b_mte", ["MT esc vendors"]),
        ("chain8b_mtc", ["MT cells"]),
        ("chain8b_fixd", ["FIX depth total"]),
        ("chain8b_mt2pre", ["MT supply demand"]),
        ("chain8b_mt2pre", ["D-HC-42 values"]),
        ("chain8b_mt2d", ["MT2 drift copula"]),
        ("chain8b_fix078", ["FIX-078"]),
        ("chain8b_mt2a", ["MT2 ally leak"]),
        ("chain8b_mt2w", ["MT2 west perf embodied"]),
        ("chain8b_fix079", ["FIX-079"]),
        ("chain8b_mt3w", ["MT3 west perf fleet"]),
        ("chain8b_fix080", ["FIX-080"]),
        ("chain8b_h49v", ["D-HC-49 values"]),
        ("chain8b_h49c", ["D-HC-49 certification"]),
        ("chain8b_h49r", ["D-HC-49 resist"]),
        ("chain8b_h49s", ["D-HC-49 stockpiling"]),
        ("chain8b_h49s", ["D-HC-50 rows"]),
        ("chain8b_h49s", ["PAP values"]),
        ("chain8b_h49d", ["D256 setup share"]),
        ("chain8b_h59", ["D259 ageing pulses"]),
        ("chain8b_h83", ["FIX-083 mem basis"]),
        ("chain8b_h83", ["D-HC-54 values"]),
        ("chain8b_fix084", ["FIX-084 parts room"]),
        ("chain8b_cc", ["CC compliant"]),
        ("chain8b_lb", ["LB drift combine"]),
        ("chain8b_cgh", ["CGH hbm growth"]),
        ("chain8b_cs0", ["DR compliant stock"]),
        ("chain8b_dr", ["DR demand response"]),
        ("chain8b_spl", ["SPL front-end split"]),
        ("chain8b_tidy", ["TIDY near split"]),
        ("chain8b_memt", ["MEMT share value"]),
        ("chain8b_fx11", ["FX11 licensed cap"]),
        ("chain8b_fx13a", ["FX13 lag basis"]),
        ("chain8b_fx13b", ["FX13 offshore bound"]),
        ("chain8b_fx13c", ["FX13 ration latch", "QV robustness rows"]),
        ("chain8b_obc", ["OBC outbid outside"]),
        ("chain8b_hip", ["HIP hbm buildout"]),
        ("chain8b_rfp", ["RFP rf pace"]),
        ("chain8b_fx16", ["FX16 response cap"]),
        ("chain8b_hbc", ["HBC hbm beta"]),
        ("chain8b_hbc", ["v3 allies values"]),
        ("chain8b_v3", ["v3 rented runoff", "v3 west derisk rows", "v3 service compliance row"]),
        ("chain8b_v4", ["v4 west channels", "v4 power2 rows", "D-HC-67 deal row", "D-HC-68 ai_board rows"]),
        (
            "chain8b_v4",
            [
                "v4 power values",
                "D-HC-68 values",
                "D-HC-69 IFR rows",
                "D-HC-74 litho.beta",
                "retal S4 channels",
                "D-HC-87 rented growth",
                "D-HC-88 W2R rows",
                "D-HC-E1-01 values",
            ],
        ),
        ("default", ["R2 near need", "restructure (D-RS lanes)"]),
    ]  # D-HC-66, D-HC-67, D-HC-69, D-HC-74
    assert v["chain8b_fix080"] == v["chain8b_h49v"] == HC49_OLD
    assert v["chain8b_h49c"] == {k: x for k, x in HC49_OLD.items() if k != "cert_scenario"}
    assert v["chain8b_h49r"] == {k: x for k, x in HC49_OLD.items() if k not in ("cert_scenario", "resist")}
    assert v["chain8b_hb"] == MT_OLD and v["chain8b_fixd"] == {"west_supply_growth": "absolute", **MT2_OLD}
    assert v["chain8b_mt2pre"] == MT2_OLD and v["chain8b_mt2d"] == {
        "subtier_shares": "additive",
        "ally_leak_scope": "all",
        "west_perf": "fleet",
        "cut_start_draw": "pert",
        "node_depth": "stated",
        **HC49_OLD,
    }
    assert v["chain8b_fix078"] == {"ally_leak_scope": "all", "west_perf": "fleet", "cut_start_draw": "pert", "node_depth": "stated", **HC49_OLD}
    assert v["chain8b_mt2a"] == {"west_perf": "fleet", "cut_start_draw": "pert", "node_depth": "stated", **HC49_OLD}
    assert v["chain8b_mt2w"] == {
        "west_perf": "embodied",
        "cut_start_draw": "pert",
        "node_depth": "stated",
        **HC49_OLD,
    }  # MT3: D250's step on embodied, reverted by D252
    assert v["chain8b_fix079"] == {"west_perf": "embodied", "node_depth": "stated", **HC49_OLD} and v["chain8b_mt3w"] == {"node_depth": "stated", **HC49_OLD}
    assert v["chain8b_mtd"] == {**{k: x for k, x in MT_OLD.items() if k != "drift_draws"}, **MT2_OLD}
    assert v["chain8b_mtc"] == {"retal_depth": "increment", "west_supply_growth": "absolute", **MT2_OLD}
    cfg = dict(cfg, phase8b=dict(cfg["phase8b"], chain=chain[: i + 1]))  # the steps up to block HB's, as before
    assert cfg["phase8b"]["chain"][-7] == {"step": "FIX-051", "variant": "chain8b_fix051", "changes": ["FIX-051"]}
    # hill-climb FX5 (AR2 M5): D-HC-23's values are their own step on FIX-051's rule, so FIX-051's step moves no value
    assert cfg["phase8b"]["chain"][-6] == {"step": "D-HC-23 values", "variant": "chain8b_fix051", "changes": ["D-HC-23 values"]}
    assert cfg["phase8b"]["chain"][-5] == {"step": "nd_magnet supply_own", "variant": "chain8b_so", "changes": ["nd_magnet supply_own"]}
    assert cfg["phase8b"]["chain"][-4] == {"step": "consumable cover", "variant": "chain8b_cs", "changes": ["consumable cover"]}
    assert cfg["phase8b"]["chain"][-3] == {"step": "D-HC-26 values", "variant": "chain8b_cs", "changes": ["D-HC-26 values"]}
    assert cfg["phase8b"]["chain"][-2] == {"step": "D-HC-30 evidence", "variant": "chain8b_cs", "changes": ["D-HC-30 evidence"]}
    assert cfg["phase8b"]["chain"][-1] == {"step": "hbm binding headroom", "variant": "chain8b_hb", "changes": ["hbm binding headroom"]}
    changes = p7out.change_rows(cfg, "phase8b")
    assert changes["FIX-051"] == [] and changes["D-HC-23 values"] == ["retal.TC.depth.metals"]
    assert first["growth_basis"] == "per_tool" and first["import_rate"] == "relative" and first["leak_runoff"] == "exponential"
    assert first["tc_depth"] == "shared" and first["nd_magnet_share"] == "joint" and first["dy_magnet_share"] == "joint"
    assert first["tc_depth_draw"] == "fold" and first["nd_magnet_supply"] == "common" and first["consumable_cover"] == "scaled"
    assert first["hbm_headroom"] == "common" and all(first[k] == x for k, x in MT_OLD.items() if k != "cert_scenario")
    assert first["cert_scenario"] == "legacy"  # phase 8's certification rule comes first in the merge


@pytest.mark.slow
def test_the_first_step_reproduces_phase_8s_canonical_run(setup):
    cfg, table, grid = setup
    path = ROOT / cfg["phase8b"]["reference_run"] / "outputs" / "draws.parquet"
    if not path.exists():
        pytest.skip("the reference run's per-draw outputs are not here (gitignored; pipeline.runs.outputs)")
    steps, _ = p7out.step_tables(table, cfg, "phase8b")
    st, t = steps[0]
    pairs = [["M", "TC"], ["M-full", "TC"], ["M-fold", "TCf"]]
    base = slice_cfg(dict(cfg, phase2=dict(cfg[cfg["phase8b"]["block"]], report={"chain": pairs}), stochastic=dict(cfg["stochastic"], draws=12)), *LEAD)
    _, _, stack, _ = phase2.ensemble(t, variant_cfg(base, st["variant"]), grid)
    o = pd.read_parquet(path)
    o = o[(o.slice == "p-central_op-defect") & (o.series == "relative_installed") & (o.draw < 12)]
    for a, r in pairs:
        w = o[(o.allied == a) & (o.retaliation == r)].pivot(index="draw", columns="q_since_cut", values="value").sort_index()
        assert np.allclose(stack[a, r]["relative_installed"][:, w.columns.to_numpy()], w.to_numpy(), rtol=0, atol=1e-9), (a, r)
