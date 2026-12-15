"""Phase 8, block EV: the census-correction rule (section 1), the handoffs against the range rule (section 2, question 1) and the
design answers that change values (questions 2, 7, 9), with the fresh audit's corrections (question 98) and the two filings (97)."""

from __future__ import annotations

import json
from functools import lru_cache

import pandas as pd
import pytest

from pipeline.derivations.methods import Context, census_rule, widen_only_union

VALUES = ["value_low", "value_central", "value_high"]


def _num(x: str):
    try:
        return None if x == "" else float(x)
    except ValueError:
        return x  # a scenario token (e.g. 'US')


@lru_cache(maxsize=1)
def values() -> dict[str, tuple]:
    from pipeline.derivations.generate import evaluate, load

    rows, der, ctx = load()
    ev = evaluate(rows, der, ctx).set_index("param_id")
    return {p: tuple(_num(x) for x in ev.loc[p, VALUES]) for p in ev.index}


def test_the_general_rule_widens_moves_an_unsupported_central_and_narrows_only_on_a_b():
    from pipeline.validation.census_rule import general

    # a widening always carries, on any grade
    assert general([1, 11, 20], [1, 11, 80], "C", False) == ("1", "11", "80")
    # a narrowing on grade C evidence does not carry; a judgement's central stays
    assert general([0.1, 0.4, 0.83], [0.13, 0.4, 0.83], "C", False) == ("0.1", "0.4", "0.83")
    # an unsupported central moves whatever the grade, the ends kept
    assert general([0.2, 0.6, 0.9], [0.2, 0.3, 0.9], "D", True) == ("0.2", "0.3", "0.9")
    # a central that moves outside the range widens it
    assert general([4, 8, 12], [8, 14, 20], "C", True) == ("4", "14", "20")
    # on A/B evidence the recomputed values replace the old, narrowing included
    assert general([0.03, 0.13, 0.2], [0.08, 0.13, 0.2], "B", False) == ("0.08", "0.13", "0.2")


@pytest.mark.parametrize(
    "param, expected, question",
    [
        ("west.gate0", (0.08, 0.13, 0.34), "Q22"),  # Q22 gave 0.08 | 0.13 | 0.2; D-RS-C2-G0 widened the high end to 0.34 (rule_phase8.yaml)
        ("litho.service_tau_q", (1, 11, 80), "Q23"),
        ("litho.light_src.us_share", (0.15, 0.525, 0.9), "Q24"),  # Q24 gave 0.15 | 0.3 | 0.9; D-HC-45 moved the central to 0.525
        ("west.germanium.china_share", (0.23, 0.4, 0.9), "Q25"),
        ("west.optics_module.soften_full_q", (8, 12, 20), "Q26"),
        ("hbm_tsv.N_W0", (1, 4, 15), "Q28"),
    ],
)
def test_the_prompts_outcomes_of_the_census_rule_hold(param, expected, question):
    assert values()[param] == pytest.approx(expected), question


def test_the_census_rule_is_applied_to_every_correction_and_reads_no_corrected_row():
    """Every derivation reads the correction in place of the row it corrects (CEN7, AUD7, AUD8), every value the rule sets holds, and
    the other majors (questions 38, 45, 47, 63, 71, 72) were recomputed and keep their values."""
    from pipeline.validation import census_rule

    assert census_rule.check() == []
    dec = __import__("yaml").safe_load(census_rule.DECISIONS.read_text())
    for p in ("fleet.logic.ai_inflow_share", "conv.life_econ_q", "conv.rho", "nonfab.licensed.share_fill", "fleet.logic.ai_use_share"):
        assert dec["parameters"][p]["recomputed"] in ("unchanged",) or p == "nonfab.licensed.share_fill"
        assert values()[p] == pytest.approx(tuple(float(x) for x in dec["parameters"][p]["before"]))


def test_a_regrade_reaches_the_parameters_grade():
    g = pd.read_csv("evidence/tables/parameter_grades.csv", dtype=str, keep_default_na=False).set_index("param_id")
    assert g.loc["fleet.logic.ai_use_share", "grade"] == "C"  # B14_fabs-002.5 and -003.5, B -> C (questions 71, 72)
    assert g.loc["realloc.parts.reach.etch", "grade"] == "D"  # B15-010, C -> D


def test_the_census_rule_method_checks_its_corrected_rows_and_order():
    ctx = Context(evidence={})
    args = {"value_low": "1", "value_central": "4", "value_high": "15", "before": ["2", "5", "15"], "corrected": ["x-c1"]}
    assert census_rule(ctx, ["P", "x-c1"], args) == ("1", "4", "15")
    with pytest.raises(ValueError):
        census_rule(ctx, ["P"], args)
    with pytest.raises(ValueError):
        census_rule(ctx, ["P", "x-c1"], dict(args, value_central="20"))


def test_major_moves_list_the_majors_that_move_a_central_by_more_than_a_quarter():
    M = pd.read_csv("docs/phase8/census_major_moves.csv")
    # litho.light_src.us_share left the list with D-HC-45: its central now moves 0.6 -> 0.525 (-12.5%; Q24's 0.3 was itself unsupported)
    assert set(M.param) == {"west.optics_module.soften_full_q"}
    assert (M.central_move_pct.abs() > 25).all()


def test_the_fresh_audits_five_errors_are_corrected_as_superseding_rows():
    E = pd.read_csv("evidence/tables/evidence.csv", dtype=str, keep_default_na=False)
    A = E[E.collection == "AUD8"]
    assert {json.loads(x)["supersedes"] for x in A.legacy_fields} == {"W1-171", "P4S-041", "B3_episodes-010.2", "B17-022", "B14-020"}
    r = A.set_index("evidence_id")
    assert r.loc["B17-022-c1", "value"] == "0.26" and r.loc["B3_episodes-010.2-c1", "grade"] == "D"


def test_widen_only_union_takes_the_prior_range_at_the_ends_graded_c_or_d():
    ctx = Context(evidence={"P": {"fields": {"low": "0.005", "value": "0.03", "high": "0.07"}, "grade": "C"}})
    assert widen_only_union(ctx, ["P"], {"prior": ["0.01", "0.07", "0.75"]}) == ("0.005", "0.03", "0.75")
    assert widen_only_union(ctx, ["P"], {"prior": ["0", "0.07", "0.75"], "ends": ["high"]}) == ("0.005", "0.03", "0.75")
    assert widen_only_union(ctx, ["P"], {"prior": ["0", "0.07", "0.75"], "ends": []}) == ("0.005", "0.03", "0.07")
    # a prior with no range (a fixed placeholder) leaves the handoff's range
    assert widen_only_union(ctx, ["P"], {"prior": ["", "100", ""], "handoff": ["1", "4", "15"]}) == ("1", "4", "15")


def test_the_handoffs_hold_the_range_rule():
    """Section 2 (question 1): every adopted proposal that narrows on C/D evidence or judgement is at its widen-only union with the
    phase-6 range (per graded end), except those the answers to questions 3 and 4 keep."""
    from pipeline.derivations import handoff_range

    assert handoff_range.check() == []
    v = values()
    assert v["nonfab.licensed.share"] == pytest.approx((0.005, 0.03, 0.75))  # low and central graded B: only the high unions
    # the handoff's 9|16|28 re-dated to end-2026 (7.2|14.2|26.2), in union with the prior 5|12|40, an end-2026 stock (D-RS-D1T-01d)
    assert v["conv.N_Z0_quarters"] == pytest.approx((5, 14.2, 40))
    assert v["concession.licensed_add"] == pytest.approx((0, 0.02, 0.07))  # question 3
    assert v["realloc.tools.reach.b21.hbm_thin"] == pytest.approx((0.05, 0.2, 0.5))  # question 4
    assert v["hbm_tsv.N_W0"] == pytest.approx((1, 4, 15))  # a fixed placeholder prior has no range


def test_handoff_range_ends_follow_the_handoffs_grades():
    from pipeline.derivations.handoff_range import ends

    assert ends('{"low": "B", "central": "B", "high": "C"}') == ["high"]
    assert ends("C") == ["low", "high"] and ends("B/C") == ["low", "high"]
    assert ends('{"low": "A", "high": "B"}') == []


@pytest.mark.parametrize(
    "param, expected, question",
    [
        ("ally.cert_q", (0, 1, 4.9), "Q2"),
        ("ally.cert_q.KR", (0, 1, 4.9), "Q2 (a copy of ally.cert_q)"),
        ("etch.headroom", (0.45, 0.75, 1.6), "Q7"),
        ("fold.prob", (0.2, 0.44, 0.9), "Q9 (its rule's 0.441) and section 2 (the union's high)"),
        ("fold.prob.HSUB", (0.25, 0.49, 0.95), "Q9: fold.prob + 0.05"),
        ("fold.relief_goods.SA6691", (0.05, 0.4, 0.75), "Q9: min(0.6, 0.4)"),
        ("fold.relief_goods.HSUB", (0.05, 0.35, 0.75), "Q9: min(0.6, 0.35)"),
        ("concession.relief_goods.S4281", (0, 0.25, 0.7), "unchanged: the handoff's stated row"),
        ("concession.relief_goods.HR8170", (0, 0.25, 0.7), "Q9: the concession low 0"),
        ("concession.relief_goods.SA6691", (0, 0.4, 0.75), "Q9"),
        ("concession.relief_goods.HSUB", (0, 0.35, 0.75), "Q9"),
    ],
)
def test_the_design_answers_values(param, expected, question):
    assert values()[param] == pytest.approx(expected), question


def test_the_two_filings_are_evidence_and_inform_their_judgements():
    """Question 97: Zhenbao's and CXMT's replies are ingested (collection Q97) and cited by the judgements they inform, whose values
    do not move."""
    E = pd.read_csv("evidence/tables/evidence.csv", dtype=str, keep_default_na=False).set_index("evidence_id")
    assert {"P8EV-001", "P8EV-002", "P8EV-003"} <= set(E.index[E.collection == "Q97"])
    D = pd.read_csv("evidence/tables/derivations.csv", dtype=str, keep_default_na=False).set_index("param_id")
    assert "P8EV-001" in D.loc["etch.sic_ring.delta_q", "evidence_ids"] and "P8EV-003" in D.loc["etch.alpha_tool", "evidence_ids"]
    assert values()["etch.sic_ring.delta_q"] == pytest.approx((4, 8, 16)) and values()["etch.alpha_tool"] == pytest.approx((0.1, 0.3, 1.0))


def test_stated_rule_and_shifted_parameter():
    from pipeline.derivations.methods import shifted_parameter, stated_rule

    ctx = Context(evidence={}, derived={"fold.prob": ("0.2", "0.44", "0.9")})
    assert shifted_parameter(ctx, [], {"parameter": "fold.prob", "shift": 0.05}) == ("0.25", "0.49", "0.95")
    args = {"inputs": {"low": 0, "r": 0.6, "c": 0.4, "high": 0.75}, "formula": {"low": "low", "central": "min(r, c)", "high": "high"}}
    assert stated_rule(ctx, [], args) == ("0", "0.4", "0.75")


def test_the_census_rule_carries_evkits_repairs():
    """evkit's repair collections (EVK31, EVK32, ...) are corrections the rule carries, like the census's and the audits'."""
    from pipeline.validation.census_rule import corrects, supersession

    assert corrects("CEN7") and corrects("Q8") and corrects("EVK32") and corrects("EVK33") and corrects("AR1")  # AR1: FIX-052
    assert not corrects("Q7") and not corrects("XEVK")
    E = pd.DataFrame(
        {
            "evidence_id": ["a", "a2", "a3", "b2"],
            "collection": ["Q7", "EVK32", "EVK33", "Q7"],
            "legacy_fields": ["{}", json.dumps({"supersedes": "a"}), json.dumps({"supersedes": "a2"}), json.dumps({"supersedes": "b"})],
        }
    )
    assert supersession(E) == {"a": ("a3", "EVK33"), "a2": ("a3", "EVK33")}


def test_the_census_rule_follows_a_chain_and_repoints_a_stated_rule():
    """A later correction of a correction (x -> x-c1 -> EVK32-x-c1) keeps the decision on x reached; a stated rule (values in its own
    args) is repointed like a judgement."""
    from pipeline.validation.census_rule import _repoint, unreached

    sup = {"x": ("EVK32-x-c1", "EVK32"), "x-c1": ("EVK32-x-c1", "EVK32"), "y": ("y-c1", "CEN7")}
    L = pd.DataFrame({"param": ["p"], "old": ["x-c1"], "new": ["EVK32-x-c1"], "collection": ["EVK32"], "link": ["reads"]})
    assert unreached({"x": "why", "y": "why", "x-c1": "why"}, L, sup) == ["y"]
    args = {"inputs": {"a": 1}, "formula": {"central": "a"}}
    assert _repoint("p", "stated_rule", ["x-c1"], args, sup, None, ("", "1", "")) == ("stated_rule", args, "repointed")


def test_a_later_correction_reapplies_the_rule():
    """A derivation the rule rewrote for an earlier correction is applied again when a later correction reaches a row it reads."""
    from pipeline.validation.census_rule import MARK, applied_already

    sup = {"x-c1": ("EVK32-x-c1", "EVK32")}
    assert not applied_already("Some reason.", ["a"], sup)
    assert applied_already(f"Some reason. {MARK}, CONVENTIONS.md section 2): reads x-c1.", ["a", "b"], sup)
    assert not applied_already(f"Some reason. {MARK}, CONVENTIONS.md section 2): reads x-c1.", ["a", "x-c1"], sup)


def test_a_later_relayed_correction_reapplies_the_rule():
    """A correction that reaches a derivation only through a proposal it cites is named in its reason, as phase 8's were; the
    rule is applied again until it is (found merging EVKIT 3.1: EVK31's relayed corrections were recorded but never named)."""
    from pipeline.validation.census_rule import MARK, applied_already, named

    r = f"Some reason. {MARK}, CONVENTIONS.md section 2): reads x-c1, which supersedes x."
    assert applied_already(r, ["P-01"], {}, ["x-c1"])
    assert not applied_already(r, ["P-01"], {}, ["x-c1", "y-c1"])
    assert named("reads Q4-3-010-c1.", "Q4-3-010-c1") and not named("reads Q4-3-010-c10.", "Q4-3-010-c1")
    assert not named("reads EVK32-x-c1.", "x-c1")


def test_the_census_rule_carries_qas_quotes_and_downgrades_and_every_successor():
    """D-HC-46: QA's quote pass (QA) and its downgrades (QAG) are corrections the rule carries; a row with several successors
    (P2A-032 -> -q1, -q2, -q3) is read through all of them, and a chain (x -> x-q1 -> x-g1) is followed."""
    from pipeline.validation.census_rule import corrects, successors, supersession

    assert corrects("QA") and corrects("QAG") and not corrects("QAX")
    E = pd.DataFrame(
        {
            "evidence_id": ["a-q1", "a-q2", "x-q1", "x-g1"],
            "collection": ["QA", "QA", "QA", "QAG"],
            "legacy_fields": [json.dumps({"supersedes": s}) for s in ("a", "a", "x", "x-q1")],
        }
    )
    assert supersession(E) == {"a": ("a-q1", "QA"), "x": ("x-g1", "QAG"), "x-q1": ("x-g1", "QAG")}
    assert successors(E) == {"a": ["a-q1", "a-q2"], "x": ["x-g1"], "x-q1": ["x-g1"]}
    d = pd.read_csv("evidence/tables/derivations.csv", dtype=str, keep_default_na=False).set_index("param_id")
    ids = d.loc["litho.light_src.mean_yr", "evidence_ids"].split(";")
    assert {"P2A-032-q1", "P2A-032-q2", "P2A-032-q3"} <= set(ids) and "P2A-032" not in ids
