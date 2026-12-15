"""Phase 8b, block EV8B: Q8's claims ingested (section 1.1) with the verifier's grades and corrections and each claim's reading label."""

from __future__ import annotations

import json
from functools import lru_cache

import pandas as pd

from pipeline.evidence.ingest import TABLES


@lru_cache(maxsize=1)
def q8() -> pd.DataFrame:
    E = pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False)
    return E[(E.collection == "Q8") & (E.legacy_file == "evidence/phase8b/q8_claims.csv")].set_index("evidence_id")


def test_all_239_claims_are_in_with_their_reading_label():
    Q = q8()
    assert len(Q) == 239 and (Q.origin == "ingested").all()
    for eid, r in Q.iterrows():
        f = json.loads(r.legacy_fields)
        assert f["reading_type"] in ("plain text", "interpretation", "contested"), eid
        assert r.notes.startswith(f"reading: {f['reading_type']}."), eid
    assert (Q.notes.str.startswith("reading: contested.")).sum() == 7


def test_the_verifier_grades_and_corrections_are_kept():
    Q = q8()
    # Japanese statutory points not opened: capped at C
    for eid in ("Q8-R3-040", "Q8-R3-041", "Q8-R3-042", "Q8-R3-043", "Q8-R3-053", "Q8-R3-054", "Q8-R3-055"):
        assert Q.loc[eid, "grade"] in ("C", "D"), eid
    # the URL corrections (cited as 50 USC 4821)
    assert Q.loc["Q8-R1-044", "url"].endswith("/50/4812") and Q.loc["Q8-R1-045", "url"].endswith("/50/4813")
    # the paraphrase replaced by the verbatim METI text
    assert Q.loc["Q8-R3-045", "quote"].startswith("客観要件は")
    assert Q.loc["Q8-R1-044", "verification_status"] == "corrected"
    src = pd.read_csv("research/Q8/claims.csv", dtype=str, keep_default_na=False).set_index("claim_id")
    assert (Q.grade == src.grade.reindex(Q.index)).all()


def test_no_q8_field_is_lost():
    Q = q8()
    src = pd.read_csv("research/Q8/claims.csv", dtype=str, keep_default_na=False)
    for r in src.to_dict("records"):
        f = json.loads(Q.loc[r["claim_id"], "legacy_fields"])
        assert (f["q8_subject"], f["q8_topic"], f["q8_value"], f["q8_url"], f["q8_provenance"], f["q8_verifier_status"], f["reading_type"]) == (
            r["subject"],
            r["topic"],
            r["value"],
            r["url"],
            r["provenance"],
            r["verifier_status"],
            r["reading_type"],
        )
        assert r["notes"].strip() in f["notes"] and r["verifier_notes"].strip() in f["verifier_notes"]
        assert r["quote"] == f["quote"] or r["quote"] in f["notes"]
        assert (r["low"], r["high"], r["unit"], r["grade"], r["date"], r["page_or_figure"]) == (
            f["low"],
            f["high"],
            f["unit"],
            f["grade"],
            f["date"],
            f["page_or_figure"],
        )


def _values() -> dict[str, tuple[str, str, str]]:
    from pipeline.derivations.generate import evaluate, load

    rows, der, ctx = load()
    ev = evaluate(rows, der, ctx).set_index("param_id")
    return {p: tuple(ev.loc[p, ["value_low", "value_central", "value_high"]]) for p in ev.index}


def test_the_timing_rows_are_q8s_months_in_quarters_and_grade_c():
    v = _values()
    assert v["t.us_rule"] == ("1.633", "2", "4")  # 4.9 / 6 / 12 months
    assert v["t.cert"] == ("1.633", "1.833", "2.633")  # 4.9 / 5.5 / 7.9
    assert v["t.allied_rule"] == ("0", "1.3", "6.3")  # after day 150, as Q8 and the prompt state it
    assert v["t.NL_measure"] == ("1", "2.333", "6")  # 3 / 7 / 18
    assert v["t.JP_measure"] == ("1.333", "2", "4")  # 4 / 6 / 12
    assert v["t.apa_overlay"] == ("0", "0", "0.333")  # +0 / +0 / +1
    assert v["surge.window_q"] == ("0.5", "2", "4")  # the window to the US rule (the decision on EV8B's question)
    assert v["fold.cert_extra_q"] == ("0", "1", "4") and v["fold.cert_extra_q.S4281"] == ("0", "1", "4")
    G = pd.read_csv(TABLES / "parameter_grades.csv", dtype=str, keep_default_na=False).set_index("param_id")
    for p in ("t.us_rule", "t.cert", "t.allied_rule", "t.NL_measure", "t.JP_measure", "t.apa_overlay", "fold.cert_extra_q"):
        assert G.loc[p, "grade"] == "C", p
    D = pd.read_csv(TABLES / "derivations.csv", dtype=str, keep_default_na=False).set_index("param_id")
    for p in ("t.us_rule", "t.cert", "t.allied_rule", "t.NL_measure", "t.JP_measure", "t.apa_overlay", "fold.cert_extra_q"):
        assert "counsel_q: Q" in D.loc[p, "reason"], p
        assert any(i.startswith("Q8-") for i in D.loc[p, "evidence_ids"].split(";")), p


def test_q5s_legal_ceiling_is_superseded_through_the_census_rule():
    from pipeline.validation.census_rule import check

    assert check() == []
    E = pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False).set_index("evidence_id")
    sup = {e: json.loads(E.loc[e, "legacy_fields"]).get("supersedes", "") for e in ("Q8-LC-01", "Q8-LC-02", "Q8-LC-03", "Q8-LC-04", "Q8-LC-05", "Q8-LC-06")}
    assert sup == {"Q8-LC-01": "Q5-P11", "Q8-LC-02": "Q5-P37", "Q8-LC-03": "Q5-P16", "Q8-LC-04": "Q5-P42", "Q8-LC-05": "", "Q8-LC-06": ""}
    D = pd.read_csv(TABLES / "derivations.csv", dtype=str, keep_default_na=False).set_index("param_id")
    v = _values()
    for p, e, vals in (
        ("fold.relief_goods.S4281", "Q8-LC-01", ("0.05", "0.25", "0.7")),
        ("concession.relief_goods.S4281", "Q8-LC-02", ("0", "0.25", "0.7")),
        ("fold.relief_service.S4281", "Q8-LC-03", ("0.05", "0.2", "0.8")),
        ("concession.relief_service.S4281", "Q8-LC-04", ("0", "0.2", "0.8")),
    ):
        assert D.loc[p, "evidence_ids"].split(";")[0] == e and v[p] == vals, p  # read through Q8's row; values confirmed
    from pipeline.evidence.proposals import check as proposals_check

    assert proposals_check() == []


def test_the_counsel_map_covers_every_question_and_names_ev8bs_rows():
    C = pd.read_csv("docs/phase8b/COUNSEL_MAP.csv", dtype=str, keep_default_na=False)
    assert set(C.counsel_q) == {f"Q{i}" for i in range(1, 13)}
    names = set(pd.read_csv(TABLES / "parameter_rows.csv", dtype=str, keep_default_na=False).param_id)
    for r in C[C.block == "EV8B"].itertuples():
        for p in (x.strip() for x in r.parameter_or_switch.split(";")):
            assert p.split(" ")[0] in names or p.startswith("Q8-LC-"), p
