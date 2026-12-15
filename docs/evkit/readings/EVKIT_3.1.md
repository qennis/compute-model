# EVKIT 3.1 (R1): truncated captures, SEC fetch failures, the mislabelled source (evkit prompt section 3, items 1, 4 and 5)

2026-10-22. Every number below is from files this work wrote: `validation/evkit/` (worklists, re-check, actions, claims),
`evidence/tables/` (EVK31 rows, `source_corrections.csv`), `raw/manifests/captures.csv`, `validation/census/rule_phase8_effects.csv`.
Captures are in the main checkout's evkit store (`/Users/q/Projects/MATCH/evidence/evkit/store`, its hash-chained index not committed
from here). Every live request used evkit.toml's User-Agent; `--no-unblock` throughout (the unblock tier was never used); nothing was
signed in to; the Wayback Machine got CDX lookups only; no robots.txt was overridden.

## Machinery (own commits, with tests)
- `pipeline/evkit/worklists.py`: the kit's worklists regenerated from the live tables (`python -m pipeline.evkit.worklists all`), with
  gzip-encoded payloads judged on their decoded bytes; `validation/evkit/worklists/`.
- `pipeline/evkit/recheck.py` (`check`: each row reading a source re-checked against a new capture by the project's quote check and by
  evkit's locator, plus the row's numbers looked up in the capture; `claims`: superseding claims naming the capture) and
  `pipeline/evkit/requote.py` (a quote restated as the capture's own text where it differs only in whitespace, zero-width characters,
  the copier's bracketed notes or ` | ` separators; no digit or word may differ). tests/evkit/test_recheck.py.
- FIX-049 (FIX-047 on the branch): evkit's browser tier failed on a page that replaces itself (a bot check that sets a cookie and reloads); it now keeps the
  main frame's last document. docs/reorg/FIX_LOG.md; tests/evkit/test_pipeline.py (EVKIT_BROWSER=1).
- `pipeline/evidence/source_corrections.py`: sources.csv had no way to change a row. Corrections are now append-only rows of
  `evidence/tables/source_corrections.csv` (each names the value it replaces and its evidence), applied over sources.csv by the database
  build. tests/test_source_corrections.py.
- `pipeline/validation/census_rule.py`: collection EVK31; a derivation phase 8 already rewrote is rewritten again when a later
  correction reaches it, naming only the new corrections (before, `done` was "the reason carries the mark", so such a derivation would
  have kept reading the corrected row).

## 3.1 Truncated captures
- **Regenerated list: 15 HTML captures** flagged by `evkit.extract.completeness` (the kit's snapshot: 28 HTML + 1 JSON). The kit's other
  14 are not truncated: 11 are gzip-encoded payloads (stored as served, FIX-005) that the kit read without decoding, among them **6 of
  the 7 SEC Wayback copies** (ASML 2018 and 2021, AMAT, MP, ACMR, NVDA: complete once decoded); 2 plain pages pass the check; 1 is a
  complete 974-byte JSON. Of the 7 SEC filings only APH (S-12bdede55f, exactly 5 MiB, the Wayback cap) is truncated.
- The smoke test's 7 SEC captures are in the store's index but **their payload folders are not in the store** (the test ran in another
  worktree). They were fetched again (7 requests, HTTP 200, complete); SEC served bytes 2 bytes longer, so the capture ids are new
  (C-875b889dc191ccb7 and six more; validation/evkit/captures_evk31.csv).
- Re-captured by http: 7 non-SEC pages (2 huxiu articles complete; the rest below); by the browser tier: 3 (cloud.tencent.com and the hfut.edu.cn notice, whose http copies are JS shells;
  huxiu 4877456, whose server drops http transfers). Five pages are served without closing tags and come back byte for byte the same or
  equally "incomplete" (niuqizp x2, everycrsreport x2, eastmoney): not truncated. Not re-captured: bidcenter.com.cn x2 (a captcha by
  http and browser; no Wayback snapshot), thebell.co.kr and mtl.mit.edu (robots.txt disallows; not overridden).
- 27 current rows read the 15 sources; 18 have a quote. Result per row in validation/evkit/recheck_evk31_actions.csv.

## 3.4 SEC fetch failures
- **Regenerated list: 44** sec.gov sources whose fetch failed with no ok or archived copy (kit: 45; S-095c209e45 has since got a
  complete Wayback copy). **All 44 HTTP 200 by the http tier** with the compliant User-Agent; plus the 20-F inside one EDGAR folder
  (below) and KLA's FY2024 10-K (to check Q5-R3-025's FY2023 number, which it confirms). All 44 are archived in the raw layer
  (`raw/sources/<S-id>/captures/<C-id>/`), as are the truncated list's re-captures: **62 captures** in raw/manifests/captures.csv.
- 163 current rows read the 44 sources; 137 have a quote.

## What the re-check did (both lists; 190 rows, 155 with a quote)
| action | rows | of which A | 
|---|---|---|
| re-checked, quote located as written (superseded with the capture id) | 115 | 110 |
| quote restated as the capture's text (whitespace only) | 32 | 29 |
| corrected by hand (validation/evkit/recheck_evk31.yaml) | 8 | 6 |
| no quote (nothing to check; not superseded) | 35 | 27 |

All 155 went in through the ingest with `--capture-id` (collection EVK31, ids `<old>-c1`, or `-c2` where a `-c1` existed), each quote
checked against its capture again before writing. Before: the SEC rows had no archived text at all (the quote check could read none of
them); of the truncated list's 18 quoted rows, 5 were not found in the truncated copy (4 mismatches, 1 with no text).
- **No quote and no number was wrong.** Every failure was the copy, not the claim: tables whose cells were run together
  ("201920202021Customer Support5,953 ..."), the copier's notes ("[2023]"), " | " joins, a zero-width space in an SEC table, a list's
  numbers left out (W3-034), and two elisions the locator refuses (a short fragment; elided text holding "without a license", W2-033,
  which does not reverse the quoted text).
- Corrected by hand: **Q4-3-013** (C): its URL was the EDGAR folder (a directory listing, no text of the filing); now the 20-F in it
  (JD.com FY2025, d53690d20f.htm, new source), where "Electronic equipment 3 - 5 years" is printed. The verifier capped it at C because
  the document was not opened; that reason is gone (grade left at C: no derivation or proposal reads it). W2-001/002/003 (derived
  shares; the declared derivations check: 9,519.7/32,667.3 = 29.14%, 10,195.1/28,262.9 = 36.07%, 7,251.8/27,558.5 = 26.31%), W2-004,
  W2-027, W2-030, W3-034: quotes given as printed.
- Four re-checked rows on R2's list (value not in its own quote) got the passage of the same capture that prints the value (`-c2`):
  Q7-B-130 (2,551 employees, Item 1), W2-102 (8,193.0, operating results table), W4-021 ($280.8 million), Q2-3-005 (NXT:next 2.5 nm).
- Not acted on: W3-018-c1's new capture by http is a JS shell; the browser capture holds the quote (re-checked, W3-018-c2). Q7-A-026
  and Q3-I-021 (B, bidcenter): no copy of the content exists (see below).
- The text value a legacy row carries ("5953 (2019); 6429 (2020) ...") has no column in the claims template; each new row keeps it word
  for word in its notes ("Value as written in ...").

## Census-correction rule
`census_rule apply`: 24 parameters reached by EVK31 rows (51 effect rows: 36 unchanged, 11 repointed, 4 "values unchanged
(recomputed)"); 6 derivations now read the new ids directly (conv.life_max_q, nonfab.licensed.reach, concession.licensed_add_fill,
hbm_depo.qual_lag_q, hbm.depo.share_us, hbm.depo.share_jp); the others cite them through adopted proposals and log the re-check in their reason. Five rows' text values moved to notes needed a `corrections:` decision (values
unchanged; validation/census/rule_phase8.yaml: Q5-R1-012, Q7-B-113/114/115, Q7-B-118). **No value and no grade moved; no central moved
by more than 25%.** Params regenerate unchanged (parameter-table version 9123261098f9). Phase 8's rows of rule_phase8_effects.csv are kept
as they were; only EVK31's 51 rows were added. (`apply` also writes the reason of t.apa_overlay, which the lead's Q5-P11 decision,
cherry-picked as d3885d2, lets the rule reach; that would happen on main too.)

## 3.5 The mislabelled source
- S-be3e39e356 (newsletter.semianalysis.com/p/huawei-ascend-production-ramp) carried B15-001's source column, which named the CTS PDF
  first. Corrected in source_corrections.csv to the article's own title. Three more sources had the same fault (a citing row's source
  column, naming other documents, became the URL source's title): **S-9c30a34692** (the CSIS paper by Allen, titled
  "sourcing/CTS_DUV_2026.pdf ... Table 30; CSIS ..."), **S-d74cdd3c6e** (a DIGITIMES article, titled "sourcing/CTS_DUV_2026.pdf ...
  Table 28; Digitimes ..."), **S-e5bcbbde5e** (an AlixPartners release, titled "MIIT via People's Daily ...; UN Comtrade ..."). All four
  corrected from their archived page's title.
- Attribution of the 16 rows citing S-be3e39e356: Q2-3-012, Q3-D-010 and Q3-D-011 quote the article itself (quotes located: exact,
  normalised, exact). B14-004, B15-001, B15-028, B15-029 take their numbers from the CTS report with the article beside it; the CSIS
  rows B14-024, B14-025 and B14_fabs-001.1/2/5/6/7 likewise. All of these carry the CTS PDF (L-81b655d020) in source_ids_extra, so
  research/DUVi/cts_derivations.py (which reads evidence rows' source ids and their own titles, not sources.csv) counts them as CTS
  already: **its count does not change: 63 derivations (27 direct, 32 relayed, 4 by reason text)**, recomputed after these changes.
  B14-021 and B14-028 cite the article beside B6.md / SOURCING_LEADS (no CTS).
- All sources: `validation/evkit/worklists/title_mismatches.csv` lists 294 URL sources whose title shares under a quarter of its archived
  page title's words (none now names a local file). Read through: they are titles written as descriptions ("TrendForce citing
  Bloomberg"), in another language than the page, URLs as titles, empty titles, or PDF metadata titles of templates ("Microsoft Word -
  ...", a 2016 announcement template on 精测电子's 2026 record, whose quotes match). No other title names a different document.

## For the lead
- Overlap with R2 (kit snapshot of value_not_in_quote.csv): Q6-2-001, Q7-B-130, Q2-3-005, W2-102, W4-021 are mine (the last four
  handled above; Q6-2-001's value 0 is "We are not assuming any Data Center compute revenue from China", re-checked). Overlap with R3
  (quote_relocation_rejections.csv): W2-035 (restated, W2-035-c1).
- census_rule.py: EVK31 in COLLECTIONS (will conflict trivially with R3's EVK33) and the re-application change above.
- Renumbered FIX-049 at the merge (FIX-047 and FIX-048 were taken on main).
- Rows without a quote whose numbers the new capture does not print (pointers for reading, not corrected): P3S-062 (A, "46.7 GWh in
  2025" not in Tesla's Q3 2026 release), P4S-055 (A, "5,000 t/yr target" not in the 10-Q), P3A-037 (A, "~$300M per GW"), B17-020 (A,
  "129" ArFi units). The other misses are declared derivations or rounding.

## Not done
- Q7-A-026 and Q3-I-021 (both B; bidcenter.com.cn news-272356094-17 and news-318865016-17): a captcha by http and by the browser, and no
  Wayback snapshot; only the unblock tier might reach them (not used, per the brief).
- The 35 re-checked sources' rows without a quote were not superseded (nothing to attach a capture to by the ingest's rule).
