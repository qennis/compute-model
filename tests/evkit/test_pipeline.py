"""evkit capture-to-claim pipeline on a local test site: URL normalisation, capture and WARC round trip, robots, and the quote gate."""

import os

import pytest

from pipeline.evkit.capture import is_search_page, normalise_url
from pipeline.evkit.claims import ClaimPacket, Formula, verify_packet
from pipeline.evkit.extract import extract
from pipeline.evkit.ledger import Ledger
from pipeline.evkit.locate import find_quote, value_in_quote


def packet(cap, quote, **kw):
    base = dict(
        packet_id="P1",
        target_parameter="fleet.rest.headroom",
        quantity="utilisation",
        unit="fraction",
        as_of="2025-09",
        capture_id=cap.capture_id,
        quote=quote,
        source_type="company filing",
        provenance="official",
        extractor="test",
    )
    base.update(kw)
    return ClaimPacket(**base)


def test_normalise_url_strips_tracking():
    u = "https://WWW.Zyte.com/?kw=zyte&cpn=1&utm_source=ADW&gclid=x&page=2#frag"
    assert normalise_url(u) == "https://www.zyte.com/?page=2"


def test_search_pages_refused(fetcher):
    assert is_search_page("https://www.google.com/search?q=smic+capacity")
    with pytest.raises(ValueError):
        fetcher.fetch("https://www.google.com/search?q=smic")


def test_http_capture_and_warc_roundtrip(fetcher, store, site):
    cap = fetcher.fetch(site + "/static.html")
    assert cap.http_status == 200 and cap.robots == "allowed"
    assert store.verify(cap)
    again = fetcher.fetch(site + "/static.html")
    assert again.capture_id == cap.capture_id  # content-addressed: same bytes, one capture


def test_robots_disallow_requires_override(fetcher, site):
    with pytest.raises(PermissionError):
        fetcher.fetch(site + "/private/x.html")
    cap = fetcher.fetch(site + "/private/x.html", robots_override="test")
    assert cap.robots.startswith("disallowed (overridden")


def test_gate_pass_scaled_percent(fetcher, store, site):
    cap = fetcher.fetch(site + "/static.html")
    p = packet(cap, "with utilisation of 95.8%", value=0.958, scale="percent->fraction")
    g = verify_packet(p, store)
    assert g.passed, g.checks


def test_gate_catches_number_not_in_quote(fetcher, store, site):
    cap = fetcher.fetch(site + "/static.html")
    p = packet(cap, "with utilisation of 95.8%", value=0.925, scale="percent->fraction")
    g = verify_packet(p, store)
    assert not g.passed and g.checks["G3"].startswith("fail")


def test_gate_catches_quote_not_in_source(fetcher, store, site):
    cap = fetcher.fetch(site + "/static.html")
    p = packet(cap, "with utilisation of 92.5%", value=92.5, unit="percent")
    g = verify_packet(p, store)
    assert not g.passed and g.checks["G2"].startswith("fail")


def test_gate_cjk_wan(fetcher, store, site):
    cap = fetcher.fetch(site + "/static.html")
    p = packet(cap, "晋华12英寸晶圆厂月产能稳定在约4万片", value=40000, unit="wafers/month", scale="as-written", quote_en="about 40k wafers/month")
    assert verify_packet(p, store).passed


def test_gate_formula(fetcher, store, site):
    cap = fetcher.fetch(site + "/report.pdf")
    q = "Revenue from China was EUR 7.1 billion, or 29% of total net sales."
    p = packet(
        cap,
        q,
        value=24.48,
        unit="EUR bn",
        quantity="total net sales",
        formula=Formula(expr="a / (b / 100)", inputs={"a": 7.1, "b": 29}, round_to=2, rationale="China revenue / China share"),
    )
    g = verify_packet(p, store)
    assert g.passed and g.quote_locator == "p.2", g


def test_gate_rejects_error_page(fetcher, store, site):
    cap = fetcher.fetch(site + "/blocked.html")
    p = packet(cap, "Access Denied", value=1, unit="x")
    assert not verify_packet(p, store).passed


def test_block_page_detected():
    d = extract(b"<html><body><h1>Access Denied</h1><p>Verify you are human</p></body></html>", "text/html")
    assert any("bot-challenge" in w for w in d.warnings)


def test_fuzzy_and_ellipsis():
    d = extract(b"<p>The company shipped 418 immersion systems in the year, up from 300.</p>", "text/html")
    assert find_quote(d, "The company shipped 418 immersion systems ... in the year, up from 300").status == "exact"
    assert find_quote(d, "The company shipped 418 immersion systms in the year").status == "fuzzy"


def test_value_words():
    assert value_in_quote("excluded more than half of customers", [0.5]).status == "missing"  # review M7
    assert value_in_quote("over six million microchips", [6e6], "as-written").status == "scaled"
    assert value_in_quote("over six million microchips", [6e6]).status == "direct"  # a word number is its full value
    assert value_in_quote("over 6 million microchips", [6e6]).status == "missing"  # digits + scale word: declare as-written


def test_relay_cannot_be_official(fetcher, store, site):
    cap = fetcher.fetch(site + "/static.html")
    p = packet(cap, "with utilisation of 95.8%", value=95.8, unit="percent", relays="TrendForce")
    assert not verify_packet(p, store).passed


def test_ledger_requires_plan(tmp_path):
    L = Ledger(tmp_path / "c.jsonl")
    with pytest.raises(RuntimeError):
        L.query("q1", "openalex", "x", 0, True)
    L.plan("p", {"low": 1}, "a", "b", ["corpus: q"], ["filings"], "10 dry queries")
    L.query("q1", "openalex", "x", 3, True)
    with pytest.raises(RuntimeError):
        L.plan("p", {}, "", "", [], [], "")
    assert Ledger(tmp_path / "c.jsonl").plan_hash == L.plan_hash
    assert L.audit()["queries"] == 1


@pytest.mark.skipif(os.environ.get("EVKIT_BROWSER") != "1", reason="set EVKIT_BROWSER=1 to run the Playwright tier")
def test_browser_capture_js(store, site):
    from pipeline.evkit.browser import browser_capture

    cap = browser_capture(store, site + "/js.html", "evkit-test (test@example.org)", "allowed", executable_path=os.environ.get("EVKIT_CHROMIUM"))
    assert store.verify(cap)
    p = packet(cap, "Installed base: 270 NXT:1980i systems at end-2025.", value=270, unit="systems")
    g = verify_packet(p, store)
    assert g.passed and any("rendered DOM" in f for f in g.flags)
    # the served (pre-JS) bytes do not contain the number; they are kept in the WARC
    assert cap.extra["served_bytes"] > 0 and cap.extra["subresponses"] >= 2


@pytest.mark.skipif(os.environ.get("EVKIT_BROWSER") != "1", reason="set EVKIT_BROWSER=1 to run the Playwright tier")
def test_browser_capture_page_that_navigates_away(store, site):
    """A bot check that sets a cookie and replaces itself (cloud.tencent.com, bidcenter.com.cn, 2026-10-22): the response goto()
    returned has no body left by the time the page settles. The capture keeps the main frame's last document instead."""
    import io

    from warcio.archiveiterator import ArchiveIterator

    from pipeline.evkit.browser import browser_capture

    cap = browser_capture(
        store, site + "/check.html", "evkit-test (test@example.org)", "allowed", wait_for_selector="h1", executable_path=os.environ.get("EVKIT_CHROMIUM")
    )
    assert store.verify(cap) and cap.final_url.endswith("/static.html") and cap.http_status == 200
    assert b"1,023,000" in store.payload(cap)
    warc = (store.root / cap.warc_path).read_bytes()
    first = next(r for r in ArchiveIterator(io.BytesIO(warc)) if r.rec_type == "response")
    assert first.rec_headers.get_header("WARC-Target-URI").endswith("/static.html")
    assert b"SMIC capacity" in first.content_stream().read()  # the served bytes of the page the browser ended on


def test_captures_from_warc(tmp_path, store, site):
    """A crawl WARC (here written by evkit itself, standing in for warcprox) splits into verifiable captures."""
    import requests

    from pipeline.evkit.capture import captures_from_warc, warc_bytes

    r = requests.get(site + "/data.json")
    wb = warc_bytes(site + "/data.json", {"User-Agent": "x"}, r.status_code, "OK", list(r.headers.items()), r.content)
    wp = tmp_path / "crawl.warc.gz"
    wp.write_bytes(wb)
    caps = captures_from_warc(store, wp, "browser", "warcprox 2.13.1")
    assert len(caps) == 1 and store.verify(caps[0])
    p = packet(caps[0], "$.n: 270", value=270, unit="systems")
    assert verify_packet(p, store).passed


def test_truncation_detected():
    from pipeline.evkit.extract import completeness

    assert completeness(b"<html><body><p>table row <ix:nonFraction unitRef='U'", "text/html")
    assert completeness(b"%PDF-1.7\n" + b"x" * 5000, "application/pdf")
    assert not completeness(b"<html><body>" + b"x" * 2000 + b"</body></html>", "text/html")
