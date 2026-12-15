"""Regression tests from the independent review of 2026-10-22: every attack it found must now fail, and legitimate
claims built the same way must still pass (controls), so the gate is not simply refusing everything."""

import hashlib
import io
import json

import pytest

from pipeline.evkit.capture import Store, manual_capture
from pipeline.evkit.claims import ClaimPacket, verify_packet
from pipeline.evkit.hillclimb import GradedClaim, Verdict, canonical_key, mapped_bounds, range_rule

FILL = "<p>Background paragraph about supply chains and fabs. </p>" * 40


@pytest.fixture
def mk(tmp_path):
    st = Store(tmp_path / "s")
    n = [0]

    def cap(html, url=None):
        n[0] += 1
        f = tmp_path / f"p{n[0]}.html"
        f.write_text("<html><body><article>" + html + "</article>" + FILL + "</body></html>")
        return manual_capture(st, f, url or f"https://example.org/r{n[0]}", "test")

    return st, cap


def gate(st, c, quote, **kw):
    base = dict(
        packet_id="x",
        target_parameter="p",
        quantity="q",
        unit="u",
        as_of="2025",
        capture_id=c.capture_id,
        quote=quote,
        source_type="news",
        provenance="independent",
        extractor="a",
    )
    base.update(kw)
    return verify_packet(ClaimPacket(**base), st)


SRC = "<p>China's share of global gallium refining capacity rose 15% to 40 tonnes per year in 2025, the ministry said.</p>"


def test_controls_pass(mk):
    st, cap = mk
    c = cap(SRC)
    assert gate(st, c, "share of global gallium refining capacity rose 15% to 40 tonnes per year in 2025", value=40).passed
    assert gate(st, c, "global gallium refining capacity rose 15% to 40 tonnes", value=0.15, scale="percent->fraction").passed
    g = gate(st, c, "share of global gallium refneing capacity rose 15% to 40 tonnes per year in 2025", value=40)
    assert g.passed and g.quote_status == "fuzzy"  # a typo is forgiven, numbers identical


@pytest.mark.parametrize(
    "quote,value",
    [
        ("share of global gallium refining capacity rose 5% to 40 tonnes per year in 2025", 5),  # dropped leading digit
        ("share of global gallium refining capacity rose 15% to 4.0 tonnes per year in 2025", 4.0),  # moved decimal
    ],
)
def test_fuzzy_never_forgives_numbers(mk, quote, value):
    st, cap = mk
    g = gate(st, cap(SRC), quote, value=value)
    assert not g.passed and g.quote_status in ("meaning differs", "not found")


def test_no_tolerance_on_read_numbers(mk):
    st, cap = mk
    c = cap("<p>The company reported total shipments of 12,500 lithography units during fiscal year 2025.</p>")
    assert gate(st, c, "reported total shipments of 12,500 lithography units", value=12500).passed
    assert not gate(st, c, "reported total shipments of 12,500 lithography units", value=12560).passed


def test_sign_kept(mk):
    st, cap = mk
    c = cap("<p>Output at the fab changed by -5% in 2025 compared with the prior year.</p>")
    assert gate(st, c, "Output at the fab changed by -5% in 2025", value=-5).passed
    assert not gate(st, c, "Output at the fab changed by -5% in 2025", value=5).passed


@pytest.mark.parametrize("value", [0.5, 1 / 3, 0.25])
def test_no_shares_from_ordinal_words(mk, value):
    st, cap = mk
    c = cap("<p>In the first half of 2025 the fab ran at reduced output; one line was idle in the third quarter.</p>")
    assert not gate(st, c, "In the first half of 2025 the fab ran at reduced output; one line was idle in the third quarter", value=value).passed


def test_unit_k_is_not_thousand(mk):
    st, cap = mk
    c = cap("<p>The plant uses 5 kg of germanium per batch in 2025 according to the operator.</p>")
    assert not gate(st, c, "The plant uses 5 kg of germanium per batch in 2025", value=5000).passed
    assert not gate(st, c, "The plant uses 5 kg of germanium per batch in 2025", value=5000, scale="as-written").passed


def test_formula_cannot_invent(mk):
    st, cap = mk
    c = cap(SRC)
    q = "share of global gallium refining capacity rose 15% to 40 tonnes per year in 2025"
    assert not gate(st, c, q, value=0.37, formula=dict(expr="a*0+0.37", inputs={"a": 40}, rationale="x")).passed
    assert not gate(st, c, q, value=40, low=0, high=1e6, formula=dict(expr="a", inputs={"a": 40}, rationale="x")).passed
    assert not gate(st, c, q, value=40, low=0, high=1e6).passed
    assert gate(st, c, q, value=40 / 4, formula=dict(expr="a / 4", inputs={"a": 40}, rationale="per quarter")).passed


def test_schema_rejects_nan_bad_dates_unknown_scale():
    base = dict(
        packet_id="x",
        target_parameter="p",
        quantity="q",
        unit="u",
        capture_id="C-x",
        quote="q" * 30,
        source_type="news",
        provenance="independent",
        extractor="a",
    )
    for bad in (dict(value=float("nan"), as_of="2025"), dict(value=1, as_of="2025-99-99"), dict(value=1, as_of="2025", scale="any-power-of-1000")):
        with pytest.raises(ValueError):
            ClaimPacket(**base, **bad)


def test_no_stitching_and_no_bare_numbers(mk):
    st, cap = mk
    c = cap("<p>Germany produced 2025 widgets.</p><p>Unrelated: our office has 35 staff.</p>" + FILL + "<p>China market share discussion follows.</p>")
    assert not gate(st, c, "Germany ... 2025 ... 35", value=35).passed
    assert not gate(st, cap(SRC), "40", value=40).passed
    assert not gate(st, cap(SRC), "...", value=40).passed


def test_superscript_footnote_is_not_a_digit(mk):
    st, cap = mk
    c = cap("<p>Installed capacity was 45³ units in 2025 per the annual bulletin of the ministry.</p>")
    assert not gate(st, c, "Installed capacity was 453 units in 2025", value=453).passed
    assert gate(st, c, "Installed capacity was 45 units in 2025", value=45).passed


def test_table_cells_do_not_merge(mk):
    st, cap = mk
    c = cap("<table><tr><td>Installed base of immersion scanners at year end 2025</td><td>4</td><td>210</td></tr></table>")
    assert not gate(st, c, "Installed base of immersion scanners at year end 2025 4210", value=4210).passed


def test_tampered_capture_detected(mk):
    st, cap = mk
    c = cap("<p>Exports were 100 tonnes in 2025 according to customs statistics published in March.</p>")
    d = st.dir_for(c.capture_id)
    pp = next(d.glob("payload.*"))
    new = pp.read_bytes().replace(b"100", b"900")
    pp.write_bytes(new)
    j = json.loads((d / "capture.json").read_text())
    j["payload_sha256"] = hashlib.sha256(new).hexdigest()
    (d / "capture.json").write_text(json.dumps(j))
    from warcio.warcwriter import WARCWriter

    buf = io.BytesIO()
    w = WARCWriter(buf, gzip=True)
    w.write_record(w.create_warc_record(c.url, "resource", payload=io.BytesIO(new), warc_content_type="text/html"))
    (d / "capture.warc.gz").write_bytes(buf.getvalue())
    assert not gate(st, c, "Exports were 900 tonnes in 2025 according to customs", value=900).passed


def test_manual_capture_flagged(mk):
    st, cap = mk
    c = cap(
        "<p>Net sales to China were 99 billion euros in 2025, the company said in its filing.</p>",
        url="https://www.sec.gov/Archives/edgar/data/0000937966/fake.htm",
    )
    g = gate(st, c, "Net sales to China were 99 billion euros in 2025", value=99, provenance="official", source_type="company filing")
    assert any("MANUAL" in f for f in g.flags)


def gc(i, g, lo, hi, key, primary=False):
    return GradedClaim(i, g, lo, hi, key, primary)


def test_range_rule_review_cases():
    assert range_rule(0.1, 0.3, 0.6, [gc("a", "B", 0.3, 0.35, "TrendForce 2026-03"), gc("b", "B", 0.31, 0.36, "trendforce 2026-03 ")]).action != "narrow"
    with pytest.raises(ValueError):
        canonical_key("  ")
    p = range_rule(0.1, 0.3, 0.9, [gc("a", "A", 0.2, 0.2, "k", True), gc("b", "A", 0.6, 0.6, "j", True)])
    assert p.conflicts and p.action != "narrow"
    p = range_rule(0.1, 0.3, 0.6, [gc("a", "A", 0.25, 0.25, "k", True)])
    assert p.action == "needs margin" and (p.low, p.high) == (0.1, 0.6)
    p = range_rule(0.1, 0.3, 0.6, [gc("a", "A", 0.25, 0.25, "k", True)], point_margin=0.2)
    assert p.action == "narrow" and abs(p.low - 0.2) < 1e-12 and abs(p.high - 0.3) < 1e-12
    assert range_rule(0.2, 0.3, 0.4, [gc("a", "A", 0.0, 0.9, "k", True)]).action == "widen"
    assert range_rule(0.1, 0.3, 0.6, [gc("a", "C", 0.3, 0.3, "k"), gc("b", "C", 0.31, 0.31, "j")]).action == "unchanged"
    # existing evidence stays in play: a new A claim cannot erase what justified the current range
    p = range_rule(0.1, 0.3, 0.6, [gc("new", "A", 0.4, 0.45, "k", True)], existing=[gc("old", "A", 0.1, 0.2, "j", True)])
    assert p.conflicts and p.action != "narrow"


def test_verdict_strict_and_mapping_checked():
    v = dict(packet_id="x", packet_sha="h", status="accepted", grade="B", primary="false", independence_key="k", notes="n")
    with pytest.raises(ValueError):
        Verdict(**v)  # "false" string is not a boolean
    ok = Verdict(**{**v, "primary": False, "mapping_expr": "x / 100", "mapped_low": 0.4, "mapped_high": 0.4})
    assert mapped_bounds({"value": 40}, ok) == (0.4, 0.4)
    bad = Verdict(**{**v, "primary": False, "mapped_low": 0.9, "mapped_high": 0.9})
    with pytest.raises(ValueError):
        mapped_bounds({"value": 40}, bad)  # a free number is not a mapping


# ---- second review (2026-10-22) -------------------------------------------------------------------------------
@pytest.mark.parametrize(
    "src,quote,value",
    [
        ("<p>In total 1,250 units were sold in the plant in 2024 under the scheme.</p>", "250 units were sold in the plant in 2024", 250),
        ("<p>Output grew 15% compared with the prior year at the main fab.</p>", "5% compared with the prior year at the main fab", 5),
        ("<p>Margins moved -5% for the sector over the period studied.</p>", "5% for the sector over the period studied", 5),
        ("<p>Output in 2024 were 37 tonnes at the refinery, said the bureau.</p>", "024 were 37 tonnes at the refinery", 24),
    ],
)
def test_exact_match_respects_number_boundaries(mk, src, quote, value):
    st, cap = mk
    assert not gate(st, cap(src), quote, value=value).passed


def test_formula_cannot_manufacture_constants(mk):
    st, cap = mk
    c = cap("<p>The survey counted 37 fabs operating immersion scanners in 2025 across the country.</p>")
    q = "The survey counted 37 fabs operating immersion scanners in 2025"
    for expr, val in (("a - a + (7*12 - a/a)/100", 0.83), ("a ** ((a/a)/(3+3))", 1.83), ("a - a + 12", 12)):
        assert not gate(st, c, q, value=val, formula=dict(expr=expr, inputs={"a": 37}, rationale="x")).passed
    assert gate(st, c, q, value=37 / 4, formula=dict(expr="a / 4", inputs={"a": 37}, rationale="per quarter")).passed


@pytest.mark.parametrize(
    "src,quote,value,scale",
    [
        (
            "<p>The ministry reported exports of 1.2 million tonnes of refined product in 2025.</p>",
            "reported exports of 1.2 billion tonnes of refined product in 2025",
            1.2e9,
            "as-written",
        ),
        (
            "<p>The report lists five companies that supply the critical component in 2025.</p>",
            "The report lists fifty companies that supply the critical component in 2025",
            50,
            "none",
        ),
        (
            "<p>Shipments in Q1 2024 reached 12 systems for the domestic customer base.</p>",
            "Shipments in Q3 2024 reached 12 systems for the domestic customer base",
            12,
            "none",
        ),
    ],
)
def test_fuzzy_keeps_scale_words_number_words_labels(mk, src, quote, value, scale):
    st, cap = mk
    assert not gate(st, cap(src), quote, value=value, scale=scale).passed


def test_elision_cannot_drop_negation(mk):
    st, cap = mk
    c = cap("<p>The ministry of commerce does not expect exports to grow by 30% in 2024, an official said.</p>")
    assert not gate(st, c, "The ministry of commerce does ... expect exports to grow by 30% in 2024", value=30).passed


def test_cjk_compound_scales(mk):
    st, cap = mk
    c = cap("<p>该项目总投资3千万元，预计2026年建成，年产能1.5万亿元。设备重5千克。</p>")
    assert gate(st, c, "该项目总投资3千万元，预计2026年建成", value=3e7, scale="as-written").passed
    assert not gate(st, c, "该项目总投资3千万元，预计2026年建成", value=3000, scale="as-written").passed
    assert not gate(st, c, "预计2026年建成，年产能1.5万亿元。设备重5千克", value=5000, scale="as-written").passed


def test_compound_number_words(mk):
    from pipeline.evkit.locate import value_in_quote

    assert value_in_quote("twenty-five companies supply the part", [25]).status == "direct"
    assert value_in_quote("twenty-five companies supply the part", [5]).status == "missing"
    assert value_in_quote("ninety-nine percent of the wafers passed", [0.99], "percent->fraction").status == "scaled"
    assert value_in_quote("five hundred thousand wafers a month", [500000]).status == "direct"


def test_scales_apply_only_where_they_fit():
    from pipeline.evkit.locate import value_in_quote

    assert value_in_quote("37 tonnes at a 12% yield", [0.37], "percent->fraction").status == "missing"
    assert value_in_quote("37 tonnes at a 12% yield", [0.12], "percent->fraction").status == "scaled"
    assert value_in_quote("in 2024 revenue was 3.5", [2.024e9], "billions").status == "missing"


def test_rounding_must_be_declared(mk):
    st, cap = mk
    c = cap("<p>Of the 37 fabs surveyed in 2025, 22 had immersion scanners installed and running.</p>")
    q = "Of the 37 fabs surveyed in 2025, 22 had immersion scanners"
    assert not gate(st, c, q, value=1.0, formula=dict(expr="b / a", inputs={"a": 37, "b": 22}, rationale="share")).passed
    assert gate(st, c, q, value=0.59, formula=dict(expr="b / a", inputs={"a": 37, "b": 22}, round_to=2, rationale="share")).passed


def test_number_formats(mk):
    from pipeline.evkit.locate import value_in_quote

    assert value_in_quote("Die Produktion betrug 1.234,5 Tonnen im Jahr", [1234.5], number_format="eu").status == "direct"
    assert value_in_quote("Die Produktion betrug 1.234 Tonnen im Jahr", [1.234], number_format="eu").status == "missing"
    assert value_in_quote("revenue of RMB5.2 bn in the year", [5.2e9], "as-written").status == "scaled"
    assert value_in_quote("the loss was (5) million in the segment", [-5]).status == "direct"
    assert value_in_quote("utilisation of 5 - 10% across lines", [-10], "none").status == "missing"
    assert value_in_quote("capacity of 1 234 units", [1234]).status == "missing"  # plain space: two numbers
    assert value_in_quote("capacity of 1 234 units", [1234]).status == "direct"  # typeset group space


def test_range_rule_review2():
    from pipeline.evkit.hillclimb import GradedClaim as G

    p = range_rule(0.1, 0.3, 0.9, [G("a", "B", 0.40, 0.40, "TrendForce"), G("b", "B", 0.41, 0.41, "Counterpoint")], point_margin=0.1)
    assert p.action == "narrow" and not p.conflicts
    with pytest.raises(ValueError):
        range_rule(0.1, 0.3, 0.9, [G("a", "A", 0.4, 0.4, "k", True)], point_margin=3)
    p = range_rule(0.1, 0.3, 0.9, [G("d", "D", 0.5, 0.5, "x")], existing=[G("old", "A", 0.2, 0.25, "k", True)])
    assert p.action == "unchanged"  # old A evidence does not re-narrow on a new D claim


def test_one_sided_claims_need_a_person():
    v = Verdict(packet_id="x", packet_sha="h", status="accepted", grade="A", primary=True, independence_key="k", notes="n")
    with pytest.raises(ValueError):
        mapped_bounds({"high": 0.5}, v)


def test_blind_view_review2():
    from pipeline.evkit.blind import blind_packet

    p = {
        "packet_id": "P-narrows-low-0.65",
        "target_parameter": "x",
        "unit": "share (cur 0.65-0.80)",
        "quantity": "about .65 of capacity; 65.0% per the note",
        "quote": "q" * 30,
        "formula": {"expr": "cur_low_0_65 / 2", "inputs": {"cur_low_0_65": 1.3}, "rationale": "below the low end"},
    }
    b = blind_packet(p, [0.65, 0.7, 0.8])
    dump = json.dumps(b)
    assert "0.65" not in dump and ".65" not in dump.replace(json.dumps(b["formula"]["inputs"]), "") and "narrows" not in dump
    assert "cur_low" not in dump and "low end" not in dump
    assert blind_packet({"quantity": "central bank gold reserves", "quote": "q" * 30}, [0.5])["quantity"] == "central bank gold reserves"


# ---- third review (2026-10-22) --------------------------------------------------------------------------------
def test_formula_cannot_add_constants_or_double_count(mk):
    st, cap = mk
    c = cap("<p>Refined output was 40 tonnes per year in 2025 at the plant, the bureau said.</p>")
    q = "Refined output was 40 tonnes per year in 2025 at the plant"
    for expr, inputs, val in (
        ("a / 1e9 + 24 + 7 + 3 + 3", {"a": 40}, 37),
        ("a - b + 12", {"a": 40, "b": 40}, 12),
        ("a / 1e9 + b", {"a": 40, "b": 2025}, 2025.00000004),
    ):
        assert not gate(st, c, q, value=val, formula=dict(expr=expr, inputs=inputs, rationale="x", round_to=0)).passed


@pytest.mark.parametrize(
    "quote",
    [
        "China's exports of refined gallium were 40 tonnes per year in 2025",
        "China's imports of refined gallium were 40 kilotonnes per year in 2025",
        "China's imports of refined gallium were 40 tonnes per month in 2025",
        "Chile's imports of refined gallium were 40 tonnes per year in 2025",
    ],
)
def test_fuzzy_refuses_word_changes(mk, quote):
    st, cap = mk
    c = cap("<p>China's imports of refined gallium were 40 tonnes per year in 2025, the customs bureau said.</p>")
    assert not gate(st, c, quote, value=40).passed
    assert gate(st, c, "China's imports of refined galium were 40 tonnes per year in 2025", value=40).passed  # typo


def test_far_elision_cannot_drop_negation(mk):
    st, cap = mk
    c = cap(
        "<p>Officials said shipments will not, "
        + "despite the many reports circulating in the trade press " * 6
        + "in any month of 2025, exceed 40 tonnes of refined gallium.</p>"
    )
    assert not gate(st, c, "Officials said shipments will ... in any month of 2025, exceed 40 tonnes of refined gallium", value=40).passed


def test_negation_words_not_characters(mk):
    st, cap = mk
    c = cap("<p>公司非金属材料业务收入为3.2亿元。未来三年，公司计划扩大产能。其中镓产品2025年销量为40吨，同比增长。</p>")
    assert gate(st, c, "公司非金属材料业务收入为3.2亿元 ... 其中镓产品2025年销量为40吨", value=40).passed
    c2 = cap("<p>Bureau of Industry and Security. Docket No. 240212-0041. The rule adds 140 entities to the Entity List effective on publication in 2024.</p>")
    assert gate(st, c2, "Bureau of Industry and Security. ... The rule adds 140 entities to the Entity List", value=140).passed


def test_filing_number_forms():
    from pipeline.evkit.locate import value_in_quote

    assert value_in_quote("매출액은 3,456억원으로 집계되었다", [3.456e11], "as-written").status == "scaled"
    assert value_in_quote("営業利益 △1,234 百万円 前年同期", [-1234]).status == "direct"
    assert value_in_quote("revenue of CHF2.3 bn in the year", [2.3e9], "as-written").status == "scaled"
    assert value_in_quote("utilisation of 5-10% across the lines", [0.05, 0.10], "percent->fraction").status == "scaled"


def test_wan_table_unit_factor(mk):
    st, cap = mk
    c = cap("<p>单位：万元。项目 本期金额 营业收入 12,345.67 上年金额 10,001.00 （2025年度）</p>")
    assert gate(
        st, c, "营业收入 12,345.67 上年金额 10,001.00", value=123456700, formula=dict(expr="a * 1e4", inputs={"a": 12345.67}, rationale="table in 万元")
    ).passed


def test_one_sided_packets_carried_only_as_bounds():
    """Block RR: a one-sided packet is carried when the verdict says which bound it is; a decreasing mapping is refused."""
    base = dict(packet_id="x", packet_sha="h", status="accepted", grade="B", primary=False, independence_key="k", notes="n")
    assert mapped_bounds({"low": 8}, Verdict(**base, kind="lower_bound")) == (8.0, 8.0)
    assert mapped_bounds({"high": 12}, Verdict(**base, kind="upper_bound")) == (12.0, 12.0)
    assert mapped_bounds({"low": 300}, Verdict(**base, kind="lower_bound", mapping_expr="x / 100")) == (3.0, 3.0)
    for kind, pk in (("point", {"low": 8}), ("attainable", {"low": 8}), ("lower_bound", {"high": 8}), ("upper_bound", {"low": 8})):
        with pytest.raises(ValueError, match="one-sided"):
            mapped_bounds(pk, Verdict(**base, kind=kind))
    with pytest.raises(ValueError, match="decreasing"):
        mapped_bounds({"low": 4}, Verdict(**base, kind="lower_bound", mapping_expr="12 / x"))
    with pytest.raises(ValueError):
        Verdict(**base, kind="estimate")
    assert Verdict(**base).kind == "point"
