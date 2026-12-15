"""WF corpus pull (west firms): parsing and selection helpers, on inline fixtures (no network)."""

from __future__ import annotations

from datetime import date

from pipeline.corpus.west_common import html_to_text, parse_robots, robots_allows, scrub
from pipeline.corpus.west_coverage import doc_period_end, expected_rows, fiscal_quarter_ends, write_coverage
from pipeline.corpus.west_edgar import classify_exhibit, keep_exhibit, parse_index, submissions_rows, wanted
from pipeline.corpus.west_edinet import select
from pipeline.corpus.west_ir import classify, junk_label, page_links, period_of, q4_view, select_links, years_in

EDGAR_INDEX = """
<table class="tableFile" summary="Document Format Files">
<tr><th>Seq</th><th>Description</th><th>Document</th><th>Type</th><th>Size</th></tr>
<tr><td>1</td><td>8-K</td><td><a href="/ix?doc=/Archives/edgar/data/1652535/000165253526000010/ichr-20260803.htm">ichr-20260803.htm</a></td><td>8-K</td><td>40000</td></tr>
<tr class="evenRow"><td>2</td><td>2026 Q2 EARNINGS RELEASE</td><td><a href="/Archives/edgar/data/1652535/000165253526000010/q22026ex991.htm">q22026ex991.htm</a></td><td>EX-99.1</td><td>500000</td></tr>
<tr><td>3</td><td>CFO COMMENTARY</td><td><a href="/Archives/edgar/data/1652535/000165253526000010/q22026ex992.htm">q22026ex992.htm</a></td><td>EX-99.2</td><td>90000</td></tr>
<tr><td>4</td><td>GRAPHIC</td><td><a href="/Archives/edgar/data/1652535/000165253526000010/logo.jpg">logo.jpg</a></td><td>GRAPHIC</td><td>9000</td></tr>
</table>
"""


def test_parse_index_and_exhibit_selection():
    rows = parse_index(EDGAR_INDEX)
    assert [r["type"] for r in rows] == ["8-K", "EX-99.1", "EX-99.2", "GRAPHIC"]
    assert rows[0]["href"].startswith("/Archives/")  # the inline-viewer prefix is stripped
    kept = [r for r in rows if keep_exhibit(r)]
    assert [r["type"] for r in kept] == ["EX-99.1", "EX-99.2"]
    assert classify_exhibit("8-K", "EX-99.1", "2026 Q2 EARNINGS RELEASE", "q22026ex991.htm") == "earnings_release"
    assert classify_exhibit("8-K", "EX-99.2", "CFO COMMENTARY", "q22026ex992.htm") == "call_remarks"
    assert classify_exhibit("6-K", "EX-99.1", "Investor presentation", "x.htm") == "earnings_slides"


def test_submissions_flatten_and_wanted():
    sub = {
        "filings": {
            "recent": {
                "accessionNumber": ["a", "b", "c", "d"],
                "form": ["10-K", "8-K", "8-K", "4"],
                "filingDate": ["2024-02-01", "2024-05-01", "2018-05-01", "2024-01-01"],
                "items": ["", "2.02,9.01", "2.02", ""],
            }
        }
    }
    rows = submissions_rows(sub)
    assert len(rows) == 4 and rows[1]["items"] == "2.02,9.01"
    assert [wanted(r) for r in rows] == ["primary", "earnings", None, None]
    assert wanted({"form": "8-K", "filingDate": "2024-01-01", "items": "7.01"}) == "regfd"


def test_robots_wildcards_and_longest_match():
    rules = parse_robots("User-agent: *\nDisallow: /fileadmin/*.pdf$\nAllow: /fileadmin/public/\nDisallow: /typo3/\n", "MATCH-research/0.1 (contact)")
    assert not robots_allows(rules, "/fileadmin/data/report.pdf")
    assert robots_allows(rules, "/fileadmin/data/report.pdfx")
    assert robots_allows(rules, "/investor-relations/")
    assert not robots_allows(rules, "/typo3/x")
    named = parse_robots("User-agent: *\nDisallow: /\n\nUser-agent: MATCH-research\nAllow: /\n", "MATCH-research/0.1")
    assert robots_allows(named, "/anything")


def test_html_to_text_drops_hidden_xbrl_header_and_scripts():
    html = (
        "<html><head><title>t</title></head><body><div style='display:none'><ix:header>HIDDEN FACTS</ix:header></div>"
        "<script>var x=1;</script><p>Revenue was $1.2&nbsp;billion.</p><table><tr><td>A</td><td>B</td></tr></table></body></html>"
    )
    text = html_to_text(html)
    assert "HIDDEN" not in text and "var x" not in text
    assert "Revenue was $1.2 billion." in text and "A" in text and "B" in text


def test_scrub_removes_keys():
    s = scrub("https://api.edinet-fsa.go.jp/api/v2/documents/S1?type=2&Subscription-Key=abc123def")
    assert "abc123def" not in s and "REDACTED" in s


IR_PAGE = """
<h3>Quarterly reports</h3>
<a href="/media/x1/2024_q1_quarterly_report.pdf">View</a>
<a href="/media/x2/2018_q4_quarterly_report.pdf">View</a>
<h3>Annual reports</h3>
<a href="https://cdn.example.com/files/e_00522ar-20250328.pdf">--> PDF EN</a>
<a href="/media/x3/esef-reporting-package-2024.zip">ESEF</a>
<a href="/media/x4/notice-of-agm-2024.pdf">Notice of the 2024 AGM</a>
<a href="/docs/FY25Q2_EarningCall_QA_E.pdf">Q&amp;A （221KB）</a>
<a href="/docs/fy25q2transcript-e.pdf">Transcript</a
   >
"""


def test_ir_link_selection_classes_and_years():
    links = page_links(IR_PAGE, "https://www.example.com/investors/")
    got = select_links(links, {"class_rules": [["_00522ar", "annual_report"]]})
    urls = {g["url"].rsplit("/", 1)[-1]: g for g in got}
    assert "2018_q4_quarterly_report.pdf" not in urls  # before the window
    assert "esef-reporting-package-2024.zip" not in urls  # not a document class we keep
    assert "notice-of-agm-2024.pdf" not in urls  # governance excluded
    assert urls["2024_q1_quarterly_report.pdf"]["doc_class"] == "quarterly_report"
    assert urls["2024_q1_quarterly_report.pdf"]["period"] == "2024Q1"
    assert urls["e_00522ar-20250328.pdf"]["doc_class"] == "annual_report"  # per-firm rule; the anchor text is junk
    assert urls["FY25Q2_EarningCall_QA_E.pdf"]["doc_class"] == "qa_summary"
    assert urls["fy25q2transcript-e.pdf"]["doc_class"] == "call_transcript"  # closing tag split over lines
    assert junk_label("--> PDF EN") and junk_label("View") and not junk_label("Annual Report 2024")


def test_period_labels():
    assert period_of("fy27q1tanshin-e.pdf") == "2027Q1"
    assert period_of("BR_2027-3_1q_E.pdf") == "2027Q1"
    assert period_of("2025_1Q_conference_eng.pdf") == "2025Q1"
    assert period_of("first quarter 2023 results") == "2023Q1"
    assert period_of("FINAL-NPM-03.31.2024-MDA.pdf") == "2024Q1"
    assert period_of("Integrated Report 2025") == "2025"
    assert 2019 in years_in("令和元年 report")
    assert classify("Summary of Consolidated Financial Results for the First Quarter") == "tanshin"
    assert classify("Earnings Conference Transcript") == "call_transcript"


def test_q4_view_params_are_read_from_the_page():
    html = "function GetViewType(){ return '2'; } function GetSignature() { return 'abc'; }"
    assert q4_view(html) == {"ViewType": "2", "Signature": "abc"}


def test_edinet_select():
    res = [
        {"docID": "S1", "edinetCode": "E02652", "docTypeCode": "120", "withdrawalStatus": "0"},
        {"docID": "S2", "edinetCode": "E02652", "docTypeCode": "350", "withdrawalStatus": "0"},
        {"docID": "S3", "edinetCode": "E99999", "docTypeCode": "120", "withdrawalStatus": "0"},
        {"docID": "S4", "edinetCode": "E02652", "docTypeCode": "140", "withdrawalStatus": "1"},
        {"docID": None, "edinetCode": None, "docTypeCode": None},
        {"docID": "S5", "edinetCode": "E02652", "docTypeCode": "030", "withdrawalStatus": "0"},
        {"docID": "S6", "edinetCode": "E37488", "docTypeCode": "030", "withdrawalStatus": "0"},
    ]
    got = select(res, {"E02652": "tel", "E37488": "kokusai"})
    assert [g["docID"] for g in got] == ["S1", "S6"]
    assert got[0]["firm_id"] == "tel"


def test_fiscal_quarters_and_expected_rows():
    q = fiscal_quarter_ends(3, date(2023, 1, 1), date(2023, 12, 31))
    assert q == [(date(2023, 3, 31), "FY2023Q4"), (date(2023, 6, 30), "FY2024Q1"), (date(2023, 9, 30), "FY2024Q2"), (date(2023, 12, 31), "FY2024Q3")]
    rows = expected_rows({"id": "tel", "fye": 3, "market": "jp", "calls": "q"}, date(2026, 10, 26))
    quarterly = [r for r in rows if r["doc_class"] == "quarterly"]
    assert max(r["period_end"] for r in quarterly) == date(2023, 12, 31)  # 四半期報告書 abolished after
    assert any(r["doc_class"] == "interim" and r["period_end"] == date(2024, 9, 30) for r in rows)


def test_doc_period_end_and_coverage(tmp_path, monkeypatch):
    import pipeline.corpus.west_coverage as cov

    assert doc_period_end({"source": "ir", "period": "2025Q3", "doc_class": "call_transcript"}, 3) == date(2024, 12, 31)
    assert doc_period_end({"source": "edinet", "period": "2024-04-01..2024-09-30"}, 3) == date(2024, 9, 30)
    monkeypatch.setattr(cov, "OUT", tmp_path / "cov.csv")
    man = [
        {"firm_id": "x", "source": "edgar", "doc_class": "annual", "period": "2024-12-31", "filing_date": "2025-02-20"},
        {"firm_id": "x", "source": "edgar", "doc_class": "earnings_release", "period": "2025-02-05", "filing_date": "2025-02-05"},
    ]
    firm = {"id": "x", "name": "X", "tier": 1, "market": "us", "fye": 12, "calls": "q", "cik": 1}
    write_coverage([firm], {}, today=date(2025, 6, 30), manifest=man)
    import csv

    rows = list(csv.DictReader(open(tmp_path / "cov.csv")))
    ann = [r for r in rows if r["doc_class"] == "annual" and r["period_end"] == "2024-12-31"][0]
    rel = [r for r in rows if r["doc_class"] == "results_release" and r["period_end"] == "2024-12-31"][0]
    assert ann["found"] == "1" and rel["found"] == "1"
    miss = [r for r in rows if r["doc_class"] == "quarterly" and r["period_end"] == "2024-09-30"][0]
    assert miss["found"] == "0" and miss["reason"]
