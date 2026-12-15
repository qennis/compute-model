"""Lane MDSWEEP (D-RS-MDSWEEP-01): the shared rows re-derived from captured evidence leave the .md classes; each cites its judgement
row and captured primary rows; the proposals check reads the transcription row itself (D-RS-MDSWEEP-01b)."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

from pipeline.restructure.mdsweep import SPEC, SRC, jid, proposal_of
from tests.test_no_md_data import row_violations

ROOT = Path(__file__).resolve().parents[1]
T = ROOT / "evidence" / "tables"
MANIFEST = ROOT / "validation" / "restructure" / "mdsweep" / "captures_2026-12-09" / "manifest.csv"
DONE = sorted(pd.read_csv(ROOT / "validation" / "restructure" / "mdsweep" / "MDSWEEP_ROWS.csv", dtype=str).param_id)


def _t(name: str) -> pd.DataFrame:
    return pd.read_csv(T / name, dtype=str, keep_default_na=False)


def test_rows_left_the_md_classes():
    v = row_violations()
    for p in DONE:
        for cls in ("derivation_direct", "derivation_via_evidence", "derivation_reason"):
            assert p not in v[cls], (p, cls, v[cls].get(p))
        assert proposal_of(p) not in v["evidence"] or SPEC[p]["keep_old"], p


def test_each_row_cites_its_judgement_and_captured_rows():
    D = _t("derivations.csv").set_index("param_id")
    E = _t("evidence.csv").set_index("evidence_id")
    m = pd.read_csv(MANIFEST, dtype=str).set_index("name")
    for p in DONE:
        ids = D.loc[p, "evidence_ids"].split(";")
        j = jid(p)
        assert ids[0] == j and D.loc[p, "function"].endswith(":judgement")
        sup = json.loads(E.loc[j, "legacy_fields"])["supersedes"]
        assert sup == ("" if SPEC[p]["keep_old"] else proposal_of(p))
        if SPEC[p]["keep_old"]:
            assert proposal_of(p) not in ids
        for e in SPEC[p]["ev"]:
            mid = SRC.get(e, e)
            assert mid in ids
            cid = json.loads(E.loc[mid, "legacy_fields"]).get("capture_id", "")
            assert cid in m.index, (p, mid, cid)  # every primary row names a capture in the manifest


def test_manifest_hashes_match_the_store():
    from pipeline.evkit.capture import Store

    s = Store(ROOT / "evidence" / "evkit" / "store")
    m = pd.read_csv(MANIFEST, dtype=str)
    checked = 0
    for r in m.itertuples():
        if not s.has(r.name):
            continue
        assert hashlib.sha256(s.payload(s.load(r.name))).hexdigest() == r.sha256, r.name
        checked += 1
    if not checked:
        pytest.skip("the capture store's payloads are local (gitignored)")


def test_proposals_check_reads_the_transcription_row():
    from pipeline.evidence import proposals

    assert proposals.check() == []
    # the transcription keeps the handoff's values; the parameter carries the adopted, re-derived ones
    E = _t("evidence.csv").set_index("evidence_id")
    assert (E.loc["Q4-P21", "low"], E.loc["Q4-P21", "value"]) == ("0.5", "0.8")
    pr = _t("parameter_rows.csv").set_index("param_id").loc["conv.fu.idle_usable"]
    rows = list(csv.reader(open(ROOT / pr.file, encoding="utf-8")))
    v = dict(zip(rows[0], rows[int(pr.row)]))
    assert (v["value_low"], v["value_central"], v["value_high"]) == ("0.3", "0.8", "1")


def test_rho_phys_widened_by_the_debate_only():
    pr = _t("parameter_rows.csv").set_index("param_id").loc["conv.rho_phys"]
    rows = list(csv.reader(open(ROOT / pr.file, encoding="utf-8")))
    v = dict(zip(rows[0], rows[int(pr.row)]))
    assert (v["value_low"], v["value_central"], v["value_high"]) == ("0.0005", "0.001", "0.004")  # D-RS-MDSWEEP-01a
