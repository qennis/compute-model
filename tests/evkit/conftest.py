"""evkit test fixtures: a local HTTP test site, a capture store and a fetcher, isolated from the tracked plan registry and any proxy."""

import http.server
import os
import socketserver
import tempfile
import threading

import pytest

# never the tracked registry (evidence/evkit/plans.jsonl), whatever the environment says; the local test site is never proxied
os.environ["EVKIT_PLAN_REGISTRY"] = os.path.join(tempfile.mkdtemp(), "plans.jsonl")
os.environ["NO_PROXY"] = ",".join(x for x in (os.environ.get("NO_PROXY", ""), "127.0.0.1", "localhost") if x)

PAD = "<p>" + ("Background text about fabs, tools and supply chains. " * 25) + "</p>"
SITE = {
    "/robots.txt": ("text/plain", b"User-agent: *\nDisallow: /private\n"),
    "/static.html": (
        "text/html; charset=utf-8",
        """<html><head><title>Fab update</title></head><body>
<nav>Home | About</nav><article><h1>SMIC capacity</h1>
<p>SMIC said its monthly capacity reached 1,023,000 eight-inch-equivalent wafers in the third quarter, with utilisation of 95.8%.</p>
<table><tr><td>Fab</td><td>Wafers/month</td></tr><tr><td>SN2</td><td>35,000</td></tr></table>
<p>晋华12英寸晶圆厂月产能稳定在约4万片。</p>PAD</article></body></html>""".replace("PAD", PAD).encode(),
    ),
    "/js.html": (
        "text/html; charset=utf-8",
        (
            PAD.encode()
            + b"""<div id="out">loading</div>
<script>fetch('/data.json').then(r=>r.json()).then(d=>{document.getElementById('out').textContent=
'Installed base: '+d.n+' NXT:1980i systems at end-2025.'});</script></body></html>"""
        ).replace(b"<div", b"<html><body><div", 0),
    ),
    "/data.json": ("application/json", b'{"n": 270, "unit": "systems"}'),
    # a bot check's pattern: the first document sets a cookie and replaces itself with the real page
    "/check.html": ("text/html", b"<html><body><script>document.cookie='ok=1';location.replace('/static.html')</script></body></html>"),
    "/private/x.html": ("text/html", b"<p>secret</p>"),
    "/blocked.html": ("text/html", b"<html><body><h1>Access Denied</h1><p>Verify you are human</p></body></html>"),
}


def _pdf_bytes() -> bytes:
    import pymupdf

    doc = pymupdf.open()
    for t in [
        "Annual report 2025\nIntroduction page.",
        "Revenue from China was EUR 7.1 billion, or 29% of total net sales.\nWe shipped 418 immersion systems in the year.",
    ]:
        p = doc.new_page()
        p.insert_text((72, 72), t)
    return doc.tobytes()


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        path = self.path.split("?")[0]
        if path == "/report.pdf":
            ct, body = "application/pdf", _pdf_bytes()
        elif path in SITE:
            ct, body = SITE[path]
        else:
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(403 if path == "/blocked.html" else 200)
        self.send_header("Content-Type", ct)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


@pytest.fixture(scope="session")
def site():
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


@pytest.fixture
def store(tmp_path):
    from pipeline.evkit.capture import Store

    return Store(tmp_path / "store")


@pytest.fixture
def fetcher(store):
    from pipeline.evkit.capture import HttpFetcher, Politeness

    return HttpFetcher(store, "evkit-test/0.1 (research; test@example.org)", Politeness("evkit-test/0.1", default_gap=0.0))
