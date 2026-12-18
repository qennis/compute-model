"""PILZ-MERGE item 8 (D-PILZ-MERGE-H200-02): model.licensed_hk_stock land, the admitted part of the US-licensed H200 stock held in
Hong Kong (h200.hk_stock_m x h200.hk_admit_2027 x conv.h100e_per_h200) lands evenly over 2027 in every run, in place of the scheduled
licensed flow (max), before the cap. The rule before (off, and a config without the key) is unchanged bit for bit; the per-draw and
batched paths agree; in the fold-H200 state the fold releases only the rest of the stock."""

import functools

import numpy as np
import pytest
import yaml

from model import batch, bchina, china, phase2, sides
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args

ROWS = ("h200.hk_stock_m", "h200.hk_admit_2027", "conv.h100e_per_h200")


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    cfg = dict(cfg, params_dir=["params", "params_resp"])  # the grid's table (grid.build.PARAM_DIRS); the H200 rows are in params/ since D-PILZ-MERGE-H200-05
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return dict(cfg, phase2=cfg["phase6"]), table, make_grid(cfg["horizon"])


def _with(cfg, **m):
    return dict(cfg, model=dict(cfg["model"], **m))


def _P(table, cfg, n, seed):
    names, X = sample(table, n, seed, *sampling_args(cfg))
    return batch.values_batch(table, names, X)


def test_the_flag_defaults_to_the_rule_before_and_is_china_only():
    cfg, table, _ = _setup()
    # D-PILZ-MERGE-H200-05: land is the default since the merge; a config without the key (an old run's) is the rule before, off
    assert china.licensed_hk_stock(cfg) == "land" and china.licensed_hk_stock({"model": {}}) == "off"
    assert cfg["variants"]["licensed_hk_stock_off"] == {"licensed_hk_stock": "off"}
    with pytest.raises(AssertionError):
        china.licensed_hk_stock({"model": {"licensed_hk_stock": "nope"}})
    assert "licensed_hk_stock" in sides.verified()[1]
    for r in ROWS:
        assert r in table.index, r
    # D-PILZ-MERGE-H200-05: the rows are in params/, so every run path (the config's own params_dir, not only the grid's) reads them
    plain = load_params(yaml.safe_load(open("configs/toy.yaml"))["params_dir"])
    assert set(ROWS) <= set(plain.index)


def test_off_is_bit_for_bit_the_config_without_the_key():
    cfg, table, grid = _setup()
    cfg = dict(cfg, model={k: v for k, v in cfg["model"].items() if k != "licensed_hk_stock"})
    P = _P(table, cfg, 3, 61)
    M = phase2.specs(cfg)[0]["M"]
    off = _with(cfg, licensed_hk_stock="off")
    for i in range(3):
        p = batch.draw(P, i)
        a, b = china.simulate(p, cfg, grid), china.simulate(p, off, grid)
        assert np.array_equal(a["N_Z"], b["N_Z"]) and np.array_equal(a["C"], b["C"])
        am, bm = china.simulate(p, cfg, grid, M, base=a), china.simulate(p, off, grid, M, base=b)
        assert np.array_equal(am["N_Z"], bm["N_Z"])


def test_land_adds_at_most_the_admitted_stock_in_2027_only():
    cfg, table, grid = _setup()
    off, land = _with(cfg, licensed_hk_stock="off"), _with(cfg, licensed_hk_stock="land")
    P = _P(table, land, 6, 67)
    n4 = grid.steps(china.HK_STOCK_LAND_Q)
    for i in range(6):
        p = batch.draw(P, i)
        a, b = china.simulate(p, off, grid), china.simulate(p, land, grid)
        la, lb = np.asarray(a["nonfab"]["licensed"]), np.asarray(b["nonfab"]["licensed"])
        start = a["chip_rate"][0]
        cap_unit = china.nonfab_unit(p, land)[1]
        stock = p["h200.hk_stock_m"] * p["h200.hk_admit_2027"] * p["conv.h100e_per_h200"] / cap_unit
        ca, cb = np.cumsum(la) * grid.dt_q, np.cumsum(lb) * grid.dt_q
        # (i) in the landing quarters (2027) the stream is max(scheduled, stock flow): never below the flow before
        assert np.all(lb[:n4] >= la[:n4] - 1e-15)
        # (ii) it adds at most the admitted stock, over the whole run; (iii) never less in total (the cap may only move timing: a
        # binding cap fills earlier and later licensed flow is displaced, D-RS-FILL237-01a's statute working)
        assert cb[-1] <= ca[-1] + stock * start + 1e-12
        assert cb[-1] >= ca[-1] - 1e-12
        for k in china.nonfab_keys(cfg["model"]):  # only the licensed stream moves
            if k != "licensed":
                assert np.array_equal(np.asarray(a["nonfab"][k]), np.asarray(b["nonfab"][k])), k


def test_batch_equals_per_draw_under_land():
    cfg, table, grid = _setup()
    w = _with(cfg, licensed_hk_stock="land")
    P = _P(table, w, 4, 71)
    M = phase2.specs(w)[0]["M"]
    bb = bchina.simulate(P, w, grid)
    bm = bchina.simulate(P, w, grid, M, base=bb)
    for i in range(4):
        p = batch.draw(P, i)
        zb = china.simulate(p, w, grid)
        zm = china.simulate(p, w, grid, M, base=zb)
        for zz, b in ((zb, bb), (zm, bm)):
            assert np.allclose(b["C"][i], zz["C"], rtol=1e-9, atol=0), i
            assert np.allclose(b["N_Z"][i], zz["N_Z"], rtol=1e-9, atol=0), i
            assert np.allclose(b["nonfab"]["licensed"][i], zz["nonfab"]["licensed"], rtol=1e-9, atol=0), i


@pytest.mark.parametrize("state", ["match_ndaa10323_fold_h200", "ndaa_fy27_final_h200"])
def test_h200_release_states_release_only_the_rest(state):
    """The two H200 release states (licensed_stock h200.hk_stock_m) under land: the release is the stock x (1 - admitted share),
    landed beside the admitted part (disjoint chips, added) and netted against the scheduled flow; the cumulative licensed flow over the
    landing quarters never exceeds the admitted part plus the release plus the scheduled flow; the two paths agree."""
    from grid import build as gb

    cfg0, table, grid, lib = gb.setup()
    mi = gb._mi(lib, state)
    c_A = dict(mi.c_A)
    assert c_A["licensed_stock"] == "h200.hk_stock_m"
    w = dict(cfg0, model=dict(cfg0["model"], **mi.cfg_model, licensed_hk_stock="land"))
    o = dict(cfg0, model=dict(cfg0["model"], **mi.cfg_model))
    P = gb.batch_P(table, w, 7, 6)
    bb = bchina.simulate(P, w, grid)
    bm = bchina.simulate(P, w, grid, c_A, base=bb)
    ob = bchina.simulate(P, o, grid)
    om = bchina.simulate(P, o, grid, c_A, base=ob)
    for i in range(6):
        p = batch.draw(P, i)
        zb = china.simulate(p, w, grid)
        zm = china.simulate(p, w, grid, c_A, base=zb)
        assert np.allclose(bm["nonfab"]["licensed"][i], zm["nonfab"]["licensed"], rtol=1e-9, atol=0), i
        assert np.allclose(bm["N_Z"][i], zm["N_Z"], rtol=1e-9, atol=0), i
    # cumulative licensed inflow under land never exceeds the old release state's plus the admitted part (same draws, same reach)
    adm = np.ravel(P["h200.hk_stock_m"]) * np.ravel(P["h200.hk_admit_2027"]) * np.ravel(P["conv.h100e_per_h200"])
    cw = np.cumsum(np.asarray(bm["nonfab"]["licensed"]), axis=1)[:, -1] * grid.dt_q
    co = np.cumsum(np.asarray(om["nonfab"]["licensed"]), axis=1)[:, -1] * grid.dt_q
    start = np.asarray(bb["chip_rate"])[:, 0] if np.ndim(bb["chip_rate"]) == 2 else np.ravel(bb["chip_rate"])
    cap_unit = np.ravel(P["conv.output_mh100e_q"])
    assert np.all(cw <= co + adm / cap_unit * start + 1e-9)
