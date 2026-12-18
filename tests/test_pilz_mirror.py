"""D-PILZ-MERGE-MIRROR-01 (model.us_stock_mirror): the US / West stock on China's stock definition in every China-vs-US comparison.

- the US large-cluster rows are drawn, one quantile for every year (tied), and read only under us_stock_mirror on with stock_def fu|fu_pen;
- mirror_factor: ones under off or stock_def all; the share s under fu; s + d (1 - s) under fu_pen with the draw's own d (d = 0 gives s,
  d = 1 gives 1); a threshold without US rows raises;
- grid.build's export adds the mirrored twins only under the flag (mirror_of None under off: the export unchanged), in the right family;
- the article's readers (artgrid.us_key) fall back to the all-chips key on an export made without the flag.
"""

import functools
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

from model import batch, west_core
from model.core import apply_overrides, load_params, sample, sampling_args, tied_rows, unread_rows

ROOT = Path(__file__).resolve().parents[1]
ROWS = west_core.mirror_rows()
T = west_core.quarter_end_years(["2026Q4", "2027Q4", "2028Q4", "2030Q4"])


@functools.cache
def _setup():
    cfg = yaml.safe_load(open(ROOT / "configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return cfg, table


@functools.cache
def _P(n=400, seed=3):
    cfg, table = _setup()
    names, X = sample(table, n, seed, *sampling_args(cfg))
    return batch.values_batch(table, names, X)


def _with(**m):
    cfg, _ = _setup()
    return dict(cfg, model=dict(cfg["model"], **m))


def test_default_on_and_rows_ranged():
    cfg, table = _setup()
    assert cfg["model"]["us_stock_mirror"] == "on" and west_core.mirror_on(cfg)
    assert cfg["variants"]["us_mirror_off"] == {"us_stock_mirror": "off"}
    for r in ROWS:
        lo, c, hi = (float(table.loc[r, k]) for k in ("value_low", "value_central", "value_high"))
        assert 0 < lo < c < hi <= 1


def test_rows_read_only_under_the_flag_and_a_threshold_stock():
    _, table = _setup()
    assert not set(ROWS) & set(unread_rows(_with(stock_def="fu"), table.index))
    assert not set(ROWS) & set(unread_rows(_with(stock_def="fu_pen"), table.index))
    assert set(ROWS) <= set(unread_rows(_with(stock_def="all"), table.index))
    assert set(ROWS) <= set(unread_rows(_with(stock_def="fu", us_stock_mirror="off"), table.index))
    assert set(ROWS) <= set(unread_rows(_with(stock_def="fu", fu_threshold="T1k"), table.index))


def test_one_quantile_for_every_year():
    tied = tied_rows(_setup()[0])
    assert all(tied[r] == west_core.MIRROR_ANCHOR for r in ROWS if r != west_core.MIRROR_ANCHOR)
    P = _P()
    rank = lambda x: np.argsort(np.argsort(np.asarray(x)))  # noqa: E731
    for r in ROWS:
        assert np.array_equal(rank(P[r]), rank(P[west_core.MIRROR_ANCHOR]))


def test_factor_by_stock_definition():
    P, n = _P(), 400
    for c in (_with(stock_def="all"), _with(stock_def="fu", us_stock_mirror="off"), _with(stock_def="fu_pen", us_stock_mirror="off")):
        assert np.array_equal(west_core.mirror_factor(P, c, n, T), np.ones((n, len(T))))
    s = west_core.mirror_factor(P, _with(stock_def="fu"), n, T)
    np.testing.assert_allclose(s, west_core.mirror_share(P, n, T))
    assert np.all((s > 0) & (s < 1))
    np.testing.assert_allclose(s[:, 0], np.asarray(P["west_core.us_fu_share.T2k.2026"]))  # end-2026 reads the 2026 row
    pen = west_core.mirror_factor(P, _with(stock_def="fu_pen"), n, T)
    d = np.asarray(P["conv.small_cluster_value"])[:, None]
    np.testing.assert_allclose(pen, s + d * (1 - s))
    for dv, want in ((0.0, s), (1.0, np.ones_like(s))):
        Q = dict(P, **{"conv.small_cluster_value": np.full(n, dv)})
        np.testing.assert_allclose(west_core.mirror_factor(Q, _with(stock_def="fu_pen"), n, T), want)


def test_share_interpolates_between_year_ends():
    P, n = _P(), 400
    mid = west_core.mirror_share(P, n, [2025.5])[:, 0]
    np.testing.assert_allclose(mid, 0.5 * (np.asarray(P["west_core.us_fu_share.T2k.2024"]) + np.asarray(P["west_core.us_fu_share.T2k.2025"])))


def test_threshold_without_us_rows_raises():
    with pytest.raises(ValueError):
        west_core.mirror_factor(_P(), _with(stock_def="fu", fu_threshold="T10k"), 400, T)
    with pytest.raises(ValueError):
        west_core.mirror_on(_with(us_stock_mirror="maybe"))


def test_export_mirror_only_under_the_flag():
    from grid import build as gb

    P, n = _P(), 400
    labels = ["2027Q1", "2027Q2", "2027Q3", "2027Q4"]
    assert gb.mirror_of(P, _with(stock_def="fu", us_stock_mirror="off"), n, labels) is None
    m = gb.mirror_of(P, _with(stock_def="fu"), n, labels)
    assert m["q"].shape == (n, 4) and m["end2026"].shape == (n,)
    assert gb.export_family("us_installed_mirror_end2026_baseline") == "west_t0"
    assert gb.export_family("us_installed_mirror_baseline") == "west_level"


def test_us_key_falls_back(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / "validation/restructure/artfig/src"))
    import artgrid as G

    for name, keys in (("old", ["us_installed_baseline"]), ("new", ["us_installed_baseline", "us_installed_mirror_baseline"])):
        (tmp_path / name).mkdir()
        np.savez(tmp_path / name / f"s{G.SEEDS[0]}.npz", **{k: np.zeros(2) for k in keys})
    monkeypatch.setattr(G, "QX", tmp_path)
    assert G.us_key("old", "us_installed_baseline") == "us_installed_baseline"
    assert G.us_key("new", "us_installed_baseline") == "us_installed_mirror_baseline"


def test_pen_scenarios_use_the_scenario_formula_with_the_us_R():
    """D-PILZ-MERGE-INTEG-01: under stock_def fu_pen with a conditional scenario s1 | s2 | s3 (variants stock_pen_s1..s3), the US d is
    china.small_cluster_d on the same draws of the scenario's conv.scv rows, with R_US = s / (1 - s) at end-2026 (not the retired row)."""
    from model.china import small_cluster_d

    P, n = _P(), 400
    s = west_core.mirror_share(P, n, T)
    s0 = west_core.mirror_share(P, n, [2027.0])[:, 0]
    for sc in ("s1", "s2", "s3"):
        cfg = _with(stock_def="fu_pen", small_cluster_d=sc)
        assert cfg["variants"][f"stock_pen_{sc}"]["small_cluster_d"] == sc
        d = small_cluster_d(P, sc, s0 / (1 - s0))
        assert np.all((d > 0) & (d <= 1))
        f = west_core.mirror_factor(P, cfg, n, T)
        np.testing.assert_allclose(f, s + np.asarray(d)[:, None] * (1 - s))
        assert np.all((f >= s) & (f <= 1))
    # the retired row is not read by the scenarios: moving it moves nothing
    Q = dict(P, **{"conv.small_cluster_value": np.zeros(n)})
    np.testing.assert_array_equal(west_core.mirror_factor(Q, _with(stock_def="fu_pen", small_cluster_d="s2"), n, T),
                                  west_core.mirror_factor(P, _with(stock_def="fu_pen", small_cluster_d="s2"), n, T))
