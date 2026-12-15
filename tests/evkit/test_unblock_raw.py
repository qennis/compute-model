"""evkit unblock tier, Bright Data raw mode (UB, 2026-10-26): no network, requests.post mocked."""

import gzip
import json

import pytest

from pipeline.evkit import unblock
from pipeline.evkit.capture import HttpFetcher, Politeness, Store

KEY = "test-key-0123456789abcdef"
PDF = b"%PDF-1.7\n\x00\xff\xfe\x80binary\xc3\x28 body\n%%EOF\n"


class Resp:
    def __init__(self, status=200, content=b"", headers=None, payload=None):
        self.status_code, self.content, self.headers, self._payload = status, content, headers or {}, payload

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)


@pytest.fixture
def fetcher(tmp_path, monkeypatch):
    monkeypatch.setenv("BRIGHTDATA_API_KEY", KEY)
    monkeypatch.setenv("BRIGHTDATA_UNLOCKER_ZONE", "zone_x")
    f = HttpFetcher(Store(tmp_path / "store"), "evkit-test/1.0", Politeness("evkit-test/1.0", 0.0))
    monkeypatch.setattr(f, "_robots_gate", lambda url, tier, override: "allowed")
    return f


CFG = {"unblock": {"enabled": True, "vendor": "brightdata", "domains": ["*"], "monthly_cap": 100}}


def _all_stored(f, cap) -> bytes:
    d = f.store.root / cap.payload_path.rsplit("/", 1)[0]
    return (d / "capture.json").read_bytes() + gzip.decompress((d / "capture.warc.gz").read_bytes()) + (f.store.root / "unblock_usage.jsonl").read_bytes()


def test_raw_mode_stores_body_byte_for_byte_without_cookies(fetcher, monkeypatch):
    sent = {}

    def post(url, headers=None, timeout=None, json=None):
        sent.update(json)
        return Resp(
            200,
            PDF,
            {"Content-Type": "application/pdf", "Set-Cookie": "bm_s=abc", "Authorization": f"Bearer {KEY}", "Content-Length": str(len(PDF)), "x-other": "1"},
        )

    monkeypatch.setattr(unblock.requests, "post", post)
    cap = unblock.unblock_capture(fetcher, CFG, "https://investor.example.com/static-files/a.pdf", raw=True)
    assert sent["format"] == "raw"
    assert fetcher.store.payload(cap) == PDF
    assert cap.http_status == 200 and cap.content_type == "application/pdf" and "[raw body]" in cap.extra["via"]
    stored = _all_stored(fetcher, cap)
    assert KEY.encode() not in stored and b"Bearer" not in stored
    assert b"bm_s=abc" not in stored and b"set-cookie" not in stored.lower()


def test_json_mode_unchanged(fetcher, monkeypatch):
    sent = {}

    def post(url, headers=None, timeout=None, json=None):
        sent.update(json)
        return Resp(200, payload={"status_code": 200, "headers": {"content-type": "text/html"}, "body": "<p>é ok</p>", "url": "https://investor.example.com/x"})

    monkeypatch.setattr(unblock.requests, "post", post)
    cap = unblock.unblock_capture(fetcher, CFG, "https://investor.example.com/x")
    assert sent["format"] == "json"
    assert fetcher.store.payload(cap) == "<p>é ok</p>".encode()
    # the body string no longer shadows the `raw` flag: a JSON capture is not labelled raw
    assert "[raw body]" not in cap.extra["via"]
    assert KEY.encode() not in _all_stored(fetcher, cap)
    assert json.loads((fetcher.store.root / "unblock_usage.jsonl").read_text().splitlines()[0])["vendor"] == "brightdata"
