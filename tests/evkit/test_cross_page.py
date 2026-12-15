"""Block ML (D-HC-18's tool gap): an elided quote whose fragments sit on different pages of one PDF capture.

Each fragment is located as strictly as on one page (numbers, scale, negation, word changes), in document order, and the
gate flags the pages so the verifier reads every one. Single-page quotes are unchanged."""

from pipeline.evkit.capture import manual_capture
from pipeline.evkit.claims import ClaimPacket, Formula, verify_packet
from pipeline.evkit.extract import Document, Segment, extract
from pipeline.evkit.locate import find_quote

FILLER = "The company describes its business, its customers and its suppliers in this section of the prospectus. "
PAGE1 = (
    "Purchases of main raw materials in the reporting period were as follows (in 10k yuan).\n"
    "Spare parts 316,533.94 58.99% 840,647.54 51.80%\n"
    "Total purchases 536,617.41 100.00% 1,622,817.83 100.00%\n"
)
PAGE2 = "Inventory at 2025-12-31: raw materials 448,756.97 25.12% of book value.\n"
PAGE3 = "Inventory at 2023-12-31: raw materials 395,134.84 22.35% of book value.\n"
QUOTE = (
    "Purchases of main raw materials in the reporting period were as follows ... Total purchases 536,617.41 100.00% "
    "1,622,817.83 100.00% ... Inventory at 2025-12-31: raw materials 448,756.97 25.12%"
)


def _pdf(pages: list[str]) -> bytes:
    import pymupdf

    doc = pymupdf.open()
    for body in pages:
        p = doc.new_page()
        p.insert_textbox(pymupdf.Rect(50, 50, 550, 800), body, fontsize=9)
    return doc.tobytes()


PAGES = [FILLER * 3 + PAGE1 + FILLER, FILLER * 4, FILLER + PAGE2 + FILLER, FILLER + PAGE3]


def _doc(pages=PAGES) -> Document:
    return extract(_pdf(pages), "application/pdf", "https://example.org/prospectus.pdf")


def test_cross_page_quote_located_with_pages():
    qm = find_quote(_doc(), QUOTE)
    assert qm.status in ("normalised", "fuzzy"), qm
    assert qm.locator == "p.1; p.3" and [x[0] for x in qm.parts] == ["p.1", "p.3"]
    assert qm.elided and "fragments on different pages (p.1, p.3)" in qm.note


def test_cross_page_out_of_order_fails():
    q = "Inventory at 2025-12-31: raw materials 448,756.97 25.12% ... Total purchases 536,617.41 100.00% 1,622,817.83 100.00%"
    assert find_quote(_doc(), q).status in ("not found", "meaning differs")


def test_cross_page_changed_number_on_second_page_fails():
    q = QUOTE.replace("448,756.97", "448,756.79")
    assert find_quote(_doc(), q).status in ("not found", "meaning differs")
    q = QUOTE.replace("materials 448,756.97", "materials -448,756.97")
    assert find_quote(_doc(), q).status in ("not found", "meaning differs")


def test_cross_page_changed_scale_or_word_fails():
    q = QUOTE.replace("raw materials 448,756.97", "raw materials 448,756.97 million")
    assert find_quote(_doc(), q).status in ("not found", "meaning differs")
    q = QUOTE.replace("Inventory at", "Sales at")
    assert find_quote(_doc(), q).status in ("not found", "meaning differs")


def test_cross_page_negation_near_cut_fails():
    pages = [PAGES[0], PAGES[1], "These figures are not audited and exclude consignment stock. " + PAGE2, PAGES[3]]
    assert find_quote(_doc(pages), QUOTE).status == "elision drops a negation"


def test_cross_page_fragment_rules_kept():
    q = "Purchases of main raw materials in the reporting period ... 1,622,817.83 100.00% ... raw materials 448,756.97"
    assert find_quote(_doc(), q).status == "too thin"  # a fragment of numbers only
    q = "Purchases of main raw materials in the reporting period ... 2025-12-31"
    assert find_quote(_doc(), q).status == "too thin"  # shorter than 12 characters


def test_single_page_quotes_unchanged():
    one = Document([Segment(PAGE1, "p.1", 1), Segment(PAGE2, "p.2", 2)], "pdf")
    # out-of-order fragments on ONE page still pass, flagged (trial T2), and never become a cross-page match
    qm = find_quote(one, "Total purchases 536,617.41 100.00% ... Spare parts 316,533.94 58.99%")
    assert qm.status == "exact" and not qm.parts and "out of source order" in qm.note
    qm = find_quote(one, "Total purchases 536,617.41 100.00% 1,622,817.83 100.00%")
    assert qm.status == "exact" and qm.locator == "p.1" and not qm.parts
    # HTML segments (main and full copies of one page) are never combined
    html = Document([Segment(PAGE1, "html:main"), Segment(PAGE2, "html:full")], "html")
    assert find_quote(html, QUOTE).status in ("not found", "meaning differs")


def test_gate_flags_cross_page(store, tmp_path):
    f = tmp_path / "prospectus.pdf"
    f.write_bytes(_pdf(PAGES))
    cap = manual_capture(store, f, "https://example.org/prospectus.pdf", "test fixture")
    p = ClaimPacket(
        packet_id="P1",
        target_parameter="stock.months",
        quantity="raw-material months of purchases",
        unit="months",
        value=3.32,
        as_of="2025",
        capture_id=cap.capture_id,
        quote=QUOTE,
        source_type="company filing",
        provenance="official",
        extractor="test",
        formula=Formula(expr="a / b * 12", inputs={"a": 448756.97, "b": 1622817.83}, round_to=2, rationale="inventory over annual purchases, months"),
    )
    g = verify_packet(p, store)
    assert g.passed, g.checks
    assert g.quote_locator == "p.1; p.3"
    assert any(x.startswith("fragments on different pages (p.1, p.3)") for x in g.flags), g.flags
    bad = p.model_copy(
        update={
            "quote": QUOTE.replace("448,756.97", "448,756.79"),
            "formula": Formula(expr="a / b * 12", inputs={"a": 448756.79, "b": 1622817.83}, round_to=2, rationale="x"),
        }
    )
    assert not verify_packet(bad, store).passed
