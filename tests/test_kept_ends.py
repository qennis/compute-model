"""computed()'s kept_ends (D-RS-RRTRIAGE-06, -08; FB-RR-01, FB-RRN-01): a kept widen-only end is declared as a judgement end
with its prior end, its reason and the registered range-rule source of its row and end (KEPT_END_SOURCES), never a formula end, never
narrower than its prior, and must bracket the computed central; the allow-listed quotients' formulas still divide
at every end (tests/test_units.py, integration's assertion unchanged), so a typed central cannot pass as a computed quotient."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from pipeline.derivations import methods
from pipeline.derivations.methods import Context, computed

ROOT = Path(__file__).resolve().parents[1]
WHY = "the kept widen-only end of the prior range (test)"


def _wf6_args():
    d = pd.read_csv(ROOT / "evidence/tables/derivations.csv", dtype=str, keep_default_na=False).set_index("param_id")
    return d.loc["west.wf6.china_share", "evidence_ids"].split(";"), json.loads(d.loc["west.wf6.china_share", "args"])


@pytest.fixture(scope="module")
def ctx():
    E = pd.read_csv(ROOT / "evidence/tables/evidence.csv", dtype=str, keep_default_na=False)
    return Context(evidence={r.evidence_id: dict(fields=json.loads(r.legacy_fields), grade=r.grade) for r in E.itertuples()})


def test_wf6_row_uses_kept_ends_and_a_dividing_formula(ctx):
    ids, a = _wf6_args()
    assert set(a["kept_ends"]) == {"low", "high"} and set(a["formula"]) == {"central"}
    assert all("/" in f for f in a["formula"].values())
    assert computed(ctx, ids, a) == (a["value_low"], a["value_central"], a["value_high"])


def _narrow(a, lo, hi):
    """FB-RRN-01's mutant: both kept ends narrowed (the params' values moved with them, so only the prior check can refuse)."""
    a["kept_ends"]["low"][0], a["kept_ends"]["high"][0] = lo, hi
    a["value_low"], a["value_high"] = f"{lo:g}", f"{hi:g}"


def _high(a, hi):
    a["kept_ends"]["high"][0] = hi
    a["value_high"] = f"{hi:g}"


@pytest.mark.parametrize(
    "mutate, msg",
    [
        (lambda a: a["kept_ends"]["low"].__setitem__(2, "short"), "reason"),
        (lambda a: a["kept_ends"]["low"].__setitem__(3, "D-NOT-REGISTERED-999"), "not registered"),
        (lambda a: a["formula"].__setitem__("low", "jj / w"), "also a formula end"),
        (lambda a: a["kept_ends"]["high"].__setitem__(0, 0.01), "narrows|bracket"),
        (lambda a: a["kept_ends"]["low"].__setitem__(0, 0.5), "narrows|bracket"),
        (lambda a: a["kept_ends"].__setitem__("central", [0.1, 0.6, WHY, "D-RS-RRTRIAGE-01b"]), "not low or high"),
        # FB-RRN-01's mutants (D-RS-RRTRIAGE-08)
        (lambda a: _narrow(a, 0.09, 0.11), "narrows"),  # both ends narrowed, bracketing the central
        (lambda a: _high(a, 0.3), "narrows"),  # a high of 0.3 under a prior of 0.9
        (lambda a: (a["kept_ends"]["low"].__setitem__(0, 0.09), a.__setitem__("value_low", "0.09")), "narrows"),  # the low alone
        (lambda a: a["kept_ends"]["high"].__setitem__(3, "D340"), "not the registered range-rule source"),  # an unrelated registered id
        (lambda a: a["kept_ends"]["low"].__setitem__(3, "D340"), "not the registered range-rule source"),
        (lambda a: a["kept_ends"]["high"].__setitem__(1, 0.3), "not the registered prior"),  # a prior lowered to let 0.3 through
        (lambda a: a.__setitem__("row", "nonfab.rented.reach"), "no registered range-rule source"),  # a row not in the registry
        (lambda a: a.pop("row"), "no registered range-rule source"),
    ],
)
def test_kept_ends_refuse(ctx, mutate, msg):
    ids, a = _wf6_args()
    mutate(a)
    with pytest.raises(ValueError, match=msg):
        computed(ctx, ids, a)


def test_a_typed_central_fails_the_quotient_assertion():
    """The review's mutants: a central that is a named constant, or a constant over 1, reads no evidence; the restored test_units
    assertion (every formula end divides) refuses the first, and computed() with kept_ends never lets an end skip the formula."""
    _, a = _wf6_args()
    a["constants"] = {"mid": [0.6, WHY]}
    a["formula"]["central"] = "mid"
    assert not all("/" in f for f in a["formula"].values())


def test_registered_decisions_reads_the_plan():
    ids = methods.registered_decisions()
    assert "D-RS-RRTRIAGE-05" in ids and "D340" in ids and "D-NOT-REGISTERED-999" not in ids


def test_every_kept_end_names_its_own_row_and_is_registered():
    """Each derivation with kept_ends names its own row (generate refuses another), and each kept end's source and prior are the
    registry's (D-RS-RRTRIAGE-08)."""
    d = pd.read_csv(ROOT / "evidence/tables/derivations.csv", dtype=str, keep_default_na=False)
    rows = [r for r in d.itertuples() if "kept_ends" in json.loads(r.args)]
    assert len(rows) == 6
    for r in rows:
        a = json.loads(r.args)
        assert a["row"] == r.param_id
        for end, (x, prior, _, dec) in a["kept_ends"].items():
            assert (dec, prior) == methods.KEPT_END_SOURCES[(r.param_id, end)]
            assert (x <= prior) if end == "low" else (x >= prior)


def test_generate_refuses_a_kept_end_naming_another_row():
    from pipeline.derivations import generate
    import inspect

    assert "kept_ends' args row" in inspect.getsource(generate)


# --- D-RS-WG-01 (PF-RR-1): the widen-only guard holds a kept end to the wider of its prior and current ends ----------------------


@pytest.mark.parametrize(
    "end, x, prior, current, narrows",
    [
        # high end
        ("high", 0.85, 0.9, 0.3, True),  # narrower than the prior (current narrower still)
        ("high", 0.85, 0.3, 0.9, True),  # narrower than the current (wider than the prior): the case PF-RR-1 names
        ("high", 0.95, 0.9, 0.3, False),  # wider than both
        ("high", 0.9, 0.9, 0.3, False),  # equal to the wider reference
        ("high", 0.9, 0.9, 0.9, False),  # equal to both
        # low end
        ("low", 0.1, 0.05, 0.2, True),  # narrower than the prior
        ("low", 0.1, 0.2, 0.05, True),  # narrower than the current
        ("low", 0.0, 0.05, 0.2, False),  # wider than both
        ("low", 0.05, 0.05, 0.2, False),  # equal to the wider reference
        ("low", 0.05, 0.05, 0.05, False),  # equal to both
    ],
)
def test_widen_only_bound_cases(end, x, prior, current, narrows):
    assert methods.widen_only_narrows(end, x, prior, current) is narrows
    assert methods.widen_only_bound(end, prior, current) == (min if end == "low" else max)(prior, current)


def _old_guard_narrows(end, x, prior):
    """The guard as it stood before D-RS-WG-01 (methods.py at 8904cb49, line 394): the prior end only."""
    return (end == "low" and x > prior + 1e-12) or (end == "high" and x < prior - 1e-12)


@pytest.mark.parametrize("end, x, prior, current", [("high", 0.9, 0.9, 0.95), ("low", 0.05, 0.05, 0.02)])
def test_mutant_old_single_reference_guard_lets_a_narrowing_through(ctx, monkeypatch, end, x, prior, current):
    """Mutant: the row's current end is wider than its prior, and the kept end sits at the prior. The old prior-only check accepts
    it (a narrowing of the current range); the new guard refuses it, in the helper and through computed()."""
    assert not _old_guard_narrows(end, x, prior)  # the old check lets it through
    assert methods.widen_only_narrows(end, x, prior, current)  # the new one does not
    ids, a = _wf6_args()
    assert a["kept_ends"][end][0] == x and a["kept_ends"][end][1] == prior
    monkeypatch.setitem(methods.KEPT_END_CURRENT, ("west.wf6.china_share", end), current)
    with pytest.raises(ValueError, match="narrows its prior .* or its current end"):
        computed(ctx, ids, a)


def test_kept_end_without_a_current_end_fails_closed(ctx, monkeypatch):
    ids, a = _wf6_args()
    monkeypatch.delitem(methods.KEPT_END_CURRENT, ("west.wf6.china_share", "high"))
    with pytest.raises(ValueError, match="no registered current end"):
        computed(ctx, ids, a)


def test_every_kept_end_is_no_narrower_than_its_prior_or_current_end():
    """Every registered kept end has a current end, and every derivation's kept end passes max(prior, current)."""
    assert set(methods.KEPT_END_CURRENT) == set(methods.KEPT_END_SOURCES)
    d = pd.read_csv(ROOT / "evidence/tables/derivations.csv", dtype=str, keep_default_na=False)
    for r in d.itertuples():
        a = json.loads(r.args)
        for end, (x, prior, _, _) in a.get("kept_ends", {}).items():
            assert not methods.widen_only_narrows(end, float(x), float(prior), methods.KEPT_END_CURRENT[(r.param_id, end)])


# --- D-RS-WG-01b (FB-WG-01, -02) ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("end", ["low", "high"])
def test_a_nan_prior_is_refused(ctx, end):
    """FB-WG-01's mutant: a NaN prior with a narrowed kept end (low 0.09 / high 0.3) passed every comparison before."""
    ids, a = _wf6_args()
    a["kept_ends"][end][1] = "nan"
    if end == "low":
        a["kept_ends"]["low"][0], a["value_low"] = 0.09, "0.09"
    else:
        _high(a, 0.3)
    with pytest.raises(ValueError, match="not finite"):
        computed(ctx, ids, a)


@pytest.mark.parametrize("end", ["low", "high"])
def test_a_nan_kept_value_is_refused(ctx, end):
    ids, a = _wf6_args()
    a["kept_ends"][end][0] = "nan"
    a[f"value_{end}"] = "nan"
    with pytest.raises(ValueError, match="not finite"):
        computed(ctx, ids, a)


def test_a_nan_current_end_is_refused(ctx, monkeypatch):
    ids, a = _wf6_args()
    monkeypatch.setitem(methods.KEPT_END_CURRENT, ("west.wf6.china_share", "high"), float("nan"))
    with pytest.raises(ValueError, match="non-finite"):
        computed(ctx, ids, a)


@pytest.mark.parametrize(
    "x, prior, current", [(float("nan"), 0.9, 0.3), (0.9, float("nan"), 0.3), (0.9, 0.9, float("nan")), (0.9, float("inf"), 0.3), (float("-inf"), 0.9, 0.3)]
)
@pytest.mark.parametrize("end", ["low", "high"])
def test_the_helpers_refuse_non_finite_values(end, x, prior, current):
    with pytest.raises(ValueError, match="non-finite"):
        methods.widen_only_narrows(end, x, prior, current)


def test_kept_end_current_is_integration_745f9fef():
    """FB-WG-02: the twelve current ends are integration 745f9fef's params, read from git (not typed)."""
    import csv
    import io
    import subprocess

    want = {}
    for f in ("params/west_retal.csv", "params_retal/retal_cost.csv"):
        text = subprocess.run(["git", "show", f"745f9fef:{f}"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        for r in csv.DictReader(io.StringIO(text)):
            if r["param"] == "west.wf6.china_share" or r["param"].startswith("rc.share.wf6."):
                want[(r["param"], "low")], want[(r["param"], "high")] = float(r["value_low"]), float(r["value_high"])
    assert len(want) == 12
    assert methods.KEPT_END_CURRENT == want


def test_both_ends_narrowed_at_once_is_refused(ctx):
    """Both kept ends narrowed together (low 0.08 above its prior 0.05, high 0.2 below its prior 0.9 and current 0.30)."""
    ids, a = _wf6_args()
    _narrow(a, 0.08, 0.2)
    with pytest.raises(ValueError, match="narrows"):
        computed(ctx, ids, a)
