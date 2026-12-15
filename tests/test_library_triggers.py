"""library.triggers (D-RS-A2-04): the per-draw trigger evaluator and the expansion of an entry's pairings."""

import numpy as np
import pytest

from econ.west_econ import entries as E
from library import load_library
from library.triggers import at_q, expand, fires


@pytest.fixture(scope="module")
def lib():
    return load_library(ctx=E.context())


def test_always_and_event():
    P = {"fold.u": np.array([0.1, 0.5, 0.9, 0.3]), "fold.prob": np.array([0.3, 0.5, 0.95, 0.2]), "fold.q": np.array([2.0, 3, 4, 5])}
    assert fires({"entry": "x", "when": "always"}, P).all()
    np.testing.assert_array_equal(fires({"entry": "x", "when": "p=fold.prob", "u": "fold.u"}, P), [True, False, True, False])  # strict u < p
    np.testing.assert_array_equal(at_q({"entry": "x", "when": "always", "at_q": "fold.q+fold.q"}, P), [4, 6, 8, 10])
    assert at_q({"entry": "x", "when": "always"}, P) is None


def test_literal_p():
    P = {"fold.u": np.zeros(3)}
    assert fires({"entry": "x", "when": "p=1"}, P).all()
    assert not fires({"entry": "x", "when": "p=0"}, P).any()
    with pytest.raises(ValueError):
        fires({"entry": "x", "when": "p=0.4"}, P)  # an event needs its uniform
    np.testing.assert_array_equal(fires({"entry": "x", "when": "p=0.4", "u": "fold.u"}, {"fold.u": np.array([0.39, 0.4])}), [True, False])


def test_missing_row():
    with pytest.raises(KeyError):
        fires({"entry": "x", "when": "p=fold.prob", "u": "fold.u"}, {"fold.u": np.zeros(2)})


def test_neither_pairing(lib):
    f = expand(lib, "rv2_neither_strict_Tc3", n=4)
    assert [x.entry for x in f] == ["rv2_neither_strict_Tc3", "rv2_C0_S4_policed_relabel_ev_Tc3"]
    assert all(x.mask.all() for x in f)
    p = E.plan(lib, "rv2_neither_strict_Tc3")
    assert p == dict(entry="rv2_neither_strict_Tc3", tc="Tc3", terms=[("S2_policed", 0), ("C0_S4_policed_relabel_ev", 1)])
    assert [E.seed_for(s, 1) for s in (1, 2, 3, 4, 5)] == [2, 3, 4, 5, 1]


def test_conditional_chain_and_cycle(lib):
    base = dict(kind="retaliation", label="t", status="stub", sources=["D-RS-A2-04"], hits={})
    extra = {
        "t_a": dict(base, id="t_a", triggers=[{"entry": "t_b", "when": "p=fold.prob", "u": "fold.u"}]),
        "t_b": dict(base, id="t_b", triggers=[{"entry": "retal_tc", "when": "always"}]),
    }
    lib2 = load_library(ctx=E.context(), extra=extra)
    P = {"fold.u": np.array([0.1, 0.9]), "fold.prob": np.array([0.5, 0.5])}
    f = expand(lib2, "t_a", P)
    assert [x.entry for x in f] == ["t_a", "t_b", "retal_tc"]
    np.testing.assert_array_equal(f[2].mask, [True, False])  # fires only where every trigger on its path fired
    extra["t_b"] = dict(base, id="t_b", triggers=[{"entry": "t_a", "when": "always"}])
    with pytest.raises(ValueError, match="cycle"):
        expand(load_library(ctx=E.context(), extra=extra), "t_a", P)


def test_every_v2_entry_plans(lib):
    ids = [i for i in lib.ids(kind="retaliation", status="example") if i.startswith("rv2_")]
    assert len(ids) == 36
    for i in ids:
        p = E.plan(lib, i)
        assert p["tc"] in ("Tc0", "Tc3", "Tcinf") and len(p["terms"]) in (1, 2)


def test_p_outside_unit_interval_refused():
    """D-RS-INT-03 (CHECK_a2): a literal or a row outside [0, 1] is refused, not read as always / never."""
    with pytest.raises(ValueError, match=r"outside \[0, 1\]"):
        fires({"entry": "x", "when": "p=1.5", "u": "fold.u"}, {"fold.u": np.zeros(2)})
    with pytest.raises(ValueError, match=r"outside \[0, 1\]"):
        fires({"entry": "x", "when": "p=fold.prob", "u": "fold.u"}, {"fold.u": np.zeros(2), "fold.prob": np.array([0.5, 1.2])})


def test_diamond_returns_each_entry_once(lib):
    from library import default_context

    """D-RS-INT-03 (CHECK_a2): a -> b -> d and a -> c -> d give d once: mask OR, the earlier at_q where both paths fire."""
    base = dict(kind="retaliation", label="t", status="stub", sources=["D-RS-A2-04"], hits={})
    extra = {
        "t_a": dict(
            base, id="t_a", triggers=[{"entry": "t_b", "when": "p=fold.prob", "u": "fold.u"}, {"entry": "t_c", "when": "p=fold.prob", "u": "takeover.u"}]
        ),
        "t_b": dict(base, id="t_b", triggers=[{"entry": "retal_tc", "when": "always", "at_q": "fold.q"}]),
        "t_c": dict(base, id="t_c", triggers=[{"entry": "retal_tc", "when": "always", "at_q": "fold.cert_extra_q"}]),
    }
    lib2 = load_library(ctx=default_context(), extra=extra)  # takeover.u: a params_resp row (module_rows)
    P = {
        "fold.u": np.array([0.1, 0.9, 0.1, 0.9]),
        "takeover.u": np.array([0.1, 0.1, 0.9, 0.9]),
        "fold.prob": np.full(4, 0.5),
        "fold.q": np.array([2.0, 2, 2, 2]),
        "fold.cert_extra_q": np.array([1.0, 3, 3, 3]),
    }
    f = expand(lib2, "t_a", P)
    assert [x.entry for x in f] == ["t_a", "t_b", "retal_tc", "t_c"]
    d = f[2]
    np.testing.assert_array_equal(d.mask, [True, True, True, False])
    np.testing.assert_array_equal(d.at_q[:3], [1.0, 3.0, 2.0])  # both fire: the earlier; one fires: its own at_q


def test_merged_library_loads_with_one_context():
    """D-RS-INT-03 (CHECK_a1 / CHECK_a2): on the integrated tree the default context knows every block's rows (A1's library/params,
    A2's econ/west_econ/library_rows.csv, E2's params_resp, ...), so the whole library loads with 0 errors."""
    from library import LibraryError, default_context

    try:
        merged = load_library(ctx=default_context())
    except LibraryError as err:  # pragma: no cover - the failure message lists every error
        pytest.fail(f"{len(err.errors)} errors: {err.errors[:10]}")
    kinds = {k: len(merged.ids(kind=k)) for k in ("policy", "retaliation", "response")}
    assert all(v > 0 for v in kinds.values()), kinds
