# Prompt for Claude Code: phase 7, from judgement to evidence, and fixing the reorganisation's gaps

You're working in `~/Projects/MATCH`. **`CONVENTIONS.md` is binding.**
- Evidence enters through `python -m pipeline.evidence.ingest`.
- Parameters change only through their derivations.
- Every run is registered.
- Every structural change gets an entry in `analysis_plan/deviations.yaml`, saying whether results were seen first.

Read first:
- `REORG_STATUS.md` (including the 12 questions), `docs/reorg/FIX_LOG.md`, `docs/GAP_LIST.md`, `docs/MODEL_CARD.md`;
- `docs/reorg/p6status_completed.md`;
- every `research/Q*/model_handoff.md` (Q1, Q2, Q3, Q4, Q4/Q6, Q5, Q7) and `SUMMARY.md`.

Keep caffeinate running, detached and checked every cycle, and kill it at the end. Commit in small, named steps. `make check` must pass at every commit.

**Reporting rule (new):** the final status must list **every numbered item in this prompt** as done, partly done or not done, with the reason. Nothing may be omitted silently. The reorganisation left out two instructed items without listing them; that must not recur.

## Quinn's decisions on the reorganisation's questions
1. Append `docs/reorg/p6status_completed.md` to `RUNLOG.md` as `## Phase 6 status`, unedited, with a one-line note that it was completed by the reorganisation.
2. Adopt `runs/p6-c87fc8013f24` as the canonical run. `runs/20261015-162419` stays as the reference.
3. Restore the 30 robustness variants phase 4 dropped (D110). Log this as a deviation, since it changes the verdicts' denominator.
4. **Save Page Now and the Wayback copy pass.** Run both only once the archive serves this machine again.
   - First test with a single request. If it returns 429, skip both, log it, and leave the commands for Quinn.
   - If it serves: run the copy pass (`python -m pipeline.raw.wayback_pass --workers 1 --copy-gap 60`), then submit the sources that have no capture to Save Page Now at **one request per minute at most**, stopping at the first refusal.
5. **Raw backup.** Quinn chooses the destination. Prepare everything else:
   - a `make backup` target using rclone (or equivalent) with a configurable remote;
   - a single tarball plus manifest with SHA-256 of the 2.2 GB of raw payloads;
   - a `make restore` target that verifies hashes after download.

   Don't upload anything. Test that restore verifies against a local copy.
6. **PERT draws.** Where a range's central value is not its midpoint, switch from uniform to PERT, with the mode at the stated central. Uniform currently puts the median at the midpoint; for example, the AI share of advanced-fab litho has an ensemble median of 0.19 against CTS's 0.10.
   - Log this as a deviation.
   - Keep uniform as the variant `draws_uniform`.
   - Report the paired effect on the headline.
7. Re-centre `fleet.rest.headroom` on SMIC's reported utilisation (92.5–95.8% in 2025–26, a primary source), through its derivation.
8. **Audit errors.** Correct the 8 errors (2 major, 6 minor) as superseding evidence rows, and regrade B3_episodes-002.4 to D.
9. **Elicitation:** don't send it. Rebuild its target list after step B (below), because the top judgement parameters will change.
10. **Q3–Q7 handoffs:** adopt them now (step B).
11. **Grades.** The evidence database's grade is authoritative. Retire the ledger-based grading in `model.scenarios.evidence_grade`, and point `RANGE_AUDIT`, `narrow_next` and the width rule at the database grade. Fix `ally.cert_q`, which is graded A with no evidence row: link its evidence (B17 has the 1.3–4.9 quarter allied lags) or regrade it.
12. Delete the original `.venv/`. `uv.lock` supersedes it.

## A. Finish what the reorganisation skipped
1. **`proposals` table.** Every parameter change proposed in `research/Q1`–`Q7` handoffs that isn't yet in the model becomes a row in `evidence/tables/proposals.csv` (exported to Parquet and DuckDB). Each row has:
   - the parameter (existing or new);
   - the proposed distribution;
   - the method;
   - the evidence ids, after making sure each research team's claims are ingested as evidence rows (ingest any that aren't, through the ingest script);
   - the handoff file and section;
   - any structural change it requires;
   - status: `proposed` / `adopted` / `rejected` / `deferred`, with the reason.

   Add tests that every proposal is well formed and its derivation computes.
2. **`interview_targets` and `open_questions` tables.**
   - Merge every interview list and open question from Q1–Q7 (`interview_targets.csv`, `interview_questions.md`, the SUMMARY "unknowns" sections) and from phase 6's seven open questions.
   - De-duplicate.
   - Link each to the parameter ids it would narrow.
   - Rank them with the improved value-of-information measure from step D.

## B. Adopt the research (the main work)
1. **Adopt proposals through derivations.** For each proposal:
   - write or replace the parameter's derivation, citing the evidence ids;
   - regenerate `params/`;
   - set the proposal to `adopted`, or to `rejected`/`deferred` with a reason.
2. **Structural changes come first.** Implement those the handoffs require behind flags, with the old behaviour kept as a variant. Each gets a deviation entry. Expected, at least:
   - **Q3:** the fleet split, idle tools by kind (warehoused / unqualified / under-used), and the reallocation channels.
   - **Q4/Q6:**
     - retirement split into physical and economic, with the scarcity response;
     - the frontier-usable stock definition, with its threshold as a parameter;
     - per-chip growth;
     - non-fab streams with near-term and long-run growth, and rented compute flagged revocable.
   - **Q5:**
     - fold timing from the censoring-aware survival curve;
     - fold depth capped by the legal ceiling per text;
     - joint Dutch–US fold probabilities.
   - **Q7:**
     - HBM back-end tool counts and vendor shares;
     - the legal-reach matrix, which may make some Korean or Japanese tools controlled under the US-content clause;
     - domestic substitute readiness.

     Use Q7's evidence to replace `node_x` for the process tools (etch, TSV, bonders, other HBM). This was phase 6's open deviation.
3. **Order:** structure first, then values. Run the pipeline after each research block (Q3, Q4/Q6, Q5, Q7), and record the paired effect on the headline (same draws).
4. **Target:** cut the judgement share well below its current 74% (837 of 1,133). Report the before and after counts:
   - by method;
   - by grade;
   - **weighted by value of information**, i.e. how much of the headline's uncertainty now rests on judgement.

   For every remaining judgement in the top 40 by value of information, the derivation must name the nearest evidence and say why it doesn't suffice.

## C. Evidence quality
1. **A census, not a sample, of load-bearing evidence.** After step B, every evidence row that feeds a parameter derivation is checked against its archived source by a fresh agent that didn't extract it. Correct errors as superseding rows. Report the error rate on load-bearing rows separately from the rest.
2. **A fresh stratified audit** of the remaining evidence, after the corrections. Report the error rate with its interval, compared with the previous 12.9% (7–23%).

## D. Value of information, done properly
The current measure is a variance share (first-order), with no decision defined. Keep it, renamed honestly (e.g. `variance_share`), and add:
1. **Decision-based EVPPI.**
   - Define decisions from the analysis plan's claims. For example: "state that the bill delays China by more than X months at 16 quarters" for the plan's thresholds, with a loss for a wrong claim, and the policy choice "S. 4281 as written vs no bill".
   - Compute EVPPI for each, with a regression-based estimator.
   - Document the decisions and losses in the analysis plan; this is a deviation, so log it.
2. **The model's own sampling factors are not learnable quantities.** `sample.*.factor` and the copula groups are not facts about the world. Report their value of information separately, as structural, and attribute each group's signal to the physical parameters inside it. The gap list should rank only learnable quantities.
3. **Interactions.** Sobol finds the outcome driven mostly by interactions. Add a group (multi-parameter) EVPPI for the main parameter blocks (scanner service, reallocation, chip stock, non-fab, fold, HBM back end). Cross-check the ranking against Sobol total-order indices. Report where the two disagree, and why.
4. Rebuild `docs/GAP_LIST.md`, the interview ranking (A.2) and the elicitation targets (decision 9) on this measure.

## E. Independent replication
1. **Second platform.** Build the Dockerfile and run it (linux/arm64 under Docker on this Mac is acceptable, and linux/amd64 too if emulation allows).
   - Run the full `make reproduce` in the container, or, if that's infeasible within the session, a registered reduced-draw replication plus the full run started and logged.
   - Compare with the canonical run under the pre-set tolerance (medians within 0.05 months; quantiles within bootstrap Monte Carlo error).
   - Fix and log any platform dependence found, as FIX-007 onward.
2. **Fresh-checkout test.** Clone the repository into a new directory, run `make restore` (against a local copy of the backup bundle), then `make check` and the reduced replication. This proves the repo plus backup is self-sufficient.

## F. Housekeeping
- Move the root-level phase prompts and old planning files (`TOY_MODEL_*.md`, `TRADE_DATA_PROMPT.md`, `ORGANIZER_PROMPT.md`, `INDEX.md`, `SOURCING_LEADS.md`, `RANGE_AUDIT.csv`, `ROBUSTNESS.csv` if generated elsewhere) into `docs/history/` or their generated location. Update `archive/PATH_MAPPING.csv` and every reference to them.
- The repository root should hold only the README, `CONVENTIONS.md`, the build files, the latest status file and top-level folders.

## G. Final run and status
1. The new canonical run, after everything above, registered in `runs.csv`.
2. **Headline:** fade + hold and fade + fold, by reallocation policy, at p low/central/high, under both SMIC operating-point readings. Lead with p central and the defect-limited reading. Give installed compute first, then in-use, with 5–95% bands, and the robustness verdicts with the restored variants.
3. **Paired chain of effects** from `p6-c87fc8013f24` to the new canonical run, one step per adopted block and per fix.
4. **`PHASE7_STATUS.md`**, generated where possible:
   - every numbered item above, with its status;
   - the judgement share before and after;
   - the audit error rates;
   - replication results on the second platform and from a fresh checkout;
   - the backup bundle's readiness;
   - the Wayback/Save Page Now outcome;
   - questions for Quinn.

   Also add a `## Phase 7 status` pointer in `RUNLOG.md`.

## Rules
- **No prior.** Adopt research because it is evidence, not because of its effect. Record each block's effect after adopting it, never before.
- Where a handoff is ambiguous or conflicts with another, don't settle it by internal debate. Pick the reading closest to the handoff's text, log it, and list it as a question.
- At least 1,000 draws with common random numbers. Report the reduced-draw replication's draw count explicitly.

**Order if time runs short:** decisions 1, 2, 11, 12 → A → B → decisions 6, 7, 8, 3 → C.1 → D → E → C.2 → F → decisions 4, 5 → G. Steps A, B and the G status are required.
