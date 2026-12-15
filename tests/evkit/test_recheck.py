"""EVKIT 3.1 machinery: the regenerated worklists (gzip-aware completeness), the restating of whitespace-damaged quotes, and the
re-check's numbers and ids. Nothing here touches the network."""

from __future__ import annotations

import gzip

import pandas as pd

from pipeline.evkit.extract import extract
from pipeline.evkit.locate import find_quote
from pipeline.evkit.recheck import forms, next_id, numbers_missing
from pipeline.evkit.requote import fragments, restate
from pipeline.evkit.worklists import decoded

TABLE = (
    "<html><body><p>The total number of payroll and temporary employees as of December 31 in FTEs per sector was:</p>"
    "<table><tr><td>Year ended December 31 (in FTE)</td><td>2019</td><td>2020</td><td>2021</td></tr>"
    "<tr><td>Customer Support</td><td>5,953</td><td>6,429</td><td>7,485</td></tr>"
    "<tr><td>Total</td><td>24,900</td><td>28,073</td><td>32,016</td></tr></table>"
    "<p>Electronic equipment ​ 3 - 5 years</p></body></html>"
)


def _text() -> str:
    from bs4 import BeautifulSoup

    return BeautifulSoup(TABLE, "lxml").get_text(" ")


def test_gzip_payload_is_judged_on_its_decoded_bytes():
    """The kit flagged 13 complete pages as truncated because it read gzip-encoded payloads (stored as served) without decoding."""
    whole = gzip.compress(TABLE.encode())
    data, warn = decoded(whole)
    assert data == TABLE.encode() and warn == []
    data, warn = decoded(whole[: len(whole) // 2])
    assert warn and "ends before its stream does" in warn[0]


def test_restate_cells_run_together_keeps_every_number():
    text = _text()
    q = "Year ended December 31 (in FTE)201920202021Customer Support5,9536,4297,485 ... Total24,90028,07332,016"
    new = restate(q, text)
    assert new == "Year ended December 31 (in FTE) 2019 2020 2021 Customer Support 5,953 6,429 7,485 ... Total 24,900 28,073 32,016"
    assert find_quote(extract(TABLE.encode(), "text/html"), new).status in ("exact", "normalised")


def test_restate_refuses_a_changed_digit_and_drops_notes():
    text = _text()
    assert restate("Customer Support5,9536,4297,486", text) is None
    assert fragments("China7,251.8 [2023] 48.6 | 'Total 1' ... x") == ["China7,251.8 48.6", "Total 1", "x"]


def test_restate_ignores_zero_width_characters_and_joins_contiguously():
    text = _text()
    assert restate("Electronic equipment 3-5 years", text) == "Electronic equipment 3 - 5 years"
    assert restate("Customer Support5,953 ... 7,485", text, contiguous=200) == "Customer Support 5,953 6,429 7,485"
    assert restate("Customer Support5,953 ... 7,485", text, contiguous=5) is None


def test_numbers_and_ids():
    assert {"29.8", "0.298"} <= forms(0.298) and "4,210" in forms(4210)
    row = pd.Series(dict(value="0.298", low="", high="", value_text="4210 (2016); 1000 t"))
    assert numbers_missing(row, "share 29.8 % of 4,210 FTE (2016), 1000吨") == []
    assert numbers_missing(row, "nothing here") == ["0.298", "4210", "2016", "1000"]
    assert next_id("W2-038", {"W2-038"}) == "W2-038-c1"
    assert next_id("Q4-3-006-c1", {"Q4-3-006-c2"}) == "Q4-3-006-c3"
