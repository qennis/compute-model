"""Invariants of the dollar step (S4 design A), on 200 draws of the retaliation params, and hand cases on a two-row table.

Skips the params-based tests when neither params_retal/ nor $MATCH_RETAL_PARAMS exists; the hand cases always run."""

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from model.core import PARAM_COLUMNS
from pipeline.retal import dollar, params, stockout, value
from pipeline.retal.draws import central, draw, fix, scale

N = 200
RTOL = 1e-5  # float32 weekly arrays


@pytest.fixture(scope="module")
def P():
    d = params.default_dir()
    if d is None:
        pytest.skip("no retaliation params: neither params_retal/ nor $MATCH_RETAL_PARAMS")
    return draw(params.headline_table(params.load(d)), n=N, seed=1)


@pytest.fixture(scope="module")
def sp():
    return params.spec()


@pytest.fixture(scope="module")
def base(P, sp):
    return {c: dollar.run(c, P, sp) for c in ("TCB", "TCB-72", "TAI", "TAI-loc", "TAI-n")}


def _all_lines(res):
    """Every country's every line, stacked: (n, lines x countries x columns)."""
    keys = sorted({(c, ln) for (c, _, _, ln) in res.industry})
    return np.column_stack([res.country(c, ln) for c, ln in keys]) if keys else np.zeros((res.n, 0)), keys


def _geq(a, b):
    """a >= b in every draw and column, up to float32 rounding."""
    return np.all(a >= b - RTOL * np.maximum(np.abs(b), 1e-9) - 1e-12)


def _cmp(hi, lo):
    """Every (country, line) of `lo` is at most that of `hi`, draw by draw."""
    for c, ln in {(c, ln) for (c, _, _, ln) in lo.industry}:
        assert _geq(hi.country(c, ln), lo.country(c, ln)), (c, ln)
    for k, v in lo.toolmakers.items():
        assert _geq(hi.toolmakers.get(k, np.zeros_like(v)), v), k


@pytest.mark.parametrize("case", ["TCB", "TAI"])
def test_deeper_cut_never_lowers_loss(P, sp, base, case):
    deeper = scale(scale(P, "rc.depth.*", lambda x: x * 1.3 + 0.05, 0, 1), "rc.share.*", lambda x: x * 1.2, 0, 1)
    _cmp(dollar.run(case, deeper, sp), base[case])


def test_wider_cut_never_lowers_loss(base):
    _cmp(base["TCB"], base["TCB-72"])
    _cmp(base["TAI"], base["TAI-loc"])


@pytest.mark.parametrize("case", ["TCB", "TAI", "TAI-n"])
def test_more_stock_never_raises_loss(P, sp, base, case):
    more = scale(scale(P, "rc.stock.*", lambda x: x + 10), "rc.tool.*.stock_weeks", lambda x: x + 10)
    _cmp(base[case], dollar.run(case, more, sp))


@pytest.mark.parametrize("case", ["TCB", "TAI"])
def test_more_reroute_never_raises_loss(P, sp, base, case):
    more = scale(P, "rc.reroute.*", lambda x: x + 0.2, 0, 1)
    _cmp(base[case], dollar.run(case, more, sp))
    _cmp(dollar.run(case, P, sp, dollar.Opts(zero_reroute=True)), base[case])


@pytest.mark.parametrize("case", ["TCB", "TAI", "TAI-n"])
def test_k_zero_gives_zero_direct(P, sp, case):
    ks = {k: 0.0 for k in P.centrals if k.startswith("rc.k.")}
    res = dollar.run(case, fix(P, ks), sp)
    for line in ("va_direct", "go", "upstream_va"):
        assert np.all(res.total(line) == 0), line
    for v in res.toolmakers.values():
        assert np.all(v == 0)


def test_cumulative_is_the_sum_of_in_year_and_monotone(base):
    for res in base.values():
        Y = len(res.years)
        assert res.years[:2] == [1, 2]
        for v in res.industry.values():
            iy, cu = v[:, :Y], v[:, Y:]
            assert np.allclose(cu[:, 0], iy[:, 0]) and np.allclose(cu[:, 1], iy[:, 0] + iy[:, 1])
            assert np.all(np.diff(cu, axis=1) >= -1e-12)
            assert np.all(cu[:, 3] - cu[:, 2] >= iy[:, 3] - 1e-9)  # years 5 and 6 hold year 6


def test_upstream_and_capital_never_in_the_headline(P, sp, base):
    res = base["TAI"]
    assert np.allclose(res.headline(), res.total("va_direct"))
    assert np.any(res.total("upstream_va") > 0) and np.any(res.total("capital_delayed") > 0)
    bumped = scale(scale(P, "rc.upva.*", lambda x: x * 3), "rc.capg_level.*", lambda x: x * 3)
    r2 = dollar.run("TAI", bumped, sp)
    assert np.array_equal(r2.headline(), res.headline())
    assert np.all(r2.total("upstream_va") >= res.total("upstream_va"))


def test_named_first_conserves_the_shortfall():
    rng = np.random.default_rng(3)
    M = rng.random((50, 30)).astype(np.float32)
    n = rng.random(50)
    Ln, Lo = stockout.named_first(M, n)
    assert np.allclose(n.reshape(-1, 1) * Ln + (1 - n.reshape(-1, 1)) * Lo, M, atol=1e-6)
    u = rng.dirichlet(np.ones(4), size=50).T
    users = {f"j{x}": u[x] for x in range(4)}
    sh, unplaced = stockout.ration(M, users, dict(n=n, set={"j0", "j1"}))
    used = sum(users[j].reshape(-1, 1) * sh[j] for j in users)
    assert np.allclose(used, M, atol=1e-5) and np.allclose(unplaced, 0)
    half = {j: v / 2 for j, v in users.items()}  # half the use outside the user rows
    sh2, out2 = stockout.ration(M, half, dict(n=n, set={"j0", "j1"}))
    U = (half["j0"] + half["j1"]).reshape(-1, 1)
    w_o = np.minimum(1, np.maximum(0, n.reshape(-1, 1) - U) / (1 - U))
    rest = 0.5 * (w_o * Ln + (1 - w_o) * Lo)  # the use outside the rows loses as the other users do
    assert np.allclose(sum(half[j].reshape(-1, 1) * sh2[j] for j in half) + rest, M, atol=1e-5)
    assert np.allclose(out2, np.maximum(0, n - U[:, 0]) * 0.5 / (1 - U[:, 0]))
    pr, _ = stockout.ration(M, users)
    assert all(np.array_equal(pr[j], M) for j in users)


def test_route_a_identity(P):
    for c in params.COUNTRIES:
        lc = c.lower()
        for kind, row in (("go", "go_defl"), ("va", "va_defl")):
            d = P[f"rc.price.{row}.{lc}"]
            want = d if c == "US" else d / P["rc.price.fx2025.jp"] if c == "JP" else P[f"rc.price.fx_table.{lc}"] * d / P[f"rc.price.fx2025.{lc}"]
            assert np.allclose(value.to_2025(np.ones(P.n), P, c, kind), want, rtol=1e-12)


def test_renormalisation(P, sp):
    R = dollar.Rows(P, sp)
    seen = 0
    for prefix, names in R.by_prefix.items():
        if not prefix.startswith("rc.enduse.") or prefix.endswith(".all"):
            continue
        sh = dollar.split_shares(R, names)
        want = min(1.0, sum(P.centrals[k] for k in names))
        assert np.allclose(sum(sh.values()), want), prefix
        seen += 1
    assert seen > 100


# ------------------------------------------------------------------------------------------------------------ hand cases


def _table(rows: dict[str, float | tuple]) -> pd.DataFrame:
    recs = []
    for k, v in rows.items():
        lo, c, hi = ("", repr(float(v)), "") if not isinstance(v, tuple) else tuple(repr(float(x)) for x in v)
        recs.append([k, "t", lo, c, hi, "u", "n", "", ""])
    return pd.DataFrame(recs, columns=PARAM_COLUMNS).set_index("param")


def _spec(sp, inputs, countries=("US",), toolmakers=None):
    cases = dict(
        weeks=312,
        years=[1, 2, 4, 6],
        fallbacks={},
        headline={},
        named_industries={},
        toolmakers=toolmakers or {},
        instruments={"x": dict(depth_row="rc.depth.x", inputs=list(inputs), countries=list(countries), phase_in=1)},
        cases={"H": dict(countries=list(countries), instruments=["x"], cascade=0)},
    )
    return replace(sp, cases=cases)


HAND = {
    "rc.depth.x": 1.0,
    "rc.share.gallium.us": 0.5,
    "rc.stock.gallium.us": 4.0,
    "rc.reroute.gallium.us": 0.0,
    "rc.clock.reroute_q.gallium": 1.0,
    "rc.clock.sub_full_q.gallium": 1000.0,
    "rc.clock.sub_delay.gallium": 0.5,
    "rc.k.gallium": 0.5,
    "rc.enduse.gallium.us.io_334413": 1.0,
    "rc.go.us.334413": 52000.0,
    "rc.vago.us.334413": 0.25,
    "rc.upva.us.334413": 0.5,
    "rc.price.va_defl.us": 1.25,
    "rc.price.go_defl.us": 1.5,
}


def test_hand_case_one_input_one_industry(sp):
    """m = 1 x 0.5 = 0.5 a week (no rerouting; substitution waits 500 quarters), 4 weeks of stock last 8 weeks, then the industry
    loses 0.5 x 0.5 = 0.25 of 1,000 a week: 250 of gross output a week from week 8."""
    res = dollar.run("H", central(_table(HAND)), _spec(sp, ["gallium"]))
    k = ("US", "BEA2017_detail", "334413")
    weeks_in = np.array([44, 52, 52, 52]), np.array([44, 96, 200, 304])  # in-year (1, 2, 4, 6); cumulative
    go = np.concatenate([w * 250.0 for w in weeks_in])
    assert np.allclose(res.industry[k + ("go",)][0], go * 1.5 / 1000, rtol=1e-9, atol=0)
    assert np.allclose(res.industry[k + ("va_direct",)][0], go * 0.25 * 1.25 / 1000, rtol=1e-9, atol=0)
    assert np.allclose(res.industry[k + ("upstream_va",)][0], go * 0.5 * 1.25 / 1000, rtol=1e-9, atol=0)
    assert np.allclose(res.headline()[0], go * 0.25 * 1.25 / 1000, rtol=1e-9, atol=0)


def test_hand_case_with_clocks(sp):
    """The same case with rerouting and substitution ramps, against a week-by-week loop in float64."""
    rows = dict(
        HAND,
        **{
            "rc.reroute.gallium.us": 0.3,
            "rc.clock.reroute_q.gallium": 2.0,
            "rc.clock.sub_full_q.gallium": 12.0,
            "rc.clock.sub_delay.gallium": 0.25,
            "rc.stock.gallium.us": 3.0,
        },
    )
    res = dollar.run("H", central(_table(rows)), _spec(sp, ["gallium"]))
    stock, lost = 3.0, []
    for w in range(312):
        t = w / 13
        R = min(1, t / 2)
        wait = 0.25 * 12
        A = min(1, max(0, (t - wait) / (12 - wait)))
        m = 0.5 * (1 - 0.3 * R) * (1 - A)
        used = min(stock, m)
        stock -= used
        lost.append(1000 * min(1, 0.5 * (m - used)))
    cum = np.cumsum(lost)
    want = [cum[51], cum[103] - cum[51], cum[207] - cum[155], cum[311] - cum[259], cum[51], cum[103], cum[207], cum[311]]
    got = res.industry[("US", "BEA2017_detail", "334413", "go")][0] / 1.5 * 1000
    assert np.allclose(got, want, rtol=1e-5)


def test_each_magnet_priced_once(sp):
    """Dy's whole use in magnets reaches industries only through the pool: its own k does nothing, the magnet k everything."""
    rows = {
        "rc.depth.x": 1.0,
        "rc.share.re_dy.us": 0.8,
        "rc.stock.re_dy.us": 0.0,
        "rc.reroute.re_dy.us": 0.0,
        "rc.clock.reroute_q.re_dy": 1.0,
        "rc.clock.sub_full_q.re_dy": 1000.0,
        "rc.clock.sub_delay.re_dy": 0.5,
        "rc.k.re_dy": 1.0,
        "rc.k.magnet": 0.5,
        "rc.enduse.re_dy.us.re_magnets": 1.0,
        "rc.imports_supply.magnet.us": 0.5,
        "rc.enduse.magnet.us.mag_ev": 1.0,
        "rc.enduse.magnet.all.other_alloc": 1.0,
        "rc.go.us.336111": 52000.0,
        "rc.vago.us.336111": 0.2,
        "rc.go.us.336112": 52000.0,
        "rc.vago.us.336112": 0.2,
        "rc.price.va_defl.us": 1.0,
        "rc.price.go_defl.us": 1.0,
    }
    S = _spec(sp, ["re_dy"])
    base = dollar.run("H", central(_table(rows)), S)
    # pool = (1 - 0.5) x 0.8 = 0.4; each car maker loses 0.5 x 0.4 = 0.2 of 1,000 a week
    assert np.allclose(base.industry[("US", "BEA2017_detail", "336111", "go")][0][4], 52 * 200 / 1000)
    assert ("US", "BEA2017_detail", "332999", "go") not in base.industry  # the magnet maker is not priced as a Dy user
    no_el_k = dollar.run("H", central(_table(dict(rows, **{"rc.k.re_dy": 0.0}))), S)
    assert np.array_equal(no_el_k.headline(), base.headline())
    no_mag_k = dollar.run("H", central(_table(dict(rows, **{"rc.k.magnet": 0.0}))), S)
    assert np.all(no_mag_k.headline() == 0)
