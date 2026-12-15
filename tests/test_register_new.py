"""pipeline.derivations.register_new: new parameters from verified proposals (retaliation build, S3).

Pure tests of `build` on small synthetic tables: nothing in evidence/tables is read or written."""

from __future__ import annotations

import pandas as pd
import pytest

from pipeline.derivations.methods import Context
from pipeline.derivations.register_new import DER_COLUMNS, ROW_COLUMNS, build

J = "pipeline.derivations.methods:judgement"


def _tables():
    rows = pd.DataFrame(
        [
            dict(
                param_id="old.a",
                name="old.a",
                context="main",
                file="params_retal/retal_cost.csv",
                row="3",
                block="retal_cost",
                unit="share",
                placeholder="n",
                ledger_id="",
                note="",
                yaml_token="",
            )
        ]
    )[ROW_COLUMNS]
    der = pd.DataFrame([dict(param_id="old.a", method="judgement", function=J, evidence_ids="", args="{}", reason="r")])[DER_COLUMNS]
    ctx = Context(evidence={"EV-1": {"fields": {}, "grade": "C"}})
    return rows, der, ctx


def _block(tmp_path, verdict, amended_args=None):
    base = tmp_path / "TAG"
    base.mkdir()
    args = '{"value_low": "0.1", "value_central": "0.2", "value_high": "0.3"}'
    pd.DataFrame([dict(param_id="rc.x", proposed_method="judgement", function="judgement", evidence_ids="EV-1", args=args, reason="writer's reason")]).to_csv(
        base / "proposals.csv", index=False
    )
    pd.DataFrame(
        [
            dict(
                param_id="rc.x",
                verdict=verdict,
                notes="checked",
                proposed_method="judgement" if amended_args else "",
                function="judgement" if amended_args else "",
                evidence_ids="EV-1" if amended_args else "",
                args=amended_args or "",
                reason="verifier's reason" if amended_args else "",
            )
        ]
    ).to_csv(base / "verdicts.csv", index=False)
    return tmp_path


def _harvest(**kw):
    row = dict(param_id="rc.x", file="params_retal/retal_cost.csv", block="retal_cost", unit="share", note="n", source="TAG:rc.x")
    row.update(kw)
    return pd.DataFrame([row]).astype(str)


def test_accepted_proposal_is_registered_after_the_files_last_row(tmp_path):
    rows, der, ctx = _tables()
    new_rows, new_der, log = build(_harvest(), rows, der, ctx, _block(tmp_path, "accept"))
    assert [x["status"] for x in log] == ["registered"]
    assert log[0]["why"] == "0.1|0.2|0.3"
    assert new_rows[0]["row"] == "4" and new_rows[0]["file"] == "params_retal/retal_cost.csv"
    assert new_der[0]["function"] == J and new_der[0]["evidence_ids"] == "EV-1"
    assert "new row" in new_der[0]["reason"] and "verifier: accept" in new_der[0]["reason"]


def test_amended_verdict_wins_over_the_proposal(tmp_path):
    rows, der, ctx = _tables()
    amended = '{"value_low": "0", "value_central": "0.25", "value_high": "0.5"}'
    _, new_der, log = build(_harvest(), rows, der, ctx, _block(tmp_path, "amend", amended))
    assert log[0]["why"] == "0|0.25|0.5"
    assert new_der[0]["reason"].startswith("verifier's reason")


@pytest.mark.parametrize("verdict", ["reject", "flag"])
def test_rejected_or_unaccepted_proposal_is_refused(tmp_path, verdict):
    rows, der, ctx = _tables()
    new_rows, _, log = build(_harvest(), rows, der, ctx, _block(tmp_path, verdict))
    assert not new_rows and log[0]["status"] == "not registered"


def test_existing_id_missing_evidence_and_missing_unit_are_refused(tmp_path):
    rows, der, ctx = _tables()
    blk = _block(tmp_path, "accept")
    assert build(_harvest(param_id="old.a"), rows, der, ctx, blk)[0] == []
    assert build(_harvest(unit=""), rows, der, ctx, blk)[0] == []
    direct = _harvest(
        source="direct",
        method="judgement",
        function="judgement",
        evidence_ids="EV-404",
        args='{"value_low": "1", "value_central": "2", "value_high": "3"}',
        reason="lead",
    )
    assert build(direct, rows, der, ctx, blk)[0] == []


def test_a_failing_derivation_writes_nothing_for_that_row(tmp_path):
    rows, der, ctx = _tables()
    bad = _harvest(source="direct", method="judgement", function="judgement", evidence_ids="", args='{"value_low": "1"}', reason="lead")
    new_rows, new_der, log = build(bad, rows, der, ctx, tmp_path)
    assert new_rows == [] and new_der == [] and log[0]["status"] == "not registered"
