"""D-PILZ-ALLCOMPUTE-02 (PILZ-1234 lane 3): model.stock_def fu_pen, the penalised all-compute stock (china.stock_pen).

- at conv.small_cluster_value 0 the stock is stock_def fu's, bit for bit (batch block), and the default config does not read the row;
- at 1 it counts every chip (the all-chips stock's N_Z at t=0 and every addition) and in between it lies between fu and all;
- the per-draw block (china.simulate, through phase2.series) and its batch twin agree under fu_pen;
- the D1 levels' sources sum to the run's stock under fu_pen.
"""

import functools
from pathlib import Path

import numpy as np
import yaml

from model import batch, bseries, phase2
from model.batch import compare, draw
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, unread_rows
from model.phase2 import specs
from pipeline.levels import china as lv

ROOT = Path(__file__).resolve().parents[1]
ROW = "conv.small_cluster_value"


@functools.cache
def _setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return cfg, table, make_grid(cfg["horizon"])


def _with(**m):
    cfg, _, _ = _setup()
    return dict(cfg, model=dict(cfg["model"], **m))


def _P(cfg, n=6, seed=11, d=None):
    _, table, _ = _setup()
    names, X = sample(table, n, seed, *sampling_args(cfg))
    P = batch.values_batch(table, names, X)
    if d is not None:
        P[ROW] = np.full(n, float(d))
    return bseries.derived(P, cfg)


def _runs(cfg, P, entry="S4281"):
    _, _, grid = _setup()
    allied, _, _ = specs(cfg)
    base = bseries._china(P, cfg, grid)
    return base, bseries._china(P, cfg, grid, allied[entry], base)


def test_the_row_is_drawn_and_unread_by_default():
    cfg, table, _ = _setup()
    assert ROW in table.index and table.loc[ROW, "value_low"] < table.loc[ROW, "value_central"] < table.loc[ROW, "value_high"]
    assert cfg["model"]["stock_def"] == "all"  # D-PILZ-MERGE-ALLCOMPUTE-01: all chips is the default (fu before)
    assert ROW in unread_rows(cfg, [ROW])
    assert ROW not in unread_rows(_with(stock_def="fu_pen"), [ROW])


def test_d_zero_is_fu_bit_for_bit():
    fu, pen = _with(stock_def="fu"), _with(stock_def="fu_pen")
    for a, b in zip(_runs(fu, _P(fu)), _runs(pen, _P(pen, d=0.0))):
        for k in ("N_Z", "C", "C_scattered"):
            if k in a:
                assert np.array_equal(np.asarray(a[k]), np.asarray(b[k])), k


def test_d_between_fu_and_all():
    fu, al, pen = _with(stock_def="fu"), _with(stock_def="all"), _with(stock_def="fu_pen")
    nz = {k: np.asarray(_runs(c, _P(c, d=d))[0]["N_Z"]) for k, c, d in (("fu", fu, None), ("all", al, None), ("half", pen, 0.5), ("one", pen, 1.0))}
    assert np.all(nz["half"] >= nz["fu"] - 1e-12) and np.all(nz["half"] <= nz["all"] + 1e-12)
    np.testing.assert_allclose(nz["one"][:, 0], nz["all"][:, 0], rtol=1e-12)  # t=0: every chip at d = 1


def test_per_draw_block_matches_batch_under_fu_pen():
    cfg = _with(stock_def="fu_pen")
    cfg = dict(cfg, phase2=cfg["phase6"])
    _, _, grid = _setup()
    P = _P(cfg, n=4, seed=5)
    pairs = [tuple(x) for x in cfg["phase2"]["report"]["headline"]]
    out, _ = bseries.series(P, cfg, grid, pairs)
    ref = [phase2.series(draw(P, i), cfg, grid, pairs) for i in range(bseries.size(P))]
    assert compare(out, [r[0] for r in ref], missing_ok=False) == []


def test_levels_sum_under_fu_pen():
    cfg = _with(stock_def="fu_pen")
    _, _, grid = _setup()
    P = _P(cfg)
    base, shock = _runs(cfg, P)
    L = lv.china_levels(P, cfg, grid, base, shock)
    assert lv.check(L) < 1e-12


def test_extract_labels_the_penalised_stock():
    """pipeline.levels.extract.levels_for labels the config's own stock fu_pen, with fu and all beside it (D-PILZ-ALLCOMPUTE-03)."""
    from pipeline.levels import extract

    _, _, grid = _setup()
    cfg = _with(stock_def="fu_pen")
    P = _P(cfg, n=3, d=0.0)
    L = extract.levels_for(P, cfg, grid, [], np.column_stack([np.zeros(3), np.arange(3)]))
    assert list(L) == ["fu_pen", "fu", "all"]
    a, b = (L[k]["baseline"]["baseline"]["installed"]["total"] for k in ("fu_pen", "fu"))
    assert np.array_equal(a, b)  # d = 0
    ids6 = np.column_stack([np.zeros(6), np.arange(6)])
    assert list(extract.levels_for(_P(_with(stock_def="fu")), _with(stock_def="fu"), grid, [], ids6)) == ["fu", "all"]
    assert list(extract.levels_for(_P(_with()), _with(), grid, [], ids6)) == ["all", "fu"]  # D-PILZ-MERGE-ALLCOMPUTE-01: the default


def test_decision_brief_leased_share_under_fu_pen(tmp_path):
    """decision_brief.leased_share reads stock_def fu_pen as china.simulate does: d = 0 is fu's share, d = 1 the all-chips one."""
    import pandas as pd

    from pipeline.reports import decision_brief as db

    n = 5
    rng = np.random.default_rng(0)
    X = pd.DataFrame(
        {
            "conv.rent_stock0": rng.uniform(0.1, 0.4, n),
            "conv.N_Z0_quarters": rng.uniform(10, 20, n),
            "conv.fu.N_Z0_quarters.T2k": rng.uniform(4, 9, n),
            "nonfab.rented.fu_share": np.ones(n),
        }
    )
    (tmp_path / "outputs").mkdir()
    pu = pd.DataFrame({"param": [], "value_central": []})

    def share(stock, d=None):
        x = X.copy()
        if d is not None:
            x[ROW] = d
        x.to_parquet(tmp_path / "outputs" / "draw_parameters.parquet")
        m = {"nonfab": "components", "stock_def": stock, "rent_fu_bound": "one"}
        return db.leased_share(tmp_path, {"model": m}, pu)

    np.testing.assert_allclose(share("fu_pen", 0.0), share("fu"))
    np.testing.assert_allclose(share("fu_pen", 1.0), np.minimum(1.0, X["conv.rent_stock0"].to_numpy()))
    assert db.STOCK_WORDS.get("fu_pen") and db.STOCK_WORDS.get("all") is None
