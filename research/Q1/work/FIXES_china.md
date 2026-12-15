# Fix log: asml_china_service.md and interview_targets.csv

Edited only those two files plus this log. Each finding was checked against `claims.csv` before changing text. Length: the doc grew from 3,048 to 3,248 words after trimming about 200 words of low-value detail; I could not verify the page count (a wkhtmltopdf render of original and edited versions gave the same 7 pages at a larger font), so please check the 3-page limit.

## asml_china_service.md

| Finding | Verified | Change |
|---|---|---|
| A5 (W3-024, "unchanged / flat") | Agree. W3-024 verifier: stale marketing floor, "do not use for headcount trend"; W2-059 and W3-110 are both "2,000+" floors. | Dropped W3-024 from the Oct 2026 row. Row now notes 17 office buildings is a different unit from 17 cities. Replaced "unchanged" and "flat on the floors" with "no change detectable (both are floors)". Net growth line reworded to "+100 to +200/yr, 2023-25, rounded floors [W3-103, W3-092]" (W3-103 verifier gives +100 to +200). The check's "§1 summary" mention has no matching text in §1. |
| A6 (W3-093 1,400 vs 1,500) | Agree. The claim row has low 1,000, high 1,500, central ~1,200, and its derivation and verifier note say 1,000-1,500. The 1,400 is only in `work/ws3/verifier_notes_ws3_r2.md` line 78 (and `LOG.md` line 25). | Doc now says 1,000-1,500, central ~1,200 [D W3-093], with the derivation of the high end and a note that WS3 r2 notes cite 1,400. `LOG.md` and the WS3 notes still say 1,400 and are outside my scope. |
| B4 (W2-143 reversed) | Agree. W2-143 excludes a natural US person employed by a company headquartered in the US or A:5/A:6, not "non-US persons". | Rewritten. Added the unreconciled tension with ASML's reported Oct 2022 stop on US-person servicing (flagged as headline-level, not in claims.csv, for counsel). |
| B5 (W2-161 scope) | Agree. | Now: of the 2023-24 licence-application data the Committee reviewed that named an ASML China repair subsidiary, SiEn or SwaySure, none had been approved at the time of review; Committee adds this "does not mean ASML has been entirely prevented". |
| B6 (41 vs 18 overlap) | Agree. W3-095 derivation: the 12-school union includes TU/e, Delft and Twente; the claim `value` field lists neither TU/e, Delft nor Twente. The verifier re-ran the union at 41. | Doc says the 41 already includes TU/e, Delft and Twente, that 41 and 18 overlap and are not additive, and that the union was re-run by the verifier. The `claims.csv` value field is not edited (out of scope). |
| B7 (no claim for "neither text reaches...") | Agree. W2-148 controls "in-country transfer"; W2-147's "servicing" includes process adjustments, troubleshooting and transfer of best practices. | Replaced with "not settled by the wording, needs counsel", citing W2-148 and W2-147 as the places it could reach. |
| B11 | Interview file, below. | |
| C1 (B on relays of one source) | Agree. W3-020, W3-066, W3-067, W3-098, W3-099, W3-101: second source is another ASML statement. | CSEs 800+ now C (Sep 2023 row: "A; C"); "CSEs about half" cites C only; development ~400 now C ("two ASML statements, one source"). Dec 2024 row is A (ASML campus page W3-109); W3-098 is shown as a repeat. 2017 row says which half is C (the <500 half; the 1,600 half is A via W3-108). |
| C6 (unlabelled sources) | Agree. | Removed the "B18, headline-level" sentence from the local-hiring signals. "7 of 26" corrected to "7 of the 25 core postings" (recomputed from `work/ws3/r1_postings.csv`: 7 English-stated rows among the 25 after removing the HMI e-beam FSE) and labelled as a tally of that file, not a claim row. Seniority line labelled the same way and corrected (UIR postings go up to 10-15 years). |
| D4 (Reading leans "runs fine") | Agree. | Reading now says it is mine, not in any text, and applies to today's Dutch rules, not MATCH, under which servicing faces a policy of denial. |
| D6 (campus slots trend) | Agree. W3-111 to W3-113: 2018 CSE 8 cities, 2019 6, 2020 2; W3-015: 2024-26 are 13, 12, 13; 2026 drops six cities, role definitions change. | Slots listed 2018-2026 with the conventions and city-drop caveats. Trend sentence rewritten: fell 8 to 2 (2018-20), recovered to 13 by 2024, flat since; consistent with continued local hiring, no localisation trend. |
| E nit: "CSEs are 50-55%" | Agree. Floors give 800/1,600, 850/1,700, 1,000/2,000, all ~50%. | "About half". |
| E nit: W2-187 (Fengyue row) | Agree. The row said "Does not name models" but listed models. | Row now says it advertises ELS-5000/6000/7000, XLA and (generically) the ArFi-family XLR, names no XLR model, customers or scanners, and capability is unverified. |

Also trimmed for length: Liepin card count and extra cities, ASML-wide IBM quarterly line, FD cross-check, EUV-prototype detail, a few clauses. No numbers were changed by the trims.

## interview_targets.csv (edited with the csv module; 39 rows, same columns)

| Finding | Change |
|---|---|
| B11, R5-14 | The "largest advanced NXT fleet" wording has no claim and W4-043 is the SMIC maintenance incident (context). `why_relevant` now says CTS n.240 cites SemiAnalysis for an estimate of SMIC's NXT:1980i fleet (secondary, size not verified). `claim_ids` emptied and W4-043 moved to `notes` as a context claim. |
| B11, R5-09, R5-10 | Verifier notes say the cited claims are context only. `claim_ids` emptied; the ids moved to `notes` as "Context claims only". |
| Same issue, not named in B11: R5-08, R5-11, R5-20 | Their verifier notes also say the cited claims are context. Same treatment. |
| Extra, R5-13 | `why_relevant` said "YMTC overlay control after Oct 2022", but the paper is Apr 2022 (verifier note). Reworded to give the pre-withdrawal baseline. |
| Not changed | R5-07 (Lin Nan) is in `interview_targets_verified.jsonl` as rejected and not in the CSV; left out. All other CSV fields match the verified JSONL (notes in the CSV are evidence plus verifier text joined). |

## Not done
- No disagreement with any finding.
- `claims.csv`, `LOG.md`, `bracket.md` and other files were not touched.
