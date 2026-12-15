# WS4 verifier notes, round 2: past cases, third parties, interview targets

Verifier, 2026-10-14.

Inputs:
- `r4_candidates.jsonl` (22 candidates) and `r4_notes.md`
- `r5_interview_targets.jsonl` (40 targets) and `r5_notes.md`
- the round-1 files `claims_ws4.jsonl` and `verifier_notes_ws4.md`

Outputs:
- `claims_ws4_r2.jsonl` (W4-073 to W4-094, in candidate order: W4R4-00n becomes W4-0(72+n))
- `interview_targets_verified.jsonl`

Builders: `v4b_build.py` and `v4b_targets.py`. Every decision sits in these two files.

## Method
- **Sources were reopened in my own Chrome tab, now closed.** Quotes were matched against the page text after normalising whitespace.
- **YMTC prospectus.** I re-extracted all 303 pages with pdf.js and redid the negative searches myself.
- **UCSB SPC sheet.** I recomputed every statistic from the public gviz table.
- **USAspending.** I read both awards as JSON from the USAspending API.
- **Kommersant** is DNS-blocked in Chrome, so I re-ran WebFetch on it. That row is capped at C.
- **Round-1 conventions apply.** Relays of one story count as one source. ASML statements reported in news are `official` at grade C. Proxy quality is flagged on every PAS row.
- **claims_ws4.jsonl was not edited.** Verdicts that overturn round-1 decisions are recorded below.

## Counts

**Claims (22)**

| Status | n |
|---|---|
| Accepted | 14 |
| Corrected | 7 |
| Rejected | 1 |

- **Rejected:** W4-083 duplicates W4-017.
- **Grades, non-rejected rows:** A 11, C 8, D 2.

**Interview targets (40)**

| Status | n |
|---|---|
| Accepted | 18 |
| Corrected | 21 |
| Rejected | 1 |

- **Rejected:** R5-07, Lin Nan. His identity rests on search snippets only, and none of the cited claims is his.

Compliance flags:

| Flag | n |
|---|---|
| ASML/Cymer current-employee risk | 12 (incl. 2 rows where only the ASML co-authors carry the risk) |
| Chinese fab staff | 4 |
| Chinese servicer of controlled tools | 2 |
| Non-ASML OEM under NDA | 3 |
| PRC academic | 1 |
| None | 18 |

## Changes to round-1 verdicts (claims_ws4.jsonl left untouched)

1. **W4-055 (rejected in round 1) is overturned.** The phrase is verbatim in the Bloomberg original of 2018-11-25. The full text sits in the page DOM behind the subscriber banner (W4-086): "Even Dutch giant ASML ... pulled out within days, abandoning work on a second assembly line." Its substance stands at C (anonymous sources, one outlet).
   - **Scope:** this concerns installation work on a second line. It does not say ASML stopped servicing installed tools.
   - **It is contested.** On 2019-01-17 ASML told MIT Technology Review China that it would support customers as normal within the regulations, and that it had not withdrawn (W4-084, C). "DT君" is MIT TR China's own persona, not a DigiTimes relay.
   - **Net:** ASML's post-ban presence at Jinhua is contested. Record both views, upgrade neither.
2. **W4-056: a dropped quote is restored.** Round 1 dropped the KLA/Lam "recalled their engineers" sentence as not found. It is in the Bloomberg original: "KLA-Tencor and Lam Research Corp. also recalled their engineers, the people said." The 2026 Chinese retrospective line that "even European suppliers skipped town" is now contradicted by contemporaneous 2019 reporting (W4-084).
3. **W4-042 is superseded and reframed.**
   - **The numbers now have a primary source.** The prospectus (W4-076/077, A) confirms 40.99% to 58.99%.
   - **The 36Kr reading is undercut.** The prospectus attributes the rising spares line mainly to "系统级产品材料", meaning materials for SSD and embedded storage products (PDF pp.76 and 111). So "备品备件" is not a clean equipment-spares series. Its growth, and the shift to traders, should not be read as a rising cost of maintaining tools.
4. **W4-003 and W4-024 are upgraded on the fact of acquisition.** ASML's own 20-F (W4-073, A) confirms the EOTS acquisition in 2023. The July date still comes only from EOTS.
5. **W4-047's origin is now opened.**
   - **Origin:** Bloomberg 2024-08-29 (W4-093, C). "Could render at least some of them inoperable as soon as next year" is the journalist's inference.
   - **Follow-up:** none found. The ASML 20-F for FY2025 has no text on lapsed or refused licences (W4-074).
6. **W4-046 has a date nuance.** The Dutch government release says the measure is effective 7 Sept 2024 (W4-094, A). Reuters says "as of Sept. 6".
7. **W4-029's outcome is still unknown.**
   - **What the round-2 award is not:** the ASML US LLC award (W4-088) is for NIST **Boulder** (BMF), starts April 2024, and predates the Gaithersburg CNST notice of Oct 2024. It is not that notice's outcome.
   - **What it does show:** Boulder moved from a competed EOTS contract (2020-24, W4-092) to a non-competed ASML contract.

## What round 2 changes, case by case

**1. Third-party servicers outside China**
- **EOTS ownership is now grade A** (W4-073).
- **New observation:** a US federal lab went from competed third-party service to sole-source OEM service once the independent was absorbed (W4-088, W4-092).
- **Reading:** for old ASML tools, independent Western capacity has shrunk to roughly nothing.
- **Still missing:** any performance comparison between third-party and OEM service.

**2. China: FT third-party NXT:1980i upgrades**
- **No independent corroboration.** The R4 search found only relays.
- **New lead from the verifier, not a candidate.** BNE (新毅东) publicly offers "光刻镜头服务": cleaning, adjustment, lens-element replacement and disassembly of illumination and projection lenses (neweastech.com/service). No brand is named, and its product page lists only Nikon and Canon. This shows a Chinese firm offering lens work. It does not show NXT capability.

**3. October 2022 US-person withdrawal (YMTC)**
- **Utilisation stayed high:** 94.4% → 98.0% from 2023 to 2026Q1 (W4-078, A).
- **The prospectus is silent on ASML** and on any unserviced scanner (W4-079).
- **The spares series is confounded** by system-level materials (W4-076).
- **Reading:** this bounds the effect of losing US non-litho vendor support (no collapse). It says nothing about unserviced scanners.

**4. ASML access limits in China**
- **ASML's own text:** the 20-F says export controls override its support guarantees (W4-075).
- **ASML acknowledges self-service and third-party substitution** as a risk to installed-base revenue (W4-074).
- **No official text says any service licence lapsed or was refused.** The negative search covered the 20-F FY2025 and the Dutch releases of 2024-09-06 and 2025-01-15.

**5. Russia**
- **ASML's no-service statement is confirmed again** (W4-090, same Trouw cluster).
- **Kommersant 2023 (W4-091) is a capacity story,** not a degradation story.
- **Trouw's "breaks down after a year" and the importer list remain unverified at source.**

**6. Jinhua**
- **Contemporaneous reporting conflicts** on ASML's presence (W4-084 vs W4-086).
- **Pilot line at the ban:** 5k usable 12-inch wafers a month (W4-087).
- **Still unknown:** which scanners run the 40k wafers-per-month line.

**7. Serviced baseline (UCSB Stepper 3, PAS 5500/300 KrF, ASML quarterly PM)**
- **Lot-to-lot CD SD** of a fixed test is 25 nm (6.9%) over 168 runs in 3.6 years.
- **Regime shifts of about ±10%** follow interventions: stage stone-clean, then an optics upgrade.
- **Correction to the researcher's trend.** The +6.3 nm/yr trend is nominally significant (naive t ≈ 2.8), not "not significant". But it is produced by step changes, not by monotonic drift (W4-081).
- **One discrete outage:** an alignment-laser fault took the tool down for at most 12 days. The researcher's 45-day bound is unsupported. The sheet does not say who fixed it (W4-082).
- **Grade C:** the series is primary, but the statistics are derivations.

## Is there now any whole-tool evidence for a top-down bracket?

**No.**
- Round 2 found no measured degradation for any scanner run without OEM service, immersion or dry.
- No public source gives uptime, overlay, focus, CD or yield for a tool after service stopped.
- A top-down bracket on NXT immersion degradation without service cannot be built from WS4 sources. The model's subsystem rates stay grade-C reasoning.

The closest proxies, and the direction each points:

| Proxy | Grade | Direction | Usable as |
|---|---|---|---|
| UCSB PAS 5500/300 under OEM quarterly PM (W4-081/082) | C | Neutral: a *serviced* noise floor. Lot CD SD ~7%, regime shifts ~10% after interventions, ≤12-day discrete outage in 3.6 yr | Serviced comparator / measurement method only; dry KrF, poor NXT proxy |
| YMTC utilisation 94-98% after Oct-2022 US-person withdrawal (W4-078) | A | No collapse after losing *non-litho* OEM support | Bounds non-litho service loss; litho was serviced |
| Russia's PAS fleet still running 2-3 yr after cut-off on grey parts (round 1, W4-059/062; W4-090) | C | Slow end: no collapse within ~2.5 yr | Weak lower bound for dry PAS-class tools only |
| Jinhua: contested ASML exit (W4-084/086); fab idled by US tool loss | C/D | Uninformative on scanner degradation | None |
| Bloomberg 2024 "inoperable as soon as next year" (W4-093); CNAS "every six months / degrade in a year" (W4-035); Xueqiu "6-9 months, scrap in 12 months" (W4-089) | C (journalist inference) / D / D | Fast end, ~1 year | Hypotheses to test in interviews; none rests on a named or technical source, and Xueqiu repeats the CNAS idea |

**Net:**
- The only observations of partially or fully unserviced fleets (Russia, YMTC, Jinhua) show fabs still operating 1-3 years later.
- But those cases involve dry tools, non-litho service, or idle fabs.
- The "about one year" claims are all unattributed or inferred.
- The evidence conflicts in direction and cannot be bracketed.

## Interview-target review: key points
- **Claim links fixed:**
  - R5-08, -09, -10 and -11 cite OEM patents as context, not the named authors' work.
  - R5-14: two ASML hiring claims were unrelated and are removed.
  - R5-31: the HWBusters claim was not CNAS's and is removed.
  - R5-36: W1-148 was written by Raaijmakers, not van Gerven.
  - R5-39: Triolo's quote is in B13, not in W4-047.
- **Wrong date:** the R5-13 YMTC overlay paper is from April 2022, before the US-person withdrawal.
- **Routes dropped as unverifiable:** the LinkedIn routes (Torres, Olcott), Lin Nan's homepage, and the "ASML China press office". Every remaining email was seen on an opened page: asml.com, eotechnical.com, the UCSB wiki, the labnetwork post and SAM.gov. None is guessed.
- **Privacy:**
  - Chinese-fab author teams (R5-12, -13, -14) are now given as paper citations instead of personal names.
  - Facility technicians (SNF), the CNF tool manager and NIST contracting staff are given as role descriptions.
  - Named people kept: facility directors and supervisors who publish their contact details, analysts, journalists, and OEM authors/inventors (flagged).
- **Verifier corrections to the evidence base:**
  - The Dorsey "now Heritage" note is confirmed from the CNAS author bios; her CNAS page now returns 404.
  - Ted Shafer appears as Mature Product Sales manager only in a 2021 ASML story.
  - The Joo/Lee/Jeon affiliations were fixed; Jeon is the corresponding author.

## Remaining gaps
1. **Licence lapse at end-2024.** The Dutch parliamentary answers (Dassen/Volt, Oct 2024; PDF text not decoded) and any 2025-26 refusal remain unchecked. This is the single most decision-relevant open fact.
2. **FT corroboration.** No independent source exists. Lead: the FT Chinese edition (ftchinese.com/story/001108489), which is the same story. The BNE lens-service page is a new lead to ask about.
3. **Jinhua's lithography after 2018.** Which scanners run the line, and whether ASML service continued.
4. **The Trouw original** ("breaks down after a year"; the importer list), behind a DPG consent gate.
5. **YMTC.** SSE inquiry-letter replies (审核问询函) may split spares by type; watch sse.com.cn.
6. **UCSB.** What the May-2024 "optics upgrade" was, who repaired the Sept-2024 laser, and the reasons for the 172-day gap in 2023. This needs the interview (R5-27).
7. **CNAS's anonymous expert** and **the basis of CTS's 97% → 90%.** Both need interviews (R5-31, R5-33).

## Saturation judgement
**WS4 is close to saturated for public documents.**
- Round 2 mainly converted relays into originals: ASML 20-F, the YMTC prospectus, Bloomberg, Dutch releases, USAspending.
- It added no new orphaned-fleet case and no performance number for an unserviced tool.
- Further desk search has low expected yield. The Dutch parliamentary answers and the YMTC inquiry replies are the last document leads worth one more pass.
- The remaining uncertainty can be reduced only by interviews (priority: R5-31, R5-33, R5-27, R5-26, R5-34) or by new filings.
