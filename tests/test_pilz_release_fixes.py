"""PILZ merge release fixes (D-PILZ-MERGE-RELEASE-01, D-PILZ-MERGE-NAMING-02).

The 109 PBW-* / PW5H-* / PW5S-* evidence rows were ingested from lane scratch files; the files are committed under
evidence/provenance/pilz/{bandwidth,wafer}/ and the rows' legacy_file resolves there through archive/PATH_MAPPING.csv, row for row
(the public release writes the committed path into legacy_file directly; both forms resolve through current_path).
The 17 Dec 2026 call's source (T-882b5fab56) is in the testimony register as analyst-class testimony.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from pipeline.audit.path_mapping import current_path
from pipeline.derivations import elicitation as E

ROOT = Path(__file__).resolve().parents[1]
PILZ_COLLECTIONS = {"PBW", "PILZ5"}
PILZ_PREFIXES = ("PBW-", "PW5H-", "PW5S-")


def _pilz_scratch_rows() -> list[dict]:
    with open(ROOT / "evidence" / "tables" / "evidence.csv", newline="") as fh:
        return [r for r in csv.DictReader(fh) if r["collection"] in PILZ_COLLECTIONS and r["evidence_id"].startswith(PILZ_PREFIXES)]


def test_pilz_claims_files_are_committed_and_match_their_rows():
    rows = _pilz_scratch_rows()
    assert len(rows) == 109
    files: dict[str, list[dict]] = {}
    for r in rows:
        p = current_path(r["legacy_file"])
        assert p.is_relative_to(ROOT) and p.is_file(), r["legacy_file"]
        if p not in files:
            with open(p, newline="") as fh:
                files[p] = list(csv.DictReader(fh))
        src = files[p][int(r["legacy_row"]) - 2]
        assert src == {k: json.loads(r["legacy_fields"]).get(k) for k in src}, r["evidence_id"]
    assert {p.relative_to(ROOT).parts[:4] for p in files} == {
        ("evidence", "provenance", "pilz", "bandwidth"),
        ("evidence", "provenance", "pilz", "wafer"),
    }


def test_pilz_call_is_registered_testimony_of_class_analyst():
    reg = E.read_testimony()
    r = reg["T-882b5fab56"]
    assert r["testimony"] and r["incentive_class"] == "analyst" and r["interested_party"] == "n" and r["source_key"] == "pilz-cts"
    s = E.b_source("PILZSMUG-010", "D", 0.002, 0.01, 0.03, "T-882b5fab56", "expert interview (one person, relayed)", register=reg)
    assert s.testimony and s.cls == "analyst" and not s.unlisted and not s.interested


def test_register_refuses_a_class_outside_the_b_classes(tmp_path):
    bad = tmp_path / "t.csv"
    bad.write_text(",".join(E.TESTIMONY_COLUMNS) + "\nS,k,true,expert,n,x\n")
    with pytest.raises(ValueError):
        E.read_testimony(bad)
