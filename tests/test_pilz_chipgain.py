"""Lane PILZ-1234 chipgain (D-PILZ-CHIPGAIN-01/-02): model.chip_growth_basis (flat default, series) and model.pkg_penalty (none
default, four_die). The defaults are the rule before; series with its late rate set to near x conv.growth_late_share is the flat rule;
four_die with a loss of 0 is none; four_die multiplies chips made by 1 - loss x share4(t) x huawei_share; the batch engine (kernel and numpy path)
equals the per-draw code under each flag."""

import functools

import numpy as np
import pytest
import yaml

from model import batch, bchina, bchina_jit, china, phase2
from model.core import apply_overrides, load_params, make_grid, sample, sampling_args, unread_rows
from tests.test_batch_china import _check, _diff

SERIES = ("conv.chipser.near_q", "conv.chipser.late_q")
PKG = ("conv.pkg4.loss", "conv.pkg4.start_yr", "conv.pkg4.ramp_q", "conv.pkg4.huawei_share")


@functools.cache
def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return cfg, table, make_grid(cfg["horizon"])


def _with(cfg, **m):
    return dict(cfg, model=dict(cfg["model"], **m))


def _P(cfg, n, seed):
    _, table, _ = _setup()
    names, X = sample(table, n, seed, *sampling_args(cfg))
    return batch.values_batch(table, names, X)


def _configs():
    cfg, _, _ = _setup()
    p2 = dict(cfg, phase2=cfg["phase6"])
    v = cfg["variants"]
    return {
        "series": _with(p2, **v["chip_growth_series"]),
        "pkg": _with(p2, **v["pkg_four_die"]),
        "both": _with(p2, **v["chipgain_both"]),
        "both_slip": _with(p2, **v["chipgain_both"], chip_growth_cut="shortfall"),
        "both_all": _with(p2, **v["chipgain_both"], chip_growth_hbm="all"),
    }


def test_flags_default_to_the_rule_before_and_the_rows_exist():
    cfg, table, _ = _setup()
    assert cfg["model"]["chip_growth_basis"] == "flat" and cfg["model"]["pkg_penalty"] == "none"
    v = cfg["variants"]
    assert v["chip_growth_series"] == {"chip_growth_basis": "series"}
    assert v["pkg_four_die"] == {"pkg_penalty": "four_die"}
    assert v["chipgain_both"] == {"chip_growth_basis": "series", "pkg_penalty": "four_die"}
    for r in SERIES + PKG:
        assert r in table.index, r
        lo, c, hi = (float(table.loc[r, k]) for k in ("value_low", "value_central", "value_high"))
        assert lo < c < hi, r  # a central and a range, drawn per draw
    for c in _configs().values():
        assert bchina.supports(c)


def test_unread_rows_follow_the_flags():
    cfg, table, _ = _setup()
    un = unread_rows(cfg, table.index)
    assert "conv.chip_growth_q" not in un and all(r in un for r in SERIES + PKG)
    un = unread_rows(_with(cfg, chip_growth_basis="series", pkg_penalty="four_die"), table.index)
    assert "conv.chip_growth_q" in un and not any(r in un for r in SERIES + PKG)


def test_series_with_the_flat_rates_is_the_flat_rule():
    cfg, _, grid = _setup()
    P = _P(cfg, 3, 81)
    q = np.arange(grid.n) * grid.dt_q
    for i in range(3):
        p = batch.draw(P, i)
        r = p["conv.chip_growth_q"]
        ps = dict(p, **{"conv.chipser.near_q": r, "conv.chipser.late_q": r * p["conv.growth_late_share"]})
        for phase in ("two", "constant"):
            c = _with(cfg, growth_phase=phase)
            flat = china._chip_grown(ps, c, grid, q)
            assert np.array_equal(flat, china._grown(p, c, grid, r, q))
            ser = china._chip_grown(ps, _with(c, chip_growth_basis="series"), grid, q)
            assert np.allclose(ser, flat, rtol=1e-13, atol=0), phase
        a = china.simulate(ps, cfg, grid)
        b = china.simulate(ps, _with(cfg, chip_growth_basis="series"), grid)
        assert np.allclose(a["made"], b["made"], rtol=1e-12, atol=0)


def test_series_reads_its_own_rates():
    cfg, _, grid = _setup()
    p = batch.draw(_P(cfg, 1, 83), 0)
    c = _with(cfg, chip_growth_basis="series", growth_phase="two")
    q = np.arange(grid.n) * grid.dt_q
    g = china._chip_grown(p, c, grid, q)
    brk = max(0.0, p["conv.growth_break_yr"] - grid.year[0]) * grid.dt_q / grid.dt_yr
    late = np.maximum(0.0, q - brk)
    want = (1 + p["conv.chipser.near_q"]) ** (q - late) * (1 + p["conv.chipser.late_q"]) ** late
    assert np.allclose(g, want, rtol=1e-12)
    assert np.array_equal(china._chip_grown(p, _with(c, growth_phase="constant"), grid, q), (1 + p["conv.chipser.near_q"]) ** q)


def test_four_die_is_the_multiplier_and_a_zero_loss_is_none():
    cfg, _, grid = _setup()
    P = _P(cfg, 3, 85)
    pk = _with(cfg, pkg_penalty="four_die")
    for i in range(3):
        p = batch.draw(P, i)
        m = china.pkg_mult(p, pk, grid, grid.n)
        share = np.clip((np.asarray(grid.year[: grid.n]) - p["conv.pkg4.start_yr"]) / (p["conv.pkg4.ramp_q"] / 4), 0, 1)
        assert np.array_equal(m, 1 - p["conv.pkg4.loss"] * share * p["conv.pkg4.huawei_share"])
        assert m[0] == 1.0 or grid.year[0] > p["conv.pkg4.start_yr"]
        assert np.all(np.diff(m) <= 0) and np.all(m >= 1 - p["conv.pkg4.loss"] * p["conv.pkg4.huawei_share"])
        assert m[-1] > 1 - p["conv.pkg4.loss"] or p["conv.pkg4.huawei_share"] == 1  # only Huawei's share is penalised
        assert np.array_equal(china.pkg_mult(p, cfg, grid, grid.n), np.ones(grid.n))
        a, b = china.simulate(p, cfg, grid), china.simulate(p, pk, grid)
        # the baseline's first step is untouched where the ramp has not started; after it chips made fall by at most the loss
        assert np.all(b["made"] <= a["made"] * (1 + 1e-12))
        for k in ("conv.pkg4.loss", "conv.pkg4.huawei_share"):
            p0 = dict(p, **{k: 0.0})
            assert not _diff(china.simulate(p0, pk, grid), china.simulate(p0, cfg, grid)), k


@pytest.mark.parametrize("name", ["series", "pkg", "both", "both_slip", "both_all"])
def test_batch_equals_per_draw(name):
    c = _configs()[name]
    _, _, grid = _setup()
    scen = [None] + list(phase2.specs(c)[0])
    bad = _check(c, grid, _P(c, 4, 87), scen, full=True)
    assert not bad, "\n".join(bad[:20])


@pytest.mark.parametrize("name", ["both", "both_slip"])
def test_kernel_equals_numpy_path(name):
    c = _configs()[name]
    _, _, grid = _setup()
    P = _P(c, 40, 89)
    allied = phase2.specs(c)[0]
    out = {}
    try:
        for on in (True, False):
            bchina_jit.ON = on
            b = bchina.simulate(P, c, grid, full=True)
            out[on] = [b] + [bchina.simulate(P, c, grid, allied[a], base=b, full=True) for a in ("M", "M-full") if a in allied]
    finally:
        bchina_jit.ON = True
    for x, y in zip(out[True], out[False]):
        assert not _diff(x, y)
