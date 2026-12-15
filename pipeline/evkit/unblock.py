"""Tier 'unblock': a commercial unblocker for a public page that refuses evkit's own tiers (bot protection: Akamai, captchas).

Allowed on every domain by the owner's written permission (2026-10-22), on the vendor's free plan. evkit.toml [unblock] holds
the switch, the vendor and the monthly cap that keeps the requests inside the free plan (Bright Data Web Unlocker: 5,000 a
month; docs/evkit/TOOL_EVAL.md section 5).

What does not change: it is a fallback, used only after evkit's own tiers are refused; robots.txt is still obeyed; nothing
is signed in to; every capture is tier 'unblock', and the gate flags it ("captured through a commercial unblocker"). The WARC holds a
response record synthesised from the vendor's view of the target's response (its status and headers, the body) and, as a resource
record, the vendor's JSON with the body removed: the bytes are the vendor's relay, not what crossed evkit's own wire.

Keys come from the environment (.env through trade_data.scripts.common.load_env, CONVENTIONS rule 5), are sent only to the vendor,
and are never logged or written to a capture:
  brightdata  BRIGHTDATA_API_KEY; the Web Unlocker zone's name from BRIGHTDATA_UNLOCKER_ZONE (Bright Data's own name for it),
              BRIGHTDATA_ZONE, or evkit.toml [unblock] zone (a zone name is not a secret)
  zyte        ZYTE_API_KEY
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
from datetime import UTC, datetime
from pathlib import Path

import requests

from .capture import Capture, HttpFetcher, capture_id_for, is_search_page, normalise_url, now, warc_bytes

VENDORS = {"brightdata": ("BRIGHTDATA_API_KEY",), "zyte": ("ZYTE_API_KEY",)}


class UnblockUnavailable(RuntimeError):
    """The tier is off, its key is missing, or this month's free-plan cap is reached."""


def _env(name: str) -> str:
    """A credential from the environment, .env loaded first. The `evkit` console script does not have the repository root on
    sys.path, so trade_data was not importable from it and .env was silently skipped (the tier then reported a missing key):
    the root is added for the import."""
    if name not in os.environ:
        import sys

        root = str(Path(__file__).resolve().parents[2])
        if root not in sys.path:
            sys.path.append(root)
        try:
            from trade_data.scripts.common import load_env

            load_env()
        except ImportError:
            pass
    return os.environ.get(name, "")


def usage_this_month(store_root: Path) -> int:
    """Requests made through the unblock tier this calendar month (UTC)."""
    p = Path(store_root) / "unblock_usage.jsonl"
    month = datetime.now(UTC).strftime("%Y-%m")
    return sum(1 for ln in (p.read_text().splitlines() if p.exists() else []) if json.loads(ln)["t"].startswith(month))


def _log_use(store_root: Path, vendor: str, url: str, status: int | None) -> None:
    """One line per request sent to the vendor (the monthly cap counts these lines)."""
    with open(Path(store_root) / "unblock_usage.jsonl", "a") as f:
        f.write(json.dumps({"t": now(), "vendor": vendor, "url": normalise_url(url), "status": status}) + "\n")


def allowed(cfg: dict, url: str) -> bool:
    """Whether the unblock tier is enabled for a URL's host."""
    u = cfg.get("unblock", {})
    from urllib.parse import urlsplit

    host = urlsplit(url).netloc.lower()
    return bool(u.get("enabled")) and any(d == "*" or host == d or host.endswith("." + d) for d in u.get("domains", []))


# raw mode: headers of the vendor's own response that are never stored (cookies the target set, any credential echoed back)
_RAW_DROP = ("set-cookie", "set-cookie2", "cookie", "authorization", "proxy-authorization", "proxy-authenticate")


def unblock_fetch_lead(cfg: dict, store_root: Path, url: str, timeout_s: int = 180) -> tuple[int | None, list, str, str]:
    """One request through the configured vendor (Bright Data JSON mode) for a page that is a LEAD, not evidence (a search-results
    page): nothing is written to the capture store; the request is counted in unblock_usage.jsonl like any other. Returns (the
    target's status as the vendor reports it, its headers without cookies, the body as text, the final URL)."""
    u = cfg.get("unblock", {})
    if not allowed(cfg, url):
        raise UnblockUnavailable(f"the unblock tier is not enabled for {url} (evkit.toml [unblock])")
    vendor = u.get("vendor", "brightdata")
    if vendor != "brightdata":
        raise UnblockUnavailable("unblock_fetch_lead supports the brightdata vendor only")
    key = _env("BRIGHTDATA_API_KEY")
    zone = _env("BRIGHTDATA_UNLOCKER_ZONE") or _env("BRIGHTDATA_ZONE") or str(u.get("zone", ""))
    if not key or not zone:
        raise UnblockUnavailable("the unblock tier needs BRIGHTDATA_API_KEY in .env and a Web Unlocker zone")
    cap_n = int(u.get("monthly_cap", 0))
    if usage_this_month(Path(store_root)) >= cap_n:
        raise UnblockUnavailable(f"this month's unblock cap ({cap_n}, inside the vendor's free plan) is reached")
    _log_use(Path(store_root), vendor, url, None)
    r = requests.post(
        "https://api.brightdata.com/request",
        headers={"Authorization": f"Bearer {key}"},
        timeout=(15, timeout_s),
        json={"zone": zone, "url": url, "format": "json"},
    )
    r.raise_for_status()
    j = r.json()
    body = j.get("body", "")
    text = body if isinstance(body, str) else bytes(body or b"").decode("utf-8", errors="replace")
    headers = [(k, str(v)) for k, v in (j.get("headers") or {}).items() if k.lower() not in _RAW_DROP]
    return j.get("status_code", j.get("statusCode")), headers, text, j.get("url", url)


def unblock_capture(f: HttpFetcher, cfg: dict, url: str, robots_override: str = "", raw: bool = False) -> Capture:
    """One request through the configured vendor; the result stored like any capture (tier 'unblock').

    `raw` (Bright Data only): ask for the body as served (format "raw") instead of the JSON envelope. The JSON envelope carries
    the body as a decoded string, so a binary document (PDF, ZIP) comes back with every non-UTF-8 byte replaced by U+FFFD and is
    unreadable (an ASML PDF came back with 26,085 replacement characters). In raw mode the target's status and headers are
    those the vendor relays on its own response."""
    if is_search_page(url):
        raise ValueError(f"refusing to capture a search-results page as evidence: {url}")
    u = cfg.get("unblock", {})
    if not allowed(cfg, url):
        raise UnblockUnavailable(f"the unblock tier is not enabled for {url} (evkit.toml [unblock])")
    vendor = u.get("vendor", "brightdata")
    if vendor not in VENDORS:
        raise UnblockUnavailable(f"unknown unblock vendor {vendor!r}: one of {sorted(VENDORS)}")
    creds = [_env(n) for n in VENDORS[vendor]]
    if not all(creds):
        raise UnblockUnavailable(f"the unblock tier needs {' and '.join(VENDORS[vendor])} in .env (vendor {vendor})")
    if vendor == "brightdata":
        zone = _env("BRIGHTDATA_UNLOCKER_ZONE") or _env("BRIGHTDATA_ZONE") or str(u.get("zone", ""))
        if not zone:
            raise UnblockUnavailable("the unblock tier needs a Web Unlocker zone: evkit.toml [unblock] zone, or BRIGHTDATA_UNLOCKER_ZONE")
        creds.append(zone)
    cap_n = int(u.get("monthly_cap", 0))
    if usage_this_month(f.store.root) >= cap_n:
        raise UnblockUnavailable(f"this month's unblock cap ({cap_n}, inside the vendor's free plan) is reached")
    robots = f._robots_gate(normalise_url(url), "unblock", robots_override)
    f.pol.wait("unblock:" + vendor)
    _log_use(f.store.root, vendor, url, None)  # counted before it is sent: a failed request may still cost a credit
    if vendor == "zyte":
        r = requests.post(
            "https://api.zyte.com/v1/extract", auth=(creds[0], ""), timeout=(15, 180), json={"url": url, "httpResponseBody": True, "httpResponseHeaders": True}
        )
        r.raise_for_status()
        j = r.json()
        body = base64.b64decode(j.pop("httpResponseBody", "") or b"")
        status = j.get("statusCode")
        headers = [(h["name"], h["value"]) for h in j.get("httpResponseHeaders", [])]
        final = j.get("url", url)
    elif raw:
        r = requests.post(
            "https://api.brightdata.com/request",
            headers={"Authorization": f"Bearer {creds[0]}"},
            timeout=(15, 300),
            json={"zone": creds[1], "url": url, "format": "raw"},
        )
        body = r.content
        status = r.status_code
        headers = [(k, v) for k, v in r.headers.items() if k.lower() not in _RAW_DROP]
        final = url
        j = {"format": "raw", "vendor_status": r.status_code, "headers": dict(headers)}
    else:
        r = requests.post(
            "https://api.brightdata.com/request",
            headers={"Authorization": f"Bearer {creds[0]}"},
            timeout=(15, 180),
            json={"zone": creds[1], "url": url, "format": "json"},
        )
        r.raise_for_status()
        j = r.json()
        text = j.pop("body", "")
        body = text.encode("utf-8") if isinstance(text, str) else bytes(text or b"")
        status = j.get("status_code", j.get("statusCode"))
        headers = [(k, str(v)) for k, v in (j.get("headers") or {}).items()]
        final = j.get("url", url)
    headers = [(k, v) for k, v in headers if k.lower() not in ("content-length", "content-encoding", "transfer-encoding")]
    sha = hashlib.sha256(body).hexdigest()
    ct = next((v for k, v in headers if k.lower() == "content-type"), "")
    nurl = normalise_url(url)
    tool = {"zyte": "zyte-api", "brightdata": "brightdata-web-unlocker"}[vendor]
    cap = Capture(
        capture_id=capture_id_for(nurl, sha),
        url=nurl,
        url_as_given=url,
        final_url=final,
        tier="unblock",
        tool=tool,
        fetched_at=now(),
        http_status=status,
        content_type=ct,
        payload_kind="served",
        payload_path="",
        payload_sha256=sha,
        payload_bytes=len(body),
        warc_path="",
        robots=robots,
        extra={
            "via": f"{tool} (third-party relay: status, headers and body as the vendor reports them)"
            + (" [raw body]" if raw and vendor == "brightdata" else "")
        },
    )
    if status is None or status >= 400:
        cap.extra["error"] = f"HTTP {status}"
    warc = warc_bytes(
        final,
        {"User-Agent": f"{f.ua} via {tool}"},
        int(status or 0),
        "",
        headers,
        body,
        extra_resources=[(f"urn:evkit:unblock:{tool}", "application/json", json.dumps(j, ensure_ascii=False, sort_keys=True).encode())],
        warcinfo={"software": tool, "tier": "unblock", "robots": robots},
    )
    return f.store.write(cap, body, warc)
