"""Data dictionary of the evidence database, generated from the schemas (pipeline.evidence.schema) and the view definitions.

Writes evidence/dictionary.yaml (machine-readable) and docs/DATA_DICTIONARY.md (for people). Every table and column the
database holds is described once, in the schema; this only renders it.

Usage: python -m pipeline.evidence.dictionary
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import yaml

from . import schema

ROOT = Path(__file__).resolve().parents[2]

TABLES = [
    ("sources", schema.Sources, "evidence/tables/sources.csv (canonical; written by the migration and pipeline.evidence.ingest)"),
    ("archive", schema.Archive, "raw/manifests/sources.csv (pipeline.raw.fetch_sources, pipeline.raw.manifest)"),
    ("evidence", schema.Evidence, "evidence/tables/evidence.csv (canonical; migration, then pipeline.evidence.ingest)"),
    ("quote_checks", schema.QuoteChecks, "build/quote_checks.csv (pipeline.evidence.quote_check)"),
    ("verification_results", schema.VerificationResults, "evidence/tables/verification_results.csv (append-only; pipeline.evidence.verify)"),
    ("evidence_status", schema.EvidenceStatus, "build_db.evidence_status (evidence.csv read in force with verification_results.csv)"),
    ("parameters", schema.Parameters, "build/parameters.csv (pipeline.evidence.parameters_table, from evidence/tables/parameter_rows.csv)"),
    ("derivations", schema.Derivations, "build/derivations_evaluated.csv (pipeline.derivations.generate, from evidence/tables/derivations.csv)"),
    ("runs", schema.Runs, "evidence/tables/runs.csv (canonical, append-only; pipeline.runs.register)"),
    ("run_roles", schema.RunRoles, "evidence/tables/run_roles.csv (append-only; Quinn's decisions, pipeline.runs.register)"),
    ("outputs", schema.Outputs, "view over runs/*/outputs/draws.parquet (pipeline.runs.outputs)"),
]
OTHER = {
    "parameter_history": (
        "evidence/tables/parameter_history.csv (pipeline.derivations.history)",
        {
            "param": "Parameter name.",
            "commit": "Commit that introduced or changed it.",
            "date": "Commit date.",
            "subject": "Commit subject (the session and step).",
            "file": "Params file.",
            "event": "introduced / values changed / removed.",
            "value_low": "Low after the event.",
            "value_central": "Central after the event.",
            "value_high": "High after the event.",
        },
    ),
    "legacy_row_map": (
        "evidence/tables/legacy_row_map.csv (the migration)",
        {
            "legacy_file": "Legacy file.",
            "legacy_row": "Line in it (header = 1).",
            "evidence_ids": "Evidence ids it became (';').",
            "how": "migrated / duplicate of the combined ledger's row / one row per quantity / ...",
        },
    ),
    "proposals": (
        "evidence/tables/proposals.csv (pipeline.evidence.proposals build, from evidence/proposals/<block>.yaml)",
        {
            "proposal_id": "Proposal (block-P-number); a proposal with values is also an evidence row of that id.",
            "block": "Research block (Q1-Q7; Q6 is research/Q4/Q6).",
            "param": "Model parameter it proposes values for (existing or new), or a structural change in brackets.",
            "kind": "existing / new / keep / structural.",
            "p6_low": "Its values in the phase-6 canonical run (p6_central, p6_high likewise).",
            "proposed_low": "The handoff's proposed values (proposed_central, proposed_high).",
            "range_rule_alone": "What the range rule by itself would have allowed (CONVENTIONS.md 2), before decision 10.",
            "status": "proposed / adopted / rejected / deferred.",
            "status_reason": "Why.",
            "adopted_low": "The values adopted (adopted_central, adopted_high).",
        },
    ),
    "interview_targets": (
        "evidence/tables/interview_targets.csv (phase 7, A.2)",
        {
            "target_id": "Target.",
            "who": "Role or organisation.",
            "params": "Parameters they would narrow (';').",
            "voi_rank": "Rank by value of information (step D).",
        },
    ),
    "open_questions": (
        "evidence/tables/open_questions.csv (phase 7, A.2)",
        {
            "question_id": "Question.",
            "question": "The question.",
            "params": "Parameters it would narrow (';').",
            "voi_rank": "Rank by value of information (step D).",
        },
    ),
    "raw_files": (
        "union of the raw manifests",
        {"manifest": "Which manifest.", "path": "Repository path of the raw file.", "sha256": "Its SHA-256.", "bytes": "Size."},
    ),
    "draw_parameters": (
        "view over runs/*/outputs/draw_parameters.parquet",
        {"run_id": "Run.", "slice": "Slice.", "draw": "Draw index.", "<parameter>": "One column per drawn parameter: its value in that draw."},
    ),
    "draw_info": (
        "view over runs/*/outputs/draw_info.parquet",
        {
            "run_id": "Run.",
            "slice": "Slice.",
            "draw": "Draw index.",
            "<indicator>": "Regime, power-bound flags, whether each fold event happened, non-fab shares, the West stage that binds.",
        },
    ),
    "robustness_draws": (
        "view over runs/*/outputs/robustness_draws.parquet",
        {
            "run_id": "Run.",
            "draw": "Draw.",
            "bottleneck_mode": "min / ces / yield.",
            "spec": "Structural variant.",
            "<pair|measure|quarter>": "Relative delay (months) of a reported pair at a claim quarter.",
        },
    ),
    "analysis_plan_claims": (
        "analysis_plan/analysis_plan.yaml",
        {"claim_id": "Pre-registered claim.", "definition": "Its outcome, slices, robustness rule and thresholds (JSON)."},
    ),
    "deviations": (
        "analysis_plan/deviations.yaml",
        {
            "id": "Deviation id.",
            "date": "Date.",
            "change": "What changed.",
            "reason": "Why.",
            "results_seen_first": "Whether results were seen before the change.",
        },
    ),
}
# Results the report and model card read (pipeline.evidence.build_db, load_results): column names and types come from the database;
# the key columns are described here, the rest in the docstring of the module that writes the file.
RESULTS = {
    "audit_verdicts": (
        "validation/audit/verdicts.csv joined to validation/audit/sample.csv",
        "The independent audit's verdict on each sampled evidence row.",
        {
            "audit_id": "Audit row.",
            "evidence_id": "Evidence row audited.",
            "verdict": "correct / minor error / major error / unverifiable.",
            "finding": "What the auditor found.",
            "stratum": "Grade stratum of the sample (A, B, C, D, ungraded).",
        },
    ),
    "census_results": (
        "validation/census/results.csv (pipeline.validation.census score)",
        "Phase 7, C.1: the census of every load-bearing evidence row; error rates with Wilson 95% intervals, overall and by kind of row.",
        {},
    ),
    "audit_phase7_results": (
        "validation/audit_phase7/results.csv (pipeline.validation.audit_sample score --dir validation/audit_phase7)",
        "Phase 7, C.2: the fresh stratified audit of the evidence outside the census, after its corrections; error rates by stratum with Wilson 95% intervals.",
        {},
    ),
    "audit_results": (
        "validation/audit/results.csv (pipeline.validation.audit_sample score)",
        "Error rates by stratum with Wilson 95% intervals.",
        {
            "stratum": "Grade stratum, or all (unweighted / weighted by stratum size).",
            "error_rate": "Errors over verifiable rows.",
            "major_error_rate": "Major errors over verifiable rows.",
        },
    ),
    "history_matching": (
        "validation/results/history_matching.csv (pipeline.validation.calibrate)",
        "Draws not ruled out (implausibility under 3) by episode.",
        {"episode": "smic, ymtc, gallium, magnets.", "nroy_share": "Share of the prior's draws not ruled out."},
    ),
    "heldout_scores": (
        "validation/results/heldout_scores.csv (pipeline.validation.calibrate)",
        "Scores on one episode of the ensemble calibrated on another.",
        {"calibrated_on": "Episode used to weight the draws.", "scored_on": "Episode scored.", "skill": "1 - calibrated score / prior score."},
    ),
    "headline_under_calibration": (
        "validation/results/headline_under_calibration.csv (pipeline.validation.calibrate)",
        "The canonical headline reweighted by the NROY draws (diagnostic, not adopted).",
        {},
    ),
    "headline_calibrated": (
        "validation/results/headline_calibrated.csv (pipeline.validation.calibrated)",
        "D-HC-16 (D214): the prior headline and the calibrated reading beside it (YMTC likelihood on the china_soften factor, graded dip, weights per spec); the prior leads.",
        {
            "lead": "Which reading leads (prior until the registered promotion test says otherwise).",
            "section": "H1 (lead slice quantiles), claim (claim_assertion shares per spec and bottleneck rule), claim_min, ess, sensitivity.",
            "prior": "The canonical (unweighted) value.",
            "calibrated": "The same cell under the registered weights.",
            "calibrated_se": "sqrt(p (1 - p) / ESS) for a share.",
            "ess": "Effective sample size of the weights.",
            "episode_changed": "Whether the spec changes the YMTC replay (else its weights equal the default's).",
            "reads_service_loss": "Whether the spec's headline reads etch.service_loss, whose high end rests on the same record.",
        },
    ),
    "calibration_weights": (
        "validation/results/calibration_weights.csv (pipeline.validation.calibrated)",
        "Each spec and bottleneck rule's factor-only weight fit (intercept, slope of the fractional logistic), ESS and replay status.",
        {},
    ),
    "calibration_promotion": (
        "validation/results/calibration_promotion.csv (pipeline.validation.calibrated)",
        "The registered promotion test (D214): each unseen item (2027 forecasts, later logic or HBM episodes), its scores under the prior and the calibrated reading, and the cumulative verdict.",
        {},
    ),
    "constrained_parameters": (
        "validation/results/constrained_parameters.csv (pipeline.validation.calibrate)",
        "Parameters whose distribution the YMTC NROY set moves (KS test).",
        {},
    ),
    "prior_predictive": (
        "validation/results/prior_predictive.csv (pipeline.validation.prior_predictive)",
        "The prior ensemble against 2023-26 observables.",
        {"check": "Observable.", "observed": "Recorded value.", "pit": "Share of draws below it.", "verdict": "consistent / tension."},
    ),
    "reconciliation": (
        "validation/results/reconciliation.csv (pipeline.validation.reconcile)",
        "Model quantities against independent estimates (CTS, Epoch, SemiAnalysis).",
        {
            "quantity": "What is compared.",
            "independent_source": "Whose estimate.",
            "ranges_overlap": "Whether the model's 5-95% range and the estimate's range overlap.",
        },
    ),
    "variance_share": (
        "validation/results/variance_share.csv (pipeline.validation.evppi)",
        "Every drawn parameter by the share of the 16-quarter headline's variance it would explain if known (first-order; what the reorganisation called EVPPI).",
        {
            "param": "Parameter.",
            "variance_share": "Var(E[Y | x]) / Var(Y), cross-fitted splines.",
            "above_noise": "Above the 95th percentile of 40 permutations.",
        },
    ),
    "variance_share_detail": ("validation/results/variance_share_detail.csv (pipeline.validation.evppi)", "The variance share by output and parameter.", {}),
    "variance_share_groups": (
        "validation/results/variance_share_groups.csv (pipeline.validation.evppi)",
        "Groups' variance share as cross-validated explained variance (FIX-002).",
        {
            "group": "Parameter group (every drawn row in one), or the joint fit's total and remainder rows.",
            "share_additive": "The group's own additive splines.",
            "share_boosting": "The group's own gradient boosting.",
            "share_joint": "The group's part of one lasso fit on every row (shares add up to the total row).",
        },
    ),
    "voi_decisions": (
        "validation/results/voi_decisions.csv (pipeline.validation.voi)",
        "Decision-based EVPPI of every drawn parameter for each decision of the analysis plan (phase 7, D).",
        {
            "param": "Parameter.",
            "decision": "A claim assertion or the policy choice.",
            "evppi": "Expected loss avoided by learning the parameter (loss units of the decision).",
            "evpi": "The decision's EVPI.",
            "share_of_evpi": "EVPPI / EVPI.",
            "kind": "learnable / structural / aleatory.",
            "block": "Main block of the model.",
        },
    ),
    "voi_groups": (
        "validation/results/voi_groups.csv (pipeline.validation.voi)",
        "Group EVPPI of the model's main blocks and of each copula group's members, per decision, per compound decision (claims, policy) and their mean ('all (mean of claims and policy)', the ranking's measure).",
        {
            "share_of_evpi": "Group EVPPI / EVPI.",
            "floor_share": "The same with the group's rows permuted together (noise floor).",
            "above_noise": "share_of_evpi > floor_share.",
        },
    ),
    "voi_structural": (
        "validation/results/voi_structural.csv (pipeline.validation.voi)",
        "The sampler's factors and correlations (structural, not learnable) and each copula group's signal attributed to its members.",
        {},
    ),
    "voi_conditional": (
        "validation/results/voi_conditional.csv (pipeline.validation.voi)",
        "Phase 8 (Q96): each member of a copula group the plan holds fixed (china_soften), on its value with the group's shared component known (conditional EVPPI), per decision; and the shared component's own value per compound decision (role 'shared component').",
        {
            "copula_group": "The group held fixed.",
            "param": "Member (or the group's shared component).",
            "evppi": "EVPPI(member, shared component) - EVPPI(shared component), capped; for the shared component, its own EVPPI.",
            "factor_evppi": "EVPPI of the shared component alone.",
            "noise_floor_95": "95th percentile of the estimator on 40 permutations of a member, the shared component kept.",
            "role": "member / shared component.",
            "moves_decisions": "Member rows: False where no decision depends on the row (FIX-047).",
            "unread": "Member rows: why the run's config does not read the row ('' where it does; FIX-076).",
            "counted": "Member rows: share_of_evpi where above its noise floor on a read, decision-moving, untied row, else 0 (FIX-076); shared component: its compound share above the floor. Rank on this, never on evppi.",
        },
    ),
    "voi_groups_conditional": (
        "validation/results/voi_groups_conditional.csv (pipeline.validation.voi)",
        "Phase 8 (section 4.5): each main block's group EVPPI with a held-fixed copula group's shared component known (additive splines), per decision, per compound decision and their mean, beside its floor.",
        {
            "group": "Block (or the reallocation channels alone).",
            "given": "What is held fixed.",
            "share_of_evpi": "Conditional group EVPPI / EVPI.",
            "floor_share": "The same with the block's rows permuted together (noise floor).",
        },
    ),
    "elicitation_targets": (
        "validation/results/elicitation_targets.csv (pipeline.validation.elicitation_targets)",
        "Phase 8 (Q96): the elicitation targets by the questionnaire's selection rule on the current ranking, and the question that asks each.",
        {
            "param": "Parameter.",
            "rank_voi": "Rank by value of information.",
            "eligible": "Meets the selection rule.",
            "why_not": "Why a parameter above it in rank is not a target.",
            "target": "One of the targets.",
            "question_id": "The questionnaire's question for it ('' if none is written).",
            "leg": "1: ranked by value of information; 2: a question deciding between live specifications binding a headline cell (D-HC-38).",
            "decision": "Leg 2: the DECISIONS entries that put the question there.",
        },
    ),
    "worth_learning": (
        "validation/results/worth_learning.csv (pipeline.validation.voi)",
        "Every learnable parameter ranked by its value of information for the plan's decisions.",
        {
            "param": "Parameter.",
            "voi_score": "Mean over the two compound decisions (claims, policy) of EVPPI / EVPI, each counted above its noise floor.",
            "claims_share": "Share of the claim assertions' EVPI.",
            "policy_share": "Share of the policy choice's EVPI.",
            "variance_share": "Its variance share beside it.",
            "rank_voi": "Rank.",
        },
    ),
    "open_questions_by_voi": (
        "validation/results/open_questions_by_voi.csv (pipeline.validation.voi)",
        "The open questions of A.2 ranked by the value of information of the parameters they would narrow.",
        {},
    ),
    "interview_targets_by_voi": (
        "validation/results/interview_targets_by_voi.csv (pipeline.validation.voi)",
        "The interview targets of A.2, ranked likewise.",
        {},
    ),
    "forecasts": (
        "validation/forecasts.yaml (frozen; validation/forecasts.frozen.json)",
        "The registered forecasts, one row each.",
        {
            "forecast_id": "F1..F14 (F8-F14: the second registration, block FC).",
            "q50": "Predictive median (continuous).",
            "probability": "Predictive probability (binary).",
            "resolution_date": "When it resolves.",
        },
    ),
    "forecast_scores": (
        "validation/results/forecast_scores.csv (pipeline.validation.score_forecasts)",
        "Scores of resolved forecasts (CRPS, PIT, Brier, log).",
        {},
    ),
    "reproduction": (
        "docs/reorg/reproduction/*.csv and build/reproduction/*.csv (pipeline.runs.compare)",
        "File-by-file comparisons of runs with the reference run.",
        {
            "comparison": "Which comparison.",
            "file": "File in the run folder.",
            "status": "identical / differs / missing / new.",
            "explained_by": "The logged fix or setting that explains a difference ('' if unexplained).",
            "sha256_before_bb804ab": "validation/reproduction/b4_p6_before_after.csv: the file's sha256 in the run before commit bb804ab.",
            "sha256_after_b4": "validation/reproduction/b4_p6_before_after.csv: the file's sha256 after lane B4's change.",
            "identical": "validation/reproduction/b4_p6_before_after.csv: yes when the two hashes are equal.",
        },
    ),
    "spec_classes": (
        "validation/robustness/spec_classes.csv (pipeline.validation.spec_classes; DECISIONS.md D-HC-11)",
        "Every robustness specification classified, mechanically from analysis_plan/deviations.yaml and the specs' comments: live, superseded on evidence (left out of the live-set column only) or superseded on judgement.",
        {
            "spec": "Robustness specification (robustness_rule.specs).",
            "class": "live / superseded on evidence / superseded on judgement.",
            "deviation": "The deviation the class rests on.",
            "quote": "The clause read.",
            "basis": "The evidence markers the deviation cites.",
        },
    ),
    "smic_backtest_scores": (
        "runs/*/smic_backtest6_scores.csv (pipeline.validation.smic_backtest)",
        "SMIC backtest scores by variant, for every backtest run.",
        {"run_id": "Backtest run.", "variant": "Model variant.", "within_record_1_3_5": "Share of draws within the record's range."},
    ),
}
VIEWS = {
    "robustness": "Every run's ROBUSTNESS.csv (claim, bottleneck rule, specification, share of draws, verdict), with its run id; columns differ by phase.",
    "headline_grid6": "Every run's headline_grid6.csv: the model's own phase-6 summary by regime, policy, pair, series, quarter and slice (the slices without per-draw files); from phase 8b also by certification scenario (cert, with cert_bounding marking C-B-fast and C-A).",
    "robustness_verdicts": "Every run's ROBUSTNESS_VERDICTS.csv (model.verdicts; D-HC-11): per claim the plan's full-set verdict first, then robust_false and the two-sided reading, the binding specs, each certification scenario's reading and the live set's.",
    "robustness_floors": "Every run's ROBUSTNESS_FLOORS.csv (model.verdicts; D-HC-11): per size cell (measure, pair, quarter) the largest threshold robust and the smallest robust false, in every set, and the specs binding the threshold above the floor.",
    "mechanism_effects6": "Every run's mechanism_effects6.csv: paired effects of each structural variant on the same draws.",
    "p6_morris": "Every run's p6_morris.csv: Morris screening (mu*, sigma) by output and parameter.",
    "p6_sobol": "Every run's p6_sobol.csv: Sobol first- and total-order indices by output and parameter (created once a run has the file).",
    "headline_summary": "Quantiles (p05..p95, linear interpolation as numpy), mean and shares over 1/3/6/12 months, computed from `outputs` by run, slice, pair, series and quarter. Equals the model's headline_grid6.csv for the lead slice (tests/test_database.py).",
    "canonical_run": "The run that holds the role canonical now: the latest such row of run_roles.",
    "evidence_current": "The evidence in force: every evidence row that no later row supersedes (a correction names the row it supersedes; phase 7 decision 8).",
    "evidence_full": "evidence joined to its source, the raw layer's archive record and the quote check.",
    "assumption_register": "Every parameter with its distribution, class, grade and owner, joined to its derivation (method, function, evidence, reason). docs/ASSUMPTION_REGISTER.md is generated from it.",
}


def main() -> None:
    """Write evidence/dictionary.yaml and docs/DATA_DICTIONARY.md (generated output; the pipeline never reads the .md)."""
    y, md = render()
    (ROOT / "evidence" / "dictionary.yaml").write_text(y)
    (ROOT / "docs" / "DATA_DICTIONARY.md").write_text(md)
    print("evidence/dictionary.yaml, docs/DATA_DICTIONARY.md written")


def render() -> tuple[str, str]:
    """(dictionary.yaml text, DATA_DICTIONARY.md text), as main writes them."""
    out: dict = {"tables": {}, "views": VIEWS}
    for name, model, origin in TABLES:
        s = model.to_schema()
        out["tables"][name] = {
            "description": (model.__doc__ or "").strip(),
            "origin": origin,
            "columns": {
                c: {
                    "type": str(col.dtype),
                    "nullable": bool(col.nullable),
                    "unique": bool(col.unique),
                    "description": col.description or "",
                    "checks": [str(ch) for ch in (col.checks or [])],
                }
                for c, col in s.columns.items()
            },
        }
    for name, (origin, cols) in OTHER.items():
        out["tables"][name] = {"description": "", "origin": origin, "columns": {c: {"description": d} for c, d in cols.items()}}
    db = ROOT / "evidence" / "match.duckdb"
    con = duckdb.connect(str(db), read_only=True) if db.exists() else None
    for name, (origin, desc, cols) in RESULTS.items():
        dbcols = con.execute(f"DESCRIBE {name}").fetchall() if con is not None and name in {r[0] for r in con.execute("SHOW TABLES").fetchall()} else []
        columns = {c: {"type": typ, "description": cols.get(c, "")} for c, typ, *_ in dbcols} or {c: {"description": d} for c, d in cols.items()}
        out["tables"][name] = {"description": desc, "origin": origin, "columns": columns}
    if con is not None:
        con.close()
    y = yaml.safe_dump(out, sort_keys=False, allow_unicode=True, width=160)
    md = [
        "# Data dictionary",
        "",
        "Generated by `python -m pipeline.evidence.dictionary` from the schemas in `pipeline/evidence/schema.py`. Do not edit by hand.",
        "",
        "Database: `evidence/match.duckdb` (built by `python -m pipeline.evidence.build_db`); every table is also exported to `evidence/parquet/<table>.parquet`.",
        "",
    ]
    for name, t in out["tables"].items():
        md += [f"## `{name}`", "", t["description"], "", f"Origin: {t['origin']}", "", "| Column | Type | Description |", "|---|---|---|"]
        for c, col in t["columns"].items():
            typ = col.get("type", "")
            flags = ", ".join(f for f, on in (("unique", col.get("unique")), ("nullable", col.get("nullable"))) if on)
            checks = "; ".join(col.get("checks", []))
            md.append(f"| `{c}` | {typ}{' (' + flags + ')' if flags else ''} | {col['description']}{' Checks: ' + checks if checks else ''} |")
        md.append("")
    md += ["## Views", ""] + [f"- **`{k}`**: {v}" for k, v in VIEWS.items()] + [""]
    return y, "\n".join(md)


if __name__ == "__main__":
    main()
