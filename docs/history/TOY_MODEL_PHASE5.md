# Prompt for Claude Code: phase 5, fixes from phase 4, and fold by country (~6 hours)

You're working in `~/Projects/MATCH`. Read these first:
- `RUNLOG.md`, `## Phase 4 status`;
- `ASSUMPTIONS.md`, the "Phase 4" section;
- the canonical run, `runs/20261014-002104`.

**Keeping the machine awake.**
- Start it detached: `nohup caffeinate -dimsu >/dev/null 2>&1 & echo $!`, and record the PID.
- Check it at the start of every cycle.
- Kill it at the end.

Work autonomously and log every decision. Commit after every cycle. Tests must pass at every commit.

**Order of work, in case time runs short.** Steps 1–4 are required. Steps 5–6 only as time allows; log anything not done.
1. A1 (drop brick).
2. A2 (drift draws).
3. A3 (SMIC inflow).
4. A4 (fold by country), then the headline re-run.
5. A5 and A6.
6. Sensitivity and the backtests.

## A. Model changes

### A1. Drop the brick scenario
- Quinn's decision: bricking is too unlikely. Remove it from the headline and every reported table. Keep the code behind its flag, but don't run or report it.
- **Headline cases are now two: fade + hold, and fade + fold**, each by reallocation policy (none, mix, floor, full).
- Installed compute first, in-use compute beside it (`use_flat` and `use_trend`).

### A2. Drift draws: no stacked independent worst cases
- Phase 4 drew every subsystem drift row independently and uniformly from 0 to its worst case. The typical draw was therefore about twice B13b's central total, which doubled the no-reallocation headline (12.2 against 6.4 months near the central). It also drove the implausible cost to the rest of the fleet (−69% at 16 quarters).
- Replace that with:
  - **one common severity factor** across subsystems (and across tool groups where the mechanism is shared). This is drawn once per run;
  - **triangular distributions per row centred on B13b's central values**, scaled by the common factor.
- The full range stays reachable, but a joint worst case has to come through the common factor, not through independent coincidence.
- Report the old scheme as the variant `drift_uniform_indep`.
- Apply the 26 range-rule widenings that the phase 4 audit flagged (rule: grade-C ranges must meet the width rule) **before** this change, and log both steps.

### A3. SMIC backtest: let the AI subfleet's inflow vary
- The AI subfleet's scanner inflow is fixed at one scanner a quarter. So the backtest can't reproduce SMIC's roughly 3× advanced-node growth in 2023–25, and the baseline is probably understated.
- Draw the inflow, including reallocation within China before the cut (tools moved to advanced lines, CTS's "diversion in place"), and calibrate it to 2023–25.
- Re-run the backtest and report the share of draws within the record's range (low, central, high growth), not just "no stall".
- Report how the recalibrated baseline changes the headline.

### A4. Fold by country (three channels, reported separately)
The current fold eases every lever together as one US decision. Split it into three channels:
1. **US fold.** As now: the executive softens implementation of the US lever and delays certification. Keep it coupled to severity (the `fold` group).
2. **Allies following.** For each of the Netherlands and Japan, draw:
   - P(ally eases | US folds);
   - a lag;
   - a relief share on its own goods and servicing controls.

   Allies that aligned under US pressure plausibly ease when the pressure eases, but not automatically or identically.
3. **An ally folding alone under targeted retaliation.**
   - Draw separate probabilities for the Netherlands and Japan, each triggered by China's targeted retaliation against that ally (R3, R3NL / truce collapse), independent of any US fold.
   - Anchors:
     - **Nexperia, 2025**: the Dutch government reversed its intervention under a Chinese export ban. That is a Dutch fold.
     - **Japan, Dec 2025–2026**: under China's cutoff after Takaichi's remarks, Japan has not folded.
   - Get the details from B19.

Report the four combinations:
- hold;
- US fold only;
- US fold plus allies following;
- an ally folding alone (each ally separately).

The Dutch lever carries almost all of the effect, so report the Dutch solo fold prominently.

### A5. Ally "imposed" as leakage
- "Imposed" still uses the phase-2 rows (`scenario.eff.imposed`, `service_denial.imposed`), so the Netherlands' adopted-vs-imposed comparison is inconsistent.
- Make imposed a leakage like the mirror's, drawn higher (central and high end above the mirror's), with the same decay structure.

### A6. Phase 4 questions, as decided
- **Product-mix channel:** keep it as is.
- **Certification after the deadline:** an ally certified after the statutory deadline counts as **imposed** from the deadline until it is certified.
- **CXMT** stays in the AI subfleet.
- **Cost to the rest of the fleet:** keep countrywide servicing scope (all four texts are countrywide). Re-report the cost after A2, at the fab-gate value (B16).

## B. Sourcing subagents (launch in cycle 0)
Same rules as before:
- Local sources first.
- Grade everything.
- Tighten a range only on A/B evidence, logging before and after.
- Never print or write the API keys.

The subagents:
- **B19, ally folds.** Gather:
  - The Nexperia episode in full: the Dutch order, China's export ban, the Dutch reversal and its timing, and what was given back.
  - Japan's response to China's 2025–26 measures, and any softening.
  - Dutch and Japanese easing after past US pressure was relaxed (e.g. licensing pace after the 2023–25 rules, ASML servicing).
  - Any statements by allied governments on a MATCH-type statute.

  Grade every fold probability, lag and relief share.
- **B13c, subsystem drift centrals.** B13b's centrals are grade C. Look for any public data on scanner drift and recalibration intervals (ASML papers and SPIE proceedings on overlay and focus stability, matching, lens heating; Cymer laser maintenance intervals) to anchor the centrals of the triangulars in A2.
- **B20, SMIC and advanced-fab inflow, 2023–25.** Scanner and etch arrivals at SMIC Shanghai, the Huawei-linked fabs and CXMT, from CTS Appendix E (`sourcing/CTS_DUV_2026.pdf`), customs by province, and Jiufu-type foundation lists. Also SMIC's advanced-node capacity path (wafers per month). This calibrates A3.
- **B21, HBM back-end tool counts.** Under full priority the HBM back end is where the bill still bites. Gather CXMT's and the Huawei consortium's TSV etch, deposition, thinning and metrology tool counts and vendors, and their domestic substitutes.

## Rules
- **No prior.** Don't tune toward any outcome.
- Structural changes go behind flags. Report results for each setting separately; never average across them.
- At least 1,000 draws with common random numbers.
- Same file set as phase 4.

## At the end
Kill caffeinate. Add `## Phase 5 status` to `RUNLOG.md`, with:
1. The effect of each change (A1–A6) on the headline.
2. **Headline:** fade + hold and fade + fold, by reallocation policy. Give installed compute and compute in use (both use-share variants), with 5–95% bands. State which size claims are robust.
3. **Fold by country:** the four combinations, with the Dutch solo fold shown prominently.
4. **SMIC backtest:** the share of draws within the record's range, and how the recalibrated baseline moved the headline.
5. **Cost to the rest of the fleet**, re-reported.
6. **Top 10 Sobol parameters** with grades, and questions for Quinn.
