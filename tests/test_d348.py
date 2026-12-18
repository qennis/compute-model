"""D348 (principle D-HC-86): model.dom_tool_parts lever is the default (china.dom_kit on the D334 rows, with
FIX-100's per-lever clock); the rule before is the variant dom_tool_parts_none. Bars: the variant reproduces the default at c2ff1e7 bit
for bit (setting for setting, and per-draw outputs, baseline and MATCH); batch equals per draw; core.unread_rows lists none of the DTP
rows under the default; every historical chain step carries the rule before."""

import functools
import subprocess

import pytest
import yaml

from model import batch, china, phase2
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, unread_rows, values
from model.scenarios import variant_cfg
from tests.test_batch_china import _check
from tests.test_domw import _same

FILING = "c2ff1e7"  # the default before D348


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return cfg, table, make_grid(cfg["horizon"])


def test_default_variant_and_chains():
    cfg, table, _ = _setup()
    assert cfg["model"]["dom_tool_parts"] == "lever" and cfg["variants"]["dom_tool_parts_none"] == {"dom_tool_parts": "none"}
    assert all(d.get("dom_tool_parts") == "none" for name, d in cfg["variants"].items() if name.startswith(("chain7_", "chain8_", "chain8b_")))
    # D350a: every historical chain step also carries FIX-102's rule before, stock0_basis output
    assert all(d.get("stock0_basis") == "output" for name, d in cfg["variants"].items() if name.startswith(("chain7_", "chain8_", "chain8b_")))
    assert cfg["model"]["stock0_basis"] == "rate" and cfg["variants"]["stock0_basis_output"] == {"stock0_basis": "output"}
    # D-RS-F1R-01: every historical chain step also carries the non-fab block's unit before, nonfab_unit x_unit
    assert all(d.get("nonfab_unit") == "x_unit" for name, d in cfg["variants"].items() if name.startswith(("chain7_", "chain8_", "chain8b_")))
    assert cfg["model"]["nonfab_unit"] == "output" and cfg["variants"]["nonfab_unit_x"] == {"nonfab_unit": "x_unit"}
    assert not [k for k in unread_rows(cfg, table.index) if ".dom_imp." in k or k.startswith("dom_imp.")]


def test_the_variant_is_the_previous_default_bit_for_bit():
    r = subprocess.run(["git", "show", f"{FILING}:configs/toy.yaml"], capture_output=True, text=True)
    if r.returncode != 0:
        pytest.skip("the filing commit is not in this clone")
    old = yaml.safe_load(r.stdout)
    cfg, table, grid = _setup()
    new = variant_cfg(variant_cfg(variant_cfg(variant_cfg(cfg, "dom_tool_parts_none"), "stock0_basis_output"), "west_perf_fleet"), "west_reroute_instant")
    new = variant_cfg(new, "west_core_buildout")  # D-RS-C2-14: the West core is the default since; buildout is the rule before
    new = variant_cfg(new, "fleet_wear_shared")  # D-RS-B4A-02: anchored is the default since; shared (an absent key) is the rule before
    assert new["model"].pop("fleet_wear") == "shared"
    new = variant_cfg(new, "west_binding_parts")  # D-RS-FIX2-01a: power is the default since; parts (an absent key) is the rule before
    assert new["model"].pop("west_binding_total") == "parts"
    new = variant_cfg(new, "scarce_life_unheld")  # D-RS-FIX2-03a: held is the default since; unheld (an absent key, D-RS-FIX2-04) is the rule before
    assert new["model"].pop("scarce_life_held") is False
    new = variant_cfg(new, "nonfab_unit_x")  # D-RS-F1R-01: output is the default since; x_unit (an absent key) is the rule before
    assert new["model"].pop("nonfab_unit") == "x_unit"
    new = variant_cfg(new, "fade_form_continuous")  # D-RS-FADE-07: reach is the default since; continuous (an absent key) is the rule before
    # the core's keys are new: buildout and west_start_fill off are the code's reading of a config without them; the core's own
    # settings (paths, power, scope) are read only under west_core stockflow
    assert {k: new["model"].pop(k) for k in ("west_core", "west_start_fill", "west_core_paths", "west_core_power", "west_core_scope")} == {
        "west_core": "buildout",
        "west_start_fill": "off",
        "west_core_paths": "min",
        "west_core_power": "anchored",
        "west_core_scope": "west",
    }  # D350a (since c2ff1e7) also moved stock0_basis; D309 west_perf; D360 west_reroute
    # D350a: stock0_basis is new; its rule before (output) is the code's reading of a config without the key, as the old one is
    # D360: west_reroute is new too; its rule before (instant) is the code's reading of a config without the key
    # D-RS-E2-1/2/3: its keys are new and off; off is the code's reading of a config without them
    assert {k: new["model"].pop(k) for k in ("fade_form", "fleet_takeover", "takeover_realloc", "takeover_legs")} == {
        "fade_form": "continuous",
        "fleet_takeover": False,
        "takeover_realloc": "drawn",
        "takeover_legs": "all",
    }
    # D-RS-FADE-06, 06a: its keys are new; read only under fade_form reach / parts_supply stocked|dry, and their
    # values here are the code's reading of a config without them
    assert {k: new["model"].pop(k) for k in ("cal_reach_F", "cal_reach_O", "reach_coupling", "cal_reach_F_ai_yield", "parts_supply")} == {
        "cal_reach_F": "all",
        "cal_reach_O": "none",
        "reach_coupling": "F",
        "cal_reach_F_ai_yield": "follow",
        "parts_supply": "drawn",
    }
    # D-RS-FADE-07c: cal_reach_S is new, read only under fade_form reach with china.reach.tier_S not empty; all is the code's
    # reading of a config without it
    assert new["model"].pop("cal_reach_S") == "all"
    # D362's (7c0eb5c5) teardown, named in the config by D-RS-INT-A3-03: brick is the code's reading of a config without the key
    assert new["model"].pop("teardown") == "brick"
    new = variant_cfg(new, "stock0_apart")  # D-RS-BF-01 item 4: comonotone is the default since; apart (an absent key) is the rule before
    assert new["model"].pop("stock0_draw") == "apart"
    new = variant_cfg(new, "west_core_cn_scale_sales")  # D-RS-BF-01 item 5b: own is the default since; sales (an absent key) is the rule before
    assert new["model"].pop("west_core_cn_scale") == "sales"
    assert new["model"].pop("bu_calib") == "off"  # D-RS-BU-01: off is the default and the code's reading of an absent key (D-RS-INT-32)
    assert new["model"].pop("realloc_coverage") == "lost"  # D-RS-COV239-01 / -01e: the owner's ruling of 9 Dec (realloc_coverage_free the rule before)
    new = variant_cfg(new, "cut_start_legacy")  # D-RS-CUTSTART-01: statutory is the default since; none (an absent key) is the rule before
    assert new["model"].pop("cut_start_floor") == "none"
    # D-RS-RED-07/08: ussite's keys (D-RS-USS-01/02); none is the rule before (no migration), m and clock are read only under share
    assert {k: new["model"].pop(k) for k in ("rented_us_migration", "rented_us_migr_m", "rented_us_migr_clock")} == {
        "rented_us_migration": "share",  # D-PILZ-MERGE-REMOTE-01: share at the drawn m is the default since; none the rule before
        "rented_us_migr_m": "drawn",
        "rented_us_migr_clock": "increment",
    }
    # D-RS-LAGFIX-06c: lag_rule is read only by the delay lookup (phase2.lag / bseries.lag), never by china.simulate; lagfix06 is
    # the code's reading of a config without it
    assert new["model"].pop("lag_rule") == "lagfix06"
    # D-PILZ-WAFER-02: chip_gain_form lumped (the default) is the rule before; chip_gain_break is read only under factors
    assert new["model"].pop("chip_gain_form") == "lumped" and new["model"].pop("chip_gain_break") == 2030.0
    # D-PILZ-MERGE-INTEG-02: the Pilz lanes' and merge workers' keys. stock_def fu at T2k (variant stock_fu_t2k) is the rule before
    # D-PILZ-MERGE-ALLCOMPUTE-01; licensed_hk_stock off (D-PILZ-MERGE-H200-05) and us_stock_mirror off (D-PILZ-MERGE-MIRROR-01) are the
    # rule before and the code's reading of a config without them; nonhbm_count tier, chip_growth_basis flat, pkg_penalty none (the
    # lanes' defaults) and small_cluster_d row (read only under fu_pen) are the code's reading of a config without them
    new = variant_cfg(variant_cfg(variant_cfg(new, "stock_fu_t2k"), "licensed_hk_stock_off"), "us_mirror_off")
    assert new["model"]["stock_def"] == "fu" and new["model"].get("fu_threshold", "T2k") == old["model"].get("fu_threshold", "T2k") == "T2k"
    assert {k: new["model"].pop(k) for k in ("licensed_hk_stock", "us_stock_mirror", "nonhbm_count", "chip_growth_basis", "pkg_penalty", "small_cluster_d")} == {
        "licensed_hk_stock": "off", "us_stock_mirror": "off", "nonhbm_count": "tier", "chip_growth_basis": "flat", "pkg_penalty": "none", "small_cluster_d": "row"}
    # D-PILZ-MERGE-SMUGGLING-01: smuggled_anchor world is the default since the merge, and a config without it reads fab, the rule before
    assert new["model"].pop("smuggled_anchor") == "world"
    # D-PILZ-MERGE-SMUGGLING-03: smuggled_response replace is the default since -03, and a config without it reads share, the rule before
    assert new["model"].pop("smuggled_response") == "replace"
    assert new["model"].pop("stock0_basis") == "output" and new["model"].pop("west_reroute") == "instant" and new["model"] == old["model"]
    p = values(table)
    specs = phase2.specs(dict(cfg, phase2=cfg["phase6"]))[0]
    bo, bn = china.simulate(p, old, grid), china.simulate(p, new, grid)
    assert _same(bo, bn) == []
    for s in ("M", "M-mix", "M-full"):
        assert _same(china.simulate(p, old, grid, specs[s], base=bo), china.simulate(p, new, grid, specs[s], base=bn)) == [], s


@pytest.mark.parametrize("variant", ["default", "dom_tool_parts_none"])
def test_batch_equals_per_draw(variant):
    cfg, table, grid = _setup()
    c = dict(variant_cfg(cfg, variant), phase2=cfg["phase6"])
    names, X = sample(table, 4, 11, *sampling_args(c))
    P = batch.values_batch(table, names, X)
    assert _check(c, grid, P, [None, "M", "M-mix"]) == []
