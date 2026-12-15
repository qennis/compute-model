"""UB corpus pull (pipeline/corpus/west_ub.py): parsing and guards, no network."""

from pipeline.corpus import west_ub as ub

ASML_PAGE = """
<a href="/static-files/3ea35359-2bdc-4ac9-88d5-537753810e53">Entire Results Package</a>
<a href="/static-files/1b28fd8d-b513-476a-85a3-58f046d8a1df">Press Release Quarterly Results</a>
<a href="/static-files/40c56a6b-1460-4f69-9340-6a869560d24b">Investor call prepared remarks</a>
<a href="/static-files/7a6536f3-b471-4151-a6c5-86a91f878ee1" title="ASML Q2 2026.zip">ZIP - Entire Results Package</a>
<a href="/static-files/ff93f026-64af-434c-b015-2eacae2ce474" type="application/pdf"
   title="2026_07_15 ASML Transcript investor call Q2 2026.pdf">PDF - Investor call prepared remarks</a>
<a href="/static-files/eee8b127-1abd-4748-8dc0-c25554a2628c" title="2026_07_15_Presentation Investor Relations Q2 2026.pdf">PDF</a>
<a href="/static-files/ac9c2486-9fbd-43ba-90ea-87a731488396" title="Statutory Interim Report 2026.pdf">PDF</a>
<a href="/static-files/f7ce70d5-2b1d-489d-86e4-91db577e5ef9" title="Financial statements Q2 2026.xlsx">Excel - Financial statement</a>
<a href="/static-files/9332ddd6-99b7-45ed-83ea-00d3bc38fcd2" title="x.zip">ZIP - Entire Results Package</a>
<a href="/static-files/0d685898-3b07-4658-8037-d60d422e66d2" title="investor-call-prepared-remarks.pdf">PDF - Investor call prepared remarks</a>
<a href="/static-files/c41c7866-f690-45df-b21c-192fa2aaa43b" title="presentation-investor-relations-q3-2022-g7e5gt.pdf">PDF</a>
"""


def test_asml_docs_periods_and_classes():
    docs = {d["url"].rsplit("/", 1)[-1][:8]: d for d in ub.asml_docs(ASML_PAGE)}
    # featured block without titles: the quarter after the next block's
    assert docs["40c56a6b"]["period"] == "2026Q3" and docs["40c56a6b"]["doc_class"] == "call_remarks"
    assert docs["1b28fd8d"]["doc_class"] == "earnings_release"
    t = docs["ff93f026"]
    assert (t["doc_class"], t["period"], t["date"]) == ("call_transcript", "2026Q2", "2026-07-15")
    assert docs["ac9c2486"]["doc_class"] == "interim_report" and docs["ac9c2486"]["period"] == "2026H1"
    # an untitled-period document takes its block's period
    assert docs["0d685898"]["period"] == "2022Q3"
    # zip / excel are never documents
    assert "f7ce70d5" not in docs and "7a6536f3" not in docs
    assert all(d["url"].startswith("https://investor.asml.com/static-files/") for d in docs.values())


def test_unblock_host_guard():
    assert ub.host_allowed("https://investor.asml.com/static-files/x")
    assert ub.host_allowed("https://s201.q4cdn.com/1/files/a.pdf")
    assert not ub.host_allowed("https://www.example.com/a.pdf")
    assert not ub.host_allowed("https://ourbrand.asml.com/m/1/original/a.pdf")


def test_binary_and_challenge():
    assert ub.looks_binary("https://investor.asml.com/static-files/0d685898-3b07-4658-8037-d60d422e66d2")
    assert ub.looks_binary("https://x.com/a/b.PDF")
    assert not ub.looks_binary("https://x.com/ir/results.html")
    assert ub._challenge(b"<html><title>Access Denied</title></html>")
    assert not ub._challenge(b"%PDF-1.7 Access Denied")


def test_safe_title():
    assert ub.safe_title("2026_07_15 ASML Transcript investor call Q2 2026.pdf") == "2026_07_15_ASML_Transcript_investor_call_Q2_2026.pdf"
    assert ub.safe_title("") is None


def test_next_quarter():
    assert ub._next_q("2025Q4") == "2026Q1"
    assert ub._next_q("2026Q2") == "2026Q3"


def test_asml_annual_docs():
    page = """
<a class="llf-stretched-link" href="/static-files/2ad61577-1882-4473-8a69-bbaced05e0a4"><span>2025 Annual Report based on US GAAP</span></a>
<a href="/static-files/d2d343eb-880e-4fdc-b99b-e5c2c7348fdc"><span>Download all 2025 documents</span></a>
<a href="/static-files/83312e78-477d-471a-8b35-202495aced62"><span>2025 Annual Report based on IFRS</span></a>
<a href="/static-files/7909754d-5350-4be7-8a91-af5f59ae60a8"><span>2025 Statutory Interim Report</span></a>
<a href="/static-files/5075cae5-18f4-452c-a4bf-414697941d0a"><span>2025 Remuneration Report</span></a>"""
    docs = {d["url"][-12:]: d for d in ub.asml_annual_docs(page)}
    assert len(docs) == 3
    assert docs["202495aced62"]["doc_class"] == "annual_report" and docs["202495aced62"]["period"] == "FY2025"
    assert docs["af5f59ae60a8"]["doc_class"] == "interim_report" and docs["af5f59ae60a8"]["period"] == "2025H1"
    assert docs["bbaced05e0a4"]["name"] == "ASML_2025_usgaap_annual_report.pdf"


def test_jp_period():
    assert ub.jp_period("ディスコ、2025年3月期第3四半期決算説明会") == "2025Q3"
    assert ub.jp_period("２０２４年３月期 決算説明会 質疑応答") == "2024Q4"
    assert ub.jp_period("2026年3月期 中間決算説明会") == "2026Q2"
    assert ub.jp_period("2023年3月期 2Q決算説明会") == "2023Q2"
    assert ub.jp_period("新社長就任会見") == ""


def test_hkex_items_and_period():
    payload = (
        '{"result": "[{\\"FILE_LINK\\": \\"/listedco/listconews/sehk/2019/0326/ltn20190326123.pdf\\", '
        '\\"TITLE\\": \\"Annual Report 2018\\", \\"DATE_TIME\\": \\"26/03/2019 16:30\\", \\"STOCK_CODE\\": \\"00522\\"}]"}'
    )
    it = ub.hkex_items(payload)[0]
    assert it["url"] == "https://www1.hkexnews.hk/listedco/listconews/sehk/2019/0326/ltn20190326123.pdf"
    assert it["date"] == "2019-03-26"
    assert ub.hkex_report_period("annual_report", it["title"], it["date"]) == "FY2018"
    assert ub.hkex_report_period("interim_report", "Interim Report", "2021-08-20") == "2021H1"
    assert ub.hkex_report_period("annual_report", "", "2021-04-01") == "FY2020"


def test_logmi_links():
    page = """<a href="/articles/381234"><h3>ディスコ、2025年3月期第3四半期決算説明会</h3></a>
<a href="https://finance.logmi.jp/articles/381235">【質疑応答】ディスコ 2025年3月期 決算説明会</a>
<a href="/articles/381236">【PR記事】セミナー告知</a><a href="/companies/656">ディスコ</a>"""
    links = ub.logmi_links(page)
    assert [x["url"][-6:] for x in links] == ["381234", "381235"]
    assert links[0]["doc_class"] == "call_transcript" and links[0]["period"] == "2025Q3"
    assert links[1]["doc_class"] == "qa_summary" and links[1]["period"] == "2025Q4"


def test_accretech_qa_period():
    assert ub.accretech_qa_period("Earnings Conference for FY2023/3 1st Quarter Q&A Summary August 2nd, 2022") == "2023Q1"
    assert ub.accretech_qa_period("Earnings Conference for FY2020/3 Interim Q&A Summary") == "2020Q2"
    assert ub.accretech_qa_period("Earnings Conference for the FY2026/3 Q&A Summary Date of Conference") == "2026Q4"
    assert ub.accretech_qa_period("Annual report") == ""


def test_store_payload_hard_link(tmp_path, monkeypatch):
    from pipeline.corpus import west_common as wc

    monkeypatch.setattr(wc, "RAW", tmp_path / "raw")
    monkeypatch.setattr(wc, "guard_disk", lambda extra=0: None)
    src = tmp_path / "payload.pdf"
    src.write_bytes(b"%PDF-1.7 body")
    path, sha, size = wc.store_payload("f", "dart", "a.pdf", src.read_bytes(), "application/pdf", link_from=src)
    assert path.read_bytes() == b"%PDF-1.7 body" and size == 13
    assert path.stat().st_ino == src.stat().st_ino  # a link, not a copy
    other = tmp_path / "other.pdf"
    other.write_bytes(b"different")
    p2, _, _ = wc.store_payload("f", "dart", "b.pdf", b"%PDF-1.7 body", "application/pdf", link_from=other)
    assert p2.read_bytes() == b"%PDF-1.7 body" and p2.stat().st_ino != other.stat().st_ino  # wrong source: copied


def test_skhynix_docs():
    board = {
        "cdnUrl": "https://cdn.example/web",
        "list": [
            {
                "title": "SK hynix FY2026 Q2 Earnings Results",
                "quarter": "2",
                "eventDate": "Jul 29, 2026/ 9:00 AM KST",
                "fileName2": "2Q26_Earnings Presentation_ENG.pdf",
                "fileUrl2": "/attach/1.pdf",
                "prLink": "https://news.skhynix.com/en/q2-2026-business-results/",
            },
            {
                "title": "SK hynix FY2019 Q1 Earnings Results",
                "quarter": "1",
                "eventDate": "Apr 25, 2019",
                "fileName1": "SK Hynix 2019 Q1.mp3",
                "fileUrl1": "/attach/a.mp3",
                "fileName3": "SKhynix2019_1Q_Press_Release_en.pdf",
                "fileUrl3": "/attach/3.pdf",
            },
            {"title": "SK hynix FY2018 Q3 Earnings Results", "quarter": "3", "eventDate": "Oct 25, 2018", "fileName2": "Q318.pdf", "fileUrl2": "/attach/2.pdf"},
        ],
    }
    docs = ub.skhynix_docs(board)
    assert [(d["doc_class"], d["period"]) for d in docs] == [("earnings_slides", "2026Q2"), ("earnings_release", "2026Q2"), ("earnings_release", "2019Q1")]
    assert docs[0]["url"] == "https://cdn.example/web/attach/1.pdf" and docs[0]["date"] == "2026-07-29"


def test_infineon_docs():
    page = "".join(
        f'<a href="/content/dam/x/{n}">View document</a>'
        for n in [
            "infxx202602-042e.pdf",
            "infpr202608-125e.pdf",
            "2026-05-06-q2-fy26-investor-presentation-v01-00-en.pdf",
            "2025-08-05-q3-fy25-intro-statement-analyst-call-v01-00-en.pdf",
            "2025-08-05-q3-fy25-analyst-call-v01-00-en.pdf",
            "infineon-half-year-financial-report-2021.pdf",
            "infxx201811-011e.pdf",
            "quarterly-report-q1-fy12-e.pdf",
        ]
    )
    got = [(d["doc_class"], d["period"]) for d in ub.infineon_docs(page)]
    assert got == [
        ("earnings_release", "2026Q1"),
        ("earnings_release", "2026Q3"),
        ("earnings_slides", "2026Q2"),
        ("call_remarks", "2025Q3"),
        ("earnings_slides", "2025Q3"),
        ("interim_report", "2021H1"),
    ]


def test_kokusai_docs():
    assert ub.kokusai_period("x", "202603", "3") == "2026Q3"
    assert ub.kokusai_period("x", "202603", "0") == "2026Q4"
    assert ub.kokusai_period("Financial Briefings for the First Quarter of the Fiscal Year Ending March 2027 (April)") == "2027Q1"
    assert ub.kokusai_period("[Summary] Consolidated Financial Results for the Fiscal Year Ended March 31, 2026") == "2026Q4"
    payload = (
        '﻿eolparts_announcement_1({"item": ['
        '{"link": "https://ssl4.eir-parts.net/doc/6525/ir_material_for_fiscal_ym8/210082/00.pdf", "fiscal_ym": "202703",'
        ' "quarter": "1", "format_date": "2026.08.03", "title": "[Presentation Text] Financial Briefings for the First"},'
        '{"link": "https://ssl4.eir-parts.net/doc/6525/tdnet/2864408/00.pdf", "fiscal_ym": "", "quarter": "",'
        ' "format_date": "2026.08.06", "title": "Stock buyback"}]})'
    )
    d = ub.kokusai_docs(payload)
    assert len(d) == 1 and d[0]["doc_class"] == "call_transcript" and d[0]["period"] == "2027Q1"
    assert d[0]["date"] == "2026-08-03" and d[0]["name"] == "ir_material_for_fiscal_ym8_210082_00.pdf"


def test_schneider_docs():
    page = " ".join(
        f'"https://se.com/ww/en/assets/564/document/{i}/{n}?p_enDocType=Financial"'
        for i, n in enumerate(
            [
                "transcript-Q3-results-2025.pdf",
                "release-hy-results-2024.pdf",
                "presentation-fy-results-2023.pdf",
                "accounts-half-year-results-2021.pdf",
                "accounts-fy-results-2025.pdf",
                "14-transcript-full-year-results-2018.pdf",
                "presentation-schneider-sustainability-impact-first-quarter-2020.pdf",
                "release-first-quarter-2015.pdf",
                "25-2018-transcript-third-quarter-results.pdf.pdf",
            ]
        )
    )
    got = [(d["doc_class"], d["period"]) for d in ub.schneider_docs(page)]
    assert got == [
        ("call_transcript", "2025Q3"),
        ("earnings_release", "2024Q2"),
        ("earnings_slides", "2023Q4"),
        ("interim_report", "2021H1"),
        ("annual_report", "FY2025"),
        ("call_transcript", "2018Q4"),
        ("call_transcript", "2018Q3"),
    ]


def test_disco_docs():
    page = (
        '<a href="doc/film/20261022.pdf">Presentation for FY2026 2Q Financial Results</a>'
        '<a href="doc/film/20261022_note.pdf">Presentation for FY2026 2Q Financial Results (with notes)</a>'
        '<a href="doc/film/20260422.pdf">Presentation for FY2025 Financial Results</a>'
        '<a href="doc/film/20180425.pdf">Presentation for FY2017 Financial Results</a>'
    )
    got = [(d["doc_class"], d["period"], d["date"]) for d in ub.disco_docs(page)]
    assert got == [("earnings_slides", "2027Q2", "2026-10-22"), ("call_remarks", "2027Q2", "2026-10-22"), ("earnings_slides", "2026Q4", "2026-04-22")]
    assert ub.disco_docs(page)[0]["url"] == "https://www.disco.co.jp/eg/ir/library/doc/film/20261022.pdf"
