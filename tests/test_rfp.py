"""Block RFP (block ETR's mechanism finding 2, HIP's assessment): model.rf_ramp. pace (default): a part with a
<part>.dom_pace row (etch.rf_gen) holds dom_share0 until dom_start_yr, then moves toward dom_share_end at dom_pace share points a year;
its dom_end_yr is unread. endpoints (variant rf_ramp_endpoints, the rule before; also a config without the key): core.ramp between the
two drawn end points for every part. Checks: the registration; the variant reads none of the new row (identity) and every other part
keeps the ramp; the pace form, its reduction to the ramp where the pace is set to the ramp's slope, and dom_end_yr unread; the direction
(a slower domestic ramp leaves more imports for a cut to take); the batch paths equal the per-draw code and the kernel the numpy path,
under both rules."""

import functools

import numpy as np
import pytest
import yaml

from model import batch, bchina, bchina_jit, bseries, china, phase2, sides
from model.core import apply_overrides, load_params, make_grid, ramp, sample, sampling_args, unread_rows, values
from model.scenarios import variant_cfg

ROW = "etch.rf_gen.dom_pace"
PRE = "etch.rf_gen"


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


def _shares(p, cfg, grid):
    """{part name: its domestic share path} as china._parts builds it (baseline, no cut)."""
    groups = china._groups(p, cfg, grid, _none)
    return {s["name"]: s["dom_share"] for s in china._parts(p, cfg, grid, groups, _none, None)}


def _ramp(p, pre, grid):
    return ramp(grid.year, p[f"{pre}.dom_start_yr"], p[f"{pre}.dom_end_yr"], p[f"{pre}.dom_share0"], p[f"{pre}.dom_share_end"])


def test_flag_variant_sets_chain_row_and_unread():
    cfg, table, _ = _setup()
    assert cfg["model"]["rf_ramp"] == "pace"
    assert cfg["variants"]["rf_ramp_endpoints"] == {"rf_ramp": "endpoints"}
    plan = yaml.safe_load(open("analysis_plan/analysis_plan.yaml"))
    assert "rf_ramp_endpoints" in plan["robustness_rule"]["specs"] and "rf_ramp_endpoints" in cfg["phase6"]["specs"]
    assert "rf_ramp" in sides.CHINA_ONLY and "rf_ramp" in sides.verified()[1]  # read by the China block only
    from pipeline.reports import decision_brief as DB

    assert "the rule before block RFP" in DB.BESIDE_SPECS["rf_ramp_endpoints"]
    chain = cfg["phase8b"]["chain"]
    assert chain[-8] == {"step": "RFP rf pace", "variant": "chain8b_rfp", "changes": ["RFP rf pace"]}  # FX16's and HBC's steps after
    assert cfg["variants"]["chain8b_rfp"] == {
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
        "response_cap": "step",
        "hbm_beta": "logic",
        "rented_runoff": "none",
        "west_v4": [],
        "near_need": "pool",
    }  # RFP's own rule on, FX16's and HBC's at their rules before
    assert chain[-9]["variant"] == "chain8b_hip" and cfg["variants"]["chain8b_hip"] == {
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
    }
    for st in chain[:-8]:  # the rule before in every earlier step
        assert variant_cfg(cfg, st["variant"])["model"]["rf_ramp"] == "endpoints", st["step"]
    assert yaml.safe_load(open("configs/phase8b_changes.yaml"))["changes"]["RFP rf pace"] == [ROW]
    assert list(table.loc[ROW, ["value_low", "value_central", "value_high"]].astype(float)) == [0.0, 0.025, 0.08]
    u, ue = unread_rows(cfg, table.index), unread_rows(variant_cfg(cfg, "rf_ramp_endpoints"), table.index)
    assert f"{PRE}.dom_end_yr" in u and ROW not in u
    assert f"{PRE}.dom_end_yr" not in ue and ROW in ue
    assert all(f"{q}.dom_end_yr" not in u for q in ("etch.sic_ring", "etch.esc", "litho.resist", "hbm_thin.wheel_blade"))  # no pace row
    assert ROW in unread_rows({"model": {}}, table.index)  # a config without the key: endpoints
    assert not china.dom_pace_on(values(table), {}, PRE) and china.dom_pace_on(values(table), cfg["model"], PRE)


def test_the_variant_reads_none_of_the_new_row():
    """Identity under the variant: rf_ramp_endpoints is the rule before, so moving dom_pace to any value changes nothing, bit for bit,
    and every part's share is core.ramp between its end points. Under pace only the parts on etch.rf_gen's rows change (rf_gen, and rf_gen_d since D345)."""
    cfg, table, grid = _setup()
    c = variant_cfg(cfg, "rf_ramp_endpoints")
    p = values(table)
    q = dict(p, **{ROW: 0.071})
    S = phase2.specs(c)[0]["M-full"]
    b0, b1 = china.simulate(p, c, grid), china.simulate(q, c, grid)
    s0, s1 = china.simulate(p, c, grid, S, base=b0), china.simulate(q, c, grid, S, base=b1)
    for k in ("C", "N_Z", "made"):
        assert np.array_equal(b0[k], b1[k]) and np.array_equal(s0[k], s1[k]), k
    groups = china._groups(p, c, grid, _none)
    parts = china._parts(p, c, grid, groups, _none, None)
    for s in parts:
        pc = next(x for x in china.part_specs(p, c) if x["name"] == s["name"])
        g = lambda key, pre=pc["params"]: china._get(p, pre, key, "part")  # noqa: E731
        assert np.array_equal(s["dom_share"], ramp(grid.year, g("dom_start_yr"), g("dom_end_yr"), g("dom_share0"), g("dom_share_end")))
    new, old = _shares(p, cfg, grid), _shares(p, c, grid)
    assert set(new) == set(old)
    for name in new:
        # D345: rf_gen_d (the domestic etch tools' RF part, D339 tied, the default) reads etch.rf_gen's rows too, so it moves with it
        assert np.array_equal(new[name], old[name]) == (name not in ("rf_gen", "rf_gen_d")), name


def test_pace_form_reduction_and_end_year_unread():
    """Under pace: dom_share0 until dom_start_yr, then dom_pace a year toward dom_share_end, held there (a falling path where a draw
    puts the end below the start); where the pace is the ramp's own slope the two rules agree (to rounding); dom_end_yr is unread."""
    cfg, table, grid = _setup()
    p = values(table)
    x = _shares(p, cfg, grid)["rf_gen"]
    t = np.maximum(0.0, grid.year - p[f"{PRE}.dom_start_yr"])
    assert np.allclose(x, np.minimum(p[f"{PRE}.dom_share_end"], p[f"{PRE}.dom_share0"] + p[ROW] * t), rtol=0, atol=1e-15)
    assert x[grid.year < p[f"{PRE}.dom_start_yr"]].tolist() == [p[f"{PRE}.dom_share0"]] * int(np.sum(grid.year < p[f"{PRE}.dom_start_yr"]))
    assert x[-1] < _ramp(p, PRE, grid)[-1]  # at the centrals 0.025 a year against the ramp's 0.1225
    slope = (p[f"{PRE}.dom_share_end"] - p[f"{PRE}.dom_share0"]) / (p[f"{PRE}.dom_end_yr"] - p[f"{PRE}.dom_start_yr"])
    assert np.allclose(_shares(dict(p, **{ROW: slope}), cfg, grid)["rf_gen"], _ramp(p, PRE, grid), rtol=0, atol=1e-12)
    down = dict(p, **{f"{PRE}.dom_share0": 0.1, f"{PRE}.dom_share_end": 0.04})
    y = _shares(down, cfg, grid)["rf_gen"]
    assert y.max() == 0.1 and y[-1] == pytest.approx(0.04) and np.all(np.diff(y) <= 0)
    S = phase2.specs(cfg)[0]["M-full"]
    q = dict(p, **{f"{PRE}.dom_end_yr": 2045.0})
    b0, b1 = china.simulate(p, cfg, grid), china.simulate(q, cfg, grid)
    s0, s1 = china.simulate(p, cfg, grid, S, base=b0), china.simulate(q, cfg, grid, S, base=b1)
    for k in ("C", "N_Z", "made"):
        assert np.array_equal(b0[k], b1[k]) and np.array_equal(s0[k], s1[k]), k


def test_direction_fewer_domestic_replacements_more_imports_to_lose():
    """At the centrals the pace (0.025 a year) is below the ramp's slope (0.1225), so the baseline orders fewer domestic generators and
    more imported ones; a full cut on the US lever then takes more imports away."""
    cfg, table, grid = _setup()
    p = values(table)
    b_new, b_old = china.simulate(p, cfg, grid), china.simulate(p, variant_cfg(cfg, "rf_ramp_endpoints"), grid)
    a_new, a_old = b_new["exog"]["a"]["rf_gen"], b_old["exog"]["a"]["rf_gen"]
    m_new, m_old = b_new["exog"]["m0"]["rf_gen"], b_old["exog"]["m0"]["rf_gen"]
    late = grid.year > p[f"{PRE}.dom_start_yr"] + 1
    assert a_new[late].sum() < a_old[late].sum() and m_new[late].sum() > m_old[late].sum()
    assert np.array_equal(b_new["exog"]["m0"]["sic_ring"], b_old["exog"]["m0"]["sic_ring"])  # the other parts keep their ramp


@pytest.mark.parametrize("variant", [None, "rf_ramp_endpoints"])
def test_batch_equals_per_draw(variant):
    cfg, table, grid = _setup()
    c = variant_cfg(cfg, variant) if variant else cfg
    P = _P(table, c, 4, 821)
    pairs = [("M", "TC"), ("M-mix", "TC"), ("M-full", "TC")]
    bo, _ = bseries.series(P, c, grid, pairs)
    for i in range(4):
        o, _ = phase2.series(batch.draw(P, i), c, grid, pairs)
        for key, row in o.items():
            for k, x in row.items():
                assert np.allclose(bo[key][k][i], x, rtol=1e-9, atol=1e-12, equal_nan=True), (variant, key, k, i)


def test_batch_share_equals_per_draw_share():
    """The batch twin's domestic share paths (bchina._part_static, per draw) equal china._parts' for each draw, under both rules."""
    cfg, table, grid = _setup()
    P = _P(table, cfg, 6, 823)
    pc, _ = bchina._columns(P)  # per-draw numbers as (N, 1) columns, as bchina.simulate reads them
    for c in (cfg, variant_cfg(cfg, "rf_ramp_endpoints")):
        dom = np.asarray(
            china.dom_pace_share(grid.year, pc[f"{PRE}.dom_start_yr"], pc[f"{PRE}.dom_share0"], pc[f"{PRE}.dom_share_end"], pc[ROW])
            if china.dom_pace_on(pc, c["model"], PRE)
            else bchina._ramp(grid.year, pc[f"{PRE}.dom_start_yr"], pc[f"{PRE}.dom_end_yr"], pc[f"{PRE}.dom_share0"], pc[f"{PRE}.dom_share_end"])
        )
        assert dom.shape == (6, grid.n)
        for i in range(6):
            assert np.array_equal(dom[i], _shares(batch.draw(P, i), c, grid)["rf_gen"])


@pytest.mark.skipif(not bchina_jit.ON, reason="numba is not installed (or MATCH_NUMBA=0): bchina runs its numpy code")
@pytest.mark.parametrize("rule", ["pace", "endpoints"])
def test_kernel_equals_numpy_path(rule):
    cfg, table, grid = _setup()
    c = _with(cfg, rf_ramp=rule)
    Pb = _P(table, c, 12, 827)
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
