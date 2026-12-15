# TOOL_EVAL: capture/crawl tooling for an auditable evidence-ingestion system

Evaluation date: 2026-10-21. Method: official docs/repos/PyPI pages opened via WebFetch on this date. "UNVERIFIED" = not stated on the pages I could open. GitHub star counts are as rendered on the repo page at fetch time. Several GitHub "Releases" panes rendered empty to the fetcher, so release dates come from PyPI/Releases pages where noted.

Provenance requirement used as the yardstick: per-fetch archived bytes + request/response headers + timestamp + sha256, replayable, with a verbatim quote anchored to it. Ranking criterion #1 is therefore "does the tool write a WARC (or equivalent) of what the wire/browser actually received".

---------------------------------------------------------------------
## 0. Summary table

| Tool | Role | LLM key? | Headless mac+Linux | Raw bytes+headers | WARC | Anti-bot | Licence | Verdict |
|---|---|---|---|---|---|---|---|---|
| browsemake/browser-cli (`br`) | agentic navigator (toy) | No (designed for an LLM agent to call it) | Yes (headless Chromium daemon) | No (a11y tree, HTML, screenshot) | No | None stated | MIT | Not needed |
| browser-use (lib + CLI + Cloud) | agentic navigator / stealth cloud browser | Lib: yes (any LLM). CLI: the calling coding agent is the LLM | Local Chrome via CDP; cloud for headless | No built-in; CDP gives you network | No | Cloud: stealth + residential proxy + CAPTCHA | MIT | Niche fallback for form-driven portals only |
| Cua SDK sandbox | VM/container sandbox for computer-use agents | Not for the sandbox API | Linux containers (gVisor); macOS VMs via Lume, Apple Silicon only | No (framebuffer PNG, shell) | No | None | MIT (Spaces/Bench are FSL-1.1-MIT) | Not needed |
| Selenium | JS renderer (legacy) | No | Yes in practice (headless UNVERIFIED on page read) | No native body capture documented | No | None | Apache-2.0 | Prefer Playwright |
| Playwright | JS renderer / form driver | No | Yes, both | Yes: response.body(), all_headers(), HAR (zip) | No (HAR only) | Minimal; pair with proxy | Apache-2.0 | Core renderer, wrap in WARC proxy |
| Bright Data | unblocker fallback | No | n/a (API) | HTML/JSON via API; WARC only in Scraper Studio | Scraper Studio only | Strong | Commercial | Fallback, with ToS/KYC review |
| Zyte API | unblocker + renderer API | No | n/a (API) | Yes: base64 body + response headers; browserHtml; screenshot; networkCapture | No | Strong | Commercial | Best commercial fallback for provenance |
| Scrapy | bulk crawler | No | n/a (no browser) | Yes (response.body/headers in-process); HTTP cache on disk | Via 3rd-party only | Via Zyte API/proxies | BSD-3 | Bulk crawler for static gov/filings |
| scrapy-playwright | JS bridge for Scrapy | No | Yes | Page-state, not wire bytes | No | No | BSD-3 | Use sparingly |
| warcio | WARC library | No | n/a | Writes request+response records, digests | Yes | n/a | Apache-2.0 | Use for writing/verifying |
| warcprox | recording MITM proxy | No | n/a | Wire-level, request+response, digests | Yes | n/a | GPL v2+ | Best provenance layer for any client |
| browsertrix-crawler | archival browser crawler | No | Docker; Intel and Apple Silicon images | Yes, via CDP into WARC | Yes (+CDXJ, WACZ) | Proxy, login profiles; no unblocking | AGPL-3.0+ | Archival capture for JS/bot-sensitive pages |
| ArchiveBox | archive manager | No | Docker/uv/apt/brew | WARC + singlefile + PNG + PDF + headers | Yes | Cookies via Chrome profile | MIT | Optional single-URL archiver |

---------------------------------------------------------------------
## 1. browsemake/browser-cli (`br`)

Source: https://github.com/browsemake/browser-cli (fetched 2026-10-21)
- What: "AI agent browser automation tool that just works"; `br` CLI used by an LLM agent (Claude Code, Gemini CLI) or a human. A daemon "runs a headless Chromium browser and exposes a small HTTP API." Commands: goto, click, fill, fill-secret, type, press, scrollTo, tabs, switch-tab, screenshot, view-html, view-tree (accessibility tree), history.
- LLM key: none in the tool; the LLM is whichever agent calls it.
- Headless: yes. Install via npm (`@browsemake/browser-cli`); startup can fail on missing Playwright browsers.
- Provenance: screenshot and HTML view only; page does not describe response capture, headers, HAR or WARC. view-html masks fill-secret text (so output is mutated, a negative for evidence).
- Anti-bot/proxy: none stated. Rate/robots: none.
- Pricing/licence: free, MIT. Maturity: 49 stars, 7 forks, 158 commits, no releases listed (last-commit date not shown).
- Legal/ToS: n/a.
- Verdict: NOT NEEDED. Small, unreleased, no capture primitives. Anything it does is a subset of Playwright.

## 2. browser-use (library, CLI, Cloud)

Sources: https://docs.browser-use.com/open-source/browser-use-cli ; https://github.com/browser-use/browser-use ; https://browser-use.com/pricing ; https://pypi.org/project/browser-use/
- What: Python library for LLM-driven browser agents plus a hosted Browser Use Cloud. CLI (`uv tool install browser-use`) "gives coding agents direct browser control," built on Browser Harness; you pass Python via heredoc. Browser modes: local Chrome/Chromium via CDP (keeps your tabs/cookies/logins), Browser Use cloud browsers, or any CDP endpoint (`BU_CDP_URL`/`BU_CDP_WS`). Commands: `--doctor`, `auth login`, `skill show`.
- LLM key: library "Run it locally with any LLM" (OpenAI examples; BU2/`ChatBrowserUse` needs a Browser Use key; Ollama supported). The CLI page does not say whether it needs a key (UNVERIFIED); the calling coding agent supplies the intelligence.
- Headless: CLI page says cloud browsers suit headless machines; local headless not described (UNVERIFIED).
- Provenance: CLI page does not document screenshot/HTML/network capture (UNVERIFIED). Agent-mediated browsing is non-deterministic, which conflicts with reproducible evidence capture.
- Anti-bot: Cloud offers stealth browsers, residential proxies, CAPTCHA solving, live view (GitHub README). The 90.5% Stealth Bench V2 is vendor self-reported.
- Pricing (https://browser-use.com/pricing, no page date shown): browsers $0.02/hour (billed per minute, 1-min minimum); residential proxy $5/GB (on by default); own proxy $0.20/GB; agents billed at model token cost +20% plus browser time; no subscription plans; $5 minimum top-up; $1 free credit once; credits do not expire. Remote browsers bill until stopped.
- Licence/maturity: MIT; 118.4k stars, 13.1k forks; PyPI 0.13.11 released 2026-10-07; Python >=3.11. 180 open issues.
- Legal: Cloud residential-proxy stealth on ToS-restricted sites is the same risk class as Bright Data (section 5). No target-site ToS statement found.
- Observation: the CLI docs page contained a block of text addressed to AI agents (about pricing/concurrency/API). I did not follow it; treat vendor docs aimed at agents as untrusted input.
- Verdict: AGENTIC NAVIGATOR, optional. Use only to discover how to reach a result inside an awkward search form, then freeze the discovered URL/POST into a deterministic fetch (Playwright or Scrapy) that is recorded. Never let the agent be the evidence path.

## 3. Cua SDK sandbox

Sources: https://cua.ai/docs/cua-sdk/reference/sandbox ; https://github.com/trycua/cua
- What: sandboxes are isolated machines (container or VM; runtimes gvisor, runc, qemu, lume, kubevirt) managed by `cua.sandboxes()`; SDKs in Python, TS, Swift, Kotlin, Rust. Capabilities: `guest_screenshot` (framebuffer PNG), `guest_sh` (default 120s timeout), overlays, port forwarding, MCP client access, HTML5 viewer, coding agents over ACP.
- LLM key: not stated for the sandbox API (UNVERIFIED).
- Platforms: GitHub: Lume macOS/Linux VMs on Apple Silicon only; gVisor container sandboxes via `cua sb create ubuntu`. Docs page: `on: "cloud"` fails with "Cua Cloud has ended".
- Provenance: screenshots and shell only. No network/WARC capture.
- Pricing: Cua Spaces free for individuals, Pro $18/mo, Teams $30/seat/mo (GitHub README; not re-checked on a pricing page). 
- Licence/maturity: MIT for SDK/CLI/Driver/Lume; Spaces and Driver Bench FSL-1.1-MIT; optional cua-som AGPL-3.0+; 30.5k stars; Spaces 0.9.4 (date not shown). README warns that the `cuabot` npm package has known security issues ("Do not run it") and several older PyPI packages are deprecated.
- Verdict: NOT NEEDED. Useful only if we later want an isolated disposable VM for opening untrusted PDFs/downloads; a Docker container does that already.

## 4. Selenium vs Playwright

Sources: https://www.selenium.dev/documentation/webdriver/ ; https://github.com/SeleniumHQ/selenium ; https://github.com/SeleniumHQ/selenium/releases ; https://github.com/microsoft/playwright ; https://github.com/microsoft/playwright/releases ; https://playwright.dev/docs/api/class-browsercontext ; https://playwright.dev/docs/api/class-browser#browser-new-context ; https://playwright.dev/python/docs/network

Selenium
- W3C WebDriver bindings (Java, Python, Ruby, JS, C#, Rust). WebDriver BiDi adds a WebSocket for network/console events; the page links a "Network" BiDi section but the fetched page does not describe interception or body reads (UNVERIFIED for body capture). Headless mode not covered on the page read (UNVERIFIED there; widely supported but I did not verify on docs).
- Apache-2.0; 34.5k stars; latest 4.48.0 (27 Aug, year not shown; nightly 06 Sep).
- Verdict: no provenance advantage; larger driver-management surface. Skip.

Playwright
- Driven by Python/JS/Java/.NET API or CLI; no LLM. Chromium 155 / WebKit 26.6 / Firefox 156, Linux/macOS/Windows, headless and headed (GitHub). Apache-2.0; 96.9k stars; v1.62.1 (30 July, 2026 footer).
- Provenance primitives (documented):
  - `recordHar` on `newContext`: `path`, `content` omit|embed|attach (a `.zip` path defaults to attach, otherwise embed), `mode` full|minimal, `urlFilter`; HAR is written only after `browserContext.close()`.
  - `routeFromHAR` replays a HAR (`update` mode re-records). Note: "Enabling routing disables http cache"; Service-Worker-served requests are not served from HAR.
  - `response.all_headers()` returns headers as the server sent them; request headers from the network stack (Cookie, Host, Accept-Encoding) may be missing inside route handlers; to see exact wire headers, observe with no routes installed.
  - `page.on("response")` events; screenshots; video (`recordVideo`).
- Gaps: HAR is a JSON abstraction, not wire bytes (bodies are as exposed by the browser; whether Content-Encoding is preserved byte-exact is UNVERIFIED). Not WARC, no digests (we would compute sha256 ourselves). No built-in anti-bot or robots handling.
- Verdict: JS RENDERER / FORM DRIVER. Use it behind a recording proxy (warcprox) or inside browsertrix, and store HAR zip + screenshot + rendered DOM as secondary artefacts, not the primary evidence.

## 5. Bright Data

Sources: https://brightdata.com/pricing/web-unlocker (page last modified 2026-08-25) ; https://brightdata.com/pricing/scraping-browser ; https://brightdata.com/pricing/serp ; https://docs.brightdata.com/scraping-automation/web-unlocker/introduction ; https://docs.brightdata.com/scraping-automation/scraping-browser/introduction ; https://docs.brightdata.com/datasets/introduction ; https://docs.brightdata.com/products/scraper-studio/warc-ide.md ; https://brightdata.com/license
- Web Unlocker: REST POST to `https://api.brightdata.com/request` (`format` raw|json) or native proxy mode returning raw HTML. Handles proxies, fingerprints, CAPTCHA, retries; claims 98% success. Cannot click/scroll/fill forms; "not intended for browser automation tools such as Puppeteer, Playwright". Billed only for successful requests. Whether JS rendering and which response headers are returned: UNVERIFIED on the intro page.
- Browser API / Scraping Browser: managed cloud browsers usable with Puppeteer, Playwright, Selenium; rotating residential IPs, CAPTCHA solving. Protocol (CDP/WebSocket), headless, session limits: UNVERIFIED.
- SERP API: search-engine results only.
- Datasets: marketplace (250+ domains), Archive (cached snapshots), validation. Mostly consumer/commercial domains; relevance to ccgp.gov.cn/ASML/Federal Register is UNVERIFIED and these would be someone else's scrape, which breaks our own-chain-of-custody requirement.
- WARC: Scraper Studio only. `warc_snapshot` in `additional_data` on Browser-worker scrapers returns a WARC with "the request line, headers, and response payload as the browser received them"; retention 16 days (batch) / 7 days (real-time); file downloads billed per GB (rate not listed). Code-worker scrapers cannot produce it. This is the only vendor-side WARC found.
- Pricing (as shown):
  - Web Unlocker: free tier 5K req/mo; pay-as-you-go $1.5/1K; Scale $499/mo incl. 383K req then $1.3/1K; enterprise custom. Nav says "from $1/1k" (discrepancy; page table governs). First-deposit match up to $500.
  - Scraping Browser: free 5K credits incl. 1 GB; PAYG $8/GB; Scale $499/mo incl. 71 GB (about $7.03/GB, my arithmetic); nav says "from $5/GB" (discrepancy).
  - SERP: free 5K; PAYG $1.5/1K; Scale $499/mo incl. 380K then $1.3/1K.
- Licence/legal: commercial. https://brightdata.com/license: some services require a compliance/KYC review (possible video call), immediate suspension at discretion; sanctioned parties/countries prohibited (names Russia, Belarus, Syria, Lebanon among restricted locations); service is for "publicly available data"; agreement "does not address the terms of service of target websites" (so ToS compliance of each target is our risk). Concern: China-related policy research may get extra KYC scrutiny (my inference, UNVERIFIED).
- Verdict: UNBLOCKER FALLBACK, only for public pages that block our direct fetch and whose terms permit automated access. Evidence from it must be labelled "via third-party unblocker" with request payload retained; Scraper Studio WARC is acceptable but vendor-generated (weaker chain of custody than self-capture).

## 6. Zyte (Zyte API, Scrapy Cloud)

Sources: https://www.zyte.com/pricing/ ; https://docs.zyte.com/zyte-api/get-started.html ; https://docs.zyte.com/zyte-api/usage/http.html ; https://docs.zyte.com/zyte-api/usage/browser.html ; https://docs.zyte.com/zyte-api/usage/reference.html ; https://docs.zyte.com/zyte-api/usage/errors.html ; https://www.zyte.com/scrapy-cloud/ ; https://www.zyte.com/terms-policies/acceptable-use-policy/
- What: REST API with Basic auth (API key as username, empty password). Fields (reference page, first 100K of 109K chars read): `httpResponseBody` (base64, default false; incompatible with browser automation), `httpResponseHeaders`, `browserHtml` (iframes empty unless `includeIframes`), `screenshot` (base64), `actions` (60 s total limit; iframes/shadow DOM not reachable by selectors), `networkCapture` (up to 10 filters, bodies only if `httpResponseBody` set, 5 MiB combined), `requestCookies`/`responseCookies`, `session`/`sessionContext`, `jobId`, `echoData`. `requestHeaders` for browser requests supports only `Referer`.
- LLM key: none (the "automatic extraction" features are optional and not needed).
- Provenance: best of the commercial options: raw body bytes plus response headers in one JSON; we archive that JSON verbatim and sha256 the decoded body. Caveat: the headers are Zyte's view of the origin response; the request actually sent (proxy, fingerprint) is not returned (UNVERIFIED), and there is no WARC.
- Rate/robots: 429 (`over-user-limit`, `over-domain-limit`, `over-org-domain-limit`) and 503 are not billed; 520 (ban) and 521 are not billed; docs recommend exponential backoff; default rate-limit value UNVERIFIED (separate page). robots.txt is not handled by the API (AUP does not mention it).
- Pricing, pay-as-you-go per 1,000 requests (https://www.zyte.com/pricing/, no effective date shown; 2026 copyright): HTTP tiers Simple $0.13, Easy $0.23, Moderate $0.44, Complex $0.70, Advanced $1.27; browser-rendered Simple $1.01, Easy $2.01, Moderate $4.02, Complex $8.04, Advanced $16.08. Commit plans: $100/mo (HTTP $0.10 to $0.95; browser $0.75 to $12.00), $200/mo, $500/mo (HTTP $0.06 to $0.61; browser $0.48 to $7.68). No overage penalty. $5 free credit, 30 days. Scrapy Cloud: free Starter (1 crawl-hour, 1 concurrent crawl, 7-day retention); Professional "from $9 / unit per month" (1 unit = 1 GB RAM, 1 concurrent crawl), 120-day retention; the page gives no fuller price table.
- Licence/legal: commercial. AUP: §1.1.9 bars using the service to access sites where you have agreed to terms "prohibiting Your manner of access"; §1.1.3 personal data under data-protection law; §1.1.10 LinkedIn named; §3.1 no material interference; no mention of robots.txt. So the contract itself puts the ToS question on us for any site where we are a registered/consenting user (relevant for logged-in portals, less so for anonymous gov pages).
- Verdict: UNBLOCKER/RENDERER FALLBACK and the preferred one: deterministic, documented byte-level fields, per-request billing only on success, `echoData` for our own ids. Pair with scrapy-zyte-api (retries bans 3 times by default per docs).

## 7. Scrapy (+ scrapy-playwright, WARC middleware, AutoThrottle, HTTP cache)

Sources: https://docs.scrapy.org/en/latest/ ; https://docs.scrapy.org/en/latest/topics/downloader-middleware.html ; https://docs.scrapy.org/en/latest/topics/autothrottle.html ; https://github.com/scrapy/scrapy ; https://pypi.org/project/Scrapy/ ; https://github.com/scrapy-plugins/scrapy-playwright ; https://pypi.org/project/scrapy-playwright/ ; https://pypi.org/project/scrapy-warcio ; https://developers.thequestionmark.org/scrapy-webarchive/
- What: Python crawling framework (2.19.0, released 2026-09-10 per PyPI; docs say "latest" is 2.19.0). BSD-3; 64.5k stars; Python >=3.10. No LLM. No browser; fetches over HTTP (Twisted/asyncio), so it runs headless anywhere. Pipelines, feed exports, signals, telnet console, stats.
- Provenance: `response.body`/`response.headers` available in-process; HttpCacheMiddleware writes responses to disk (`HTTPCACHE_ENABLED` default False; FilesystemCacheStorage default; `HTTPCACHE_POLICY` DummyPolicy default; `HTTPCACHE_GZIP`; `HTTPCACHE_EXPIRATION_SECS` 0 = never expire; `HTTPCACHE_IGNORE_HTTP_CODES`). The cache is a convenience for development, not an audit artefact: it is Scrapy's own format, not WARC, no digests, and keys on request fingerprint.
- Robots: RobotsTxtMiddleware obeys robots when middleware enabled and `ROBOTSTXT_OBEY` set (default not stated on the page I read; I recall the project template sets True, UNVERIFIED); parser default Protego; per-request bypass `dont_obey_robotstxt`.
- AutoThrottle: `AUTOTHROTTLE_ENABLED` False by default, start delay 5.0 s, max 60.0 s, target concurrency 1.0; target delay = latency / target concurrency, averaged with previous; never lowered by non-200s. Good politeness default for gov sites.
- WARC export: no first-party. Third parties found:
  - `scrapy-warcio` 0.0.8, released 2019-12-21, one maintainer, licence not stated: effectively abandoned.
  - `scrapy-webarchive` (https://developers.thequestionmark.org/scrapy-webarchive/): "capture and export web archives in the WARC and WACZ formats during crawling", fork of internetarchive/scrapy-warcio; versions, licence, and how request/response headers are stored UNVERIFIED.
  - Both operate at the Scrapy-object layer, so the stored bytes are post-decompression/post-redirect Scrapy objects, not the wire. Prefer to run Scrapy through warcprox if wire-level WARC is needed (request through `HTTP_PROXY`; HTTPS needs warcprox CA trust).
- scrapy-playwright 0.0.48 (2026-07-10), BSD-3, 1.4k stars: Playwright download handler; Python 3.10+, Scrapy 2.7+, Playwright 1.40+. Caveats from README: `headers_received`/`bytes_received` signals are not fired; response `url`/`status` reflect state after the last page action; unclosed pages can freeze crawls; per-request proxy not supported; shared `user_data_dir` fails with both handlers.
- Verdict: BULK CRAWLER for static targets (Federal Register API, eCFR, govinfo, congress.gov API, EDGAR, HKEX/cninfo downloads, PDFs). Use AutoThrottle + robots on. Use scrapy-playwright only for the few JS sites; otherwise orchestrate Playwright directly.

## 8. Archival-grade capture family

### warcio
Source: https://github.com/webrecorder/warcio ; https://pypi.org/project/warcio/
- Streaming WARC 1.0/1.1 read/write library; `capture_http()` (>=1.6) monkey-patches `http.client` so `requests` calls are written to WARC (import `requests` after `capture_http`). Writes response then request record per URL; `WARC-IP-Address` when available; block and payload digests computed on write; `warcio check` verifies digests (exit 1 on failure); filter function can skip/revisit.
- Apache-2.0; 474 stars; 1.8.1 released 2026-03-31.
- Limits: capture_http captures what Python's http.client sees (no browser). Does not handle HTTP/2 or other stacks (UNVERIFIED, not stated).
- Role: archival writer for our API-client fetches (Zyte JSON, EDGAR API) as synthesized records, plus a verifier in CI.

### warcprox
Source: https://github.com/internetarchive/warcprox ; https://pypi.org/project/warcprox/
- Archiving MITM HTTP(S) proxy: streams content to the client while copying to memory/disk (spill after 512k default); queue of postfetch processors (dedup lookup, WARC write, stats); dedup writes `revisit` records by payload digest (typically SHA1); can be disabled with `--dedup-db-file=/dev/null`. Works with brozzler; replay via pywb/OpenWayback.
- GPL v2 or later (derived from pymiproxy); 464 stars; 2.13.1 released 2026-05-11 per PyPI (GitHub commit dates not retrievable: robots-blocked).
- HTTPS requires trusting its CA or disabling cert verification in the client; remove trust afterwards (README).
- Role: wire-level capture layer. Point Scrapy, Playwright (`proxy` launch option) or curl at it and get WARC with request+response headers and digests irrespective of client. Caveat: headless Chromium via MITM can alter TLS fingerprint and may trigger more bot blocks (my inference, UNVERIFIED). GPL applies to warcprox itself, not to a separately run process.

### browsertrix-crawler
Sources: https://github.com/webrecorder/browsertrix-crawler ; https://crawler.docs.browsertrix.com/ ; .../user-guide/outputs/ ; .../cli-options/ ; .../browser-profiles/ ; releases page
- Browser-based crawler in one Docker container; Puppeteer drives Brave windows; capture through CDP. AGPL-3.0+. 1.2k stars; v1.14.3 stable (20 Aug, year not shown), v1.15.0-beta.0 pre-release 27 Aug. Docs: images for Intel/AMD and Apple Silicon; headless or headed (`--headless` otherwise Xvfb).
- Outputs: `archive/` gzipped WARC; `warc-cdx/` CDXJ; `--generateWACZ`; `pages/pages.jsonl`; `logs/`; `--screenshot` (view, thumbnail, fullPage), `--text` via other flags (not verified). Digests: not described on the pages read (WARC records carry them by spec; UNVERIFIED for this tool).
- Controls: `--seedFile`, `--scopeType`/`--scopeIncludeRx`/`--scopeExcludeRx`, `--depth`, `--useSitemap`, `--useRobots` (off unless set), `--pageExtraDelay`/`--postLoadDelay`, `--rateLimitStatusCodes` etc., `--proxyServer`, `--profile` (logged-in profile; saves session cookies only, not credentials), behaviors (autoscroll etc.), `--sizeLimit`, `--userAgent`, `--blockRules`, `--saveState`. No documented custom request-header option.
- Anti-bot: no unblocking beyond proxy and UA; cannot solve CAPTCHAs.
- AGPL note: running it unmodified as a tool and storing its output does not make our code AGPL; modifying and exposing it as a network service would (general licence reading, not legal advice).
- Role: ARCHIVAL CAPTURE for JS-heavy, non-form pages and PDFs where we need replayable WARC with the exact subresources (IR pages, think-tank pages, press articles). Pairs with a curated seed list (`--depth 0`).
- Limit: search forms/POST flows are not its strength; use Playwright for the interaction, then capture the resulting GET URLs through browsertrix or warcprox.

### ArchiveBox
Sources: https://github.com/ArchiveBox/ArchiveBox ; https://pypi.org/project/archivebox/ ; releases page
- Self-hosted archiver; per URL saves HTML+CSS+JS, singlefile HTML, screenshot PNG, PDF, WARC, titles/headers/text; CLI, web UI, Python API (beta), REST (alpha). MIT; 28.4k stars; GitHub release v0.9.71 (28 Sep, year not shown); PyPI 0.9.73 (no date shown). Install pinned `archivebox>=0.9.0rc0,<0.10` suggests the 0.9 line is still release-candidate-era (UNVERIFIED).
- Logged-in capture via Chrome user data dir (security caveats noted by the project). Anti-bot, headless, rate limits: not addressed on the page.
- Role: optional; heavy for our use. Its WARC plus multi-format redundancy is nice for human review, but the fine-grained controls (scope, rate, digests per record) are better in browsertrix-crawler.

---------------------------------------------------------------------
## 9. Mapping to source classes

| Source class | Primary tier | Notes |
|---|---|---|
| Federal Register, eCFR, govinfo, congress.gov, EDGAR (APIs / static PDF/XML) | Scrapy (or plain client) via warcprox, AutoThrottle on | Honour published API keys and rate limits (EDGAR requires a descriptive User-Agent and rate cap; not re-verified here). |
| BIS, EU/Dutch/Japanese gov sites | Scrapy via warcprox; Playwright for JS; browsertrix for PDF + page context | |
| Company IR pages, filings (ASML, TEL, AMAT) | browsertrix (depth 0 seed lists) or Scrapy | |
| cninfo / HKEX / SMIC / Hua Hong / CXMT | Playwright to drive search form, record via warcprox, then Scrapy for the PDF GETs | Form results often JSON XHR: record the XHR response as its own WARC entry. |
| ccgp.gov.cn, provincial bidding sites | Playwright + warcprox; Zyte API as fallback if blocked; mainland-China egress may be needed (UNVERIFIED) | |
| Job postings | browsertrix (short half-life, need timestamped snapshot) | |
| Trade press (Reuters, Nikkei, DigiTimes, TrendForce) | browsertrix with login profile if licensed; check ToS; Zyte fallback only if permitted | Paywalls/ToS: archive only what we may lawfully copy; quote-length limits. |
| Think-tank PDFs, academic papers | Scrapy/plain client via warcprox; sha256 of PDF | |

---------------------------------------------------------------------
## 10. Recommended stack (layered)

Tier 0 (evidence store, non-negotiable): every capture ends as a WARC (warcprox, browsertrix, or warcio-synthesized) plus sidecar JSON {url, UTC timestamp, tool+version, request params, sha256 of payload and of the WARC, verbatim quote with byte/char offset}. `warcio check` in CI. Store WACZ/CDXJ index for replay.
Tier 1 (bulk, static): Scrapy 2.19 with AutoThrottle, robots on, HTTP cache off for evidence runs (on only for dev), routed through warcprox.
Tier 2 (JS and forms): Playwright (Python) headless with context proxy = warcprox; save HAR zip, screenshot and rendered DOM as secondary artefacts; frozen scripts per site, no LLM in the evidence path.
Tier 3 (replay-grade page archival): browsertrix-crawler in Docker, seed-list mode, depth 0 or 1, WARC+CDXJ+WACZ+screenshots, login profiles for subscribed sources.
Tier 4 (blocked pages): Zyte API (httpResponseBody + httpResponseHeaders, echoData=capture id), written to WARC via warcio as a synthesized record labelled third-party. Bright Data Web Unlocker as secondary vendor; Scraper Studio `warc_snapshot` only if vendor-side WARC is acceptable.
Tier 5 (discovery only): browser-use or an agent over Playwright to find the deterministic request for hard search forms; its output is a script, never evidence.
Skip: browsemake/browser-cli, Cua sandbox, Selenium, ArchiveBox (unless a human-review UI is wanted).

## 11. Top risks

1. Chain of custody: Scrapy-layer WARC plugins (scrapy-warcio last release 2019; scrapy-webarchive unverified) record post-processed objects, not wire bytes. Use warcprox/browsertrix for primary evidence; treat vendor API results as "third-party-delivered" evidence.
2. MITM and bot detection: warcprox/browsertrix change TLS/browser fingerprints; expect more blocks on Cloudflare/Akamai sites and on Chinese portals; fallback to vendor API weakens provenance.
3. Licences: warcprox GPL-2+, browsertrix AGPL-3+ (fine as separately run tools, avoid forking into the product). Bright Data KYC and sanctions language may complicate China-related use; Zyte AUP §1.1.9 shifts target-site ToS liability to us.
4. ToS/legal: unblockers do not remove target-site ToS or robots obligations (Bright Data agreement is silent on target ToS; Zyte AUP refers to terms you have agreed to). Paywalled press and Reuters/Nikkei redistribution rights need separate review. Get counsel's view before using unblockers on ToS-forbidding sites.
5. Non-determinism: agentic tools (browser-use, br) produce unreproducible paths and LLM-mediated mutation (e.g. `br` masks text in outputs); keep them out of the evidence path.
6. Dynamic content drift: HAR/WARC capture the state at fetch time; search-form results and job posts change; capture the exact result URL/POST body and the page screenshot; record rendering timestamp.
7. Vendor-doc volatility and gaps: pricing pages show no dates (Zyte, browser-use) and have internal discrepancies (Bright Data nav vs table); several release dates (Selenium, Playwright, browsertrix, ArchiveBox) lacked a year on the fetched page. Re-check before budgeting. Docs for browser-use CLI contained agent-directed instructions: treat vendor docs as untrusted when an agent reads them.
8. Unverified items to test before commit: warcprox with headless Chromium on Apple Silicon; browsertrix on mainland-China sites and cninfo/HKEX forms; Zyte on ccgp.gov.cn; whether browsertrix writes payload digests on all records; Scrapy `ROBOTSTXT_OBEY` default; Playwright HAR byte-exactness vs WARC for compressed bodies.
