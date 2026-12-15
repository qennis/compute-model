"""Shared paths, key loading, cached HTTP with retry/backoff."""
from __future__ import annotations

import hashlib
import json
import threading
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent
RAW = PROJECT / "raw" / "trade"   # the project raw layer since 2026-10-16 (was trade_data/raw; raw/manifests/trade.csv)
CLEAN = ROOT / "clean"
OUT = ROOT / "out"
for _d in (CLEAN, OUT):          # RAW is the immutable raw layer: never created or emptied here
    _d.mkdir(exist_ok=True)

UA = {"User-Agent": "match-trade-research/1.0 (academic trade-data pull)"}
_lock = threading.Lock()
_last_call: dict[str, float] = {}


def load_env() -> None:
    """Put the project's .env (gitignored; KEY=VALUE lines) into os.environ, without overriding what is already set.
    The keys moved there from the *apikey.txt files on 2026-10-16. Values are never printed or logged."""
    import os
    f = PROJECT / ".env"
    if f.exists():
        for line in f.read_text().splitlines():
            if line.strip() and not line.lstrip().startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def env_key(name: str) -> str:
    """An API key from the environment or .env; '' if absent. Never log or write it anywhere."""
    import os
    load_env()
    return os.environ.get(name, "")


def comtrade_key() -> str:
    """Read the key at runtime; never log or write it anywhere."""
    return env_key("COMTRADE_API_KEY")


def _throttle(bucket: str, min_gap: float) -> None:
    with _lock:
        wait = _last_call.get(bucket, 0) + min_gap - time.time()
        _last_call[bucket] = max(time.time(), _last_call.get(bucket, 0) + min_gap)
    if wait > 0:
        time.sleep(wait)


def cache_path(source: str, params: dict, ext: str = "json") -> Path:
    """Cache file named from the query (secrets must not be in params)."""
    blob = json.dumps(params, sort_keys=True)
    h = hashlib.sha1(blob.encode()).hexdigest()[:12]
    stem = "_".join(str(v)[:24].replace(",", "+").replace("/", "-") for v in params.values() if v not in (None, ""))
    d = RAW / source
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{stem[:120]}_{h}.{ext}"


def cached_get(source: str, url: str, params: dict, *, headers: dict | None = None,
               ext: str = "json", min_gap: float = 0.4, tries: int = 5,
               cache_params: dict | None = None, ok_status=(200,), timeout: int = 120) -> str | None:
    """GET with on-disk cache, throttling and exponential backoff.

    Returns response text, or None on a no-data status (204/404). Raises after `tries`.
    """
    cp = cache_path(source, cache_params if cache_params is not None else {"url": url, **params}, ext)
    if cp.exists():
        t = cp.read_text()
        return None if t == "__NODATA__" else t
    err = None
    for attempt in range(tries):
        _throttle(source, min_gap)
        try:
            r = requests.get(url, params=params, headers={**UA, **(headers or {})}, timeout=timeout)
            if r.status_code in (204, 404):
                cp.write_text("__NODATA__")
                return None
            if r.status_code in ok_status:
                cp.write_text(r.text)
                return r.text
            err = f"HTTP {r.status_code}: {r.text[:200]}"
            if r.status_code in (400, 401, 403):
                break
        except requests.RequestException as e:  # noqa: PERF203
            err = type(e).__name__
        time.sleep(min(60, 3 * 2 ** attempt))
    raise RuntimeError(f"{source} failed after retries: {err} | {cache_params or params}")


# ---------------------------------------------------------------------------------------------------------------------
# v2 raw layer (corpus pull TR, 2026-10-26): raw/trade_v2/<api>/, gzip'd response bytes, one manifest row per stored file.
# raw/trade/ (v1) stays read-only: v2 code only reads it, to avoid re-pulling a query that is already there.
RAW_V2 = PROJECT / "raw" / "trade_v2"
MANIFEST_V2 = PROJECT / "raw" / "manifests" / "trade_v2.csv"
CLEAN_V2 = ROOT / "clean_v2"
MANIFEST_V2_COLS = ["path", "sha256", "size", "body_sha256", "body_size", "url", "final_url", "http_status", "content_type",
                    "retrieved_utc", "api", "reporter", "flow", "doc_type", "period", "query", "language", "verified_id",
                    "source", "origin", "kind", "retrieved_at_basis"]
SECRET_PARAMS = {"key", "appid", "subscription-key", "token", "api_key", "apikey", "ocp-apim-subscription-key"}
_ua_v2: dict | None = None


def wait_for_load(limit: float = 7.0, poll: int = 30) -> None:
    """CORPUS_COMMON: before each batch, wait while the 1-minute load average is above `limit`."""
    import os
    waited = 0
    while os.getloadavg()[0] > limit:
        if waited % 300 == 0:
            print(f"load {os.getloadavg()[0]:.1f} > {limit}: waiting", flush=True)
        time.sleep(poll)
        waited += poll


class QuotaExhausted(RuntimeError):
    """The API refused for quota/rate reasons after backing off: stop this API for the day and record where."""


def ua_v2() -> dict:
    """The project's polite User-Agent (evkit.toml `user_agent`; only that field is read)."""
    global _ua_v2
    if _ua_v2 is None:
        ua = UA["User-Agent"]
        f = PROJECT / "evkit.toml"
        if f.exists():
            for line in f.read_text().splitlines():
                s = line.strip()
                if s.startswith("user_agent") and "=" in s:
                    ua = s.split("=", 1)[1].strip().strip('"').strip("'")
                    break
        _ua_v2 = {"User-Agent": ua}
    return _ua_v2


def sanitize_url(url: str) -> str:
    """Drop any secret-bearing query parameter from a URL before it is logged or written to a manifest."""
    from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
    s = urlsplit(url)
    q = [(k, v) for k, v in parse_qsl(s.query, keep_blank_values=True) if k.lower() not in SECRET_PARAMS]
    return urlunsplit((s.scheme, s.netloc, s.path, urlencode(q), ""))


def cache_path_v2(api: str, params: dict, ext: str = "json") -> Path:
    """Like cache_path, under raw/trade_v2/<api>/ and gzip'd. `params` must hold no secret."""
    assert not ({str(k).lower() for k in params} & SECRET_PARAMS), "secret in cache params"
    blob = json.dumps(params, sort_keys=True)
    h = hashlib.sha1(blob.encode()).hexdigest()[:12]
    stem = "_".join(str(v)[:24].replace(",", "+").replace("/", "-").replace(":", "").replace(" ", "")
                    for v in params.values() if v not in (None, ""))
    return RAW_V2 / api / f"{stem[:120]}_{h}.{ext}.gz"


def _manifest_append(row: dict) -> None:
    import csv
    new = not MANIFEST_V2.exists()
    MANIFEST_V2.parent.mkdir(parents=True, exist_ok=True)
    if not new:   # header migration when columns were added: rewrite once with the full header (rows keep their values)
        with MANIFEST_V2.open(newline="") as fh:
            rows = list(csv.DictReader(fh))
            head = list(rows[0].keys()) if rows else []
        if head and head != MANIFEST_V2_COLS:
            with MANIFEST_V2.open("w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=MANIFEST_V2_COLS)
                w.writeheader()
                w.writerows({c: (r.get(c) or "") for c in MANIFEST_V2_COLS} for r in rows)
    with MANIFEST_V2.open("a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=MANIFEST_V2_COLS)
        if new:
            w.writeheader()
        w.writerow({c: row.get(c, "") for c in MANIFEST_V2_COLS})


def read_v2(p: Path) -> str | None:
    import gzip
    t = gzip.decompress(p.read_bytes()).decode("utf-8")
    return None if t == "__NODATA__" else t


def cached_get_v2(api: str, url: str, params: dict, *, cache_params: dict, headers: dict | None = None,
                  ext: str = "json", min_gap: float = 1.0, tries: int = 5, timeout: int = 180,
                  meta: dict | None = None, quota_status=(429,), secrets: tuple = (), load_check: bool = False) -> str | None:
    """GET with an append-only gzip'd on-disk cache under raw/trade_v2/<api>/ and a manifest row per stored file.

    Secrets go in `params`/`headers` only; `cache_params` (the cache key, also written to the manifest as the query)
    must not hold one; pass the key(s) as `secrets` so a response that echoes one is refused, not stored. Returns the text, or None on a no-data status (204/404; stored as a __NODATA__ marker).
    Callers check the load per batch (wait_for_load); load_check=True also checks before this one call.
    Raises QuotaExhausted on repeated quota statuses, RuntimeError on other failures (nothing is stored then)."""
    import datetime as _dt
    import gzip
    from urllib.parse import urlencode
    cp = cache_path_v2(api, cache_params, ext)
    if cp.exists():
        return read_v2(cp)
    cp.parent.mkdir(parents=True, exist_ok=True)
    err, quota_hits = None, 0
    if load_check:
        wait_for_load()
    for attempt in range(tries):
        _throttle(api, min_gap)
        try:
            r = requests.get(url, params=params, headers={**ua_v2(), **(headers or {})}, timeout=timeout)
        except requests.RequestException as e:  # noqa: PERF203
            err = type(e).__name__
            time.sleep(min(60, 3 * 2 ** attempt))
            continue
        if r.status_code in (204, 404) or r.status_code == 200:
            body = b"__NODATA__" if r.status_code != 200 else r.content
            if any(sec and sec.encode() in body for sec in secrets):
                raise RuntimeError(f"{api}: response echoes a secret; not stored | {cache_params}")
            gz = gzip.compress(body, mtime=0)
            tmp = cp.with_suffix(cp.suffix + ".part")
            tmp.write_bytes(gz)
            tmp.rename(cp)
            m = meta or {}
            _manifest_append({
                "path": str(cp.relative_to(PROJECT)), "sha256": hashlib.sha256(gz).hexdigest(), "size": len(gz),
                "body_sha256": hashlib.sha256(body).hexdigest(), "body_size": len(body),
                "url": sanitize_url(url + ("?" + urlencode(params, doseq=True) if params else "")),
                "final_url": sanitize_url(r.url), "http_status": r.status_code,
                "content_type": r.headers.get("content-type", ""),
                "retrieved_utc": _dt.datetime.now(_dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "api": api,
                "query": json.dumps(cache_params, sort_keys=True), "language": m.get("language", "en"),
                "verified_id": "", "source": api, "origin": sanitize_url(url).split("/")[2], "kind": "API response",
                "retrieved_at_basis": "clock time when the response arrived", **{k: v for k, v in m.items() if k in MANIFEST_V2_COLS}})
            return None if r.status_code != 200 else r.text
        msg = r.text[:200].lower()
        if r.status_code in quota_status or "quota" in msg or "rate limit" in msg:
            quota_hits += 1
            err = f"HTTP {r.status_code} (quota/rate)"
            if quota_hits >= 3:
                raise QuotaExhausted(f"{api}: {err}")
            time.sleep(60 * quota_hits)
            continue
        err = f"HTTP {r.status_code}: {r.text[:160]}"
        if r.status_code in (400, 401, 403):
            break
        time.sleep(min(60, 3 * 2 ** attempt))
    raise RuntimeError(f"{api} failed: {err} | {cache_params}")
