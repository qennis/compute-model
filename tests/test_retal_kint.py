"""kint (pre-registered before any replay): f_j = 1 - prod_i (1 - e_ij x min(1, k_i x sh_ij)).

The exposure table is a hashed spec file; e lies in [0, 1]; kint with e = 1 everywhere is the registered method byte for byte; kint
never exceeds the registered loss, draw by draw; and a hand case."""

import csv
import io

import numpy as np
import pytest

from pipeline.retal import dollar, params
from pipeline.retal.dollar import Exposure, Opts
from pipeline.retal.draws import central, draw
from tests.test_retal_invariants import HAND, _spec, _table

STAMP = dict(retal_id="rt-test", param_version="x")


@pytest.fixture(scope="module")
def P():
    d = params.default_dir()
    if d is None:
        pytest.skip("no retaliation params: neither params_retal/ nor $MATCH_RETAL_PARAMS")
    t = params.headline_table(params.load(d))
    if "rc.kint.tau" not in t.index:
        pytest.skip("rc.kint.tau is not in the params yet")
    return draw(t, n=200, seed=1)


def test_exposure_table_is_hashed_and_in_unit_range():
    h = params.check_spec()
    assert "kint_exposure.csv" in h
    rows = list(csv.DictReader(io.StringIO((params.SPEC / "kint_exposure.csv").read_text())))
    assert rows
    e = np.array([float(r["e"]) for r in rows])
    assert np.all((e >= 0) & (e <= 1))
    assert {r["tau_end"] for r in rows} == {"low", "central", "high"}
    by = {}
    for r in rows:
        by.setdefault((r["input"], r["country"], r["industry"]), {})[r["tau_end"]] = float(r["e"])
    for k, v in by.items():  # a higher threshold never raises exposure
        assert v["low"] >= v["central"] >= v["high"], k
    assert all(r["rule"] == "b" for r in rows if r["input"] in ("gallium", "magnet", "re_dy"))


def test_end_index():
    assert list(Exposure.end_index(np.array([0.0001, 0.0005, 0.001, 0.005, 0.01]))) == [0, 0, 1, 1, 2]


def _strip_method(files):
    out = {}
    for name, text in files.items():
        if name.endswith(".csv"):
            out[name] = [r[:2] + r[3:] for r in csv.reader(io.StringIO(text))]
    return out


@pytest.mark.parametrize("case", ["TCB", "TAI", "TAI-n"])
def test_kint_with_e_one_is_the_registered_method(P, case):
    sp = params.spec()
    reg = dollar.run(case, P, sp, Opts())
    one = dollar.run(case, P, sp, Opts(method="kint", exposure=Exposure.ones()))
    assert reg.industry.keys() == one.industry.keys()
    for k in reg.industry:
        assert np.array_equal(reg.industry[k], one.industry[k]), k
    a = dollar.tables([reg], sp, STAMP)
    b = dollar.tables([one], sp, STAMP)
    assert _strip_method(a) == _strip_method(b)


@pytest.mark.parametrize("case", ["TCB", "TAI", "TAI-n"])
def test_kint_never_exceeds_registered(P, case):
    sp = params.spec()
    reg = dollar.run(case, P, sp, Opts())
    kin = dollar.run(case, P, sp, Opts(method="kint"))
    assert "rc.kint.tau" in kin.read
    for k, v in reg.industry.items():
        assert np.all(kin.industry[k] <= v * (1 + 1e-6) + 1e-12), k
    assert np.all(kin.headline() <= reg.headline() * (1 + 1e-6) + 1e-12)


def test_kint_hand_case():
    """The registered hand case (loss 0.25 of output a week from week 8) with e = 0.25 | 0.5 | 1 at tau's ends: at tau 0.001 the
    central end, e = 0.5, so the loss is 0.5 x 0.25; at tau 0.0002 the low end, e = 0.25."""
    sp = params.spec()
    S = _spec(sp, ["gallium"])
    E = Exposure({("gallium", "US", "334413"): np.array([0.25, 0.5, 1.0], dtype=np.float32)})
    k = ("US", "BEA2017_detail", "334413", "go")
    go = np.concatenate([np.array([44, 52, 52, 52]) * 250.0, np.array([44, 96, 200, 304]) * 250.0]) * 1.5 / 1000
    for tau, e in ((0.001, 0.5), (0.0002, 0.25), (0.01, 1.0)):
        res = dollar.run("H", central(_table(dict(HAND, **{"rc.kint.tau": tau}))), S, Opts(method="kint", exposure=E))
        assert np.allclose(res.industry[k][0], e * go, rtol=1e-9, atol=0), tau
