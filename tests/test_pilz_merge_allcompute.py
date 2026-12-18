"""D-PILZ-MERGE-ALLCOMPUTE-01 (PILZ-MERGE item 2): all chips is the default stock; the frontier-usable stock at 2,000 accelerators
(stock_fu_t2k) and the penalised stock's three conditional scenarios (stock_pen_s1..s3, model.small_cluster_d) are named variants.

- the default reads stock_def all; stock_fu_t2k is the old default's model (stock_def fu at T2k), and fu_1k / fu_10k keep their meaning;
- china.small_cluster_d is the judge's formula (closed form on hand inputs), ordered s1 <= s2 <= s3 per draw, in [0, 1];
- the conv.scv.* rows are read only by the scenario that uses them;
- under each scenario the stock lies between fu and all, and the per-draw block agrees with its batch twin;
- small_cluster_d row reproduces the lane's fu_pen (conv.small_cluster_value) exactly.
"""

import functools
import math
from pathlib import Path

import numpy as np
import pytest
import yaml

from model import batch, bseries, phase2
from model.batch import compare, draw
from model.china import DILOCO_EXP, SCV_ROWS, small_cluster_d, small_cluster_R, stock_pen
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, unread_rows
from model.scenarios import variant_cfg

ROOT = Path(__file__).resolve().parents[1]
SCV = sorted(set().union(*SCV_ROWS.values()) - {"conv.small_cluster_value"})


@functools.cache
def _setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return cfg, table, make_grid(cfg["horizon"])


def _v(name):
    cfg, _, _ = _setup()
    return variant_cfg(cfg, name)


def _P(cfg, n=6, seed=11):
    _, table, _ = _setup()
    names, X = sample(table, n, seed, *sampling_args(cfg))
    return bseries.derived(batch.values_batch(table, names, X), cfg)


def _base(cfg, P):
    _, _, grid = _setup()
    return bseries._china(P, cfg, grid)


def test_default_is_all_and_the_old_default_is_named():
    cfg, _, _ = _setup()
    assert cfg["model"]["stock_def"] == "all"
    assert _v("stock_fu_t2k")["model"]["stock_def"] == "fu" and _v("stock_fu_t2k")["model"]["fu_threshold"] == "T2k"
    for name, t in (("fu_1k", "T1k"), ("fu_10k", "T10k")):
        assert (_v(name)["model"]["stock_def"], _v(name)["model"]["fu_threshold"]) == ("fu", t)
    for k in ("s1", "s2", "s3"):
        m = _v(f"stock_pen_{k}")["model"]
        assert (m["stock_def"], m["fu_threshold"], m["small_cluster_d"]) == ("fu_pen", "T2k", k)


def test_rows_exist_and_are_read_only_where_used():
    cfg, table, _ = _setup()
    for r in SCV:
        assert r in table.index
    assert set(SCV) | {"conv.small_cluster_value"} <= set(unread_rows(cfg, SCV + ["conv.small_cluster_value"]))
    for k, rows in SCV_ROWS.items():
        c = _v(f"stock_pen_{k}") if k != "row" else dict(cfg, model=dict(cfg["model"], stock_def="fu_pen"))
        un = set(unread_rows(c, SCV + ["conv.small_cluster_value"]))
        assert not (set(rows) & un), k
        assert (set(SCV) | {"conv.small_cluster_value"}) - set(rows) <= un, k


def test_formula_closed_form():
    p = {"conv.scv.infer_share": 0.25, "conv.scv.final_run_share": 0.2, "conv.scv.q_other": 0.5, "conv.scv.util": 0.9,
         "conv.scv.n_run": 4096.0, "conv.scv.n_island": 512.0}
    R = 1.5
    A1 = min(1.0, 0.25 / 0.75 * R)
    assert small_cluster_d(p, "s1", R) == pytest.approx(A1 * 0.9, abs=1e-15)
    v = 8 ** (-math.log(1.5) / math.log(8)) * 0.9  # 1.5x at 8 islands: v = 0.9 / 1.5
    assert v == pytest.approx(0.9 / 1.5)
    assert small_cluster_d(p, "s2", R) == pytest.approx(A1 * 0.9 + (1 - A1) * v, abs=1e-15)
    s3 = 0.25 + 0.75 * 0.8 * 0.5
    A3 = min(1.0, s3 / (1 - s3) * R)
    assert small_cluster_d(p, "s3", R) == pytest.approx(A3 * 0.9 + (1 - A3) * v, abs=1e-15)
    assert small_cluster_d(p, "s2", np.inf) == pytest.approx(0.9)  # FU is every chip: A = 1
    assert DILOCO_EXP == pytest.approx(0.19498, abs=1e-5)


def test_scenarios_ordered_and_bounded_per_draw():
    cfg = _v("stock_pen_s3")
    P = _P(cfg, n=400, seed=3)
    R = small_cluster_R(cfg["model"], P)
    d = {k: np.asarray(small_cluster_d(P, k, R)) for k in ("s1", "s2", "s3")}
    assert np.all(d["s1"] <= d["s2"] + 1e-12) and np.all(d["s2"] <= d["s3"] + 1e-12)
    assert np.all(d["s1"] >= 0) and np.all(d["s3"] <= 1)
    assert np.array_equal(np.asarray(stock_pen(cfg["model"], P)), d["s3"])


def test_scenario_stock_between_fu_and_all():
    fu, al = _v("stock_fu_t2k"), _v("stock_all")
    nz = {"fu": np.asarray(_base(fu, _P(fu))["N_Z"]), "all": np.asarray(_base(al, _P(al))["N_Z"])}
    for k in ("s1", "s2", "s3"):
        c = _v(f"stock_pen_{k}")
        x = np.asarray(_base(c, _P(c))["N_Z"])
        assert np.all(x >= nz["fu"] - 1e-9) and np.all(x <= nz["all"] + 1e-9), k


def test_row_mode_is_the_lanes_fu_pen():
    cfg, _, _ = _setup()
    a = dict(cfg, model=dict(cfg["model"], stock_def="fu_pen", fu_threshold="T2k"))
    b = dict(cfg, model=dict(cfg["model"], stock_def="fu_pen", fu_threshold="T2k", small_cluster_d="row"))
    P = _P(a)
    assert np.array_equal(np.asarray(stock_pen(a["model"], P)), np.asarray(P["conv.small_cluster_value"]))
    assert np.array_equal(np.asarray(_base(a, P)["N_Z"]), np.asarray(_base(b, P)["N_Z"]))


@pytest.mark.parametrize("k", ["s1", "s3"])
def test_per_draw_block_matches_batch(k):
    cfg = _v(f"stock_pen_{k}")
    cfg = dict(cfg, phase2=cfg["phase6"])
    _, _, grid = _setup()
    P = _P(cfg, n=3, seed=5)
    pairs = [tuple(x) for x in cfg["phase2"]["report"]["headline"]]
    out, _ = bseries.series(P, cfg, grid, pairs)
    ref = [phase2.series(draw(P, i), cfg, grid, pairs) for i in range(bseries.size(P))]
    assert compare(out, [r[0] for r in ref], missing_ok=False) == []


def test_screens_run_on_the_all_chips_default():
    """The variance screens' unread-row labels parse under the new default (core.unread_rows' 'model.<key>: <value>' form)."""
    from model.core import ranged, screened

    cfg, table, _ = _setup()
    s = screened(cfg, ranged(table))
    assert all(s[r].startswith("unread under model.") for r in SCV if r in s)
