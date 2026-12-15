"""Connectors to official and scholarly APIs (tier 'api').

Each connector has:
  search(...) -> list[Hit]    discovery; hits go into the ledger as results, never into evidence directly
  url_for(...) -> str         the canonical document URL to capture (the capture is the evidence)
Endpoints and response shapes below were checked live on 2026-10-22 (Chrome, public GETs): Federal Register v1,
eCFR versioner v1, SEC EDGAR full-text search, Wayback CDX, e-Gov laws API v2. The others follow their published docs
and are marked UNTESTED until a live run confirms them (pipeline.evkit.live_smoke is the live check).

Rules that apply to every connector:
- identify honestly (User-Agent with a contact address from config; SEC requires one: requests without it get 403);
- respect published rate limits (SEC: 10 req/s max; Federal Register/eCFR: none published). Each connector states its
  rate in `rate` (requests per second: SEC 2, the others 1), but get_json does not sleep: the caller spaces requests
  (evkit's politeness gaps);
- API keys come from environment variables and are never logged, written to a capture, or put in a URL that is
  stored. Where a key must go in the query string (api.data.gov), the stored URL has it removed (redact_key()).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import requests


@dataclass
class Hit:
    """One search result from an official source: the document to capture and its identifiers."""

    source: str  # connector name
    url: str  # document URL to capture
    title: str
    date: str
    ident: str  # document number / accession / law id / DOI
    snippet: str = ""  # discovery only; never evidence


def redact_key(url: str, names=("api_key", "apikey", "subscription-key", "token")) -> str:
    """The URL with API-key query parameters replaced by REDACTED."""
    p = urlsplit(url)
    q = [(k, "REDACTED" if k.lower() in names else v) for k, v in parse_qsl(p.query, keep_blank_values=True)]
    return urlunsplit((p.scheme, p.netloc, p.path, urlencode(q), p.fragment))


class Base:
    """Common base of the official-source connectors: user agent, HTTP session and request spacing."""

    name = "base"
    rate = 1.0

    def __init__(self, user_agent: str, session: requests.Session | None = None):
        self.ua = user_agent
        self.s = session or requests.Session()

    def get_json(self, url: str, params: dict | None = None, headers: dict | None = None) -> dict:
        h = {"User-Agent": self.ua, "Accept": "application/json"}
        h.update(headers or {})
        r = self.s.get(url, params=params, headers=h, timeout=60)
        r.raise_for_status()
        return r.json()


class FederalRegister(Base):
    """https://www.federalregister.gov/developers/documentation/api/v1 (tested live)."""

    name = "federalregister"
    API = "https://www.federalregister.gov/api/v1/documents.json"

    def search(self, term: str, agency: str | None = "industry-and-security-bureau", since: str | None = None, per_page: int = 20) -> list[Hit]:
        p = {
            "conditions[term]": term,
            "per_page": per_page,
            "order": "newest",
            "fields[]": ["document_number", "title", "publication_date", "pdf_url", "raw_text_url", "html_url", "type"],
        }
        if agency:
            p["conditions[agencies][]"] = agency
        if since:
            p["conditions[publication_date][gte]"] = since
        j = self.get_json(self.API, p)
        return [Hit(self.name, d.get("raw_text_url") or d["pdf_url"], d["title"], d["publication_date"], d["document_number"]) for d in j.get("results", [])]

    @staticmethod
    def parse(j: dict) -> list[Hit]:
        return [
            Hit("federalregister", d.get("raw_text_url") or d.get("pdf_url", ""), d["title"], d["publication_date"], d["document_number"])
            for d in j.get("results", [])
        ]


class ECFR(Base):
    """eCFR versioner (tested live). Point-in-time text: a regulation 'as of' a date is the right evidence for a claim
    about what the rule said then (e.g. 744.6 before and after the 2023 SME rule)."""

    name = "ecfr"

    def versions(self, title: int, part: str, section: str | None = None) -> list[dict]:
        p = {"part": part}
        if section:
            p["section"] = section
        return self.get_json(f"https://www.ecfr.gov/api/versioner/v1/versions/title-{title}.json", p)["content_versions"]

    @staticmethod
    def url_for(title: int, date: str, part: str, section: str | None = None) -> str:
        q = f"part={part}" + (f"&section={section}" if section else "")
        return f"https://www.ecfr.gov/api/versioner/v1/full/{date}/title-{title}.xml?{q}"


class EdgarFTS(Base):
    """SEC EDGAR full-text search (tested live). A bare phrase matches company names too ('immersion' -> Immersion
    Corp), so searches should filter by CIK (ciks=) or form type. Requires a User-Agent with contact details."""

    name = "edgar"
    rate = 2.0

    def search(
        self, phrase: str, forms: str = "10-K,10-Q,20-F,6-K,8-K", ciks: list[str] | None = None, start: str | None = None, end: str | None = None
    ) -> list[Hit]:
        p = {"q": f'"{phrase}"', "forms": forms}
        if ciks:
            p["ciks"] = ",".join(c.zfill(10) for c in ciks)
        if start and end:
            p.update({"dateRange": "custom", "startdt": start, "enddt": end})
        return self.parse(self.get_json("https://efts.sec.gov/LATEST/search-index", p))

    @staticmethod
    def parse(j: dict) -> list[Hit]:
        out = []
        for h in j.get("hits", {}).get("hits", []):
            s = h["_source"]
            adsh, fname = h["_id"].split(":", 1)
            cik = s["ciks"][0].lstrip("0")
            url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{adsh.replace('-', '')}/{fname}"
            out.append(Hit("edgar", url, f"{s['display_names'][0]} {s['form']} {s.get('file_description') or ''}".strip(), s["file_date"], adsh))
        return out


class Wayback(Base):
    """CDX index (tested live) and original-bytes replay (id_ mode)."""

    name = "wayback"

    def snapshots(self, url: str, limit: int = 20, from_: str | None = None) -> list[Hit]:
        p = {"url": url, "output": "json", "limit": limit, "filter": "statuscode:200"}
        if from_:
            p["from"] = from_
        return self.parse(self.get_json("https://web.archive.org/cdx/search/cdx", p))

    def search(self, url: str, limit: int = 20) -> list[Hit]:
        return self.snapshots(url, limit)

    @staticmethod
    def parse(rows: Any) -> list[Hit]:
        if not rows:
            return []
        head = rows[0]
        out = []
        for r in rows[1:]:
            d = dict(zip(head, r))
            out.append(Hit("wayback", f"https://web.archive.org/web/{d['timestamp']}id_/{d['original']}", d["original"], d["timestamp"], d["digest"]))
        return out


class EGovJapan(Base):
    """e-Gov laws API v2 (tested live 2026-10-22)."""

    name = "egov"

    def find(self, title: str) -> list[Hit]:
        j = self.get_json("https://laws.e-gov.go.jp/api/2/laws", {"law_title": title, "limit": 10})
        return self.parse(j)

    def search(self, title: str) -> list[Hit]:
        return self.find(title)

    @staticmethod
    def parse(j: dict) -> list[Hit]:
        out = []
        for law in j.get("laws", []):
            li, ri = law["law_info"], law["current_revision_info"]
            out.append(
                Hit(
                    "egov",
                    f"https://laws.e-gov.go.jp/api/2/law_data/{ri['law_revision_id']}?law_full_text_format=xml",
                    ri["law_title"],
                    ri["amendment_enforcement_date"] or li["promulgation_date"],
                    li["law_id"],
                )
            )
        return out


class OpenAlex(Base):
    """Scholarly works (UNTESTED live). Polite pool: add mailto."""

    name = "openalex"

    def search(self, q: str, mailto: str, per_page: int = 25) -> list[Hit]:
        j = self.get_json(
            "https://api.openalex.org/works", {"search": q, "per_page": per_page, "mailto": mailto, "select": "id,doi,title,publication_year,primary_location"}
        )
        out = []
        for w in j.get("results", []):
            loc = w.get("primary_location") or {}
            url = loc.get("pdf_url") or loc.get("landing_page_url") or w.get("doi") or w["id"]
            out.append(Hit(self.name, url, w.get("title") or "", str(w.get("publication_year") or ""), w.get("doi") or w["id"]))
        return out


class Congress(Base):
    """congress.gov API v3 (UNTESTED live; needs CONGRESS_API_KEY from api.data.gov). Bill text versions."""

    name = "congress"

    def text_versions(self, congress: int, bill_type: str, number: int) -> list[Hit]:
        key = os.environ.get("CONGRESS_API_KEY")
        if not key:
            raise RuntimeError("CONGRESS_API_KEY not set")
        r = self.s.get(
            f"https://api.congress.gov/v3/bill/{congress}/{bill_type}/{number}/text",
            params={"api_key": key, "format": "json"},
            headers={"User-Agent": self.ua},
            timeout=60,
        )
        r.raise_for_status()
        out = []
        for v in r.json().get("textVersions", []):
            for f in v.get("formats", []):
                if f.get("type") in ("Formatted XML", "PDF", "Formatted Text"):
                    out.append(
                        Hit(
                            self.name,
                            f["url"],
                            f"{bill_type.upper()} {number} {v.get('type')}",
                            v.get("date") or "",
                            f"{congress}-{bill_type}-{number}-{v.get('type')}",
                        )
                    )
        return out


class Cninfo(Base):
    """巨潮资讯 announcement search (UNTESTED live: POST form API used by the site's own search page).
    The PDFs it lists live on static.cninfo.com.cn and are what gets captured."""

    name = "cninfo"

    def search(self, keyword: str, stock: str = "", start: str = "", end: str = "", page: int = 1) -> list[Hit]:
        data = {
            "pageNum": page,
            "pageSize": 30,
            "column": "szse",
            "tabName": "fulltext",
            "searchkey": keyword,
            "stock": stock,
            "seDate": f"{start}~{end}" if start else "",
            "isHLtitle": "true",
        }
        r = self.s.post(
            "https://www.cninfo.com.cn/new/hisAnnouncement/query", data=data, headers={"User-Agent": self.ua, "X-Requested-With": "XMLHttpRequest"}, timeout=60
        )
        r.raise_for_status()
        out = []
        for a in r.json().get("announcements") or []:
            out.append(
                Hit(
                    self.name,
                    "https://static.cninfo.com.cn/" + a["adjunctUrl"],
                    a["announcementTitle"],
                    str(a.get("announcementTime", "")),
                    a["announcementId"],
                )
            )
        return out


REGISTRY = {c.name: c for c in (FederalRegister, ECFR, EdgarFTS, Wayback, EGovJapan, OpenAlex, Congress, Cninfo)}
