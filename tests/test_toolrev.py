"""Lane B3: toolmaker_revenue (pipeline/retal/toolrev.py). Hand-computed cases, the gross/net identities, the fallbacks of the cut
keys, the backlog run-off and the registered rows."""

from __future__ import annotations

import numpy as np
import pytest

from pipeline.retal import toolrev as tr

Q = np.arange(2026.0, 2030.0, 0.25)  # 16 quarterly steps, 2026-2029


def base(n=1, **kw):
    P = {
        "tm.amat.china_rev": 8000.0,
        "tm.amat.svc_share": 0.25,
        "tm.amat.svc_china_rel": 0.6,
        "tm.amat.sys_rev": 20000.0,
        "tm.amat.w.etch": 0.2,
        "tm.amat.backlog_years": 0.0,
        "tm.amat.displace_bl": 0.0,
        "tm.displace_lr": 0.0,
        "tm.price_uplift": 0.0,
        "tm.svc_parts_share": 0.5,
    }
    P.update(kw)
    return {k: np.full(n, float(v)) for k, v in P.items()}


def test_full_lever_cut_loses_all_china_revenue():
    P = base()
    cuts = {"tool:other:US": np.ones(16), "service:US": np.ones(16)}
    res, years = tr.lost_revenue(cuts, Q, P, firms=["amat"])
    assert years == [2026, 2027, 2028, 2029]
    # everything lost: system 8000 x (1 - 0.15) and service 8000 x 0.15 a year, USD bn
    np.testing.assert_allclose(res[("amat", "gross_system")][0], 6.8)
    np.testing.assert_allclose(res[("amat", "gross_service")][0], 1.2)
    np.testing.assert_allclose(res[("amat", "gross")][0], 8.0)
    np.testing.assert_allclose(res[("amat", "net")][0], 8.0)
    np.testing.assert_allclose(res[("amat", "deliveries_not_made_share")][0], 6800 / 20000)


def test_group_cut_reaches_only_its_weight():
    P = base()
    res, _ = tr.lost_revenue({"tool:etch:US": np.ones(16)}, Q, P, firms=["amat"])
    np.testing.assert_allclose(res[("amat", "gross_system")][0], 6.8 * 0.2)
    np.testing.assert_allclose(res[("amat", "gross_service")][0], 0.0)


def test_key_fallbacks():
    P = base()
    a, _ = tr.lost_revenue({"tool:etch": np.ones(16)}, Q, P, firms=["amat"])  # lever-free group key
    b, _ = tr.lost_revenue({"tool:etch:US": np.ones(16)}, Q, P, firms=["amat"])
    np.testing.assert_allclose(a[("amat", "gross")], b[("amat", "gross")])
    # a lever-level cut reaches the groups too (tool:<g>:<L> falls back to tool:other:<L>)
    c, _ = tr.lost_revenue({"tool:other:US": np.ones(16)}, Q, P, firms=["amat"])
    np.testing.assert_allclose(c[("amat", "gross_system")][0], 6.8)
    # another lever's cut does not reach a US firm
    d, _ = tr.lost_revenue({"tool:other:NL": np.ones(16), "service:JP": np.ones(16)}, Q, P, firms=["amat"])
    np.testing.assert_allclose(d[("amat", "gross")], 0.0)


def test_parts_and_service_split():
    P = base()
    res, _ = tr.lost_revenue({"service:US": np.ones(16), "part:US": np.zeros(16)}, Q, P, firms=["amat"])
    np.testing.assert_allclose(res[("amat", "gross_service")][0], 1.2 * 0.5)  # the labour half only


def test_cut_starting_mid_grid_and_timing():
    P = base()
    cut = np.zeros(16)
    cut[6:] = 1.0  # from 2027Q3
    res, _ = tr.lost_revenue({"tool:other:US": cut}, Q, P, firms=["amat"])
    np.testing.assert_allclose(res[("amat", "gross_system")][0], [0.0, 6.8 / 2, 6.8, 6.8])


def test_displacement_flat_while_backlog_binds_then_runs_off_and_net_identities():
    P = base(**{"tm.amat.backlog_years": 1.0, "tm.amat.displace_bl": 1.0, "tm.displace_lr": 0.0, "tm.price_uplift": 0.1})
    res, _ = tr.lost_revenue({"tool:other:US": np.ones(16), "service:US": np.ones(16)}, Q, P, firms=["amat"])
    gs, disp = res[("amat", "gross_system")][0], res[("amat", "displaced")][0]
    # D-B3-02a: phase 1 for tau < B = 1 (2026), then 1 - (tau - 1) / 1 (2027: 1, .75, .5, .25), then 0
    tau = np.arange(16) * 0.25
    ph = np.where(tau < 1, 1.0, np.clip(1 - (tau - 1), 0, 1)).reshape(4, 4)
    want = (6.8 / 4 * ph * (1 + 0.1 * ph)).sum(axis=1)
    np.testing.assert_allclose(disp, want)
    np.testing.assert_allclose(disp[0], 6.8 * 1.1)  # the stated share holds in full while the backlog binds
    assert disp[2] == 0.0 and disp[3] == 0.0
    np.testing.assert_allclose(res[("amat", "net_system")][0], gs - disp)
    np.testing.assert_allclose(res[("amat", "net")][0], gs - disp + res[("amat", "gross_service")][0])
    # servicing is not displaced (D-B3-02): net never falls below what the system line nets to plus all the lost servicing
    np.testing.assert_allclose(res[("amat", "net")][0] - res[("amat", "net_system")][0], res[("amat", "gross_service")][0])


def test_net_negative_in_some_draws_with_the_registered_rows():
    """192 claim 10 ('their revenue will go up') has weight at annual grain with the registered ranges: ASML's net system line is
    below zero in a share of draws in the first year of a full NL cut, and in none once its backlog has drained."""
    P = tr.draws(n=4000, seed=7)
    on = (Q >= 2026.0).astype(float)
    res, years = tr.lost_revenue({"tool:other:NL": on}, Q, P, firms=["asml"])
    neg = tr.share_negative(res, years)
    first = neg[("asml", 2026)]
    assert 0.01 < first < 0.5, first
    assert neg[("asml", 2029)] == 0.0


def test_buildable_takes_out_the_tools_the_parts_shortfall_stops():
    P = base()
    res, _ = tr.lost_revenue({"tool:other:US": np.ones(16)}, Q, P, firms=["amat"], buildable={"amat": np.full(16, 0.75)})
    np.testing.assert_allclose(res[("amat", "gross_system")][0], 6.8 * 0.75)


def test_per_draw_arrays_and_bounds():
    n = 50
    rng = np.random.default_rng(0)
    P = base(n)
    cut = rng.uniform(0, 1, (n, 16))
    res, _ = tr.lost_revenue({"tool:other:US": cut, "service:US": cut}, Q, P, firms=["amat"])
    for line in tr.LINES:
        assert res[("amat", line)].shape == (n, 4)
    assert np.all(res[("amat", "gross")] <= 8.0 + 1e-9) and np.all(res[("amat", "gross")] >= 0)
    with pytest.raises(ValueError):
        tr.lost_revenue({"tool:other:US": np.full(16, 1.5)}, Q, P, firms=["amat"])
    with pytest.raises(ValueError):
        tr.lost_revenue({}, Q, base(**{"tm.amat.w.etch": 0.7, "tm.amat.w.litho": 0.5}), firms=["amat"])


def test_currency_conversion():
    P = base()
    P = {k.replace("amat", "asml"): v for k, v in P.items()} | {"rc.price.fx2025.nl": np.array([0.8])}
    res, _ = tr.lost_revenue({"tool:other:NL": np.ones(16)}, Q, P, firms=["asml"])
    np.testing.assert_allclose(res[("asml", "gross_system")][0], 6.8 / 0.8)


def test_registered_rows_draw_and_run():
    """The registered rows (params_econ/toolmaker_revenue.csv) cover every firm with the rows the function reads, draw in range,
    and a full cut of every lever loses no more than the firm's China revenue."""
    P = tr.draws(n=400, seed=3)
    firms = [f for f in tr.FIRMS if f"tm.{f}.china_rev" in P]
    assert {"asml", "tel", "amat", "lam", "kla"} <= set(firms)
    for f in firms:
        for r in ("svc_share", "svc_china_rel", "sys_rev", "backlog_years", "displace_bl"):
            assert f"tm.{f}.{r}" in P, (f, r)
        assert np.all(P[f"tm.{f}.china_rev"] > 0)
    cuts = {f"{k}:{L}": np.ones(16) for k in ("tool:other", "service", "part") for L in ("US", "NL", "JP")}
    res, _ = tr.lost_revenue(cuts, Q, P)
    for f in firms:
        fx = P[tr.FX_ROWS[tr.FIRMS[f].currency]] if tr.FIRMS[f].currency in tr.FX_ROWS else 1.0
        np.testing.assert_allclose(res[(f, "gross")][:, 0], P[f"tm.{f}.china_rev"] / fx / 1000, rtol=1e-9)
        assert np.all(res[(f, "net")] <= res[(f, "gross")] + 1e-9)
    s = tr.summary(res, [2026, 2027, 2028, 2029])
    assert {"p05", "p50", "p95", "mean"} <= set(s.columns)


def test_firms_extend_dollar_toolmakers():
    """The B3 firm registry extends dollar.py's toolmaker firm lines (spec cases.yaml toolmakers) with the same home countries."""
    from pipeline.retal import params

    tm = params.spec().cases["toolmakers"]
    for f, t in tm.items():
        assert f in tr.FIRMS and tr.FIRMS[f].country == t["country"] and tr.FIRMS[f].currency == t["currency"]
