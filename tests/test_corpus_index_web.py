"""pipeline.corpus.index indexes evkit web captures (doc type `web`) beside the filings, from a tiny fixture store."""

from __future__ import annotations

import json

from pipeline.corpus import index
from pipeline.corpus.lookup import Doc


def _capture(base, cid, url, body, suffix="html", status=200, sha=None, at="2026-10-20T10:00:00Z"):
    d = base / cid[2:4] / cid
    d.mkdir(parents=True)
    (d / f"payload.{suffix}").write_bytes(body)
    (d / "capture.json").write_text(
        json.dumps(
            {
                "capture_id": cid,
                "url": url,
                "final_url": url,
                "fetched_at": at,
                "http_status": status,
                "content_type": "text/html",
                "payload_kind": "served",
                "payload_sha256": sha or cid,
            }
        )
    )


def test_web_captures_indexed(tmp_path, monkeypatch, capsys):
    store = tmp_path / "store"
    page = (
        b"<html><head><title>Huawei Ascend 910C &amp; yields</title><script>var x='910C hidden';</script></head>"
        b"<body><p>The Ascend   910C\n\n\n  ships in volume.</p></body></html>"
    )
    _capture(store, "C-aa11111111111111", "https://www.example.com/a", page)
    _capture(
        store, "C-aa22222222222222", "https://www.example.com/b", page, at="2026-10-21T10:00:00Z", sha="C-aa11111111111111"
    )  # same payload, later: skipped
    _capture(store, "C-bb33333333333333", "https://news.test.org/x", b"<html><body>910C blocked</body></html>", status=403)
    _capture(
        store, "C-cc44444444444444", "https://filings.test/k", b"<html><body>910C in a 10-K</body></html>", sha="f" * 64
    )  # already a corpus document: skipped
    monkeypatch.setattr(index, "DB", tmp_path / "idx.sqlite")
    monkeypatch.setattr(index, "STORE", store)
    monkeypatch.setattr(index, "SOURCES", tmp_path / "none")
    monkeypatch.setattr(index, "docs", lambda: {"f" * 64: Doc("f" * 64, "raw/x", "", "x", "annual", "", "", "", "", "", "m", "filing")})

    assert index.main(["build"]) == 0
    assert "1 new web capture(s)" in capsys.readouterr().out

    index.main(["search", "910C", "--type", "web"])
    out = capsys.readouterr().out
    assert "[C-aa11111111111111 #0] example.com | web |  | 2026-10-20 | Huawei Ascend 910C & yields" in out
    assert "The Ascend 910C\nships in volume." not in out  # the snippet is flattened; the passage keeps the line end
    assert "1 passage(s)" in out

    assert index.main(["show", "C-aa11"]) == 0
    out = capsys.readouterr().out
    assert "The Ascend 910C\nships in volume." in out and "hidden" not in out

    index.main(["search", "910C", "--type", "annual"])
    assert "0 passage(s)" in capsys.readouterr().out
    index.main(["docs", "--firm", "example.com"])
    assert "1 document(s)" in capsys.readouterr().out

    assert index.main(["build"]) == 0  # nothing new the second time
    assert "0 new web capture(s)" in capsys.readouterr().out
