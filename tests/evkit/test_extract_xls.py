"""D-RS-XLS-01: evkit reads legacy Excel (.xls) as "<sheet>!<cell>: value" lines; every other payload takes the path it took
before. The workbook is synthetic (tests/evkit/xls_fixture.py), never a private capture."""

from __future__ import annotations

import gzip
import json

import pytest

pytest.importorskip("xlrd")

from pipeline.evkit import extract as X  # noqa: E402
from pipeline.evkit.locate import find_quote  # noqa: E402

from .xls_fixture import _cfb, make_xls  # noqa: E402

BOOK = {
    "1": [["商品信息模板"], ["*项序号", "*产品名称", "*数量", "*简要技术规格", "备注"], [1, "光刻机1", 3, "详见第八章技术规格", None]],
    "Other": [[None, 2.5, True, ("date", 45292)]],
}


def test_xls_is_flattened_per_sheet():
    d = X.extract(make_xls(BOOK), "application/vnd.ms-excel", "http://example.org/a.xls")
    assert d.kind == "xls" and d.warnings == []
    assert [s.locator for s in d.segments] == ["xls:1", "xls:Other"]
    assert d.segments[0].text.splitlines() == [
        "1!A1: 商品信息模板",
        "1!A2: *项序号",
        "1!B2: *产品名称",
        "1!C2: *数量",
        "1!D2: *简要技术规格",
        "1!E2: 备注",
        "1!A3: 1",
        "1!B3: 光刻机1",
        "1!C3: 3",
        "1!D3: 详见第八章技术规格",
    ]
    assert d.segments[1].text.splitlines() == ["Other!B1: 2.5", "Other!C1: TRUE", "Other!D1: 2024-01-01T00:00:00"]


def test_xls_detected_by_signature_not_by_content_type():
    assert X.extract(make_xls(BOOK)).kind == "xls"


def test_locator_places_cell_quotes_and_the_quantity():
    d = X.extract(make_xls(BOOK), "application/vnd.ms-excel")
    assert find_quote(d, "详见第八章技术规格").status == "exact"
    assert find_quote(d, "光刻机1").status == "too thin"  # the bare cell is too short to locate
    row = find_quote(d, "1!B3: 光刻机1 1!C3: 3 1!D3: 详见第八章技术规格")  # the item row: name, quantity, specification
    assert row.status == "normalised" and row.locator == "xls:1"
    assert find_quote(d, "1!B3: 光刻机1 1!C3: 4 1!D3: 详见第八章技术规格").status not in ("exact", "normalised", "fuzzy")


def test_ole2_file_that_is_not_a_workbook_takes_the_old_path():
    doc = _cfb(b"\x00" * 600, name="WordDocument")  # an OLE2 container with no Workbook stream (a .doc, say)
    with pytest.raises(ValueError):
        X.flatten_xls(doc)
    d = X.extract(doc, "application/msword")
    assert d.kind == "html"
    assert [(s.text, s.locator) for s in d.segments] == [(s.text, s.locator) for s in X._html(doc, "application/msword").segments]


@pytest.mark.parametrize(
    "data,ct,url",
    [
        (b"<html><body><p>China imported 1,234 tools in 2024.</p></body></html>", "text/html", "http://e.org/a"),
        (json.dumps({"a": [1, {"b": "x"}]}).encode(), "application/json", ""),
        (b"a,b\n1,2\n", "text/csv", "http://e.org/a.csv"),
        (b"<?xml version='1.0'?><r><v>3</v></r>", "application/xml", ""),
        (b"plain text, no type", "", ""),
        (gzip.compress(b"<html>x</html>"), "", ""),
        (b"\xd0\xcf\x11", "application/vnd.ms-excel", "a.xls"),  # a truncated signature is not OLE2
    ],
)
def test_other_payloads_never_reach_the_xls_reader(monkeypatch, data, ct, url):
    before = X.extract(data, ct, url)

    def boom(_):
        raise AssertionError("the .xls reader was called")

    monkeypatch.setattr(X, "_xls", boom)
    monkeypatch.setattr(X, "flatten_xls", boom)
    after = X.extract(data, ct, url)
    assert (before.kind, [(s.text, s.locator, s.page) for s in before.segments], before.warnings) == (
        after.kind,
        [(s.text, s.locator, s.page) for s in after.segments],
        after.warnings,
    )


def test_quote_check_reads_xls_as_evkit_does(tmp_path):
    from pipeline.evidence import quote_check as Q

    p = tmp_path / "payload.xls"
    p.write_bytes(make_xls(BOOK))
    text = Q.extract(p)
    assert "1!B3: 光刻机1\n1!C3: 3" in text
    assert Q.find("详见第八章技术规格", text)[0] == "exact"
    assert "-xls1-" in Q.cache_path(p).name
    q = tmp_path / "page.html"
    q.write_bytes(b"<html><body>x</body></html>")
    assert "-xls" not in Q.cache_path(q).name


# ---- D-RS-XLS-01b (XL-R1-01..04) --------------------------------------------------------------------------------------------
LOT2 = {
    "1": [["商品信息模板"], ["*项序号", "*产品名称", "*数量", "*简要技术规格", "备注"], [1, "光刻机2", 10, "详见第八章技术规格", None]],
    "模版所属分类": [["说明"]],
}
TRUE2 = "1!B3: 光刻机2 1!C3: 10 1!D3: 详见第八章技术规格"


def test_cell_text_and_sheet_names_are_escaped():  # XL-R1-03
    d = X.extract(make_xls({"S!x": [["a\nS!Z9: 99", "back\\slash\r"]], "it's": [[1]], " sp": [[2]]}))
    assert d.segments[0].text == "'S!x'!A1: a\\nS!Z9: 99\n'S!x'!B1: back\\\\slash\\r"  # one line per cell
    assert d.segments[1].text == "'it''s'!A1: 1" and d.segments[2].text == "' sp'!A1: 2"
    assert X.xls_sheet("1") == "1" and X.xls_escape("光刻机1") == "光刻机1"  # plain names and values unchanged


def test_number_guard_reads_cell_values_only():  # XL-R1-01 (a)
    from pipeline.evkit.locate import xls_mask, xls_sheets

    d = X.extract(make_xls({"193nm": [["x", 5]]}))
    assert xls_mask(d.segments[0].text, xls_sheets(d)) == "###nm!A#: x\n###nm!B#: 5"
    d2 = X.extract(make_xls(LOT2))
    assert find_quote(d2, TRUE2).status in ("exact", "normalised")
    assert find_quote(d2, "1!B3: 光刻机2 1!C3: 3 1!D3: 详见第八章技术规格").status not in ("exact", "normalised", "fuzzy")


def test_xls_cell_check():  # XL-R1-01 (c)
    from pipeline.evkit.locate import xls_quote_problems

    d = X.extract(make_xls(LOT2))
    assert xls_quote_problems(d, TRUE2, ["10", "", ""]) == []
    assert xls_quote_problems(d, TRUE2, ["", "", ""]) == []
    assert any("quoted whole" in p for p in xls_quote_problems(d, "1!B3: 光刻机2 1!C3: 1", ["1"]))  # a truncated cell
    assert any("not a numeric cell" in p for p in xls_quote_problems(d, TRUE2, ["99"]))
    assert any("not a numeric cell" in p for p in xls_quote_problems(d, "详见第八章技术规格", ["10"]))  # no cell quoted
    assert any("not a cell" in p for p in xls_quote_problems(d, "1!C9: 10", ["10"]))
    assert any("inside a cell" in p for p in xls_quote_problems(d, "机2 1!C3: 10", ["10"]))


def _gate(tmp_path, data: bytes, quote: str, value: str) -> list[str]:
    import hashlib

    from pipeline.evidence.ingest import Claim, capture_problems
    from pipeline.evkit.capture import Store, external_capture

    store = Store(tmp_path / "store")
    f = tmp_path / "t.xls"
    f.write_bytes(data)
    url = "http://example.org/t.xls"
    cap = external_capture(store, f, url, hashlib.sha256(data).hexdigest(), "2026-12-06", "test", content_type="application/vnd.ms-excel")
    c = Claim(claim_id="X-1", quantity="tools", grade="A", url=url, quote=quote, value=value, capture_id=cap.capture_id)
    errs, warns = capture_problems(c, tmp_path / "store")
    return errs


@pytest.mark.parametrize(
    "quote,value,ok",
    [
        (TRUE2, "10", True),
        (TRUE2.replace("C3: 10", "C3: 1"), "1", False),  # 10 -> 1 on sheet '1' (the review's probe)
        (TRUE2.replace("C3: 10", "C3: 3"), "3", False),
        ("1!B3: 光刻机2 1!C3: 1", "1", False),  # truncated cell
        (TRUE2, "99", False),  # value not in the quote
        (TRUE2, "1", False),
    ],
)
def test_ingest_gate_on_xls(tmp_path, quote, value, ok):
    errs = _gate(tmp_path, make_xls(LOT2), quote, value)
    assert (errs == []) is ok, errs


def test_item_rows_counted_on_every_sheet():  # XL-R1-02
    import io

    import xlrd

    from pipeline.restructure.xls_check import item_rows

    head = ["*项序号", "*产品名称", "*数量", "*简要技术规格"]

    def rows(book):
        return item_rows(xlrd.open_workbook(file_contents=make_xls(book), logfile=io.StringIO()))

    assert rows({"1": [head, [1, "光刻机", 1, "x"]], "n": [["说明"]]}) == [("1", 1)]
    assert len(rows({"1": [head, [1, "光刻机", 1, "x"], ["二", "光刻机", 2, "y"]]})) == 2  # text sequence number
    assert len(rows({"1": [head, [1, "光刻机", 1, "x"], [None, "光刻机", 2, None]]})) == 2  # blank sequence number
    assert len(rows({"1": [head, [1, "光刻机", 1, "x"]], "2": [head, [1, "光刻机", 4, "z"]]})) == 2  # a table on sheet 2
    assert len(rows({"1": [head, [1, "光刻机", 1, "x"]], "2": [["数", 4]]})) == 2  # a number on a sheet without header


def test_cache_tag_tests_ole2_after_gunzip(tmp_path):  # XL-R1-04
    from pipeline.evidence import quote_check as Q

    p = tmp_path / "payload.xls"
    p.write_bytes(gzip.compress(make_xls(BOOK)))
    assert "-xls1-" in Q.cache_path(p).name
    assert "1!B3: 光刻机1" in Q.extract(p)


# ---- D-RS-XLS-01d (XL-R2-01/02) -----------------------------------------------------------------------------------------------
def test_value_must_sit_under_a_quantity_header():  # XL-R2-01
    from pipeline.evkit.locate import xls_quote_problems

    d = X.extract(make_xls(LOT2))
    p = xls_quote_problems(d, "1!A3: 1 1!B3: 光刻机2", ["1"])  # 1 is the item number (项序号), not the quantity
    assert p and "1!A3" in p[0] and "quantity header" in p[0]
    assert xls_quote_problems(d, "1!A3: 1 1!B3: 光刻机2 1!C3: 10", ["10"]) == []
    assert any("not a numeric cell" in x for x in xls_quote_problems(d, TRUE2, ["10.0000000001"]))  # whole numbers: exact
    d2 = X.extract(make_xls({"s": [["Quantity (units)"], [2.5]]}))
    assert xls_quote_problems(d2, "s!A2: 2.5", ["2.5"]) == []
    assert xls_quote_problems(d2, "s!A2: 2.5", ["2.5000000000001"]) == []  # non-integers: abs_tol 1e-9
    assert xls_quote_problems(d2, "s!A2: 2.5", ["2.6"]) != []


def test_ingest_gate_refuses_the_item_number_as_quantity(tmp_path):
    assert _gate(tmp_path, make_xls(LOT2), "1!A3: 1 1!B3: 光刻机2", "1")


def test_sheet_names_with_line_breaks_round_trip():  # XL-R2-02
    from pipeline.evkit.locate import xls_cells

    names = ["nl\nname", "cr\rx", "tab\tx", "back\\slash", "it's", "S!x", " sp", "plain"]
    book = {n: [["a", 1], ["b\nc", 2.5]] for n in names}
    d = X.extract(make_xls(book))
    for seg in d.segments:
        assert len(seg.text.split("\n")) == 4  # one line per cell
    cells = xls_cells(d)
    assert len(cells) == 4 * len(names)
    assert all(cells[(n, "A1")] == "a" and cells[(n, "B2")] == "2.5" for n in names)
    assert X.xls_sheet("nl\nname") == "'nl\\nname'" and X.xls_sheet("back\\slash") == "'back\\\\slash'"
