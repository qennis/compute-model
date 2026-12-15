"""v4 West channels (MOD-W; docs/writeup/v3/retaliation_gaps/MODEL_PLAN.md secs. 1, 2, 4, 5;
docs/writeup/v3/tonight/PLAN_TONIGHT.md W1, W2, W3t and sec. 4). model.west_v4: [] (default, the rule before) or a list of the
channels in configs/toy.yaml west.v4 (optics, optics_tc, yttrium, yttrium_tc), merged inside west.simulate and bwest.simulate by
core.v4_cfg (lists, settings), core.v4_text (retaliation keys by rule) and core.v4_rows (.v4 twins); model.west_fcc draft reads the
.fcc twin. Checks: registration; off is the identity (the same objects); MODEL_PLAN tests 1-4 (off bit for bit with every new row
present, twins act only through their values, the baseline is unchanged with a channel on and no cut, batch equals per draw); the
rules match the texts they name and no other; the unread map and the ties; E7b (a robustness spec with a different west_v4 passes
robust_draws' texts assert); direction tests 5, 6 and 9.

The rows the channels read are listed in tonight/rows_needed_W.md. Until they are in params/, ROWS below (MODEL_PLAN's
drafts, copied) is added in memory where a row is absent, so the tests run before and after the append."""

import functools
from pathlib import Path

import numpy as np
import pytest
import yaml

from model import batch, bseries, bwest, phase2, sides, west
from model.core import (
    FCC_ROWS,
    apply_overrides,
    load_params,
    make_grid,
    sample,
    sampling_args,
    tied_rows,
    unread_rows,
    v4_cfg,
    v4_channels,
    v4_rows,
    v4_text,
    values,
)
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]

AI_BOARD_ROWS = {
    "west.ai_board.china_share": [0.2, 0.5, 0.8],
    "west.ai_board.lever": "Z",
    "west.ai_board.q": 1,
    "west.ai_board.e": 0,
    "west.ai_board.stock_months": [0.5, 1.5, 3],
    "west.ai_board.supply_own": [0.45, 0.85, 1.2],
    "west.ai_board.supply_ratio0": [0.6, 1.2, 1.8],
    "west.ai_board.supply_growth": [0.02, 0.06, 0.11],
    "west.ai_board.sub_cover": [0, 0.3, 1],
    "west.ai_board.sub_start_yr": 2027,
    "west.ai_board.sub_end_yr": [2028, 2029, 2033],
    "west.ai_board.dc_share": [0.6, 0.8, 0.95],
    "west.ai_board.outbid": [0, 0.3, 1],
    "west.ai_board.alpha": [0, 0.3, 1],
    "west.ai_board.resp_lag_q": [2, 4, 12],
    "west.ai_board.reroute": [0, 0.15, 0.8],
    "west.ai_board.design_out": [0, 0.05, 0.2],
    "west.ai_board.design_lag_q": [4, 6, 12],
    "west.ai_board.soften_full_q": [4, 8, 16],
    "west.ai_board.pre_cut": [0, 0.02, 0.1],
    "west.electronics.china_share.v4": [0.1, 0.35, 0.8],
    "west.electronics.dc_share.v4": [0.03, 0.1, 0.6],
}

# MODEL_PLAN.md sec. 2.2 and 4.2 drafts (and the two optics_parts rows the code reads that the plan did not list): [low, central, high]
ROWS = {
    "west.optics_module.supply_own.v4": [0.6, 0.77, 1.0],
    "west.optics_module.sub_cover.v4": [0, 0.2, 1],  # supply_own.v4: D-HC-68 (P1a, B)
    "west.optics_module.outbid.v4": [0, 0.25, 1],
    "west.optics_module.stock_months.v4": [0.5, 1.5, 4],
    "west.optics_module.reroute.v4": [0, 0.25, 0.6],
    "west.optics_parts.china_share": [0.05, 0.15, 0.4],
    "west.optics_parts.lever": "Z",
    "west.optics_parts.q": 1,
    "west.optics_parts.e": 0,
    "west.optics_parts.stock_months": [0.5, 1.5, 3],
    "west.optics_parts.supply_own": [0.8, 1, 1.2],
    "west.optics_parts.supply_ratio0": [0.6, 1.2, 1.8],
    "west.optics_parts.supply_growth": [0.02, 0.03, 0.13],
    "west.optics_parts.sub_cover": [0, 0.2, 0.5],
    "west.optics_parts.sub_start_yr": 2027,
    "west.optics_parts.sub_end_yr": [2028, 2029, 2033],
    "west.optics_parts.dc_share": [0.4, 0.7, 0.85],
    "west.optics_parts.outbid": [0, 0.3, 0.6],
    "west.optics_parts.alpha": [0, 0.3, 1],
    "west.optics_parts.resp_lag_q": [1, 2, 4],
    "west.optics_parts.reroute": [0, 0.2, 0.5],
    "west.optics_parts.design_out": [0, 0.1, 0.3],
    "west.optics_parts.design_lag_q": [2, 4, 8],
    "west.optics_parts.soften_full_q": [1.33, 3, 6],
    "west.optics_parts.pre_cut": [0, 0.05, 0.2],
    "retal.TC.depth.parts": [0.15, 0.4, 0.75],
    "west.yttrium.dc_share.v4": [0.0001, 0.005, 0.15],
    "west.yttrium.outbid.v4": [0, 0.5, 1],  # 13 Nov: the mini (power_rows.md)
    "west.yttrium.pre_cut.v4": [0.3, 0.45, 0.95],
    "node.JP.yttrium.share.v4": [0.1, 0.2, 0.35],
    "node.JP.yttrium.upstream.v4": [0.8, 0.95, 1],
    "west.optics_module.pre_cut.fcc": [0, 0.3, 0.6],
    # channel ai_board (MOD-W2): tonight/v2/P2b/verify.md sec. 3a (verifier's values) and MAG/verify.md (electronics twins)
    **AI_BOARD_ROWS,
    "west.chip_margin_drift": [-0.04, 0.02, 0.07],  # CM1-D05 (model.west_margin_path drift only)
}
CHANNELS = ("optics", "optics_tc", "yttrium", "yttrium_tc", "power2", "ai_board")
DEFAULT = ["optics", "yttrium", "power2", "ai_board"]  # D284 (PLAN_TONIGHT_v2 sec. 7)
DEFAULT_S4 = DEFAULT + ["tai_chips"]  # + the retaliation build's channel (west.v4_retal)
ALL = ["optics", "optics_tc", "yttrium", "yttrium_tc"]  # the four retaliation-gap channels (no named variant: BUG-04)
POWER2 = ("switchgear", "hvcable", "genset", "chiller", "gtpart")  # the mini's new power inputs (channel power2, default off)


def table_with_rows(table):
    """The table with every ROWS row it lacks (values as MODEL_PLAN drafted them; the rows the tables have keep the tables' values)."""
    return apply_overrides(table, {k: v for k, v in ROWS.items() if k not in table.index})


@functools.cache
def _raw():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    cfg["params_dir"] = str(ROOT / cfg["params_dir"])
    return cfg


@functools.cache
def _setup():
    """(the config with the channels off, whatever the default lists; the table without the v4 rows; with them; grid; new rows)."""
    cfg = _raw()
    cfg = dict(cfg, model=dict(cfg["model"], west_v4=[], west_fcc=False))
    full = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    old = full.drop(index=[k for k in ROWS if k in full.index])  # the table as before the v4 rows
    return dict(cfg, phase2=cfg["phase6"]), old, table_with_rows(full), make_grid(cfg["horizon"]), list(ROWS)


def _with(cfg, **m):
    return dict(cfg, model=dict(cfg["model"], **m))


@functools.cache
def _P(which, n, seed):
    cfg, old, new, _, _ = _setup()
    t = old if which == "old" else new
    names, X = sample(t, n, seed, *sampling_args(cfg))
    return batch.values_batch(t, names, X)


def _texts(cfg):
    return phase2.specs(cfg)[1]


def _same(a, b):
    a, b = np.asarray(a), np.asarray(b)
    return a.shape == b.shape and np.array_equal(a, b)


# --- registration and identity ------------------------------------------------------------------------------------------------------


def test_registration():
    cfg = _raw()
    m, v = cfg["model"], cfg["variants"]
    assert m["west_v4"] in ([], ["optics", "yttrium"], DEFAULT_S4) and m["west_fcc"] is False  # off, or the R4 channels (P1/P2; sec. 7), with S4's
    assert set(cfg["west"]["v4"]) == set(CHANNELS)
    assert v["west_v4_none"] == {"west_v4": []} and v["west_v4_optics"] == {"west_v4": ["optics"]}
    assert v["west_v4_r4"] == {"west_v4": ["optics", "yttrium"]}
    # BUG-04: no named variant lists a channel or setting whose rows the tables lack (tests here add those rows with table_with_rows)
    assert not {"west_v4_optics_tc", "west_v4_yttrium_tc", "west_v4_all", "west_fcc_draft"} & set(v)
    for k in ("west_v4", "west_fcc"):
        assert k in sides.WEST_ONLY and k in sides.verified()[0]
    assert ("west_v4", repr(m["west_v4"])) in bwest.west_flags(cfg)
    specs = set(cfg["phase6"]["specs"]) | set(cfg["robustness"]["specs"])
    assert not any(s.startswith(("west_v4", "west_fcc")) for s in specs)  # conditions, not robustness specs (P11)
    with pytest.raises(AssertionError):
        v4_channels(_with(cfg, west_v4=["no_such_channel"]))


def test_off_is_the_identity():
    cfg, _, new, _, _ = _setup()
    p = values(new)
    assert v4_cfg(cfg) is cfg and v4_rows(p, cfg) is p
    nokey = dict(cfg, model={k: x for k, x in cfg["model"].items() if k not in ("west_v4", "west_fcc")})
    assert v4_cfg(nokey) is nokey and v4_rows(p, nokey) is p
    for r, t in _texts(cfg).items():
        assert v4_text(cfg, t) is t, r
    P = _P("new", 4, 2)
    assert v4_rows(P, cfg) is P


# --- MODEL_PLAN test 1 (E2's code half): off is the rule before, bit for bit, with every new row present -----------------------------


@pytest.mark.parametrize("label", ["default", "west_grid_gas_inputs", "west_p2", "no_west_hardware", "west_supply_common"])
def test_off_bit_for_bit_with_the_new_rows(label):
    cfg, old, new, grid, new_rows = _setup()
    c = cfg if label == "default" else variant_cfg(cfg, label)
    ret = _texts(cfg)
    po, pn = values(old), values(new)
    bo, bn = west.simulate(po, c, grid), west.simulate(pn, c, grid)
    assert _same(bo["C"], bn["C"])
    for r, t in ret.items():
        if r == "R0":
            continue
        so = west.simulate(po, c, grid, {**t, "sunset": False}, base=bo)
        sn = west.simulate(pn, c, grid, {**t, "sunset": False}, base=bn)
        assert _same(so["C"], sn["C"]) and _same(so["N_W"], sn["N_W"]), (label, r)
    # batch, sampled: no existing row's draw moves (E6), and the outputs are identical
    Po, Pn = _P("old", 6, 5), _P("new", 6, 5)
    assert all(_same(Po[k], Pn[k]) for k in Po)
    assert set(Pn) - set(Po) == set(new_rows)
    if not bwest.supports(c):
        return
    Bo, Bn = bwest.simulate(Po, c, grid), bwest.simulate(Pn, c, grid)
    for r in ("TC", "TCf", "R3", "R2w", "R4"):
        so = bwest.simulate(Po, c, grid, {**ret[r], "sunset": False}, base=Bo)
        sn = bwest.simulate(Pn, c, grid, {**ret[r], "sunset": False}, base=Bn)
        assert _same(so["C"], sn["C"]), (label, r)


def test_west_v4_none_is_the_default():
    cfg, _, new, grid, _ = _setup()
    p = values(new)
    c = variant_cfg(cfg, "west_v4_none")
    tc = _texts(cfg)["R4"]
    a, b = west.simulate(p, cfg, grid), west.simulate(p, c, grid)
    assert _same(west.simulate(p, cfg, grid, tc, base=a)["C"], west.simulate(p, c, grid, tc, base=b)["C"])


# --- the merge, the rules, the twins ------------------------------------------------------------------------------------------------


def test_v4_cfg_merges_the_listed_channels_only():
    cfg, *_ = _setup()
    c = v4_cfg(_with(cfg, west_v4=["optics", "yttrium"]))
    s3 = c["west"]["sites_p3"]
    assert s3["hardware"]["optics"] == ["inp", "germanium", "faraday", "optics_module", "optics_parts"]
    assert s3["in_gate"][-2:] == ["optics_module", "optics_parts"] and "optics_parts" in s3["outbid_upstream"]
    assert "yttrium" in s3["outbid_upstream"] and "yttrium" in s3["soften_delayed"]
    assert c["west"]["sites"]["hardware"]["optics"][-1] == "optics_parts"
    assert c["model"]["west_gas_inputs"] is True
    assert "retal.TC.depth.parts" not in c["tc_depth_groups"]["groups"]  # optics_tc not listed
    assert cfg["west"]["sites_p3"]["hardware"]["optics"] == ["inp", "germanium", "faraday", "optics_module"]  # the config untouched
    assert cfg["model"]["west_gas_inputs"] is False
    c2 = v4_cfg(_with(cfg, west_v4=ALL))
    assert c2["tc_depth_groups"]["groups"]["retal.TC.depth.parts"] == ["optics_parts"]
    assert c2["tc_depth_groups"]["groups"]["retal.TC.depth.ree"][-1] == "yttrium"
    assert v4_cfg(c2)["west"]["sites_p3"]["in_gate"] == c2["west"]["sites_p3"]["in_gate"]  # idempotent


def test_the_rules_name_their_texts_and_no_other():
    cfg, *_ = _setup()
    ret = _texts(cfg)
    hits = {}
    for ch in CHANNELS:
        c = _with(cfg, west_v4=[ch])
        hits[ch] = {r: sorted(set(v4_text(c, t)) - set(t)) for r, t in ret.items() if v4_text(c, t) is not t}
    # the rules match texts by value, so the deal conditions TCd and R4d (MOD-R, P7: TC and R4 ended at deal.q) are hit too
    assert hits["optics"] == {"R4": ["optics_parts"], "R4d": ["optics_parts"], "R4opt": ["optics_parts"]}
    assert hits["yttrium"] == {"R4": ["yttrium"], "R4d": ["yttrium"]}
    assert hits["optics_tc"] == {r: ["optics_parts"] for r in ("TC", "TCd", "TCf", "TC6")}
    assert hits["yttrium_tc"] == {r: ["yttrium"] for r in ("TC", "TCd", "TCf", "TC6", "R2w", "R2w6")}
    assert hits["power2"] == {"R4": sorted(POWER2), "R4d": sorted(POWER2)}
    assert hits["ai_board"] == {"R4": ["ai_board"], "R4d": ["ai_board"]}
    c = _with(cfg, west_v4=ALL)
    assert v4_text(c, ret["TC"])["optics_parts"] == "retal.TC.depth" and v4_text(c, ret["R2w"])["yttrium"] == "retal.R2.depth"
    assert v4_text(c, ret["R4"])["optics_parts"] == 1.0 and v4_text(c, ret["R4"])["yttrium"] == 1.0
    assert v4_text(c, {**ret["R4"], "sunset": True})["yttrium"] == 1.0  # run_pairs' sunset key does not matter


def test_v4_rows_reads_the_twins():
    cfg, _, new, _, _ = _setup()
    p = values(new)
    q = v4_rows(p, _with(cfg, west_v4=["optics", "yttrium_tc"], west_fcc="draft"))
    for r in cfg["west"]["v4"]["optics"]["twins"] + cfg["west"]["v4"]["yttrium_tc"]["twins"]:
        assert q[r] == p[f"{r}.v4"]
    assert q[FCC_ROWS[0]] == p[f"{FCC_ROWS[0]}.fcc"]
    assert "west.optics_module.supply_own" not in p and q["west.optics_module.supply_own"] == 0.77
    assert q["west.yttrium.pre_cut"] == p["west.yttrium.pre_cut"]  # yttrium not listed
    changed = {k for k in q if k not in p or q[k] is not p[k]}
    assert changed == set(cfg["west"]["v4"]["optics"]["twins"] + cfg["west"]["v4"]["yttrium_tc"]["twins"]) | set(FCC_ROWS)
    with pytest.raises(AssertionError):  # a missing twin is an error
        v4_rows({k: x for k, x in p.items() if k != "west.yttrium.outbid.v4"}, _with(cfg, west_v4=["yttrium"]))


def test_unread_map():
    cfg, _, new, _, _ = _setup()
    u = unread_rows(cfg, new.index)
    v4 = cfg["west"]["v4"]
    twins = [r for d in v4.values() for r in d.get("twins", [])]
    assert all(f"{r}.v4" in u for r in twins) and f"{FCC_ROWS[0]}.fcc" in u
    assert all(k in u for k in new.index if k.startswith("west.optics_parts."))
    assert "retal.TC.depth.parts" in u
    assert not any(r in u for r in twins if r in new.index)  # the base rows stay read
    u2 = unread_rows(_with(cfg, west_v4=ALL), new.index)
    twins_all = [r for c in ALL for r in v4[c].get("twins", [])]  # ai_board is not in ALL
    assert all(r in u2 for r in twins_all if r in new.index) and not any(f"{r}.v4" in u2 for r in twins_all)
    assert not any(k in u2 for k in new.index if k.startswith("west.optics_parts.") or k == "retal.TC.depth.parts")
    u3 = unread_rows(_with(cfg, west_v4=["optics"]), new.index)
    assert "retal.TC.depth.parts" in u3 and "west.optics_parts.china_share" not in u3


def test_ties_hold_whatever_the_flag_lists():
    cfg, _, new, _, _ = _setup()
    t0, t1 = tied_rows(cfg), tied_rows(_with(cfg, west_v4=ALL))
    assert t0 == t1
    for d in cfg["west"]["v4"].values():
        for r in d.get("twins", []):
            assert t0[f"{r}.v4"] == r
    assert t0["retal.TC.depth.parts"] == "retal.TC.depth" and t0[f"{FCC_ROWS[0]}.fcc"] == FCC_ROWS[0]
    names, X = sample(new, 300, 7, *sampling_args(cfg))
    col = dict(zip(names, X.T))
    for a, b in (
        ("west.optics_module.sub_cover.v4", "west.optics_module.sub_cover"),
        ("retal.TC.depth.parts", "retal.TC.depth"),
        ("west.yttrium.pre_cut.v4", "west.yttrium.pre_cut"),
    ):
        assert np.all(np.diff(col[a][np.argsort(col[b])]) >= -1e-12), a


# --- MODEL_PLAN test 2: twins act only through their values -------------------------------------------------------------------------


def test_twins_equal_to_their_rows_change_nothing():
    """With each .v4 twin that has a base row set to that row's value, a channel's run equals the same channel with those twins taken
    off its list: the twins act only through their values."""
    cfg, _, new, grid, _ = _setup()
    p = dict(values(new))
    for d in cfg["west"]["v4"].values():
        for r in d.get("twins", []):
            if r in p:
                p[f"{r}.v4"] = p[r]
    v4 = {c: dict(d) for c, d in cfg["west"]["v4"].items()}
    for d in v4.values():
        d["twins"] = [r for r in d.get("twins", []) if r not in p]
    # D360: under the rerouting clock a reroute row read from its v4 twin takes no clock (1 - reach: never interrupted), so a twin equal to
    # its row still changes the timing by design; the identity is checked under the instant rule, where the twins act only through values
    on = _with(cfg, west_v4=ALL, west_reroute="instant")
    off = dict(on, west=dict(on["west"], v4=v4))
    ret = _texts(cfg)
    a, b = west.simulate(p, on, grid), west.simulate(p, off, grid)
    assert _same(a["C"], b["C"])
    for r in ("TC", "R3", "R4"):
        assert _same(west.simulate(p, on, grid, ret[r], base=a)["C"], west.simulate(p, off, grid, ret[r], base=b)["C"]), r


# --- MODEL_PLAN test 3: a channel on with no cut leaves the baseline --------------------------------------------------------------


@pytest.mark.parametrize("chs", [["optics"], ["yttrium"], ALL])
def test_baseline_unchanged_with_a_channel_on(chs):
    cfg, _, new, grid, _ = _setup()
    P = _P("new", 8, 9)
    a = bwest.simulate(P, cfg, grid)
    b = bwest.simulate(P, _with(cfg, west_v4=chs), grid)
    np.testing.assert_allclose(b["C"], a["C"], rtol=1e-12, atol=0)


# --- MODEL_PLAN test 4 (E5): the batch block equals the per-draw one with every flag on -------------------------------------------


@pytest.mark.parametrize("r", ["TC", "TCf", "R3", "R2w", "R4", "R4opt", "R4y"])
def test_batch_equals_per_draw_with_every_flag_on(r):
    cfg, _, _, grid, _ = _setup()
    c = _with(cfg, west_v4=ALL, west_fcc="draft")
    assert bwest.supports(c)
    t = {**_texts(cfg)[r], "sunset": False}
    P = _P("new", 6, 13)
    B = bwest.simulate(P, c, grid)
    S = bwest.simulate(P, c, grid, t, base=B)
    for i in range(6):
        p = batch.draw(P, i)
        b1 = west.simulate(p, c, grid)
        s1 = west.simulate(p, c, grid, t, base=b1)
        assert _same(B["C"][i], b1["C"]) and _same(S["C"][i], s1["C"]), (r, i)


# --- E7b: a robustness spec with a different west_v4 passes robust_draws' asserts ----------------------------------------------------


def test_robust_draws_take_a_west_v4_spec():
    cfg, _, new, grid, _ = _setup()
    c6 = dict(cfg, morris=dict(cfg["morris"], workers=1))
    c6 = dict(c6, variants=dict(c6["variants"], west_v4_all={"west_v4": ALL}))  # test-only: the rows come from table_with_rows (BUG-04)
    for v in ("west_v4_r4", "west_v4_all"):
        c = variant_cfg(c6, v)
        assert all(c[k] is c6[k] for k in c6 if k != "model")  # only the model block differs
        assert repr(phase2.specs(c)[1]) == repr(phase2.specs(c6)[1])  # the texts are the base's
    params, X = sample(new, 3, 3, *sampling_args(c6))
    _, X_u = sample(new, 3, 3, *sampling_args(variant_cfg(c6, "draws_uniform")))
    variants = [("min", "default"), ("min", "west_v4_r4"), ("min", "west_v4_all")]
    pairs = [("M", "R4"), ("M", "TC")]
    got = bseries.robust_draws(new, c6, grid, params, X, X_u, variants, pairs, [8])
    assert len(got) == 3 * len(variants)
    by = {s: got[got.spec == s].reset_index(drop=True) for _, s in variants}
    r4 = [c for c in got.columns if c.startswith("M|R4|")]
    assert r4 and not by["default"][r4].equals(by["west_v4_r4"][r4])  # the channels move R4 ...
    tc = [c for c in got.columns if c.startswith("M|TC|")]
    assert by["default"][tc].equals(by["west_v4_r4"][tc])  # ... and not TC (on these draws)


# --- direction (MODEL_PLAN tests 5, 6, 9) --------------------------------------------------------------------------------------------


def _c_under(p, c, grid, text):
    b = west.simulate(p, c, grid)
    return b["C"], west.simulate(p, c, grid, {**text, "sunset": False}, base=b)["C"]


def test_5_optics_lowers_r4_and_more_supply_shrinks_it():
    cfg, _, new, grid, _ = _setup()
    p = values(new)
    r4 = _texts(cfg)["R4"]
    b0, s0 = _c_under(p, cfg, grid, r4)
    c = _with(cfg, west_v4=["optics"])
    b1, s1 = _c_under(p, c, grid, r4)
    l0, l1 = 1 - s0 / b0, 1 - s1 / b1
    assert np.all(l1 >= l0 - 1e-9) and np.any(l1 > l0 + 1e-6)
    p2 = dict(p, **{"west.optics_module.supply_own.v4": 1.5})
    b2, s2 = _c_under(p2, c, grid, r4)
    assert (1 - s2 / b2).sum() < l1.sum()


def test_6_parts_at_zero_depth_is_tc_without_parts():
    cfg, _, new, grid, _ = _setup()
    p = dict(values(new), **{"retal.TC.depth.parts": 0.0})
    tc = _texts(cfg)["TC"]
    _, a = _c_under(p, _with(cfg, west_v4=["optics"]), grid, tc)
    _, b = _c_under(p, _with(cfg, west_v4=["optics", "optics_tc"]), grid, tc)
    assert _same(a, b)
    p1 = dict(p, **{"retal.TC.depth.parts": 0.75})
    _, d = _c_under(p1, _with(cfg, west_v4=["optics", "optics_tc"]), grid, tc)
    assert np.all(d <= a * (1 + 1e-12))


def test_9_yttrium_small_dc_share_and_no_dependence():
    cfg, _, new, grid, _ = _setup()
    p = values(new)
    r4y = _texts(cfg)["R4y"]
    c = _with(cfg, west_v4=["yttrium"])
    _, off = _c_under(p, cfg, grid, r4y)  # yttrium is no input: R4y cuts nothing
    q = dict(p, **{"west.src.gas.input_dep": 0.0})
    _, on0 = _c_under(q, c, grid, r4y)
    np.testing.assert_allclose(on0, off, rtol=1e-12)
    small = dict(p, **{"west.yttrium.dc_share.v4": 0.0001, "west.yttrium.outbid.v4": 1.0})
    big = dict(p, **{"west.yttrium.dc_share.v4": 0.15, "west.yttrium.outbid.v4": 0.0})
    b, s_small = _c_under(small, c, grid, r4y)
    b2, s_big = _c_under(big, c, grid, r4y)
    assert (1 - s_small / b).max() <= (1 - s_big / b2).max() + 1e-12


# --- channel power2 (MOD-W; default off): the new power inputs, cut in R4 only --------------------------------------------------------


def _drop_power2(cfg):
    """The config with power2 taken out of west.v4 altogether (the rule before the channel existed)."""
    v4 = {k: d for k, d in cfg["west"]["v4"].items() if k != "power2"}
    return dict(cfg, west=dict(cfg["west"], v4=v4))


def test_power2_rows_are_in_the_tables_and_unread_unless_listed():
    cfg, _, new, _, _ = _setup()
    rows = [k for k in new.index if k.split(".")[0] == "west" and k.split(".")[1] in POWER2]
    assert len(rows) == 85 and all("power2" in new.loc[k, "note"] for k in rows)
    u = unread_rows(_with(cfg, west_v4=["optics", "yttrium"]), new.index)
    assert all(k in u for k in rows)
    u2 = unread_rows(_with(cfg, west_v4=["optics", "yttrium", "power2"]), new.index)
    assert not any(k in u2 for k in rows)


@pytest.mark.parametrize("chs", [[], ["optics", "yttrium"]])
def test_power2_off_is_bit_identical(chs):
    """With power2 not listed, a config whose west.v4 has the channel equals one that has never heard of it, for every text."""
    cfg, _, new, grid, _ = _setup()
    p = values(new)
    a_cfg, b_cfg = _with(cfg, west_v4=chs), _drop_power2(_with(cfg, west_v4=chs))
    a, b = west.simulate(p, a_cfg, grid), west.simulate(p, b_cfg, grid)
    assert _same(a["C"], b["C"])
    for r, t in _texts(cfg).items():
        if r == "R0":
            continue
        assert _same(west.simulate(p, a_cfg, grid, {**t, "sunset": False}, base=a)["C"], west.simulate(p, b_cfg, grid, {**t, "sunset": False}, base=b)["C"]), r


def test_power2_on_runs_and_moves_r4_only():
    cfg, _, _, grid, _ = _setup()
    base = _with(cfg, west_v4=["optics", "yttrium"])
    on = _with(cfg, west_v4=["optics", "yttrium", "power2"])
    c = v4_cfg(on)
    s3 = c["west"]["sites_p3"]
    assert all(j in s3["in_gate"] for j in POWER2) and s3["source_inputs"]["gas"][-1] == "gtpart"
    assert all(j in s3["site"] for j in POWER2 if j != "gtpart")
    assert bwest.supports(on)
    P = _P("new", 12, 21)
    A, B = bwest.simulate(P, base, grid), bwest.simulate(P, on, grid)
    np.testing.assert_allclose(B["C"], A["C"], rtol=1e-12, atol=0)  # no cut: the baseline stays
    ret = _texts(cfg)
    for r in ("TC", "TCf", "R2w", "R3"):
        sa = bwest.simulate(P, base, grid, {**ret[r], "sunset": False}, base=A)["C"]
        sb = bwest.simulate(P, on, grid, {**ret[r], "sunset": False}, base=B)["C"]
        assert _same(sa, sb), r
    sa = bwest.simulate(P, base, grid, {**ret["R4"], "sunset": False}, base=A)["C"]
    sb = bwest.simulate(P, on, grid, {**ret["R4"], "sunset": False}, base=B)["C"]
    assert np.all(np.isfinite(sb)) and np.all(sb <= sa * (1 + 1e-12)) and np.all(sb >= 0)  # more cut inputs: never more compute
    p = batch.draw(P, 0)  # batch equals per draw (E5)
    b1 = west.simulate(p, on, grid)
    assert _same(B["C"][0], b1["C"])
    assert _same(
        bwest.simulate(P, on, grid, {**ret["R4"], "sunset": False}, base=B)["C"][0], west.simulate(p, on, grid, {**ret["R4"], "sunset": False}, base=b1)["C"]
    )


def test_power2_bites_when_the_shares_are_large():
    """Direction: with every power2 input's China share at 1 and no stocks, R4 under power2 loses more compute over the horizon than
    with the shares at their drafts (in total: the path is not monotone quarter by quarter, as a deeper early loss changes the
    recovery's timing), and more in the first quarters of the cut."""
    cfg, _, new, grid, _ = _setup()
    p = values(new)
    on = _with(cfg, west_v4=["optics", "yttrium", "power2"])
    r4 = _texts(cfg)["R4"]
    b, s = _c_under(p, on, grid, r4)
    big = dict(
        p,
        **{f"west.{j}.china_share": 1.0 for j in POWER2},
        **{f"west.{j}.stock_months": 0.0 for j in POWER2},
        **{f"west.{j}.stock_own": 0.0 for j in POWER2 if f"west.{j}.stock_own" in p},
    )
    b2, s2 = _c_under(big, on, grid, r4)
    l, l2 = 1 - s / b, 1 - s2 / b2
    assert l2.sum() > l.sum() + 1e-6
    first = np.flatnonzero(l2 > 1e-9)[0]
    assert np.all(l2[first : first + 4] >= l[first : first + 4] - 1e-9)


def test_the_default_lists_the_r4_channels():
    """P1, P2 (D284): the default was [optics, yttrium]; from PLAN_TONIGHT_v2 sec. 7 power2 and ai_board
    join it, and variant west_v4_noboard leaves ai_board out."""
    m, v = _raw()["model"], _raw()["variants"]
    assert m["west_v4"] == DEFAULT_S4 and m.get("west_margin_path", "constant") == "constant"
    assert v["west_v4_noboard"] == {"west_v4": ["optics", "yttrium", "power2"]} and v["west_margin_drift"] == {"west_margin_path": "drift"}
