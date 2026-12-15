"""Hill-climb block MT2 (docs/hillclimb/readings/MT2.md): the drift rows on their own ranges, coupled by a Gaussian copula
(model.drift_draws copula, FE8-3)."""

import numpy as np
import pytest
import yaml

from model import batch, bchina, china, phase2
from model.core import _cdf, _from_quantile, apply_overrides, load_params, make_grid, sample, sampling_args, unread_rows, values
from model.scenarios import variant_cfg
from tests.test_batch_china import _check


def _setup():
    cfg = yaml.safe_load(open("configs/toy.yaml"))
    table = apply_overrides(load_params(cfg["params_dir"]), cfg.get("overrides"))
    return cfg, table, make_grid(cfg["horizon"])


def _m(cfg):
    return phase2.specs(dict(cfg, phase2=cfg["phase6"]))[0]["M"]


@pytest.mark.parametrize("dist", ["uniform", "pert", "triangular", "split"])
def test_cdf_inverts_from_quantile(dist):
    u = np.linspace(0.001, 0.999, 999)
    for lo, mid, hi in ((0.0, 0.002, 0.02), (0.0, 0.0, 0.002), (0.5, 1.0, 1.5), (0.0, 1.0, 3.3), (0.0, 0.1, 0.1)):
        if dist == "split" and mid in (lo, hi):  # a split triangular with its mode at an end has a point mass there
            continue
        assert np.allclose(_cdf(_from_quantile(u, lo, mid, hi, dist), lo, mid, hi, dist), u, atol=1e-6)


def test_copula_is_the_default_and_corr_zero_is_drift_independent():
    cfg, table, _ = _setup()
    assert cfg["model"]["drift_draws"] == "copula"
    names, X = sample(table, 50, 3, *sampling_args(cfg))
    ind, zero = variant_cfg(cfg, "drift_independent"), dict(cfg, model={**cfg["model"], "drift_corr": 0.0})
    for i in range(50):
        p = values(table, dict(zip(names, X[i])))
        for table_, sub in (("scanner_q1", "lens_heating"), ("scanner_q1", "clamp"), ("etch", "chamber")):
            assert np.isclose(china.drift_rate(p, zero, table_, sub), china.drift_rate(p, ind, table_, sub), rtol=1e-6, atol=1e-12)


def test_copula_keeps_every_rows_range_reachable_and_its_marginal():
    """FE8-3: under drift_common the clamp row is always 0 and lens_heating stops at 4.95x its central; under the copula each row
    reaches its own high and keeps its own triangular marginal (mean (lo + c + hi) / 3)."""
    cfg, table, _ = _setup()
    names, X = sample(table, 4000, 7, *sampling_args(cfg))
    P = batch.values_batch(table, names, X)
    for sub in ("lens_heating", "clamp", "level", "diagnostics", "setup"):
        lo, c, hi = P["_rows"][f"svc.scanner_q1.{sub}.drift_q"]
        x = bchina._drift_rate(P, cfg, "scanner_q1", sub)
        assert x.min() >= lo - 1e-12 and x.max() <= hi + 1e-12
        assert x.max() > lo + 0.85 * (hi - lo)
        assert np.isclose(x.mean(), (lo + c + hi) / 3, rtol=0.06)
        assert np.mean(x >= hi - 1e-12) < 0.01  # no point mass at the high (common clipped setup there in 7% of draws)
    common = variant_cfg(cfg, "drift_common")
    assert np.all(bchina._drift_rate(P, common, "scanner_q1", "clamp") == 0.0)


def test_rows_move_together_with_their_severity_quantile():
    cfg, table, _ = _setup()
    names, X = sample(table, 4000, 5, *sampling_args(cfg))
    P = batch.values_batch(table, names, X)
    a, b = (bchina._drift_rate(P, cfg, "scanner_q1", s) for s in ("grid", "dose"))
    ia, ib = (bchina._drift_rate(P, variant_cfg(cfg, "drift_independent"), "scanner_q1", s) for s in ("grid", "dose"))
    rank = lambda x: np.argsort(np.argsort(x))
    assert np.corrcoef(rank(a), rank(b))[0, 1] > 0.3 > abs(np.corrcoef(rank(ia), rank(ib))[0, 1])
    como = variant_cfg(cfg, "drift_comonotone")
    a1, b1 = (bchina._drift_rate(P, como, "scanner_q1", s) for s in ("grid", "dose"))
    assert np.corrcoef(rank(a1), rank(b1))[0, 1] > 0.999


def test_unread_rows_under_copula():
    cfg, table, _ = _setup()
    u = unread_rows(cfg, table.index)
    assert "svc.scanner_q1.grid.dev" in u and "svc.scanner_q1.grid.drift_q" not in u and "svc.severity.scanner" not in u


def test_batch_equals_per_draw_under_copula():
    cfg, table, grid = _setup()
    c = dict(cfg, phase2=cfg["phase6"])
    names, X = sample(table, 6, 11, *sampling_args(c))
    P = batch.values_batch(table, names, X)
    assert bchina.supports(c, _m(cfg))
    assert _check(c, grid, P, [None, "M", "M-full"]) == []


# FIX (MT2, FE8-5): the effective, sub-tier-included Chinese shares are not cut again through the allied nodes.
def _subtier_loss(p, cfg, j):
    """Share of the input's supply a full cascading cut removes: D + (1 - D) x sum_n share x upstream."""
    from model.core import subtier_rows

    q = subtier_rows(p, cfg)
    k = sum(q.get(f"node.{n}.{j}.share", 0.0) * q.get(f"node.{n}.{j}.upstream", 0.0) for n in cfg["west"]["nodes"])
    d = q[f"west.{j}.china_share"]
    return d + (1 - d) * k, d


def test_subtier_net_cuts_the_effective_share_once():
    cfg, table, _ = _setup()
    assert cfg["model"]["subtier_shares"] == "net"
    old = variant_cfg(cfg, "subtier_additive")
    names, X = sample(table, 200, 2, *sampling_args(cfg))
    for i in range(200):
        p = values(table, dict(zip(names, X[i])))
        for j in cfg["west"]["effective_shares"]:
            total, d = _subtier_loss(p, cfg, j)
            e = p[f"west.{j}.china_share"]
            assert np.isclose(total, e) and 0 <= d <= e + 1e-12
            assert _subtier_loss(p, old, j)[0] >= e - 1e-12  # the rule before: the sub-tier on top
    p = values(table)
    assert _subtier_loss(p, old, "faraday")[0] > p["west.faraday.china_share"] + 0.1
    for j in ("battery", "dy_magnet"):  # inputs with a direct share: untouched (hf is an effective
        #                                                                  share since FIX-105, D352)
        assert _subtier_loss(p, cfg, j) == _subtier_loss(p, old, j)


def test_subtier_net_only_where_the_nodes_are_read():
    from model.core import subtier_rows

    cfg, table, _ = _setup()
    p = values(table)
    for m in ({"west_nodes": False}, {"west_mode": "segments"}, {"subtier_shares": "additive"}):
        assert subtier_rows(p, dict(cfg, model={**cfg["model"], **m})) is p


@pytest.mark.parametrize("model", [{"subtier_shares": "net"}, {"subtier_shares": "additive"}])
def test_west_batch_equals_per_draw_subtier(model):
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


# MT2 (FE8-6): the sensitivity screens' designs mapped through each row's own family.
def test_quantile_design_maps_each_column_through_its_family():
    from model.core import FAMILY_CODE, family, quantile_columns, ranged, screen_design, tied_rows

    cfg, table, _ = _setup()
    assert screen_design(cfg) == "quantile"
    r = ranged(table)
    names = ["conv.chip_growth_q", "svc.scanner_q1.grid.drift_q", "svc.severity.scanner", "retal.TC.depth"]
    U = np.random.default_rng(0).random((500, len(names)))
    col = quantile_columns(table, cfg, r, names, U)
    for j, k in enumerate(names):
        assert np.allclose(col[k], _from_quantile(U[:, j], *r[k], FAMILY_CODE[family(table, cfg, k, r)]))
    for k, a in tied_rows(cfg).items():  # a tied row at its anchor's quantile, in its own range and family
        if a == "retal.TC.depth" and k in r:
            assert np.allclose(col[k], _from_quantile(U[:, 3], *r[k], FAMILY_CODE[family(table, cfg, k, r)]))
    assert np.mean(col["conv.chip_growth_q"] < r["conv.chip_growth_q"][1]) > 0.3  # PERT: not uniform over the range


def test_quantile_design_couples_the_copula_groups_as_sample_does():
    from model.core import common_groups, quantile_columns, ranged

    cfg, table, _ = _setup()
    r = ranged(table)
    common = cfg["stochastic"]["common"]
    k, (group, sign) = next(iter(common_groups(table, common).items()))
    names = [k, common[group]["factor"], common[group]["corr"]]
    U = np.random.default_rng(1).random((4000, 3))
    col = quantile_columns(table, cfg, r, names, U, coupled=True)
    free = quantile_columns(table, cfg, r, names, U)
    rank = lambda x: np.argsort(np.argsort(x))
    c = np.corrcoef(rank(col[k]), rank(U[:, 1]))[0, 1] * sign
    assert c > 0.2 and abs(np.corrcoef(rank(free[k]), rank(U[:, 1]))[0, 1]) < 0.05


# FIX-079 (MT2, FE8-2): scenario.cut_start_q drawn uniform, so rounding gives every start quarter equal weight, as its note intends.
def test_cut_start_quarters_have_equal_weight():
    cfg0, table, _ = _setup()
    # D-RS-CUTSTART-01: FIX-079's draw is the one before the statutory floor (variant cut_start_legacy); under the default the
    # permitted quarters (2027Q3..2028Q2 with the registered enactment range) keep equal weight and the earlier two have none
    names, X = sample(table, 60000, 4, *sampling_args(cfg0))
    w = np.bincount(np.round(X[:, names.index("scenario.cut_start_q")]).astype(int), minlength=6) / 60000
    assert len(w) == 6 and w[0] == w[1] == 0 and np.allclose(w[2:], 1 / 4, atol=0.01)
    cfg = variant_cfg(cfg0, "cut_start_legacy")
    names, X = sample(table, 60000, 4, *sampling_args(cfg))
    q = np.round(X[:, names.index("scenario.cut_start_q")]).astype(int)
    w = np.bincount(q, minlength=6) / len(q)
    assert len(w) == 6 and np.allclose(w, 1 / 6, atol=0.01)
    names, X = sample(table, 60000, 4, *sampling_args(variant_cfg(cfg, "cut_start_pert")))  # the rule before: PERT, mode 2027Q3
    w = np.bincount(np.round(X[:, names.index("scenario.cut_start_q")]).astype(int), minlength=6) / 60000
    assert w[2] > 0.28 and w[5] < 0.03
    others = [i for i, k in enumerate(names) if k != "scenario.cut_start_q"]
    assert np.array_equal(
        sample(table, 50, 4, *sampling_args(cfg))[1][:, others], sample(table, 50, 4, *sampling_args(variant_cfg(cfg, "cut_start_pert")))[1][:, others]
    )


# MT2 (FE8-2): the judged rows' family rule and its two variants (draws differ: run on their own).
def test_judged_family_variants():
    from model.core import _cdf, family, judged, ranged

    cfg, table, _ = _setup()
    r = ranged(table)
    assert judged("pert", "x", 0.0, 2.5, 5.0) == "uniform" and judged("pert+mid", "x", 0.0, 2.5, 5.0) == "pert"
    assert judged("pert+mid", "fold.u", 0.0, 0.5, 1.0) == "uniform"  # event draws stay uniform
    assert judged("pert+log", "x", 20.0, 90.0, 580.0) == "logpert" and judged("pert+log", "x", 0.03, 0.12, 0.7) == "pert"
    assert family(table, variant_cfg(cfg, "draws_log_wide"), "hbm_metro.N_W0", r) == "log-PERT"
    assert family(table, cfg, "hbm_metro.N_W0", r) == "PERT"
    u = np.linspace(0.01, 0.99, 99)
    x = _from_quantile(u, 20.0, 90.0, 580.0, "logpert")
    assert np.allclose(_cdf(x, 20.0, 90.0, 580.0, "logpert"), u) and abs(np.median(x) - 90) < 15
