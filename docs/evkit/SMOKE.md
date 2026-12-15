# evkit live smoke test (section 2), 2026-10-22

`python -m pipeline.evkit.live_smoke --browser --warcprox` (ported from the kit's trials/live_smoke.py), with evkit.toml's User-Agent
`MATCH-research/0.1 (contact: <the burner address Quinn confirmed>)`. Every number below is from docs/evkit/smoke_results.json, which the run wrote;
captures are in evkit's store (evidence/evkit/store, payloads gitignored, index tracked). Requests to a host were spaced by evkit's gaps;
a host that refused an automated client got no further request; the Wayback Machine got a CDX lookup only; nothing was signed in to.

| Target | Tier | Outcome |
|---|---|---|
| SEC: the 7 filings whose only copy was a truncated Wayback copy (APH, ASML 2021, AMAT, MP, ACMR, ASML 2018, NVDA) | http | **all 7 HTTP 200 and complete** (5.3, 6.6, 2.2, 3.1, 2.7, 6.5 MB and 23 KB; the closing tag present, no extraction warning): the compliant User-Agent works where the original fetches got 403 |
| Federal Register: BIS documents on SME | api | search 200 (3 hits: 2026-00789, 2025-17893, 2025-06591); the newest document's full text 200, 32.7 KB, complete |
| eCFR: 15 CFR 744.6 point in time | api | versions 200 (13 versions, 2017-01-03 to 2025-01-16); **the two full texts HTTP 406**: "This endpoint requires response compression. Send an Accept-Encoding header that permits compression." evkit's fetcher asks for identity encoding (to store the bytes as served); eCFR's versioner refuses it |
| e-Gov: the Foreign Exchange and Foreign Trade Act (324AC0000000228) | api | search 200 (1 match); full text 200, 564 KB, complete. The gate test's quote "居住者" (one word) is "too thin" for evkit's locator by design (it refuses single-word quotes); the text is there to locate a real quote of Art 25(6) |
| Wayback CDX: investor.asml.com/financial-results | api | 200, 0 snapshots (the lookup works; that URL has none) |
| Browser tier: a Federal Register document page | browser (Playwright, Chromium headless) | robots allowed; HTTP 200 but the page is the Federal Register's "Request Access" interstitial (a captcha): **bot protection blocks the browser tier on federalregister.gov**; its API (above) is the way in |
| warcprox + Playwright: the ASML investor site | browser through the recording proxy | **HTTP 403, Akamai "Access Denied"** (2 WARC response records written: the proxy archives at the wire); host not requested again. Bot protection blocks it; the archive tier or a manual capture is the route |

## Fixes (2026-10-22, after the run)
- **eCFR: fixed.** evkit.toml `[accept_encoding]` asks www.ecfr.gov for gzip/deflate (every other host still gets identity); the
  WARC keeps the compressed body as served, the payload is the decoded text. Re-run live: 744.6 at 2023-01-18 HTTP 200, 12.1 KB, complete
  (C-38502b10a3cc73e8); at 2025-01-16 HTTP 200, 17.8 KB, complete (C-05eb9030259e4a8c).
- **Bot-protected sites: the unblock tier, built.** Quinn gave written permission on 2026-10-22 for the free unblock tier on every
  domain. pipeline/evkit/unblock.py: Bright Data Web Unlocker (its free plan) or Zyte API; evkit.toml `[unblock]` (enabled, domains
  `*`, a monthly cap of 4,500 inside the free plan's 5,000); `evkit capture` falls back to it once after a refusal (HTTP 401/403/429 or a
  bot-challenge page), or `--unblock` goes straight to it. robots.txt still obeyed, nothing signed in to, every capture tier
  `unblock` and flagged by the gate. **Live** (Bright Data, zone `unlock`; the key only in .env). A payment method is on the account,
  so Quinn asked to stay well below the free 5,000 credits: the cap is 3,000 a month, every request counted before it is sent
  (evidence/evkit/store/unblock_usage.jsonl, local). 3 requests used: the vendor's test page (HTTP 200); **ASML's investor page HTTP
  200, 74 KB, real content, no challenge** (C-c0751fbe70dc56ea); the Federal Register document page HTTP 502 from the vendor, empty
  (C-063af297956eba58; not retried: the same document's full text comes through the Federal Register API).

## What section 3 needs from this
- The SEC re-captures (7 filings) replace the truncated Wayback copies: their quotes can now be re-checked (section 3.1).
- eCFR: usable (fixed above).
- Bot-protected sites: the API or archive tiers first, the unblock tier last (it costs a credit a request, failed ones included).
