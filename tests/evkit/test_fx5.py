"""Hill-climb FX5: evkit refuses a bad verdict mapping at verdict time, reads CSV rows' numbers, and audits unique captures."""

import json

import pytest

from pipeline.evkit.ledger import Ledger
from pipeline.evkit.locate import numbers

from .test_cli_e2e import _needs_human_setup, run


def test_verdict_refuses_a_mapping_ingest_would_refuse(tmp_path, monkeypatch):
    """Hill-climb FX5: a unit factor outside UNIT_FACTORS ("x / 8") is refused when the verdict is written, by the rule propose uses
    (mapped_bounds -> safe_eval) and with its message; "x / 4" is accepted. Nothing is written for a refused verdict."""
    camp, h = _needs_human_setup(tmp_path, monkeypatch)
    vfile = camp / "verify" / "verdicts.jsonl"
    before = vfile.read_text()
    v = {
        "packet_id": "P3",
        "packet_sha": h["P3"],
        "status": "accepted",
        "grade": "B",
        "primary": False,
        "independence_key": "bulletin",
        "notes": "n",
        "mapping_expr": "x / 8",
    }
    for status in ("accepted", "needs-human"):  # a mapping on a verdict not (yet) accepted is checked too
        (tmp_path / "v.json").write_text(json.dumps({**v, "status": status}))
        with pytest.raises(SystemExit, match=r"verdict refused: constant 8 is not a unit factor"):
            run(tmp_path, "verdict", "camp", "v.json")
    (tmp_path / "v.json").write_text(json.dumps({**v, "mapping_expr": "x / 4", "mapped_low": 10}))  # bounds must follow from x
    with pytest.raises(SystemExit, match=r"verdict refused: .*mapped bound 10"):
        run(tmp_path, "verdict", "camp", "v.json")
    assert vfile.read_text() == before
    (tmp_path / "v.json").write_text(json.dumps({**v, "mapping_expr": "x / 4", "mapped_low": 11, "mapped_high": 11}))
    run(tmp_path, "verdict", "camp", "v.json")
    assert json.loads(vfile.read_text().splitlines()[-1])["mapping_expr"] == "x / 4"


def _read(s):
    return [(n.value, n.text) for n in numbers(s)]


def test_csv_row_numbers_are_read_field_by_field():
    """A customs row: a comma followed by digits that are not one three-digit group is a field boundary, not a thousands mark."""
    assert _read("2024,84862041,China,0.443") == [(2024.0, "2024"), (84862041.0, "84862041"), (0.443, "0.443")]
    assert _read("China,5,7,0.3") == [(5.0, "5"), (7.0, "7"), (0.3, "0.3")]  # short fields beside another field
    assert _read("3,2024") == [(3.0, "3"), (2024.0, "2024")]
    assert _read("1,234,567,2024") == []  # FX6: grouped number then year, or four fields: ambiguous, so nothing
    assert _read("Oct 10,2024") == [(10.0, "10"), (2024.0, "2024")]
    assert _read("2023\uff0c2024\uff0c2025\u5e74") == [(2023.0, "2023"), (2024.0, "2024"), (2025.0, "2025")]
    assert _read("5,10, and 15") == [(5.0, "5"), (10.0, "10"), (15.0, "15")]


def test_csv_split_never_invents_a_number():
    """Hill-climb FX6 (VM 2a): decimal commas, 4-digit (万) grouping, glued footnotes and malformed groupings read nothing."""
    for s in (
        "growth 3,14159",
        "1,2345 EUR",
        "1234,56",
        "\u4ea7\u80fd12,3456\u4e07\u7247",
        "12,2024\u4e07",
        "sales 45,0001",
        "1,000,0000",
        "\u20a91,234,5678",
        "2024,05,01",
        "growth 3,14159, then",
        "x,5,84862041,China",
    ):
        assert _read(s) == [], s


def test_year_before_a_number():
    """Hill-climb FX6: a year glued to the next number by a comma reads as the year and that number, grouped or not."""
    assert _read("In 2023,1,234 units") == [(2023.0, "2023"), (1234.0, "1,234")]
    assert _read("in 2024,45% of") == [(2024.0, "2024"), (45.0, "45")]
    assert [n.percent for n in numbers("in 2024,45% of")] == [False, True]
    assert _read("2024,0.443") == [(2024.0, "2024"), (0.443, "0.443")]


def test_grouped_numbers_still_read_whole():
    assert _read("1,234,567") == [(1234567.0, "1,234,567")]
    assert _read("Sales of 12,34,567.8 units and USD 1,234.5 million") == [(1234567.8, "12,34,567.8"), (1234.5, "1,234.5")]
    assert _read("in 2024, 2025 and 2026") == [(2024.0, "2024"), (2025.0, "2025"), (2026.0, "2026")]
    assert _read("Total 1,23 units") == [] and _read("40,000,0") == [] and _read("12,5,7") == []  # malformed, no CSV context


def test_audit_counts_unique_captures(tmp_path):
    """One capture logged under two queries is one capture; the result count is reported beside it."""
    L = Ledger(tmp_path / "c.jsonl")
    L.plan("p", {"low": 1}, "a", "b", ["corpus: q"], ["filings"], "10 dry queries")
    for q in ("q1", "q2"):
        L.query(q, "openalex", "x", 2, True)
        L.result(q, "https://example.org/a", "", "captured", "C-aaa")
    L.result("q2", "https://example.org/b", "", "captured", "C-bbb")
    L.result("q2", "https://example.org/c", "", "irrelevant")
    a = L.audit()
    assert a["captured"] == 2 and a["captured_results"] == 3 and a["results"] == 4


def test_audit_captured_ignores_other_dispositions_with_ids(tmp_path):
    """Hill-climb FX6 (VM 2c): seen, irrelevant and blocked results that carry capture ids are not captures."""
    L = Ledger(tmp_path / "c.jsonl")
    L.plan("p", {"low": 1}, "a", "b", ["corpus: q"], ["filings"], "10 dry queries")
    L.query("q1", "openalex", "x", 5, True)
    L.result("q1", "https://example.org/a", "", "captured", "C-aaa")
    L.result("q1", "https://example.org/b", "", "seen", "C-bbb")
    L.result("q1", "https://example.org/c", "", "irrelevant", "C-ccc")
    L.result("q1", "https://example.org/d", "", "blocked", "C-ddd")
    L.result("q1", "https://example.org/a", "", "seen", "C-aaa")
    a = L.audit()
    assert a["captured"] == 1 and a["captured_results"] == 1 and a["results"] == 5 and a["seen"] == 2


def test_verdict_refuses_unknown_packet_and_any_mapping_error(tmp_path, monkeypatch):
    """Hill-climb FX6 (VM 2b): a verdict naming no filed packet is refused; a mapping that fails with an error other than
    ValueError (here a SyntaxError) is refused with a message, not a traceback. Nothing is written either way."""
    camp, h = _needs_human_setup(tmp_path, monkeypatch)
    vfile = camp / "verify" / "verdicts.jsonl"
    before = vfile.read_text()
    v = {
        "packet_id": "P3",
        "packet_sha": "0" * 64,
        "status": "accepted",
        "grade": "B",
        "primary": False,
        "independence_key": "bulletin",
        "notes": "n",
        "mapping_expr": "x / 4",
    }
    (tmp_path / "v.json").write_text(json.dumps(v))
    with pytest.raises(SystemExit, match=r"verdict refused: packet_sha 0+ is not a packet of"):
        run(tmp_path, "verdict", "camp", "v.json")
    for status in ("accepted", "needs-human"):
        (tmp_path / "v.json").write_text(json.dumps({**v, "packet_sha": h["P3"], "status": status, "mapping_expr": "x +"}))
        with pytest.raises(SystemExit, match=r"verdict refused: SyntaxError"):
            run(tmp_path, "verdict", "camp", "v.json")
    assert vfile.read_text() == before
