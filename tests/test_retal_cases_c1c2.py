"""The headline pair, D331 (case 1, C1: TCB + Ann. 61 art. 4, + TW) and D332 (case 2, C2: C1 stacked with TAI-dc; the switch
variant), filed at 5f9a7a4, their bars as set before any run (S6_CORRECTIONS_PREREG.md): the stacking rule on a toy split; C1 >= TCB
in every cell and draw on TCB's four countries; C1 without art. 4 and without TW equals TCB byte for byte; art. 4's step >= 0 and 0
outside its buyers; C2 >= C1 per cell and draw; C2 <= C1 + TAI-dc per industry and draw; non-AI buyers lose nothing beyond C1;
C2 - C1 >= 0 per draw; the switch: every non-AI buyer loses 0. The real-row bars run on 40 draws; until
S6/harvest_c1.csv is registered its rows are read from the harvest (the derivations evaluated as register_new does)."""

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from pipeline.retal import dollar, params
from pipeline.retal.draws import central, draw
from tests.test_retal_corrections import TWO_USERS, _tab, _toy_cases

TOL = 1e-6
FOUR = ("US", "JP", "NL", "KR")


# ------------------------------------------------------------------------------------------------------------ the stacking rule (toy)


def _stacked(sp, stack):
    c = dict(sp.cases)
    c["extra_cases"] = dict(c.get("extra_cases", {}), S=dict(countries=["US"], stack=list(stack)))
    return replace(sp, cases=c)


def test_stack_is_one_minus_the_product_per_cell():
    """Layer H (all buyers): m = 0.5 from week 8, both users lose k x 0.5 = 0.25. Layer Hdc (scoped, n 0.2 of 334413's 0.5): 334413
    loses 0.5 x 0.4 x 0.5 = 0.1, on its own stock-out (the same 8 weeks here). Stacked: 334413 1 - 0.75 x 0.9 = 0.325, 336111 0.25."""
    sp = _stacked(_toy_cases(params.spec(), scoped=True), ["H", "Hdc"])
    P = central(_tab(TWO_USERS))
    s = dollar.run("S", P, sp)
    weeks = np.array([44, 52, 52, 52, 44, 96, 200, 304], dtype=float)
    go = lambda j: s.industry[("US", "BEA2017_detail", j, "go")][0]  # noqa: E731
    assert np.allclose(go("334413"), weeks * 1000 * 0.325 * 1.5 / 1000, rtol=1e-6)
    assert np.allclose(go("336111"), weeks * 1000 * 0.25 * 1.5 / 1000, rtol=1e-6)
    h, dc = dollar.run("H", P, sp), dollar.run("Hdc", P, sp)
    for k, v in s.industry.items():  # max(layer) <= stacked <= sum of layers
        a, b = h.industry.get(k, 0 * v), dc.industry.get(k, 0 * v)
        assert np.all(v >= np.maximum(a, b) - 1e-9) and np.all(v <= a + b + 1e-9), k
    assert dollar.layers(sp, "S") == [("H", sp.cases["cases"]["H"]), ("Hdc", sp.cases["extra_cases"]["Hdc"])]


def test_a_stack_of_one_layer_is_that_case_byte_for_byte():
    sp = _stacked(_toy_cases(params.spec(), scoped=True), ["H"])
    P = central(_tab(TWO_USERS))
    a, b = dollar.run("S", P, sp), dollar.run("H", P, sp)
    assert a.industry.keys() == b.industry.keys() and all(np.array_equal(a.industry[k], b.industry[k]) for k in a.industry)


def test_a_zero_scoped_layer_leaves_the_base_exactly():
    sp = _stacked(_toy_cases(params.spec(), scoped=True), ["H", "Hdc"])
    P = central(_tab(dict(TWO_USERS, **{"rc.dc.share.gallium.us": 0.0})))
    a, b = dollar.run("S", P, sp), dollar.run("H", P, sp)
    assert all(np.array_equal(a.industry[k], b.industry[k]) for k in b.industry)


def test_stack_helper_is_exact_at_zero():
    a = np.array([[0.3, 0.123456789]], dtype=np.float32)
    z = np.zeros_like(a)
    assert np.array_equal(dollar._stack(a, z), a) and np.array_equal(dollar._stack(z, a), a)
    assert np.allclose(dollar._stack(a, a), 1 - (1 - a) ** 2)


def test_add_countries_extends_only_the_named_instruments():
    sp = params.spec()
    cs = dollar.case_def(sp, "C1-base")
    assert cs["instruments"] == dollar.case_def(sp, "TCB")["instruments"] and cs["cascade"] == "rc.depth.tcb.ann61"
    assert set(cs["add_countries"]) == {"ann18", "ann55", "ann56", "ann57", "ann58", "nexperia"}
    assert all(v == ["TW"] for v in cs["add_countries"].values())


def test_cases_as_filed():
    sp = params.spec()
    c1, c2 = dollar.case_def(sp, "C1"), dollar.case_def(sp, "C2")
    assert c1["stack"] == ["C1-base", "C1-art4"] and c2["stack"] == ["C1-base", "C1-art4", "TAI-dc"]
    art4 = sp.cases["instruments"]["art4"]
    assert art4["depth_row"] == "rc.depth.c1.art4" and set(art4["inputs"]) == set(sp.cases["cascade_inputs_tcb"])
    assert dollar.case_def(sp, "C1-art4")["scoped"] == "art4"
    assert dollar.scope_sets("art4") == {"BEA2017_detail": {"334413", "333242"}, "JP2020_basic": {"321101", "321102", "301701"}, "ICIO2023": {"C26", "C28"}}
    sw = dollar.case_def(sp, "switch")
    assert sw["scoped"] == "dc" and [sp.cases["instruments"][x]["depth_row"] for x in sw["instruments"]] == ["rc.depth.tai.loc", "rc.depth.tai.own"]
    union = set(sp.cases["tai_inputs"]) | {
        i for x in ("ann18", "ann57", "ann58", "ann46_us", "graphite_review", "nexperia") for i in sp.cases["instruments"][x]["inputs"]
    }
    assert set(dollar._inputs(sp, None, "switch")) == union  # C1's inputs (the entity list is named firms) and TAI's


# ------------------------------------------------------------------------------------------------------------ the real rows, 40 draws


@pytest.fixture(scope="module")
def real():
    d = params.default_dir()
    if d is None:
        pytest.skip("no retaliation params")
    from pipeline.retal import build_backtest_spec as B
    from pipeline.retal.build_c1_rows import HARVEST
    from pipeline.retal.devparams import context

    t = params.load(d)
    if "rc.depth.c1.art4" not in t.index:
        if not HARVEST.exists():
            pytest.skip("rc.depth.c1.art4 not registered and S6/harvest_c1.csv not built")
        h = pd.read_csv(HARVEST, dtype=str, keep_default_na=False)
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
            if r.param_id not in t.index
        ]
        t = pd.concat([t, pd.DataFrame(add).set_index("param")])
    sp = params.spec()
    P = draw(params.headline_table(t), n=40, seed=1)
    cache: dict = {}

    def run(case, method="kint", spec=None):
        key = (case, method, id(spec))
        if key not in cache:
            cache[key] = dollar.run(case, P, spec or sp, dollar.Opts(chunk=40, method=method, **dollar.CORRECTIONS["new"]))
        return cache[key]

    return sp, P, run


def _lines(res):
    out = dict(res.industry)
    out.update({("tool",) + k: v for k, v in res.toolmakers.items()})
    return out


METHODS = ("kint", "registered")


@pytest.mark.parametrize("method", METHODS)
def test_d331_c1_at_least_tcb_in_every_cell_and_draw(real, method):
    sp, P, run = real
    tcb, c1 = _lines(run("TCB", method)), _lines(run("C1", method))
    for k, v in tcb.items():
        if k[0] in FOUR or k[0] == "tool":
            assert k in c1 and np.all(c1[k] >= v * (1 - TOL) - 1e-9), k
    assert any(k[0] == "TW" and np.any(v > 0) for k, v in c1.items())  # TW is cut (ann18, ann55-58, nexperia)


def test_d331_c1_without_art4_and_without_tw_is_tcb_byte_for_byte(real):
    sp, P, run = real
    c = dict(sp.cases)
    ex = dict(c["extra_cases"])
    ex["C1-base"] = dict(ex["C1-base"], countries=list(FOUR))
    ex["C1"] = dict(ex["C1"], countries=list(FOUR), stack=["C1-base"])
    sp2 = replace(sp, cases=dict(c, extra_cases=ex))
    for method in METHODS:
        a = dollar.run("C1", P, sp2, dollar.Opts(chunk=40, method=method, **dollar.CORRECTIONS["new"]))
        b = run("TCB", method)
        la, lb = _lines(a), _lines(b)
        assert la.keys() == lb.keys() and all(np.array_equal(la[k], lb[k]) for k in lb), method
        assert np.array_equal(a.knockon if a.knockon is not None else 0, b.knockon if b.knockon is not None else 0)
        assert a.read == b.read


@pytest.mark.parametrize("method", METHODS)
def test_d331_art4_step_non_negative_and_zero_outside_its_buyers(real, method):
    sp, P, run = real
    c1, base = run("C1", method), run("C1-base", method)
    art4 = dollar.scope_sets("art4")
    gained = False
    for k, v in c1.industry.items():
        c, tbl, j, line = k
        b = base.industry.get(k, np.zeros_like(v))
        assert np.all(v >= b * (1 - TOL) - 1e-9), k
        if j not in art4.get(tbl, set()):
            assert np.array_equal(v, b), k  # outside the art. 4 buyers: exactly C1-base
        elif np.any(v > b):
            gained = True
    assert gained  # the step is not vacuous
    assert np.all(c1.headline() - base.headline() >= -1e-9)
    assert _lines(c1).keys() >= _lines(base).keys()
    assert all(np.array_equal(v, base.toolmakers[k]) for k, v in c1.toolmakers.items())


@pytest.mark.parametrize("method", METHODS)
def test_d332_c2_between_c1_and_c1_plus_tai_dc(real, method):
    sp, P, run = real
    c1, c2, dc = run("C1", method), run("C2", method), run("TAI-dc", method)
    for k, v in c2.industry.items():
        a, b = c1.industry.get(k, np.zeros_like(v)), dc.industry.get(k, np.zeros_like(v))
        assert np.all(v >= a * (1 - TOL) - 1e-9), k  # C2 >= C1 per cell and draw
        if k[3] == "va_direct":
            assert np.all(v <= (a + b) * (1 + TOL) + 1e-9), k  # C2 <= C1 + TAI-dc per industry and draw
    assert np.all(c2.headline() - c1.headline() >= -1e-9)  # C2 - C1 >= 0 per draw
    assert np.all(c2.headline() <= (c1.headline() + dc.headline()) * (1 + TOL) + 1e-9)


@pytest.mark.parametrize("method", METHODS)
def test_d332_non_ai_buyers_lose_nothing_beyond_c1(real, method):
    """Industries outside the AI/DC set, and capital-goods sectors outside the named sectors: C2 equals C1 exactly. The toolmakers'
    firm lines and the tool knock-on (capital:tool) follow the tool-parts missing rate (RC4, as under TAI-dc) and are reported apart."""
    sp, P, run = real
    c1, c2 = run("C1", method), run("C2", method)
    dcset = dollar.scope_sets("dc")
    capset = {s for v in sp.cases["named_capital_sectors"].values() for s in v}
    for k, v in c2.industry.items():
        c, tbl, j, line = k
        if tbl[8:] in dollar.EQUIPMENT:  # D337's capital cells: the buyer is an industry of its country's table
            outside = j not in dcset.get(params.table_of(c), set())
        else:
            outside = (j not in capset) if tbl.startswith("capital:") else (j not in dcset.get(tbl, set()))
        if outside and tbl != "capital:tool":
            assert np.array_equal(v, c1.industry.get(k, np.zeros_like(v))), k


@pytest.mark.parametrize("method", METHODS)
def test_d332_switch_every_non_ai_buyer_loses_zero(real, method):
    sp, P, run = real
    sw, c1 = run("switch", method), run("C1", method)
    dcset = dollar.scope_sets("dc")
    capset = {s for v in sp.cases["named_capital_sectors"].values() for s in v}
    for k, v in sw.industry.items():
        c, tbl, j, line = k
        if tbl[8:] in dollar.EQUIPMENT:  # D337's capital cells: the buyer is an industry of its country's table
            outside = j not in dcset.get(params.table_of(c), set())
        else:
            outside = (j not in capset) if tbl.startswith("capital:") else (j not in dcset.get(tbl, set()))
        if outside and tbl != "capital:tool":
            assert not np.any(v > 0), k
            assert np.all(v <= c1.industry.get(k, np.zeros_like(v)) + 1e-12), k  # so below case 1's in every draw
    assert np.any(sw.headline() > 0)


def test_new_cases_leave_the_registered_outputs_unchanged(real):
    """Adding C1, C2 and the switch to a run changes no other case's rows; dollar_steps.csv is written only with C1 or C2."""
    d = params.default_dir()
    a, _, _ = dollar.compute(d, 8, 1, ["TCB-72"], chunk=8, methods=("kint",), version="v1", corrections=("new",))
    assert "dollar_steps.csv" not in a
    b, _, _ = dollar.compute(d, 8, 1, ["TCB-72", "switch"], chunk=8, methods=("kint",), version="v1", corrections=("new",))
    strip = lambda rows: [r.split(",", 2)[2] for r in rows]  # noqa: E731 - drop the stamp (it names the case list)
    ra = a["dollar_by_country.csv"].splitlines()
    rb = [ln for ln in b["dollar_by_country.csv"].splitlines() if ",switch," not in ln]
    assert strip(ra) == strip(rb)


def test_steps_table_differences_per_draw():
    rows = [
        ("C1", "US", "va_direct", 1, "in_year", np.array([3.0, 5.0]), "kint", "new"),
        ("C1-base", "US", "va_direct", 1, "in_year", np.array([1.0, 1.0]), "kint", "new"),
        ("C1", "TW", "va_direct", 1, "in_year", np.array([2.0, 2.0]), "kint", "new"),
    ]
    txt = dollar._steps(rows, 2, ["retal_id", "param_version", "method"], [], ["r", "p"], None, params.spec())
    df = pd.read_csv(pd.io.common.StringIO(txt))
    art4 = df[df.step.str.startswith("Ann. 61")].set_index("country")
    assert art4.loc["US", "mean"] == 3.0 and art4.loc["TW", "mean"] == 2.0 and art4.loc["all", "mean"] == 5.0
    assert art4.loc["all but TW", "mean"] == 3.0
    assert not df.step.str.startswith("targeted").any()  # C2 not run: no C2 step
