"""D339 (block DOMW; review DOMW_REVIEW.md): China's domestic starting etch / deposition and track stock in vintage D
(model.dom_n0), sub-variants (a) immune to Western parts cuts and (b) tied to US RF generators and Japanese chucks
(model.dom_n0_tied), and the HBM wheel/blade and sensor-module parts on their vendors (model.hbm_parts_vendor). Bars: off is the
rule before (rows present or not); t=0 capacity unchanged; a share of 0 is off; the batch equals the per-draw code; the D stock
neither fades nor (under (a)) waits on parts. Until DOMW/harvest_domw.csv is registered the rows are read from the harvest."""

import functools
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from model import batch, bchina, china, phase2
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, values
from tests.test_batch_china import _check

OFF = dict(dom_n0="none", dom_n0_tied=False)  # the rule before (variant dom_n0_off; the default until D345)
IMMUNE = dict(dom_n0="share", dom_n0_tied=False)  # sub-variant (a) (variant dom_n0)
TIED = dict(dom_n0="share", dom_n0_tied=True)  # sub-variant (b), the default since D345

HARVEST = Path("evidence/provenance/hillclimb/rederive/DOMW/harvest_domw.csv")
ROWS = ("etch.dom_n0_share", "track.dom_n0_share", "etch.dom_rf.us_share", "etch.dom_esc.jp_share")


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    missing = [r for r in ROWS if r not in table.index]
    if missing:
        if not HARVEST.exists():
            pytest.skip("DOMW rows neither registered nor harvested")
        table = table.copy()
        for r in pd.read_csv(HARVEST, dtype=str, keep_default_na=False).itertuples():
            if r.param_id in missing:
                a = json.loads(r.args)
                table.loc[r.param_id] = {
                    "block": r.block,
                    "value_low": a["value_low"],
                    "value_central": a["value_central"],
                    "value_high": a["value_high"],
                    "unit": r.unit,
                    "placeholder": "y",
                    "ledger_id": "",
                    "note": "harvest",
                }
    return cfg, table, make_grid(cfg["horizon"])


def _with(table, **vals):
    t = table.copy()
    for k, v in vals.items():
        t.loc[k, ["value_low", "value_central", "value_high"]] = ["", str(v), ""]
    return t


def _cfg(cfg, **model):
    return dict(cfg, model={**cfg["model"], **model})


def _run(cfg, table, grid, scen="M", **model):
    c = _cfg(cfg, **model)
    p = values(table)
    b = china.simulate(p, c, grid)
    return b, china.simulate(p, c, grid, phase2.specs(dict(cfg, phase2=cfg["phase6"]))[0][scen], base=b)


def _floats(x, path=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from _floats(v, f"{path}.{k}")
    elif isinstance(x, np.ndarray) and x.dtype.kind == "f":
        yield path, x


def _same(a, b):
    fa, fb = dict(_floats(a)), dict(_floats(b))
    return [k for k in fa if k not in fb or fa[k].shape != fb[k].shape or not np.array_equal(fa[k], fb[k], equal_nan=True)]


def test_off_is_the_rule_before_with_or_without_the_rows():
    cfg, table, grid = _setup()
    bare = table.drop(index=[r for r in ROWS if r in table.index])
    for x, y in zip(_run(cfg, table, grid, **OFF), _run(cfg, bare, grid, **OFF)):  # D345: the rule before is dom_n0_off
        assert _same(x, y) == []
    assert cfg["model"]["hbm_parts_vendor"] is False


def test_share_zero_is_off():
    cfg, table, grid = _setup()
    t0 = _with(table, **{"etch.dom_n0_share": 0, "track.dom_n0_share": 0})
    for x, y in zip(_run(cfg, t0, grid, **IMMUNE), _run(cfg, t0, grid, **OFF)):
        assert _same(x, y) == []


@pytest.mark.parametrize("tied", [False, True])
def test_t0_capacity_and_fleet_split(tied):
    cfg, table, grid = _setup()
    p = values(table)
    off, _ = _run(cfg, table, grid, **OFF)
    on, _ = _run(cfg, table, grid, dom_n0="share", dom_n0_tied=tied)
    for g in ("litho", "etch", "track"):
        assert np.allclose(on["chips"][g][0], off["chips"][g][0], rtol=1e-12)  # t=0 capacity unchanged
    n0 = off["N"]["etch"]["W"][0]
    d, td = p["etch.dom_n0_share"], china._get(p, "etch", "tau_D_rel", "group")
    assert np.isclose(on["N"]["etch"]["W"][0], (1 - d) * n0)
    assert np.isclose(on["N"]["etch"]["D"][0], d * n0 / td)
    assert on["N"]["etch"]["D"][0] > 0 and on["N"]["litho"]["D"][0] == 0.0  # litho has no domestic stock


def test_the_domestic_stock_lowers_the_cut_and_tied_parts_raise_it_back():
    """MATCH (scenario M) bites less on etch when a quarter of its t=0 capacity is domestic and immune (a); tying the D tools to US RF
    and JP chucks (b) gives back part of it, never more than all of it."""
    cfg, table, grid = _setup()
    loss = {}
    for k, m in {"off": OFF, "a": IMMUNE, "b": TIED}.items():
        b, s = _run(cfg, table, grid, **m)
        loss[k] = float(np.sum(np.asarray(b["chips"]["etch"]) - np.asarray(s["chips"]["etch"])))
    assert loss["a"] <= loss["off"] + 1e-9
    assert loss["a"] <= loss["b"] + 1e-9


@pytest.mark.parametrize(
    "model", [{"dom_n0": "share"}, {"dom_n0": "share", "dom_n0_tied": True}, {"hbm_parts_vendor": True}, {"dom_n0": "share", "hbm_parts_vendor": True}]
)
def test_batch_equals_per_draw(model):
    cfg, table, grid = _setup()
    c = dict(_cfg(cfg, **model), phase2=cfg["phase6"])
    names, X = sample(table, 4, 7, *sampling_args(c))
    P = batch.values_batch(table, names, X)
    assert bchina.supports(c, phase2.specs(dict(cfg, phase2=cfg["phase6"]))[0]["M"])
    assert _check(c, grid, P, [None, "M", "M-full"]) == []


def test_hbm_parts_vendor_splits_the_two_parts():
    cfg, table, grid = _setup()
    p = values(table)
    names = lambda c: {s["name"]: s for s in china.part_specs(p, china.active(c))}  # noqa: E731
    off = names(_cfg(cfg))
    on = names(_cfg(cfg, hbm_parts_vendor=True))
    assert "wheel_blade" in off and "metro_module" in off
    for part in ("wheel_blade", "metro_module"):
        alts = {k: v for k, v in on.items() if k.startswith(part)}
        assert f"{part}_other" in alts and alts[f"{part}_other"]["lever_name"] == "OTHER"
        assert np.isclose(sum(china._fleet_share(p, v.get("fleet_share", 1.0)) for v in alts.values()), 1.0)


# ------------------------------------------------------------------------------------------------------------ D345 (the default since 152ba1b)


def test_d345_default_and_variants():
    """D345 (D-HC-86): the tied form is the default; dom_n0 is the immune form; dom_n0_off the rule before."""
    from model.scenarios import variant_cfg

    cfg, _, _ = _setup()
    assert cfg["model"]["dom_n0"] == "share" and cfg["model"]["dom_n0_tied"] is True
    assert {k: variant_cfg(cfg, "dom_n0")["model"][k] for k in ("dom_n0", "dom_n0_tied")} == {"dom_n0": "share", "dom_n0_tied": False}
    assert {k: variant_cfg(cfg, "dom_n0_off")["model"][k] for k in ("dom_n0", "dom_n0_tied")} == {"dom_n0": "none", "dom_n0_tied": False}


def test_d345_dom_n0_off_is_the_previous_default_bit_for_bit():
    """D345's bar: the variant dom_n0_off is the default at the filing commit 152ba1b, setting for setting and output for output (per
    draw: the baseline and MATCH). Since D348 the rule before of dom_tool_parts (variant dom_tool_parts_none) is applied as well."""
    import subprocess

    from model.scenarios import variant_cfg

    r = subprocess.run(["git", "show", "152ba1b:configs/toy.yaml"], capture_output=True, text=True)
    if r.returncode != 0:
        pytest.skip("the filing commit is not in this clone")
    old = yaml.safe_load(r.stdout)
    cfg, table, grid = _setup()
    new = variant_cfg(
        variant_cfg(variant_cfg(variant_cfg(variant_cfg(cfg, "dom_n0_off"), "dom_tool_parts_none"), "stock0_basis_output"), "west_perf_fleet"),
        "west_reroute_instant",
    )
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
    }  # D348, D350a, D309, D360 moved these since
    # D350a, D360: stock0_basis and west_reroute are new; their rules before (output, instant) are the code's reading of a config without the key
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
    assert new["model"].pop("teardown") == "brick"  # D362, named in the config by D-RS-INT-A3-03 (the code's default)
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
    spec = phase2.specs(dict(cfg, phase2=cfg["phase6"]))[0]["M"]
    bo, bn = china.simulate(p, old, grid), china.simulate(p, new, grid)
    assert _same(bo, bn) == []
    assert _same(china.simulate(p, old, grid, spec, base=bo), china.simulate(p, new, grid, spec, base=bn)) == []


@pytest.mark.parametrize("variant", ["default", "dom_n0", "dom_n0_off"])
def test_d345_batch_equals_per_draw(variant):
    from model.scenarios import variant_cfg

    cfg, table, grid = _setup()
    c = dict(variant_cfg(cfg, variant), phase2=cfg["phase6"])
    names, X = sample(table, 4, 7, *sampling_args(c))
    P = batch.values_batch(table, names, X)
    assert _check(c, grid, P, [None, "M", "M-full"]) == []
