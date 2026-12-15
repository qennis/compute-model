# Independent check of the Q1 package

Checker: independent pass. No output file was edited. Scripts and scratch are in the checker's scratchpad only.

## What was done

- **Citations.** I parsed every `W#-###` in the six output files (bracket 50 distinct ids, asml_china_service 136, subsystems 222, dependencies 91, drift_estimates 84, interview_targets 129) against `claims.csv` (654 rows; 433 accepted, 198 corrected, 23 rejected). I also expanded the range citations (W3-105 to 113, W3-036 to 040, W3-053 to 059, W2-172 to 174, W2-112..114).
- **Support.** I read the quote, value, unit, date, grade and verifier notes for about 170 cited claims. That covers every claim id in `bracket.md`, every claim behind a number in `asml_china_service.md`, the derivation inputs in `drift_estimates.csv`, 22 random citations in `subsystems.csv`, all 47 `dependencies.csv` rows (about 25 of their claims read in full) and 9 `interview_targets.csv` rows.
- **Arithmetic.** I recomputed every derived number in `bracket.md`, `drift_estimates.csv` and `asml_china_service.md` by script.
- **Consistency.** I checked `b13b_value` and `change_vs_b13b` against `B13b_subsystems.csv`, the definition of `p`, the grade rules and unlabelled numbers.

## 1. Citations

- Every cited id exists in `claims.csv`.
- No output cites a rejected claim as support. The one hit is W1-051, named in `subsystems.csv` (rows "light source (whole module)" and "line narrowing") and in the line-narrowing row of `drift_estimates.csv`. Each time it is named only to say it was rejected, which is correct.
- No range citation touches a rejected or missing id.
- Duplicate `claim_id`s: none.

## 2. Findings, ranked

### A. Errors that change a number or conclusion

**A1. `bracket.md` §5, last sentence: "At the mature fleet the same move [p from 0 to 1] changes little." This is wrong.**
- Recomputed, using the drift rows with B13b nets and node_sensitivity:
  - Mature fleet at p = 0: 0.0108 uptime + 0.0088 yield = 0.0195 per quarter.
  - Mature fleet at p = 1: 0.0195 + 0.015 (uptime, not scaled by node_sensitivity) + 0.04/4 (yield) = 0.0445 per quarter.
  - That is +0.025 per quarter, a 128% rise. The AI subfleet goes 0.039 to 0.094, a 140% rise.
- So p matters about as much in relative terms on the mature fleet. The event row's uptime part (0.015 per quarter) is not divided by node_sensitivity.
- Fix: replace the sentence with "the same move raises the mature fleet from ≈0.020 to ≈0.045 per quarter (uptime 0.015 of the 0.025)".
- This also weakens §3's statement that the mature-fleet bottom-up "sits inside" the slow top-down cluster. At p = 1 it is 0.085 gross and 0.045 net, still inside 0.02–0.12, but the margin is thin.

**A2. The "loop-off" step of +0.4–1.8 nm (the regime iii-a size, and the evidence for U) is built from two sources that their own verifiers say do not show loop-off.** The step appears in `bracket.md` §2 (table row "Loop-off overlay", graded **A**), §4 (iii-a) and `drift_estimates.csv` (the "stability loop stopped" row).
- **W1-182** (3.5 to 1.7 nm).
  - The verifier note says 3.5 nm is the stability under the prior PM-based regime and 1.7 nm is with a weekly BaseLiner loop: "This is NOT uncorrected drift and NOT a drift rate."
  - The tool is an XT:1700i. `bracket.md` omits the tool generation; `drift_estimates.csv` states it.
  - In a no-service world PM also stops, so 3.5 is not "loop off". It is "PM on, loop off".
- **W1-192** (7.4 vs 7.0 nm, the 0.4 low end).
  - The verifier note says: "'Pre SBC' still had GridMapper running, so this compares two levels of fab-side control, not loop-off vs loop-on."
  - Its own table has a middle "debug" phase at 6.5, better than SBC's 7.0. The Y lot-to-lot mean is worse with SBC (3.5 to 4.2).
  - The 0.4 nm is therefore not a floor on the loop-removal penalty.
- **W1-189** (0.5–3 nm 3σ residual removed): supports "loop improves residual" on 2011 1.35 NA tools (XT:1900i class). It does not show what happens when the loop stops.
- Fix:
  - Grade the step C or D, not A.
  - Say it is "benefit of weekly/daily baseline control vs PM-only control on 2010–11 XT tools".
  - Drop 0.4 as the low end.
  - Note that the tool generation is not NXT:1980i.
  - The phrase "removes critical multipatterning layers within weeks" (§4 iii-a table cell) has no label there. Mark it reasoning/D as §1b does.

**A3. The "~0.14 net / ~0.25 gross at year 2" line mixes netted and un-netted terms and rests on an underived U.**
- 0.061 (net) + 0.08 (coupling, which §1b computes un-netted and the table footnote admits is "not netted") = 0.141. Coupling is 57% of that figure.
- Scaling the coupling by the loop rows' own china_recal (centrals 0.6–0.8, so about 0.3 not restored) would give ≈0.061 + 0.024 ≈ 0.085.
- U does not follow from its stated basis. §1b says U ≫ d by "roughly 10–100×" and then "U summed over the loop-dependent rows is ~0.3–1 per quarter".
  - The loop-dependent rows' central yield d is 0.01 + 0.01 + 0.005 + 0.01 + 0.005 = 0.04. That times 10–100 is 0.4–4, not 0.3–1.
  - The "10–100×" itself rests on a base-calibration interval that W1-187 says has no number (condition-triggered).
  - Both U and r are labelled reasoning/D. The inconsistency is between the two stated ranges.
- The coupling term, the event row's p·v and regime iii-a all describe loss of the same reference. The sum may double count; the text does not discuss it.
- Fix:
  - Show the U arithmetic.
  - Present coupling separately.
  - Either net it by (1 − china_recal) or label the combined figure "gross coupling added to net".

**A4. The top-down "slow" cluster is partly built from sources that do not say what the table says.**
- **Russia row** (W4-059, W4-062, W4-090: "PAS-class fleet still in use 2–3 yr after cut-off").
  - None of the three states that the fleet is still in use 2–3 years later or gives any output share.
  - W4-059 is 170 customs shipments over Feb 2022–Dec 2023.
  - W4-062 is ASML's denial plus a 2022 count of five installations.
  - W4-090 is ASML's statement.
  - The W4-090 note says these are "one story" (the Trouw cluster).
  - The "≥30–70% of output remains at 10 q" is a premise invented to produce 0.036–0.12, not a datum. Label it an assumption.
  - W4-060 (D, Trouw: "a machine can break down after only a year") is omitted. Both directions should be shown.
- **YMTC row** (W4-078, "A", implied loss ≈0, "Scanners were still serviced").
  - A utilisation figure for a serviced fleet carries no information on unserviced scanners.
  - It should not sit in a table of "implied loss per quarter" with a value of ≈0 and a "no collapse" label. Remove it or label it "not informative".
  - "A" covers the utilisation figure only; the implication is reasoning (≤C).
- **Xueqiu row** (W4-089). The "scrap in 12 months" is converted to "≥90% at 4 q → ≥0.58".
  - The same post and claim row state 28 nm yield down 5–7%, which is a far smaller loss. That number is not shown.
  - The verifier flags internal errors in the post.
  - Fix: state both readings or treat the row as unquantifiable.
- The §3 "agreement" (mature bottom-up inside the slow cluster) is therefore agreement between D-rated rows and a cluster built from an assumption (33% over an assumed 5–15 yr), a hypothetical, and a serviced fleet. Say so.

**A5. `asml_china_service.md`: the "unchanged since Nov 2025 / flat on the floors" statements cite W3-024, which its verifier says not to use for trend.**
- Locations: §2 table row "Oct 2026", the "Growth" paragraph, and the §1 summary of the table.
- W3-024 reads the careers-page counter: 1,000+ staff and 12 offices through 2026-03-04. The verifier calls it a "stale marketing floor, not a series… Do not use it for headcount trend."
- The Oct 2026 "2,000+" (W2-059) against the Nov–Dec 2025 "2,000+" (W3-110, W3-068) gives no information on change, because both are floors. W3-092's own note gives the same limit.
- Fix: replace "unchanged since Nov 2025" and "flat on the floors" with "no change is detectable (both are floors)". Drop W3-024 from that row.

**A6. Claim W3-093 does not say what the doc attributes to it.**
- The doc says "1,000–1,400, central ~1,200 [D W3-093, ceiling tightened by WS3 verifier r2]".
- The `claims.csv` row for W3-093 has `high = 1500`, and its derivation and verifier note say "1,000–1,500".
- The 1,400 appears only in `work/ws3/verifier_notes_ws3_r2.md` line 78, so `claims.csv` is stale or the doc is. Reconcile.

### B. Misattribution or overstated support

1. **W1-142 labelled "non-OEM fast grid calibration" (`drift_estimates.csv`, event row, step 2; `bracket.md` §4 regime ii).**
   - It is an ASML patent (US20110096315A1) for an in-tool method.
   - The 25% residual (2 nm of 8 nm) is a patent illustration ("As an example… 8 nm"), which its verifier grades C for the numbers.
   - Nothing says a Chinese fab or third party can run it. Relabel as "ASML's own reference-substrate-free method, illustrative 25%".
   - The 1.25–2 nm "residual" is therefore 25% × 5 nm and 25% × 8 nm, both illustrations.
2. **FT/W4-031 "third parties commissioned stages/lenses/sensors" (`drift_estimates.csv`, event row, step 6).**
   - The verifier note says FT says "third-party companies provided on-site engineering to upgrade" and "nothing on whether swapped modules were recalibrated or by whom".
   - "Commissioned" and "argues p < 1" overread this. `bracket.md` §2's "fitted" is closer to the source.
3. **`subsystems.csv`, alignment-sensor row: "alignment laser failure on a PAS 5500 cost ≤12 days under OEM service (W4-082)".**
   - The W4-082 verifier note says "ASML" in the operator log names the tool, not the company, and that the sheet does not say who repaired the laser.
   - Remove "under OEM service".
4. **`asml_china_service.md` §8: "ASML-employed non-US persons are excluded [W2-142, W2-143]".**
   - W2-143 excludes a natural **U.S. person** employed by a company headquartered in the US or A:5/A:6 (the Netherlands is A:5). The sentence reverses that.
   - It also leaves an unaddressed tension with the doc's own account that ASML's US-person staff stopped in Oct 2022.
   - Fix the sentence and flag the tension for the legal reader.
5. **`asml_china_service.md` §8: "None of ASML's US licence applications naming its China repair subsidiaries, SiEn or SwaySure was approved".**
   - W2-161 says that of the application data the Committee reviewed that included those end users, none had been approved at the time of review. That is a subset, at a point in time.
   - The same claim's note says ASML "has not been entirely prevented" from providing services. Use the exact scope.
6. **W3-095 / W3-083 (`asml_china_service.md` §4 step 2).**
   - The 41 (7.2%) is a union of 12 schools that includes TU/e, Delft and Twente (W3-095 derivation: 10 + 8 + 1 + …).
   - The claim row's per-school values do not list those three and sum to 39 across schools that are not in the union.
   - So 41 and 18 (TU/e, Fontys, Delft) are overlapping, not separate. State that the 41 already includes the Dutch-school profiles, and put the union definition in the claim value.
7. **`asml_china_service.md` §8: "Neither text reaches in-tool loops… or spares already in China (verifier reading)".**
   - There is no claim id for this.
   - W2-148 controls "in-country transfer" of specified items, and W2-147's "servicing" definition includes "process adjustments, troubleshooting, and transfer of industry best practices". Spares already in country may be reached when transferred.
   - Label it a legal opinion needing counsel, or cite the text.
8. **UCSB row (`bracket.md` §2).** W4-081 verifier: "Use as a serviced noise ceiling only"; lot means mix resist lot, wafer type and operator effects. The table calls it a "noise floor" and says it "supports the event-step structure of regime (ii)". The steps coincide with logged interventions (stone clean, optics upgrade), which is suggestive but not attributed. Use "ceiling" and "consistent with".
9. **`dependencies.csv` row "alignment sensor → wafer stage: grid" cites W1-150.** That is a Chinese domestic tool patent (CN119805868B), not an ASML mechanism. Keep W1-213/W1-223 and drop W1-150, or relabel.
10. **`drift_estimates.csv`, event row, uptime: "up to 160 h" (W1-127) used as the central per-event cost.**
    - The source says "up to 160 hours for an average wafer table swap", which is an upper figure for one event type.
    - Applying it as central across all major events (table swap, WELLE, alignment, light source) is an assumption. Label it, or use 160 as the high end of the per-event cost.
    - The central 0.015 per quarter is partly conditional on this.
11. **`interview_targets.csv`.**
    - R5-14's "SMIC runs the largest advanced NXT fleet (SemiAnalysis via CTS n.240)" has no cited claim. The one cited claim, W4-043, is the SMIC maintenance incident.
    - R5-09 and R5-10 cite claims that are context, not the papers. Their own notes concede this ("The cited claims are context only").
    - Acceptable as context, but the `claim_ids` column should not read as evidence for the stated relevance.

### C. Grade and label issues

1. **B-grade independence.** B needs two independent opened sources.
   - W3-020, W3-066, W3-067: the corroboration is another ASML executive statement (China Daily vs Global Times, Nov 2023), so one ultimate source.
   - W3-098: two ASML statements.
   - W2-079/W2-080: Yicai and China Daily, both quoting Shen Bo around the same CIIE week.
   - Same-source relays should be C. Because of these, `asml_china_service.md` shows "B" for CSEs 800+ and for "development ~400".
   - In `claims.csv`, W3-099 and W3-101 are each C; the B is the verifier's combination of two ASML statements, not independent evidence.
   - W3-066 is B in `claims.csv` but C in the doc for "<500 (2017)". That is defensible, but the table should say which half.
2. **`subsystems.csv` A rows with inferential content.**
   - Gas management, lens heating and clamp ancillaries are graded A, but their past-interval, what-stops-without-OEM and notes columns contain inference: "loop continues without OEM", "Little; fab already does these tasks", "Zero loss for an unchanged product mix", "none needs ASML".
   - Under the team rule (any reasoning step ⇒ ≤C) these rows are C. `drift_estimates.csv` grades the same subsystems D or C.
3. **`drift_estimates.csv` C grades on assumed values.**
   - Clamp ancillaries (high 0.002 "allows for CTC-wafer supply (source not stated)"), software updates (0/0/0.01) and licence (0/0/0; absence of evidence) carry assumed values and are graded C.
   - The other rows with kept B13b values are D. By the same rule these are D.
4. **`bracket.md` top-down table.**
   - W2-109 (OnPulse >99%) is graded A, but it is an undated vendor stat banner. The claim note says it may predate the 2022–24 restrictions.
   - W4-078 is graded A for the implied-loss conclusion (see A4).
   - The 33% (W2-061) is A as a stated assumption; fine, but the corresponding derived loss is C/D.
5. **`bracket.md` header: "Under this brief's rule, a rate that rests on an unsupported assumption is grade D."**
   - `BRIEF.md` defines D as forum post, rumour or unclear provenance. The "unsupported assumption ⇒ D" rule is the team/verifier rule (see the W1-051 note).
   - Say "team rule".
6. **Unlabelled or file-only sources in `asml_china_service.md`.**
   - "the China field force carried on (B18, headline-level, not re-opened here)" is used as local-hiring evidence with no claim id and an unopened source. Remove it from the list of signals, or open it.
   - "English is stated in 7 of 26 core postings (WS3 tally)" and "Field roles ask for 0-1 to 4-9 years [r1_postings.csv]" cite no claim.
   - The same section uses 25 as the core count elsewhere (26 includes the HMI e-beam FSE).
7. **Drift-row derivations that carry reasoning but sit next to A-quotes.** W1-219, W1-013, W1-030, W1-033 and W1-056 are graded A but their `derivation` field holds computed values. This is fine for the quoted number; downstream outputs must carry C for the derived figure. The outputs mostly do.

### D. No-prior flags

1. **`bracket.md` §3: "A-grade sources contradict that for steady state… the loop's non-software inputs are fab-made… in-tool."**
   - The A sources (2010–15 patents and papers) show the loop's reference wafers and metrology can be fab-made.
   - They do not show that the OEM software (BaseLiner server/GridMapper) runs unlicensed in China. §5 itself lists "whether BaseLiner/GridMapper are licence-gated" as unknown.
   - "Contradict" leans "scanners run fine"; "do not exclude" is what the evidence supports.
2. **§3: "The fast claims therefore implicitly assume that everything ASML does is out of the fab's reach, including the daily-to-weekly baseline control."**
   - This attributes a mechanism to claims that state none. §2 itself says "no mechanism stated".
   - Delete, or say "the bottom-up reproduces them only if…".
3. **§4 (iii-a) "brick-like for those layers"** leans "die quickly" without a number. The cited step (0.4–1.8 nm) versus a 2.5 nm matched budget is not shown to exceed budget; adding 1.8 nm in quadrature to 2.5 gives ~3.1 nm.
4. **`asml_china_service.md` §8 "Reading: most class-(c) maintenance, repair and object-code patches stay available"** leans "runs fine". It is labelled a reading. Add that it applies to today's Dutch rules, not MATCH.
5. **Opposite direction:** the Xueqiu row and the CNAS 30–70% band (a reading of "significant degradation") lean "dies quickly" with no source numbers (CNAS band is labelled as a reading; Xueqiu is not). See A4.
6. **Campus slots in `asml_china_service.md` §3.**
   - "rose from 6 (2021) to 13 (2026)" starts after the 2018–2020 campaigns (CSE 8, 6, 2 cities; W3-111 to 113).
   - 2024–26 are flat (13, 12, 13), and the 2026 list drops six cities present in 2025 (W3-015 note).
   - Role definitions also change (2026 includes TSE, UiR, Cymer, Repair).
   - The localisation trend sentence leans "steady or rising". State the series, including the earlier years, and the city drop.

### E. Nits

- The `bracket.md` §2 table says "serviced noise floor"; the verifier says "ceiling".
- Remote-diagnostics row: 15 × 5% = 0.75 escalations, written "≤0.7".
- Light-source row: (8 − 1)/4 = 1.75 points per quarter, written "2".
- High uptime sum 0.222 uses 0.07 for the event row (0.0687 recomputed).
- W1-167's 0.9 nm low end is from an ambiguous reading of NXT:2100i parentheticals.
- W2-187 is listed under "Does not name models" but covers XLR chambers (the verifier says the site does claim ArFi-family capability generically).
- `asml_china_service.md` §2: "CSEs are 50-55%" — 55% is not supported by the cited floors (800/1,600, >850/1,700, 1,000/2,000 are all ~50%).

## 3. Arithmetic: everything that reproduced

| Item | Reproduced |
|---|---|
| Direct sums, `drift_estimates.csv` (with / without event row), uptime and yield, low / central / high | 0 / 0.034 / 0.152 and 0 / 0.049 / 0.222; yield 0.002 / 0.082 / 0.367 and 0.002 / 0.122 / 0.467. All match `bracket.md` §1a. |
| B13b column sums (half-half split of "both" rows) | 0.043 / 0.18 uptime; 0.090 / 0.395 yield. Match. |
| Nets with B13b china_recal centrals | uptime 0.01075 (0.011) and 0.01675 (0.017); yield 0.02815 (0.028) and 0.04415 (0.044). B13b nets 0.01355 and 0.03075. Match. |
| Mature fleet yield (÷ node_sensitivity) gross / net | 0.0261 / 0.0088 (i); 0.0361 / 0.0128 (i+ii). B13b 0.0281 / 0.0094. Match. |
| Regime (i)/(i)+(ii) totals in §3 | 0.039, 0.116, 0.061, 0.171, 0.030, 0.085. Match. |
| −ln conversions | −ln(0.7)/4 = 0.089, −ln(0.3)/4 = 0.301, −ln(0.1)/4 = 0.576, −ln(0.3)/10 = 0.120, −ln(0.7)/10 = 0.036, −ln(0.33) = 1.109 → 0.0185–0.0554. Match. |
| λ·v·p and 1/λ | 0.2 × 0.2 × {0, 0.4, 1} = 0 / 0.016 / 0.04; 1/λ = 3.3–10 q. Match. |
| Event row uptime / yield | 0.2 × 160/2184 = 0.0147; 0.3 × 500/2184 = 0.0687; v and λ products 0.04 and 0.099. Match. |
| Coupling | rU·t: 0.01t gives 0.04 at t = 4 and 0.08 at t = 8; 0.05 × 1 × 4 = 0.2; t²/2 integral correct. Match. |
| p 0→1 for the AI subfleet | 0.039 → 0.094. Match. |
| Mature fleet p 0→1 | 0.0195 → 0.0445. **Does not support "changes little" (A1).** |
| Burl wear, edge-zone area, k·L products | 5–80 nm/yr ÷ 4; geometric mean 5; edge zone 8.93%; products 0.0022 / 0.0100 / 0.0446. Match. |
| Light-source row | 1 − e^(−0.16) = 14.8%; 3–4 wk × 1–2 events/yr = 5.8–15.3%. Match. |
| Remote diagnostics | 0.3 × 72/2184 = 0.0099; 0.7 × 168/2184 = 0.0538. Match, with the rounding above. |
| Dose bound | 3%/yr = 0.75%/quarter. Match. |
| China IBM series | 755.8 / 889.6 / 1,269.9 / 1,443.2 EUR m; ranges 678.6–832.9, 779.9–999.3, 1,161–1,379, 1,321–1,566; shares of ASML IBM 13.2 / 15.8 / 19.6 / 17.6%; ratio 1.91×; ASML IBM +42.7%. Match. |
| Staff arithmetic | CAGR ≥21.5% (≥21%); +500 over 2.75 yr = 182 per year; 566/2,000 = 28.3%; 41/566 = 7.2%; 18/566 = 3.2%; 119/566 = 21.0%; 25 + 38 = 63; city table sums to 25 with 9 UIR. Match. |

## 4. Consistency checks

- `b13b_value` column against `B13b_subsystems.csv`: all 19 rows match, as do the `change_vs_b13b` text values.
- `p` definition:
  - It is consistent between `bracket.md` §4–5 and `drift_estimates.csv` (probability set-up is NOT restored; p = 1 − china_recal).
  - Net = gross × p holds in all rows.
  - The only slip is A1, which concerns how p is applied to the mature fleet.
- Rejected claims are not used as support (section 1 above).
- Numbers without a claim_id or reasoning label: see C6 and E. Elsewhere the outputs label D or reasoning well.
