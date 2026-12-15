"""evkit's extractor: legislative line-number gutters and GPO statute notes are removed (evkit prompt section 3, item 3)."""

from pipeline.evkit.extract import extract
from pipeline.evkit.locate import find_quote

BILL = [
    "The term countrywide controls means licensing require-",
    "ments and a policy of presumption of denial for the",
    "export, reexport, or in-country transfer, and licens-",
    "ing requirements for servicing, of all specified items",
    "to any destination within any country of concern, ex-",
    "cluding exports where the destination is a manufac-",
    "turing facility that existed as of the date of the en-",
    "actment of this Act and remains owned and operated",
    "by a company headquartered, and having an ulti-",
    "mate parent headquartered, outside of any country",
]
QUOTE = (
    "to any destination within any country of concern, excluding exports where the destination is a manufacturing "
    "facility that existed as of the date of the enactment of this Act"
)


def _pdf(lines: list[str], numbers: list[str] | None, x_num: float = 60, x_text: float = 80, pages: int = 2, footer: str = "") -> bytes:
    import pymupdf

    doc = pymupdf.open()
    for _ in range(pages):
        p = doc.new_page()
        p.insert_text((280, 40), "3")  # a page number: not part of any gutter
        for k, line in enumerate(lines):
            y = 80 + 22 * k
            if numbers is not None:
                p.insert_text((x_num, y), numbers[k])
            p.insert_text((x_text, y), line)
        if footer:
            p.insert_text((60, 780), footer)
    return doc.tobytes()


def test_bill_gutter_removed_and_quote_located():
    raw = _pdf(BILL, [str(i + 1) for i in range(len(BILL))])
    d = extract(raw, "application/pdf")
    assert any("line-number gutter removed on 2 page" in w for w in d.warnings)
    words = d.segments[0].text.split()
    assert words[0] == "3" and not any(w.isdigit() for w in words[1:])  # the page number stays, the gutter goes
    assert find_quote(d, QUOTE).status in ("exact", "normalised", "fuzzy")


def test_without_the_fix_the_gutter_changes_the_meaning():
    """The same text with its gutter numbers written into the lines (what an extractor without the fix reads): the number
    between 'ex-' and 'cluding' hides the word 'excluding', a negation the quote has (as in Q5-R2-030)."""
    from pipeline.evkit.extract import Document, Segment

    text = "\n".join(f"{i + 1} {line}" for i, line in enumerate(BILL))
    assert find_quote(Document([Segment(text, "p.1", 1)], "pdf"), QUOTE).status == "meaning differs"


def test_numbered_list_not_consecutive_is_kept():
    nums = ["1", "2", "3", "5", "6", "7", "8", "9", "10", "11"]  # a gap: not a gutter
    d = extract(_pdf(BILL, nums), "application/pdf")
    assert not any("gutter" in w for w in d.warnings)
    assert "5" in d.segments[0].text.split()


def test_short_numbered_column_is_kept():
    d = extract(_pdf(BILL[:5], [str(i + 1) for i in range(5)]), "application/pdf")
    assert not any("gutter" in w for w in d.warnings)


def test_number_column_right_of_text_is_kept():
    """A table's last column of consecutive numbers is not a gutter: it is not the leftmost word of its line."""
    d = extract(_pdf(BILL, [str(i + 1) for i in range(len(BILL))], x_num=450, x_text=60), "application/pdf")
    assert not any("gutter" in w for w in d.warnings)
    assert "10" in d.segments[0].text.split()


def test_statute_notes_and_page_markers_removed():
    html = (
        b"<html><body><pre>(2) Actions by attorney general.--The Attorney General--\n"
        b"    (A) &lt;&lt;NOTE: Investigations.&gt;&gt; shall conduct investigations related to potential violations\n"
        b"[[Page 138 STAT. 1234]]\nof subsection (a) or (b);" + b" filler text." * 30 + b"</pre></body></html>"
    )
    d = extract(html, "text/html")
    for s in d.segments:
        assert "<<NOTE" not in s.text and "STAT." not in s.text
    q = "The Attorney General-- (A) shall conduct investigations related to potential violations of subsection (a) or (b);"
    assert find_quote(d, q).status in ("exact", "normalised")


def test_table_row_numbers_on_one_page_are_kept():
    """A table whose leftmost column numbers its rows 1..10 on one page of a longer filing is not a gutter."""
    import pymupdf

    doc = pymupdf.open(stream=_pdf(BILL, [str(i + 1) for i in range(len(BILL))], pages=1), filetype="pdf")
    for _ in range(4):
        doc.new_page().insert_text((72, 72), "Narrative text of the annual report without any numbered lines.")
    d = extract(doc.tobytes(), "application/pdf")
    assert not any("gutter" in w for w in d.warnings)
    assert "10" in d.segments[0].text.split()


def test_single_page_gpo_print_is_stripped():
    raw = _pdf(BILL, [str(i + 1) for i in range(len(BILL))], pages=1, footer="VerDate Sep 11 2014 Jkt 000000 PO 00000")
    d = extract(raw, "application/pdf")
    assert any("line-number gutter removed on 1 page" in w for w in d.warnings)
