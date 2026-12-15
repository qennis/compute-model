# Block FX8: small items left by FX7, QV11 and campaigns 15-16

**Scope.** The three items of docs/hillclimb/briefs/FX8.md. The worktree started at main's 7699d54 (main's HEAD).

**What did not change.** No model code, parameter, evidence row, config, default, gate, range, deviation or decision rule. No chain
step. No model run, no script above a few seconds. The questionnaire's status stays "draft, not sent".

## 1. Elicitation context (b906f24)

**Which ranked targets read service, cover or parts rows.** Checked against the ten targets' parameters:
- T57 `hbm_thin.wheel_blade.cover_months` (a part's stock: cover);
- T58 `hbm_thin.wheel_blade.dom_share_end` and T59 `etch.sic_ring.dom_share_end` (parts: domestic supply);
- none reads a `svc.*` row. T64, T53, T26, T65, T60, T50 and T66 read neither.

**Context added** (experts' text, all after "For context, from public records"; the capture ids are in the YAML comments, as
for T65):
- T57: YMTC's utilisation 94.4% (2023), 95.4% (2024), 97.9% (2025), 98.0% (2026Q1) after US service ended in late 2022, and its
  spares bought mostly through trading companies (SRC:S-a515dcec2b). Also ASML kept servicing most Chinese customers in 2024,
  withholding US-made parts for a limited number of systems (C-c2113f4c86b8cdab). It is labelled as being about other parts and
  another fab.
- T58 and T59: the Hengyunchang record, given both ways (C-bb2e94267f34d377; packets c15-sv-001 to 003):
  - RF generators were qualified on new Chinese-made tools in 71-236 days from first sample;
  - replacement on installed imported tools stayed about 0.02% of China's RF-generator market in 2024.
  It is labelled as being about a different part.
- T67 and T68 (the same paragraph):
  - SMIC's 12-inch lines were close to full at 4Q25 (SRC:S-6e7c4ea78a);
  - SMIC ran at 93.7% in 2Q26, with about 5% held for R&D (C-64eebfdc40e09e44);
  - SMIC's formally idle machinery was about 0.1-0.2% of all its machinery by book value, 2023 to mid-2026 (C-dc93442bd79f7501);
  - Hua Hong reported no idle fixed assets (SRC:S-42f2c769f4);
  - no line-level or fab-level utilisation is published for SMIC's advanced fabs or the Huawei-linked fabs (C-468d898e771c7356).
- T69:
  - Huali Fab 6, 28 to 7 nm: about 4-8 quarters, with new tools (C-845f9f338d1903c4);
  - a Chinese memory maker's generation change on the same tools: about 2 quarters (CXMT DDR4 to DDR5, SRC:S-801b6bd342);
  - older immersion scanners upgraded in place, with no duration reported (SRC:S-d8c68be4a2).
- No question gives a value for its own row, the model's value or the current range.

**CXMT left out of T67-T69's text.** AR5's scope test (tests/test_questionnaire_ranges.py) forbids CXMT, DRAM and HBM in these
three questions, so the experts are not pointed at memory lines. So:
- CXMT's "no idle fixed assets" (SRC:S-df0284ceea) stays in the comment only;
- T69 gives the DDR4 to DDR5 conversion without naming CXMT or DRAM.
The test is unchanged.

**A defect found and fixed: the shuffle broke two cross-references.**
- T68 said "the same fabs ... as the previous question" and T69 said "those other lines (previous two questions)".
- The experts' copy shuffles the questions (ORDER_SEED): T68 is Q06 after T58 (Q05), and T69 is Q14 after T26 (Q13). Both
  references pointed at the wrong question.
- Both now state their own scope, in T67's words.
- A new test fails on any question that says "previous question(s)".
- The codes and their order are unchanged (the shuffle depends only on the number of questions), so the keys are byte for byte
  the same.

**Rebuild.**
- `python -m pipeline.validation.elicitation_package build`: equipment 22 questions (12 seeds), west 11 (8). The seed-leak check
  passed.
- Only docs/elicitation/questionnaire_for_experts.md changed. The West copy, the sheets and the keys are unchanged.
- Tests added in tests/test_questionnaire_ranges.py:
  - no question refers to a neighbour;
  - T57-T59 and T67-T69 carry context that does not mention the model.

## 2. The canonical run's binding lists (e97964b)

tests/test_canonical_verdicts.py follows the run that holds the canonical role (pipeline.runs.roles.current, from run_roles.csv),
now p6-a158e9ac4d42. Its tests:
- **The brief names that run.** docs/DECISION_BRIEF.md's "(run ...)" equals the canonical role. This fails if the lead registers a
  canonical run and does not regenerate the brief.
- **The stored lists match model.verdicts on the run's own ROBUSTNESS.csv and config.yaml.**
  - From `V.from_run`, which applies FIX-069's rebind to the floors: verdict, reading, binding_specs, n_binding, verdict_live,
    reading_live, binding_above, and the cell keys.
  - The stored plan verdicts equal ROBUSTNESS.csv's.
  - Every listed binding spec's share is at or under the robust line.
  - Skipped where the run's ROBUSTNESS.csv or config.yaml is absent.
- **Result on p6-a158e9ac4d42:** the stored and recomputed tables agree. The only difference was formatting: an empty
  binding_specs reads back as NaN, so it is compared as "".

tests/test_verdicts.py keeps its pinned p6-8b51de7f305a on purpose. It tests the code on fixed data, so its counts (2020 / 28 / 24,
245 robust-false) must not follow the canonical run.

## 3. SB's diagnosis gated on its files (FIX-070: logged 5c65b25, code 53cccc2, documents b38fbbe)

**The clauses before the fix.** `history_lines` printed SB's diagnosis as current on every run:
- the service fade and parts depletion deepen the loss;
- the tool cut is not that mechanism;
- most of the SMIC gap is the baseline's pace;
- both histories still pass.
SB's decomposition was never written to validation/results; its CSVs stayed in its scratchpad.

**Now each clause has its own condition:**
- "Both histories point the same way": as before (both low flags).
- The fade/parts and SMIC-pace clauses:
  - current only where validation/results/sb_decomposition.csv exists with a `run` column naming the document's run;
  - otherwise a dated pointer in the past tense: "Block SB's diagnosis (`docs/hillclimb/readings/SB.md`, 2026-10-23, on run
    p6-10a81535e424; not recomputed on this run): ... deepened ...".
  - SB's run is the canonical run at main's 59d38d9, which its worktree used.
- "Both histories still pass": only where both hold:
  - the YMTC scoring the paragraph reads (the registered one) has every observable PASS;
  - SMIC's median growth lies inside the record's range, 1.3x to 5x.

**Before and after on p6-a158e9ac4d42.** Brief and card were regenerated, with the run's outputs/, p6_robustness_draws.parquet and
evidence/match.duckdb linked read-only from the main checkout. The links were removed afterwards.
- The only change is the SB sentence, now dated and in the past tense, plus the code hash in the provenance line.
- "Both histories still pass" stays: YMTC registered, all three PASS; SMIC median 1.96x.
- No number moved. This is the expected change written in FIX-070.

Tests: tests/test_fx8.py has three tests:
- the dated pointer without the file;
- current wording only with this run's file, while another run's file stays dated;
- "both pass" dropped when a YMTC observable fails or SMIC's median is outside the range.

## For the lead at merge
- No deviation id used. FIX-070 is used (the next free on main). Renumber if another block took it.
- The questionnaire is version 11, amended. It is still draft and not sent.
- If a later block writes SB's decomposition, it should go to validation/results/sb_decomposition.csv with a `run` column. The
  brief then prints the diagnosis as current for that run.
- test_canonical_verdicts.py's brief check fails between registering a canonical run and regenerating the brief, by design.

Full suite (not snapshot, not slow, -n 2): 962 passed, 13 skipped.
