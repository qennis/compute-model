"""D-RS-RULE-01/01b (range-rule amendment, Phase 1): every evidence row that is ours by rule (a title naming our own reasoning,
construction, synthesis, arithmetic, estimate or judgement; source type "derived table" or "research handoff (derived)"; on the row
or on its source) is listed in evidence/tables/self_authored.csv or reviewed and left out in REGISTER_REVIEW.csv, and the
eligibility snapshot agrees with the register and the note's examples. Read-only."""

import pandas as pd

from pipeline.restructure import rule_eligibility as R


def test_the_register_lists_every_row_of_ours():
    assert R.unlisted() == []


def test_the_register_is_well_formed():
    reg = R.self_authored()
    assert list(reg.columns) == R.SELF_COLUMNS
    assert not reg.evidence_id.duplicated().any()
    assert (reg.reason.str.len() >= 20).all() and (reg.decided_by != "").all()
    E = R._read("evidence.csv")
    assert set(reg.evidence_id) <= set(E.evidence_id)
    assert {"B13b_subsystems-015.2", "B13b_subsystems-015.2-c1"} <= set(reg.evidence_id)
    assert {f"Q1-DRIFT-{i:03d}" for i in range(1, 22)} <= set(reg.evidence_id)


def test_the_check_catches_an_unlisted_row():
    E = R._read("evidence.csv")
    row = E.iloc[[0]].assign(evidence_id="TEST-OWN-001", source_title="Own engineering reasoning; test", source_id="")
    assert R.unlisted(pd.concat([E, row]), R._read("sources.csv")) == ["TEST-OWN-001"]
    row = E.iloc[[0]].assign(evidence_id="TEST-DT-001", source_type="derived table", source_id="")
    assert R.unlisted(pd.concat([E, row]), R._read("sources.csv")) == ["TEST-DT-001"]
    for i, title in enumerate(["own reasoning", "Dongwu 2026; my arithmetic", "No source. Own reasoning: x", "Own synthesis of Q6"]):
        row = E.iloc[[0]].assign(evidence_id=f"TEST-T-{i}", source_title=title, source_id="", source_type="")
        assert R.unlisted(pd.concat([E, row]), R._read("sources.csv")) == [f"TEST-T-{i}"], title
    row = E.iloc[[0]].assign(evidence_id="TEST-H-001", source_type="research handoff (derived)", source_id="", source_title="x")
    assert R.unlisted(pd.concat([E, row]), R._read("sources.csv")) == ["TEST-H-001"]


def test_every_review_verdict_is_recorded():
    V = pd.read_csv(R.REVIEW, dtype=str, keep_default_na=False)
    assert set(V.verdict) <= {"listed", "left out"} and (V.reason.str.len() >= 20).all()
    reg = set(R.self_authored().evidence_id)
    assert set(V.evidence_id[V.verdict == "listed"]) <= reg and not (set(V.evidence_id[V.verdict == "left out"]) & reg)
    assert len(V[V.scan == "derivation"].evidence_id.unique()) == 168  # every derivation row at the anchor has a verdict
    assert V.set_index("evidence_id").loc["Q6-P28", "verdict"] == "left out"


def test_the_snapshot_matches_the_note_examples():
    X = pd.read_csv(R.OUT, dtype=str, keep_default_na=False).set_index("param_id")
    assert X.adoption_sha.nunique() == 1 and len(X.adoption_sha.iloc[0]) == 40
    for s in ("low", "central", "high"):
        r = X.loc[f"svc.scanner_q1.setup.p_{s}"]
        assert r.path == "b" and r.grade_as_is == "C" and r.grade_self_authored_as_d == "D"
        assert "B13b_subsystems-015.2-c1" in r.self_authored_ids
    assert X.loc["svc.scanner_q1.setup.p_one", "path"] == "none"
    drift = X[X.index.str.contains("drift_q") & X.ab_evidence_ids.str.contains("DRIFT-003")]
    assert len(drift) and (drift.eligible_b == "False").all() and (drift.path != "b").all()
    assert (X[X.ab_evidence_ids.str.contains("RLI-003")].path != "b").all()
