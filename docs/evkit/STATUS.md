# evkit adoption and first hill-climb: status of every numbered item

This covers the prompt `~/Projects/MATCH_ingest/docs/CLAUDE_CODE_PROMPT.md`, as of 2026-10-22. Each item is marked done, partly done or not done, with the reason. The readings named in each item hold the detail.

## 1. Bring it in
| Item | Status | Note |
|---|---|---|
| 1.1 Copy the code | done | `pipeline/evkit/`, `tests/evkit/` (run in `make check`; the browser test only with `EVKIT_BROWSER=1`); dependencies through uv; `evkit` is a `[project.scripts]` entry |
| 1.2 warcprox as a separate tool | done | `make warcprox-install`, `make warcprox` (127.0.0.1:8765; WARCs in `raw/crawl/<date>/`, gitignored; CA in `~/.evkit/`, never committed) |
| 1.3 Plan registry and capture index tracked | done | `evidence/evkit/plans.jsonl` and `evidence/evkit/store/index.jsonl`, committed with the campaigns. The index is appended under a lock since 99f4998 |
| 1.4 `evkit.toml` | done | The User-Agent exactly as given; no keys (they are read from `.env` only) |
| 1.5 evkit wired into ingest | done | `--capture-id`; `raw/sources/<S-id>/captures/<C-id>/`; `raw/manifests/captures.csv`; logged as FIX-039 |
| 1.6 Existing evidence in the range rule | done | `evkit propose` passes each parameter's derivation evidence as `existing=` |
| 1.7 The project's data searchable | done | `evkit search <c> data`; the document corpus builder, `pipeline/evkit/corpus.py`, added for section 5 |

## 2. Live smoke test
| Item | Status | Note |
|---|---|---|
| 2 SEC | done | 7 filings, HTTP 200, complete |
| 2 Federal Register | done | API 200. The document page is behind a captcha for the browser tier; the unblock tier got a 502 from the vendor, not retried |
| 2 eCFR point-in-time | done | It failed with HTTP 406 (compression required). Fixed: `[accept_encoding]` in `evkit.toml`, then 200 at two dates |
| 2 e-Gov FEFTA | done | 200, complete |
| 2 Wayback CDX | done | 200 |
| 2 Browser tier | done | Works. Bot protection blocks the Federal Register page |
| 2 warcprox and Playwright on ASML's investor site | done | 403 from Akamai through warcprox. With your written permission, the unblock tier (Bright Data, cap 3,000 a month) got 200 with the real content |

Detail is in `docs/evkit/SMOKE.md`.

## 3. Repairs (through the census-correction rule)
| Item | Status | Note |
|---|---|---|
| 3.1 Truncated captures | done | The worklist, regenerated, has 15 HTML captures, not 28: the kit read gzip payloads without decoding them. Only one capture was truly truncated. 155 quoted rows re-checked and superseded (collection EVK31); no value moved. The two bidcenter pages left by R1 were captured later through the unblock tier (EVK31B). Two robots-disallowed sites (thebell, MIT) were not re-captured, and their quotes are found in the old copies. Readings: `EVKIT_3.1.md` |
| 3.2 Numbers not in their own quote | partly done | 134 of 147 corrected (collection EVK32): 56 now quoted, 78 with a declared derivation, 2 regraded, no value changed. **Open: 13 rows.** Their archive copies are missing or are block pages (Metaculus, SPIE, IEEE, unsaved Wayback); 5 of them feed two adopted Q5 proposals. Readings: `EVKIT_3.2.md` |
| 3.3 Fuzzy matches that change a digit | partly done | Gutter stripping added to the extractor; 3 corrections (EVK33), none read by a derivation. **Open: Q7-B-109,** which needs an interactive search. Readings: `EVKIT33.md` |
| 3.4 SEC fetch failures | done | 44 (one gained a Wayback copy), all HTTP 200 on the http tier and in the raw layer |
| 3.5 Mislabelled source | done | S-be3e39e356's title corrected, plus 3 more like it (`evidence/tables/source_corrections.csv`). The other 294 title mismatches are descriptive titles or other languages, not other documents. The DUVi CTS count is unchanged |

## 4. Definition cards
| Item | Status | Note |
|---|---|---|
| 4 Cards for the flagged targets | done | 37 cards in `docs/evkit/cards/`. They cover the 27 of the top 60 that preflight flagged on phase 8b's run, plus the kit's drafts, checked against the current code |
| 4 Notes or centrals that conflate two quantities | done | 10 listed for you (`docs/evkit/readings/EVKIT4.md`, item 2); none changed. The cards led to FIX-047: 13 flagged targets could not move a decision, and the value of information now gives such parameters zero (deviation D201) |

## 5. Campaigns
| Item | Status | Note |
|---|---|---|
| 5.1 Pick the campaigns | done | After FIX-047: HBM back end, process tools, scanner service |
| 5.2 Researcher and verifier, signed verdicts, point margins in the plan | done | All three campaigns pre-registered; separate verifier agents; the signing key only in the verifier's environment. Leaks found: the cards show current ranges; blind quantity text can quote model values. Both are in `CAMPAIGNS.md` |
| 5.3 Apply the results | done | `propose` run with the key. 3 accepted claims ingested (EVKC2); the two track shares are named in their derivation, and the ESC life is the document behind P1A-049, already read; no range moved. Two packets were refused by the unit-factor mapping rule, left as is |
| 5.4 Re-run and record | done | The lead slice and the value of information were not re-run: no parameter value changed (parameter-table version 9123261098f9), so both would be identical. `evkit close` recorded the three yields (all 0) in `evidence/evkit/yields.json` |
| 5.5 Report per campaign; stop after 3; `CAMPAIGNS.md` | done | `docs/evkit/CAMPAIGNS.md`. No fourth campaign until you have read it |

## Rules
- The capture tiers were used in order; the unblock tier was used by the lead alone, on your written permission.
- 5 credits used of the 3,000 cap (the free pool is 5,000). The key is never in a commit; staged diffs were checked before each commit.
- Nothing was signed in to, and nothing was sent to the Wayback Machine.
- One robots override, with the reason recorded (campaign 3).
- The gate, the range rule and the protocols were not changed to get a packet through. Every machinery change was its own commit, with a test, before use: the index lock, the corpus builder, blind's text values, the `.env` loading.

## For you
Collected from all sections:
- **Phase 8b's two questions:** KR and SG imposed leakage; the C-A scenario's ally layer.
- **The expert panel against the targets** of questionnaire version 5. Its HBM targets want an HBM packaging or metrology expert; its two West targets fall outside the pool.
- **The 10 conflated notes from the cards.**
- **From the campaigns:**
  - the possible double count between hbm.growth_q and hbm_tsv.M0_rel;
  - whether evkit should admit the s/(1-s) mapping;
  - c2's two needs-human packets;
  - redacting the cards for the verifier.
- **Open evidence rows:** 3.2's 13 and 3.3's Q7-B-109.
