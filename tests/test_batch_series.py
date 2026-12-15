"""The batch delay layer (model/bseries.py) against phase2, draw by draw: lag and lag_approx on random and constructed paths, series on
the configurations the canonical run uses, and phase2's ensemble / robustness / morris / sobol with the batch layer on and off.

Until the batch China and West blocks land, bseries runs the per-draw blocks draw by draw (the stand-ins), so these tests check the
layer itself: the gathers, the delays, the info frame and the plumbing. Equality is exact (bit for bit) throughout."""

import copy

import numpy as np
import pandas as pd
import pytest
import yaml

from model import bseries, phase2
from model.batch import compare, draw, values_batch
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args
from model.p6out import slice_cfg
from model.scenarios import variant_cfg


@pytest.fixture(scope="module")
def setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return table, cfg, make_grid(cfg["horizon"])


# --- lag ------------------------------------------------------------------------------------------


def _ref_lag(cs, c0):
    pairs = [phase2.lag(a, b) for a, b in zip(cs, c0)]
    return np.array([p[0] for p in pairs]), np.array([p[1] for p in pairs])


def _same(cs, c0):
    d, b = bseries.lag(cs, c0)
    rd, rb = _ref_lag(cs, c0)
    assert np.array_equal(d, rd, equal_nan=True)
    assert np.array_equal(b, rb)
    a = bseries.lag_approx(cs, c0)
    ra = np.array([phase2.lag_approx(x, y) for x, y in zip(cs, c0)])
    assert np.array_equal(a, ra, equal_nan=True)


def _paths(rng, N, n=36):
    c0 = np.exp(np.cumsum(rng.normal(0.05, 0.08, (N, n)), axis=1))
    cs = c0 * np.exp(rng.normal(-0.3, 0.4, (N, n)))
    return cs, c0


def test_lag_random():
    rng = np.random.default_rng(0)
    for n in (36, 12, 6):
        _same(*_paths(rng, 400, n))


def test_lag_constructed():
    rng = np.random.default_rng(1)
    n = 36
    c0 = np.exp(np.cumsum(rng.normal(0.05, 0.05, (64, n)), axis=1))
    c0[:16, 10:20] = c0[:16, 10:11]  # flat stretches
    c0[16:24] = c0[16:24, :1]  # a flat baseline
    c0[24:32] = c0[24:32, ::-1]  # a falling one
    cs = c0.copy()
    cs[:, 20:] = c0[:, 5 : 5 + n - 20]  # ties: the scenario at exactly an earlier baseline level
    cs[32:40] = c0[32:40] * 1e-3  # below everything the baseline showed (censored)
    cs[40:48] = c0[40:48] * 1e3  # above its end
    cs[48:52] = c0[48:52] * (1 + 1e-13)  # within 1e-12: no delay
    cs[52:56] = c0[52:56] * (1 + 3e-12)
    cs[56:58, 3] = 0.0  # zero compute (the 1e-300 floor)
    c0[58:60, 7] = 0.0
    cs[60, 5], c0[61, 9] = np.nan, np.nan  # a NaN on either path
    cs[62] = c0[62]  # no cut
    cs[63, ::2] = c0[63, ::2] * 0.5
    _same(cs, c0)
    shifted = np.roll(c0, 3, axis=1)  # the scenario the baseline a few quarters late, levels hit exactly
    shifted[:, :3] = c0[:, :1]
    _same(shifted, c0)
    _same(c0[:, ::-1].copy(), c0)


def test_lag_scalar_growth_edges():
    """The fallback growth rates at their floor (1e-3) and the first year against the whole run (Python max's order)."""
    n = 36
    flat = np.ones((4, n))
    cs = flat * np.array([[0.5], [2.0], [1.0], [0.999]])
    _same(cs, flat)
    c0 = np.exp(np.r_[np.zeros(5), np.linspace(0, 3, n - 5)])[None, :].repeat(3, 0)
    _same(c0 * np.array([[0.1], [10.0], [0.9]]), c0)


# --- series -----------------------------------------------------------------------------------------


def _draws(table, cfg, n, seed=1):
    params, X = sample(table, n, seed, *sampling_args(cfg))
    return values_batch(table, params, X)


def _check(P, cfg, grid, pairs, extra=None, stock_all=False):
    out, info = bseries.series(P, cfg, grid, pairs, extra, stock_all)
    ref = [phase2.series(draw(P, i), cfg, grid, pairs, extra, stock_all) for i in range(bseries.size(P))]
    assert compare(out, [r[0] for r in ref], missing_ok=False) == []
    pd.testing.assert_frame_equal(info, pd.DataFrame([r[1] for r in ref]), check_exact=True)


def _p6(cfg):
    return dict(cfg, phase2=cfg["phase6"])


def test_series_phase6_headline(setup):
    """The default model block with the phase-6 block: the headline and fold pairs, with the all-chips stock (stock_all)."""
    table, cfg, grid = setup
    c6 = _p6(cfg)
    pairs = [tuple(x) for x in c6["phase2"]["report"]["headline"]]
    _check(_draws(table, c6, 6), c6, grid, pairs, stock_all=True)


def test_series_cut_quarters(setup):
    """Draws at every cut quarter (the per-draw slice differs by draw)."""
    table, cfg, grid = setup
    c6 = _p6(cfg)
    P = _draws(table, c6, 6, seed=3)
    P["scenario.cut_start_q"] = np.array([-0.49, 0.5, 1.5, 2.49, 4.5, 5.49])
    _check(P, c6, grid, [("M", "TC"), ("M-noJP", "R0"), ("M", "R2w")])


@pytest.mark.slow
def test_series_phase6_all_pairs(setup):
    table, cfg, grid = setup
    c6 = _p6(cfg)
    _check(_draws(table, c6, 16), c6, grid, phase2.all_pairs(c6), stock_all=True)


@pytest.mark.slow
def test_series_texts(setup):
    """Every allied text and every retaliation level (with the sunset run_pairs adds)."""
    table, cfg, grid = setup
    c6 = _p6(cfg)
    allied, retaliation, _ = phase2.specs(c6)
    pairs = [(a, "R0") for a in allied] + [("M", r) for r in retaliation] + [("S4281", r) for r in retaliation]
    _check(_draws(table, c6, 16, seed=5), c6, grid, list(dict.fromkeys(pairs)))


ROBUST_SPECS = [
    "default",
    "p_high",
    "gate_fails",
    "phase5",
    "phase3",
    "fleet_whole",
    "licensed_fill",
    "spec_v1",
    "west_p2",
    "no_west_hardware",
    "west_no_perf_growth",
    "nonfab_merged",
    "draws_uniform",
    "stock_all",
    "no_imports",
]


@pytest.mark.slow
@pytest.mark.parametrize("mode", ["min", "ces", "yield"])
def test_series_robustness_specs(setup, mode):
    table, cfg, grid = setup
    c6 = _p6(cfg)
    pairs = [tuple(x) for x in c6["phase2"]["robust_pairs"]]
    for s in ROBUST_SPECS:
        c = variant_cfg(c6, s, mode)
        _check(_draws(table, c, 16, seed=7), c, grid, pairs)


@pytest.mark.slow
def test_series_slices_and_chain(setup):
    table, cfg, grid = setup
    c6 = _p6(cfg)
    heads = [tuple(x) for x in c6["phase2"]["report"]["headline"]]
    for p in c6["phase2"]["slices"]["p"]:
        for op in c6["phase2"]["slices"]["smic_op"]:
            c = slice_cfg(c6, p, op)
            _check(_draws(table, c, 16, seed=11), c, grid, heads, stock_all=True)
    for step in c6["phase2"]["chain"]:
        c = variant_cfg(c6, step)
        _check(_draws(table, c, 16, seed=13), c, grid, heads, stock_all=True)


def test_series_scalars(setup):
    """phase2.scalars (Morris and Sobol's outcomes) on the phase-6 block and the phase-2 block."""
    table, cfg, grid = setup
    for c in (_p6(cfg), cfg):
        P = _draws(table, c, 4, seed=17)
        got = bseries.scalars(P, c, grid)
        ref = np.array([phase2.scalars(draw(P, i), c, grid) for i in range(4)])
        assert np.array_equal(got, ref)


def test_blocks():
    assert bseries.blocks(1000, 10) == [(i * 50, i * 50 + 50) for i in range(20)]
    for n, w, cap in ((7, 10, None), (1, 4, None), (5000, 10, 200), (33, 3, 4)):
        b = bseries.blocks(n, w, cap)
        assert b[0][0] == 0 and b[-1][1] == n and all(x[1] == y[0] for x, y in zip(b, b[1:]))
        assert not cap or max(y - x for x, y in b) <= cap


# --- the plumbing: phase2's functions with the batch layer on and off -----------------------------------


def _small(cfg, draws=16, workers=2):
    c = copy.deepcopy(cfg)
    c["stochastic"]["draws"] = draws
    c["morris"]["workers"] = workers
    return c


def _both(monkeypatch, fn):
    monkeypatch.setenv("MATCH_BATCH", "0")
    ref = fn()
    monkeypatch.setenv("MATCH_BATCH", "1")
    return fn(), ref


@pytest.mark.slow
def test_ensemble_on_off(setup, monkeypatch):
    table, cfg, grid = setup
    c6 = _small(_p6(cfg))
    c6["phase2"] = dict(c6["phase2"], report={k: v for k, v in c6["phase2"]["report"].items() if k in ("headline", "west")})
    got, ref = _both(monkeypatch, lambda: phase2.ensemble(table, c6, grid))
    assert got[0] == ref[0] and np.array_equal(got[1], ref[1])
    assert list(got[2]) == list(ref[2])
    for pair in ref[2]:
        assert list(got[2][pair]) == list(ref[2][pair])
        for s in ref[2][pair]:
            assert np.array_equal(got[2][pair][s], ref[2][pair][s]), (pair, s)
    pd.testing.assert_frame_equal(got[3], ref[3], check_exact=True)


@pytest.mark.slow
def test_robustness_on_off(setup, monkeypatch):
    table, cfg, grid = setup
    c6 = _small(_p6(cfg))
    c6["robustness"] = dict(c6["robustness"], bottleneck_modes=["min"])
    c6["phase2"] = dict(c6["phase2"], specs=["default", "draws_uniform"], robust_pairs=[["M", "TC"], ["M-noJP", "R0"], ["M-noNL", "R0"], ["M", "R0"]])
    got, ref = _both(monkeypatch, lambda: phase2.robustness(table, c6, grid))
    pd.testing.assert_frame_equal(got[0], ref[0], check_exact=True)
    pd.testing.assert_frame_equal(got[1], ref[1], check_exact=True)


@pytest.mark.slow
def test_morris_sobol_on_off(setup, monkeypatch):
    table, cfg, grid = setup
    c6 = _small(_p6(cfg))
    c6["morris"] = dict(c6["morris"], trajectories=2)
    c6["sobol"] = dict(c6["sobol"], base_samples=8)
    got, ref = _both(monkeypatch, lambda: phase2.morris(table, c6, grid))
    pd.testing.assert_frame_equal(got[0], ref[0], check_exact=True)
    assert got[1] == ref[1]
    top = list(got[0].groupby("param").mu_star.max().sort_values(ascending=False).index[:3])
    got, ref = _both(monkeypatch, lambda: phase2.sobol(table, c6, grid, top))
    pd.testing.assert_frame_equal(got[0], ref[0], check_exact=True)


@pytest.mark.slow
def test_attribution_thresholds_on_off(setup, monkeypatch):
    table, cfg, grid = setup
    c = _small(cfg)
    c["phase2"] = dict(c["phase2"], attribution_draws=6)
    got, ref = _both(monkeypatch, lambda: phase2.attribution(table, c, grid, "JP"))
    pd.testing.assert_frame_equal(got, ref, check_exact=True)
    head = c["phase2"]["headline"]
    names = [k for k in phase2.ranged(table) if k.startswith(("ally.", "scenario."))][:2]
    by_param = pd.DataFrame(dict(param=names, rank_corr=[0.4, -0.2]))
    got, ref = _both(monkeypatch, lambda: phase2.japan_thresholds(table, c, grid, by_param, [head], n=3, top=2))
    pd.testing.assert_frame_equal(got, ref, check_exact=True)


def test_audit_points_equal_the_per_point_audit(setup):
    """scenarios.range_audit's points (one parameter at its low or high, the others at central), batch against per point."""
    from model import scenarios
    from model.core import ranged

    table, cfg, grid = setup
    r = ranged(table)
    names = list(r)
    pick = names[:: max(1, len(names) // 12)] + ["scenario.cut_start_q"]
    points = [(n, v) for n in pick for v in (r[n][0], r[n][2])]
    got = bseries.audit_points(table, dict(cfg, morris=dict(cfg["morris"], workers=1)), grid, points, cap=16)
    scenarios._init(table, cfg, grid)
    ref = [scenarios._audit_point(p) for p in points]
    assert got == ref
    assert all(type(a[k]) is type(b[k]) for a, b in zip(got, ref) for k in b)
