"""pipeline.derivations.apply_rederive: the mechanical range rule (CONVENTIONS.md section 2) on before/after values."""

from __future__ import annotations

from pipeline.derivations.apply_rederive import handoff_union_ok, range_rule

G = {"a1": "A", "b1": "B", "b2": "B", "c1": "C"}
S = {"a1": "S1", "b1": "S2", "b2": "S3", "c1": "S4"}


def test_widening_needs_no_evidence():
    assert range_rule(("1", "2", "3"), ("0.5", "2", "4"), ["c1"], G, S) == ""


def test_narrowing_needs_grade_a_or_two_independent_b():
    assert range_rule(("1", "2", "3"), ("1.5", "2", "3"), ["c1"], G, S)
    assert range_rule(("1", "2", "3"), ("1.5", "2", "3"), ["a1"], G, S) == ""
    assert range_rule(("1", "2", "3"), ("1", "2", "2.5"), ["b1", "b2"], G, S) == ""


def test_two_b_rows_from_one_source_are_one_source():
    assert range_rule(("1", "2", "3"), ("1.5", "2", "3"), ["b1", "b2"], G, {**S, "b2": "S2"})


def test_moving_the_central_counts_as_narrowing():
    assert range_rule(("1", "2", "3"), ("1", "2.5", "3"), ["c1"], G, S)
    assert range_rule(("1", "2", "3"), ("1", "2.5", "3"), ["a1"], G, S) == ""


def test_handoff_union_allows_a_moved_central_only_when_no_end_narrows():
    assert handoff_union_ok(("0", "0.5", "1"), ("0", "0.1", "1"))  # D359: the proposal's central, the prior ends
    assert handoff_union_ok(("0", "0.5", "1"), ("0", "0.1", "1.2"))
    assert not handoff_union_ok(("0", "0.5", "1"), ("0", "0.1", "0.4"))  # the proposal's lower high is a narrowing
    assert not handoff_union_ok(("0", "0.5", "1"), ("0.1", "0.5", "1"))


def test_basis_grades_feed_the_rule(tmp_path):
    """D-RS-RRFIX-01: apply_rederive hands _rule_a the basis-aware grades (pipeline.derivations.basis): an off-basis A id counts for
    nothing, a conversion counts at its worst input, a computed derivation at its inputs' worst grade."""
    import pandas as pd

    from pipeline.derivations import basis

    E = pd.DataFrame(
        [
            dict(evidence_id="AUSD", grade="A", unit="1e9*USD", source_id="S1", depends_on=""),
            dict(evidence_id="BP", grade="B", unit="USD", source_id="S2", depends_on=""),
            dict(evidence_id="CV", grade="A", unit="chips", source_id="S3", depends_on="AUSD;BP"),
            dict(evidence_id="AQ", grade="A", unit="quarters", source_id="S4", depends_on=""),
        ]
    )
    R = pd.DataFrame([dict(param_id="p", unit="chips"), dict(param_id="q", unit="quarters")])
    g, s = basis.grades_and_sources(basis.assess("p", ["AUSD"], E, R))
    assert range_rule(("1", "2", "3"), ("1", "2.5", "3"), list(g), g, s)  # off basis: refused
    g, s = basis.grades_and_sources(basis.assess("p", ["CV"], E, R))
    assert g == {"CV": "B"} and range_rule(("1", "2", "3"), ("1", "2.5", "3"), list(g), g, s)
    g, s = basis.grades_and_sources(basis.assess("q", ["AQ"], E, R))
    assert range_rule(("1", "2", "3"), ("1", "2.5", "3"), list(g), g, s) == ""  # on basis: allowed
    a = {"inputs": {"x": ["AUSD", 1], "y": ["BP", 2]}}
    recs = basis.assess("q", ["AUSD", "BP"], E, R, "pipeline.derivations.methods:computed", a)
    assert basis.counted(recs) == {"<computed:q>": "B"}


def test_enactment_quarter_rows_are_on_a_quarter_basis():
    """D-RS-RRTRIAGE-01a: the registry puts nonfab.rented.rule_enact_q (unit 'quarters after 2027Q1') and its .RASA twin on the
    quarter basis, so a pint-valid 'quarters' conversion row can count; a year-unit row still cannot."""
    import pandas as pd

    from pipeline.derivations import basis

    assert basis.basis_units("nonfab.rented.rule_enact_q") == frozenset({"quarter"})
    assert basis.basis_units("nonfab.rented.rule_enact_q.RASA") == frozenset({"quarter"})
    ev = pd.DataFrame(
        [
            dict(evidence_id="Y", grade="A", unit="year", source_id="s1", depends_on=""),
            dict(evidence_id="Q", grade="A", unit="quarters", source_id="s2", depends_on="Y"),
        ]
    )
    recs = {r["id"]: r for r in basis.assess("nonfab.rented.rule_enact_q", ["Y", "Q"], ev)}
    assert not recs["Y"]["on_basis"] and recs["Q"]["on_basis"] and recs["Q"]["effective"] == "A"
