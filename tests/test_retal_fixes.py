"""Pre-freeze checks of the dollar step on the methods-recompute findings (items 1, 2 and 5), on synthetic rows:
the rows no case reads are not drawn (item 5); the capital good turbine's shortfall is the turbine makers' own output loss (item 2,
the rule spec/inputs.csv states); and (item 1, decided: option (a), deviation D317) an input with no rc.named
row is out of a named case's scope: TAI-n does not cut it, and its line reads "not cut under TAI-n" (before the decision: "not
computed"; the test below was changed to the decided rule deliberately, not weakened)."""

import fnmatch
from dataclasses import replace

import numpy as np
import pytest

from pipeline.retal import dollar, params
from pipeline.retal.draws import central, draw
from tests.test_retal_invariants import HAND, _spec, _table


def test_rows_no_case_reads_are_not_drawn():
    assert set(params.NOT_DRAWN) == {"rc.depth.tcb.ann55", "rc.depth.tcb.ann56", "rc.stockpile.us"}
    pats = list(params.spec().unread.pattern)
    for r in params.NOT_DRAWN:
        assert any(fnmatch.fnmatchcase(r, p) for p in pats), r  # each is listed as unread, with its reason
    sp = params.spec()
    assert sp.cases["instruments"]["ann55"]["inputs"] == [] and sp.cases["instruments"]["ann56"]["inputs"] == []
    d = params.default_dir()
    if d is None:
        pytest.skip("no retaliation params")
    t = params.load(d)
    head = params.headline_table(t)
    assert all(r in t.index and r not in head.index for r in params.NOT_DRAWN)
    A = draw(t[~t.note.str.startswith(params.SENS)], n=50, seed=1)
    B = draw(head, n=50, seed=1)
    assert all(np.array_equal(A[k], B[k]) for k in B.names)  # the other rows' draws do not move


TURB = {
    "rc.depth.x": 1.0,
    "rc.share.turbine_parts.us": 0.5,
    "rc.stock.turbine_parts.us": 4.0,
    "rc.reroute.turbine_parts.us": 0.0,
    "rc.clock.reroute_q.turbine_parts": 1.0,
    "rc.clock.sub_full_q.turbine_parts": 1000.0,
    "rc.clock.sub_delay.turbine_parts": 0.5,
    "rc.k.turbine_parts": 0.5,
    "rc.enduse.turbine_parts.us.io_333611": 1.0,
    "rc.go.us.333611": 52000.0,
    "rc.vago.us.333611": 0.25,
    "rc.price.va_defl.us": 1.25,
    "rc.price.go_defl.us": 1.5,
    "rc.capg_level.turbine.us": 52000.0,
    "rc.capg.turbine.us.s1": 1.0,
}


def test_turbine_capital_shortfall_is_the_turbine_makers_output_loss():
    """spec/inputs.csv (hashed before pricing): the capital good turbine has no supply rows of its own; 'its shortfall share is min(1; k x
    shortfall) of turbine_parts' -- the turbine makers' own output loss, so the turbines not delivered equal the turbines not made.
    No second k is applied to the capital good (D-HC-72). Hand values: parts short 0.5 a week from week 8; k 0.5 -> 0.25 of output."""
    sp = params.spec()
    res = dollar.run("H", central(_table(TURB)), _spec(sp, ["turbine_parts"]))
    makers = res.industry[("US", "BEA2017_detail", "333611", "go")][0] / 1.5  # table currency, bn
    cap = res.industry[("US", "capital:turbine", "s1", "capital_delayed")][0] / 1.5
    assert np.allclose(makers, cap, rtol=1e-6)  # same share of the same-sized flow
    assert cap[0] == pytest.approx(44 * 0.25 * 1000 / 1000, rel=1e-6)  # 44 weeks x 0.25 x 1,000 a week, in bn
    k1 = dollar.run("H", central(_table(dict(TURB, **{"rc.k.turbine_parts": 1.0}))), _spec(sp, ["turbine_parts"]))
    assert k1.industry[("US", "capital:turbine", "s1", "capital_delayed")][0][0] == pytest.approx(2 * cap[0] * 1.5, rel=1e-6)


def test_input_without_named_row_is_not_cut_under_a_named_case():
    """D317: no rc.named row -> out of the named case's scope, not cut, its line labelled so; with the row
    the input is priced. (Renamed from test_input_without_named_row_is_not_computed_under_a_named_case, the rule before.)"""
    sp = params.spec()
    S = _spec(sp, ["gallium"])
    c = dict(S.cases)
    c["cases"] = {"Hn": dict(countries=["US"], instruments=["x"], cascade=0, named="n")}
    c["named_industries"] = {"n": {"BEA2017_detail": ["334413"]}}
    S = replace(S, cases=c)
    res = dollar.run("Hn", central(_table(HAND)), S)
    assert not res.industry
    assert any(
        u["input"] == "gallium" and u["what"].startswith("not cut under Hn: out of the case's scope") and "no rc.named.n row" in u["what"] for u in res.unpriced
    )
    assert not any("not computed" in u["what"] for u in res.unpriced if u["input"] == "gallium")
    res2 = dollar.run("Hn", central(_table(dict(HAND, **{"rc.named.n.gallium.us": 1.0}))), S)
    assert res2.industry
