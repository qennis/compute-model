"""D-RS-PAY-05 1 (FB-PAY-01): a visual check lifts a row only through the registered allow-list
pipeline.evidence.inforce.VISUAL_RULED, to 'unverified: visually verified', never to 'verified'; any other row with a visual line
and no registered-verifier PASS reads its flag."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
import yaml

from pipeline.evidence.inforce import VISUAL_RULED, VISUAL_VERIFIER, apply_visual, status_in_force
from pipeline.evidence.schema import NO_CAPTURE, REFUSED_STATUSES, VISUALLY_VERIFIED
from pipeline.evidence.verify import RESULT_COLUMNS, load_evidence, load_results, row_digest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def E():
    return load_evidence()


def _rows(E, ids):
    return E[E.evidence_id.isin(ids)].copy()


def _line(r, verifier=VISUAL_VERIFIER, result="PASS", status="verified", sha=None):
    return {k: "" for k in RESULT_COLUMNS} | dict(
        evidence_id=r.evidence_id,
        row_sha256=sha or row_digest(r),
        result=result,
        status=status,
        verifier=verifier,
        copy_sha256="ab" * 32,
        decision="D-RS-PAY-04",
    )


def test_status_is_not_refused_and_not_verified():
    assert VISUALLY_VERIFIED not in REFUSED_STATUSES and VISUALLY_VERIFIED != "verified"


def test_visual_line_on_an_unlisted_row_lifts_nothing(E):
    ruled = sorted(VISUAL_RULED)[0]
    r = _rows(E, [ruled]).iloc[0].copy()
    r["evidence_id"] = "X-UNLISTED-l1"
    for own in ("unverified", NO_CAPTURE):
        r["verification_status"] = own
        e = pd.DataFrame([r])
        R = pd.DataFrame([_line(r)])
        st = status_in_force(e, R)
        assert st["X-UNLISTED-l1"] == NO_CAPTURE
        # the same row listed by a ruling reads visually verified
        out = {"X-UNLISTED-l1": own}
        apply_visual(e, R, out, ruled={"X-UNLISTED-l1": "D-RS-PAY-05"})
        assert out["X-UNLISTED-l1"] == VISUALLY_VERIFIED


def test_listed_row_needs_a_visual_line_on_its_current_digest(E):
    i = sorted(VISUAL_RULED)[0]
    e = _rows(E, [i])
    r = e.iloc[0]
    assert status_in_force(e, pd.DataFrame([_line(r, sha="cd" * 32)]))[i] == r.verification_status
    assert status_in_force(e, pd.DataFrame([_line(r, verifier="someone else")]))[i] == r.verification_status
    assert status_in_force(e, pd.DataFrame([_line(r, result="FAIL", status="unverified")]))[i] == r.verification_status
    assert status_in_force(e, pd.DataFrame([_line(r)]))[i] == VISUALLY_VERIFIED


def test_ruled_decision_ids_are_registered():
    D = yaml.safe_load((ROOT / "analysis_plan" / "decisions.yaml").read_text(encoding="utf-8"))
    ids = {d["id"] for d in D["entries"]}
    assert set(VISUAL_RULED.values()) <= ids
    assert set(VISUAL_RULED) == {"QS-SEMI-010-l2", "QS-SEMI-011-l2", "QS-PAP2-078-l1"}  # D-RS-PAY-05 1: exactly these


def test_live_only_the_ruled_rows_read_visually_verified(E):
    st = status_in_force(E, load_results())
    assert {i for i, s in st.items() if s == VISUALLY_VERIFIED} == set(VISUAL_RULED)
