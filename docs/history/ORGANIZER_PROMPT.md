# Prompt for Claude Code (Opus 5.5, max effort): make the MATCH project rigorous, reproducible and auditable

**Run only after** phase 6 and the Q3–Q7 research have finished. Nothing else may write to `~/Projects/MATCH` while this runs.

## Purpose
The project in `~/Projects/MATCH` is a Monte Carlo model of how far China's AI compute falls behind under the MATCH Act (S. 4281), plus research that feeds it. It grew fast. Today:
- evidence lives in markdown, CSV ledgers and agent summaries;
- parameters are set by hand from prose;
- structural choices were sometimes made after seeing results;
- backtests are "share of draws that pass".

The goal is a project a statistician or economist would find impressive for **how it's built**, not only for what it predicts.

**This is a deepening task, not an expansion.**
- Don't add new mechanisms or new research topics.
- Don't change model behaviour except to fix bugs. **The current canonical results must be reproduced** (bit-for-bit where seeds allow), and any difference must be explained.
- Depth means: every number traceable to an archived source, every parameter derived in code from evidence, one command from raw inputs to figures, and validation that doesn't depend on us.

Read first:
- `RUNLOG.md` (all status sections) and `ASSUMPTIONS.md`;
- `TOY_MODEL_*.md` (the phase prompts);
- `sourcing/` and `research/` (Q1–Q7 briefs and outputs);
- `pair*/` (the original ledgers);
- `trade_data/`, `configs/`, `params/`, `model/`, `tests/`, `runs/`.

Work slowly and carefully. Prefer doing fewer things completely over many things partially.

## Ground rules
- **Secrets.** `*apikey.txt` files must never be printed, logged or committed.
  - Move them into a gitignored `.env`.
  - Scan the **git history** for any committed key. If one is found, stop and tell Quinn which file and commit, without printing the key. Don't rewrite history yourself.
- **Preserve everything.** Restructure and migrate; don't delete. Old files move to `archive/` with a mapping from old paths to new.
- **No result-driven changes.** If a fix changes a result, log the fix, the change and the reason before looking at whether the change is "good".
- Commit in small, named steps, with tests passing at every commit.

## Work (in order)

### 1. Audit
Write an inventory of every artefact: what it is, what produces it, what consumes it, and whether it is reproducible from upstream.
- Identify every place where a number enters the model without a traceable source. This becomes the gap list.
- Identify every structural choice made after seeing an outcome (e.g. `use_trend`, debate-settled structures). These are deviations to register in step 6.

### 2. Raw layer: capture the rawest material
- **Sources.** For every source cited anywhere in the project (ledgers, `sourcing/`, `research/*/claims.csv`):
  - fetch and archive the original (PDF, HTML as SingleFile or WARC);
  - record the URL, retrieval timestamp, SHA-256, file path and, where possible, a Wayback/archive.org snapshot URL.
  - Paywalled or unreachable sources are recorded as such, with whatever is held locally.
- **Trade data.** Store the raw API responses (Comtrade, Census, Comext, GACC, e-Stat, Korea Customs) exactly as received, hashed. Where only processed files exist, re-pull if the pull scripts allow; otherwise mark them "processed-only".
- **Bill texts.** Store them as govinfo XML (or the best available official text), hashed.
- **The raw layer is immutable.** Nothing downstream edits it.

### 3. Evidence database
Build a **DuckDB** database (with Parquet exports), with schemas enforced by **pandera** or **pydantic**:
- **`sources`:** id, citation (CSL JSON), URL, retrieved_at, sha256, archive path, archive URL, access status, provenance type (official / independent / third-party commercial / unclear or leaked).
- **`evidence`:** one row per extracted claim.
  - Fields: source_id, locator (page, figure or table, and character offsets where possible), verbatim quote, quantity, value, low, high, unit (validated with **pint**), uncertainty type, grade, extractor, verifier, verification status, and notes.
  - Migrate **every** existing claim (pair ledgers, `sourcing/*.csv`, `research/Q*/claims.csv`).
  - Re-check each claim's quote against its archived source **automatically** where text is extractable, and flag mismatches.
- **`parameters`:** every model parameter.
  - Fields: id, description, unit, distribution family and arguments, support, uncertainty class (aleatory / epistemic / structural / scenario), grade, owner, version.
- **`derivations`:** how each parameter's distribution is computed from evidence. This is code, not prose: a function taking evidence ids and returning the distribution, with the method named (pooling, bounding, transformation, elicitation, or explicit judgement with reason). **No parameter may be set by hand in a config.**
- **`runs`:** run id, git SHA, config hash, parameter-table version, seeds, environment lock hash, start and end times, and the path to the per-draw outputs.
- **`outputs`:** per-draw results as Parquet, keyed to runs. Summary tables are views computed from these, never stored by hand.
- A **data dictionary** for every table and column.

### 4. Pipeline
- Express the whole chain as one **Snakemake** (or DVC) workflow: raw → evidence → parameters → model runs → sensitivity → backtests → figures and tables.
- Pin the environment with **uv** (lockfile). Optionally add a Dockerfile.
- **One command** reproduces the canonical results from the raw layer. Document it in the README.
- Every figure and table carries the run id and git SHA it came from.

### 5. Code quality and verification
- Tests: **pytest** throughout.
  - **Hypothesis** property tests for model invariants: monotonicity, conservation, zero cuts give zero delay, bounds.
  - **Regression snapshot tests** on the canonical outputs.
  - **Unit-consistency checks** with pint.
- **ruff** and **mypy** clean on the model and pipeline code.
- Add a local `make check` (or equivalent) that runs lint, types, tests and a small replication run.

### 6. Pre-registration and decision log
- Create `analysis_plan` (in the database or a versioned YAML), defining for each headline claim:
  - the outcome;
  - the scenario slices (fold/hold, reallocation, p, operating point);
  - the robustness rule;
  - the reporting thresholds.
- Freeze it with a hash. Future changes are logged as **deviations**, with date, reason, and whether results were seen first.
- Register the post-outcome choices found in step 1 as past deviations.

### 7. Validation scaffolding
Build harnesses, not new mechanisms:
- **Backtests as calibration.** A common interface for the SMIC, YMTC, gallium and magnet episodes. Each episode defines its observed data and a discrepancy measure.
  - Implement **history matching** (implausibility cut-offs), or **ABC**, to show which parameter regions are consistent with each episode.
  - Use **held-out evaluation**: calibrate on some episodes and score the others with a proper scoring rule.
  - Report results; don't adopt the calibrated parameters into the default without logging a deviation.
- **Prior predictive checks** on the baseline: do baseline draws reproduce known 2023–26 observables?
- **Value of information.** Implement **EVPPI** (a regression-based estimator on the existing draws) for the headline decision-relevant outputs. Output a ranked list of what is worth learning, to set interview priorities alongside Sobol.
- **Pre-registered forecasts.** Draft 5–10 near-term, checkable forecasts the model implies, resolving within 3–12 months (e.g. SMIC advanced capacity, CXMT HBM ramp, Nvidia China revenue, licensing decisions). Store them with resolution criteria and dates, so they can be scored later.
- **Audit sample.** Draw a random sample of evidence rows, stratified by grade. Write `audit_protocol` so that someone other than the original verifier can re-check them against archived sources. Run the check with a fresh agent, and record the error rate.
- **Expert elicitation package** for the grade-D parameters that matter most by EVPPI (expected: p, fold depth and probabilities, drift rates):
  - a protocol following **Cooke's classical model**, including calibration questions with known answers;
  - the questionnaire;
  - scoring code.

  Don't send it.

### 7b. Reconciliation
Where the model overlaps independent estimates (CTS's installed base and lithography ceilings, Epoch's stock estimates, SemiAnalysis capacity figures), compute the comparison, and record and explain the differences.

### 8. Documentation
- **ODD protocol** (Overview, Design concepts, Details) for the model.
- A **model card**: purpose, scope, intended use, known limitations, validation status.
- An **assumption register** generated from the `parameters` and `derivations` tables, not written by hand.
- A **Quarto** report that renders the headline results and every check from the database. Every number in it is computed, and nothing is pasted.

### 9. Conventions for all future agents
Write `CONVENTIONS.md`: the binding rules every future model phase and research brief must follow. At minimum:
- **Research agents** ingest claims via a provided script into the `evidence` table, each with an archived source. They don't write findings only to markdown.
- **Parameters change only through `derivations`.**
- **Every run is registered.** Results are read from the outputs table.
- **Structural changes are logged** against the analysis plan.
- **Secrets** are handled as above.
- **The pipeline must stay one command.**

Provide the ingest script and a template for future research briefs that uses it.

## Outputs
- The restructured repository, with `archive/` and a mapping from old paths to new.
- The DuckDB database and Parquet exports, with the data dictionary.
- The Snakemake/DVC pipeline, the uv lockfile and the one-command README.
- The tests, `make check`, and the regression snapshots.
- `analysis_plan` with its deviation log.
- The validation outputs: history-matching/ABC results, held-out scores, prior predictive checks, the EVPPI ranking, the pre-registered forecasts, the audit results with error rate, the elicitation package, and the reconciliation table.
- The ODD document, the model card, the generated assumption register, and the Quarto report.
- `CONVENTIONS.md`, the ingest script and the brief template.
- **`REORG_STATUS.md`**:
  - what was done and what wasn't;
  - whether the canonical results reproduced exactly, and if not, why;
  - the gap list (numbers with no traceable source), ranked by EVPPI;
  - the audit error rate;
  - the secret-scan result;
  - questions for Quinn.

## Stop conditions
Stop and report rather than proceeding if:
- a committed secret is found in git history;
- the canonical results can't be reproduced and the cause isn't a clear bug;
- a migration would lose information.
