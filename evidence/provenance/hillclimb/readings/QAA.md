# QAA: QA's quotes and downgrades carried into the evidence and the derivations (2026-10-27 night; D-HC-46)

QA (docs/hillclimb/readings/QA.md) quoted 140 of the 299 grade A/B rows that the derivations cite and had no checkable quote. It
also recommended lower grades for 58 rows, which its verifier (Fable 5.1) accepted. This pass ingests that work and carries it
into the derivations through the census rule (CONVENTIONS.md section 2). **No parameter value changed.** `git diff params
params_smic params_ymtc` is empty after `pipeline.derivations.generate --write`, which reports 1267 derivations reproducing their values.

## What was ingested
| collection | file | rows | what |
|---|---|---|---|
| QA | `docs/hillclimb/rederive/QA/claims_verified.csv` | 146 | 142 `<id>-q1` corrections (P2A-032 has -q1, -q2 and -q3), each adding a verbatim quote with the same values; 4 new rows, RQA-001..004 (Nvidia 10-Q; the Staatscourant dates in force). 9 new sources |
| QAG | `docs/hillclimb/rederive/QA/downgrades_claims.csv` | 60 | the 58 accepted downgrades as `<id>-g1` (same fields as the row they supersede, grade = the recommended grade, notes = QA's category and reason, verifier notes = the verdict); plus 2 further grade corrections of amended QA rows (below). 19 new title-only sources (memo rows; nothing fetched) |
| QAG | `docs/hillclimb/rederive/QA/notes_claims.csv` | 6 | `<id>-n1` rows that restore the superseded row's notes, which six `-q1` rows dropped and which a derivation's adopt_values / covers_evidence check reads (below) |

Each ingest was dry-run first, with 0 errors. The warnings are units that are not in the pint registry.

**Downgrades by result.** There are 53 rows at C and 7 at B. Of the 58, 46 go B->C and 12 go A->B, as QA recommended. The two
further corrections are P3A-027 A->B and P4S-042 B->C.

## The 16 amended claims: where a further grade correction was needed
The QA verifier amended 16 claims whose sources do not state some number in the row. For each, I checked whether a derivation
reads the unstated number at grade A/B.
- **P3A-027 -> P3A-027-g1, A->B.** The NLR PDF holds only the 37,000 t a year of imports and the list of largest sources. The
  45% / 41% shares and the ~90% import reliance come from NextMSC (P3S-026-q1, B). west.goes.alpha reads 86% = 45% + 41%, and
  west.goes.supply_own reads "about 90%". The row is therefore B.
- **P4S-042 -> P4S-042-g1, B->C.** The "20+ weeks" MLCC lead times are not in the archived copy. All three derivations that cite
  the row read exactly that leg: west.electronics.stock_months, west.electronics.supply_own and west.outbid_lag_q.
- **P4S-005: no regrade.** Its derivations, retal.TC.depth and retal.TC.depth.ree, are covers_evidence checks that read 0.77,
  the -77% against March, which Adamas states. No derivation reads the back-computed ~5,380 t and ~660 t, and the -q1 row's
  `derivation` field now marks them as derived. Lowering the row would lower two bounding derivations that rest on a stated
  number.
- **P4S-055: no regrade, but flagged.** west.nd_magnet.exposure's reason cites the Moog MOU as "(P4S-055, grade A)". That MOU is
  SMM's, not in the 10-Q. The exposure row is a judgement (C at best), so a regrade would not change its grade. It would, however,
  wrongly lower west.nd_magnet.sub_cover, which reads the 10-Q's "no stated output". **The lead may want to reword exposure's
  reason.**
- **No regrade; the derivation reads only the quoted part:**
  - P2S-021: the CTS ArF sentence is quoted, not the RSLaser 2018 shipment.
  - P3A-018 and P3S-064: the battery covers rows check RWM-212 and P3S-067 numbers only. P3S-064's "scarce" is context in
    west.battery.sub_cover.
  - P4A-060: the reroute rows adopt B4-* values.
  - P4A-023, P4A-061 and P3S-010: the tonnages and lead times used are quoted.
  - P2S-002: the ~90 for 2024 is CTS's B14-015-q1, at B.
  - TEXT_DIFF-003.5: the deadlines are quoted.
  - P1A-007: the numbers are supported.
  - P1S-039: "largely on Western equipment" is quoted.
- **P4S-013 (flag).** The 29 t to the US is all controlled rare earths, not yttrium oxide. No derivation's values use it.
  west.yttrium.pre_cut's reason ("US yttrium imports down about 95%") covers only P4S-011's 0.5 and should be re-read by the lead.

## Carried into the derivations
- **Code.** `pipeline/validation/census_rule.py` (docstring: hill-climb 2026-10-27 D-HC-46) has four changes:
  - `COLLECTIONS` gains QA and QAG.
  - A new `successors()` lets a row with several successors be read through all of them. P2A-032 -> -q1, -q2, -q3 now all
    reach litho.light_src.mean_yr. Before, `supersession` kept only the last of the three. It now keeps the first, and no other
    row in the table has two direct successors.
  - `copy_parameter` repoints like a judgement (ally.cert_q.KR/SG take their values from ally.cert_q, not from their ids).
  - Point 4 never raises a grade. Appending a regraded C row to a judgement that rests on a grade-D proposal would have lifted
    nonfab.rented.growth_q_near from D to C.
- `pipeline/derivations/links.py`: a phase-7 link whose evidence QA or QAG corrected is recorded as "held", as the census's CEN7
  corrections are. derivation_links.csv was regenerated, and derivations.csv was byte-identical before and after.
- **Decisions.** `validation/census/rule_phase8.yaml` gains 80 `corrections:` entries, one per old id: 79 for QA/QAG plus
  B12-041.
  - The general QA entries read: quote added, same values, unit, grade and date; values unchanged.
  - The general QAG entries read: grade lowered with the same values; the grade carries; values unchanged.
  - The amended rows and W4-060 have entries of their own.
  - **W4-060** (EVK32): block MK cited W4-060 after EVK32-W4-060 had corrected it, so `census_rule check` was failing at HEAD.
    The rule now repoints svc.severity.scanner and svc.scanner_q1.floor.
- **litho.light_src.us_share.** D-HC-45 set the central to 0.525 but left the Q24 entry's outcome at 0.15 | 0.3 | 0.9. Once
  QAG's regrades of P2A-052 and P2A-044 reached the row, the rule would have put 0.3 back, which is a value change. I caught this
  on the first apply and reverted it. The entry now records `outcome: [0.15, 0.525, 0.9]`, `outcome_of: D-HC-45 (after Q24)`, and
  the row keeps 0.525 as a judgement. As a result, us_share leaves docs/phase8/census_major_moves.csv: its net move is
  0.6 -> 0.525, -12.5%, under the 25% threshold.
- **Counts.**
  - 424 (parameter, row) links from QA/QAG reach 252 parameters (QA: 135 rows, 180 parameters; QAG: 66 rows, 104 parameters).
  - 254 derivations were rewritten: all 254 reasons, 239 evidence-id lists, and 17 adopt_range -> adopt_claim conversions.
    Args changed in 45, all repointed ids; none of these changes a value.
  - `census_rule check`: "the census rule holds".

## Parameter grades (evidence/tables/parameter_grades.csv)
| | A | B | C | D | none |
|---|---|---|---|---|---|
| before | 23 | 61 | 555 | 175 | 453 |
| after | 19 | 40 | 580 | 175 | 453 |

There are 27 changes: 23 B->C, 2 A->C and 2 A->B.
- B->C:
  - conv.P_Z_margin (B7-001)
  - nonfab.stockpile.end_yr (B9b-006)
  - etch.esc.lever (B12-068)
  - fold.q (B18-023, Q5-R1-049/050)
  - ally.leakage_ca.NL (B17-031)
  - litho.light_src.mean_yr (B5-009, P2A-045, B13b-019)
  - litho.light_src.lever_us and lever_jp (P2A-052)
  - litho.dom_jp_part.lever (P2A-040)
  - logic.pre_cut.NL (B5-015, B17-041)
  - west.gate0 (B9-007-c1)
  - west.battery.china_share (P3S-016-c1)
  - west.battery.lever (P3S-019-c1, P3S-016-c1)
  - west.dy_magnet.alpha (B11-005)
  - west.inp.china_share (P4A-018, P4S-025)
  - west.gallium.dc_share (B11-048)
  - west.tungsten.stock_months (B4-015)
  - west.tungsten.pre_cut (B4-013)
  - west.tungsten.design_lag_q (B10-143)
  - west.soften_full_q (B3-001)
  - west.dy_magnet.soften_full_q (B3-002)
  - west.perf_growth_q (B9-010)
  - node.JP.dy_magnet.upstream (B11-005)
- A->C:
  - retal.R1.acute_q (B3-012)
  - west.gallium.stock_months (B4-008)
- A->B:
  - retal.TC.depth.metals (B3_episodes-005.1)
  - west.dy_magnet.japan_share (B3-019)

## Checks
- **`pipeline.raw.manifest`.** 1,550 sources and 135 later captures.
- **`pipeline.evidence.quote_check --workers 6`.** 2,899 quotes.
  - QA rows: 70 exact, 55 normalised and 19 "not checkable". Those 19 are QA's 15 CTS-PDF rows (the ingest has no mode for a
    raw-layer legacy document, as QA foresaw) plus RFL-014-q1, Q3-D-016-q1, Q3-D-018-c1-q1 and B17-050-q1.
  - B4-002-q1 reads mismatch and P2S-066-q1 fuzzy. Both were checked against later evkit captures at ingest, while quote_check
    reads the source's first payload.
- **Tests.** `tests/test_evidence.py tests/test_phase8_ev.py tests/test_phase8b_ev8b.py tests/test_census*.py` give 64 passed and
  1 failed.
  - The failure, `test_phase7_computed_links_leave_the_values_unchanged` (etch.A_rel_start), **fails at HEAD too**. Block RCN2
    re-based etch.A_rel_start as covers_evidence without the `[re-derivation R.., (D-HC-41)` tag the test looks for.
  - The same RCN2 rewrite left derivation_links.csv out of date for etch.esc.mean_yr, etch.A_rel_start and
    svc.severity.scanner. Regenerating it records their current outcomes.
- **Tests updated.**
  - test_phase8_ev: Q24's expected values are now D-HC-45's 0.525; the major-moves set drops us_share; a new test covers
    QA/QAG, `successors` and P2A-032's three successors.
  - test_phase7_fixes: `_superseded_by` follows every collection the census rule carries; FIX-010 maps a correction back to its row.
  - test_phase7_fixes, test_apply_rederive and test_grade_cap pass.

## Not done
- No `pipeline.evidence.build_db`, so the parquet files were not rebuilt; run `make evidence` before committing.
- No ingest mode for raw-layer legacy PDFs (QA's suggestion).
- The 44 data-query rows without a locator (QA.md) are untouched.
- Q8-R3-017 (EUR-Lex) still needs a browser capture.
- RCN2's missing re-derivation tag on etch.A_rel_start is for the lead.

## DECISIONS (for the lead)
**D-HC-46 (2026-10-27): QA's quotes and downgrades carried into the evidence and the derivations; no value moves.**
- QA's 146 verified claims are ingested as collection QA: 142 `-q1` quote corrections with the same values, and RQA-001..004.
- Its 58 accepted downgrades are ingested as collection QAG, as `-g1` rows with the same values.
- QAA adds two further grade corrections where a derivation reads, at A/B, a number its source does not state: P3A-027 A->B
  (the GOES shares are NextMSC's) and P4S-042 B->C (the MLCC lead times are not in the archived copy).
- QAA also adds six `-n1` rows restoring notes that QA's rows dropped and that adopt_values checks read.
- The census rule now carries QA and QAG, reads every successor of a row (P2A-032's three), repoints copy_parameter like a
  judgement, and never lets a regrade raise a grade.
- What moved: 254 derivations are re-pointed with logged reasons, and 27 parameter grades fall (B 61 -> 40, A 23 -> 19). No
  parameter value changes.
- Side effects:
  - W4-060's EVK32 correction, cited stale by block MK, is now carried.
  - The us_share census entry records D-HC-45's outcome (0.15 | 0.525 | 0.9), so the rule keeps it; us_share leaves the
    major-moves list (net -12.5%).
- Open for the lead:
  - west.nd_magnet.exposure's reason cites the Moog MOU at grade A, but the MOU is not in the 10-Q.
  - west.yttrium.pre_cut's reason reads 29 t as yttrium oxide, but it is all controlled rare earths.
