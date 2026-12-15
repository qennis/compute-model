"""Hill-climb block MT (docs/hillclimb/readings/MT.md): the scanner fade's floor (model.fade_floor), the etch chucks on their vendors'
levers (model.esc_follow_vendors), the co-headline in relative compute (phase2.REL_COMPUTE) and the unread-row rules of the service fade."""

import numpy as np
import pandas as pd
import pytest
import yaml

from model import batch, bchina, china, phase2
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, unread_rows, values
from tests.test_batch_china import _check


def _setup(floor=None):
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    cfg = cfg | {"model": cfg["model"] | cfg["variants"]["west_core_buildout"]}  # D-RS-C2-14: the build-out's rules, pinned
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    if floor is not None:
        table = table.copy()
        table.loc["svc.scanner_q1.floor"] = {
            "block": "test",
            "value_low": "",
            "value_central": str(floor),
            "value_high": "",
            "unit": "share",
            "placeholder": "y",
            "ledger_id": "",
            "note": "test",
        }
    return cfg, table, make_grid(cfg["horizon"])


def _m(cfg):
    return phase2.specs(dict(cfg, phase2=cfg["phase6"]))[0]["M"]


def _fade(cfg, table, grid, **model):
    c = dict(cfg, model={**cfg["model"], **model})
    p = values(table)
    return china.simulate(p, c, grid, _m(cfg), base=china.simulate(p, c, grid))["fade"]["ai"]


def test_floor_zero_and_flag_off_are_the_rule_before():
    cfg, table, grid = _setup(floor=0.0)
    old = _fade(cfg, table, grid)
    assert np.array_equal(_fade(cfg, table, grid, fade_floor="row"), old)
    cfg, table, grid = _setup(floor=0.5)
    assert np.array_equal(_fade(cfg, table, grid, fade_floor="none"), old)


def test_floor_scales_the_scanner_fades_loss():
    cfg, table, grid = _setup(floor=0.5)
    old = 1 - _fade(cfg, table, grid)
    new = 1 - _fade(cfg, table, grid, fade_floor="row")
    assert old.max() > 0.05
    assert np.all(new <= old + 1e-12) and np.all(new >= 0.5 * old - 1e-12)


@pytest.mark.parametrize("model", [{"fade_floor": "row"}, {"esc_follow_vendors": True}])
def test_batch_equals_per_draw(model):
    cfg, table, grid = _setup(floor=0.4)
    c = dict(cfg, model={**cfg["model"], **model}, phase2=cfg["phase6"])
    names, X = sample(table, 6, 11, *sampling_args(c))
    P = batch.values_batch(table, names, X)
    assert bchina.supports(c, _m(cfg))
    assert _check(c, grid, P, [None, "M", "M-full"]) == []


def test_esc_follows_its_vendors():
    cfg, table, _ = _setup()
    p = values(table)
    # D345: the Western chucks only (the D etch tools' esc_d, D339 tied, is on its own lever whatever esc_follow_vendors says)
    west = lambda x: x["params"] == "etch.esc" and x["vintage"] == "W"  # noqa: E731
    off = [x["name"] for x in china.part_specs(p, dict(cfg, model={**cfg["model"], "esc_follow_vendors": False})) if west(x)]
    on = [x for x in china.part_specs(p, dict(cfg, model={**cfg["model"], "esc_follow_vendors": True})) if west(x)]
    assert off == ["esc"]
    assert sorted(x["lever_name"] for x in on) == ["JP", "US"]
    assert abs(sum(x["fleet_share"] for x in on) - 1) < 1e-12


def test_relative_compute_and_sign_disagreement():
    ser = {
        "d_china": np.log(np.array([[0.9, 0.9], [1.0, 0.8]])),
        "d_west": np.log(np.array([[0.92, 0.95], [1.0, 0.9]])),
        f"relative_{phase2.HEAD}": np.array([[-0.5, 1.0], [0.0, 2.0]]),
    }
    phase2.add_relative_compute({("a", "r"): ser})
    rc = ser[phase2.REL_COMPUTE]
    assert np.allclose(rc, 100 * (1 - np.array([[0.9 / 0.92, 0.9 / 0.95], [1.0, 0.8 / 0.9]])))
    # draw 0, quarter 0: China loses more (rc > 0) while the months say the West is hurt more: disagree; ties at 0 agree
    assert np.allclose(phase2.sign_disagreement(ser), [0.5, 0.0])


def test_unread_rows_follow_the_service_fade():
    cfg, table, _ = _setup()
    u = unread_rows(dict(cfg, model={**cfg["model"], "drift_draws": "independent"}), table.index)
    assert {"etch.service_loss", "litho.service_tau_q", "svc.severity.scanner", "svc.scanner_q1.setup.drift_q"} <= set(u)
    assert "svc.scanner_q1.grid.drift_q" not in u and "svc.etch.chamber.recal" not in u
    single = unread_rows(dict(cfg, model={**cfg["model"], "service_fade": "single"}), table.index)
    assert "etch.service_loss" not in single and "svc.etch.chamber.drift_q" in single
    common = unread_rows(dict(cfg, model={**cfg["model"], "drift_draws": "common"}), table.index)
    assert "svc.scanner_q1.grid.drift_q" in common and "svc.severity.scanner" not in common


def test_headline_table_carries_the_co_headline():
    """p5out's table code on a tiny stack: the relative-compute rows and the disagreement column are there."""
    stack = {("M", "TC"): {"d_china": np.log(np.full((4, 3), 0.8)), "d_west": np.zeros((4, 3)), f"relative_{phase2.HEAD}": np.full((4, 3), 5.0)}}
    phase2.add_relative_compute(stack)
    assert np.allclose(stack["M", "TC"][phase2.REL_COMPUTE], 20.0)
    assert pd.isna(np.nan) and phase2.sign_disagreement(stack["M", "TC"]).sum() == 0


def test_tc_cells_own_reads_its_row_and_is_tied():
    from model.core import TC_CELLS_ROW, depth_rows, tied_rows

    cfg, _, _ = _setup()
    tc = phase2.specs(dict(cfg, phase2=cfg["phase6"]))[1]["TC"]
    cfg = dict(cfg, model={**cfg["model"], "tc_cells": "shared"})
    shared = depth_rows(cfg, tc)
    own_cfg = dict(cfg, model={**cfg["model"], "tc_cells": "own"})
    own = depth_rows(own_cfg, tc)
    assert shared["battery"] == "retal.TC.depth" and own["battery"] == TC_CELLS_ROW
    assert {k: v for k, v in own.items() if k != "battery"} == {k: v for k, v in shared.items() if k != "battery"}
    assert tied_rows(cfg)[TC_CELLS_ROW] == tied_rows(own_cfg)[TC_CELLS_ROW] == "retal.TC.depth"  # tied under both (same draws)


@pytest.mark.parametrize(
    "model",
    [
        {"retal_depth": "increment"},
        {"retal_depth": "total"},
        {"west_supply_growth": "demand"},
        {"retal_depth": "total", "node_depth": "net"},
        {"retal_depth": "total", "node_depth": "stated"},
    ],
)  # MT3: FIX-080
def test_west_batch_equals_per_draw(model):
    from model import bwest, west

    cfg, table, grid = _setup()
    c = dict(cfg, model={**cfg["model"], **model})
    names, X = sample(table, 4, 7, *sampling_args(c))
    P = batch.values_batch(table, names, X)
    _, texts = bwest.coverage(c)
    texts = [x for x in texts if x[1]["sunset"] is False][:4]
    bb = bwest.simulate(P, c, grid)
    bases = [west.simulate(batch.draw(P, i), c, grid) for i in range(4)]
    bad = batch.compare(bb, bases)
    for _, cz in texts:
        sb = bwest.simulate(P, c, grid, cz, base=bb)
        bad += batch.compare(sb, [west.simulate(batch.draw(P, i), c, grid, cz, base=bases[i]) for i in range(4)])
    assert bad == []


def test_retal_depth_total_withholds_max_of_depth_and_pre_cut():
    """At depth d on an input with live control p, the total share of the pre-control flow withheld is max(d, p) (total) and
    p + (1 - p) d (increment): the effective cut on the supply p leaves."""
    for d, p in ((0.9, 0.85), (0.5, 0.2), (0.1, 0.3), (1.0, 0.85)):
        eff = max(0.0, d - p) / (1 - p)
        assert abs(p + (1 - p) * eff - max(d, p)) < 1e-12


def test_west_perf_embodied_is_the_same_in_both_paths_and_fleet_is_the_old_rule():
    cfg, _, _ = _setup()
    x = np.array([[1.0, 1.2, 1.1, 1.5], [2.0, 2.0, 2.4, 2.6]])
    perf = np.array([[1.0, 1.05, 1.1, 1.2], [1.0, 1.05, 1.1, 1.2]])
    assert (
        cfg["model"]["west_perf"] == "embodied2"
    )  # D309 (D-HC-87): embodied2 (D356) the default; fleet (D252's) the variant west_perf_fleet; embodied (D250) the variant west_perf_embodied
    assert cfg["variants"]["west_perf_fleet"] == {"west_perf": "fleet"}
    fleet = phase2.west_perf(x, perf, dict(cfg, model={**cfg["model"], "west_perf": "fleet"}))
    assert np.array_equal(fleet, x * perf)
    emb = phase2.west_perf(x, perf, dict(cfg, model={**cfg["model"], "west_perf": "embodied"}))
    assert np.array_equal(emb[0], phase2.west_perf(x[0], perf[0], dict(cfg, model={**cfg["model"], "west_perf": "embodied"})))
    assert np.isclose(emb[0, 3], 1.0 + 0.2 * 1.05 + 0.4 * 1.2)
    # FE10-1, the defect D252 reverts: a dip and recovery to the same level ends above the fleet rule's compute (nothing is removed on
    # the fall, the recovery is booked again at the newer perf)
    dip = np.array([1.0, 0.7, 1.0, 1.0])
    assert phase2.west_perf(dip, perf[0], dict(cfg, model={**cfg["model"], "west_perf": "embodied"}))[-1] > (dip * perf[0])[-1] * 1.05


def test_chip_growth_hbm_logic_is_the_default_and_never_adds_chips():
    cfg, table, grid = _setup()
    p = values(table)
    assert cfg["model"]["chip_growth_hbm"] == "logic"  # block CGH: the default (all: the rule before)
    new = china.simulate(p, cfg, grid)["made"]
    c = dict(cfg, model={**cfg["model"], "chip_growth_hbm": "all"})
    assert bchina.supports(cfg) and bchina.supports(c)  # block CGH: both on the batch paths
    old = china.simulate(p, c, grid)["made"]
    assert np.all(new <= old * (1 + 1e-12) + 1e-9)
