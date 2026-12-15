# Prompt for Claude Code: phase 8, resolving phase 7's 100 questions

You're working in `~/Projects/MATCH`. **`CONVENTIONS.md` is binding.**
- Evidence enters through the ingest script.
- Parameters change only through derivations.
- Every run is registered.
- Every structural change is a deviation in `analysis_plan/deviations.yaml`, stating whether results were seen first.

Read `PHASE7_STATUS.md` (especially "Questions for Quinn") and `docs/phase7/READINGS.md` first. **Quinn delegated every phase 7 question; the answers below are final.** Don't reopen them. If one can't be implemented as written, log why and implement the closest version that keeps its intent.

Run caffeinate detached as before. Commit in small named steps, with `make check` passing at every commit. The final status lists **every numbered item here** as done, partly done or not done, with the reason.

## 1. A rule for census corrections (amend `CONVENTIONS.md`; deviation)
This resolves questions 22–95 as a class. **A correction to an evidence row always carries into every derivation that reads it.**
1. **Recompute.** If a derivation (including a handoff-adopted one) used the erroneous number, recompute it with the corrected number.
2. **Widening always carries.**
3. **An unsupported central moves, whatever the grade.** If the correction shows the parameter's existing central has no support in its cited evidence (a transcription or arithmetic error, not a judgement), move the central to what the corrected evidence supports, whatever the grade. The range rule exists to stop narrowing on weak evidence, not to protect an error. Keep the width: widen if needed, and narrow only on A/B evidence.
4. **Grade changes propagate** to the parameter's database grade.
5. Log each application as an entry in `derivations` (method and reason), not as a question. Major errors that move a central by more than 25% get a one-line note in the status, with no question.

Apply this to every correction from C.1 (CEN7), C.2 (question 98: correct those five errors as superseding rows too) and AUD7.

Specific outcomes, as checks that the rule was applied as intended:
- **Q22** `west.gate0`: low 0.08 (0.08 | 0.13 | 0.20).
- **Q23** `litho.service_tau_q`: keep the high at 80.
- **Q24** `litho.light_src.us_share`: 0.6 has no support, so the central moves to 0.3, giving 0.15 | 0.3 | 0.9.
- **Q25** `west.germanium.china_share`: the direct share 0.23 is a floor on Chinese content, giving 0.23 | 0.4 | 0.9. Add an open question on sub-tier content (low priority; West-side, matters only under truce collapse).
- **Q26** `west.optics_module.soften_full_q`: 8 | 12 | 20.
- **Q28** `hbm_tsv.N_W0`: corrected 1–5 tools (2–10 needs an unstated two-pass assumption), giving 1 | 4 | 15.
- **Q38, Q45, Q47, Q63, Q71, Q72** (the other majors): recompute per the rule.

## 2. Handoff values against the range rule (Q1)
- **Narrowing on A/B evidence:** where a handoff's adopted values narrow a parameter on grade A/B evidence, keep them.
- **Narrowing on C/D or judgement:** where they narrow on grade C/D evidence or judgement, use the widen-only union of the prior range and the handoff's range, with the handoff's central as the PERT mode.

This keeps decision 10 (adopt the handoffs) consistent with the range rule. Use the `range_rule_alone` column of `proposals.csv`. Deviation.

## 3. Answers to the design questions
| Q | Answer |
|---|---|
| 2 | `ally.cert_q`: widen the high to 4.9 (B17's slowest allied lag, grade A). It's an analogue, but the range rule widens on it, and the fold's certification slip is modelled separately. |
| 3 | Keep Q6's licensed-flow values (the handoff that measured them). |
| 4 | Keep Q7's reach values on the B21 rows. |
| 5 | Apply Q3's qualification lag to the **AI-subfleet share of imports** (`fleet.logic.ai_inflow_share` and its etch/HBM equivalents), not all imports. All-imports stays a variant. |
| 6 | Keep. |
| 7 | `etch.headroom` central to 0.75 (B14's level). The B-grade direction (CSIS, CTS) is that etch binds at SMIC's advanced lines, i.e. headroom below 1. This gives 0.45 \| 0.75 \| 1.6. |
| 8 | Yes: the SMIC backtest carries every new flag that applies to SMIC, including Q3's qualification pipeline. A backtest must test the model as run. Do the same for YMTC where the flags apply. |
| 9 | Use the rule's numbers. A stated rule is the derivation; the written values are transcription. |
| 10 | Keep RUNLOG and ASSUMPTIONS in `docs/`. |
| 11 | Yes. Try the archive once at the start and once at the end of this phase, and run the passes if it serves (one request a minute, stop at the first refusal). Otherwise leave them. |
| 12 | Keep the losses (9 for a false assertion, 1 for a missed one: this matches the 90% robustness rule) and the equal weighting of the two compound decisions. |
| 13 | Keep the frontier-usable stock (2,000+ accelerators) as the headline outcome. **Report the all-chips stock (`stock_all`) beside it in every headline table**, since the definition moves the headline by about 3.5 months. The 1k and 10k thresholds stay variants. |
| 14 | Yes, that reading of s_t is right. |
| 15 | Yes, right. |
| 16 | Yes: a concession may raise the licensed cap, since the cap is an executive (BIS) rule and past concessions were licensing loosenings. Draw the rise from 0 to 50% of the cap (central 15%, grade D judgement). It matters only in the fill state. Deviation. |
| 17 | Yes, that reading is right. |
| 18 | Adopt Q4-P03 and Q4-P07 as a variant (`stock_in_china`). |
| 19 | Count **every** group fractionally, for consistency. Whole tools stay a variant. |
| 20 | Yes: extend the KR and SG levers to the fold, M-fold-p4 and the S4281 scenario, consistently with NL and JP. |
| 21 | Yes: US and Japanese bonder heads follow their vendors' levers. |
| 96 | Rank each `china_soften` member on its value **with the factor held fixed** (conditional EVPPI). Report the factor's value separately as structural. Rebuild the gap list and the elicitation targets on this. |
| 97 | Ingest both filings (Zhenbao's and CXMT's replies) as evidence, and link them as nearest evidence. |
| 99 | Accept the Linux replication as it stands. List a rerun on a Linux machine with 16 GB or more as an open item, not a blocker. |
| 100 | Yes: compare with a tolerance (1e-9 months) wherever a comparison at a threshold decides a share (`p4out.py`, `p5out.py` and any other). Do this before the canonical rerun below, so it's done only once. |

## 4. Rerun and report
1. A new canonical run with all of the above, registered.
2. **A paired chain** from `p6-2c20f5afd7eb`: one step for the census rule, one for the range-rule reconciliation (section 2), one per design answer that changes values or structure.
3. **Headline:** the same tables as `PHASE7_STATUS.md`, with `stock_all` beside the frontier-usable outcome. Include the robustness verdicts.
4. **The judgement share** before and after, by method, by grade and weighted by value of information.
5. **The reallocation question.** Reallocation now decides the result: with no reallocation the delay is about 19 months at 16 quarters, and with full priority about 0. Report:
   - which evidence currently sets each reallocation channel's range, and its grade;
   - the conditional EVPPI of the reallocation block as a group;
   - a short list of what would most narrow China's likely reallocation policy, as input to a research brief.

   **Don't** draw the policy as a probability yet. It stays a reported slice.
6. `PHASE8_STATUS.md`, generated, listing every numbered item, plus questions for Quinn. **Keep questions to genuine judgement calls** that this prompt doesn't settle. Census corrections are not questions any more.
