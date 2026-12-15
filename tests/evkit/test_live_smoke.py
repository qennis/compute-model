"""The live smoke test's own rules, offline: a host that refuses an automated client gets no further request in the run."""

from pipeline.evkit.live_smoke import Run


class _Pol:
    def wait(self, host):
        pass


def test_a_refusal_blocks_the_host_for_the_rest_of_the_run():
    run = Run("ua", _Pol())
    run.note("t", "https://example.org/a", http_status=403)
    assert run.blocked("https://example.org/b") and not run.blocked("https://other.org/")
    run.note("t", "https://other.org/a", http_status=200)
    assert not run.blocked("https://other.org/b")
    run.note("t", "https://third.org/a", http_status=429)
    assert run.blocked("https://third.org/x") and "refused" in run.rows[-1]["note"]


def test_accept_encoding_by_host(tmp_path):
    """eCFR refuses identity encoding (HTTP 406): evkit.toml's [accept_encoding] asks it for compression; every other host identity."""
    from pathlib import Path

    from pipeline.evkit.capture import HttpFetcher, Store
    from pipeline.evkit.cli import load_config

    cfg = load_config(str(Path(__file__).resolve().parents[2] / "evkit.toml"))
    f = HttpFetcher(Store(tmp_path), "ua", accept_encoding=cfg.get("accept_encoding"))
    assert f.headers(url="https://www.ecfr.gov/api/versioner/v1/full/2025-01-16/title-15.xml")["Accept-Encoding"] == "gzip, deflate"
    assert f.headers(url="https://www.sec.gov/Archives/x.htm")["Accept-Encoding"] == "identity"
    assert HttpFetcher(Store(tmp_path), "ua").headers(url="https://www.ecfr.gov/")["Accept-Encoding"] == "identity"


def test_unblock_tier_offline(tmp_path, monkeypatch):
    """The unblock tier, with the vendor mocked: stored as tier 'unblock' with the vendor's JSON (no body, no key) in the WARC;
    off unless enabled for the domain; refused without a key; stopped at the monthly cap; robots still obeyed."""
    import base64
    import gzip
    import json

    import pytest

    from pipeline.evkit import unblock
    from pipeline.evkit.capture import HttpFetcher, Store

    class _Resp:
        def __init__(self, j):
            self.j = j

        def raise_for_status(self):
            pass

        def json(self):
            return dict(self.j)

    sent = []

    def post(url, **kw):
        sent.append((url, kw))
        return _Resp(
            {
                "statusCode": 200,
                "url": kw["json"]["url"],
                "httpResponseBody": base64.b64encode(b"<html>ok 42</html>").decode(),
                "httpResponseHeaders": [{"name": "Content-Type", "value": "text/html"}, {"name": "Content-Length", "value": "9"}],
            }
        )

    monkeypatch.setattr(unblock.requests, "post", post)
    store = Store(tmp_path)
    f = HttpFetcher(store, "ua")
    monkeypatch.setattr(f, "_robots_gate", lambda url, tier, override: "allowed")
    monkeypatch.setattr(f.pol, "wait", lambda host: None)
    cfg = {"unblock": {"enabled": True, "vendor": "zyte", "domains": ["*"], "monthly_cap": 2}}
    monkeypatch.delenv("ZYTE_API_KEY", raising=False)
    monkeypatch.setattr(unblock, "_env", lambda n: "")
    with pytest.raises(unblock.UnblockUnavailable, match="ZYTE_API_KEY"):
        unblock.unblock_capture(f, cfg, "https://www.asml.com/en/investors")
    monkeypatch.setattr(unblock, "_env", lambda n: "SECRET-KEY-123")
    cap = unblock.unblock_capture(f, cfg, "https://www.asml.com/en/investors")
    assert cap.tier == "unblock" and cap.tool == "zyte-api" and cap.http_status == 200 and store.payload(cap) == b"<html>ok 42</html>"
    assert store.verify(cap)
    warc = gzip.decompress((tmp_path / cap.warc_path).read_bytes())
    assert b"SECRET-KEY-123" not in warc and b"httpResponseBody" not in warc and b"zyte-api" in warc
    assert sent[0][1]["auth"] == ("SECRET-KEY-123", "")
    unblock.unblock_capture(f, cfg, "https://example.org/b")
    with pytest.raises(unblock.UnblockUnavailable, match="cap"):
        unblock.unblock_capture(f, cfg, "https://example.org/c")
    assert [json.loads(x)["vendor"] for x in (tmp_path / "unblock_usage.jsonl").read_text().splitlines()] == ["zyte", "zyte"]
    assert not unblock.allowed({"unblock": {"enabled": True, "domains": ["asml.com"]}}, "https://example.org/")
    assert unblock.allowed({"unblock": {"enabled": True, "domains": ["asml.com"]}}, "https://investor.asml.com/x")
    assert not unblock.allowed({"unblock": {"enabled": False, "domains": ["*"]}}, "https://investor.asml.com/x")

    def disallowed(url, tier, override):
        raise PermissionError("robots.txt disallows")

    monkeypatch.setattr(f, "_robots_gate", disallowed)
    with pytest.raises(PermissionError):
        unblock.unblock_capture(f, {**cfg, "unblock": {**cfg["unblock"], "monthly_cap": 99}}, "https://example.org/d")


def test_unblock_credentials_load_from_the_console_script(tmp_path):
    """The `evkit` console script runs with its bin directory, not the repository root, on sys.path, so trade_data was not
    importable and .env was skipped silently (the tier reported a missing key). Run as the console script runs (outside the
    repository, no PYTHONPATH), the loader must reach trade_data's load_env."""
    import os
    import subprocess
    import sys

    code = "import sys; import pipeline.evkit.unblock as u; u._env('EVKIT_TEST_SURELY_UNSET'); print('trade_data.scripts.common' in sys.modules)"
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    r = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, capture_output=True, text=True, env=env)
    assert r.stdout.strip() == "True", (r.stdout, r.stderr[-500:])
