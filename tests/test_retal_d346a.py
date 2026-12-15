"""D346a (S6/anchor_d346a/PLAN.md, hashed first): the dollar step's trace quantity `not_delivered`, the share of an input's normal use
actually not delivered by draw and week: the whole shortfall under an all-buyer cut; the scoped buyers' rationed use (min(n, U) x M)
under a scoped cut; stacked layers combined as 1 - prod (1 - d). Trace only: the outputs are identical with and without it."""

from dataclasses import replace

import numpy as np

from pipeline.retal import dollar, params
from pipeline.retal.draws import central
from tests.test_retal_corrections import TWO_USERS, _tab, _toy_cases


def _stacked(sp, stack):
    c = dict(sp.cases)
    c["extra_cases"] = dict(c.get("extra_cases", {}), S=dict(countries=["US"], stack=list(stack)))
    return replace(sp, cases=c)


def test_not_delivered_all_buyer_scoped_and_stacked():
    sp = _stacked(_toy_cases(params.spec(), scoped=True), ["H", "Hdc"])
    P = central(_tab(TWO_USERS))
    key = ("gallium", "US", "not_delivered")
    h = dollar.run("H", P, sp, dollar.Opts(trace=True))
    assert np.array_equal(h.trace[key], h.trace[("gallium", "US", "shortfall")])  # all buyers: the whole use is short
    dc = dollar.run("Hdc", P, sp, dollar.Opts(trace=True))
    # the scoped use n = 0.2 sits in 334413's 0.5 (w = 0.4): 0.5 x 0.4 x M = 0.2 x M
    assert np.allclose(dc.trace[key], 0.2 * dc.trace[("gallium", "US", "shortfall")], rtol=1e-6)
    st = dollar.run("S", P, sp, dollar.Opts(trace=True))
    a, b = h.trace[key], dc.trace[key]
    assert np.allclose(st.trace[key], 1 - (1 - a) * (1 - b), rtol=1e-6)


def test_the_trace_changes_no_output():
    sp = _stacked(_toy_cases(params.spec(), scoped=True), ["H", "Hdc"])
    P = central(_tab(TWO_USERS))
    for case in ("H", "Hdc", "S"):
        a, b = dollar.run(case, P, sp), dollar.run(case, P, sp, dollar.Opts(trace=True))
        assert a.industry.keys() == b.industry.keys() and all(np.array_equal(a.industry[k], b.industry[k]) for k in a.industry)
