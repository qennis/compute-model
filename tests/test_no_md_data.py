"""The official pipeline never reads data from .md files, and no evidence, source or derivation row cites a .md file as its source
(D-RS-HYG-02). Every number that reaches a parameter flows capture (raw/sources or an evkit payload, sha256) -> evidence row ->
derivation -> generate.

Two kinds of test per class:
- a strict test that nothing NEW appears: every .md path literal in the code is reviewed (allowed with a reason, or a recorded
  violation), and every row violation is in the recorded list validation/restructure/hygiene/MD_DATA_VIOLATIONS.csv;
- an xfail(strict=True) test that the recorded violations are gone: it fails (XFAIL) while they are in force, and turns into a
  failure (XPASS) once they are fixed, so the marker and the list are then removed (D-RS-HYG-02a lists them).
Regenerate the list (only when a fix removes violations): python validation/restructure/hygiene/md_violations.py
"""

from __future__ import annotations

import ast
import csv
import json
import re
from functools import cache
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "evidence" / "tables"
BASELINE = ROOT / "validation" / "restructure" / "hygiene" / "MD_DATA_VIOLATIONS.csv"
CODE_ROOTS = ("pipeline", "model", "grid")
PATHLIKE = re.compile(r"[\w./*<>{}~-]*\.md(#.*)?")  # a string literal that is a .md path (or a glob, or a suffix)
MD_TOKEN = re.compile(r"(?<![\w/.:-])((?:[\w~-]+/)*[\w*~-]+\.md)\b")  # a .md path inside prose
NOTES = re.compile(r"MATCH_notes|match_comms")
# Process documents a derivation's reason may name as the rule, the plan, the log or the check it followed (not as the source of
# a number): the conventions, verifier reports, design / plan / pre-registration / status / review documents, the fix and run logs.
PROCESS_DOC = re.compile(
    r"(^|/)(CONVENTIONS|FIX_LOG|RUNLOG|DECISIONS|[\w-]*VERIFY|verify(_\d)?|[\w-]*_DESIGN[\w-]*|[\w-]*PLAN|"
    r"[\w-]*PREREG|[\w-]*_STATUS|[\w-]*REVIEW|review_\d|TOY_MODEL_[\w-]+|RETAL_S\d|GATE_FIX)\.md$"
)

# (module, literal) -> why the .md path is not data read into the pipeline. Reviewed by hand (D-RS-HYG-02a).
ALLOW = {
    ("pipeline/evidence/dictionary.py", "DATA_DICTIONARY.md"): "writes the data dictionary document",
    ("pipeline/evidence/verify.py", ".md"): "types a capture payload (sha256-pinned evidence) stored as .md as text/plain so the "
    "verifier can locate the row's own quote; no value is read into the pipeline (D-RS-RED-16)",
    ("pipeline/evkit/blind.py", ".md"): "copies a parameter's definition card (prose for the blind verifier, values redacted); no value is read",
    ("pipeline/evkit/hillclimb.py", ".md"): "checks that a definition card exists (a researchability flag); nothing is read",
    ("pipeline/evkit/connectors/theses.py", ".md"): "renames an acknowledged halt notice; nothing is read",
    ("pipeline/evkit/connectors/theses.py", "STOPPED.md"): "writes / checks a crawler halt notice for a person; nothing is read",
    ("pipeline/perf/compare_runs.py", ".md"): "writes a performance report",
    ("pipeline/reports/assumption_register.py", "ASSUMPTION_REGISTER.md"): "writes the assumption register",
    ("pipeline/reports/chain_effects.py", "docs/phase7/CHAIN_OF_EFFECTS.md"): "output path of the chain-of-effects document",
    ("pipeline/reports/chain_effects.py", "docs/phase8/CHAIN_OF_EFFECTS.md"): "output path of the chain-of-effects document",
    ("pipeline/reports/chain_effects.py", "docs/phase8b/CHAIN_OF_EFFECTS.md"): "output path of the chain-of-effects document",
    ("pipeline/reports/decision_brief.py", "DECISION_BRIEF.md"): "writes the decision brief",
    ("pipeline/reports/decision_brief.py", "docs/DECISION_BRIEF.md"): "names the decision brief in a release refusal message",
    ("pipeline/reports/gap_list.py", "GAP_LIST.md"): "writes the gap list",
    ("pipeline/reports/grid_docs.py", ".md"): "suffix of the documents it writes",
    ("pipeline/reports/model_card.py", "MODEL_CARD.md"): "writes the model card",
    ("pipeline/reports/model_card.py", "docs/MODEL_CARD.md"): "names the model card in a release refusal message",
    ("pipeline/reports/p6status.py", "p6status.md"): "reads the phase-6 status draft as the template it completes (no parameter value)",
    ("pipeline/reports/p6status.py", "p6status_completed.md"): "writes the completed status document",
    ("pipeline/reports/phase7_status.py", "PHASE7_STATUS.md"): "writes the phase-7 status document",
    ("pipeline/reports/phase8_status.py", "PHASE8_STATUS.md"): "writes the phase-8 status document",
    ("pipeline/reports/phase8_status.py", "REALLOCATION.md"): "checks that the generated reallocation document exists, to link it",
    ("pipeline/reports/phase8b_status.py", "PHASE8B_STATUS.md"): "writes the phase-8b status document",
    ("pipeline/reports/reallocation.py", "REALLOCATION.md"): "writes the reallocation document",
    ("pipeline/runs/compare.py", ".md"): "writes a run-comparison report",
    ("pipeline/runs/replication.py", ".md"): "writes the replication report",
    ("pipeline/validation/elicitation_package.py", ".md"): "writes the experts' questionnaire copy",
}
# Modules that read or cite .md files for data, in force on 6 Dec 2026 (D-RS-HYG-02a). Every .md literal in them is covered here.
VIOLATION_MODULES = {
    "pipeline/audit/inventory.py": "reads RUNLOG.md (run descriptions -> docs/audit/inventory_runs.csv); classifies sourcing/*.md etc. as file patterns",
    "pipeline/corpus/browser_ingest.py": "accepts .md files from the transcript inbox as raw payloads (none filed so far)",
    "pipeline/evidence/proposals.py": "cites research/Q*/model_handoff.md / SUMMARY.md as each proposal's handoff_file (the source of the proposed values)",
    "pipeline/evidence/research_lists.py": "reads sourcing/B5_interview_questions.md and cites .md sections as the source of each open question / interview target",
    "pipeline/reports/chain_effects.py": "reads docs/reorg/FIX_LOG.md to list the phase's fixes in the chain-of-effects document",
    "pipeline/reports/decision_brief.py": "reads docs/ODD.md for the baseline date (the controls in force) printed in the decision brief",
}
VIOLATION_LITERALS = {("pipeline/reports/chain_effects.py", "FIX_LOG.md"), ("pipeline/reports/decision_brief.py", "ODD.md")}


@cache
def md_literals() -> frozenset[tuple[str, str]]:
    """(module, literal) for every non-docstring string literal under the code roots that is a .md path, glob or suffix."""
    out = set()
    for root in CODE_ROOTS:
        for p in sorted((ROOT / root).rglob("*.py")):
            tree = ast.parse(p.read_text())
            doc = {
                id(n.body[0].value)
                for n in ast.walk(tree)
                if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                and n.body
                and isinstance(n.body[0], ast.Expr)
                and isinstance(n.body[0].value, ast.Constant)
            }
            for n in ast.walk(tree):
                if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in doc and PATHLIKE.fullmatch(n.value):
                    out.add((str(p.relative_to(ROOT)), n.value))
    return frozenset(out)


def code_violations() -> list[tuple[str, str]]:
    return sorted(x for x in md_literals() if x[0] in VIOLATION_MODULES and (x not in ALLOW or x in VIOLATION_LITERALS))


# The rule's own name, as derivation reasons cite it ("[D-RS-FADE-06h, no-.md rule]"): it names the rule followed, not a file
# (D-RS-HYG-03a). Only this exact phrase is dropped; any real path before or after it is still found.
RULE_NAME = re.compile(r"(?<![\w/.~*-])no-\.md(?= rule\b)")


def internal_md(text: str) -> list[str]:
    t = re.sub(r"https?://\S+", "", str(text))  # an external URL that ends in .md is a captured web source, not a note
    t = RULE_NAME.sub("", t)
    return sorted(set(MD_TOKEN.findall(t)) | set(NOTES.findall(t)))


@cache
def row_violations() -> dict[str, dict[str, str]]:
    """class -> {id: the .md paths}: sources cited by evidence in force, evidence rows in force, derivation rows."""
    E = pd.read_csv(TABLES / "evidence.csv", dtype=str, keep_default_na=False)
    S = pd.read_csv(TABLES / "sources.csv", dtype=str, keep_default_na=False)
    D = pd.read_csv(TABLES / "derivations.csv", dtype=str, keep_default_na=False)
    lf = [json.loads(x) if x.startswith("{") else {} for x in E.legacy_fields]
    superseded = {d.get("supersedes", "") for d, o in zip(lf, E.origin) if o == "ingested"} - {""}
    src = {}
    for r in S.itertuples():
        h = sorted(set(internal_md(r.url) + internal_md(r.url_as_cited) + internal_md(r.local_path) + internal_md(r.title)))
        if h:
            src[r.source_id] = h
    ev, used = {}, set()
    for r, d in zip(E.itertuples(), lf):
        if r.evidence_id in superseded:
            continue
        h = set()
        for v in (r.url, r.locator, r.source_title, d.get("url", ""), d.get("page_or_figure", ""), d.get("source", ""), d.get("source_title", "")):
            h.update(internal_md(v))
        for sid in [r.source_id, *[x for x in r.source_ids_extra.split(";") if x]]:
            if sid in src:
                h.update(src[sid])
                used.add(sid)
        if h:
            ev[r.evidence_id] = "; ".join(sorted(h))
    out = {
        "source": {k: "; ".join(v) for k, v in src.items() if k in used},
        "evidence": ev,
        "derivation_direct": {},
        "derivation_via_evidence": {},
        "derivation_reason": {},
    }
    for r in D.itertuples():
        direct = internal_md(r.args) + internal_md(r.evidence_ids)
        if direct:
            out["derivation_direct"][r.param_id] = "; ".join(direct)
        via = [x for x in r.evidence_ids.split(";") if x in ev]
        if via:
            out["derivation_via_evidence"][r.param_id] = "; ".join(via)
        notes = [m for m in internal_md(r.reason) if not PROCESS_DOC.search(m)]
        if notes:
            out["derivation_reason"][r.param_id] = "; ".join(notes)
    return out


@cache
def baseline() -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    with open(BASELINE, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            out.setdefault(r["class"], set()).add(r["id"])
    return out


ROW_CLASSES = ["source", "evidence", "derivation_direct", "derivation_via_evidence", "derivation_reason"]


def test_every_md_literal_in_the_code_is_reviewed() -> None:
    new = sorted(x for x in md_literals() if x not in ALLOW and x[0] not in VIOLATION_MODULES)
    assert not new, f"unreviewed .md paths in the code (allow with a reason, or remove the data read): {new}"
    stale = sorted(x for x in ALLOW if x not in md_literals())
    assert not stale, f"allowlist entries no longer in the code: {stale}"


@pytest.mark.xfail(strict=True, reason="D-RS-HYG-02a: modules that read or cite .md files for data, in force (VIOLATION_MODULES)")
def test_no_code_reads_md_for_data() -> None:
    assert not code_violations(), code_violations()


@pytest.mark.parametrize("cls", ROW_CLASSES)
def test_no_new_md_citations(cls: str) -> None:
    new = sorted(set(row_violations()[cls]) - baseline().get(cls, set()))
    assert not new, f"{cls}: new rows citing a .md file as their source (cite a capture instead): {new[:50]}"


def _recorded(cls: str) -> bool:
    if not BASELINE.exists():
        return False
    with open(BASELINE, newline="", encoding="utf-8") as fh:
        return any(r["class"] == cls for r in csv.DictReader(fh))


@pytest.mark.parametrize(
    "cls",
    [
        pytest.param(c, marks=pytest.mark.xfail(strict=True, reason=f"D-RS-HYG-02a: {c} rows in force that cite .md files (MD_DATA_VIOLATIONS.csv)"))
        if _recorded(c)
        else c
        for c in ROW_CLASSES
    ],
)
def test_no_row_cites_md(cls: str) -> None:
    assert not row_violations()[cls], f"{cls}: {len(row_violations()[cls])} rows"


def test_rule_name_is_not_a_md_path() -> None:
    """D-RS-HYG-03a: "no-.md rule" in a reason names the rule; a real .md path next to it, or the token in a path, is still found."""
    assert internal_md("[D-RS-FADE-06h, no-.md rule]") == []
    assert internal_md("[D-RS-FADE-06h, no-.md rule; see sourcing/x.md]") == ["sourcing/x.md"]
    assert internal_md("sourcing/no-.md rule") == ["sourcing/no-.md"]
    assert internal_md("read no-.md") == ["no-.md"]
