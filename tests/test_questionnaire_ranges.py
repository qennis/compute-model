"""Every elicitation target's current_range is its parameter's low | central | high in params/ (AR3 V6: T61's went stale when
campaign 12 widened west.gallium.supply_growth)."""

from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]


def test_every_target_current_range_matches_params():
    P = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in sorted((ROOT / "params").glob("*.csv"))])
    P = P.drop_duplicates("param").set_index("param")
    Q = yaml.safe_load(open(ROOT / "validation/elicitation/questionnaire.yaml"))
    items = Q["target_questions"] + (Q.get("pending_targets") or []) + (Q.get("spec_questions") or [])  # written ahead (HB); leg 2 (D-HC-38)
    stale, checked = [], 0
    for q in items:
        if q["parameter"] is None:  # a structural question (pending only; the next test)
            continue
        checked += 1
        lo, c, hi = (float(P.loc[q["parameter"], k]) for k in ("value_low", "value_central", "value_high"))
        if [float(x) for x in q["current_range"]] != [lo, c, hi]:
            stale.append((q["id"], q["parameter"], q["current_range"], [lo, c, hi]))
    assert checked >= 5 and stale == [], (checked, stale)


def test_a_question_with_no_row_is_in_leg_two_and_says_what_it_decides():
    """Block RP (D-HC-36), QV11 (D-HC-38): a structural question (no parameter) is never a ranked target; it is asked only under leg 2
    (spec_questions), states what it decides and has no range. T67-T69 are leg 2, in the equipment module's copy and key; nothing is
    left pending."""
    Q = yaml.safe_load(open(ROOT / "validation/elicitation/questionnaire.yaml"))
    assert all(q["parameter"] for q in Q["target_questions"])
    leg2 = Q.get("spec_questions") or []
    for q in leg2:
        if q["parameter"] is None:
            assert q.get("structural") and q["current_range"] is None, q["id"]
    ids = [q["id"] for q in Q["seed_questions"] + Q["target_questions"] + leg2]
    assert len(ids) == len(set(ids))
    assert [q["id"] for q in leg2] == ["T67", "T68", "T69"] and not Q.get("pending_targets")
    key = pd.read_csv(ROOT / "validation" / "elicitation" / "question_key.csv")
    assert {"T67", "T68", "T69"} <= set(key.question_id)  # put to the equipment experts
    assert len(key) == 22


def test_the_idle_questions_ask_the_logic_fabs_only():
    """Review AR5: idle.logic.share and idle.etch.share are read by the logic groups only, so T67 and T68 ask the AI logic fabs' other
    lines, not CXMT's DRAM lines (idle.hbm.share would carry HBM-side idle tools)."""
    Q = yaml.safe_load(open(ROOT / "validation/elicitation/questionnaire.yaml"))
    by = {q["id"]: q for q in Q.get("spec_questions") or []}
    for i in ("T67", "T68", "T69"):
        text = " ".join(by[i]["question"].split())
        assert "CXMT" not in text and "DRAM" not in text and "HBM" not in text, i
    assert "SMIC" in by["T67"]["question"] and "Huawei" in by["T67"]["question"]


def test_no_question_points_to_a_neighbour_the_shuffled_copy_does_not_keep():
    """Block FX8: the experts' copy shuffles the questions (elicitation_package, ORDER_SEED), so a question that says "the previous
    question" points to whatever the shuffle put before it (T68 followed T58, T69 followed T26). Each question states its own scope."""
    Q = yaml.safe_load(open(ROOT / "validation/elicitation/questionnaire.yaml"))
    qs = Q["seed_questions"] + Q["target_questions"] + (Q.get("spec_questions") or [])
    texts = {q["id"]: " ".join(q["question"].split()).lower() for q in qs}
    assert [i for i, t in texts.items() if "previous question" in t or "previous two questions" in t] == []


def test_the_context_paragraphs_give_no_value_for_their_rows():
    """Block FX8 (D-HC-37, D-HC-39): T57-T59 and T67-T69 carry context from campaigns c15 and c16; none states the model's value
    (the questions must not lead the answer)."""
    Q = yaml.safe_load(open(ROOT / "validation/elicitation/questionnaire.yaml"))
    by = {q["id"]: q for q in Q["target_questions"] + (Q.get("spec_questions") or [])}
    for i in ("T57", "T58", "T59", "T67", "T68", "T69"):
        text = " ".join(by[i]["question"].split())
        assert "For context, from public records" in text, i
        assert "model" not in text.lower(), i
