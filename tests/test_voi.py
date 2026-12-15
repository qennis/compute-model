"""Decision-based EVPPI (phase 7, D.1; pipeline.validation.voi) on synthetic draws whose answer is known."""

import numpy as np
import pandas as pd

from pipeline.validation.voi import compound, evpi, evppi_claim, evppi_policy, kind


def _draws(n: int = 1000) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.default_rng(7)
    x1, x2 = rng.uniform(0, 1, n), rng.uniform(0, 1, n)  # x1 drives the outcome; x2 is noise
    y = 10 * x1 + rng.normal(0, 1, n) - 2
    return x1, x2, y


def test_a_parameter_that_settles_the_decision_is_worth_learning_and_noise_is_not():
    x1, x2, y = _draws()
    claim = dict(kind="claim", months=3, fa=9, ma=1)  # P(y > 3) is about 0.5: withhold now, at an expected loss of 0.5
    e = evpi(claim, y)
    v1, v2 = evppi_claim(x1, y > 3, 9, 1), evppi_claim(x2, y > 3, 9, 1)
    assert 0.5 * e < v1 <= e + 1e-9 and v2 < 0.05 * e  # analytically EVPPI(x1) = 0.33 of an EVPI of 0.51
    pol = dict(kind="policy", c=0)
    assert 0.5 * evpi(pol, y) < evppi_policy(x1, y, 0) <= evpi(pol, y) + 1e-9 and evppi_policy(x2, y, 0) < 0.2 * evpi(pol, y)


def test_a_parameter_that_cannot_change_the_call_is_worth_nothing_however_much_it_moves_the_outcome():
    x1, _, y = _draws()
    # P(y > 8 | x1) stays below 0.9 for every x1 (at most about 0.84), so the claim is withheld whatever x1 turns out to be
    assert evppi_claim(x1, y > 8, 9, 1) < 0.05 * evpi(dict(kind="claim", months=8, fa=9, ma=1), y)


def test_compound_decisions_add_losses_before_taking_the_share():
    R = pd.DataFrame(dict(param=["a", "a", "a"], decision=["c1", "c2", "p1"], evppi=[0.4, 0.0, 2.0], evpi=[0.5, 0.5, 4.0], share_of_evpi=[0.8, 0.0, 0.5]))
    decs = [dict(name="c1", kind="claim"), dict(name="c2", kind="claim"), dict(name="p1", kind="policy")]
    C = compound(R, decs, {"c1": 0.5, "c2": 0.5, "p1": 4.0}, "evppi").set_index("compound")
    assert C.loc["claims", "share"] == 0.4 and C.loc["policy", "share"] == 0.5


def test_the_samplers_machinery_and_event_draws_are_not_learnable():
    assert kind("sample.china_soften.factor") == "structural" and kind("fold.u") == "aleatory" and kind("conv.rho") == "learnable"


# ---- phase 8, Q96: the value of a copula group's member with the group's common factor held fixed (conditional EVPPI) ----------


def _copula(n: int = 2000, seed: int = 11):
    """Two members of a one-factor Gaussian copula (model.core.couple): a drives the outcome, b does not; both track the factor."""
    from model.core import couple

    rng = np.random.default_rng(seed)
    factor, corr = rng.uniform(0, 1, n), rng.uniform(0.3, 0.9, n)
    a, b = couple(rng.uniform(0, 1, n), 1, factor, corr), couple(rng.uniform(0, 1, n), 1, factor, corr)
    y = 10 * a + rng.normal(0, 1, n) - 5
    return factor, corr, a, b, y


def test_a_member_that_moves_the_outcome_only_through_the_factor_is_worth_nothing_once_the_factor_is_known():
    from pipeline.validation.voi import conditional_value, shared_component, value

    factor, corr, a, b, y = _copula()
    Z = shared_component(factor, corr)
    for d in (dict(kind="policy", c=0.0), dict(kind="claim", months=-3.5, fa=9, ma=1)):  # P(claim) about 0.85: b can move the call
        e = evpi(d, y)
        vz = min(value(d, Z, y), e)
        assert value(d, b, y) > 0.1 * e  # on its own, b carries the factor's signal
        assert conditional_value(d, b, Z, y, vz, e) < 0.03 * e  # given the factor, nothing
        assert conditional_value(d, a, Z, y, vz, e) > 0.2 * e  # a still settles much of the decision


def test_the_conditional_value_is_bounded_by_zero_and_by_what_the_factor_leaves():
    from pipeline.validation.voi import conditional_value, shared_component, value

    factor, corr, a, b, y = _copula(seed=3)
    Z = shared_component(factor, corr)
    d = dict(kind="policy", c=0.0)
    e = evpi(d, y)
    vz = min(value(d, Z, y), e)
    for x in (a, b, np.random.default_rng(0).permutation(a)):
        v = conditional_value(d, x, Z, y, vz, e)
        assert 0.0 <= v <= e - vz + 1e-12


def test_with_a_factor_unrelated_to_the_outcome_the_conditional_value_is_the_own_value():
    from pipeline.validation.voi import conditional_value, shared_component, value

    x1, _, y = _draws(2000)
    rng = np.random.default_rng(5)
    Z = shared_component(rng.uniform(0, 1, len(y)), rng.uniform(0, 1, len(y)))
    d = dict(kind="policy", c=0.0)
    e = evpi(d, y)
    vz = min(value(d, Z, y), e)
    assert abs(conditional_value(d, x1, Z, y, vz, e) - value(d, x1, y)) < 0.05 * e


def test_the_shared_component_is_what_the_copula_gives_every_member():
    from scipy.stats import norm

    from model.core import couple
    from pipeline.validation.voi import shared_component

    f, c = np.array([0.1, 0.5, 0.9]), np.array([0.25, 0.5, 1.0])
    s = shared_component(f, c)
    assert s.shape == (3, 2) and np.allclose(s[:, 1], c)
    # with corr 1 a member sits at the factor's quantile: the shared column is then the member's normal score
    assert np.isclose(s[2, 0], norm.ppf(couple(np.array([0.3]), 1, f[2:], c[2:]))[0])


def test_the_plan_holds_the_china_soften_and_west_adjust_factors_fixed_and_no_group_reproduces_the_phase7_measure():
    from pipeline.validation.voi import conditional, decisions, setup_conditional

    assert decisions()["conditional_on_factor"] == ["china_soften", "west_adjust", "ally", "fold"]  # west_adjust: FIX-047 (D201); ally, fold: D-HC-14 (D211)
    assert setup_conditional(pd.DataFrame(), {}, [], {}, [], {}, {}) == {}
    R, C, S = conditional(pd.DataFrame(), {}, [], {}, {})
    assert R.empty and C.empty and S.empty


def test_the_group_noise_floor_permutation_does_not_depend_on_the_hash_seed():
    """FIX-033: the permutation behind a group's floor was seeded with hash(name), which changes with PYTHONHASHSEED."""
    import os
    import subprocess
    import sys

    code = "from pipeline.validation.voi import _perm_rng; print(_perm_rng('block: reallocation').permutation(10).tolist())"
    out = {subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env={**os.environ, "PYTHONHASHSEED": s}).stdout for s in ("1", "2")}
    assert len(out) == 1 and out != {""}
