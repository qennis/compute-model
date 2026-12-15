"""Tier 'browser': render a page in headless Chromium (Playwright) and capture it with provenance.

What is kept, all in one WARC:
  response  the main document's bytes exactly as the server sent them (what an http fetch would have stored)
  resource  urn:evkit:rendered-dom:<url>   the DOM after scripts ran (page.content()), UTF-8
  resource  urn:evkit:screenshot:<url>     a full-page PNG
  resource  urn:evkit:responses:<url>      a JSON list of every sub-response (url, status, content-type, sha256 of body
                                            where readable) - so an XHR that delivered the numbers can be identified and
                                            re-fetched directly at the http tier, which is the better evidence.
The payload file is the rendered DOM (payload_kind = "rendered-dom") because that is the text a quote is located in;
the served bytes stay in the WARC. Quotes found only in the rendered DOM are flagged by the gate (claims.verify_packet, G6)
so the verifier can prefer the XHR/JSON source when one exists.

Agentic browsers (browser-use, browser-cli, Claude in Chrome) are navigators, not capturers: they find the URL, fill
the search form, click to the document. The evidence capture is then repeated here (or at the http tier) on the URL they
reached, so what is archived does not depend on an LLM's reading of a page.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Literal

from .capture import Capture, Store, capture_id_for, is_search_page, normalise_url, now, warc_bytes


def browser_capture(
    store: Store,
    url: str,
    user_agent: str,
    robots: str,
    wait_until: Literal["commit", "domcontentloaded", "load", "networkidle"] = "networkidle",
    timeout_ms: int = 60000,
    executable_path: str | None = None,
    wait_for_selector: str | None = None,
    proxy: str | None = None,
) -> Capture:
    """`robots` is the result of the caller's robots check (HttpFetcher._robots_gate); `user_agent` must carry the
    contact address. `proxy` routes through warcprox for wire capture."""
    if is_search_page(url):
        raise ValueError(f"refusing to capture a search-results page as evidence: {url}")
    from playwright.sync_api import sync_playwright

    subs: list[dict] = []
    with sync_playwright() as p:
        kw: dict[str, Any] = {"headless": True}
        if proxy:
            kw["proxy"] = {"server": proxy}
        if executable_path:
            kw["executable_path"] = executable_path
        b = p.chromium.launch(**kw)
        ctx = b.new_context(user_agent=user_agent, ignore_https_errors=bool(proxy))
        page = ctx.new_page()

        docs: list[tuple[Any, bytes]] = []  # the main frame's document responses, their bodies read on arrival

        def on_response(resp):
            rec = {"url": resp.url, "status": resp.status, "content_type": resp.headers.get("content-type", ""), "resource_type": resp.request.resource_type}
            if resp.request.resource_type in ("xhr", "fetch", "document"):
                try:
                    body = resp.body()
                    rec["sha256"] = hashlib.sha256(body).hexdigest()
                except Exception:  # body unavailable (redirect, aborted)
                    body, rec["sha256"] = None, ""
                if resp.request.resource_type == "document" and resp.frame == page.main_frame and body is not None:
                    docs.append((resp, body))
            subs.append(rec)

        page.on("response", on_response)
        main = page.goto(url, wait_until=wait_until, timeout=timeout_ms)
        if wait_for_selector:
            page.wait_for_selector(wait_for_selector, timeout=timeout_ms)
        final_url = page.url
        # The page may have left the response goto() returned (a script redirect, or a bot check that sets a cookie and
        # reloads): that response's body is then gone from the browser. Keep the main frame's last document response, read
        # on arrival.
        last = next((d for d in reversed(docs) if d[0].url == final_url), docs[-1] if docs else None)
        if last is not None:
            main, served = last
        else:
            try:
                served = main.body() if main else b""
            except Exception:
                served = b""
        status = main.status if main else None
        reason = main.status_text if main else ""
        resp_headers = list(main.headers.items()) if main else []
        req_headers = main.request.headers if main else {}
        dom = page.content().encode("utf-8")
        shot = page.screenshot(full_page=True)
        version = b.version
        ctx.close()
        b.close()
    sha = hashlib.sha256(dom).hexdigest()
    nurl = normalise_url(url)
    cap = Capture(
        capture_id=capture_id_for(nurl, sha),
        url=nurl,
        url_as_given=url,
        final_url=final_url,
        tier="browser",
        tool=f"playwright chromium {version}",
        fetched_at=now(),
        http_status=status,
        content_type="text/html; charset=utf-8",
        payload_kind="rendered-dom",
        payload_path="",
        payload_sha256=sha,
        payload_bytes=len(dom),
        warc_path="",
        robots=robots,
        extra={
            "served_sha256": hashlib.sha256(served).hexdigest(),
            "served_bytes": len(served),
            "screenshot_sha256": hashlib.sha256(shot).hexdigest(),
            "subresponses": len(subs),
        },
    )
    warc = warc_bytes(
        final_url,
        dict(req_headers),
        status or 0,
        reason,
        resp_headers,
        served,
        extra_resources=[
            (f"urn:evkit:rendered-dom:{final_url}", "text/html; charset=utf-8", dom),
            (f"urn:evkit:screenshot:{final_url}", "image/png", shot),
            (f"urn:evkit:responses:{final_url}", "application/json", json.dumps(subs, ensure_ascii=False).encode()),
        ],
        warcinfo={"software": cap.tool, "tier": "browser"},
    )
    return store.write(cap, dom, warc)
