"""Phase 8, block VOI: the elicitation targets' selection rule (Q96) and the reallocation report (section 4.5)."""

from pathlib import Path

import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]


def test_the_selection_rule_takes_judgements_of_grade_c_d_or_none_in_rank_order_and_skips_what_is_not_observable():
    from pipeline.validation.elicitation_targets import select

    W = pd.DataFrame(
        dict(
            param=list("abcdefg"),
            rank_voi=range(1, 8),
            voi_score=[0.5, 0.4, 0.3, 0.2, 0.1, 0.05, 0.0],
            grade=["none", "B", "C", "D", "C", "none", "none"],
            method=["judgement", "judgement", "computation", "judgement", "judgement", "judgement", "judgement"],
        )
    )
    doc = dict(
        selection=dict(n_targets=3, not_observable=[dict(param="d", why="a model switch")]),
        target_questions=[dict(id="T1", parameter="a"), dict(id="T9", parameter="e")],
    )
    T = select(W, doc)
    assert T[T.target].param.tolist() == ["a", "e", "f"]  # b: grade B; c: not a judgement; d: skipped
    assert T.set_index("param").loc["d", "why_not"].startswith("not an observable quantity")
    assert T.set_index("param").question_id.to_dict() == {"a": "T1", "b": "", "c": "", "d": "", "e": "T9", "f": ""}


def test_every_elicitation_target_has_a_question_and_every_question_asks_a_target():
    f = ROOT / "validation" / "results" / "elicitation_targets.csv"
    T = pd.read_csv(f, keep_default_na=False)
    doc = yaml.safe_load((ROOT / "validation" / "elicitation" / "questionnaire.yaml").read_text())
    T = T[T.leg.astype(str) == "1"] if "leg" in T else T  # leg 2 (D-HC-38) is checked by the next tests
    targets = T[T.target.astype(str) == "True"]
    assert len(targets) == doc["selection"]["n_targets"]
    asks = {q["id"]: q["parameter"] for q in doc["target_questions"]}
    asked = targets[targets.question_id != ""]
    assert all(asks.get(q) == p for q, p in zip(asked.question_id, asked.param)), asked[["question_id", "param"]].values.tolist()
    if str(doc["status"]).startswith("retired"):
        # D-HC-41: the questionnaire is retired and never sent; the selection rule still runs on each run's ranking, and a target the
        # ranking adds since version 11 has no question (none will be written). Every question id it names must still be the
        # questionnaire's question for that row (above); the full match below applies only to a live questionnaire.
        return
    assert (targets.question_id != "").all(), targets[targets.question_id == ""].param.tolist()
    assert set(asks.values()) == set(targets.param)


def _leg2_case(**over):
    """A ranking, a questionnaire with one ranked target and leg-2 questions, decisions and live specs (D-HC-38)."""
    W = pd.DataFrame(
        dict(param=["a", "b", "t"], rank_voi=[1, 2, 3], voi_score=[0.5, 0.0, 0.0], grade=["C", "C", "C"], method=["judgement", "judgement", "transformation"])
    )
    qs = [
        dict(id="T7", parameter="b", decisions=["D-HC-2"], specs=["s1", "s2"]),
        dict(id="T8", parameter="t", decisions=["D-HC-2"], specs=["s1", "s2"]),
        dict(id="T9", parameter=None, structural="decides s1 against s2", current_range=None, decisions=["D-HC-2"], specs=["s1", "s2"]),
    ]
    doc = dict(
        selection=dict(n_targets=1, spec_leg=dict(max_per_version=3)), target_questions=[dict(id="T1", parameter="a")], spec_questions=over.pop("qs", qs)
    )
    dec = over.pop("dec", {"D-HC-2": " Questions T7-T9 on the idle share."})
    return W, doc, dec, over.pop("live", {"s1", "s2", "default"})


def _register(tmp_path):
    """A two-entry decision register in analysis_plan/decisions.yaml's schema."""
    f = tmp_path / "decisions.yaml"
    f.write_text(
        yaml.safe_dump(
            {
                "description": "x",
                "preamble": "x",
                "entries": [
                    dict(id="D-HC-1", title="one", date=None, deviations=[], text="## D-HC-1. one\nbody\n"),
                    dict(id="D-HC-2", title="two", date=None, deviations=[], text="> **D-HC-2. two**\n"),
                ],
            }
        )
    )
    return f


def test_the_decision_register_holds_every_entry_once_blockquoted_ones_included():
    """analysis_plan/decisions.yaml (D-HC-71, D296): ids unique, each text starts with its own heading, and the entries
    the markdown log blockquoted (D-HC-66 to D-HC-69) are in it."""
    from pipeline.validation.elicitation_targets import DECISIONS, decisions

    doc = yaml.safe_load(DECISIONS.read_text())
    ids = [e["id"] for e in doc["entries"]]
    assert len(ids) == len(set(ids))
    assert {"D-HC-01", "D-HC-38", "D-HC-66", "D-HC-69", "D-HC-71"} <= set(ids)
    assert all(e["id"] + "." in e["text"].split("\n")[0] for e in doc["entries"])
    assert decisions().keys() == set(ids)


def test_leg_two_admits_named_questions_beside_the_ranked_targets_without_displacing_them(tmp_path):
    from pipeline.validation.elicitation_targets import decisions, ids_named, names_row, select, spec_leg

    W, doc, dec, live = _leg2_case()
    L = spec_leg(doc, W, dec, live)
    assert L.question_id.tolist() == ["T7", "T8", "T9"] and set(L.leg) == {2} and L.target.all()
    assert L.set_index("question_id").loc["T9", "method"] == "structural"
    assert select(W, doc)[lambda d: d.target].param.tolist() == ["a"]  # leg 1 unchanged by leg 2
    assert ids_named("T67-T69 and T70 to T71, T5") == {"T67", "T68", "T69", "T70", "T71", "T5"}
    assert names_row("the row `idle.etch.share`.", "idle.etch.share") and not names_row("idle.etch.share_x", "idle.etch.share")
    assert not names_row("nothing named", "t") and not names_row("x.idle.etch.share", "idle.etch.share")
    assert decisions(_register(tmp_path)) == {"D-HC-1": "## D-HC-1. one\nbody\n", "D-HC-2": "> **D-HC-2. two**\n"}


@pytest.mark.parametrize(
    "case, match",
    [
        (
            dict(qs=[dict(id=f"T{i}", parameter=None, structural="x", current_range=None, decisions=["D-HC-2"], specs=["s1", "s2"]) for i in range(7, 11)]),
            "above the cap of 3",
        ),
        (dict(qs=[dict(id="T7", parameter="b", decisions=[], specs=["s1", "s2"])]), "names no decision"),
        (dict(qs=[dict(id="T7", parameter="b", decisions=["D-HC-99"], specs=["s1", "s2"])]), "D-HC-99 not in DECISIONS"),
        (dict(qs=[dict(id="T7", parameter="a", decisions=["D-HC-2"], specs=["s1", "s2"])]), "never displaces or repeats leg 1"),
        (dict(qs=[dict(id="T7", parameter="b", decisions=["D-HC-2"], specs=["s1", "gone"])]), "two live specifications"),
        (dict(qs=[dict(id="T8", parameter="t", decisions=["D-HC-2"], specs=["s1", "s2"])], dec={"D-HC-2": "nothing named"}), "set by transformation"),
        (dict(qs=[dict(id="T9", parameter=None, current_range=None, decisions=["D-HC-2"], specs=["s1", "s2"])]), "structural"),
    ],
)
def test_leg_two_refuses_a_question_that_breaks_its_rule(case, match):
    from pipeline.validation.elicitation_targets import spec_leg

    W, doc, dec, live = _leg2_case(**case)
    with pytest.raises(ValueError, match=match):
        spec_leg(doc, W, dec, live)


def test_leg_two_on_the_questionnaire_is_within_its_rule_and_in_the_targets_file():
    from pipeline.validation.elicitation_targets import SPEC_CLASSES, decisions, spec_leg

    doc = yaml.safe_load((ROOT / "validation" / "elicitation" / "questionnaire.yaml").read_text())
    W = pd.read_csv(ROOT / "validation" / "results" / "worth_learning.csv", dtype={"grade": str}, keep_default_na=False)
    live = set(pd.read_csv(SPEC_CLASSES, dtype=str).query("`class` == 'live'").spec)
    L = spec_leg(doc, W, decisions(), live)  # raises on any breach
    T = pd.read_csv(ROOT / "validation" / "results" / "elicitation_targets.csv", keep_default_na=False)
    got = T[T.leg.astype(str) == "2"].question_id.tolist() if "leg" in T else []
    assert got == L.question_id.tolist()


def test_the_reallocation_brief_names_only_parameters_and_open_questions_that_exist():
    import fnmatch

    spec = yaml.safe_load((ROOT / "docs" / "phase8" / "reallocation_brief_inputs.yaml").read_text())
    names = set(pd.read_csv(ROOT / "evidence" / "tables" / "parameter_rows.csv", dtype=str, keep_default_na=False).iloc[:, 0])
    oq = set(pd.read_csv(ROOT / "evidence" / "tables" / "open_questions.csv", dtype=str).question_id)
    assert spec["items"]
    for it in spec["items"]:
        assert it["title"] and it["question"] and it["why"]
        assert all(any(fnmatch.fnmatchcase(n, p) for n in names) for p in it["params"]), it["id"]
        assert set(it.get("open_questions", [])) <= oq, it["id"]


def test_every_reallocation_parameter_belongs_to_a_channel():
    from pipeline.reports.reallocation import channel_of
    from pipeline.validation.voi import block_of

    for n in [
        "realloc.intensity",
        "realloc.mix.lag_q.hbm",
        "realloc.tools.reach.b21.hbm_bond",
        "idle.warehoused.share",
        "fleet.rest.headroom",
        "fleet.logic.ai_fab_share",
        "fleet.import_qual_lag_q",
    ]:
        assert block_of(n) == "reallocation" and channel_of(n) != "other", n
