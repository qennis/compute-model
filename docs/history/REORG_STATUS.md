# Reorganisation status

The reorganisation asked for in `ORGANIZER_PROMPT.md`: make the MATCH project rigorous, reproducible and auditable without changing
what the model does (a deepening, not an expansion). Carried out 2026-10-15/16 in 49 named commits after `dbec2a2` (a snapshot of
the tree as found), the last of them adding this file; each step's commit message says what it did. This file says what is done,
what reproduced, what is not done, and what needs Quinn's decision.

## In one paragraph

Every cited web source that could be retrieved (1,231 of 1,406, 15 of them from the Wayback Machine) is archived with its hash and
retrieval time; every claim is in one evidence table; every parameter value is produced by a named derivation from that table (the
params files are generated and reproduce byte for byte); every run is registered, with per-draw outputs in Parquet and summaries
computed as database views; `make reproduce` goes from the raw layer to the report in one command, and `make check` (lint, types,
secret scan, hashes, regeneration, analysis plan, forecasts, tests with a replication run) passes. The canonical results reproduce:
the pipeline's run of the canonical command, in the locked environment, gives 116 of the canonical run's 123 files byte for byte
(the 2.8 GB robustness draws among them); the other 7 differ only in a diagnostic label whose ties were a coin toss (FIX-001), and
no number differs. It also completes the Sobol step the original run never finished. One bug was fixed in the model (FIX-001), one
in the new validation code (FIX-002) and four in the new pipeline code (FIX-003 to FIX-006). An independent audit of 75 evidence
rows found errors in 12.9% of the rows it could check (3.2% major). No API key was ever committed.

## Before starting: phase 6 was not finished

The phase-6 canonical run `runs/20261015-162419` (`python -m model.run --steps audit,p6,p6robust,p6sens`) completed audit, p6,
p6robust and the Morris half of p6sens; **its Sobol half never finished** (no `p6_sobol.csv`; the session's transcript ends at 19:03
EDT and the file was last touched at 20:36, so the process most likely died with its session). The session's status section for
RUNLOG.md was drafted with the Sobol table pending and never appended. Both were recovered: the draft verbatim in
`archive/recovered_scratchpad/43544470-ca20-4d43-a359-2d5b210f8d7c/p6status.md`, and a copy completed with the Sobol table from the
pipeline's run of the same command in `docs/reorg/p6status_completed.md`. RUNLOG.md is untouched (question 1). I proceeded with the
reorganisation on the run as it stood.

## Secrets

- **Scan result: clean.** No API key value appears in any object of the git database (3,833 blobs and 199 commits at the last scan,
  including unreachable objects) or in the working tree. Generic key-like patterns gave only false positives (hashes and ids).
- The five `*apikey.txt` files (gitignored, never committed) were moved into `.env` (gitignored, mode 600; `.env.example` lists the
  variable names) and deleted after a verified copy; the trade scripts read the environment. `make check` runs
  `python -m pipeline.audit.secret_scan --history`.

## Reproduction

| What | Result |
|---|---|
| Baseline: the canonical command re-run with the original code (7ff820b) and environment (`.venv`), audit + p6 + p6robust | 122 files: 114 byte-identical (every PNG, `ROBUSTNESS.csv`, the 2.8 GB `p6_robustness_draws.csv`, `mechanism_effects6.csv`); 7 differ only in `west_stage` label columns (1-7 of 1,000 draws each; FIX-001); 1 only in the `runs_dir` setting. No numeric cell differs. `docs/reorg/reproduction/baseline_venv_7ff820b.md` |
| The pipeline's canonical run `runs/p6-c87fc8013f24` (locked environment `uv.lock`, code after FIX-001), all four steps, 2 h 26 min on ten cores | 123 files of the reference: 116 byte-identical (`ROBUSTNESS.csv`, `p6_robustness_draws.csv`, `mechanism_effects6.csv`, `p6_morris.csv`, `config.yaml`, every PNG); 7 differ only in `west_stage` label columns (2-9 cells of 1,000 rows per file; FIX-001). No numeric cell differs. Two files are new: `p6_sobol.csv` and `narrow_next.csv`, the Sobol step the reference never finished. `docs/reorg/reproduction/p6-c87fc8013f24.md` |
| SMIC backtest (`runs/20261015-smic-p6`), promoted from the recovered scratchpad script into `pipeline/validation/smic_backtest.py` | Both files byte-identical, by hand and in the pipeline's run (`runs/smic6-0c4456e4626d`, `docs/reorg/reproduction/smic6-0c4456e4626d.md`). |
| Registered forecasts (`validation/forecasts.yaml`) recomputed from the current model | Identical. |
| 40-draw replication (`make check`, about 15 seconds) against the canonical run's own per-draw outputs | Equal to 7e-15 (CSV parsing). |
| Every params file and backtest override block regenerated from the derivations | Byte-identical (1,133 derivations). |

**Why not every file is identical:** FIX-001. `model.phase2.west_stage` broke ties between equally frequent binding West stages by
the iteration order of a set of strings, which Python randomises per process (`PYTHONHASHSEED`). The canonical run's labels for tied
draws were a coin toss that no code can reproduce; ties now go to the stage that binds first. The label is a diagnostic: no delay,
claim, robustness share or sensitivity index reads it.

## Fixes

- **FIX-001** (model): above. Logged in `docs/reorg/FIX_LOG.md` before it was applied; applied after the baseline reproduction.
- **FIX-002** (new validation code, not the model): the group EVPPI counted the regressions' own noise as value of information; now
  the cross-validated explained variance. Logged before the rerun.
- **FIX-003** (new pipeline code, not the model): the run comparison let a run with missing files pass, and compared files the
  pipeline itself writes into a run folder; now a missing file fails it and the pipeline's own files are left out. Logged before
  the rerun; the canonical run's result above is unchanged by it apart from those rows.
- **FIX-004** (new pipeline code): the database was built without waiting for the validation results it loads, so a full pass
  could build it while EVPPI was rewriting its results (it failed loudly: two documents could not find a table). The database now
  waits for every result it loads.
- **FIX-005** (new pipeline code): the quote check read the 15 archived pages that were served gzip-encoded (8 Wayback copies, 7
  live captures; the raw layer stores bytes as served) without decompressing them, so 10 of their quotes came out as mismatches
  against binary text. It now decompresses them first. Logged before the rerun; no audited row cites those sources.
- **FIX-006** (new pipeline code): a quote's character offsets depended on whether its source's text came from the cache (read
  back with universal newlines) or was freshly extracted (carriage returns kept); one quote's offsets moved by one character.
  Extracted text now has "\n" line ends either way. Logged before the rerun; no status changed.
- Not fixes, nothing computed changes: lint and type changes to the model (import order, unused imports, dead assignments, 23
  reviewed loop closures marked), a `--run-id` option on `model/run.py`. Listed in the fix log.

## Step by step

| Step | Status | Where |
|---|---|---|
| 1. Audit | Done. 3,494 files inventoried, 89 runs indexed with their roles, the commands that made them recovered from session transcripts; 335 scratchpad files the phase sessions kept outside the repo recovered (306 complete). | `docs/audit/`, `archive/recovered_scratchpad/` |
| 2. Raw layer | Done. 1,406 cited web sources fetched (1,216 retrieved, 128 blocked, 34 unreachable, 9 not found, 19 other errors), each with URL, retrieval time, SHA-256, path and a WARC; 702 have a Wayback capture on record, and 15 of the 190 not retrieved are archived from it instead (84 more wait on the archive: "Not done" below); 475 trade-data responses hashed (44 rebuilt outputs byte-identical, 5 Parquet value-identical, 5 PNGs differing in metadata only; `ledger_updates.csv` marked processed-only); 13 bill documents as govinfo XML with WARCs; 908 locally held documents and excerpts. `raw/` is verified by hash (2,646 files); nothing downstream writes to it. Nothing was submitted to Save Page Now (question 4). | `raw/`, `raw/README.md` |
| 3. Evidence database | Done. 4,141 evidence rows from 2,073 sources (every legacy claim migrated; a test proves no field lost); quote re-check against the archived text (of 1,833 quotes: 1,075 found exactly, 246 after folding case, spacing and punctuation, 108 by fuzzy match, 140 not found, 258 not checkable for want of archived text, 6 not verbatim); 1,133 parameter rows, each with a derivation (837 judgement, 268 transformation, 20 bounding, 7 scenario definition, 1 constant; 355 trace to evidence rows); runs registry; per-draw outputs in Parquet with summaries as views; pandera schemas; data dictionary of every table and view. No parameter value is set by hand in a config: of the 329 numbers in the configs, the 29 backtest overrides are generated from derivations, and the rest are scenario definitions (171), the reporting grid and thresholds the analysis plan now fixes (80), numerical settings and horizons (41), and two structural constants (`consumable_threshold_yr`, `max_age_bins`) repeated in four configs (`docs/audit/config_numbers.csv`). | `evidence/`, `docs/DATA_DICTIONARY.md` |
| 4. Pipeline | Done. Snakemake (`workflow/Snakefile`), `uv.lock`, `make check` / `make reproduce`, README. The canonical run's folder is named by a hash of everything the model reads. Report and model-card figures and tables carry run id, git SHA and parameter version. A Dockerfile is provided but untested (no Docker here). | `workflow/`, `Makefile`, `README.md` |
| 5. Code quality | Done. 220 tests: the model's own, Hypothesis property tests (zero cuts give zero delay, monotonicity within the documented residual, conservation of parts and tool bounds, delay bounds), pint unit consistency, regression snapshots (the canonical run's 122 tracked files; the 40-draw replication). ruff passes on `model/`, `pipeline/` and `tests/`, mypy on `model/` and `pipeline/`. | `tests/` |
| 6. Analysis plan | Done. Nine claims (H1-H6, B1, B2, S1) with outcomes, slices, the robustness rule and a 44-specification set, frozen by hash; 135 past choices made after outcomes were seen registered as deviations, each quoted from the record. | `analysis_plan/` |
| 7. Validation | Done. Common backtest interface for SMIC, YMTC, gallium and magnets; history matching (only YMTC constrains: 72.5% of draws not ruled out; calibrated parameters not adopted); held-out scores; prior predictive checks (6 of 6 consistent with 2023-26 observables); EVPPI, single and grouped; 7 forecasts registered and frozen (resolving June-October 2027); audit of 75 rows by a fresh agent; a Cooke elicitation package (not sent). | `validation/`, `docs/elicitation/` |
| 7b. Reconciliation | Done. Nine model quantities against CTS, Epoch and SemiAnalysis: all ranges overlap. | `validation/results/reconciliation.csv` |
| 8. Documentation | Done. ODD description, model card and assumption register generated from the database, Quarto report computing every number from the database, gap list. | `docs/` |
| 9. Conventions | Done. Binding rules for future phases, the ingest script, research-brief and claims templates. | `CONVENTIONS.md`, `docs/templates/` |

## Evidence audit

75 rows, 15 per grade stratum, drawn at random (seed 20261016) and checked against the archived sources by an agent with no part in
the research, under `docs/validation/audit_protocol.md`:

| Stratum | Verifiable | Errors | Error rate (95% CI) | Major |
|---|---|---|---|---|
| A | 15 | 5 | 33% (15-58%) | 1 |
| B | 10 | 1 | 10% (2-40%) | 1 |
| C | 9 | 1 | 11% (2-44%) | 0 |
| D | 13 | 1 | 8% (1-33%) | 0 |
| ungraded | 15 | 0 | 0% (0-20%) | 0 |
| **all** | **62** | **8** | **12.9% (7-23%); 18.9% weighted by stratum size** | **2 (3.2%; 4.7% weighted)** |

13 rows could not be verified (no archived copy, or a login or bot-block page). Most grade-A errors are minor (a page number, a
paraphrase, a parenthetical that holds for a subset). The two major ones: W3-018 gives a value ("1 CSE slot") that is not in its
cited source, and B3_episodes-002.4 grades as B a reroute share that no cited source can show. **None of the eight erroneous rows is
read by any parameter's derivation.** No evidence row was changed (question 8).

## Gap list, ranked by value of information

`docs/GAP_LIST.md` (generated). The headline's uncertainty is spread thin: no single parameter explains more than 11% of its variance
at 16 quarters. Of the 159 parameters above the EVPPI noise floor, 106 are gaps (no evidence row, grade D or none, or a placeholder).
The largest:

| Rank | Parameter | Share of the 16q headline's variance | Status |
|---|---|---|---|
| 1 | `ally.leakage.decay_q` | 11.1% | grade C, judgement informed by evidence |
| 2 | `sample.ally.factor` | 8.4% | sampling factor, no evidence row |
| 3 | `ally.leakage.NL` | 7.7% | grade C |
| 4 | `nonfab.rented.growth_q` | 7.4% | grade C, transformation |
| 5 | `conv.keep_share` | 5.3% | no grade, no evidence row (elicitation target) |
| 6 | `litho.resist.alpha` | 4.4% | placeholder (elicitation target) |
| 7 | `ally.leakage.JP` | 4.1% | grade C |
| 8 | `sample.china_soften.factor` | 3.8% | sampling factor |
| 9 | `litho.stage_optics.delta_q` | 3.4% | no grade (elicitation target) |
| 10 | `litho.gen_spares.r_keep` | 3.3% | grade C, transformation |

By area: non-fab compute (rented, licensed, smuggled, stockpiled) explains 12% of the 16-quarter headline's variance and 37% of the
28-quarter one's; allied leakage and certification 11%; the sampling factors 11%; chip retention 8%.

Two caveats, both in the gap list. **Eight of the ten overlap:** ranks 1, 2, 3 and 7 move together through the allied sampling
factor (`sample.ally.factor`), and ranks 6, 8, 9 and 10 through China's softening factor (`sample.china_soften.factor`, shared by 96
parameters), with rank correlations of 0.4-0.7 in the draws. Learning one tells something about the others, so their EVPPIs do not
add up; the allied members' group EVPPI, which counts them once, is the 11% above. **EVPPI sees only first-order effects**, and the phase-6 Sobol step (first completed by the pipeline's run) finds the outcome dominated by interactions: its
first-order indices sum to 0.24, its total-order indices to 1.21. Its largest total-order indices belong to the chip stock's
dynamics: `conv.rho` (retirement rate) 0.18, `conv.chip_growth_q` 0.17, `conv.N_Z0_quarters` (initial stock) 0.14, `conv.keep_share`
0.11, each within about ±0.1-0.15 at 1,024 base samples. EVPPI ranks them 34th, 275th, 881st and 5th. The two are not directly
comparable (Sobol varies 35 parameters uniformly with the rest at central, and averages 8, 16 and 24 quarters), but the chip stock
matters more than its EVPPI ranks suggest.

## Not done, or done differently

- The model's own run outputs (the PNGs and CSVs in `runs/<id>/`) are not stamped with the git SHA: stamping them would change their
  bytes and break the file-by-file comparison with the canonical run. They are identified by their folder (the run id) and the
  registry (`evidence/tables/runs.csv`: git SHA, config hash, parameter version, seeds, lockfile hash). The report's figures and
  tables are stamped.
- Two forecasts (F1, F2) resolve 12.5 months out, past the 3-12 months asked for: the model's first quarter is 2027Q1 and the
  sources publish with a lag.
- 837 of 1,133 parameter values remain judgements; the derivations record each one's reason and the evidence that informed it,
  but 755 have no evidence row. The elicitation package targets the ten that matter most.
- The Dockerfile is untested, and bit-for-bit reproduction is established for one platform (macOS arm64, CPython 3.12).
- ruff and mypy pass on `model/` only from 3bc1bac on: the model's lint and type changes waited until the baseline reproduction had
  run on the unchanged code. The commits before it, 378be92 (the tests) among them, would fail the lint and type steps that
  `make check` (added later, in 350094e) runs on `model/`; at 378be92 mypy reported one error, a missing annotation in
  `model/phase2.py`.
- **Wayback copies.** 175 of the 190 sources that could not be retrieved have no archived copy. 293 quotes cite them: 92 are
  checked against a research agent's saved excerpt instead, and 198 cannot be checked. 84 of the 175 have a Wayback capture whose
  copy failed during the third lookup pass; by its end (07:13 EDT on 16 October) the archive answered every request from this
  machine with HTTP 429, "suspected abusive bot traffic", and I stopped sending requests. Copying them would make up to 139 more
  quotes checkable: `python -m pipeline.raw.wayback_pass --workers 1 --copy-gap 60` once the archive serves again (the pass now
  stops at the first refusal), then `python -m pipeline.raw.manifest` and `make reproduce`. The other 90 have no capture with HTTP
  status 200, and one lookup failed. None of the 13 audited rows that could not be verified would gain from the copies.

## Questions for Quinn

1. **Phase 6's status section.** Append `docs/reorg/p6status_completed.md` (the phase-6 session's draft, with the Sobol table filled
   in from the pipeline's run) to RUNLOG.md, as is or edited? Its seven open questions stand (rest-fleet uptime scaling, node_x for
   the process tools, Q1's centrals as modes or medians, bonder donor reach, fold against hold, SMIC etch diversion,
   `fleet.logic.ai_hbm_share` width); they are in the gap list.
2. **The canonical run.** Make `runs/p6-c87fc8013f24` the canonical run? It completes the registered command (including the Sobol
   step the original never finished) and reproduces the original's numbers; only FIX-001's labels differ. `runs/20261015-162419`
   stays as the reference.
3. **D110.** Phase 4 cut the robustness set from 47 specifications to 29 without a logged reason; 30 earlier variants (e.g.
   `no_imports`, `leak_all`, `retire_constant`, `nonfab_merged`, the West debate variants) are absent from every robustness verdict
   since. Restore them? That changes the verdicts' denominator, so it is a deviation.
4. **Save Page Now.** 702 cited sources have no Wayback capture with HTTP status 200 (612 of them retrieved and archived here, 90
   neither), and for 2 more the lookup failed. Submitting them to the Internet Archive's Save Page Now is an outward-facing action;
   I did not do it. The archive is refusing requests from this machine's address for now (above); a browser on the same network is
   probably refused too, and the archive's message offers info@archive.org for a review. Any submission, and the copy step under
   "Not done", should wait until it lifts.
5. **The raw payloads** (about 2.2 GB: 1.2 GB of archived sources, 1 GB of trade responses) are gitignored and live only on this machine; the
   manifests and hashes are committed. Where should a copy go (git LFS, a bucket, Zenodo)?
6. **Uniform draws put a range's median at its midpoint**, not at its central value. Where the central is off-centre this moves the
   ensemble: the AI share of advanced-fab litho has an ensemble median of 0.19 against CTS's 0.10. Switch such rows to triangular or
   PERT draws? A structural change to the sampling scheme, so a deviation.
7. **SMIC utilisation.** Forecast F5 puts SMIC's 2027H1 utilisation at a median of 0.80; SMIC reported 92.5-95.8% in 2025-26. The
   rest-headroom prior implies more idle capacity than the record shows. Revisit `fleet.rest.headroom` (SMIC's reports are a
   primary source under the range rule)?
8. **Audit errors.** Correct the two major and six minor errors as superseding evidence rows (the table is append-only), and regrade
   B3_episodes-002.4 to D? None feeds a parameter.
9. **The elicitation package** (`docs/elicitation/`): send it, and to whom? Its ten targets are the judgement parameters that
   rank highest by EVPPI, not the p, fold and drift rates the prompt expected: moving p across its slices shifts the 16-quarter
   median by about 0.3 months either way, the fold parameters rank 79th and below and the drift rates 103rd and below
   (`docs/elicitation/protocol.md`). Add any of them?
10. **Research handoffs Q3-Q7** (`research/Q3`, `Q4`, `Q4/Q6`, `Q5`, `Q7`, each with a `model_handoff.md`: fleet split, idle tools and
    reallocation; chip stock, retirement and per-chip growth; non-fab flows; fold, ally fold and concession; the HBM back end) were
    not in phase 6's prompt and are not implemented. The reorganisation changes no values, so they wait for the next phase.
11. **Evidence grades.** Two grades exist side by side. The model grades a parameter from the pair-ledger ids in its params row
    (`model.scenarios.evidence_grade`: `RANGE_AUDIT.csv`, `narrow_next.csv`, and the width rule for placeholders); the evidence
    database grades it from its derivation's evidence rows (`pipeline/evidence/parameters_table.py`: the gap list, model card and
    assumption register). They differ for 406 of 1,069 parameters, mostly the 257 the model grades "none" and the database "C"
    (a judgement informed by evidence). Which should be authoritative? And `ally.cert_q` carries grade A in the database with no
    evidence row behind its derivation: link the evidence or regrade?
12. **Environments.** `.venv-uv` is the locked environment the pipeline uses; `.venv` is the original one the canonical runs were
    made with, kept for reference. Delete `.venv`, or keep both?
