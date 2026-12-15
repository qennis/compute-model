# v3 model review 2/2: conventions and evidence (stage A, 2026-11-04)

Scope: CONVENTIONS.md rules 2 and 4 on the MODELER's v3 changes (D-HC-61/62/63), the format of derivations and param notes, how the
new rows are sourced and graded, whether the D-HC entries are complete, and whether any `make check` step would reject the changes.
I read the checker code and ran nothing heavy. What I did run:
- the derivation generator **in memory** (`generate.load/evaluate/render_*`, nothing written; 200 MB, 1 s): all 1,327 derivations
  evaluate and reproduce the committed values; `params/*.csv`, `parameter_grades.csv` and the config override blocks match byte
  for byte;
- `ruff check model pipeline tests --no-cache`: clean;
- the `EVENT_DRAW` pattern on the new support row (it is drawn uniform, like `rule_u`).

I did not run pytest, mypy, `make check`, replicate or forecasts. Nothing outside this file was edited.

**Bottom line.** No checker step should reject the changes:
- `params`: passes (checked in memory);
- `plan`: passes, because `analysis_plan.yaml` is unchanged and the `plan and config agree on spec set` test still holds;
- `forecasts`: does not fail, because the model-input hash changed and the check then writes the new values beside the frozen ones;
- `lint`: passes.

Rule 2 holds on its face: before-ranges are logged, the two held rows are held, and new rows sit in both tables. Rule 4 holds for
flags and named variants, but its deviation is still owed (stage B).

The findings below are about honesty of grades and verification claims, one condition row whose tail claims more than its sources
support, and ordering traps for stage B. None changes a headline number today.

Severity scale: **H** fix before stage B builds the canonical run; **M** fix in stage B, before any number from it is quoted;
**L** tidy-up.

---

## H1. Gallium's de-risking twin cuts the upper tail by more than it moves the central (twin's high 60 -> 28)

- **Where:**
  - `evidence/tables/derivations.csv:1323` and `parameter_rows.csv:1323` (`west.gallium.soften_full_q.derisk` 8|17|28);
  - `params/hillclimb_v3.csv` row 7;
  - D-HC-63, `docs/hillclimb/DECISIONS.md:962`.
- **Evidence:**
  - The base row is 16|28|60. The twin's central moves 11 quarters (28 -> 17), but its high moves 32 (60 -> 28).
  - The note justifies the high as "Atalco's pilot slips and Wagerup's output goes mostly to Japan". That is the case where the
    investment fails. In that case the West is back in the no-investment world, whose own uncertainty runs to 60.
  - The twin is tied comonotonic with its row (`core.tied_rows`). So a draw at the base's 95th percentile (about 50 q) maps to
    about 27 q: in the worst draws, the condition claims the investment buys back about 23 quarters, twice its central effect.
  - The sister twin `west.nd_magnet.soften_full_q.derisk` keeps both ends ("Ends unchanged") on exactly this reasoning, so the two
    twins are treated inconsistently.
  - It is a new row, so the range rule does not bind it formally. But it narrows a tail on judgement (grade C), which goes against
    the project's widen-only practice and the article's underclaim rule.
- **Fix:**
  - Set the high back to 60 (6|17|60 or 8|17|60), as for nd_magnet.
  - Or source a high below 60 on A/B evidence that the plants run even if Atalco slips.
  - Log the change in the note ("high held at the default's 60: investment failing returns the default's range").

## H2. Grades are raised to C on evidence that is not in the evidence table (7 rows)

- **Where:**
  - `evidence/tables/parameter_grades.csv:954-955` (`scenario.eff.aligned`, `scenario.eff.imposed`: grade **none -> C**) and
    `:935-939` (the five `*.stock_months.derisk` twins: C);
  - derivations `:740-741` and `:1324-1328`, all with `evidence_ids` empty;
  - the cause is `pipeline/derivations/grades.py:61-62`.
- **Evidence:**
  - The grader returns `max(stated, "C")` whenever the note contains "Grade C", even when no evidence row is attached. Its
    docstring says a stated grade "can only lower" a grade, and that a judgement no evidence informed is "none".
  - The new notes all say "Grade C" while every source they cite (AL-*, F48) is still only in markdown. CONVENTIONS rule 1:
    "Findings that exist only in markdown are not evidence."
  - The upgrade of the two `eff.*` rows from none to C appears in neither CHANGES.md nor D-HC-62. Grades feed RANGE_AUDIT, the
    gap list, the assumption register and the model card.
  - Of the 12 no-evidence judgements graded C in the table, 7 are these new rows.
- **Fix (either):**
  - Stage B ingests `allies_sources.csv` and `us_exposure.csv` and adds the ids (AL-US-03..06, AL-NL-15 for `eff.*`; F48 for the
    stock twins) **before** `make reproduce`. The C then rests on table rows.
  - Or drop "Grade C" from those notes until the ingest, so they read "none".

  Either way, say in D-HC-62 that the two `eff.*` grades changed. Separately, flag `grades.py:61-62` to Quinn as a checker gap
  (a note can lift a no-evidence judgement from none to C). Fixing it would regrade 5 older rows, so it is not a stage-A edit.

## H3. The soften twins are cited as "verified (verify_1.md and verify_2.md)", but they were written after both verifications

- **Where:**
  - derivations `:1322-1323` (reason: "US_EXPOSURE.md sec. 5 (verified, verify_1.md and verify_2.md ...)");
  - D-HC-63.
- **Evidence:**
  - `US_EXPOSURE.md` l.320-321: "In section 5 the `sub_cover` and `sub_end_yr` twins were replaced by `soften_full_q` twins".
    That revision answers verify_2 H2.
  - verify_2 (11:42) and verify_1 (11:45) predate the revised doc (11:53). verify_2 l.52 proposes the approach but checks no values.
  - So the 6|22|60 and 8|17|28 values and their arithmetic have had no independent check. I re-did it:
    - nd_magnet: full_q 22, delay 0.25 gives 15% at q8 and 64% at q16, against 30,000 t x 0.05 / 0.3 over 11,100 t (14% / 81%);
    - gallium: 83 t x 0.05 against 13 t is 32%, and full_q 17 gives 29%.

    Both are consistent, except the gallium tail (H1).
- **Fix:**
  - Say "values set after verify_2; arithmetic re-checked in review_2" (or run a short verifier on sec. 5's table).
  - Do not cite them as twice verified.

---

## M1. The deviation for the changed default is owed, and its draft lacks the plan's required fields

- **Where:** `docs/writeup/v3/model/CHANGES.md:190-200`; CONVENTIONS rule 4.
- **Evidence:**
  - `rented_runoff: mixed` is a changed default that moves headline claims (every RASA scenario, every drawn-rule draw), so rule 4
    requires a deviation.
  - The MODELER rightly left `analysis_plan/` alone. Changing `phase6.specs` without the plan would fail `plan check` ("plan and
    config disagree on spec set").
  - The draft D281 has no `type`, `phase`, `category`, `flag_or_variant`, `decided_by`, `status_now` or `new_plan_sha256` fields
    (compare D280, `deviations.yaml` l.4897-). `plan check` requires `date, change, reason, results_seen_first, new_plan_sha256` on
    every `type: new` entry.
  - "Results seen first: no" is true only if stage B logs D281 **before** looking at the `make reproduce` outputs.
  - The MODELER has seen unit-test centrals: the run-off share table in CHANGES sec. 1, which is a model output at the centrals.
- **Fix:**
  - Stage B pastes D281 in D280's full shape as its first act.
  - Its `results_seen_first` should read "no ensemble seen; the centrals' run-off shares from tests/test_v3_runoff.py were seen".
  - Follow precedent (D279, D280: the rule before goes "in the robustness set"): add `rented_runoff_none` to
    `analysis_plan.yaml robustness_rule.specs` and `configs/toy.yaml phase6.specs` together, with the new SHA recorded.
  - D283: `west_derisk` changes no default and drops no spec, so it needs no deviation. Log it as a D-HC only (already done), or
    as a `type: new` entry with all the fields.

## M2. The default `mixed` draws between the two named conditions inside one ensemble

- **Where:** `configs/toy.yaml:339`; D-HC-61; CHANGES sec. 1.
- **Evidence:**
  - Rule 4 says results are "reported per setting, never averaged", and D-HC-61 calls grandfather and wind "named conditions ...
    never averaged".
  - Yet the default mixes them draw by draw: G where `runoff_gf_u < runoff_gf_prob`. The PERT on 0.1|0.3|0.5 is centred, so it is
    drawn uniform, and about 30% of draws are G. That 30% is a D-graded judgement.
  - There is precedent for drawing an event (`rented_rule` with `rule_u`, `fold.q_fast_u`), so this is not a breach. But the
    headline fan will blend two regimes whose year 1-2 paths differ by about 0.35 of the covered pool (CHANGES table: 0.60 vs 0.88
    at q1).
- **Fix:**
  - State in D281 and the fig 07 caption that the default is a 30/70 blend set by a grade-D probability.
  - Show `v3_ndaa_rasa_wind` and `v3_ndaa_rasa_grandfather` beside it (already in `items_v3.json`). Never quote the blended
    median alone as "the" years-1-2 effect.

## M3. `scenario.service_denial.imposed` was redefined in place, but the robustness spec `service_reach_broad` still reads it under the old meaning

- **Where:**
  - `parameter_rows.csv:743` and derivation `:743`;
  - `model/china.py:1576-1580` (`reach_of` is None when `reach.on(cfg)` is false, `model/reach.py:82-85`);
  - `configs/toy.yaml:1011`; robustness spec list l.1784.
- **Evidence:**
  - The note now says the row "is read as compliance with what is reached and does not count the reach again", which is true
    only under `service_reach: q8`.
  - Under `service_reach_broad` (a robustness spec), or a bill text with no reach table, no reach factor multiplies the row. There
    it still carries reach and compliance together (the old "below 1: enforcement on foreign engineers abroad").
  - ALLIES.md l.178 and verify_2 (l.194: "The redefined meaning needs a new row") both asked for a new row. CHANGES says a new row
    "would carry the same range in the same place". It would not be the same place: the new row would be read only under q8.
  - No value changes, so no number moves. The issue is a row whose definition is wrong in one spec.
- **Fix:**
  - Add to the note: "under service_reach broad (no reach factor) it carries the reach as well, as before v3".
  - Or add the handoff's row `scenario.service_compliance.imposed`, read only under q8, as ALLIES.md proposed.

## M4. `service_denial.aligned` is a judgement but is labelled a transformation; the handoff clause is used without a proposal row

- **Where:**
  - derivation `:742` (`transformation`, `widen_only_union`, `evidence_ids` B17-040-g1, `args.handoff` 0|0.25|1);
  - `parameter_grades.csv:956` (method `transformation`, grade C).
- **Evidence:**
  - `widen_only_union`'s docstring: the handoff's values come from "its proposal row (the first evidence id)", or from
    `args.handoff` "where the census-correction rule recomputed them".
  - Here neither holds. There is no row in `evidence/tables/proposals.csv`, and the first evidence id (B17-040-g1, 0|0|0.5) is not
    the handoff's 0|0.25|1. The 0.25 is the MODELER's and ALLIES.md's judgement, typed into `args`.
  - The grade C is inherited from B17-040-g1 through the "computed" branch, and the method column tells the range audit the value
    is computed from evidence.
  - Applying the phase-8 handoff clause to a v3 research note is a reasonable reading (verify_2 l.195 recommends it), and the
    reason says honestly that the move is a judgement. The label and the plumbing are what is off.
  - The result is the same either way (union = 0|0.25|1). `handoff_range check` ignores the row (no proposal), so no checker
    catches the mismatch.
- **Fix (either):**
  - Make it `judgement` with 0|0.25|1 and a reason naming the handoff clause. The grade is still C, through B17-040-g1 as informing
    evidence.
  - Or, in stage B, ingest ALLIES' proposal as a claims row (AL-PROP-…, its values 0|0.25|1) and make it the first evidence id, so
    `widen_only_union` reads the handoff as designed.

## M5. Stage B's runs must use the uncommitted tree, not a fresh worktree

- **Where:** `CHANGES.md:166` ("cwd = the worktree"); `git status`.
- **Evidence:**
  - None of the v3 changes are committed.
  - `params/hillclimb_v3.csv`, `tests/test_v3_{runoff,derisk,allies}.py` and this folder are untracked, and the model, config and
    table edits are unstaged.
  - A worktree made from HEAD (3c226d3a) has none of them. `gaprun.py` would then run the v2 model and silently produce v2 numbers
    under v3 names.
  - The checks in items `v3_ndaa_rasa_none` and `v3_s4281_none` would pass, and so would hide this.
- **Fix:**
  - Stage B commits the v3 changes (with Quinn's go-ahead on git), then makes the worktree.
  - Or it runs in the main tree.
  - Either way, it checks for `params/hillclimb_v3.csv` and `rented_runoff: mixed` in the worktree's `configs/toy.yaml` before the
    first run.

## M6. The sources must be ingested before the canonical run, or the run carries grades and reasons that point at markdown

- **Where:**
  - every new derivation's reason ("not yet ingested: stage B ingests them");
  - CHANGES sec. 4, step 2.
- **Evidence:**
  - CHANGES orders the steps correctly: ingest (2) before `make check` (3) and `make reproduce` (4).
  - The parameter-table version hashes only `params*` files (`generate.py`, `version = ...startswith("params")`). Adding evidence
    ids later would therefore not change the version, but would change `parameter_grades.csv` and the downstream register.
  - If steps 2 and 4 are swapped under time pressure, the canonical run's grade-dependent outputs (range audit, gap list, model
    card) would be built on H2's grades.
- **Fix:**
  - Keep the order.
  - After the ingest, re-run `generate --write` and confirm that `parameter_grades.csv` changes only where expected (the 7 rows of
    H2 keep C; `service_denial.aligned` reads its AL ids).

---

## L1. `west.gallium.stock_months.derisk` central is 4, but the note's arithmetic gives 4.2

- **Where:** `parameter_rows.csv:1326`, derivation `:1326`; `US_EXPOSURE.md` l.272.
- **Evidence:**
  - The base is 1.5|2.2|6, and the note says "the increment here is +0|+2|+6 months". That gives 1.5|4.2|12; the row is 1.5|4|12.
  - The other four stock twins add up exactly (1|2.5|12 + 0|1|3 = 1|3.5|15, and so on).
- **Fix:** set the central to 4.2, or say "+1.8" (1% of Vault is about 1.8 months, as the note itself says).

## L2. Evidence ids that do not inform the quantity

- **Where:**
  - `nonfab.rented.runoff_now` (`:1317`): RRASA-024 is attached but not named in the reason.
  - `nonfab.rented.contract_term_q` (`:1321`): the grade C comes from RRASA-025/026, and neither states a term. The reason says so
    for 026. The 5-year Tencent-Oracle term is RS-05 (C, unconfirmed), not RRASA-025.
  - `nonfab.rented.wind_q` (`:1320`): RRASA-009 is S. 3519's sunset/report clause ("no rulemaking deadline"). The headline vehicle
    is SA 6211, whose "no deadline" is RRASA-013. A compliance date is also not a rulemaking deadline.
- **Fix:**
  - Name RRASA-024 in the reason or drop it.
  - After the ingest, move the term evidence to RS-01/RS-03/RS-20 (A/B) and RS-05/RS-07 (C).
  - Add RRASA-013 to `wind_q`.

## L3. `contract_term_q` central uses CoreWeave's older average

- **Where:** `parameter_rows.csv:1321`.
- **Evidence:**
  - The note says "CoreWeave weighted average about 4 years in 2024 rising to about 5 at end-2025 (RS-01, RS-03)". RS-01 (10-K, A)
    gives about 5 years at end-2025.
  - A central of 4 years is defensible: the Chinese market is "mostly 3-5 years" (RS-07, C), and cohorts entered from 2024. But
    the reason should say why the older figure was chosen. A shorter term runs the grandfathered pool off faster, which is the
    less conservative direction for the US side of the gap.
- **Fix:** add one clause of reason, e.g. "4, not 5: Chinese-market terms (RS-07) and pre-2025 cohorts".

## L4. The two D-HC titles lack the date, and D-HC-62 does not mention the grade changes

- **Where:** `DECISIONS.md:938`, `:958`.
- **Evidence:**
  - D-HC-60 and D-HC-61 carry a date in the title; D-HC-62 and D-HC-63 do not.
  - D-HC-62 says the `eff.*` rows are "held" and does not say that their grade went from none to C (H2).
- **Fix:** add "(2026-11-04)" to both titles, and one clause on the grades to D-HC-62.

## L5. Brief item 3 is answered "the same range", which is not what Quinn asked for

- **Where:** CHANGES sec. 1, change 2; D-HC-62; BRIEF.md ("Give them their own sourced ranges").
- **Evidence:**
  - The sourced finding is that the evidence does not separate the routes on tools and parts. That is honest, and it is the range
    rule's answer.
  - But it means that the brief's goal ("so that the model could say whether the route matters") is met outside the model: through
    `reach.cb.*`, timing and the costs of forcing.
  - Handoff proposal 5, compliance below 1 on C-B servicing in the headline family, is the one change that would let the model
    show a route effect. It is parked.
- **Fix:**
  - Put both points to Quinn explicitly in the stage-B summary.
  - The article's allies section should say "the record does not separate the routes on tools and parts", not imply that the
    model tested it.

## L6. The run-off share table is a unit-test output, not a database number

- **Where:** CHANGES sec. 1 table; D-HC-61 ("What it does at the centrals").
- **Evidence:** CONVENTIONS rule 3 says quoted numbers come from registered runs. These come from `tests/test_v3_runoff.py` at the
  centrals.
- **Fix:** no edit needed in the D-HC, where this is the usual practice. Writers must not quote them; fig 07 must use the stage-B
  `v3_ndaa_rasa_*` items.

## L7. Downstream counts the article already cites will move

- **Where:** commit 3c226d3a ("40 of 1,040 grade A/B from variance_share.csv").
- **Evidence:**
  - Five new drawn China rows are read under the default: `runoff_now`, `gf_prob`, `gf_u`, `wind_q` and `contract_term_q`.
  - The seven twins are unread under the default.
  - The `eff.*` grades change (H2).
  - So the drawn-row count and the grade tallies in `variance_share.csv` will change on rebuild.
- **Fix:** re-read the "N of M grade A/B" sentence from the new run's table.

## L8. Two test runs exceeded the ~1 GB process guidance

- **Where:** CHANGES sec. 5 (2.2 GB and 1.5 GB at `-n 2`).
- **Evidence:** the MODELER disclosed it. Both peaks came from the test modules that build the evidence tables, run while Quinn
  was using the machine.
- **Fix:**
  - In later light stages, run those modules with `-n 1`, or leave them to stage B.

---

## Checked and found in order

- **Range rule (rule 2):**
  - `eff.aligned`, `eff.imposed` and `service_denial.imposed` are held, each with "Before: ... (unchanged)".
  - `service_denial.aligned` keeps its range (0..1); only its PERT mode moves, under the handoff clause, logged "Before: 0|0.5|1".
  - The new rows say "no before-range".
  - The stock twins only widen relative to their rows.
  - The nd_magnet soften twin keeps both ends.
- **Both tables:** all 12 new rows are in `parameter_rows.csv` and `derivations.csv`, block `hillclimb_v3`, file
  `params/hillclimb_v3.csv`. Every derivation evaluates, and every cited evidence id exists in `evidence.csv`.
- **Cited ids against what they claim:**
  - in the evidence table: RRASA-004/009/011/013/020/024/025/026, B11-035/036 (0.05 at two years, 0.3 at four), B17-040-g1
    (0|0|0.5, C);
  - in the v3 source files: RS-01..RS-20, AL-US-03..08, AL-NL-06..18, AL-JP-04/10 and F40-F50 all exist with the grades the notes
    state.
  - The figures checked against their sources: CoreWeave over 98% (RS-02); 1-182 days (RS-11); 122 days, one year (RS-15); 31 days,
    5.5 months (RS-16); 30 days, one year (RS-17); "without regard to ... contract requirement" (RS-19).
- **Arithmetic re-done:**
  - Vault: 1% = $100m / $0.65bn a year = 1.85 months.
  - nd_magnet and gallium soften twins: see H3.
  - Stock twins: L1 is the only slip.
- **Grades:** runoff_now C, contract_term C, gf_prob D, wind_q D and gf_u none match D-HC-61. `gf_u` matches `EVENT_DRAW` and is
  drawn uniform, like `rule_u`.
- **Rule 4 flags:**
  - `rented_runoff`: default mixed; `none` is the rule before, and also what a config without the key gets, so the backtest configs
    are unchanged.
  - `rented_wind_shape` and `west_derisk` (default none) are behind flags, with the named variants `rented_runoff_none`,
    `_grandfather`, `_wind`, `rented_wind_cliff`, `_late_ramp`, `west_derisk_invest`, `_stock` and `west_derisk`.
  - `sides.py`: `rented_runoff` and `rented_wind_shape` are CHINA_ONLY; `west_derisk` is WEST_ONLY.
- **unread_rows:** the runoff rows are unread under `none`, and per branch under `grandfather` and `wind`; the twins are unread
  under `none`, and their base rows are unread when the twins replace them.
- **Phase-8b chain:**
  - every earlier chain variant and `pre_hc49` carry `rented_runoff: none`;
  - HBC's step moves to `chain8b_hbc`;
  - two new steps are listed in `phase8b_changes.yaml`;
  - the twin rows ride the last step, unread.
- **`tied_rows`:** the twins are added under every setting; `sample` skips tied rows not in the table, so older run tables (R2
  forecasts' `params_used.csv`) still sample.
- **The three bill scenarios:** `ndaa_text_measures` added; `items_v3.json` has no `vehicle_sa6691`.
- **evidence/parquet:** the modified parquet files predate this work (2026-11-03 19:57), so they are not the MODELER's.
