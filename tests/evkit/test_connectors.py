"""Parsers checked against response shapes captured live on 2026-10-22 (trimmed)."""

from pipeline.evkit.connectors.official import EdgarFTS, EGovJapan, FederalRegister, Wayback, redact_key

FR = {
    "count": 100,
    "results": [
        {
            "document_number": "2026-00789",
            "title": "Revision to License Review Policy for Advanced Computing Commodities",
            "publication_date": "2026-01-15",
            "pdf_url": "https://www.govinfo.gov/content/pkg/FR-2026-01-15/pdf/2026-00789.pdf",
            "raw_text_url": "https://www.federalregister.gov/documents/full_text/text/2026/01/15/2026-00789.txt",
        }
    ],
}
EDGAR = {
    "hits": {
        "hits": [
            {
                "_id": "0001193125-26-102681:immr-20250430.htm",
                "_source": {
                    "ciks": ["0001058811"],
                    "display_names": ["IMMERSION CORP (IMMR) (CIK 0001058811)"],
                    "form": "10-K",
                    "file_date": "2026-03-12",
                    "file_description": "10-K",
                },
            }
        ]
    }
}
CDX = [
    ["urlkey", "timestamp", "original", "mimetype", "statuscode", "digest", "length"],
    ["com,asml)/en/investors", "20190716161547", "https://www.asml.com/en/investors", "text/html", "200", "7Z7B", "9702"],
]
EGOV = {
    "laws": [
        {
            "law_info": {"law_id": "324AC0000000228", "promulgation_date": "1949-12-01"},
            "current_revision_info": {
                "law_revision_id": "324AC0000000228_20260812_508AC0000000064",
                "law_title": "外国為替及び外国貿易法",
                "amendment_enforcement_date": "2026-08-12",
            },
        }
    ]
}


def test_fr():
    h = FederalRegister.parse(FR)[0]
    assert h.ident == "2026-00789" and h.url.endswith(".txt")


def test_edgar_url():
    h = EdgarFTS.parse(EDGAR)[0]
    assert h.url == "https://www.sec.gov/Archives/edgar/data/1058811/000119312526102681/immr-20250430.htm"


def test_cdx_idmode():
    h = Wayback.parse(CDX)[0]
    assert h.url == "https://web.archive.org/web/20190716161547id_/https://www.asml.com/en/investors"


def test_egov():
    h = EGovJapan.parse(EGOV)[0]
    assert "law_data/324AC0000000228_20260812" in h.url and h.title == "外国為替及び外国貿易法"


def test_redact():
    assert "REDACTED" in redact_key("https://api.congress.gov/v3/bill?api_key=SECRET&format=json")
    assert "SECRET" not in redact_key("https://api.congress.gov/v3/bill?api_key=SECRET&format=json")
