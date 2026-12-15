"""Build the evidence database: DuckDB at evidence/match.duckdb, Parquet exports in evidence/parquet/.

Loads, after validating each against its pandera schema (pipeline.evidence.schema):
  sources (+ the raw layer's archive record), evidence, quote_checks, parameters, derivations, parameter_history, runs,
  legacy_row_map, raw_files (every raw manifest), and the analysis plan and its deviation log when present;
and exposes the per-draw outputs of every run as views over their Parquet files (outputs, draw_parameters, draw_info,
robustness_draws). Summary tables are views computed from the draws (headline_summary), never stored by hand.
Also loads, when present, the results the report reads (so every number in it comes from the database): the evidence audit
(audit_verdicts, audit_results), the validation results (history_matching, heldout_scores, headline_under_calibration, headline_calibrated, calibration_weights, calibration_promotion,
constrained_parameters, prior_predictive, reconciliation, variance_share*, voi_*, worth_learning, *_by_voi), the registered
forecasts and their scores, the reproduction comparisons (reproduction), the SMIC backtest scores of every backtest run
(smic_backtest_scores), and views over every run's ROBUSTNESS.csv (robustness) and phase-6 summary and sensitivity
files (headline_grid6, mechanism_effects6, robustness_verdicts, robustness_floors, p6_morris, p6_sobol; a view is skipped while no run
has the file), and the robustness specs' classes (spec_classes).
Cross-table checks: every cited source exists; every derivation's parameter and evidence exist; every output's run is registered.

Usage: python -m pipeline.evidence.build_db
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import duckdb
import pandas as pd
import yaml

from . import schema
from .visibility import internal_ids, public_rows

ROOT = Path(__file__).resolve().parents[2]
TABLES = ROOT / "evidence" / "tables"
DB = ROOT / "evidence" / "match.duckdb"
PARQUET = ROOT / "evidence" / "parquet"


def export_parquet(con, tables: dict, dest: Path, register: Path | None = None) -> None:
    """Each table to dest/<name>.parquet. D-HC-E1-04: the exports (shipped in the data release) leave out the internal-use sources'
    rows (evidence/tables/internal_sources.csv; pipeline.evidence.visibility); the local DuckDB keeps them for the derivations.
    D-RS-TX-05 C.5: every table is filtered and redacted in memory first; if an evidence row to be exported has an identity hit or a
    long transcript span, or the export would quote more of the transcript than the cap, IdentityLeak is raised and nothing is
    written."""
    from .visibility import NON_RELEASE, REGISTER, Detector, IdentityLeak, export_guard, internal_content_ids, redact

    src, ev = internal_ids(tables["evidence"], register or REGISTER) if "evidence" in tables else (set(), set())
    ev = ev | internal_content_ids()  # D-RS-TX-01b: public-source rows listed for internal content
    if "evidence" in tables:  # D-RS-TX-04c: superseded rows of registered sources, any visibility
        from .visibility import history_ids

        ev = ev | history_ids(tables["evidence"], register or REGISTER)
    det = Detector(tables["evidence"], register or REGISTER) if "evidence" in tables else None  # fails closed (D-RS-TX-01g)
    withheld, outs = [], {}
    for name, df in tables.items():
        out = public_rows(df, src, ev)
        if det is not None and name != "evidence":  # D-RS-TX-01d/g: export-only cell redaction of interview content
            out, w = redact(out, det, name)
            withheld += w
        outs[name] = out
    if det is not None:
        bad = export_guard(outs, det)
        if bad:
            raise IdentityLeak("export refused, nothing written (D-RS-TX-05 C.5): " + "; ".join(bad))
    dest.mkdir(parents=True, exist_ok=True)
    for name, df in tables.items():
        out = outs[name]
        if out is df or (len(out) == len(df) and out.equals(df)):
            con.execute(f"COPY {name} TO '{dest / (name + '.parquet')}' (FORMAT PARQUET, COMPRESSION ZSTD)")
            continue
        con.register("tmp_pub", out)
        con.execute(f"COPY (SELECT * FROM tmp_pub) TO '{dest / (name + '.parquet')}' (FORMAT PARQUET, COMPRESSION ZSTD)")
        con.unregister("tmp_pub")
    if det is not None:  # the withheld cells by table / key / column, for the release notes
        pd.DataFrame(withheld, columns=["table", "key", "column"]).to_csv(dest / "withheld_cells.csv", index=False)
        stamp = dest / NON_RELEASE
        if not det.release_ok:
            stamp.write_text(
                "Built without the internal transcript (not configured on this machine, or MATCH_ALLOW_NO_TRANSCRIPT=1): not for release "
                "(D-RS-TX-01g, D-RS-RELCLEAN-02a).\n"
            )
        elif stamp.exists():
            stamp.unlink()


def _read(p: Path) -> pd.DataFrame:
    return pd.read_csv(p, dtype=str, keep_default_na=False)


def _num(df: pd.DataFrame, cols: list[str], kind: str = "float") -> pd.DataFrame:
    for c in cols:
        df[c] = pd.to_numeric(df[c].replace("", None)) if kind == "float" else df[c].astype(int)
    return df


def load_tables() -> dict[str, pd.DataFrame]:
    """Every table and result file the database holds, validated against its schema."""
    t: dict[str, pd.DataFrame] = {}
    from .source_corrections import corrected  # the registry with its corrections (source_corrections.csv) applied

    s = _num(corrected(_read(TABLES / "sources.csv"), TABLES), ["cited_by_count"], "int")
    t["sources"] = schema.Sources.validate(s)
    arch = ROOT / "raw" / "manifests" / "sources.csv"
    if arch.exists():
        a = _read(arch)
        a = a.rename(columns={"warc": "warc_path"})
        a["bytes"] = a["bytes"].replace("", "0").astype(int)
        a["http_status"] = pd.to_numeric(a["http_status"].replace("", None))
        t["archive"] = schema.Archive.validate(a[[c for c in schema.Archive.to_schema().columns]])
    e = _read(TABLES / "evidence.csv")
    t["evidence_status"] = schema.EvidenceStatus.validate(evidence_status(e))
    if (TABLES / "verification_results.csv").exists():
        t["verification_results"] = schema.VerificationResults.validate(_read(TABLES / "verification_results.csv"))
    e = _num(e, ["value", "low", "high"])
    e["legacy_row"] = e.legacy_row.astype(int)
    e["unit_valid"] = e.unit_valid.map({"True": True, "False": False})
    t["evidence"] = schema.Evidence.validate(e)
    qc = ROOT / "build" / "quote_checks.csv"
    if qc.exists():
        q = _num(_read(qc), ["similarity", "char_start", "char_end"])
        t["quote_checks"] = schema.QuoteChecks.validate(q)
    p = _read(ROOT / "build" / "parameters.csv")
    p["row"] = p.row.astype(int)
    t["parameters"] = schema.Parameters.validate(p)
    d = _read(ROOT / "build" / "derivations_evaluated.csv")
    d["reproduces_legacy"] = d.reproduces_legacy.map({"True": True, "False": False})
    d["traceable"] = d.traceable.map({"True": True, "False": False})
    t["derivations"] = schema.Derivations.validate(d)
    t["parameter_history"] = _read(TABLES / "parameter_history.csv")
    t["runs"] = schema.Runs.validate(_read(TABLES / "runs.csv"))
    t["run_roles"] = schema.RunRoles.validate(_read(TABLES / "run_roles.csv"))
    t["legacy_row_map"] = _read(TABLES / "legacy_row_map.csv")
    # the research handoffs' proposals, and the interview targets and open questions, where present
    for name in ("proposals", "interview_targets", "open_questions"):
        if (TABLES / f"{name}.csv").exists():
            t[name] = _read(TABLES / f"{name}.csv")
    raws = []
    for m, path_col in (
        ("raw/bills/MANIFEST.csv", "file"),
        ("raw/manifests/trade.csv", "path"),
        ("raw/manifests/legacy.csv", "path"),
        ("raw/manifests/sources.csv", "archive_path"),
    ):
        f = ROOT / m
        if f.exists():
            df = _read(f)
            raws.append(pd.DataFrame(dict(manifest=m, path=df[path_col], sha256=df.get("sha256", ""), bytes=df.get("bytes", ""))))
    t["raw_files"] = pd.concat(raws, ignore_index=True)
    plan = ROOT / "analysis_plan" / "analysis_plan.yaml"
    if plan.exists():
        y = yaml.safe_load(plan.read_text())
        t["analysis_plan_claims"] = pd.DataFrame([dict(claim_id=c["id"], definition=json.dumps(c, ensure_ascii=False)) for c in y.get("claims", [])])
        dev = ROOT / "analysis_plan" / "deviations.yaml"
        if dev.exists():
            t["deviations"] = pd.DataFrame(yaml.safe_load(dev.read_text()).get("deviations", [])).astype(str)
    t.update(load_results())
    return t


def evidence_status(e: pd.DataFrame) -> pd.DataFrame:
    """Each row's verification status as read in force (D-RS-VER-01 2, -02a 1: pipeline.evidence.inforce.status_in_force over
    evidence/tables/verification_results.csv), with the verifier, reason and locator_checked of the line it reads. `e` is the
    evidence table as read (strings), so the row digests are the verifier's. 'verified' means copy intact, quote present and
    value present within the declared precision (or exempt / no number); the locator was confirmed only when locator_checked
    (D-RS-VER-02a 7)."""
    from .inforce import consistent_line, status_in_force
    from .verify import load_results, row_digest

    R = load_results(TABLES / "verification_results.csv")
    st = status_in_force(e, R)
    read: dict[str, pd.Series] = {}
    if len(R):
        own = dict(zip(e.evidence_id, e.verification_status))
        cand = R[[own.get(i) == "unverified" for i in R.evidence_id]]
        cand = cand[[consistent_line(x.result, x.status, x.verifier, x.copy_sha256, x.decision) for x in cand.itertuples()]]
        dig = {r.evidence_id: row_digest(r) for _, r in e[e.evidence_id.isin(set(cand.evidence_id))].iterrows()}
        for x in cand.itertuples():
            if dig.get(x.evidence_id) == x.row_sha256:
                read[x.evidence_id] = x
    out = pd.DataFrame(dict(evidence_id=e.evidence_id, verification_status=e.verification_status, status_in_force=e.evidence_id.map(st)))
    out["verifier_in_force"] = [read[i].verifier if i in read else "" for i in out.evidence_id]
    out["verification_reason"] = [read[i].reason if i in read else "" for i in out.evidence_id]
    out["locator_checked"] = [bool(i in read and str(read[i].locator_check).startswith("pass")) for i in out.evidence_id]
    return out


def load_results() -> dict[str, pd.DataFrame]:
    """Validation and reproduction results (CSV and YAML written by the pipeline), loaded as they are."""
    t: dict[str, pd.DataFrame] = {}
    res, aud = ROOT / "validation" / "results", ROOT / "validation" / "audit"
    if (aud / "verdicts.csv").exists() and (aud / "sample.csv").exists():
        sample = pd.read_csv(aud / "sample.csv", dtype=str, keep_default_na=False)
        keep = [c for c in ("audit_id", "evidence_id", "stratum", "grade", "collection") if c in sample.columns]
        t["audit_verdicts"] = pd.read_csv(aud / "verdicts.csv", dtype=str, keep_default_na=False).merge(
            sample[keep], on=["audit_id", "evidence_id"], how="left"
        )
    if (aud / "results.csv").exists():
        t["audit_results"] = pd.read_csv(aud / "results.csv")
    # the census of load-bearing rows and the fresh audit of the rest
    for name, f in (
        ("census_results", ROOT / "validation" / "census" / "results.csv"),
        ("audit_phase7_results", ROOT / "validation" / "audit_phase7" / "results.csv"),
    ):
        if f.exists():
            t[name] = pd.read_csv(f)
    for name in (
        "history_matching",
        "heldout_scores",
        "headline_under_calibration",
        "headline_calibrated",
        "calibration_weights",
        "calibration_promotion",
        "constrained_parameters",
        "prior_predictive",
        "reconciliation",
        "variance_share",
        "variance_share_detail",
        "variance_share_groups",
        "voi_decisions",
        "voi_groups",
        "voi_structural",
        "voi_conditional",
        "voi_groups_conditional",
        "elicitation_targets",
        "open_questions_by_voi",
        "interview_targets_by_voi",
        "forecast_scores",
    ):
        if (res / f"{name}.csv").exists():
            t[name] = pd.read_csv(res / f"{name}.csv")
    if (res / "worth_learning.csv").exists():
        t["worth_learning"] = pd.read_csv(res / "worth_learning.csv")
    sc = ROOT / "validation" / "robustness" / "spec_classes.csv"  # the robustness specs' classes (D-HC-11)
    if sc.exists():
        t["spec_classes"] = pd.read_csv(sc, dtype=str, keep_default_na=False)
    fc = ROOT / "validation" / "forecasts.yaml"
    if fc.exists():
        doc = yaml.safe_load(fc.read_text())
        reg: dict[str, dict] = {i: r for r in doc.get("registrations") or [] for i in r["forecasts"]}  # later registrations: their own dates and commits
        t["forecasts"] = pd.DataFrame(
            [
                dict(
                    forecast_id=f["id"],
                    statement=f["statement"],
                    kind=f["kind"],
                    model_quantity=f["model_quantity"],
                    q05=(f.get("predictive") or {}).get("q05"),
                    q25=(f.get("predictive") or {}).get("q25"),
                    q50=(f.get("predictive") or {}).get("q50"),
                    q75=(f.get("predictive") or {}).get("q75"),
                    q95=(f.get("predictive") or {}).get("q95"),
                    probability=f.get("probability"),
                    resolution=f["resolution"],
                    resolution_date=f["resolution_date"],
                    scoring=f["scoring"],
                    created=(reg[f["id"]] if f["id"] in reg else doc)["created"],
                    model_commit=(reg[f["id"]] if f["id"] in reg else doc)["model_commit"],
                )
                for f in doc["forecasts"]
            ]
        )
    rep = []
    # the committed comparison reports only (build/ is not committed, so a clone would build another table; FIX-018): the
    # reorganisation's, and the pipeline's (workflow/Snakefile writes them to validation/reproduction/)
    for d in (ROOT / "docs" / "reorg" / "reproduction", ROOT / "validation" / "reproduction"):
        for f in sorted(d.glob("*.csv")) if d.exists() else []:
            rep.append(pd.read_csv(f, dtype=str, keep_default_na=False).assign(comparison=f.stem))
    if rep:
        t["reproduction"] = pd.concat(rep, ignore_index=True).drop_duplicates(["comparison", "file"], keep="last")
    smic = [pd.read_csv(f).assign(run_id=f.parent.name) for f in sorted((ROOT / "runs").glob("*/smic_backtest6_scores.csv"))]
    if smic:
        t["smic_backtest_scores"] = pd.concat(smic, ignore_index=True)
    return t


def check_keys(con: duckdb.DuckDBPyConnection) -> list[str]:
    """Foreign-key and reproduction problems in the built database, one message per failing check."""
    problems = []
    q = {
        "evidence cites a missing source": "SELECT count(*) FROM evidence WHERE source_id <> '' AND source_id NOT IN (SELECT source_id FROM sources)",
        "derivation for a missing parameter": "SELECT count(*) FROM derivations WHERE param_id NOT IN (SELECT param_id FROM parameters)",
        "parameter without a derivation": "SELECT count(*) FROM parameters WHERE param_id NOT IN (SELECT param_id FROM derivations)",
        "derivation reads a missing evidence row": """SELECT count(*) FROM (SELECT unnest(string_split(evidence_ids, ';')) AS e FROM derivations WHERE evidence_ids <> '')
                                                      WHERE e NOT IN (SELECT evidence_id FROM evidence)""",
        "derivation does not reproduce the canonical values": "SELECT count(*) FROM derivations WHERE NOT reproduces_legacy",
        "a run role names an unregistered run": "SELECT count(*) FROM run_roles WHERE run_id NOT IN (SELECT run_id FROM runs)",
    }
    for label, sql in q.items():
        n = (con.execute(sql).fetchone() or (0,))[0]
        if n:
            problems.append(f"{label}: {n}")
    try:
        n = (con.execute("SELECT count(*) FROM (SELECT DISTINCT run_id FROM outputs) WHERE run_id NOT IN (SELECT run_id FROM runs)").fetchone() or (0,))[0]
        if n:
            problems.append(f"outputs of an unregistered run: {n}")
    except duckdb.Error:
        pass
    return problems


VIEWS = {
    # The canonical run now: the latest run given the role (by the owner's decision, or the pipeline's run of the current inputs)
    "canonical_run": "SELECT run_id, since, decided_by FROM run_roles WHERE role = 'canonical' ORDER BY seq DESC LIMIT 1",
    # Per-draw outputs of every run that has them (pipeline.runs.outputs)
    "outputs": "SELECT * FROM read_parquet('{root}/runs/*/outputs/draws.parquet', union_by_name=true)",
    "draw_parameters": "SELECT * FROM read_parquet('{root}/runs/*/outputs/draw_parameters.parquet', union_by_name=true)",
    "draw_info": "SELECT * FROM read_parquet('{root}/runs/*/outputs/draw_info.parquet', union_by_name=true)",
    "robustness_draws": "SELECT * FROM read_parquet('{root}/runs/*/outputs/robustness_draws.parquet', union_by_name=true)",
    # The headline table computed from the draws: quantiles (linear interpolation, as numpy) and the shares over 1/3/6/12 months, a
    # value within the model's tie tolerance of a threshold not counting as over it (FIX-025; model.share_tie_tol)
    "headline_summary": """
        SELECT run_id, slice, allied, retaliation, series, q_since_cut, count(*) AS n,
               quantile_cont(value, 0.05) AS p05, quantile_cont(value, 0.25) AS p25, quantile_cont(value, 0.5) AS p50,
               quantile_cont(value, 0.75) AS p75, quantile_cont(value, 0.95) AS p95, avg(value) AS mean,
               avg(CASE WHEN value > 1 + {tie} THEN 1.0 ELSE 0.0 END) AS share_over_1, avg(CASE WHEN value > 3 + {tie} THEN 1.0 ELSE 0.0 END) AS share_over_3,
               avg(CASE WHEN value > 6 + {tie} THEN 1.0 ELSE 0.0 END) AS share_over_6, avg(CASE WHEN value > 12 + {tie} THEN 1.0 ELSE 0.0 END) AS share_over_12
        FROM outputs GROUP BY ALL""",
    # The evidence in force: every row that no later row supersedes (corrections are new rows naming the old one, CONVENTIONS.md 1)
    "evidence_current": """SELECT * FROM evidence WHERE evidence_id NOT IN (
        SELECT json_extract_string(legacy_fields, '$.supersedes') FROM evidence
        WHERE origin = 'ingested' AND coalesce(json_extract_string(legacy_fields, '$.supersedes'), '') <> '')""",
    # Evidence with its source and the raw layer's archive record and quote check
    "evidence_full": """
        SELECT e.*, s.kind AS source_kind, s.url AS source_url, s.provenance_type AS source_provenance, s.csl_json
               {archive_cols} {quote_cols}
        FROM evidence e LEFT JOIN sources s USING (source_id) {archive_join} {quote_join}""",
    # Every run's claim robustness table (ROBUSTNESS.csv; columns differ by phase, so union by name), with its run id
    "robustness": """SELECT regexp_extract(filename, 'runs/([^/]+)/ROBUSTNESS', 1) AS run_id, * EXCLUDE (filename)
                      FROM read_csv_auto('{root}/runs/*/ROBUSTNESS.csv', union_by_name=true, filename=true, sample_size=-1)""",
    # The model's own phase-6 summary tables, by run (for the slices without per-draw files) and its sensitivity results. Later
    # runs add the columns cert and cert_bounding to headline_grid6 (the certification scenario of each row), so union by name.
    "headline_grid6": """SELECT regexp_extract(filename, 'runs/([^/]+)/', 1) AS run_id, * EXCLUDE (filename)
                          FROM read_csv_auto('{root}/runs/*/headline_grid6.csv', union_by_name=true, filename=true, sample_size=-1)""",
    # every run's richer verdicts and robust floors, where the run wrote them (D-HC-11; model.verdicts)
    "robustness_verdicts": """SELECT regexp_extract(filename, 'runs/([^/]+)/', 1) AS run_id, * EXCLUDE (filename)
                               FROM read_csv_auto('{root}/runs/*/ROBUSTNESS_VERDICTS.csv', union_by_name=true, filename=true, sample_size=-1)""",
    "robustness_floors": """SELECT regexp_extract(filename, 'runs/([^/]+)/', 1) AS run_id, * EXCLUDE (filename)
                             FROM read_csv_auto('{root}/runs/*/ROBUSTNESS_FLOORS.csv', union_by_name=true, filename=true, sample_size=-1)""",
    "mechanism_effects6": """SELECT regexp_extract(filename, 'runs/([^/]+)/', 1) AS run_id, * EXCLUDE (filename)
                              FROM read_csv_auto('{root}/runs/*/mechanism_effects6.csv', filename=true, sample_size=-1)""",
    "p6_morris": """SELECT regexp_extract(filename, 'runs/([^/]+)/', 1) AS run_id, * EXCLUDE (filename)
                     FROM read_csv_auto('{root}/runs/*/p6_morris.csv', filename=true, sample_size=-1, union_by_name=true)""",
    "p6_sobol": """SELECT regexp_extract(filename, 'runs/([^/]+)/', 1) AS run_id, * EXCLUDE (filename)
                    FROM read_csv_auto('{root}/runs/*/p6_sobol.csv', filename=true, sample_size=-1, union_by_name=true)""",
    # The assumption register: every parameter with its derivation
    "assumption_register": """
        SELECT p.param_id, p.context, p.block, p.unit_text, p.distribution, p.distribution_args, p.support, p.copula_group,
               p.uncertainty_class, p.grade, p.owner, d.method, d.function, d.evidence_ids, d.reason, d.traceable, p.description
        FROM parameters p JOIN derivations d USING (param_id)""",
}


def tie_tol() -> float:
    """The model's tolerance for ties at a threshold (configs/toy.yaml model.share_tie_tol; FIX-025)."""
    return float(yaml.safe_load(open(ROOT / "configs" / "toy.yaml"))["model"].get("share_tie_tol", 0.0))


def main() -> None:
    """Build the DuckDB evidence database from the tracked tables and results, with its views and key checks."""
    tables = load_tables()
    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()
    con = duckdb.connect(str(DB))
    for name, df in tables.items():
        con.register("tmp_df", df)
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM tmp_df")
        con.unregister("tmp_df")
    have_archive, have_quotes = "archive" in tables, "quote_checks" in tables
    for name, sql in VIEWS.items():
        sql = sql.format(
            root=ROOT,
            tie=repr(tie_tol()),
            archive_cols=", a.retrieved_at, a.sha256 AS archive_sha256, a.archive_path, a.archive_url, a.access_status" if have_archive else "",
            quote_cols=", q.status AS quote_status, q.similarity AS quote_similarity, q.char_start, q.char_end" if have_quotes else "",
            archive_join="LEFT JOIN archive a USING (source_id)" if have_archive else "",
            quote_join="LEFT JOIN quote_checks q USING (evidence_id)" if have_quotes else "",
        )
        try:
            con.execute(f"CREATE VIEW {name} AS {sql}")
        except duckdb.Error as e:
            print(f"view {name} not created: {e}")
    problems = check_keys(con)
    export_parquet(con, tables, PARQUET)
    counts = {n: (con.execute(f"SELECT count(*) FROM {n}").fetchone() or (0,))[0] for n in tables}
    con.close()
    print("tables:", counts)
    if problems:
        print("KEY CHECKS FAILED:", problems)
        sys.exit(1)
    print(f"database written: {DB.relative_to(ROOT)}; Parquet exports in {PARQUET.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
