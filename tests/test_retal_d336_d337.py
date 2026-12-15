"""D336 (product-line scoping) and D337 (capital inputs), both POST HOC (filed at 42b6ee8): the formula
f_j = 1 - prod_i (1 - e_ij p_ij min(1, k_i sh_ij)) on a toy split (Gd at the contrast agents' share); p = 1 reproduces the method
before exactly; D336 never raises a cell; every cell has a row in each band set; the capital cells as filed (93, D337's rule); rule
A puts 0 in the headline and shortfall x I in capital_delayed; rule B charges VA/K x the capital not delivered, never above the
current-output charge it replaces; the correction sets and variants. Until S6/harvest_d336.csv is registered (and
harvest_c1.csv is), the real-row tests read their rows from the harvests."""

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from pipeline.retal import dollar, params
from pipeline.retal.draws import central, draw
from tests.test_retal_corrections import TWO_USERS, _tab, _toy_cases

TOL = 1e-6


# ------------------------------------------------------------------------------------------------------------ the spec lists


def test_product_lines_cover_every_cell_once_per_band_set():
    rows = params._csv("product_lines.csv")
    assert len(rows) == 2106 + 4  # the blind set, and gallium's four re_magnets cells (build_d336_rows.EXTRA_GA)
    keys = [(r["input"], r["country"], r["category"], r["industry"]) for r in rows]
    assert len(set(keys)) == len(keys)
    for r in rows:
        for col in ("consensus_row", "pline_rule_row"):
            assert r[col].startswith("rc.pline."), r
        if not r["pline_rule_row"].startswith("rc.pline.band."):
            assert r["consensus_row"] == r["pline_rule_row"], r  # record rows keep their own in both sets
    gd = [r for r in rows if r["category"] == "gd_mri"]
    assert gd and all(r["consensus_row"] == "rc.pline.re_gd.gd_mri" for r in gd)


def test_capital_cells_are_d337s_rule():
    cells = dollar.capital_cells()
    assert len(cells) == len({(r["input"], r["country"], r["industry"]) for r in params._csv("capital_cells.csv")})
    assert all(dollar.is_capital_cell(i, c, j) for (i, c, j) in cells)
    assert {("optics_module", "US", j) for j in ("518200", "517110", "517210", "517A00")} <= set(cells)
    assert set(cells.values()) <= set(dollar.VAK_FAMILY)


def test_correction_sets():
    C = dollar.CORRECTIONS
    assert C["new"]["pline"] == "consensus" and C["new"]["capital"] == "B"
    assert C["new-without-D336"] == dict(C["new"], pline="off")
    assert C["new-pline_rule"] == dict(C["new"], pline="pline_rule") and C["new-capital-A"] == dict(C["new"], capital="A")
    assert "pline" not in C["old"] and dollar.Opts().pline == "off" and dollar.Opts().capital == "current"


# ------------------------------------------------------------------------------------------------------------ toy splits


def test_d336_formula_on_a_toy_split(monkeypatch):
    """The all-buyer toy cut: both users lose k x 0.5 = 0.25 of all output from week 8. With p = 0.0024 on 334413 (the contrast
    agents' share), 334413 loses 0.0024 x 0.25; 336111 at p = 1 is unchanged."""
    sp = _toy_cases(params.spec())
    tab = dict(TWO_USERS, **{"rc.pline.re_gd.gd_mri": 0.0024, "rc.pline.band.pervasive": 1.0})
    P = central(_tab(tab))
    m = {("gallium", "US", "334413"): ["rc.pline.re_gd.gd_mri"], ("gallium", "US", "336111"): ["rc.pline.band.pervasive"]}
    monkeypatch.setattr(dollar, "pline_rows", lambda rule: m)
    off = dollar.run("H", P, sp)
    on = dollar.run("H", P, sp, dollar.Opts(pline="consensus"))
    a, b = ("US", "BEA2017_detail", "334413", "go"), ("US", "BEA2017_detail", "336111", "go")
    assert np.allclose(on.industry[a], 0.0024 * off.industry[a], rtol=1e-4)  # p is float32
    assert np.array_equal(on.industry[b], off.industry[b])
    m2 = {k: ["rc.pline.band.pervasive"] for k in m}  # p = 1 everywhere: the method before, exactly
    monkeypatch.setattr(dollar, "pline_rows", lambda rule: m2)
    one = dollar.run("H", P, sp, dollar.Opts(pline="consensus"))
    assert all(np.array_equal(one.industry[k], off.industry[k]) for k in off.industry)


def test_d336_two_categories_of_one_input_are_disjoint_lines(monkeypatch):
    sp = _toy_cases(params.spec())
    P = central(_tab(dict(TWO_USERS, **{"rc.pline.band.major": 0.3, "rc.pline.band.minor": 0.05, "rc.pline.band.pervasive": 1.0})))
    k = ("gallium", "US", "334413")
    monkeypatch.setattr(dollar, "pline_rows", lambda rule: {k: ["rc.pline.band.major", "rc.pline.band.minor"]})
    off, on = dollar.run("H", P, sp), dollar.run("H", P, sp, dollar.Opts(pline="consensus"))
    key = ("US", "BEA2017_detail", "334413", "go")
    assert np.allclose(on.industry[key], 0.35 * off.industry[key], rtol=1e-4)
    monkeypatch.setattr(dollar, "pline_rows", lambda rule: {k: ["rc.pline.band.major"] * 4})
    capped = dollar.run("H", P, sp, dollar.Opts(pline="consensus"))
    assert np.allclose(capped.industry[key], off.industry[key], rtol=1e-6)  # min(1, 1.2) = 1


CAP = dict(
    TWO_USERS,
    **{
        "rc.enduse.gallium.us.io_517110": 0.5,
        "rc.enduse.gallium.us.io_336111": 0.0,
        "rc.go.us.517110": 52000.0,
        "rc.vago.us.517110": 0.5,
        "rc.upva.us.517110": 0.4,
        "rc.capin.gallium": 0.02,
        "rc.vak.info": 0.25,
    },
)


def test_d337_rules_a_and_b_on_a_toy_capital_cell(monkeypatch):
    """517110 buys half the toy input as capital. Shortfall 0.5 from week 8; I = 0.02 x 52,000 = 1,040 a year, 20 a week, so 10 a
    week is not delivered: A and B both report it in capital_delayed (44 x 10 = 440 in year 1); A charges 0 to the headline; B charges
    VA/K / 52 x the cumulative capital not delivered, as gross output / VA/GO, below the current-output charge (0.25 of 1,000 a week)."""
    sp = _toy_cases(params.spec())
    P = central(_tab(CAP))
    monkeypatch.setattr(dollar, "capital_cells", lambda: {("gallium", "US", "517110"): "info"})
    cur = dollar.run("H", P, sp)
    A = dollar.run("H", P, sp, dollar.Opts(capital="A"))
    Bv = dollar.run("H", P, sp, dollar.Opts(capital="B"))
    va, cd = ("US", "BEA2017_detail", "517110", "va_direct"), ("US", "capital:gallium", "517110", "capital_delayed")
    assert np.any(cur.industry[va] > 0)
    assert va not in A.industry or np.all(A.industry[va] == 0)
    assert np.allclose(A.industry[cd], Bv.industry[cd]) and np.isclose(A.industry[cd][0, 0], 440 * 1.5 / 1000, rtol=1e-4)
    w = np.arange(1, 45)  # weeks 8..51: cumulative 10, 20, ... 440
    go_y1 = (0.25 / 52 * 10 * w).sum() / 0.5
    assert np.isclose(Bv.industry[("US", "BEA2017_detail", "517110", "go")][0, 0], go_y1 * P["rc.price.go_defl.us"][0] / 1000, rtol=1e-4)
    assert np.all(Bv.industry[va] <= cur.industry[va] + 1e-12)
    other = ("US", "BEA2017_detail", "334413", "va_direct")
    assert np.array_equal(A.industry[other], cur.industry[other]) and np.array_equal(Bv.industry[other], cur.industry[other])


# ------------------------------------------------------------------------------------------------------------ the real rows, 40 draws


@pytest.fixture(scope="module")
def real():
    d = params.default_dir()
    if d is None:
        pytest.skip("no retaliation params")
    from pipeline.retal import build_backtest_spec as B
    from pipeline.retal.build_c1_rows import HARVEST as H1
    from pipeline.retal.build_d336_rows import HARVEST as H2
    from pipeline.retal.devparams import context

    t = params.load(d)
    for H in (H1, H2):
        if not H.exists():
            continue
        h = pd.read_csv(H, dtype=str, keep_default_na=False)
        h = h[~h.param_id.isin(t.index)]
        if h.empty:
            continue
        vals = dict(B.check_harvest(h.to_dict("records"), context()))
        add = [
            dict(
                param=r.param_id,
                block=r.block,
                value_low=vals[r.param_id][0],
                value_central=vals[r.param_id][1],
                value_high=vals[r.param_id][2],
                unit=r.unit,
                placeholder="n",
                ledger_id="",
                note=r.note,
            )
            for r in h.itertuples()
        ]
        t = pd.concat([t, pd.DataFrame(add).set_index("param")])
    P = draw(params.headline_table(t), n=40, seed=1)
    sp = params.spec()
    cache: dict = {}

    def run(case, corr="new", method="kint"):
        if (case, corr, method) not in cache:
            cache[(case, corr, method)] = dollar.run(case, P, sp, dollar.Opts(chunk=40, method=method, **dollar.CORRECTIONS[corr]))
        return cache[(case, corr, method)]

    return sp, P, run


CASES = ("TCB", "TAI", "TAI-dc", "C1", "C2")


@pytest.mark.parametrize("case", CASES)
def test_every_cell_run_has_a_product_line_row(real, case):
    sp, P, run = real
    r = run(case)
    assert not [u for u in r.unpriced if "D336 product-line row" in u["what"]]


@pytest.mark.parametrize("case", CASES)
@pytest.mark.parametrize("method", ("kint", "registered"))
def test_d336_never_raises_a_cell(real, case, method):
    sp, P, run = real
    a = dollar.run(case, P, sp, dollar.Opts(chunk=40, method=method, **dict(dollar.CORRECTIONS["new"], capital="current")))
    b = dollar.run(case, P, sp, dollar.Opts(chunk=40, method=method, **dict(dollar.CORRECTIONS["new"], pline="off", capital="current")))
    for k, v in a.industry.items():
        assert np.all(v <= b.industry.get(k, np.zeros_like(v)) * (1 + TOL) + 1e-9), k


@pytest.mark.parametrize("case", ("TAI", "TAI-dc", "C2"))
def test_d337_capital_cells_leave_current_output(real, case):
    sp, P, run = real
    A, Bv, cur = (
        run(case, "new-capital-A"),
        run(case),
        dollar.run(case, P, sp, dollar.Opts(chunk=40, method="kint", **dict(dollar.CORRECTIONS["new"], capital="current"))),
    )
    cells = dollar.capital_cells()
    buyers = {(c, j) for (i, c, j) in cells}
    for k, v in A.industry.items():  # A: the capital cells' buyers lose only what
        if k[3] == "va_direct" and (k[0], k[2]) in buyers:  # their other inputs take, never more than before
            assert np.all(v <= cur.industry.get(k, np.zeros_like(v)) * (1 + TOL) + 1e-9), k
    assert np.all(Bv.headline() >= A.headline() - 1e-9)
    cds = [
        k
        for k in Bv.industry
        if k[3] == "capital_delayed" and k[1].startswith("capital:") and (k[0], k[2]) in buyers and k[1][8:] in {i for (i, _, _) in cells}
    ]
    assert cds and all(np.array_equal(A.industry[k], Bv.industry[k]) for k in cds)  # capital_delayed reported under both


def test_without_d336_and_capital_current_is_the_run_before(real):
    sp, P, run = real
    for case in ("TCB", "TAI-dc"):
        a = dollar.run(case, P, sp, dollar.Opts(chunk=40, method="kint", **dict(dollar.CORRECTIONS["new"], pline="off", capital="current")))
        old_new = {k: v for k, v in dollar.CORRECTIONS["new"].items() if k not in ("pline", "capital")}
        b = dollar.run(case, P, sp, dollar.Opts(chunk=40, method="kint", **old_new))
        assert a.industry.keys() == b.industry.keys() and all(np.array_equal(a.industry[k], b.industry[k]) for k in a.industry)


def test_old_correction_set_unchanged(real):
    sp, P, run = real
    a = run("TCB", "old")
    b = dollar.run("TCB", P, sp, dollar.Opts(chunk=40, method="kint", services="split", named_rule="spill", narrow_rule="renorm"))
    assert all(np.array_equal(a.industry[k], b.industry[k]) for k in b.industry)


def test_gd_into_pharma_is_the_contrast_agents_share(real):
    sp, P, run = real
    a = run("TCB")
    b = run("TCB", "new-without-D336")
    k = ("US", "BEA2017_detail", "325412", "va_direct")
    ratio = np.mean(a.industry[k][:, 0]) / np.mean(b.industry[k][:, 0])
    assert ratio < 0.05  # the line (about 0.0024), not all of pharma
    _ = replace


def test_decomp_cells_path_runs_with_d337_capital_cells():
    """Regression (138a05b): decomp's cells path (Opts.cells) under `new` failed with a KeyError on cell_info for D337's capital
    cells (lose() returns before creating their info). TCB cuts every US input through the entity list, so it reaches US optics ->
    518200, a capital cell."""
    from pipeline.retal import decomp

    if "rc.pline.band.pervasive" not in params.load(params.PARAMS_DIR).index:
        pytest.skip("D336/D337 rows not registered")
    for corr in ("new", "new-capital-A"):
        sp, P, res = decomp.run_case("TCB", "v1", "kint", n=8, correction=corr)
        df = decomp.cell_table("TCB", "v1", "kint", sp, P, res)
        assert len(df) and np.isfinite(df.va_bn_mean).all()
        assert any(k[0] == "US" and k[1] in dollar.EQUIPMENT and k[2] == "518200" for k in res.cell_info)
        total = float(np.mean(res.total("va_direct")[:, len(res.years)]))
        assert np.isclose(df.va_bn_mean.sum(), total, rtol=1e-6)  # the cells add up to the year-1 headline (B's own cells too)
