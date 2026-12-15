# Evidence ingestion and hill-climbing on evidence: design

Status: prototype (`evkit`, this folder), tested offline in a sandbox and against the project's own archive on
2026-10-21/22, then reviewed adversarially four times by independent agents and hardened (section 7). Live-network steps are written but must first run on the Mac (`trials/live_smoke.py`).

## 1. The goal, stated so it can't be gamed
Claude Code should be able to loop: pick the parameter where evidence is worth most, find records, capture them, extract
claims, verify them, and change the parameter's derivation by the project's range rule, then repeat. The thing being
climbed is **the share of the headline's value of information that rests on judgement**, not the width of ranges.
Two consequences:
- A campaign that finds widening or contradicting evidence has succeeded: it moves judgement onto evidence. Adoption
  never depends on the direction of the change or its effect on the headline.
- Every guard below exists because a loop rewarded for "narrower" would find narrowing evidence. The defences are
  pre-registration, logging every result, a verifier who never sees the range, mechanical checks a model cannot talk
  its way past, and the range rule applied by code.

## 2. What the trials found
| # | Trial | Result |
|---|---|---|
| T1 | Is each evidence row's number in its own quote? (847 rows with a quote and a number) | 83 (9.8%) are not, and declare no derivation; 46 of them are grade A. The project's quote check verifies the quote, not the number. |
| T1b | T1 under the final strict rules (exact numbers, one declared scale that must fit) | 131 of 847 (15.5%) have a number not written in the quote and no derivation (64 grade A); 280 more are declared derived. The 48 extra rows over T1 passed only through loose matching (tolerance, scale guesses, word numbers): under evkit they need a formula. |
| T2 | Re-locate all 1,631 checkable quotes with evkit's locator (final version) against the project's cached texts | Of 1,370 rows the project accepts as exact or normalised, evkit locates 1,158 (85%; most of the rest are text-version differences between the cached text and the excerpt the project matched). It rejects 35 (2.6%) on purpose: 15 where the meaning tokens differ (9 of them XML tag names in the trial's cached statute text, an artefact), 8 where elided text contains a negation, 12 too thin (bare numbers, one-word fragments). Of the 116 the project accepts as "fuzzy", evkit rejects 23 for a changed word or number. Of the 116 the project accepts as "fuzzy", 10 differ in meaning (a number), all grade A: about 2 are real (a table quote keeping one of two columns: 2.5 vs 2.0 CD uniformity), the rest bill PDFs' line numbers. Fix: strip legislative line-number gutters at extraction. |
| T2b | Completeness of the raw layer | 28 of 993 HTML captures end mid-markup, including **7 of the 9 Wayback copies of SEC filings** (one at exactly 5 MiB, the Wayback capture cap). 42 evidence rows (20 grade A) and 5 derivations read them. They were Wayback copies only because sec.gov returned 403, which is what SEC does to requests without a contact address in the User-Agent: fixable directly. |
| T2c | Fetch failures by domain (190 of 1,408 sources) | sec.gov 54 (User-Agent), web.archive.org 14 (rate), ecfr.gov 9 and congress.gov 5 (use their APIs), investor.asml.com 8 (bot protection: browser tier, then unblocker), the rest scattered. |
| T3 | warcprox in front of Playwright Chromium and of `requests` | Works: document and XHR (the JSON that carries the numbers) both archived at the wire with payload digests. Install needs Python 3.12 and an old setuptools for `urlcanon` (documented). |
| T4 | browser-use CLI (agent-driven, no LLM key: the calling agent is the brain) over CDP to a headless Chromium proxied through warcprox | Works: the agent clicked through to a JS page; warcprox archived the page and the JSON behind it. This is the pattern for forms and portals: **the agent navigates, the proxy archives, the evidence is the archived record.** |
| T5 | Scrapy list→detail spider through warcprox | Works: robots.txt fetched and obeyed, AutoThrottle, detail page and its JSON endpoint archived; `captures_from_warc` splits the crawl WARC into byte-exact per-record captures. |
| T6 | Three full campaigns by researcher subagents on the project corpus (West; allies; scanner service, the last under the final rules), each gated against the archived bytes; West also through a blind Opus verifier | 12 packets, all quotes and numbers verbatim (12/12 pass the gate). The blind verifier accepted **0 of 4** West packets: 3 measured a look-alike quantity (transformer import share, data-centre share of electricity) and 1 needs a definition ruling. Allies: 5 of 8 packets "unclear" because the parameters (leakage share under a lever) are not what any record states. Detail §6. |
| T7 | Researchability of the top 60 learnable targets (definition check) | 23 of 60 (34% of their value of information) are placeholders, counterfactuals or model-internal quantities with no observable, mostly in West and HBM back end. They need a definition card before any search. |
| T8 | Live API shapes (Federal Register, eCFR versioner, EDGAR full-text search, Wayback CDX, e-Gov v2) | All as coded. eCFR gives point-in-time text (744.6 at any date); e-Gov is back up, so Q8's grade-C Japanese points can be re-opened at grade A. EDGAR phrase search matches company names ("immersion" → Immersion Corp): always filter by CIK. |

## 3. Architecture
```
 target selection ──> definition card ──> plan (pre-registered, hashed) ──> discovery ──> capture ──> extract
 (VOI x gapness x        (observable, unit,     (narrows_if / widens_if,     (APIs, corpus,   (tiered; every      (page-mapped
  researchability x       population, as-of,     queries, stop rule)          search, agent   byte through        text, tables,
  block yield)            what record measures)                               navigation)     warcprox)           completeness)
      ^                                                                                                               |
      |                                                                                                               v
 value of information <── fast model run <── derivation <── range rule <── blind verifier <── mechanical gate <── claim packet
 recomputed (lead slice,   (after the perf      (CONVENTIONS   (code: A or     (grade, definition  (G1-G6: capture,     (verbatim quote,
 ~minutes)                  hill-climb)          s.2, via       2 independent   fit, provenance;    quote, numbers,      numbers, scale or
                                                 ingest)        B to narrow)    never sees range)   dates, relays)       formula, as-of)
```
Every arrow writes to an append-only file: ledger, packets, gates, verdicts, proposals, claims, then the project's own
ingest and derivations. A campaign can be replayed and audited from those files.

### 3.1 Capture tiers (what fetches, in order)
| Tier | Tool | Use | Provenance |
|---|---|---|---|
| api | `evkit.connectors` (requests) | Federal Register, eCFR (point-in-time), govinfo/congress.gov (key), EDGAR (UA with contact), e-Gov, EUR-Lex/wetten (SRU), OpenAlex/Crossref, cninfo, HKEX, Comtrade (key) | WARC (request+response), sha256, tier=api |
| http | `HttpFetcher` (requests + warcio), or Scrapy for bulk | static pages, PDFs; list→detail portals (procurement, job boards, press-release indexes) | WARC; robots obeyed unless overridden with a logged reason |
| browser | Playwright through warcprox | JS pages; keep the served bytes, the rendered DOM, screenshot and every XHR | wire-level WARC; quotes found only in the rendered DOM are flagged, and the XHR/JSON is preferred |
| navigate | browser-use CLI (or Claude in Chrome) driving a CDP browser through warcprox | search forms, multi-step portals, logged-in reading Quinn authorises | the agent's actions are not evidence; the proxy's WARC is |
| archive | Wayback CDX + `id_` replay | dead pages, historical versions | marked; completeness checked (the 5 MiB cap) |
| unblock | Zyte API (first), Bright Data Web Unlocker (second) | only when the above fail on a public page, per-domain allowlist, Quinn's approval | vendor JSON stored as WARC, tier=unblock, flagged "third-party fetch: check site terms" |
| manual | file Quinn or an agent saved by hand | paywalled reports Quinn has access to | hashed, tier=manual |
Not adopted: browsemake/browser-cli (immature), Cua sandbox (a desktop VM; nothing here needs one), Selenium (Playwright
does more with less), browsertrix-crawler and ArchiveBox (good replay archives, but heavier than warcprox for what we
need; browsertrix is worth revisiting for whole-site crawls of IR sites). Detail: `docs/TOOL_EVAL.md`.

### 3.2 Storage
Content-addressed captures (`C-` + sha256 of URL and payload), append-only, verified on read (payload hash and the
WARC record must agree). The project's raw layer keeps one capture per source and never overwrites; the bridge
(`evkit/project.py`) adds later captures beside the first (`raw/sources/<S-id>/captures/<C-id>/`) and imports the
existing ones byte-exact (tested: hashes match the project's manifest). Ingest then runs with `--no-fetch`, so a quote
is always checked against the bytes it was read from.

### 3.3 The gate (mechanical; `evkit/claims.py`)
G1 capture exists, hashes agree, not an error page; incomplete payloads warned. G2 quote in source: exact, normalised,
or fuzzy - and **a fuzzy match may never change a digit**. G3 every reported number is in the quote, directly, by a
declared scale, or by a formula over quoted inputs that reproduces it. G4 dates sane. G5 a relay cannot carry
"official" provenance and is keyed to its original. G6 rendered-DOM-only quotes flagged. Gate results are recorded,
never repaired by the gate.

### 3.4 Verification (agent; `docs/VERIFIER.md`)
A separate agent that did not find the claim and is not shown the current range: reads around the quote, checks the
definition fit (the largest error class in the phase 7 census), names the original source for independence, grades
A-D, and gives the mapping onto the parameter (`mapped_low/high`) or rejects. `needs-human` goes to Quinn.

### 3.5 Range rule (code; `evkit/hillclimb.py:range_rule`)
CONVENTIONS §2 mechanised: narrow or move the central only on one grade-A (or primary grade-B) source or two
independent grade-B sources; otherwise widen only; independence by original source, so two articles relaying one
TrendForce note count once; point evidence narrows only with a margin the derivation states; weaker evidence outside
the new range is kept in it and reported as a conflict until someone rules. The output is a proposal row; Claude Code
writes the derivation (method, evidence ids, reason, before-range) and regenerates params, as now.

### 3.6 Target selection and the loop
`select_campaigns`: value of information (conditional EVPPI from the gap list) x gapness (grade none/D high, A low) x
researchability (0.3 until a definition card exists) x block yield (an upper-confidence bound learned from finished
campaigns: value of information recovered per campaign-hour). Campaigns are per block, up to 8 parameters, because one
record (an ASML 20-F, a Section 232 report) informs several. Each campaign: preflight (counts only) -> definition cards
where flagged -> plan -> search/capture/packets (researcher subagent) -> gate -> blind verifier (separate subagent) ->
range rule -> derivations -> fast model run -> recompute value of information -> record block yield -> next.
Parallelism: several campaigns at once on different blocks; one verifier per campaign; never the same agent for both.

### 3.7 Audit
Per campaign (`evkit audit`): queries planned/unplanned, results by disposition, packets by direction, packets passed,
queries per accepted packet. Across campaigns: the share of filed packets that widen, against the share found (a
falling widen share is a warning), the census-style error rate on a random 10% of accepted claims re-verified by a
fresh agent, and the judgement share weighted by value of information over time.

## 4. Risks and how the design handles them
| Risk | Handling |
|---|---|
| Goodhart: the loop learns to find narrowing evidence | adoption blind to direction; ledger audit of widening share; pre-registered plans; blind verifier; code applies the rule |
| Hallucinated or altered quotes and numbers | gate G2/G3 against archived bytes; fuzzy never forgives digits |
| Relays counted as independent (the CTS problem: 37 derivations cite one report) | independence key = original source; range rule counts originals |
| Definitional mismatch | definition cards; verifier maps or rejects; lint flags obvious inversions |
| Truncated or stub captures | completeness checks; re-capture direct (SEC with UA) |
| Pages change or vanish | capture once, content-addressed; Wayback as fallback, marked |
| Terms of service, unblockers | off by default; per-domain allowlist; Quinn approves; tier recorded on every claim |
| Secrets | keys only from env; redacted from stored URLs; never in captures |
| Cost/time sprawl | stop rules in the plan; block-yield bandit moves effort to where it pays |

## 5. What Quinn decides (short list)
1. The contact address for the User-Agent (SEC requires one; it is sent to every site).
2. Unblocker: allowed at all? Budget (Zyte pay-as-you-go is cents to dollars per 1,000 pages) and which domains.
3. Logged-in sources (Bloomberg, Nikkei, FT, Wind) via Quinn's own sessions in the navigate tier: allowed, and stored
   how (manual tier, private)?
4. How often range changes from campaigns need his review: every change, only narrowing ones, or a daily batch.

## 6. The campaign trials in detail (T6)
**West (trial 1).** 16 queries, 4 packets, all on electrical steel (GOES), all quoting one archived page relaying a May
2026 NLR report. Gate: 4/4 pass (quotes and numbers verbatim). Blind verifier: W-001 (90% import reliance) needs a
ruling on what the model's "supply" means; W-002/W-003 rejected (they measure transformers, and the dates were the
relay's, not the data's: a 2021 BIS figure and a 2023 USITC figure); W-004 rejected (data-centre share of electricity is
not data-centre share of steel demand, and it is a 2028 scenario). Reading the model code settles W-001's question:
`west.goes.supply_own` is supply capacity from every origin over baseline demand, so an import share does not measure
it. Its own note cites "90% import reliance" and its central is 0.9, which is worth a look (listed for Quinn, not
changed). Six of the eight targets had no corpus coverage; most were placeholders or counterfactuals.
Process failures it exposed, now fixed: the researcher searched the corpus before registering the plan (search now goes
only through `evkit search`, which refuses without a plan and logs itself); packets mentioned the current range and
carried a `direction` field, which told the verifier the range (the verifier now reads `evkit blind` output); no
pre-plan check of researchability (`evkit preflight`, counts only); no lint before capture (`evkit lint`).

**Allies (trial 2, revised tools).** Preflight, plan, then 16 queries through `evkit search` (6 planned, 10 unplanned:
logged, which is the point), 22 dispositions, 8 packets, lint 8/8 clean, gate 8/8 pass once the archived WARCs were
resolved (`evkit gate --raw-root`). Direction: 1 widens, 1 confirms, 1 shifts, 5 unclear. The unclear ones are vendor
China sales shares filed against "share of a lever's cut that still reaches China": the parameter is model-internal,
and its observable proxies (ally export series by HS code before and after each control, e.g. the project's own
`trade_data/out/A3_gacc_litho_from_NL_monthly.csv`) were not in the document corpus. Lessons, now fixed: search showed
no snippets and logged one row per text version (418 'seen' rows), now one row per source with two snippets; the gate
could not resolve corpus sources (now imports the archived WARC byte-exact). Not yet fixed: project data files are not
searchable through evkit (they should be: they are the right evidence for leakage and decay).
A data-quality finding on the way: source S-be3e39e356 is titled "CTS_DUV_2026.pdf" in sources.csv but its URL and
text are a SemiAnalysis article. Evidence rows citing it may carry the wrong attribution.

**Scanner service (trial 3, final rules, with two definition cards).** 21 queries (8 planned), 7 documents opened,
1 packet (filed against the wrong parameter because nothing else fitted: now a `note`). The corpus is the record of
what Q1 already found for these parameters, so it is mined out: the leads are new web documents (RSLaser milestones,
domestic ArF source deliveries). Tool problems it found, fixed: plan queries written as objects crashed search after
the plan was frozen (now validated at registration); refinements of planned queries counted as unplanned (now
planned); no way to record relevant-but-unmappable evidence (`evkit note`), negative results (`--params` on search,
zero-hit counts in the audit), or read a long hit (`evkit show`); preflight counted keyword hits with no number near
them (now counts both).

**What the trials say about the loop.** The mechanical parts work and are cheap. The archive the project already holds is largely mined: the
gains will come from new captures, which is why the live smoke test and the http/browser tiers come first in the
Claude Code prompt. The binding constraints are upstream
(is the parameter researchable as defined; is the right corpus or dataset in reach) and at verification (definition
fit). Hence the order in the Claude Code prompt: definition cards first, then campaigns, with the verifier reading the
cards and never the range.

## 7. Independent reviews and what changed
An agent that had not seen the code tried to get wrong evidence through. It found 20 defects (5 critical), each now a
regression test (`tests/test_review_regressions.py`, `tests/test_cli_e2e.py`) next to controls proving that legitimate
claims still pass:
- **A packet edited after gating skipped the gate.** Gates and verdicts are now keyed by a hash of the packet as filed;
  duplicate ids are refused.
- **A formula could output anything** (`a*0+0.37`), and only one of value/low/high was checked. Constants are limited to
  unit factors, every input must be used, and each reported number is justified on its own.
- **Fuzzy matching forgave changed digits** ("rose 5%" vs "15%", "1.25" vs "12.5"), and read numbers had a 0.5%
  tolerance. Numbers are compared as tokens (digits, decimal position, sign); no tolerance on read numbers.
- **Content addressing was never checked**, so an edited payload with an edited hash passed. The id is recomputed, the
  WARC record must be for this URL, and every capture is in a hash-chained index (commit `index.jsonl` to anchor it).
- **Missing independence keys counted as independent; "false" parsed as true; mapped bounds were free numbers.**
  Verdicts are validated strictly, keys canonicalised and required, and mappings are expressions applied to gated
  numbers.
- **The range rule** collapsed point evidence to zero width, hid conflicts between A/B claims, ignored the evidence
  already behind a range, and mislabelled widening. All fixed; point evidence needs a stated margin.
- **Pre-registration was not enforced** on packets. The gate now requires a planned parameter, a logged query and a
  logged capture, and the plan must be in a registry outside the campaign directory (`~/.evkit/plans.jsonl`), dated
  before the first query.
- **The blind view leaked the range** (translations, formula rationales, percent forms, the plan in the same folder).
  It is now an allow-list, redacts several number formats, and goes to a separate `verify/` directory.
- **The yield bandit would have rewarded narrowing** and never explored. It now rewards the drop in judgement share
  weighted by value of information (widening counts) and tries untried blocks first.
- Smaller: ordinal words as shares, "5 kg" as 5000, signs dropped, superscript footnotes folded into digits, quotes
  stitched from unrelated sentences, NaN and impossible dates, manual captures posing as fetched pages, robots only on
  the first hop, Content-Encoding headers not matching stored bodies, a narrow search-page filter.
A second adversarial review (fresh agent, after the fixes) found 15 more, 4 critical; all fixed, each with a regression
test (`test_review_regressions.py`, second half):
- exact matches ignored number boundaries ("250 units" cut from "1,250 units", "5%" from "-5%"): every match path now
  requires the fragment's meaning tokens (numbers with sign and decimals, Q1-style labels, scale words, number words,
  negations) to be whole tokens of the passage;
- formulas manufactured constants (`a - a + 12`, `a/a`): constant sub-expressions and powers are refused, and the
  result must depend on every input;
- fuzzy matches changed scale words, number words and labels ("million" to "billion", "five" to "fifty", "Q1" to "Q3");
- a copied plan hash passed pre-registration: the plan record is re-hashed and the registry entry must be this
  campaign's; an empty parameter list is refused; a packet's capture must be logged under its own query;
- `propose` trusted `gates.jsonl`: it now re-runs the gate;
- CJK compound scales (3千万, 1.5万亿) and SI prefixes (5千克 is 5 kg); 兆 is refused (mega or trillion);
- compound number words ("twenty-five", "five hundred thousand"); scales now apply only to numbers they fit
  (percent->fraction only to percents; thousands/millions/billions never to years);
- rounding precision was inferred from repr(); formulas now declare `round_to`;
- imported WARCs could pose as fetched (now tier "import", flagged); cross-host redirects are flagged and the final
  URL is cited; elided quotes cannot drop a negation; the blind view leaked through ids, units and formula names;
- valid evidence was refused: European number formats (`number_format: "eu"`), typeset group spaces, currency
  prefixes (RMB5.2bn), accounting negatives "(5)", range dashes read as minus signs, Hangul text, GBK pages whose
  charset is only in the HTTP header, distant or reordered quote fragments (now allowed and flagged), short table
  quotes (now allowed and flagged), point estimates that always "conflicted" (the margin now applies first), one bad
  verdict aborting a whole `propose` run.
Accepted trade-offs: digits grouped by a plain space ("1 234") read as two numbers, because table cells must not
merge; the researcher declares a formula instead. One-sided claims ("at least 30%") go to a person.

A third review (fresh agent) found 2 critical and 6 major issues, nearly all of one kind: **levers that narrow a
range were set after the evidence was seen, with no mechanical tie to the record.** Fixed, each with a regression test:
- formulas could still build constants by addition (`a/1e9 + 24 + 7 + 3 + 3`) or cancel inputs (`a - b + 12`): a
  constant may now only multiply or divide, each input must be a distinct number written in the quote, and the
  result must have an elasticity of at least 0.1 to each input (the verifier's `mapping_expr` obeys the same rules);
- a forged `gates.jsonl` line skipped pre-registration: `propose` now rebuilds everything from packets, ledger and
  verdicts, re-running the full gate (G0-G6) and resolving the capture itself; verdicts can be signed with a key only
  the verifier's environment holds (`evkit verdict`, `EVKIT_VERIFIER_KEY`);
- independence came from the verifier's free text: it now comes from the record (the document's host and path, or
  the relayed original), so two packets from one document are one source;
- one grade-B "primary" source narrowed alone: only grade A narrows alone, and a relayed number cannot be primary;
- the point margin was chosen at `propose` time: it is now pre-registered per parameter in the plan and recorded on
  every proposal;
- fuzzy matching forgave whole-word changes (imports/exports, tonnes/kilotonnes, year/month, China/Chile): it now
  forgives only spelling-level edits, split or joined words and alignment slack, and names any word change;
- far-apart elisions could drop a negation: the text on both sides of every cut is checked; the negation list is
  word-level for Chinese, Japanese and Korean, and "Docket No. 2402" is not a negation;
- smaller: the verifier's copy of gate results leaked ids; `evkit query` let a researcher declare a query planned;
  Korean 억/조/만, Japanese △ negatives, more currency codes, 万/亿 table units (1e4, 1e8 factors) and "5-10%" are
  now read; `targets --cards-dir`; `capture --manual` and connector searches in the CLI; plans identical across
  campaigns no longer collide; lint runs the gate's number checks.
A fourth, short review checked those fixes (all six reproducers fixed or refused) and found two more ways to make one
document look like two, or a typed space make a number; both fixed and tested: a quote that groups digits with a
typeset space must find the same grouping in the source ("Line 3 400 tonnes" cannot become 3,400); identical bytes
filed under two URLs are one source (independence keys merge on the payload hash); a relayed original must be named
within 400 characters of the quote; and only gate results the ledger recorded reach the verifier.

The third reviewer's summary of what remains: the separation between researcher and verifier is enforced by files, keys
and convention, not by the operating system. Run the two as separate subagents with separate environments, and keep
the verifier key out of the researcher's.

Block RR (hill-climb, 2026-10-23; docs/hillclimb/readings/RR.md) closed two gaps that campaign 5 exposed.
- Independence is now keyed to the producer, not to the document. A source's key is its registrable domain, the filer's
  CIK for an EDGAR filing, or the document itself on a repository host. A relay is keyed to its original. The verifier's
  named original and the payload hash are added as aliases. Two claims are one source when any of their keys match, so a
  key can only merge sources, never split them. Two of Bloom Energy's releases counted as two sources before this change.
- Claims now have a kind: point, range, attainable, lower_bound or upper_bound. An attainable instance only widens. A
  bound narrows its own end only on the rule's threshold, and widens nothing.

Not enforced in code and left to the project pipeline: loading each parameter's existing evidence into the range rule
(`existing=`; the CLI says so on every proposal) and tracking the judgement share over time.
