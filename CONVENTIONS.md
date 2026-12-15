# Conventions (binding on every future model phase and research brief)

These rules keep the MATCH project reproducible and auditable. A phase prompt or research brief may add rules; it may not drop
these. `make check` enforces the ones a machine can check; the rest are checked in review. Background:
`docs/history/REORG_STATUS.md`, `README.md`.

## 1. Evidence enters through the ingest script, with an archived source
- Research agents write claims in the schema of `docs/templates/claims_template.csv` and ingest them:
  `python -m pipeline.evidence.ingest <claims.csv> --collection <QN> --extractor <who> --verifier <who>`.
  The script validates each row, registers and archives its source in the raw layer (`raw/sources/<id>/`), checks the quote against
  the archived copy, and appends to `evidence/tables/evidence.csv`. Findings that exist only in markdown are not evidence.
- The evidence table is append-only. A correction is a new row with `supersedes`. The migration of the legacy record
  (`pipeline/evidence/migrate_legacy.py`) was a one-off; do not re-run it over the live table.
- Every research brief starts from `docs/templates/RESEARCH_BRIEF_TEMPLATE.md`.

## 2. Parameters change only through derivations
- `params/*.csv`, `params_smic/`, `params_ymtc/` and the `overrides` blocks of the backtest configs are **generated** by
  `python -m pipeline.derivations.generate --write` from `evidence/tables/parameter_rows.csv` (what each row is) and
  `evidence/tables/derivations.csv` (how its values are obtained). Never edit them by hand: `make check` regenerates them and fails on
  any difference.
- To change a value: edit its row in `derivations.csv` (method, function, evidence ids, arguments, reason) or the derivation code in
  `pipeline/derivations/methods.py`, then regenerate. A judgement must give its reason and the evidence that informed it; a computed
  derivation must name the evidence ids it reads. New parameters need a row in both tables.
- **The range rule** (amended 5 Dec 2026, D-RS-RULE-01: approved by Quinn, design settled by main through a designer-vs-adversary
  debate; the adoption commit is the pre-registration anchor at which eligibility and grades are frozen. The anchor is the
  re-adoption commit of D-RS-RULE-01b/01c, which superseded 6a63890b's incomplete register before any registration; its sha is
  in D-RS-RULE-01c, and the snapshot's adoption_sha column holds its parent's sha):
  - **(a) The default.** A range may be narrowed, or its central moved, on a primary source or on two independent grade A/B
    sources. Otherwise it only widens, except under (b) and (c). Log the before-range in the row's note.
  - **(b) Judgement incumbents.** A row is *eligible* when its derivation method is judgement or transformation, it has no A/B
    evidence id, and its grade is D or none, the grade recomputed with every id in `evidence/tables/self_authored.csv` treated as
    D (so our own "engineering reasoning" rows entered as C are caught, e.g. B13b_subsystems-015.2-c1 behind
    `svc.scanner_q1.setup.p_*`).
    - Eligibility is frozen in a snapshot at the adoption commit (`validation/restructure/rule/ELIGIBILITY_SNAPSHOT.csv`). A grade,
      and the self-authored register, can change afterwards only by the census-correction rule, and a grade is never lowered by
      anyone who knows of a pending replacement.
    - A row with any A/B evidence id (e.g. the `drift_q` rows citing DRIFT-003, RLI-003) is not eligible under (b). It changes
      through (a) only until a map for it is registered under (c), then also through (c).
    - An eligible row may be replaced on grade C evidence from two or more independent sources that each state a quantity on the
      row's basis: the new low/high is the union of their ranges, floored as in (c); the new central is the median of their
      centrals. One C source only widens. Where the sources are testimony (interviews, statements) rather than documents, they
      must also come from different incentive classes (see (c)); otherwise they only widen.
      A news or trade-press article whose quantity rests on what people said (named or anonymous, quoted or relayed) is
      testimony, whatever the outlet or title; it is a document only when the quantity comes from records or data the article
      cites. Each such row's basis is recorded from its stored quote (evidence/tables/quantity_basis.csv); a row that cannot be
      classified is treated as testimony (main's ruling R2-02d; D-RS-R2D-01). A named analyst firm's quantity is records only when
      it is tracked or counted data the firm compiled with its method or counts stated or citable; its forecasts, projections,
      unexplained estimates and bare assertions are testimony in the class "analyst" (interested where the firm sells to, or is
      paid by, a party with a stake), so two analyst forecasts only widen; analyst firms are never (c) experts. Per quantity, not
      per firm: one report can hold both a records row and a testimony row; but one firm is one source, so its records and its
      forecasts never count as two (main's rulings; D-RS-R2D-01c, -01f).
  - **(c) Structured elicitation.** Counts as evidence for eligible rows, and for rows whose only A/B ids are context (not a
    quantity on the row's basis), when all of the following hold:
    1. *Experts.* At least 3 first-hand practitioners, who personally ran, maintained or calibrated production tools of that
       class and have seen the quantity (analysts, executives and journalists do not qualify), with at least one from each
       incentive class: OEM-side (current or ex-OEM field and service staff); non-OEM servicer (third-party or Chinese-side); fab
       user with no OEM tie. If any class is missing at the deadline, the result may only widen. Each expert's stance on the
       policy is recorded before eliciting.
    2. *Independence.* No two experts shared an employer in the period they speak to or in the last 5 years, or rely on a common
       published source for the claim (anyone citing the FT (Olcott, 19 Dec 2025) or CTS counts as one source). Each answer is
       tagged first-hand or second-hand; second-hand answers only widen. Employer and source keys are recorded privately, and
       experts merge through the existing union-find.
    3. *Observables only.* Ask for quantities practitioners see, never model constructs. For fade: hard-down / major-interruption
       events per tool-year; overlay or focus drift per quarter between baseline runs, with and without OEM visits; the share of
       drift the fab's own baseline loop removes; the life of a fab-made reference wafer set before requalification fails; the
       share of post-swap set-ups restored to spec without the OEM; spares runout timing. The code that maps answers to
       parameters is written and hash-registered before first contact. Any free judgement in the map caps the result at D, and
       a D result does not qualify.
    4. *Blind, no priming.* Low (5th) / mode / high (95th) are elicited before any project value, position or other expert's
       answer is shown. No statement of our view, and no "MATCH makes no sense" framing. The script is part of the
       pre-registration.
    5. *Pre-registration*, committed and hashed (`pipeline/evkit/ledger.py plan()`) before first contact: the slate and its
       selection reasons; the questions and script; the mapping code; 3-5 seed questions with knowable answers (e.g. ASML PM
       interval, baseliner cadence (RPAP-016/021/031), Cymer chamber life, EOTS turnaround); the pooling rule; the width floor;
       and the counterfactual statement of what the rule does if the experts say fade is larger.
    6. *Pooling.* Every elicited expert gets equal weight; none is dropped, and decliners are logged. Each expert's 5-95 is read
       as a 10-90 and fitted as a PERT; if an expert's 90% intervals contain fewer than half the seed answers, the interval is
       stretched a further 1.5x about the mode. Seeds are never used as performance weights. Row low/high = the union of the
       fitted supports (a linear pool); central = the median of the modes. Never quantile averaging.
    7. *Width floor.* The result is at least as wide as both the grade-C width rule (RANGE_AUDIT) and half the incumbent's
       width, and contains every expert's mode.
    8. *Grade.* C, method `elicitation`. If any step above is missing, the result is capped at D.
  - **(d) Bias controls.** (b) and (c) are direction-neutral and apply only to registrations after the adoption commit. Every
    application goes on the section 8 after-the-fact list with its direction and size. An outside reviewer of the protocol before
    first contact is recommended, not required, and must not be CTS (conflicted through note 134 and its contact with Lithos).
  - **Slices.** For rows reported as slices (`svc.scanner_q1.setup.p_*`), elicitation may re-anchor, re-weight, retire or add
    slices, but never draw or average them. The low/high slices are the pool's support ends and the central slice is the median
    mode. A slice is retired only if no expert's 90% interval contains it. `p_one` (gate_fails) is never retired: it stays as the
    bound check. Drawing p is a section 4 structural deviation, outside this rule.
- For `west_core.sales.2022-27` only (a judgement, D-RS-PX1-09a), the parts of the sum are judged one by one. This is not part of
  the range rule, which does not address a sum whose parts rest on different evidence; the single-quantity reading still applies to
  `west_core.cn_sales`, `us_share` and `allies_share`. Consequence: the non-NVIDIA part, 5% to 33% by year (about a third from 2024; 32% of the sales behind the end-2026 stock), rests on one B secondary. Ratified
  by main for the freeze; Quinn to confirm or overrule after the freeze (D-RS-PX1-09b).
- A research handoff's adopted values follow the range rule too (phase 8, Quinn's answer to question 1): where they narrow a
  parameter on grade A/B evidence they are kept; where they narrow it (or move its central) on grade C/D evidence or judgement, the
  parameter takes the widen-only union of its prior range and the handoff's range, with the handoff's central as the PERT mode
  (`python -m pipeline.derivations.handoff_range apply`; the column `range_rule_alone` of `evidence/tables/proposals.csv` says which).
- **Corrections to evidence (the census-correction rule, phase 8).** A correction to an evidence row always carries into every
  derivation that reads it (`python -m pipeline.validation.census_rule apply`):
  1. **Recompute.** If a derivation (including a handoff-adopted one) used the erroneous number, recompute it with the corrected
     number.
  2. **Widening always carries.**
  3. **An unsupported central moves, whatever the grade.** If the correction shows the parameter's existing central has no support in
     its cited evidence (a transcription or arithmetic error, not a judgement), move the central to what the corrected evidence
     supports, whatever the grade. The range rule exists to stop narrowing on weak evidence, not to protect an error. Keep the width:
     widen if needed, and narrow only on A/B evidence.
  4. **Grade changes propagate** to the parameter's database grade.
  5. Log each application as an entry in `derivations` (method and reason), not as a question. Major errors that move a central by
     more than 25% get a one-line note in the status, with no question.

## 3. Every run is registered; results are read from the outputs table
- Model runs are made by the pipeline (`make reproduce` or a Snakemake target), which registers each one in `evidence/tables/runs.csv`
  (git SHA, config hash, parameter-table version, seeds, environment lock hash, times) and converts its per-draw outputs to Parquet
  (`runs/<id>/outputs/`). Ad-hoc runs go to the scratchpad, not `runs/`, and are not cited.
- Numbers quoted in a status section, report or figure come from the database (`evidence/match.duckdb`: views over the per-draw
  outputs, such as `headline_summary`), and every figure and table carries the run id and git SHA it came from.
- Scripts that produce reported results live in the repository (`pipeline/`), never only in a session scratchpad.

## 4. Structural changes are logged against the analysis plan
- `analysis_plan/analysis_plan.yaml` fixes each headline claim's outcome, slices, robustness rule and reporting thresholds, frozen by
  hash (`analysis_plan/frozen.json`). Any change to it, and any structural change to the model that affects a headline claim
  (a new mechanism, a changed default, a variant dropped from the robustness set, a changed sampling scheme), is a **deviation**:
  add it to `analysis_plan/deviations.yaml` with the date, the change, the reason, whether results were seen first, and the new
  plan's SHA-256. `make check` fails if the plan changed without one.
- Structural additions go behind flags with the old rule kept as a named variant; results are reported per setting, never averaged.
- **Open structural question (D-RS-RULE-02):** service fade as drift (the default, D-RS-INT-FADE) or as spares-runout
  hard-downs. Outside the range rule; any change is a deviation under this section.
- Bug fixes are not deviations: log them in `docs/reorg/FIX_LOG.md` (or its successor) **before** looking at their effect.

## 5. Secrets
- API keys live only in `.env` (gitignored, mode 600; names in `.env.example`). Code reads them from the environment
  (`trade_data/scripts/common.py: env_key`). Never print, log, commit or write a key anywhere, including in a cache file name or URL
  you save. `python -m pipeline.audit.secret_scan --history` checks the tree and the git history; it is part of `make check`.
- If a key is ever found in the git history: stop, tell Quinn which file and commit (not the key), and do not rewrite history yourself.

## 6. The pipeline stays one command
- `make reproduce` (Snakemake) goes from the raw layer to every figure and table. A new step is a new rule in `workflow/Snakefile`
  with declared inputs and outputs; nothing reported may depend on a manual step outside it.
- The environment is pinned in `uv.lock`; add dependencies with `uv add` so the lock changes in the same commit. The model's own
  dependencies stay pinned to the versions the canonical runs used unless a deviation says otherwise.
- `make check` (lint, types, tests, secret scan, raw-layer hashes, regeneration of the parameter files, the analysis plan, and a small
  replication run against its regression snapshot) passes at every commit.

## 7. The raw layer is immutable
- Nothing downstream edits a file under `raw/`. New material is added (with its hash in a manifest), never overwritten.
  `python -m pipeline.raw.verify` checks every hash. Nothing is submitted to the Wayback Machine without Quinn's approval.

## 8. Making decisions after seeing results (Quinn, 1 Dec 2026)
A plan fixed in advance only works if the plan is perfect, and it will not be. Deciding after seeing a result is a normal, necessary part of building the model. The aim is to keep those decisions unbiased, not to forbid them.
- **Evidence decides the value.** Every choice rests on graded evidence or a stated logic, and the range rule (§2) applies: C/D evidence may only widen a range, while A/B evidence may narrow it or move its central. The test of a change is its support, not its timing. Ask: would we make this change if it moved the result the other way?
- **Log each real choice in one line:** what changed, why, and the evidence. "Results seen first" is a note, not a gate. Before/after tables are optional: show them only when they help the reader.
- **The headline is the most-supported specification. Alternatives appear in the sensitivity analysis,** not as a full list of every variant run.
- **Every substantive judgement call gets a two-agent debate:** an advocate on each side (one from another model where possible), one or two rounds, then a ruling that is logged with its reasons. Mechanical or obviously-evidenced changes do not need one.
- **Backtests are diagnostics, not gates.** A miss leads to a logged fix or a stated limit. It does not by itself block reporting.
- **No visibility rules.** Agents may see any data or result. What matters is that the repo is organized, runs are reproducible (scripts, inputs and hashes committed), and choices are supported by evidence.
- **Keep a running list of after-the-fact changes and which way each moved the headline.** If they all push one way, take a second look.
- This section takes precedence over stricter wording elsewhere in this file, in briefs, or in pre-registrations that predate it (the frozen-plan check in §4 still applies to the plan file itself).
