"""Schemas of the evidence database, enforced with pandera.

Every table the database holds is defined here once, with a description for each column; the data dictionary
(evidence/dictionary.yaml, docs/DATA_DICTIONARY.md) is generated from these definitions by `python -m pipeline.evidence.dictionary`,
so the two cannot drift apart. Cross-table rules (foreign keys, a quote's offsets inside its archived text) are checked
by pipeline.evidence.build_db after loading.
"""

from __future__ import annotations

import json

import pandas as pd
import pandera.pandas as pa
from pandera.typing import Series

PROVENANCE = ["official", "independent", "third-party commercial", "unclear or leaked", "vendor"]
# "vendor" (D-RS-STG-01): an equipment maker (ASML, Cymer, Gigaphoton, Nikon, ...) or its staff on its own products' performance or
# service (its papers, patents, slides, job ads): interested, so not independent; the grade is unaffected.
GRADES = ["", "A", "B", "C", "D"]
# D-RS-STG-02 5 (SG-F02): the verification status of a row with no capture of its source, or whose quote is not located in the
# capture: machine-readable, and a derivation citing such a row is refused (pipeline.derivations.generate.evaluate)
NO_CAPTURE = "unverified: no capture"
# D-RS-PAY-01 3: the status of a row whose capture's payload is lost (in no store) and could not be re-captured with its quote and
# value; refused by the same gate
PAYLOAD_LOST = "unverified: payload lost"
REFUSED_STATUSES = (NO_CAPTURE, PAYLOAD_LOST)
# D-RS-PAY-05 1 (FB-PAY-01): read in force (never an own status) for the rows a registered ruling lists as checked
# by eye (pipeline.evidence.inforce.VISUAL_RULED); not refused, never 'verified'
VISUALLY_VERIFIED = "unverified: visually verified"
UNCERTAINTY_CLASSES = ["aleatory", "epistemic", "structural", "scenario", "definitional"]
METHODS = ["transformation", "bounding", "pooling", "elicitation", "judgement", "scenario definition", "definitional constant"]


def _is_json(s: Series[str]) -> Series[bool]:
    def ok(x: str) -> bool:
        if x == "":
            return True
        try:
            json.loads(x)
            return True
        except ValueError:
            return False

    return s.map(ok)


class Sources(pa.DataFrameModel):
    """One row per cited source: a URL, a local file in the repository, or a work cited by title only."""

    source_id: Series[str] = pa.Field(
        unique=True,
        str_matches=r"^(S|T|L)-[0-9a-f]{10}$",
        description="Stable id: S- + sha1 of the normalised URL, T- + sha1 of the title (no URL), L- + sha1 of the repository path.",
    )
    kind: Series[str] = pa.Field(
        isin=["url", "title", "local"], description="url (fetchable), title (cited without a URL) or local (a file in this repository)."
    )
    url: Series[str] = pa.Field(description="Normalised URL (lower-case host, no fragment or tracking parameters); empty unless kind = url.")
    url_as_cited: Series[str] = pa.Field(description="The URL as first written in the evidence.")
    domain: Series[str] = pa.Field(description="Host without www.")
    local_path: Series[str] = pa.Field(description="Repository path for kind = local.")
    title: Series[str] = pa.Field(description="Most frequent title the evidence gives this source.")
    source_type: Series[str] = pa.Field(description="Most frequent source type the evidence gives (news, filing, patent, ...), as written.")
    provenance_type: Series[str] = pa.Field(
        isin=PROVENANCE,
        description="official / independent / third-party commercial / unclear or leaked / vendor (verifier's label where given, else by source type and domain).",
    )
    csl_json: Series[str] = pa.Field(description="Citation in CSL JSON (id, type, title, URL, publisher).")
    first_cited_by: Series[str] = pa.Field(description="Evidence id that first cites the source.")
    cited_by_count: Series[int] = pa.Field(ge=1, description="Number of evidence rows citing it.")

    @pa.check("csl_json")
    def csl_is_json(cls, s: Series[str]) -> Series[bool]:
        return _is_json(s)

    class Config:
        strict = True


class Archive(pa.DataFrameModel):
    """The raw layer's record of each archived source (raw/manifests/sources.csv): what was fetched, when, and its hash."""

    source_id: Series[str] = pa.Field(unique=True, description="Source this capture belongs to.")
    retrieved_at: Series[str] = pa.Field(description="UTC time of the live fetch (ISO 8601).")
    http_status: Series[float] = pa.Field(nullable=True, description="HTTP status of the live fetch (empty if no response).")
    final_url: Series[str] = pa.Field(description="URL after redirects.")
    content_type: Series[str] = pa.Field(description="Content-Type as served.")
    bytes: Series[int] = pa.Field(ge=0, description="Size of the stored payload.")
    sha256: Series[str] = pa.Field(description="SHA-256 of the stored payload (empty if nothing was stored).")
    archive_path: Series[str] = pa.Field(description="Repository path of the stored payload (raw/sources/<id>/payload.*), or of the Wayback copy.")
    warc_path: Series[str] = pa.Field(description="WARC capture of the request and response.")
    archive_url: Series[str] = pa.Field(description="Closest existing Wayback Machine snapshot (nothing was submitted).")
    access_status: Series[str] = pa.Field(
        description="ok; archived copy from the Wayback Machine; blocked; paywalled or login required; not found; unreachable; too large."
    )

    class Config:
        strict = True


class Evidence(pa.DataFrameModel):
    """One row per extracted claim. Every legacy row is kept verbatim in legacy_fields; nothing was dropped in migration."""

    evidence_id: Series[str] = pa.Field(
        unique=True, description="Legacy id where one existed (P2S-001, W1-130, Q3-D-058, TD-004); else <file>-<row>[.<quantity>]."
    )
    origin: Series[str] = pa.Field(
        isin=["pair ledger", "trade-data ledger", "sourcing table", "research claim", "bill text comparison", "derived table row", "ingested"],
        description="Which part of the research record the claim comes from.",
    )
    collection: Series[str] = pa.Field(description="Research unit: pair1..pair4, TD, B1..B21, Q1..Q7, TEXT_DIFF, Q1-DRIFT/Q2-CLIFF/... for derived tables.")
    legacy_file: Series[str] = pa.Field(description="File the claim was migrated from (or ingest batch).")
    legacy_row: Series[int] = pa.Field(ge=1, description="Line of that file (header = line 1).")
    legacy_id: Series[str] = pa.Field(description="Id in the legacy file, if any.")
    source_id: Series[str] = pa.Field(description="Primary source (sources.source_id); empty for own reasoning with no source.")
    source_ids_extra: Series[str] = pa.Field(description="Other sources the row cites, ';'-separated.")
    source_title: Series[str] = pa.Field(description="Source title as written in the legacy row.")
    url: Series[str] = pa.Field(description="URL as written in the legacy row.")
    locator: Series[str] = pa.Field(description="Page, figure or table as given; character offsets of the quote are in quote_checks.")
    quote: Series[str] = pa.Field(description="Verbatim quote from the source, as extracted.")
    quote_en: Series[str] = pa.Field(description="English translation of a non-English quote, where given.")
    item: Series[str] = pa.Field(description="What the claim is about (item, subsystem, fab, topic), as written.")
    quantity: Series[str] = pa.Field(description="The quantity claimed (for sourcing tables: the model parameter it proposes values for).")
    value_text: Series[str] = pa.Field(description="Value as written (verbatim; ranges low|central|high for sourcing tables).")
    value: Series[float] = pa.Field(nullable=True, description="Point value, where the cell is a plain number.")
    low: Series[float] = pa.Field(nullable=True, description="Low end, where given.")
    high: Series[float] = pa.Field(nullable=True, description="High end, where given.")
    unit_text: Series[str] = pa.Field(description="Unit as written.")
    unit: Series[str] = pa.Field(description="The unit as a pint expression (pipeline.evidence.units), empty when not a unit.")
    unit_valid: Series[bool] = pa.Field(description="True when unit parses in the project's pint registry.")
    uncertainty_type: Series[str] = pa.Field(description="point / stated range / derived bound / derived / qualitative / date, as given.")
    as_of: Series[str] = pa.Field(description="Date the fact refers to (or the source date), as written.")
    grade: Series[str] = pa.Field(
        isin=GRADES, description="A-D; the lowest grade written in the legacy grade cell (A primary/recent/specific ... D assumption)."
    )
    grade_text: Series[str] = pa.Field(description="Grade cell verbatim.")
    source_type: Series[str] = pa.Field(description="Source type as written.")
    provenance: Series[str] = pa.Field(isin=PROVENANCE, description="Provenance of the source behind this claim.")
    extractor: Series[str] = pa.Field(description="Who extracted it (pair side, sourcing subagent, research team and round).")
    verifier: Series[str] = pa.Field(description="Who checked it in the legacy process.")
    verification_status: Series[str] = pa.Field(
        description="verified / corrected / rejected / upheld / downgraded / contested / retracted / unverified / unverified: no capture (NO_CAPTURE) / unverified: payload lost (PAYLOAD_LOST) / derived / superseded ..."
    )
    verifier_notes: Series[str] = pa.Field(description="Verifier's notes.")
    derivation: Series[str] = pa.Field(description="For a derived claim: how it was computed, as written.")
    depends_on: Series[str] = pa.Field(description="Evidence ids this claim relies on, ';'-separated.")
    notes: Series[str] = pa.Field(description="Notes.")
    legacy_fields: Series[str] = pa.Field(description="The full legacy row, verbatim, as JSON.")

    @pa.check("legacy_fields")
    def legacy_is_json(cls, s: Series[str]) -> Series[bool]:
        return _is_json(s)

    @pa.dataframe_check
    def low_le_high(cls, df):  # type: ignore[misc]
        return ~(df["low"].notna() & df["high"].notna() & (df["low"] > df["high"]))

    class Config:
        strict = True
        coerce = True


class QuoteChecks(pa.DataFrameModel):
    """Automatic re-check of each quote against the text of its archived source (pipeline.evidence.quote_check)."""

    evidence_id: Series[str] = pa.Field(unique=True, description="Evidence row checked.")
    source_id: Series[str] = pa.Field(description="Source whose archived text was searched.")
    text_basis: Series[str] = pa.Field(description="Which archived text: live payload, Wayback copy, research agent's saved excerpt, or none.")
    status: Series[str] = pa.Field(
        isin=["exact", "normalised", "fuzzy", "mismatch", "not checkable", "not a verbatim quote"],
        description="exact (verbatim), normalised (after whitespace/quote/case folding), fuzzy (similarity >= 0.85), mismatch, not checkable (no extractable text).",
    )
    similarity: Series[float] = pa.Field(nullable=True, ge=0, le=1, description="Best partial-match similarity (0-1).")
    char_start: Series[float] = pa.Field(nullable=True, description="Offset of the match in the extracted text.")
    char_end: Series[float] = pa.Field(nullable=True, description="End offset of the match.")
    note: Series[str] = pa.Field(description="Why a quote could not be checked, or what differed.")

    class Config:
        strict = True


class VerificationResults(pa.DataFrameModel):
    """The mechanical verifier's results (D-RS-VER-01, -02, -02a; pipeline.evidence.verify): one line per evidence row checked per
    pass, append-only. pipeline.evidence.inforce.status_in_force reads a row's last consistent line with its current digest; it
    lifts only a row whose own status is 'unverified'."""

    evidence_id: Series[str] = pa.Field(description="Evidence row checked.")
    row_sha256: Series[str] = pa.Field(str_matches=r"^[0-9a-f]{64}$", description="Digest of the row's checked fields (verify.row_digest).")
    result: Series[str] = pa.Field(isin=["PASS", "FAIL", "NOT CHECKABLE"], description="The checks' outcome.")
    status: Series[str] = pa.Field(
        isin=["verified", "unverified", "failed verification"],
        description="'verified' (PASS: copy intact, quote present, value within the declared precision or exempt), "
        "'failed verification' (a genuine failure, D-RS-VER-02), else 'unverified'.",
    )
    reason: Series[str] = pa.Field(description="Why a check failed, or the class of a re-classified failure.")
    basis: Series[str] = pa.Field(description="The copy read: an evkit capture, a corpus payload, or the source's archived copy.")
    copy_path: Series[str] = pa.Field(description="Path of the copy.")
    copy_sha256: Series[str] = pa.Field(description="sha256 of the copy as read (empty when there is none).")
    check_a: Series[str] = pa.Field(description="(a) copy intact and hashes matching the index and the row.")
    check_b: Series[str] = pa.Field(description="(b) quote found by evkit's locator (exact / normalised; CJK whitespace-free; pdftotext -layout).")
    quote_status: Series[str] = pa.Field(description="The locator's status.")
    quote_locator: Series[str] = pa.Field(description="Where the quote was found.")
    locator_check: Series[str] = pa.Field(description="The row's locator compared with where the quote is (pass / FAIL / n/a), corrected locator.")
    check_c: Series[str] = pa.Field(description="(c) value / low / high among the quote's numbers at the declared unit scale.")
    scale: Series[str] = pa.Field(description="The reading that matched (unit scale, transform, precision rule).")
    verifier: Series[str] = pa.Field(description="The registered verifier string.")
    decision: Series[str] = pa.Field(description="The decision the line was written under.")
    checked_at: Series[str] = pa.Field(description="UTC time of the check.")

    @pa.dataframe_check
    def status_matches_result(cls, df: pd.DataFrame) -> Series[bool]:
        return ((df.status != "verified") | (df.result == "PASS")) & ((df.status != "failed verification") | (df.result == "FAIL"))

    class Config:
        strict = True


class EvidenceStatus(pa.DataFrameModel):
    """Each evidence row's verification status as read in force (build_db.evidence_status; D-RS-VER-01 2, -02a 1, 7)."""

    evidence_id: Series[str] = pa.Field(unique=True, description="Evidence row.")
    verification_status: Series[str] = pa.Field(description="The row's own status.")
    status_in_force: Series[str] = pa.Field(description="The status read in force (the verifier's consistent line for an 'unverified' row).")
    verifier_in_force: Series[str] = pa.Field(description="The verifier of the line read, if any.")
    verification_reason: Series[str] = pa.Field(description="Its reason.")
    locator_checked: Series[bool] = pa.Field(
        description="True only when the row's page / sheet was compared and matched; 'verified' alone does not confirm the locator."
    )

    class Config:
        strict = True


class Parameters(pa.DataFrameModel):
    """Every model parameter row (params*/*.csv) and every parameter a backtest config overrides. Values come only from derivations."""

    param_id: Series[str] = pa.Field(unique=True, description="Parameter name; '<name>@<context>' for a backtest override of a main row.")
    name: Series[str] = pa.Field(description="Name the model reads.")
    context: Series[str] = pa.Field(description="main (configs/toy.yaml) or the backtest it belongs to (smic, ymtc, lightsrc).")
    file: Series[str] = pa.Field(description="The params CSV the row is generated into (or config:<path> for an override).")
    row: Series[int] = pa.Field(ge=0, description="Position in that file (0 for config overrides).")
    block: Series[str] = pa.Field(description="Model block.")
    description: Series[str] = pa.Field(description="The row's note: what it is, where it comes from, its change history.")
    unit_text: Series[str] = pa.Field(description="Unit as written in the params file.")
    unit: Series[str] = pa.Field(description="Unit as a pint expression.")
    unit_kind: Series[str] = pa.Field(description="What kind of quantity (share, rate, duration, count, ...).")
    distribution: Series[str] = pa.Field(
        isin=["fixed", "uniform", "PERT", "triangular", "split triangular", "categorical"],
        description="How the ensemble draws it (configs/toy.yaml stochastic: uniform default; triangular and split patterns).",
    )
    distribution_args: Series[str] = pa.Field(description="JSON: low, mode/central, high (strings as in the params file).")
    support: Series[str] = pa.Field(description="[low, high] the draw can take.")
    copula_group: Series[str] = pa.Field(description="Common-factor group it moves with (stochastic.common) and the sign, or empty.")
    uncertainty_class: Series[str] = pa.Field(
        isin=UNCERTAINTY_CLASSES,
        description="aleatory (event draws), epistemic (uncertain quantities), structural (categorical model choices), scenario (slice or policy definition), definitional (unit conversions, accounting constants).",
    )
    grade: Series[str] = pa.Field(
        isin=["A", "B", "C", "D", "none"],
        description="Evidence grade of the value: from the derivation's evidence (computed rows) or the grade the note states; none when nothing supports it.",
    )
    owner: Series[str] = pa.Field(description="Who last set the value (phase or session, from the note's change tags and RANGE_AUDIT).")
    placeholder: Series[str] = pa.Field(isin=["y", "n", ""], description="Legacy flag: y = placeholder.")
    ledger_id: Series[str] = pa.Field(description="Legacy ledger_id column (pair-ledger ids, trade:).")
    version: Series[str] = pa.Field(description="Parameter-table version: SHA-256 (first 12) of the generated parameter files.")

    class Config:
        strict = True
        coerce = True


class Derivations(pa.DataFrameModel):
    """How each parameter's values are computed from evidence: a named method and the function that implements it."""

    param_id: Series[str] = pa.Field(unique=True, description="Parameter derived.")
    method: Series[str] = pa.Field(
        isin=METHODS, description="transformation, bounding, pooling, elicitation, judgement, scenario definition or definitional constant."
    )
    function: Series[str] = pa.Field(description="module:function implementing it (pipeline.derivations).")
    evidence_ids: Series[str] = pa.Field(description="Evidence rows it reads or relies on, ';'-separated.")
    args: Series[str] = pa.Field(description="JSON arguments (for judgement: the values chosen, as strings).")
    reason: Series[str] = pa.Field(description="Why this method and these numbers.")
    value_low: Series[str] = pa.Field(description="Low the derivation returns (string, as written to the params file).")
    value_central: Series[str] = pa.Field(description="Central it returns.")
    value_high: Series[str] = pa.Field(description="High it returns.")
    reproduces_legacy: Series[bool] = pa.Field(description="True when the returned strings equal the params file the canonical runs used.")
    traceable: Series[bool] = pa.Field(description="True when at least one evidence row supports the value.")

    class Config:
        strict = True
        coerce = True


class Runs(pa.DataFrameModel):
    """Registered model runs."""

    run_id: Series[str] = pa.Field(unique=True, description="Run folder name under runs/.")
    role: Series[str] = pa.Field(description="canonical, reproduction, backtest, sensitivity, variant or historical.")
    command: Series[str] = pa.Field(description="Command that produced it.")
    git_sha: Series[str] = pa.Field(description="Commit of the code (the commit that recorded the run, for historical runs).")
    config_hash: Series[str] = pa.Field(description="SHA-256 (first 16) of the run's config.yaml.")
    param_table_version: Series[str] = pa.Field(description="SHA-256 (first 12) of the run's params_used.csv.")
    seeds: Series[str] = pa.Field(description="JSON of the seeds used (stochastic, morris, sobol).")
    env_lock_hash: Series[str] = pa.Field(
        description="SHA-256 (first 16) of uv.lock for runs made in the locked environment; legacy runs: the pip freeze of .venv."
    )
    started_at: Series[str] = pa.Field(description="Start time (from the folder name or the run log).")
    finished_at: Series[str] = pa.Field(description="Last file written.")
    outputs_path: Series[str] = pa.Field(description="Path of the per-draw outputs (Parquet) for this run, if any.")
    notes: Series[str] = pa.Field(description="What the run was for.")

    class Config:
        strict = True


class RunRoles(pa.DataFrameModel):
    """Which run holds which role, as decided (append-only; the latest row for a role holds)."""

    seq: Series[int] = pa.Field(ge=1, unique=True, description="Order in which the decisions were recorded.")
    run_id: Series[str] = pa.Field(description="Run (runs/<run_id>, registered in runs).")
    role: Series[str] = pa.Field(
        isin=["canonical", "reference"], description="canonical (the results reported) or reference (what pipeline runs are compared with)."
    )
    since: Series[str] = pa.Field(description="Date the role was given.")
    decided_by: Series[str] = pa.Field(description="Who decided it (Quinn's decision, or the pipeline for the canonical run of the current inputs).")
    note: Series[str] = pa.Field(description="Why.")

    class Config:
        strict = True
        coerce = True


class Outputs(pa.DataFrameModel):
    """Per-draw results in long form (Parquet, one file per run and table). Summary tables are views over these."""

    run_id: Series[str] = pa.Field(description="Run.")
    slice: Series[str] = pa.Field(description="p and operating-point slice (p-central_op-defect, ...).")
    draw: Series[int] = pa.Field(ge=0, description="Draw index (common random numbers: the same draw across pairs).")
    allied: Series[str] = pa.Field(description="Allied scenario (M, M-full, M-fold, ...).")
    retaliation: Series[str] = pa.Field(description="Retaliation (TC, TCf, R0, ...).")
    series: Series[str] = pa.Field(description="relative_installed, delay_china_installed, rest_loss, ...")
    q_since_cut: Series[int] = pa.Field(description="Quarters since the cut.")
    value: Series[float] = pa.Field(nullable=True, description="Value (months for delays; shares for losses).")

    class Config:
        strict = True
