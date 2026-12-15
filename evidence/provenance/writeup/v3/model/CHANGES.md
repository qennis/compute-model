# v3 model changes (MODELER, stage A, 2026-11-04)

Quinn approved three model changes in `docs/writeup/v3/BRIEF.md`: "yes on all model changes and research". They are logged as
D-HC-61, D-HC-62 and D-HC-63 in `docs/hillclimb/DECISIONS.md`.

Stage A rules applied: no model run, no ensemble, no `make check`, no `make reproduce`, no full test suite. Named test files ran with
`-n 2`. Git was not touched. Nothing outside the MODELER's scope was edited (model/, params/, configs/, tests/, evidence/tables/,
DECISIONS.md, and this folder). Items stage B must do outside that scope are listed in section 5.

## 1. What changed, and why

### Change 1: covered rental contracts run off (D-HC-61; `docs/writeup/v3/rental/RENTAL.md`)

**Problem.** A remote-access rule removed its reach of the whole leased pool in the quarter it took effect. That applied to the
drawn rule in both arms and to RASA as a measure in the bill's arm. It produced fig 07's jump.

**New rule.** `model.rented_runoff: mixed` is the new default.
- New leases are still barred at once.
- `nonfab.rented.runoff_now` of the covered pre-rule pool (on-demand and short reservations) leaves at the rule's step.
- The rest is either grandfathered or wound down:
  - **Grandfathered** (branch G): each cohort leaves when its age in the pool reaches `contract_term_q`.
  - **Wound down** (branch W): it leaves over `wind_q` quarters, on `model.rented_wind_shape`.
  - Which branch applies is drawn: G where `runoff_gf_u < runoff_gf_prob`.
- The run-off is applied as a weight on each cohort of the leased pool when the pool is read. Each rule runs on its own clock:
  - The measure and the drawn rule are nested: the smaller reach sits inside the larger.
  - The bill's own CHIPS lever on rented compute (S. 4281's `nonfab.rented.reach`, central 0.05) also runs off, multiplying what the
    rule leaves. Without that, the same instant jump would remain at a small scale. `rented_runoff_none` restores both.
- The pool itself, its retirement and the operators' drain (`rented_termination`) are unchanged, so nothing is counted twice.

**Variants.** These keep the old rule and expose the conditions (CONVENTIONS.md rule 4):
- `rented_runoff_none` is the rule before. It matches the old rule bit for bit, and it is also what a config without the key gets.
- `rented_runoff_grandfather` and `rented_runoff_wind` are the two branches as named conditions.
- `rented_wind_cliff` and `rented_wind_late_ramp` change the shape of the wind-down.

**What it does at the centrals.** These are from a unit test, not an ensemble. The case is the headline (NDAA as written + RASA, AI
work first) with no drawn rule. The figure is the scenario's rented compute as a share of the baseline's, counted from RASA's effect:

| quarter after RASA's effect | 0 | 1 | 2 | 4 | 8 | 12 | 16 |
|---|---|---|---|---|---|---|---|
| rule before (`none`) | 0.50 | 0.50 | 0.50 | 0.50 | 0.50 | 0.50 | 0.50 |
| wound down (`wind`, 4-month window, linear; after review_1 F1, each quarter's mean) | 0.79 | 0.52 | 0.50 | 0.50 | 0.50 | 0.50 | 0.50 |
| grandfathered (`grandfather`, 4-year term) | 0.94 | 0.88 | 0.83 | 0.75 | 0.65 | 0.57 | 0.50 |

(Unit-test outputs at the centrals, not registered-run numbers: writers must not quote them; fig 07 uses the stage-B `v3_ndaa_rasa_*` items. Before review_1 F1 the wind row read 0.96, 0.60.)

**Honest limit: the jump can still happen.** The task asked that the delay can no longer jump by more than the time elapsed from this
mechanism. That cannot be guaranteed, for two reasons:
- In branch W the covered pool still goes within one to two quarters. The sourced window runs from 30 days to a year (RS-15, RS-16,
  RS-17), and at the central 4 months most of the cut lands in the second quarter.
- The delay rises faster than time whenever China's compute falls. Any cut-off faster than China's growth does that.

What the fix does do: the speed of the cut is now a drawn, sourced window with named conditions, and the ensemble mixes in branch G
(30% at the central). The fig 07 caption must say that the speed depends on transition terms BIS has not written. A cap tied to
China's growth would be an unsourced device, so I did not add one.

### Change 2: the four phase-2 route rows under the range rule (D-HC-62; `docs/writeup/v3/allies/ALLIES.md`)

The verified research finds that on tools and parts the evidence does not separate the two routes (the ally's own law, or the US
imposing on its items). The range rule therefore allows no split:

| row | before | after | how |
|---|---|---|---|
| `scenario.eff.aligned` | 0.2/0.7/1 | 0.2/0.7/1 | held; its own sourced note and reason |
| `scenario.eff.imposed` | 0.2/0.7/1 | 0.2/0.7/1 | held; its own sourced note and reason |
| `scenario.service_denial.aligned` | 0/0.5/1 | **0/0.25/1** | judgement under the handoff clause (`widen_only_union`, range unchanged, PERT mode 0.25) |
| `scenario.service_denial.imposed` | 0.2/0.8/1 | 0.2/0.8/1 | held; re-defined as compliance with the reached share |

- The re-definition of `scenario.service_denial.imposed` removes the double count with `reach.cb.*` under `service_reach q8`.
- The handoff's proposed new row `scenario.service_compliance.imposed` is not added. It would carry the same range in the same place,
  so it would be a renamed draw with no change of value.
- Each note carries its before-range.

**No headline number moves.** These rows are read only in the phase-2 `S4281` variant and in `M-JPimposed` and
`M-NLimposed(-p2)`.

Not done: handoff proposal 5, which sets compliance below 1 for C-B-route servicing in the headline family. It is a new structural
sensitivity outside the three approved changes, and it is left for Quinn.

### Change 3: the `west_derisk` condition (D-HC-63; `docs/writeup/v3/us_exposure/US_EXPOSURE.md` sec. 5)

**The flag.** `model.west_derisk` takes none (the default, unchanged), invest, stock or both. The matching variants are
`west_derisk_invest`, `west_derisk_stock` and `west_derisk`. They are conditions, not robustness specs, and are never averaged with
the default.

**How it works.** `core.derisk_rows` reads seven new `.derisk` twin rows in place of their rows. It is called in west.simulate and
bwest.simulate, after `subtier_rows`:
- under invest: the magnet and gallium recovery limits;
- under stock: the stock months for the magnets, gallium, germanium and tungsten.

Each twin is drawn comonotonic with its row (`core.tied_rows`). No other row's draws change. No `retal.*` row changes.

**West-only.** The setting is on `sides.WEST_ONLY`, so the China blocks are shared across these variants.

## 2. Every file changed

| file | what |
|---|---|
| `model/china.py` | `runoff_mode`, `runoff_table`, `runoff_access`, `runoff_weights`, `runoff_classes`, `_runoff_read`, `runoff_lever`; the setup and loop wiring in `simulate` (`rent_lever`, `ro`, `pre_b`/`pre_a` under retire_mode constant). |
| `model/bchina.py` | The same on batches: imports, `_runoff_read_b`, the lever window per draw (`ro_ms`), the loop read, the pre-rule parts, and the kernel's arguments. |
| `model/bchina_jit.py` | `_ro_acc`, `_ro_w`, `_ro_read` (njit); new `run_loop` arguments; the read, drain and retirement of the pre-rule parts. Bit for bit with the numpy path. |
| `model/core.py` | `DERISK_ROWS`, `derisk_set`, `derisk_rows`; `tied_rows` ties the twins; `unread_rows` rules for the five run-off rows and the twins. |
| `model/west.py`, `model/bwest.py` | Call `derisk_rows`. |
| `model/sides.py` | `west_derisk` added to WEST_ONLY; `rented_runoff` and `rented_wind_shape` added to CHINA_ONLY. |
| `configs/toy.yaml` | Model flags `rented_runoff: mixed`, `rented_wind_shape: linear`, `west_derisk: none` (commented). Variants `rented_runoff_none/_grandfather/_wind`, `rented_wind_cliff/_late_ramp`, `west_derisk_invest/_stock`, `west_derisk`, and `ndaa_text_measures` (the brief's scenario 2, previously built only in memory in v2). Every earlier phase-8b chain variant (and `pre_hc49`) carries `rented_runoff: none`. New `chain8b_hbc`. Two chain steps: `v3 allies values`, `v3 rented runoff`. |
| `configs/phase8b_changes.yaml` | The change lists: `v3 allies values`, `v3 rented runoff` (five rows), `v3 west derisk rows` (seven twins). |
| `evidence/tables/parameter_rows.csv`, `derivations.csv` | Twelve new rows (block `hillclimb_v3`): five rental and seven derisk. Notes and derivations for the four ally rows. |
| `params/hillclimb_v3.csv` (new), `params/scenario.csv`, `evidence/tables/parameter_grades.csv` | Regenerated by `pipeline.derivations.generate --write`. `--check` passes. |
| `tests/test_v3_runoff.py`, `test_v3_derisk.py`, `test_v3_allies.py` (new) | Tests for the three changes. |
| `tests/test_phase7_q4q6.py` | Two tests pinned to `rented_runoff none` where they test the step or compare retirement rules. A check added that the default's run-off lies between the step and no rule. |
| `tests/test_phase8b_chain.py`, `test_hbc.py`, `test_fx16.py`, `test_fx13.py`, `test_rfp.py`, `test_mem_value.py`, `test_hip.py`, `test_near_split.py`, `test_front_end_split.py`, `test_drift_combine.py` | Chain tail indices moved by the two new steps. The old-rule dicts carry `rented_runoff: none`. |
| `docs/hillclimb/DECISIONS.md` | D-HC-61, D-HC-62, D-HC-63. |
| `docs/writeup/v3/model/items_v3.json` | The stage-B gap items (section 4). |

## 3. Tests run (all with `/Users/q/Projects/MATCH/.venv-uv/bin/python -m pytest -q -n 2 ...`)

All of these pass.

| command (files) | result |
|---|---|
| `tests/test_v3_runoff.py` | 15 passed |
| `tests/test_v3_derisk.py tests/test_obc.py tests/test_batch_sharing.py tests/test_reads.py` | 36 passed |
| `tests/test_v3_allies.py tests/test_phase8_ev.py tests/test_evidence.py tests/test_apply_rederive.py tests/test_phase8b_svc.py` | 77 passed, 1 skipped (peak RSS 2.2 GB) |
| `tests/test_measures.py tests/test_phase7_q4q6.py tests/test_fx16.py tests/test_hbc.py tests/test_fx13.py tests/test_batch_sharing.py` | 67 passed (after the test updates above) |
| `tests/test_batch_china.py tests/test_measures.py tests/test_demand_response.py tests/test_compliant.py` | 87 passed, 551 skipped (peak RSS 1.5 GB) |
| `tests/test_rfp.py tests/test_mem_value.py tests/test_hip.py tests/test_near_split.py tests/test_front_end_split.py tests/test_drift_combine.py tests/test_model.py::test_phase7_chain_starts_from_the_canonical_run -m "not slow"` | 57 passed, 1 skipped |
| final: the three v3 files + `test_phase8b_chain.py` and the nine chain-tail files, `-m "not slow"` | 121 passed |

Also run:
- `python -m pipeline.derivations.generate --check`: exit 0.
- `python -m pipeline.plan check`: 0 problems.
- `ruff check model` and the edited tests: clean.
- `mypy model`: no issues.

Not run:
- the full suite;
- `make check`;
- the slow chain reproduction (`test_the_first_step_reproduces_phase_8s_canonical_run`);
- `pipeline.runs.replicate --check`;
- `pipeline.validation.forecasts --check`.

## 4. What stage B must run

Run these in order, with the machine quiet. Heavy jobs go one at a time.

1. **Analysis-plan bookkeeping.** `analysis_plan/`, `validation/robustness/spec_classes.csv` and `pipeline/reports/decision_brief.py`
   are outside my stage-A scope.
   - Add three deviations to `analysis_plan/deviations.yaml` (drafts below). If the plan file is unchanged, `new_plan_sha256` stays at
     `6018341297016b35a8c8d242920d6a5f6ff8626adb97cd9ef762af718bab1272`.
   - Decide whether `rented_runoff_none` joins the robustness spec set; the HBC pattern says it does. If it does, add it to both
     `analysis_plan.yaml robustness_rule.specs` and `configs/toy.yaml phase6.specs`, record the new SHA, add
     `rented_runoff_none,superseded on judgement,D281` to `spec_classes.csv`, and add a `BESIDE_SPECS` entry ("the rule before v3's
     rented run-off").
   - `rented_runoff_grandfather` and `rented_runoff_wind` are conditions, not robustness specs. So are the `west_derisk_*` variants.
2. **Ingest the research sources** with `python -m pipeline.evidence.ingest <claims.csv> --collection <V3R|V3A|V3U> ...`:
   - `docs/writeup/v3/rental/rental_sources.csv` (RS-*);
   - `docs/writeup/v3/allies/allies_sources.csv` (AL-*);
   - `docs/writeup/v3/us_exposure/us_exposure.csv` (F*).

   Then add the new ids to the twelve new derivations and the four ally rows (their reasons name the ids), and run
   `python -m pipeline.derivations.generate --write`. Today these rows cite only ids already in the table (RRASA-*, B11-035/036,
   B17-040-g1) and name the rest in text.
3. **`make check`** at CORES=4. Expected:
   - `replicate` may differ from its snapshot if any of its 40 draws has the drawn rule. Its headline is S. 4281, where the run-off
     reaches the drawn rule and the CHIPS rented lever. After logging the deviation, run `python -m pipeline.runs.replicate --update`.
   - Check `forecasts --check` the same way.
   - The canonical-run hashes are unchanged: no run was written.
4. **`make reproduce`** (about 18-20 min at CORES=4 MEM_MB=10000) builds the new canonical run. The phase-8b chain gains two steps.
5. **The article's gap runs** (v2's runner, unchanged), cwd = the worktree:
   `MATCH_WORKERS=4 python docs/writeup/v2/runs/gaps/gaprun.py docs/writeup/v3/model/gaps docs/writeup/v3/model/items_v3.json`.
   The items:
   - the three bills under the new default: `v3_s4281`, `v3_ndaa_text`, `v3_ndaa_rasa` (the headline);
   - the run-off's two named conditions on the headline, `v3_ndaa_rasa_wind` and `v3_ndaa_rasa_grandfather`, for fig 07: two quarterly
     lines with light 25-75% bands;
   - checks: `v3_ndaa_rasa_none` must equal v2's `gap2_ndaa_all_measures` draw for draw, and `v3_s4281_none` v2's `gap2_default`, to
     float32. Adding rows changes no other row's draws (one stream per row);
   - `v3_ndaa_rasa_wind_cliff`;
   - the `west_derisk` conditions: the headline under TC and TCf, and S. 4281 M-mix under R4, each with stock, invest and both;
     `v3_s4281_r4` is their pair.

**Outputs that will change under the new default:**
- every scenario where RASA is a measure: the headline `ndaa_all_measures`, `measures_all`, `rasa_bill` and `rasa_enacted`. Years 0-2
  move most;
- every scenario in the draws where the drawn rule is on (`rule_prob` 0.03/0.1/0.35, so roughly one draw in ten), including S. 4281
  and the NDAA text;
- the S. 4281 CHIPS lever's rented cut (small);
- the phase-2 `S4281` variant and `M-NLimposed-p2` through `service_denial.aligned`;
- everything downstream of those numbers: variance-share, VOI and EVPPI tables (five new drawn China rows), the decision brief, the
  model card, v2's NUMBERS.md rows for the RASA specs, and figs 03, 04, 06, 07 and 09.

**Outputs that will not change:** the West block under the default (`west_derisk: none`) and the canonical run's tracked files.

**Draft deviations (for stage B to paste; ids after D280):**
- **D281.** `rented_runoff mixed` (default): covered leased pool runs off after a remote-access rule (D-HC-61). Variant
  `rented_runoff_none` is the rule before, identical bit for bit. Grandfather and wind are named conditions. Results seen first: no.
  The rule is the lead's on Quinn's approval (BRIEF.md change 1), set before any run.
- **D282.** Values only: `scenario.service_denial.aligned` 0/0.5/1 to 0/0.25/1, a handoff-clause judgement (D-HC-62). It is not
  structural, so it is a derivation entry, not a deviation, unless stage B prefers one.
- **D283.** `west_derisk` none (default, unchanged), with conditions invest, stock and both (D-HC-63). It is a new variant, not a
  default change.

## 5. Open items

- **The jump in fig 07 is spread, not removed.** In branch W the covered pool still goes within one to two quarters. Say so in the
  caption (section 1).
- **Sources not yet ingested.** The rental, allies and exposure sources are cited by id in text only (section 4, step 2).
- **Deviations and robustness-set membership.** Both are stage B's, outside my scope (section 4, step 1).
- **Handoff proposal 5 (allies) is not done.** It would set C-B servicing compliance below 1 in the headline family. That is a new
  structural sensitivity for Quinn.
- **Not added: a lower `fold.prob` under `west_derisk`.** No source gives its size; Quinn's call.
- **Exposure findings passed on, not acted on** (D-HC-63):
  - the `sub_end_yr` rows are placeholders;
  - `retal.R2.depth`'s note does not match its row;
  - `dy_magnet.sub_cover` may be generous.
- **Two test runs went over the 1 GB guidance.** The evidence-table tests peaked at 2.2 GB and the batch tests at 1.5 GB (both with
  `-n 2`).

## Review (review_1.md, review_2.md; MODELER, stage A, 2026-11-04)

Every finding below is marked **fixed** or **not taken**, with the reason. No model run, no ensemble, no `make check`; git untouched.
After the edits: `python -m pipeline.derivations.generate --write`, then `--check` (exit 0; 1,327 derivations reproduce; parameter-table
version `08597460b5c3`); `python -m pipeline.plan check` (0 problems); `ruff check model tests` (clean); `mypy model` (no issues).

### review_1 (correctness)

- **F1 (medium), wind-down read at the quarter's start: fixed.** `china.runoff_table` (`model/china.py`) now sets branch W's `A[tau]`
  to the shape's mean over the step `[tau dt, (tau + 1) dt)`, from closed-form integrals (linear, cliff, late_ramp; elementwise ops
  and squares only, so the scalar, numpy and kernel paths still read one table: the kernel takes `A` as an argument). A window shorter
  than a quarter now reads as part of a quarter and tends to the step as `wind_q -> 0`. At the centrals (unit test, not a run) the
  headline's wind row is 0.79, 0.52, 0.50 (was 0.96, 0.60, 0.50); cliff 0.96, 0.63; late_ramp 0.92, 0.53. Branch G's geometric
  fallback (retire_mode constant) is unchanged: at a 4-year term the point read is a small effect, and averaging it would move its
  sourced mean remaining term of 0.55 x term. Table in sec. 1, D-HC-61 and the test's comment updated.
- **F2 (low), the "rule before" test never ran the old rule: fixed.** `test_none_and_no_key_are_the_rule_before` now also pins the
  headline's `rented` series under `none` (baseline and scenario, quarters 3, 4, 5, 6, 12, rtol 1e-12), taken from the working tree,
  which review_1 found equal to HEAD's model on `none` in 192 arrays. The test says to re-take them if a sourced row's value moves.
- **F3 (low), batch and kernel tests ran only the nested lever: fixed.** Both tests are parametrised over the four bills
  (`ndaa_all_measures`, `default` = S. 4281 with its own non-nested CHIPS lever, `ndaa_text_measures`, `rasa_enacted`) x the three
  retire modes. 33 tests in the file, all pass.
- **F4 (low), `west_derisk` scale and the screen edge: not taken as a code change.** The scale is what the sourced twins give; it is
  now stated in D-HC-63 (about +0.1% of the West's compute under TC, +0.4% under R4, at test scale) so the article describes the
  condition as barely moving the West. The screen edge (`core.screened` would hold a twin and its unread row at centrals) is harmless
  because no screen is planned on a de-risking condition; noted in D-HC-63 for whoever runs one. The optional assert in
  `runoff_lever` (one-level window) is also not added: review_1 found every phase-6 spec satisfies it, and an assert that fires inside
  stage B's canonical run would cost a rebuild; a future relief or ramp on the rented lever must revisit `runoff_lever` (its docstring
  already says the window is one interval).

### review_2 (conventions and evidence)

- **H1, gallium soften twin's high cut 60 -> 28: fixed.** `west.gallium.soften_full_q.derisk` is now 8|17|60 (high held at the
  default's 60: an investment that fails returns the default's range, as for the nd_magnet twin). Note, reason, D-HC-63 and
  `tests/test_v3_derisk.py` updated. review_1 F4's 64-draw scale figures were taken with the old high; the high only matters in the
  failing draws, so they move little, and stage B's items will give the real numbers.
- **H2, seven grades lifted to C on markdown-only sources: fixed.** The notes of `scenario.eff.aligned`, `scenario.eff.imposed` and
  the five `*.stock_months.derisk` twins no longer state "Grade C"; they say the row is not graded C until stage B ingests the
  sources (AL-US-03..06, AL-NL-15; F48). `parameter_grades.csv` now reads **none** for all seven (eff.* as before v3). D-HC-62 says
  so. **For Quinn:** `pipeline/derivations/grades.py` (`_rules`, the `if stated:` branch) lets a note lift a judgement with no
  evidence row from none to C; fixing it would regrade 5 older rows, so it is not a stage-A edit.
- **H3, soften twins cited as twice verified: fixed.** Both soften twins' reasons now say "values set after verify_2, which proposed
  the approach but checked no values; arithmetic re-checked in review_2.md H3". D-HC-63 says the same.
- **M1, D281 lacks the plan's fields: fixed in the draft (stage B pastes it).** Replace sec. 4's D281 draft with this, in D280's full
  shape (`analysis_plan/deviations.yaml`), logged as stage B's **first** act, before any `make reproduce` output is opened:
  - `id: D281`, `type: new`, `date: <stage B's date>`, `phase: hill-climb v3`, `category: model structure`,
    `flag_or_variant: model.rented_runoff (default mixed; variants rented_runoff_none, _grandfather, _wind, rented_wind_cliff,
    rented_wind_late_ramp)`, `decided_by: Quinn (BRIEF.md change 1, "yes on all model changes"); the MODELER set the rule`,
    `change:` the covered leased pool runs off after a remote-access rule (D-HC-61), the default a draw-by-draw blend of
    grandfather (about 30%) and wind (M2), `reason:` fig 07's one-quarter jump came from removing the whole covered pool at the rule's
    step; contracts and BIS's precedents give a sourced window (RENTAL.md),
    `results_seen_first: "no ensemble seen; the centrals' run-off shares from tests/test_v3_runoff.py were seen"`,
    `status_now: adopted`, `new_plan_sha256:` the SHA after `rented_runoff_none` joins the robustness set (below), or
    `6018341297016b35a8c8d242920d6a5f6ff8626adb97cd9ef762af718bab1272` if the plan is unchanged.
  - Following D279/D280: add `rented_runoff_none` to `analysis_plan.yaml robustness_rule.specs` and `configs/toy.yaml phase6.specs`
    in one edit, record the new SHA, add `rented_runoff_none,superseded on judgement,D281` to `spec_classes.csv`.
  - D282 stays a derivation entry (values only). D283 (`west_derisk`) changes no default and drops no spec: a D-HC only, or a
    `type: new` entry with all the fields if stage B prefers.
- **M2, the default blends the two named conditions: fixed in the text.** D-HC-61 now says the default is about a 30/70 blend set
  by a grade-D probability, and the blended median is never quoted alone as the years-1-2 effect. The D281 draft above says so. The
  fig 07 caption must say it too, and show `v3_ndaa_rasa_wind` and `v3_ndaa_rasa_grandfather` beside the default (both in
  `items_v3.json`). The blend itself is kept: drawing an event is the model's precedent (`rented_rule`, `fold.q_fast_u`).
- **M3, `service_denial.imposed` redefined only under q8: fixed (note).** The note now says that under `service_reach broad` (a
  robustness spec) or a text with no reach table it carries the reach as well as compliance, as before v3. The separate q8-only row
  `scenario.service_compliance.imposed` is not added: it changes no value, and adding a row in stage A would move a drawn row's set;
  left for stage B or Quinn. D-HC-62 updated (its old claim that the new row "would carry the same range in the same place" removed).
- **M4, `service_denial.aligned` labelled a transformation: fixed.** It is now `judgement` with 0|0.25|1, `evidence_ids` B17-040-g1
  (informing), the reason naming the handoff clause and that no proposals.csv row carries the values. Grade stays C. Same values.
  `tests/test_v3_allies.py` updated.
- **M5, stage B must not run from a worktree made from HEAD: taken, for stage B.** None of v3 is committed. Stage B either commits
  first (Quinn's go-ahead on git) or runs in the main tree, and before the first run checks that `params/hillclimb_v3.csv` exists and
  `configs/toy.yaml` has `rented_runoff: mixed` in the tree it runs from. This replaces sec. 4 step 5's "cwd = the worktree".
- **M6, ingest before the canonical run: taken, for stage B.** Order in sec. 4 is kept (ingest, then `make check`, then
  `make reproduce`). After the ingest and the new ids, run `generate --write` and check that `parameter_grades.csv` changes only where
  expected: the seven H2 rows go none -> C once their ids are attached; `service_denial.aligned` reads its AL ids.
- **L1, gallium stock twin central 4 vs the note's +2: fixed.** 1.5|4.2|12, as the note's increments give (the other four twins use
  the same rounded increments). Test updated.
- **L2, evidence ids that do not inform the quantity: fixed for what stage A can do.** `runoff_now`: RRASA-024 (IFP's 2027 cluster
  table, which does not measure the contract mix) dropped; grade unchanged (C, via RRASA-026). `wind_q`: RRASA-013 (SA 6211, the
  headline vehicle) added and the reason says neither text sets a compliance date or a rulemaking deadline. `contract_term_q`: the
  reason says neither RRASA id states a term; moving the term evidence to RS-01/RS-03/RS-20 and RS-05/RS-07 waits for the ingest
  (stage B).
- **L3, `contract_term_q` central 4 not 5: fixed.** Note and reason now say why (Chinese-market terms, pre-2025 cohorts) and that a
  shorter term is the less conservative direction for the US side of the gap. Value unchanged.
- **L4, D-HC titles and the grade clause: fixed.** D-HC-62 and D-HC-63 titles carry (2026-11-04); D-HC-62 has the grade clause.
- **L5, brief item 3 answered "the same range": taken, for the stage-B summary.** To put to Quinn: (a) the record does not separate
  the routes on tools and parts, so the model cannot say whether the route matters on that layer; (b) handoff proposal 5 (C-B
  servicing compliance below 1 in the headline family) is the change that would let it show a route effect, and is parked for
  Quinn. The allies section should say "the record does not separate the routes on tools and parts", not imply the model tested it.
- **L6, the run-off table is a unit-test output: taken.** Sec. 1 now says so beside the table.
- **L7, counts the article cites will move: taken, for the writers.** Five new drawn China rows are read under the default; the
  variance-share counts (the "40 of 1,040 grade A/B" sentence) and grade tallies must be re-read from stage B's run.
- **L8, test runs over 1 GB: partly taken.** The evidence-table modules ran with `-n 1` this time and still peaked at 2.3 GB (one
  process builds the tables); the batch-China modules at `-n 2` peaked at 1.5 GB, as before. Both are under the machine-load limits
  in memory but over the ~1 GB guidance; in later light stages leave these modules to stage B.

### Tests re-run after the review (all `-m "not slow"` where the file has slow tests)

| command (files) | result | peak RSS |
|---|---|---|
| `-n 2`: `test_v3_runoff.py test_v3_derisk.py test_v3_allies.py test_phase8b_chain.py` + the nine chain-tail files | 139 passed | 0.4 GB |
| `-n 2`: `test_phase7_q4q6.py test_measures.py test_obc.py test_batch_sharing.py test_reads.py test_model.py::test_phase7_chain_starts_from_the_canonical_run` | 53 passed, 1 skipped | 0.6 GB |
| `-n 2`: `test_batch_china.py test_demand_response.py test_compliant.py` | 82 passed, 551 skipped | 1.5 GB |
| `-n 1`: `test_phase8_ev.py test_evidence.py test_apply_rederive.py test_phase8b_svc.py` | 75 passed, 1 skipped | 2.3 GB |

### What changed in this pass (files)

- `model/china.py`: `runoff_table`, branch W's quarter mean (F1).
- `tests/test_v3_runoff.py` (F1-F3), `tests/test_v3_derisk.py` (H1, L1), `tests/test_v3_allies.py` (M4).
- `evidence/tables/parameter_rows.csv`, `evidence/tables/derivations.csv` (H1-H3, M3, M4, L1-L3); regenerated
  `params/hillclimb_v3.csv`, `params/scenario.csv`, `evidence/tables/parameter_grades.csv`.
- `docs/hillclimb/DECISIONS.md`: D-HC-61, D-HC-62, D-HC-63 (F1, F4, H1-H3, M2-M4, L1, L4).
- This file: sec. 1's table and this section.

## Stage B2 (MODELER, 2026-11-04, light; Quinn on the Mac)

Rules kept: one model process at a time, under nice, MATCH_WORKERS=4; targeted tests only (`-n 2`, the evidence group `-n 1`); no
make check, no make reproduce, no full suite, no p6 or robustness run; git untouched; no web fetch (below).

### 1. What stage B1 left, checked

- **Step 2 (election rows) was already applied.** `nonfab.rented.rule_enact_q.RASA` reads 0|0|4 with ELECTION.md sec. 4 M2's reason;
  the M1, M3 and M4 sentences are in the reasons of `fold.prob`, `nonfab.rented.rule_prob` and `scenario.cut_start_q`. Nothing redone.
- **`evidence/evkit/store/index.jsonl`: 27 new lines, consistent.** They are evkit captures taken 2026-11-04 18:44-18:47 UTC, before
  the ingest (stage B1's sources work). [Corrected after review_b2 L1: the diff adds 28 lines, 18:44:56Z to 19:48:47Z. The 28th, the
  KLA 10-K (`klac-20260930.htm`), was captured at 19:48:47Z, 10 minutes after the ingest wrote `evidence.csv` (19:38Z), so it was not
  taken before the ingest. No v3 claim uses it.] The hash chain verifies (2,104 captures), and every one of the 27 is intact (payload hash,
  content address, WARC record). 26 are of claim URLs. The 27th (EUR-Lex CELEX 32021R0821, HTTP 202, an empty challenge page) holds no
  quote and is used by no claim. [Corrected after review_b2 L2: it is used. Source S-20411e0ed4 resolves to it and serves AL-NL-01..04,
  the four EU-regulation quotes; `build/quote_checks.csv` marks them "not checkable". They are unchecked law text. No model row
  attaches them, so no grade rests on them.] The store is append-only, so nothing was removed; the captures are now used by the ingest (sec. 2).
- **Claims files.** `rental/rental_claims.csv` (19 rows) and `us_exposure/us_exposure_claims.csv` (44 rows) exist and dry-run
  cleanly (9 unit warnings, kept as text). `allies/allies_sources.csv` does not (free-text `verifier_status`, provenance "mixed", two
  model-output rows). Stage B1 had made a conformed copy, `model/ingest/allies_claims.csv` (38 rows, by `model/ingest/conform_allies.py`:
  verify_1/verify_2 statuses mapped, AL-M-01/02 and ten A/B rows with a URL but no quote dropped). I used it.

### 2. Ingest (step 4)

Files in `docs/writeup/v3/model/ingest/`:
- `attach_captures.py` puts a claim's evkit capture id in a `capture_id` column only where ingest's own capture check passes (intact,
  same URL, quote found by evkit's locator): 17 allies and 9 rental claims (`*_claims_cap.csv`).
- `precheck_quotes.py` ran the project's quote check on each quoted claim's text before ingest (read only).
- Dropped before ingest, with the reason (`*_ingest.csv` are the files ingested):
  - AL-NL-15, AL-JP-04, AL-US-06: the quote is not in the capture of the claim's own URL (mismatch 0.44, 0.66, 0.56; AL-NL-15's URL
    is an EDGAR index page, and its quote is not in the 2025 20-F either). AL-NL-15's case is already in the table as RS1-003.
  - RS-03, RS-17: evkit's gate refuses the quote ("elision drops a negation"). Each fragment is verbatim, but the elisions join
    passages tens of thousands of characters apart; RS-17's second fragment is about a special-measure notice, not a compliance window.
  - From stage B1's conversion: AL-JP-05..08, AL-NL-12, AL-NL-14, AL-NL-17, AL-US-03..05 (A/B with a URL and no quote) and AL-M-01/02.
- Run: `python -m pipeline.evidence.ingest <file> --collection V3A|V3R|V3U --extractor "v3 <track> agent" --verifier "v3 <track> verifier"
  --no-fetch`, dry run first. **`--no-fetch` on purpose:** `pipeline/raw/fetch_sources.py` sends a browser User-Agent, which the rules
  forbid. Claims with a capture were archived from it; the 44 V3U claims have no URL (title sources); RS-04, RS-07 and RS-09 (C, no
  quote) are registered without an archive.
- **Ingested: 96 claims** (V3A 35, V3R 17, V3U 44) and 60 new sources. Then `python -m pipeline.raw.manifest` (1,640 sources, 486 later
  captures) and `python -m pipeline.evidence.quote_check` (`build/quote_checks.csv`). Quoted v3 claims: V3A 8 exact, 14 normalised,
  1 fuzzy (AL-US-02, similarity 0.996; verify_1 found the quote exact), 4 not checkable (AL-NL-01..04: the archived EUR-Lex copy has no
  text); V3R 3 exact, 6 normalised. None fails, so none was dropped after the check.
- Not run: `pipeline.evidence.build_db` (the evidence database and parquet are a `make` target; they pick the new rows up at the next
  build).

### 3. Ids attached (step 5)

`model/ingest/attach_ids.py` (run once) set `evidence_ids` and replaced each "not yet ingested" clause with what was attached and what
was not. Only ids that inform the quantity and are evidence rows:

| row | attached |
|---|---|
| `scenario.eff.aligned` | AL-NL-08; RS1-003, RS1-004, RS1-005 (the 2050i/2100i revocation and 22-then-0 deliveries, which AL-NL-15 named) |
| `scenario.eff.imposed` | AL-US-01; RASC-025 (TSMC dies to Huawei) |
| `scenario.service_denial.aligned` | B17-040-g1 (kept), AL-NL-13, AL-NL-18, B17-031-g1 (AL-NL-14's source row; the correction, as the census rule requires) |
| `scenario.service_denial.imposed` | AL-US-08 |
| `nonfab.rented.runoff_now` | RRASA-026 (kept), RS-02, RS-08, RS-11 |
| `nonfab.rented.runoff_gf_prob` | the six RRASA ids (kept), RS-05, RS-13, RS-15, RS-16, RS-19 |
| `nonfab.rented.wind_q` | RRASA-009, RRASA-013 (kept), RS-15, RS-16 |
| `nonfab.rented.contract_term_q` | RS-01, RS-20, RS-04, RS-05, RS-07; RRASA-025/026 removed (neither states a term; review_2 L2) |
| `west.nd_magnet.soften_full_q.derisk` | B11-035, B11-036 (kept), F40-F43 |
| `west.gallium.soften_full_q.derisk` | B11-035, B11-036 (kept), F44, F45 |
| the five `*.stock_months.derisk` | F48 |

The notes of the two eff rows and the five stock twins that said "not graded C until stage B ingests ..." now say what happened.
`generate --write`, then `--check`: exit 0, 1,328 derivations reproduce (parameter-table version `e7cc934f07f3` after sec. 4).
**Grades that moved** (`evidence/tables/parameter_grades.csv` against its state before stage B2): none -> C for `scenario.eff.aligned`,
`scenario.eff.imposed` and the five stock twins (the seven review_2 H2 expected), and for `scenario.service_denial.imposed` (its reason
named AL-US-08, now attached). The new row (sec. 4) reads C. No other grade and no value moved.

### 4. Proposals 4 and 5 (D-HC-64; deviation D282)

- **Proposal 4: `model.imposed_service_row`** compliance (default) | denial (variant `imposed_service_denial`, the rule before). New
  row `scenario.service_compliance.imposed` 0.2|0.8|1 (`params/hillclimb_v3.csv`, judgement, AL-US-08), read in place of
  `scenario.service_denial.imposed` under service_reach q8 with a reach table. Drawn comonotonic with the old row, and one of the two
  is unread under each setting, so no number changes on the canonical draws.
- **Proposal 5: `model.cb_service_compliance`** full (default) | drawn (variant `cb_service_compliance`, default off, a condition).
  On an allied lever's C-B route in the headline family, the reached servicing is denied at the compliance row instead of in full, where
  servicing otherwise bites in full (ally_leak_scope part or service).
- Code: `model/reach.py` (`own_service_row`, `cb_compliance`), `model/china.py` and `model/bchina.py` (`bite`; the kernel reads the
  bites, so needs no change), `model/core.py` (`tied_rows`, `unread_rows`), `model/sides.py` (both settings China-only).
  Config: `configs/toy.yaml` (flags, two variants, the chain's last step), `configs/phase8b_changes.yaml` ("v3 service compliance row").
  Tables: `evidence/tables/parameter_rows.csv`, `derivations.csv` (new row; the old row's note). `analysis_plan/deviations.yaml`: D282
  (type new; the plan is unchanged, SHA `57194f6b…`). Stage A's draft ids D282/D283 were never logged; D282 is now this entry.
- Tests: new `tests/test_v3_compliance.py` (13): registration; default-off reads no compliance row and equals a config without the keys,
  bit for bit, on `ndaa_all_measures`, `default` and `ndaa_text_measures` under M, M-mix and M-full, per draw, in the batch path and in
  the kernel; proposal 4 equal on tied values and reading the new row when apart; the variant moves the allied layer down at the
  centrals (China's compute in the bill's arm never lower, higher within two years on the headline); batch = per draw and kernel = numpy
  under the variant. Chain pins updated in `tests/test_phase8b_chain.py` and `tests/test_v3_runoff.py`.

### 5. Checks run (step 5 of the task)

| what | result | peak RSS |
|---|---|---|
| `-n 2 -m "not slow"`: the four v3 files, `test_phase8b_chain.py` and the nine chain-tail files | 152 passed | - |
| `-n 2 -m "not slow"`: `test_phase7_q4q6.py test_measures.py test_obc.py test_batch_sharing.py test_reads.py test_model.py::test_phase7_chain_starts_from_the_canonical_run` | 48 passed, 1 skipped | 0.54 GB |
| `-n 2`: the two slow China/West sharing tests in `test_batch_sharing.py` (the settings lists changed) | 2 passed | 0.32 GB |
| `-n 2`: `test_batch_china.py test_demand_response.py test_compliant.py test_phase8b_svc.py` | 98 passed, 556 skipped | 1.03 GB |
| `-n 1`: `test_phase8_ev.py test_evidence.py test_apply_rederive.py` | 58 passed, 1 failed, then fixed | 2.29 GB |
| `-n 1`: `test_phase8_ev.py test_v3_allies.py` after the fix | 35 passed | 0.34 GB |
| `pipeline.derivations.generate --check`; `pipeline.plan check`; `ruff check model tests docs/writeup/v3/model`; `mypy model` | exit 0; 0 problems (264 deviations); clean; no issues | - |

The one failure: the census rule found `scenario.service_denial.aligned` reading B17-031, which B17-031-g1 corrects. Fixed by
attaching B17-031-g1. Memory: swap grew from 1.14 to 1.74 GB during the batch group and from 1.73 to 3.21 GB during the evidence group
(the macOS swap file grew from 2 to 4 GB); free memory stayed at 39% or more. Not run: the full suite, `make check`, the slow chain
reproduction, `replicate --check`, `forecasts --check`.

### 6. Gap runs (step 6)

`docs/writeup/v3/model/items_v3_b2.json`, 1,000 canonical draws, TC, quarters 0..30 (the controls were extended to TCf and R0 after review_b2 L5; see "Stage B2 review"), into `docs/writeup/v3/model/gaps_b2/`:
`v3b2_ndaa_rasa_cbcomp` and `v3b2_ndaa_text_cbcomp` (the variant), and the controls `v3b2_ndaa_rasa_control` and `v3b2_ndaa_text_control`.
Run with `MATCH_WORKERS=4 nice python docs/writeup/v3/stage_b/runners/gaprun.py ...`: v2's `gaprun.py` itself fails on main
(`ensemble(keep=)`; RUNNER's note), and the RUNNER's copy differs only in passing `keep` when accepted. 12 s in all; 0.42 GB.

**Control check:** `v3b2_ndaa_rasa_control` equals `model/gaps/v3_ndaa_rasa`, and `v3b2_ndaa_text_control` equals `model/gaps/v3_ndaa_text`,
draw for draw: max |diff| 0.0 over 372,000 values each.

**Results.** Months of additional compute gap, installed, under TC: median (25th-75th percentile). Headline, then the variant. From
`gaps_b2/v3b2_*_bands.csv`; the paired changes from `gaps_b2/paired_b2.csv` (`gaps_b2/paired_b2.py`).

*NDAA as written + RASA (the headline)*

| Response | year 1 | year 2 | year 4 |
|---|---|---|---|
| M-mix, headline | 3.3 (1.8-5.3) | 5.9 (3.9-8.2) | 9.2 (5.7-14.0) |
| M-mix, C-B compliance drawn | 3.2 (1.7-5.3) | 5.5 (3.6-7.6) | 7.3 (4.5-11.3) |
| M, headline | 4.5 (3.0-6.5) | 10.8 (8.7-13.1) | 21.5 (18.2-25.2) |
| M, C-B compliance drawn | 4.2 (2.7-6.3) | 9.7 (7.7-12.3) | 18.6 (15.2-22.4) |
| M-full, headline | 3.1 (1.7-5.1) | 4.7 (3.0-6.8) | 4.7 (2.8-7.3) |
| M-full, C-B compliance drawn | 3.1 (1.7-5.1) | 4.7 (3.0-6.7) | 4.5 (2.6-7.1) |

*NDAA as written*

| Response | year 1 | year 2 | year 4 |
|---|---|---|---|
| M-mix, default | 0.1 (0.0-0.3) | 0.8 (0.3-2.1) | 4.2 (1.6-8.4) |
| M-mix, C-B compliance drawn | 0.1 (0.0-0.2) | 0.6 (0.3-1.5) | 2.5 (1.1-5.5) |
| M, default | 1.2 (0.5-2.0) | 5.5 (4.3-7.1) | 15.6 (12.9-18.4) |
| M, C-B compliance drawn | 0.9 (0.3-1.7) | 4.7 (3.4-6.2) | 13.3 (10.4-15.9) |
| M-full, default | 0.1 (0.0-0.1) | 0.2 (0.1-0.5) | 0.6 (0.2-1.6) |
| M-full, C-B compliance drawn | 0.1 (0.0-0.1) | 0.2 (0.1-0.5) | 0.5 (0.1-1.3) |

**Paired, headline, M-mix** (variant minus headline, the same draw): median -0.00 at year 1, -0.06 at year 2, -1.03 at year 4. It is
lower in 99-100% of draws at each year. Under M the median paired change is -0.22, -0.79 and -2.46. A few draws rise slightly (at most
2%, under M at year 2), so the direction is "down", not "down in every draw".

**What it means.** Full compliance on C-B servicing carries little of the headline in years 1-2 (M-mix 3.3 to 3.2 at year 1, 5.9 to
5.5 at year 2). By year 4 the M-mix median falls by about a fifth (9.2 to 7.3). This is a condition beside the headline, never
averaged, and the compliance range is a judgement on two cases (Seagate, ASML). For the allies section: on servicing, the route shows
through compliance with an imposed rule as well as through reach, and mostly after year 2.

## Stage B2 review (review_b2.md; MODELER, 2026-11-04, light; Quinn on the Mac)

Rules kept: one model process at a time, under nice, MATCH_WORKERS at most 4; memory_pressure free 55-62% and swap flat (3.06 GB,
then 2.83 GB) before each step; targeted tests only; git untouched. Every finding is fixed. None is declined.

**Summary for the writers.**
- The canonical run `runs/p6-ccba0cab788e` gives current numbers. The new row changes no number, and the control items prove it (L5
  below).
- Its parameter table and grades are out of date. They have 1,300 rows and come from before the ingest (parameter-table version
  `c7c1c1d9b70a`; `evidence/tables/runs.csv`).
- Read grade counts from `evidence/tables/parameter_grades.csv`, not from the run. That file has 1,328 rows: A 19, B 41, C 672,
  D 174, none 422.
- The "40 of 1,040 grade A/B" sentence still holds. In `validation/results/variance_share.csv` (1,052 rows), A and B add to 40 under
  both the run's grades and today's (15 A, 25 B). Eight rows went from none to C (596 to 604 C). No row went to A or B.

**M1. Approval of proposals 4 and 5.** Fixed. No approval by Quinn is on record. STAGE_A_REPORT.md sec. 3 Q2 still puts proposal 5
to Quinn. The three places now say the lead took the proposals under Quinn's standing delegation to decide on evidence (the
stage-B2 task):
- `analysis_plan/deviations.yaml` D282 `reason` and `decided_by`;
- `docs/hillclimb/DECISIONS.md` D-HC-64 title;
- the new row's reason in `evidence/tables/derivations.csv`.

Proposal 5 is default off and a condition, so no headline number rests on it. Quinn can still turn it down.

**M2. The canonical run predates the ingest, the ids and the new row.** Fixed in three places:
- the summary for the writers above;
- a `notes` field in D282 (the run will be re-registered at the next rebuild);
- a bullet in D-HC-64.

The chain's last step lists "v3 service compliance row", which `runs/p6-ccba0cab788e/chain6.csv` never ran. `make check`
(`replicate --check`, the runs register) will show the tree ahead of the run until the rebuild. A script that replays today's code
on the run's `draw_parameters.parquet` for a phase-2 imposed scenario needs the new row added first (draw it tied to
`scenario.service_denial.imposed`).

**L1.** Fixed in sec. 1. The diff adds 28 lines, not 27. The KLA 10-K was captured 10 minutes after the ingest.

**L2.** Fixed in sec. 1. The empty EUR-Lex capture serves AL-NL-01..04. Those four quotes are unchecked law text, and no model row
attaches them.

**L3.** Fixed in four places. Each one now says the id is not an evidence row:
- `nonfab.rented.contract_term_q`, reason and note: RS-10 (in `rental_sources.csv`, no claim) and RS-03 (not ingested);
- `scenario.service_denial.aligned`, reason and note: AL-NL-14 (not ingested; B17-031-g1 carries the figure) and AL-JP-04 (quote not
  in the capture).

The notes are in `evidence/tables/parameter_rows.csv` and the reasons in `derivations.csv`. Then `pipeline.derivations.generate
--write` and `--check`: exit 0, 1,328 reproduce. The parameter-table version is now `6c7cd3c456a9` (the notes changed; it was
`e7cc934f07f3`). `parameter_grades.csv` is unchanged byte for byte, and no value moved.

**L4.** Fixed. D-HC-64 now reads "higher in at most 2% (1.7%, M at year 2)" (`gaps_b2/paired_b2.csv`: ndaa_rasa and ndaa_text, M,
q8, share_higher 0.017).

**L5. Control extended to all seven pairs.** New items in `docs/writeup/v3/model/items_v3_b2_ctl.json`:
- `v3b2_ndaa_rasa_control_tcf_r0` and `v3b2_ndaa_text_control_tcf_r0`;
- 1,000 draws, pairs M-fold, M-mix-fold and M-full-fold under TCf, and M under R0;
- run with the RUNNER's `gaprun.py` into `gaps_b2/`: 3.6 s and 2.2 s, 0.33 and 0.40 GB.

Together with the TC controls, they equal `model/gaps/v3_ndaa_rasa` and `v3_ndaa_text` draw for draw. That is 868,000 of 868,000
values per bill, none unmatched, no NaN, max |diff| 0.0. These runs used the tree after the L6 edit, so they also check L6.

**L6.** Fixed. `model/core.py` imports `reach as svc_reach` (reach imports only `cert`, so there is no cycle). `unread_rows` now
tests `bill_text in svc_reach.TEXTS`.

Re-run:
- `tests/test_v3_compliance.py -n 2`: 13 passed, 0.28 GB;
- `test_qv.py test_phase8b_report.py test_v3_allies.py test_v3_runoff.py -k "unread or v3 or compliance or runoff or allies" -n 2`:
  36 passed;
- after the table edits, `test_phase8_ev.py test_v3_allies.py test_v3_runoff.py test_v3_compliance.py -n 1 -m "not slow"`: 81
  passed, 0.43 GB;
- `ruff` and `mypy model/core.py`: clean;
- `pipeline.plan check`: sha256 `57194f6b53495a16`, 264 deviations, 0 problems.

**L7.** Noted. The full evidence test group (`test_evidence.py`, `test_apply_rederive.py`) was not run in this pass, and it will not
run in light mode again. It waits for a heavy window. Swap stayed flat in this pass.

**Proposal-5 gap items not re-run.** The variant's code did not change. L6 only touches the unread bookkeeping, and the L5 controls
confirm the default is unchanged. The variant numbers stay as in "Stage B2" sec. 6 (`gaps_b2/v3b2_*_cbcomp_bands.csv`,
`paired_b2.csv`):
- *The headline (NDAA as written + RASA), M-mix,* in months of additional compute gap, installed, TC, median:
  - year 1: 3.3 to 3.2 (paired median -0.00);
  - year 2: 5.9 to 5.5 (-0.06);
  - year 4: 9.2 to 7.3 (-1.03).
- *The headline, other responses:* M 4.5 to 4.2, 10.8 to 9.7, 21.5 to 18.6. M-full 3.1 to 3.1, 4.7 to 4.7, 4.7 to 4.5.
- *The NDAA as written:* M-mix 0.1 to 0.1, 0.8 to 0.6, 4.2 to 2.5. M 1.2 to 0.9, 5.5 to 4.7, 15.6 to 13.3.
- The variant is lower in 99-100% of draws under M-mix and in 98-100% under M. It is higher in at most 2% (1.7%, M at year 2).

Files touched in this pass:
- `model/core.py`;
- `evidence/tables/derivations.csv` and `parameter_rows.csv`, then regenerated `params/scenario.csv` and `params/hillclimb_v3.csv`
  (notes only);
- `analysis_plan/deviations.yaml` (D282);
- `docs/hillclimb/DECISIONS.md` (D-HC-64);
- this file;
- new: `docs/writeup/v3/model/items_v3_b2_ctl.json` and `gaps_b2/v3b2_ndaa_{rasa,text}_control_tcf_r0_{bands.csv,draws.parquet}`.

## Night checks (MODELER, 2026-11-04, light; after `make check`, log `check_V3.log`)

`make check` passed lint, types, secrets, params and plan; 4 tests failed and 1,505 passed. Each failure, its cause and its fix:

**1. `tests/test_fix051.py::test_the_switch_its_variant_and_the_chain`.** The test's expected tie set predates v3. `core.tied_rows`
now ties the seven `.derisk` twins to their rows (D-HC-63) and `scenario.service_compliance.imposed` to
`scenario.service_denial.imposed` (D-HC-64) under every setting, by design (a pair's draws are paired). Fix in the test's expected
set: a literal `TWINS` map, so the default is the three truce-collapse ties plus `TWINS`, and fold and a config without the key give
`TWINS` (`tests/test_fix051.py` lines 25-29 and 48-50). The test's logic is unchanged.

**2 and 3. `tests/test_screens_ms.py` (`test_screened_on_the_current_config`, `test_phase2_morris_drops_unread_and_tied_rows`).**
These found two real faults in the screens' handling of the new ties, so the fix is in the source, not the tests.
- (a) Under the defaults, `scenario.service_denial.imposed` is unread (imposed_service_row compliance). So `screened` listed the read
  row `scenario.service_compliance.imposed` as "tied to" an anchor that is no factor, and the compliance row never moved in Morris or
  Sobol. The same would hold for each read `.derisk` twin under `west_derisk` invest, stock or both.
- (b) `screen_columns`, `quantile_columns` and the Sobol range path's `tie` appended unread `.derisk` twins to the design whenever
  their (read) anchor was a factor. This was numerically harmless but against the documented design.
- The fix is a new `core.screen_ties(cfg, r)` (`model/core.py` line 839). It keeps a tie only where both rows are ranged and both
  are read. `screened` (line 855), `screen_columns` (864), `quantile_columns` (897), `phase2.sobol` (`model/phase2.py:644`) and
  `scenarios`' Sobol (`model/scenarios.py:471`) all use it.
- The same fault was in the value-of-information bookkeeping. `pipeline.reports.unread.tied_to` zeroed the compliance row as tied,
  while its anchor was zeroed as unread, so the default-read row would have scored zero in `voi`, `evppi`, the gap list and the brief.
  `tied_to` now drops a tie whose anchor is unread (`pipeline/reports/unread.py` line 60).
- No earlier tie changes: the truce-collapse anchor is always read. Under tc_cells shared the cells row was already "unread".
- The test's `TIED` set stands as it was. New asserts cover rule (a) and rule (b), under the default, `imposed_service_row: denial`
  and `west_derisk: stock` (`tests/test_screens_ms.py` lines 45-55).

**4. `tests/test_snapshots.py::test_small_replication_matches_its_snapshot`** (882 rows; largest difference 1.17). The cause is the
run-off (D-HC-61). The proof is `replicate.run()` with only `model.rented_runoff` set to `none` and everything else as in the working
tree (scratch script `rep_variant.py`). It matched the committed snapshot on all 882 rows to 3.6e-15.
- Under the default, 588 rows moved: every China-delay and relative-delay row, in every pair. The largest move was 1.17 months
  (M-floor~C-B-fast, 24 q).
- The West's delay moved by at most 2e-16. The run-off acts only on China's leased pool: the drawn rule in both arms and S. 4281's own
  CHIPS rented lever, which applies in every draw of the bill's arm, hence every pair.
- The derisk, compliance and RASA-election changes move nothing at this slice.
- I ran `pipeline.runs.replicate --update`. The re-check gives 882 rows, largest difference 3.55e-15. The update is recorded in D281's
  `notes`.

**`pipeline.validation.forecasts --check`.** Exit 0. "frozen hash matches; the model has changed since the forecasts last reproduced
exactly (commit e82782e): the registered forecasts stand as made; 7 differ from the current model's". This is the same message as
in `check_W.log`, `check_W2.log` and the earlier builds. It is not new with v3.

**Re-runs (`-n 2`, light).**
- First pass: `test_fix051.py test_screens_ms.py test_reports_fx3.py test_mt2_methods.py`: 41 passed.
- Second pass: the failing fix051 test, `test_screens_ms.py`, `test_snapshots.py`, `tests/test_v3_*.py`, `test_reports_fx3.py`,
  `test_reports_ar8.py`, `test_mt_methods.py` and `test_mt2_methods.py`: 116 passed.
- `pipeline.plan check`: 264 deviations, 0 problems.
- `pipeline.derivations.generate --check`: 1,328 reproduce, exit 0.
- `ruff` (touched files): clean. `mypy` (`model/core.py`, `pipeline/reports/unread.py`): clean.
- Not run here: the full suite, `make check` and `make reproduce` (the lead runs them).

Files touched in this pass:
- `model/core.py`, `model/phase2.py`, `model/scenarios.py`;
- `pipeline/reports/unread.py`;
- `tests/test_fix051.py`, `tests/test_screens_ms.py`;
- `tests/snapshots/replicate_headline_40.csv`;
- `analysis_plan/deviations.yaml` (D281 notes);
- this file.
