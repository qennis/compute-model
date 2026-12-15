# Prompt for Claude Code: phase 8b, adopting Q8 (the close read of S. 4281)

You're working in `~/Projects/MATCH`. **`CONVENTIONS.md` is binding.**
- Evidence enters through the ingest script.
- Parameters change only through derivations.
- Every run is registered.
- Every structural change is a deviation in `analysis_plan/deviations.yaml`, stating whether results were seen first.

**Don't start until the performance hill-climb (`docs/prompts/PERF_HILLCLIMB.md`) is finished and committed.** That task uses phase 8's canonical run (`p6-66109b1a0114`) as its reference and requires outputs to be unchanged; this phase changes them. If the hill-climb is still running, wait.

Read first:
- `research/Q8/SUMMARY.md` and `research/Q8/model_handoff.md` (the proposals);
- `research/Q8/servicing_reach.csv`, `timing.csv`, `cert_feasibility.csv`, `bis_discretion.md`, `questions_for_counsel.md`;
- `PHASE8_STATUS.md`, especially "Questions for Quinn".

**Quinn's decision: adopt Q8's structure now, with wide grade-C ranges, without waiting for counsel.** The structure doesn't depend on counsel's answers, only the values do. When counsel answers, the values will be revisited one question at a time.

Run caffeinate detached as before. Commit in small named steps, with `make check` passing at each. The final status lists every numbered item here as done, partly done or not done, with the reason.

## 1. Ingest Q8's evidence
1. Ingest `research/Q8/claims.csv` (239 rows after the verifier's merge) through the ingest script, as collection Q8.
   - Keep the verifier's grades and corrections (`verification_log.csv`). Japanese statutory points stay capped at grade C (the e-Gov texts weren't opened).
   - Carry each claim's reading label (plain text / interpretation / contested) into the evidence row.
2. Every Q8-derived value is **grade C judgement** unless a row in Q8's tables gives an A/B basis. Any weighting across scenarios (section 2) would be **grade D** and stays out of the central estimate.
3. Tag every parameter or switch this phase adds or moves with the counsel question(s) it depends on (`counsel_q` column or the derivation's notes: Q1–Q12 of `questions_for_counsel.md`). The mapping is in `model_handoff.md` and the "reading_type"/"notes" columns of Q8's tables. Write `docs/phase8b/COUNSEL_MAP.csv`: counsel question → parameters and switches it would move, and in which direction under each reading.

## 2. Certification as a reported scenario, not a probability (deviation)
Q8 found that which certification limb is filed is an executive choice the text doesn't settle, with no base rate (`model_handoff.md` §1). So:
1. **Map the existing machinery first.** Write down how the model now represents certification and the allied layer: `ally.cert_q` (and its KR and SG copies), the `late_cert` deadline, imposed versus certified leakage (`ally.imposed_extra.*`), `fold.cert_extra_q`, the fold's certification slip, and the S4281 and M-fold scenarios. Say which Q8 scenario the current default corresponds to, if any.
2. **Add a scenario switch** `model.cert_scenario`, per ally (NL and JP may differ), with values `C-A`, `C-B-fast`, `C-B-slow`, `C-B-partial`, `C-none`, as defined in the table in `model_handoff.md` §1. Implement each through the existing machinery where it fits; add structure only where it doesn't. The 3(c)(1) US-tool layer is on in all five.
3. **Rest of allies.** Add a switch for the other allied supplier countries (KR and SG in the model), default "as NL". The bill's definition (3(g)(2)) covers any non-concern country producing covered SME; don't assume the workload is two countries.
4. **Reporting.** The headline tables report every certification scenario side by side for the S4281 pair, with C-B-fast and C-A marked as the bounding pair. C-none is reported too: it is lawful in effect (no remedy is stated). **Don't draw the scenario.** Pick one default for runs that need a single setting, state which and why, and make sure no headline number silently depends on that choice.
5. **Phase 8 question 1 (KR and SG imposed leakage).** Q8's rest-of-allies switch makes this live. Implement both options as settings: KR and SG imposed-extra rows copied from `ally.imposed_extra.JP` (grade C, widened as section 5 says), and imposed equal to certified. Report the difference and leave the default as phase 8 had it. List it again in the questions for Quinn, with the size of the difference.

## 3. Servicing reach by servicer category (deviation)
Replace Q5's assumption that "the servicing ban bites broadly" with reach factors by servicer category and legal layer (`model_handoff.md` §2; `servicing_reach.csv`).
1. **Categories (rows):**
   - US persons (US firms);
   - US natural persons at A:5 firms;
   - non-US staff of US firms;
   - Dutch and Japanese staff of ASML and TEL;
   - Chinese staff of foreign toolmakers' China subsidiaries;
   - Chinese third-party servicers;
   - remote and software servicing using US-origin software;
   - any servicer at grandfathered foreign-owned fabs.
2. **Layers (columns):**
   - current EAR;
   - the bill on US-produced tools (3(c)(1), on in every scenario);
   - the bill on allied tools (3(c)(3), only in the C-B scenarios);
   - allied tools in C-A and C-none.
3. **Values:** each cell is a PERT draw with Q8's low / central / high, grade C.
4. **NL and JP splits:** add `NL.service_reach_if_NL_adopts_denial` (0.3 / 0.5 / 0.7) and `JP.service_reach_if_JP_acts` (0.2 / 0.4 / 0.6), both grade C.
5. **Headcount weights.** The model's effective reach is the reach factors weighted by each category's share of servicing.
   - If the servicing-market parameters already give those shares, use them.
   - If they don't, add them as grade-D placeholders with wide ranges, flag them as research targets (definition cards per `docs/evkit` if adopted, otherwise a note) and list them in the status.
   - **Don't invent precise weights.**
6. **Couple reach to the BIS response** (`model_handoff.md` §4; `bis_discretion.md`). The four response scenarios are R-direct, R-component, R-slow and R-modify.
   - R-component goes with the low end of the allied-tool column, R-direct with the high end.
   - Implement the response as a reported switch beside the certification switch. Don't draw it.
   - Report the scenarios that make sense together, and say which combinations you treat as incoherent and why.
7. **Wire it in.** Plug the effective reach into the servicing channel wherever the model currently applies Q5's reach. Document every place it enters.

## 4. Timing (months from enactment to effect)
Add or move these rows from `timing.csv` and `model_handoff.md` §3. All are grade C unless the row gives A/B:
- `t.us_rule`: 4.9 / 6 / 12;
- `t.cert`: 4.9 / 5.5 / 7.9;
- `t.allied_rule` given (B): 4.9 / 9 / 24. This is a lag of 0 / 1.3 / 6.3 quarters after day 150, separate from the certification delay;
- `t.NL_measure` given NL acts: 3 / 7 / 18;
- `t.JP_measure` given JP acts: 4 / 6 / 12;
- an APA overlay: +0 / +0 / +1.

`fold.cert_extra_q` (0 / 1 / 4): Q8 confirms the low and central values (one 90-day waiver is 1 quarter, certification only). Keep it.

Map each timing row onto the model's existing timing machinery. Where a row has no current counterpart (likely `t.allied_rule` and the NL/JP measures), add it and say which scenario reads it.

## 5. "Wide grade C" and the range rule
These rules govern every value this phase sets.
1. **New parameter, no prior:** take Q8's low / central / high as given.
2. **Q8's range spans two contested readings** (marked "contested" in Q8's tables): keep the full span, and never narrow to one reading.
3. **The parameter already exists:** apply the range rule. Grade C never narrows, so use the widen-only union of the existing range and Q8's range. Q8's central becomes the PERT mode only where the existing central has no stronger support; otherwise keep the existing central and record Q8's in the derivation.
4. **Q5's `legal_ceiling.csv`:** apply the verdicts in `model_handoff.md` §5 as superseding rows, through the census-correction rule (CONVENTIONS §2).
   - Rows 2 and 6 are superseded.
   - Row 3 is superseded as to reach.
   - Row 1's litigation-risk text: Q5's claim that ECRA §1762 removes APA review is **interpretation (contested)** for S. 4281, which alone among the four texts has no §1762 clause. Implement it as the APA overlay in section 4, not as a certainty.
   - Confirmed rows stay as they are, with Q8's claim ids added as further evidence.

## 6. Rerun and report
1. **A paired chain** from `p6-66109b1a0114` with one step each for:
   - the Q8 evidence and regrade;
   - the certification switch at its default;
   - the servicing reach;
   - the timing rows;
   - the Q5 supersessions.
2. **A new canonical run,** registered. It must use the hill-climbed pipeline; report its wall time.
3. **Headline:** phase 8's tables for the S4281 pair across the five certification scenarios and the BIS-response coupling, with `stock_all` beside the frontier-usable outcome as before. Include the robustness verdicts.
4. **Value of information** of the new reach, weight and timing parameters (conditional EVPPI as phase 8 set it up). Rank them **by counsel question**: for each of Q1–Q12, how far the headline moves between its readings. This tells Quinn which counsel questions are worth paying for first.
5. `PHASE8B_STATUS.md`, generated, listing every numbered item here, plus questions for Quinn (genuine judgement calls only).
