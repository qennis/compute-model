"""Hill-climb FX3 (D-HC-26; docs/hillclimb/readings/AR2.md E1): a derivation's explicit grade cap, and covers_evidence refusing an
evidence row that restates the derivation's own range."""

from __future__ import annotations

import json

import pytest

from pipeline.derivations.generate import render_grades
from pipeline.derivations.grades import grade_cap, grade_of
from pipeline.derivations.methods import Context, call, covers_evidence

REASON = "the records are grade A but each measures a proxy of the quantity, not the quantity itself"


def _args(grade="B", reason=REASON, **more):
    return json.dumps(dict(value_low="0.6", value_central="0.85", value_high="0.97", covers={"E1": [0.7]}, grade_cap=dict(grade=grade, reason=reason), **more))


def test_the_cap_applies_after_the_weakest_row_rule_and_only_lowers():
    eg = {"E1": "A", "E2": "C"}
    assert grade_of("bounding", "E1", eg, "") == "A"
    assert grade_of("bounding", "E1", eg, "", _args("B")) == "B"  # capped
    assert grade_of("bounding", "E1;E2", eg, "", _args("B")) == "C"  # the weakest row is weaker: the cap does not raise it
    assert grade_of("judgement", "E1", eg, "", _args("A")) == "C"  # a judgement stays C at best
    assert grade_of("bounding", "", {}, "", _args("B")) == "none"
    assert grade_cap(_args("D")) == ("D", REASON) and grade_cap("") is None and grade_cap('{"value_low": "1"}') is None


@pytest.mark.parametrize("cap", [dict(grade="B"), dict(grade="B", reason="proxy"), dict(grade="E", reason=REASON), "B"])
def test_a_cap_without_a_grade_or_a_reason_is_refused(cap):
    with pytest.raises(ValueError):
        grade_of("bounding", "E1", {"E1": "A"}, "", json.dumps(dict(grade_cap=cap)))


def test_the_method_never_sees_the_cap_and_the_grades_table_records_it():
    import pandas as pd

    ctx = Context(evidence={"E1": dict(fields={"value": "0.7"}, grade="A")})
    assert call("pipeline.derivations.methods:covers_evidence", ctx, ["E1"], _args()) == ("0.6", "0.85", "0.97")
    rows = pd.DataFrame(dict(param_id=["x", "y"], name=["x", "y"], context="main", file="f", row=[1, 2], note=""))
    ev = pd.DataFrame(dict(param_id=["x", "y"], method="bounding", evidence_ids="E1", args=[_args(), ""]))
    out = pd.read_csv(__import__("io").StringIO(render_grades(rows, ev, ctx)), dtype=str, keep_default_na=False).set_index("param_id")
    assert out.loc["x", "grade"] == "B" and out.loc["x", "grade_cap_reason"] == f"capped at B: {REASON}"
    assert out.loc["y", "grade"] == "A" and out.loc["y", "grade_cap_reason"] == ""


def test_covers_evidence_refuses_a_row_that_restates_the_derivation():
    restating = dict(value="0.85", low="0.6", high="0.97", uncertainty_type="derived", quantity="a reading: low 0.6, central 0.85, high 0.97")
    ctx = Context(evidence={"E1": dict(fields=restating, grade="B"), "E2": dict(fields=dict(restating, uncertainty_type="range"), grade="B")})
    args = dict(value_low="0.6", value_central="0.85", value_high="0.97")
    with pytest.raises(ValueError, match="restates"):
        covers_evidence(ctx, ["E1"], dict(args, covers={"E1": [0.6, 0.85, 0.97]}))
    assert covers_evidence(ctx, ["E2"], dict(args, covers={"E2": [0.6, 0.97]})) == ("0.6", "0.85", "0.97")  # a measured range is evidence
    assert covers_evidence(ctx, ["E1"], dict(args, value_high="0.98", covers={"E1": [0.85]}))[2] == "0.98"  # not the same range
