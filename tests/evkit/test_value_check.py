"""The ported trial t1b (pipeline.evkit.value_check): numbers not in their own quote, strict rules."""

import json

import pandas as pd

from pipeline.evkit.value_check import classify, main

COLS = ["evidence_id", "grade", "quote", "quote_en", "value", "low", "high", "derivation", "depends_on", "source_id", "legacy_fields"]


def _rows(*rows):
    return pd.DataFrame([dict(zip(COLS, r)) for r in rows], columns=COLS).fillna("")


def _ev():
    return _rows(
        ("A1", "A", "capacity reached 40,000 wafers per month", "", "40000", "", "", "", "", "S-1", ""),
        ("A2", "A", "utilisation of 95.8%", "", "0.958", "", "", "", "", "S-1", ""),  # percent -> fraction
        ("A3", "A", "revenue of $1.2 billion", "", "1200000000", "", "", "", "", "S-1", ""),  # as written
        ("A4", "A", "about 4.5% at most", "", "", "0.5", "4.5", "", "", "S-2", ""),  # 0.5 nowhere: absent
        ("A5", "B", "from 17 to 31 October", "", "14", "", "", "31 - 17", "", "S-2", ""),  # declared derivation
        ("A6", "C", "[table row]", "", "3", "", "", "", "", "S-2", ""),  # bracketed: skipped
        ("A7", "A", "about 4.5%", "", "4.4", "", "", "", "", "S-2", ""),  # no tolerance
        ("A8", "A", "about 4.5% ... only about 0.5%", "", "", "0.5", "4.5", "", "A4", "S-2", json.dumps({"supersedes": "A4"})),
        ("A9", "A", "about 4.5%", "", "4.4", "", "", "", "A7", "S-2", json.dumps({"supersedes": "A7"})),  # superseding is not a derivation
        ("A10", "A", "a quote", "", "", "", "", "", "", "S-2", ""),  # no number: skipped
    )


def test_statuses():
    out = classify(_ev(), in_force_only=False).set_index("evidence_id")
    assert out.loc["A1", "status"] == "in quote" and out.loc["A1", "scale"] == "none"
    assert out.loc["A2", "scale"] == "percent->fraction"
    assert out.loc["A3", "status"] == "in quote"
    assert out.loc["A4", "status"] == "absent"
    assert out.loc["A5", "status"] == "derived"
    assert "A6" not in out.index and "A10" not in out.index
    assert out.loc["A7", "status"] == "absent"
    assert out.loc["A8", "status"] == "in quote"
    assert out.loc["A9", "status"] == "absent"


def test_in_force_and_derivations():
    d = pd.DataFrame({"param_id": ["p.x", "p.y"], "evidence_ids": ["A4;A1", "A8"]})
    out = classify(_ev(), d).set_index("evidence_id")
    assert "A4" not in out.index and "A7" not in out.index  # superseded by A8 / A9
    assert out.loc["A1", "derivations"] == "p.x" and out.loc["A8", "derivations"] == "p.y"
    assert bool(out.loc["A8", "in_force"])
    full = classify(_ev(), d, in_force_only=False).set_index("evidence_id")
    assert not bool(full.loc["A4", "in_force"]) and full.loc["A4", "derivations"] == "p.x"


def test_cli_writes_the_absent_rows(tmp_path):
    ev, der, out = tmp_path / "e.csv", tmp_path / "d.csv", tmp_path / "w.csv"
    _ev().to_csv(ev, index=False)
    pd.DataFrame({"param_id": ["p.x"], "evidence_ids": ["A1"]}).to_csv(der, index=False)
    assert main(["--evidence", str(ev), "--derivations", str(der), "--out", str(out), "--all"]) == 0
    w = pd.read_csv(out, dtype=str, keep_default_na=False)
    assert sorted(w.evidence_id) == ["A4", "A7", "A9"]
